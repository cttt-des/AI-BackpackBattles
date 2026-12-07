# -*- coding: utf-8 -*-
"""Compare a C++ replay with existing Oracle, GDScript, and Python events.

Example:
  python tools/_cpp_verify_events.py --case-ids output/_handoff10/original_order/cases.json
      --fights-root output/_handoff10/original_order/fights
      --align-root output/_handoff10/original_order/align
      --dll native_sim_cpp/native_sim/libgdcore.dll
      --out output/_timing_four_way/cpp_baseline_checked

C++ omits the synthetic combat-end row. Compare its natural terminal result
and tick with the three terminal rows. C++ debug gem origins are coarse in the
legacy event-line format. For the complete identities, use --strict-gem-origins
with updated recordings and the supplemental DLL export.
"""
import argparse
import ast
import ctypes
import gzip
import hashlib
import json
import math
import os
import re
import struct
import sys
import time
from pathlib import Path


def io_open(path, mode='r', encoding='utf-8'):
    import io as _io
    return _io.open(path, mode, encoding=encoding)

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'native_sim_cpp'))
sys.path.insert(0, str(ROOT / 'native_sim_cpp' / 'tools'))

from native_sim.sim import NativeSimulator  # noqa: E402
import _cmp_events as CE  # noqa: E402
from tools.verify_oracle import _canon_num, _et_names, _tuple_of, canonical_stream  # noqa: E402




_DEBUG_FLOAT = re.compile(r"(?<=[=,\[])f:([0-9a-f]{16})(?![0-9a-f])")


def canonical_fields(row):
    fields = dict(part.split("=", 1) for part in row.split("|", 6))
    fields.pop("id")
    fields["origin"] = CE.coarse_origin(fields["origin"])
    timestamp = struct.unpack(">d", bytes.fromhex(fields["ts"][2:]))[0]
    fields["ts"] = int(round(timestamp * 60))

    def normalize_number(match):
        value = struct.unpack(">d", bytes.fromhex(match.group(1)))[0]
        return CE.canon_val(_canon_num(value))

    fields["params"] = _DEBUG_FLOAT.sub(normalize_number, fields["params"])
    return fields


def event_rows(doc):
    rows = doc["events"]
    if rows and rows[-1]["type"] in (111, 112):
        return rows[:-1], rows[-1]
    return rows, None


def recorded_gem_identity(row):
    origin = row.get("origin")
    if not isinstance(origin, dict) or origin.get("kind") != "gem":
        return None
    identity = origin.get("identity")
    if (isinstance(identity, list) and len(identity) == 6
            and all(isinstance(value, str) and value for value in identity[:2])
            and all(type(value) is int for value in identity[2:]) and identity[5] >= 0):
        return tuple(identity)
    return ()


def native_gem_identity(getter, index, event_line):
    gem = ctypes.c_char_p()
    host = ctypes.c_char_p()
    coordinates = (ctypes.c_int32 * 4)()
    state = getter(index, ctypes.byref(gem), ctypes.byref(host), coordinates)
    if state == 1:
        return (gem.value.decode("utf8"), host.value.decode("utf8"), *coordinates)
    if state < 0 or "|origin=o:gem|" in event_line:
        return ()
    return None


def compare_gem_origins(getter, native_rows, recordings):
    inputs = {leg: list(map(recorded_gem_identity, rows)) for leg, rows in recordings.items()}
    inputs["cpp"] = [native_gem_identity(getter, i, row) for i, row in enumerate(native_rows)]
    missing = [leg for leg, identities in inputs.items() if () in identities]
    for index, identities in enumerate(zip(*inputs.values())):
        if () not in identities and len(set(identities)) > 1:
            return missing, {"index": index, **dict(zip(inputs, identities))}
    return missing, None


def compare_item_origins(getter, native_rows, original_rows):
    missing = set()
    first = None
    identifier = ctypes.c_char_p()
    cell = (ctypes.c_int32 * 3)()
    for i, (native_row, row) in enumerate(zip(native_rows, original_rows)):
        origin = row.get("origin")
        expected = None
        if isinstance(origin, dict) and origin.get("kind") == "item":
            location = origin.get("top_left") or {}
            expected = (origin.get("identifier"), origin.get("owner_type"), location.get("x"), location.get("y"))
            if not all(value is not None for value in expected) or not expected[0]:
                missing.add("original")
                continue
        state = getter(i, ctypes.byref(identifier), cell)
        if state < 0 or (state == 0 and native_row["origin"].startswith("o:item:")):
            missing.add("cpp")
            continue
        actual = (identifier.value.decode("utf8"), *cell) if state == 1 else None
        if first is None and actual != expected:
            first = {"index": i, "original": expected, "cpp": actual}
    return sorted(missing), first


def first_difference(left, right):
    first = next((i for i, (a, b) in enumerate(zip(left, right))
                  if canonical_fields(a) != canonical_fields(b)), None)
    if first is None and len(left) != len(right):
        return min(len(left), len(right))
    return first


def first_tuple_difference(left, right):
    first = next((i for i, (a, b) in enumerate(zip(left, right)) if a != b), None)
    return min(len(left), len(right)) if first is None and len(left) != len(right) else first


def canonical_parent_indices(lines):
    ids = [int(line.split("|", 3)[2][3:]) for line in lines]
    indices = {event_id: index for index, event_id in enumerate(ids)}
    if len(indices) != len(ids):
        raise ValueError("Duplicate event IDs in a replay")
    rows = [canonical_fields(line) for line in lines]
    for row in rows:
        parent = int(row["parent"])
        row["parent"] = indices.get(parent, ("unexported", parent - ids[0])) if parent >= 0 else parent
    return rows


def load_case_ids(spec: str) -> list:
    p = Path(spec)
    if p.exists() and p.suffix == '.json':
        d = json.load(io_open(p))
        cs = d['cases'] if isinstance(d, dict) and 'cases' in d else d
        return [c if isinstance(c, str) else c['case_id'] for c in cs]
    return [x.strip() for x in spec.replace(',', '\n').split() if x.strip()]


def read_rng_state(fights_root: Path, cid: str):
    p = Path(fights_root) / cid / 'rng_state.txt'
    if not p.exists():
        return None
    for ln in io_open(p, encoding='utf-8'):
        if ln.startswith('state='):
            return int(ln.strip()[6:]) & ((1 << 64) - 1)
    return None


def prepare_cpp_fixture(sim, fx, player_path, opponent_path, order):
    packed = []
    for side, path in (("player", player_path), ("opponent", opponent_path)):
        with io_open(path) as file:
            lineup = json.load(file)
        for field in ("stamina", "health", "regen"):
            if fx[side].get(field) is not None:
                lineup[field] = fx[side][field]
        gems = [len(item.get("gems") or []) for item in fx[side]["items"]]
        packed.append(sim.pack_side(lineup, gem_lens=gems, activation_order=order[side]))
    return packed


def fixture_options(fx, below_master, rng_state):
    return dict(seed=int(fx["seed"]), round_id=int(fx.get("round_id", 1)),
                below_master=below_master, native_activation_order=False,
                reseed_after_player_character=True, formal_ev_gate=500000,
                max_time=90.0, rng_state=rng_state,
                custom_health_multiplier=float(fx.get("custom_health_multiplier", 100.0)),
                label_rng_enabled=bool(fx.get("label_rng", True)))


def run_cpp_fixture(sim, fx, player_path, opponent_path, order, below_master, rng_state,
                    *, prepared=None, options=None):
    packed = prepared if prepared is not None else prepare_cpp_fixture(
        sim, fx, player_path, opponent_path, order)
    sim.lib.gd_sim_set_dbg_events(1)
    initial = fx.get("replay_initial")
    return sim.run_one(*packed, **(fixture_options(fx, below_master, rng_state) if options is None else options),
                       **({"replay_initial": initial} if initial is not None else {}))


def native_debug_lines(lib):
    return [(lib.gd_sim_dbg_event_line(i) or b"").decode("utf-8")
            for i in range(lib.gd_sim_dbg_event_count())]


PRODUCTION_SHA256 = "3539cf4415f7f96053a3635417354801e5e9076b77a8cf67c92149bbc66920a5"
ORACLE_SHA256 = "1208d1069874574f796ce900fe6751d2ed79cc828bc64db36ca01c646330e480"
PRIOR_RUNNER_SHA256 = "870f750170e1b95889594918f2ff10adbe46473a9f3bad6e3d0a413493b11ff7"
PRIOR_CACHE_SHA256 = "d02eebe80b2987bdba7daa393c36c128b410409fb34abf95441de2e716d5c622"
# Captured from the byte-exact reconstructed 870f source (SHA checked before
# recording these hashes). New directed CLI code is not a native input change.
PRIOR_PRODUCER_AST = {
    'prepare_cpp_fixture': '7facf0c04ef91c94f457be4a5ff5d3850b7f5f67e1cd214c8cb4b7fe425e11fb',
    'fixture_options': '03bd5a7eede9a6658cf14096f25ba84ec62e791b92e51585282f3892a2163025',
    'run_cpp_fixture': '2da19cb411b729e876b4bcea9146581238ad4906cf586f79c305c7dbe505980d',
}


def file_sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def json_sha256(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":"), allow_nan=False).encode("utf8")).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def producer_audit():
    tree = ast.parse(Path(__file__).read_bytes())
    fingerprints = {}
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef) or node.name not in PRIOR_PRODUCER_AST:
            continue
        if node.name == 'run_cpp_fixture':
            # This revision adds an explicit options value for directed runs.
            # Its None/default branch is exactly the old reference producer;
            # directed values themselves are bound as actual BattleOptions bits.
            index = next(i for i, arg in enumerate(node.args.kwonlyargs) if arg.arg == 'options')
            require(isinstance(node.args.kw_defaults[index], ast.Constant) and
                    node.args.kw_defaults[index].value is None, 'Producer options default changed')
            node.args.kwonlyargs.pop(index); node.args.kw_defaults.pop(index)
            selected = 0
            for child in ast.walk(node):
                if (isinstance(child, ast.keyword) and isinstance(child.value, ast.IfExp) and
                        ast.dump(child.value.test) == ast.dump(ast.parse('options is None', mode='eval').body)):
                    require(isinstance(child.value.orelse, ast.Name) and child.value.orelse.id == 'options',
                            'Producer explicit options branch changed')
                    child.value = child.value.body
                    selected += 1
            require(selected == 1, 'Producer options branch not uniquely identified')
        fingerprints[node.name] = hashlib.sha256(ast.dump(node, include_attributes=False).encode()).hexdigest()
    return {'runner_sha256': file_sha256(__file__), 'producer_ast': fingerprints,
            'prior_runner_sha256': PRIOR_RUNNER_SHA256,
            'prior_default_producer_ast_verified': fingerprints == PRIOR_PRODUCER_AST}


def runtime_resource_guard():
    """The explicit-runtime path is a managed native execution, not a loose CLI."""
    import psutil
    session = os.environ.get("NATIVE_BUILD_SESSION")
    require(session, "--runtime-data requires output/_v1110/run_native_managed.py")
    scope = Path(session).resolve()
    managed = Path("D:/CodexNativeBuilds/work").resolve()
    require(scope != managed and scope.is_relative_to(managed), "Outside managed native scope")
    process = psutil.Process()
    process.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    require(process.nice() == psutil.BELOW_NORMAL_PRIORITY_CLASS, "BelowNormal was not applied")
    require(psutil.virtual_memory().available >= 2 * 1024 ** 3, "2 GiB memory reserve unavailable")


def loaded_identity(lib, requested):
    fn = ctypes.windll.kernel32.GetModuleFileNameW
    fn.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint32]
    fn.restype = ctypes.c_uint32
    path = ctypes.create_unicode_buffer(32768)
    length = fn(lib._handle, path, len(path))
    require(0 < length < len(path), "Cannot identify loaded module")
    actual = Path(path.value).resolve()
    require(actual == Path(requested).resolve(), f"Loaded module path differs: {actual}")
    return {"path": str(actual), "sha256": file_sha256(actual)}


def native_last_error(lib):
    function = getattr(lib, "gd_sim_last_error", None)
    if function is None:
        return None
    function.argtypes, function.restype = [], ctypes.c_int32
    return int(function())


def nested_first_difference(expected, actual, path="$"):
    if type(expected) is not type(actual):
        return {"path": path, "reference": expected, "candidate": actual}
    if isinstance(expected, dict):
        if set(expected) != set(actual):
            return {"path": path, "reference_keys": sorted(expected), "candidate_keys": sorted(actual)}
        for key in expected:
            found = nested_first_difference(expected[key], actual[key], f"{path}.{key}")
            if found is not None:
                return found
    elif isinstance(expected, list):
        for i, (left, right) in enumerate(zip(expected, actual)):
            found = nested_first_difference(left, right, f"{path}[{i}]")
            if found is not None:
                return found
        if len(expected) != len(actual):
            return {"path": path + ".length", "reference": len(expected), "candidate": len(actual)}
    elif expected != actual:
        return {"path": path, "reference": expected, "candidate": actual}
    return None


def validate_snapshots(document):
    require(document["status"] == 0 and document["count"] == 6 and document["phase_mask"] == 63,
            "Oracle observation is not complete/status-zero six-phase data")
    rows = document["snapshots"]
    require(len(rows) == 6, "Snapshot count differs")
    for i, row in enumerate(rows):
        require(row["version"] == 1 and row["byte_size"] == 480 and row["phase"] == i + 1 and
                row["ordinal"] == i and row["status"] == 0, f"Invalid phase header at {i}")
        require(row["mxcsr_before"] == row["mxcsr_after"], f"Observer changed MXCSR at phase {i + 1}")
        require(row["mxcsr_entry"] == rows[0]["mxcsr_entry"], "Entry MXCSR changed within a run")
        for key in ("core_rng", "math_rng"):
            require(row[key]["valid"] == 1 and row[key]["kind"] == 13, f"Invalid {key} at phase {i + 1}")
        for key in ("ctx_time", "ctx_combat_time", "frame_counter", "combat_time", "activate_countdown",
                    "activated", "fight_ended", "ctx_fight_ended", "pending_deferred", "result",
                    "timed_out", "fatigue_counter", "draw_seq", "global_chain_open"):
            require(row[key]["valid"] == 1, f"Unsupported scalar {key} at phase {i + 1}")


def normalized_snapshots(document):
    # Only run_id is observer sequence metadata. Phase, ordinal, tick, entry FP,
    # source kinds, payload words and both RNG streams remain real comparisons.
    return [{key: value for key, value in row.items() if key != "run_id"}
            for row in document["snapshots"]]


def result_first_difference(reference_hex, candidate_hex):
    left, right = bytes.fromhex(reference_hex), bytes.fromhex(candidate_hex)
    index = next((i for i, (a, b) in enumerate(zip(left, right)) if a != b), None)
    if index is None and len(left) != len(right):
        index = min(len(left), len(right))
    return None if index is None else {"byte_offset": index,
        "reference_byte": left[index] if index < len(left) else None,
        "candidate_byte": right[index] if index < len(right) else None}


class ReferenceFailure(ValueError):
    def __init__(self, message, raw):
        super().__init__(message)
        self.raw = raw


def oracle_reader_compatibility(path):
    """Keep old raw witnesses valid when only oracle preparation is extended."""
    original_sha='4cfa1d9d8a9668686a63c6fab92d9475613dbd15fd3ff2c4123aad9601e27ce7'
    actual=file_sha256(path)
    if actual==original_sha:
        return original_sha,{'actual_tool_sha256':actual,'reader_unchanged':True}
    import zipfile
    archive=ROOT/'output/_v1110/static_v1/wave1/artifacts/oracle480_reader.sources.zip'
    with zipfile.ZipFile(archive) as bundle:old=bundle.read('tools/native_stage0_oracle.py')
    require(hashlib.sha256(old).hexdigest()==original_sha,'Untrusted saved 480B reader')
    names={'OracleScalar','OracleRng','OracleSnapshot','require','layout','abi_layout',
           'configure_library','_integers','read_snapshots'}
    def consumed(raw):
        result={}
        for node in ast.parse(raw).body:
            if isinstance(node,(ast.FunctionDef,ast.ClassDef)) and node.name in names:
                result[node.name]=ast.dump(node,include_attributes=False)
            elif isinstance(node,ast.Assign):
                for target in node.targets:
                    if isinstance(target,ast.Name) and target.id in {'PHASES','EXPECTED_PHASE_MASK'}:
                        result[target.id]=ast.dump(node,include_attributes=False)
        return result
    expected,current=consumed(old),consumed(Path(path).read_bytes())
    require(len(expected)==len(names)+2 and current==expected,
            '480B reader changed;old reference reuse is not certified')
    return original_sha,{'actual_tool_sha256':actual,'dependency_sha256':original_sha,
        'reader_unchanged':True,'consumed_ast_sha256':json_sha256(expected),
        'original_archive_sha256':file_sha256(archive),
        'scope':'Only original480B reader API;new assembly projection needs separate native evidence.'}


def assembly_reference_identity(path, gate_path=None, *, observer_variant='strict-v1'):
    """A successful build authenticates identity, never semantic equivalence."""
    path = Path(path).resolve()
    gate_path = Path(gate_path or ROOT / 'output/_v1110/static_v1/wave1/gate.json')
    digest = file_sha256(path)
    gate = json.loads(gate_path.read_bytes())
    records = gate.get('components', {}).get('assembly_oracle', {})
    matches = [(key, row) for key, row in records.items()
               if row.get('passed') is True and row.get('diagnostic_only') is True and
               row.get('exe_sha256') == digest and row.get('link', {}).get('exit_code') == 0]
    require(len(matches) == 1, 'Assembly DLL lacks a unique successful Wave assembly_oracle build record')
    key, row = matches[0]
    require(type(observer_variant) is str and observer_variant in ('strict-v1','bag-socket-null-v1'),
            'Unknown explicit assembly observer variant')
    sources=row.get('identity', {}).get('sources', {})
    if observer_variant=='strict-v1':
        for name in ('assembly_schema.hpp', 'assembly_oracle.hpp'):
            require(sources.get(name) == file_sha256(ROOT / 'native_sim_cpp/static_v1/runtime' / name),
                    'Assembly diagnostic source/reader projection differs: ' + name)
    else:
        from tools.static_assembly_observer_variants import observer_variant as select_observer
        selected=select_observer(observer_variant)
        declared=row.get('patch', {}).get('assembly_observer_variant', {})
        utility_sha=file_sha256(ROOT/'tools/static_assembly_observer_variants.py')
        require(declared.get('name')==observer_variant and declared.get('utility_sha256')==utility_sha and
                declared.get('staged_utility')=='assembly_observer_variant_selector.py' and
                sources.get('assembly_observer_variant_selector.py')==utility_sha,
                'Assembly variant selector/build identity differs')
        require(sources.get('assembly_schema.hpp')==selected['schema']['sha256'] and
                all(sources.get(entry['staged_name'])==entry['sha256'] for entry in selected['files']),
                'Assembly variant header/auxiliary source differs')
        recorded=declared.get('selection', {})
        require(all(recorded.get(key)==selected[key] for key in
                    ('variant','header_sha256','base_header_sha256','source_observer_sha256',
                     'composite_source_sha256','proof')),
                'Assembly variant exact source-delta proof differs')
    require(row.get('patch', {}).get('baseline_dll_sha256') == PRODUCTION_SHA256,
            'Assembly diagnostic is not bound to the fixed production source')
    identity={'path': str(path), 'sha256': digest, 'gate_path': str(gate_path.resolve()),
            'gate_sha256': file_sha256(gate_path), 'build_record': key,
            'build_record_sha256': json_sha256(row), 'diagnostic_only': True,
            'build_record_is_semantic_proof': False}
    if observer_variant!='strict-v1':
        identity.update(observer_variant=observer_variant,
            source_observer_sha256=selected['source_observer_sha256'],
            observer_variant_utility_sha256=utility_sha)
    return identity


def canonical_assembly_rows(document):
    """Sort ABI keys; retain every key/value bit and reject duplicate rows."""
    require(document.get('schema_version') == 1 and document.get('status') == 0 and
            document.get('phase_mask') == 7, 'Assembly observation is not status-zero/mask7 data')
    rows = document.get('rows')
    require(isinstance(rows, list) and 0 < len(rows) <= 1000000 and
            type(document.get('count')) is int and document['count'] == len(rows),
            'Assembly row count differs')
    def integer(value, low, high):
        require(type(value) is int and low <= value <= high, 'Invalid assembly integer word')
        return value
    def identity(value):
        require(isinstance(value, dict) and set(value) == {'domain', 'side', 'top', 'slot'},
                'Invalid assembly identity shape')
        return tuple(integer(value[name], -(1 << 31), (1 << 31) - 1)
                     for name in ('domain', 'side', 'top', 'slot'))
    def scalar(value):
        require(isinstance(value, dict) and set(value) == {'kind', 'flags', 'payload', 'identity', 'reserved'},
                'Invalid assembly value shape')
        require(isinstance(value['payload'], list) and len(value['payload']) == 2,
                'Invalid assembly payload shape')
        integer(value['kind'], 0, (1 << 32) - 1)
        integer(value['flags'], 0, (1 << 32) - 1)
        for word in value['payload']: integer(word, 0, (1 << 64) - 1)
        integer(value['reserved'], 0, (1 << 64) - 1)
        identity(value['identity'])
        return value
    result, keys = [], set()
    for row in rows:
        require(isinstance(row, dict) and set(row) in (
            {'phase', 'field', 'owner', 'index', 'subindex', 'key', 'value'},
            {'phase', 'field', 'owner', 'index', 'subindex', 'key', 'value', 'field_name'}),
            'Invalid assembly row shape')
        phase = integer(row['phase'], 1, 3)
        field = integer(row['field'], 1, 102)
        index = integer(row['index'], -(1 << 31), (1 << 31) - 1)
        subindex = integer(row['subindex'], -(1 << 31), (1 << 31) - 1)
        key = (phase, *identity(row['owner']), field, index, subindex)
        require(key not in keys, 'Duplicate assembly canonical row key')
        keys.add(key)
        result.append((key, {name: row[name] for name in
                            ('phase', 'owner', 'field', 'index', 'subindex')} |
                       {'key': scalar(row['key']), 'value': scalar(row['value'])}))
    require({row['phase'] for _, row in result} == {1, 2, 3}, 'Assembly rows omit a phase')
    return [row for _, row in sorted(result)]


def assembly_witness_difference(reference, capture):
    """Authenticate this extra run against existing 3539/1208 raw witnesses."""
    require(len(bytes.fromhex(capture['result_abi_hex'])) == 400,
            'Assembly reference result is not 400B')
    require(capture['last_error'] is None or capture['last_error'] >= 0,
            'Assembly reference rejected the input')
    require(not capture['timed_out'] and not capture['formal_ev_capped'],
            'Assembly reference capped the input')
    validate_snapshots(capture['snapshots'])
    return {'result_400B_first': result_first_difference(reference['production']['result_abi_hex'],
                                                       capture['result_abi_hex']),
            'raw_events_first': nested_first_difference(reference['production']['events'], capture['events']),
            'phase_first': nested_first_difference(normalized_snapshots(reference['oracle']['snapshots']),
                                                  normalized_snapshots(capture['snapshots']))}


def write_assembly_artifact(directory, cid, label, document):
    require(re.fullmatch(r'[A-Za-z0-9_.-]+', cid) is not None and cid not in ('.', '..'),
            'Unsafe assembly artifact case ID')
    path = Path(directory) / (cid + '.assembly.' + label + '.json.gz')
    raw = json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(',', ':'),
                     allow_nan=False).encode('utf8')
    with path.open('xb') as stream:
        with gzip.GzipFile(filename='', mode='wb', fileobj=stream, mtime=0, compresslevel=1) as compressed:
            compressed.write(raw)
    return {'path': str(path.resolve()), 'sha256': file_sha256(path),
            'raw_sha256': hashlib.sha256(raw).hexdigest(), 'uncompressed_bytes': len(raw)}


def assembly_cache_json(raw):
    def pairs(entries):
        result = {}
        for name, value in entries:
            require(name not in result, 'Duplicate assembly cache JSON key')
            result[name] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda value: require(False, 'Nonfinite assembly cache JSON'))


def assembly_reader_identity(observer_variant='strict-v1'):
    """Bind consumed readers/comparators,not unrelated preparer/CLI edits."""
    require(type(observer_variant) is str and observer_variant in ('strict-v1','bag-socket-null-v1'),
            'Unknown explicit assembly reader variant')
    source_observer_sha=file_sha256(ROOT/'native_sim_cpp/static_v1/runtime/assembly_oracle.hpp')
    if observer_variant!='strict-v1':
        from tools.static_assembly_observer_variants import observer_variant as select_observer
        source_observer_sha=select_observer(observer_variant)['source_observer_sha256']
    def consumed(path, names):
        selected = [node for node in ast.parse(Path(path).read_bytes()).body
                    if isinstance(node, (ast.ClassDef, ast.FunctionDef)) and node.name in names]
        require(len(selected) == len(names) and {node.name for node in selected} == names,
                'Ambiguous or missing assembly reader implementation')
        return {node.name: ast.dump(node, include_attributes=False) for node in selected}
    readers = {'OracleScalar', 'OracleRng', 'OracleSnapshot', 'require', 'layout', 'abi_layout',
               'configure_library', '_integers', 'read_snapshots', 'AssemblyIdentity', 'AssemblyValue',
               'AssemblyRow', 'assembly_field_names', 'assembly_abi_layout',
               'configure_assembly_library', 'read_assembly_rows'}
    validators = {'canonical_assembly_rows', 'assembly_witness_difference', 'validate_snapshots',
                  'normalized_snapshots', 'nested_first_difference', 'result_first_difference'}
    checker = ast.parse(Path(__file__).read_bytes())
    context = next(node for node in checker.body if isinstance(node, ast.ClassDef) and node.name == 'ReferenceCache')
    methods = {node.name: ast.dump(node, include_attributes=False) for node in context.body
               if isinstance(node, ast.FunctionDef) and node.name in ('compare_assembly', 'validate_reference')}
    require(len(methods) == 2, 'Missing assembly comparison implementation')
    policy = consumed(Path(__file__), {'assembly_cache_binding', 'assembly_cache_document', 'validate_assembly_cache',
                                      'assembly_prior_comparison_binding', 'assembly_rows_first_difference',
                                      'assembly_rows_have_builtin_containers'})
    prior_constants = [node for node in checker.body if isinstance(node, ast.Assign) and
        len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and
        node.targets[0].id in {'ASSEMBLY_PRIOR_COMPARISON_READER', 'ASSEMBLY_PRIOR_COMPARISON_SHA256S'}]
    require(len(prior_constants) == 2, 'Missing or ambiguous prior assembly reader whitelist')
    # Pin the compatibility policy values;exclude the current comparison stamp
    # itself,which would make its own fingerprint recursive.
    for node in prior_constants:
        policy[node.targets[0].id] = ast.dump(node, include_attributes=False)
    reader_tree = ast.parse((ROOT / 'tools/native_stage0_oracle.py').read_bytes())
    constants = {node.targets[0].id: ast.dump(node, include_attributes=False) for node in reader_tree.body
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and
        isinstance(node.targets[0], ast.Name) and node.targets[0].id in ('PHASES', 'ASSEMBLY_SCHEMA')}
    require(set(constants) == {'PHASES', 'ASSEMBLY_SCHEMA'}, 'Missing assembly reader constants')
    return {'schema_sha256': file_sha256(ROOT / 'native_sim_cpp/static_v1/runtime/assembly_schema.hpp'),
            'source_observer_sha256': source_observer_sha,
            'reader_ast_sha256': json_sha256(consumed(ROOT / 'tools/native_stage0_oracle.py', readers)),
            'reader_constants_ast_sha256': json_sha256(constants),
            'validator_ast_sha256': json_sha256(consumed(Path(__file__), validators)),
            'comparison_ast_sha256': json_sha256({'methods': methods, 'cache_policy': policy})}


# Immutable already-executed witnesses,not a search for favorable candidate
# results. The aggregate pins every original per-case receipt before importing.
ASSEMBLY_PRIOR_COMPARISON_READER = {
    'schema_sha256': '62b49fb3566f506eb3348fc2eedef4c6fb913f5c8bc198029cca44be9189b020',
    'source_observer_sha256': 'e53b1493222d4b778aff620e31840c8c542b69226db97e91cf522d84a71127f7',
    'reader_ast_sha256': '00c54f239331d5cc8b05daad7d7bdf1a6f6046c735eab5c532456b71de93828b',
    'reader_constants_ast_sha256': '4672e9e23b5da58dfbcae4467a1541eabb0ebfdcbbc934427be4dae75f2dc280',
    'validator_ast_sha256': 'fef5e1e230b1d8a67d6c3d7ba0b7fb7a1be13249b67da0b127288c2f4d1330eb',
    'comparison_ast_sha256': '9cd7db8372149f5f2e08d35e1fe7f0fb880a8ba152e7db25d107504aa9324461',
}
ASSEMBLY_PRIOR_COMPARISON_SHA256S = (
    'b14d45b424ee984471fe69a2f06f96342ed0d0e1e4bdfabba34a36238f7f732f',
    ASSEMBLY_PRIOR_COMPARISON_READER['comparison_ast_sha256'],
)
# Only this reviewed local-reuse implementation may read the prior comparison
# namespace. A future reader/comparator edit does not inherit compatibility.
ASSEMBLY_LOCAL_REUSE_COMPARISON_SHA256 = '997fa4d918dd424408fb63f94d69ee4a238e52bcf8646a8d6328aadaed4fc038'


def assembly_prior_comparison_binding(binding, comparison_sha256=None):
    expected = dict(ASSEMBLY_PRIOR_COMPARISON_READER,
                    comparison_ast_sha256=ASSEMBLY_LOCAL_REUSE_COMPARISON_SHA256)
    if binding.get('reader') != expected:
        return None
    previous = (ASSEMBLY_PRIOR_COMPARISON_READER['comparison_ast_sha256']
                if comparison_sha256 is None else comparison_sha256)
    if previous not in ASSEMBLY_PRIOR_COMPARISON_SHA256S:
        return None
    return dict(binding, reader=dict(ASSEMBLY_PRIOR_COMPARISON_READER,
                                    comparison_ast_sha256=previous))


def assembly_rows_have_builtin_containers(rows):
    """Only for canonical_assembly_rows output,whose integer leaves are checked."""
    for row in rows:
        if type(row['owner']) is not dict:
            return False
        for name in ('key', 'value'):
            value = row[name]
            if (type(value) is not dict or type(value['payload']) is not list or
                    type(value['identity']) is not dict):
                return False
    return True


def assembly_rows_first_difference(reference, candidate):
    # All ABI words/tags/ranges and duplicate/phase checks already ran on BOTH
    # sides. Do not apply this to generic JSON,or skip any certificate/hash work.
    # Container subclasses must retain the old comparator's strict type result.
    if (assembly_rows_have_builtin_containers(reference) and
            assembly_rows_have_builtin_containers(candidate) and reference == candidate):
        return None
    return nested_first_difference(reference, candidate)


ASSEMBLY_IMPORT_READER_SHA256 = '5814cb90c94ad5e669cce9860c62b57ed903f23a63d84fb654b9f6b90d365064'
ASSEMBLY_IMPORT_CONSTANTS_SHA256 = '4672e9e23b5da58dfbcae4467a1541eabb0ebfdcbbc934427be4dae75f2dc280'
ASSEMBLY_IMPORT_RUNNER_SHA256 = '28a080d7fd4fc0699244f95b82430a96b0b8faeb9b40397d11bcc42898ad0491'
ASSEMBLY_REFERENCE_IMPORTS = (
    {'directory': 'output/_v1110/static_v1/wave2/artifacts/canonical250_1', 'count': 36,
     'plan_sha256': '4d20a6e2a23de4f13fc2d91b445a5ccb4b5c30d8c1508643318801ea0ddb284f',
     'summary_sha256': 'f0b9b05feec455b4295df5a9f46b2ac6b9bcb3a6e60ad26b6619f5aea3b36a70',
     'records_sha256': '430117e389341ff4ca25a71e9720a5da027c59ec56f2490a1f9c045b6c7b5717'},
    {'directory': 'output/_v1110/static_v1/wave2/artifacts/directed250_1', 'count': 31,
     'plan_sha256': 'dca1ace4b6fc350d9d6083d0340e654cdfe730b0f7c8d0226f9a3eea3e144896',
     'summary_sha256': '2fedb8a5446d9334ca003d4d54dd6af0a5a56a2388aa48cae2941257db0157b2',
     'records_sha256': 'e753d62b7ae6a0686f07f1b0d7ed3c9e02c58c51d97cfdf89e811198596f09c1'},
)


def assembly_import_index(reader_identity):
    original_reader = {name: reader_identity[name] for name in
                       ('schema_sha256', 'source_observer_sha256', 'reader_ast_sha256', 'validator_ast_sha256')}
    if (json_sha256(original_reader) != ASSEMBLY_IMPORT_READER_SHA256 or
        reader_identity.get('reader_constants_ast_sha256') != ASSEMBLY_IMPORT_CONSTANTS_SHA256):
        return {}  # changed reader/comparison needs fresh evidence
    index = {}
    for spec in ASSEMBLY_REFERENCE_IMPORTS:
        directory = ROOT / spec['directory']
        if not directory.exists():
            continue  # no local historical evidence;normal fresh path remains
        require(file_sha256(directory / 'plan.json') == spec['plan_sha256'] and
                file_sha256(directory / 'summary.json') == spec['summary_sha256'],
                'Immutable assembly import plan/summary changed')
        plan = assembly_cache_json((directory / 'plan.json').read_bytes())
        require(plan['runner_sha256'] == ASSEMBLY_IMPORT_RUNNER_SHA256,
                'Assembly import producer identity changed')
        files = {path.name: file_sha256(path) for path in directory.glob('*.json')
                 if path.name not in ('plan.json', 'summary.json')}
        require(len(files) == spec['count'] and json_sha256(files) == spec['records_sha256'],
                'Immutable assembly import per-case receipts changed')
        for name, digest in files.items():
            index.setdefault(Path(name).stem, []).append(
                {'path': str(directory / name), 'sha256': digest,
                 'plan_sha256': spec['plan_sha256'], 'summary_sha256': spec['summary_sha256'],
                 'producer_sha256': ASSEMBLY_IMPORT_RUNNER_SHA256})
    return index


def assembly_cache_binding(spec, reader, input_binding, certificate):
    return {'schema': 1, 'reference_dll_sha256': spec['sha256'],
            'reference_build_record_sha256': spec['build_record_sha256'],
            'reader': reader, 'input': input_binding,
            'certificate': {name: certificate[name] for name in ('sha256', 'cache_key', 'raw_sha256')}}


def assembly_cache_document(binding, certificate, source, capture, provenance):
    require('published_witness' not in source and 'assembly_reference_cache' not in source,
            'Reserved assembly cache document field')
    canonical = canonical_assembly_rows(source)
    return dict(source, published_witness=capture, assembly_reference_cache={
        'schema': 1, 'kind': 'private-assembly-reference', 'cache_key': json_sha256(binding),
        'binding': binding, 'certificate': certificate,
        'source_sha256': json_sha256(source), 'witness_sha256': json_sha256(capture),
        'canonical_sha256': json_sha256(canonical), 'provenance': provenance,
        'diagnostic_only': True, 'candidate_result_cached': False, 'timing_samples': 0})


def validate_assembly_cache(document, binding, certificate, reference):
    record = document['assembly_reference_cache']
    source = {name: value for name, value in document.items()
              if name not in ('published_witness', 'assembly_reference_cache')}
    capture = document['published_witness']
    require(json_sha256(reference) == certificate['raw_sha256'],
            'Published certificate raw witness differs')
    require(type(record.get('schema')) is int and record['schema'] == 1 and
            record.get('kind') == 'private-assembly-reference' and
            record.get('cache_key') == json_sha256(binding) == json_sha256(record.get('binding')),
            'Assembly cache binding differs')
    require(record.get('certificate') == certificate and
            record.get('candidate_result_cached') is False and record.get('timing_samples') == 0,
            'Assembly cache certificate differs')
    require(record.get('source_sha256') == json_sha256(source) and
            record.get('witness_sha256') == json_sha256(capture), 'Assembly cache payload hash differs')
    require(capture['loaded']['sha256'] == binding['reference_dll_sha256'],
            'Assembly cache loaded DLL differs')
    rows = canonical_assembly_rows(source)
    require(record.get('canonical_sha256') == json_sha256(rows), 'Assembly canonical hash differs')
    differences = assembly_witness_difference(reference, capture)
    require(all(value is None for value in differences.values()),
            'Assembly cache is not certified by current published raw witnesses')
    return source, capture, rows, differences


def read_assembly_cache(path):
    raw = gzip.decompress(Path(path).read_bytes())
    return assembly_cache_json(raw), {'path': str(Path(path).resolve()), 'sha256': file_sha256(path),
        'raw_sha256': hashlib.sha256(raw).hexdigest(), 'uncompressed_bytes': len(raw)}


def assembly_summary(context, records):
    if not getattr(context, 'assembly_spec', None):
        return {}
    checks = [row['assembly_check'] for row in records if 'assembly_check' in row]
    return {'assembly_observation': {'reference': context.assembly_spec,
        'new_reference_native_battles': context.assembly_calls,
        'reference_initialization_attempts': context.assembly_initialization_attempts,
        'reference_cache_hits': getattr(context, 'assembly_cache_hits', 0),
        'reference_cache_created': getattr(context, 'assembly_cache_created', 0),
        'reference_cache_imported': getattr(context, 'assembly_cache_imported', 0),
        'checks_executed': sum(row.get('executed') is True for row in checks),
        'checks_passed': sum(row.get('passed') is True for row in checks),
        'diagnostic_only': True, 'all_mutable_state_proved': False, 'timing_samples': 0}}


class ReferenceCache:
    """Immutable per-input raw proof, never a candidate result/performance cache."""
    def __init__(self, args, candidate):
        from tools import native_stage0_oracle as observer
        from tools import prepare_native_stage0 as raw
        self.args, self.observer, self.raw = args, observer, raw
        self.directory = args.reference_cache.resolve()
        self.directory.mkdir(parents=True, exist_ok=True)
        self.loaded, self.hits, self.created, self.reference_calls = {}, 0, 0, 0
        self.registry_sha256 = json_sha256(candidate.item_ids)
        self.candidate_identity = loaded_identity(candidate.lib, args.dll)
        self.candidate_observed = self.bind_observer(candidate.lib, optional=True)
        self.raw.bind_debug(candidate.lib)
        candidate.lib.gd_sim_set_dbg_item_origins(1)
        source_manifest = ROOT / "docs/validation/native_1_1_10_source.json"
        oracle_receipt = ROOT / "output/_v1110/native_perf50/stage0_20261203/oracle_build/receipt.json"
        require(json.loads(source_manifest.read_bytes())["dll_sha256"] == PRODUCTION_SHA256,
                "Production source manifest identity changed")
        require(json.loads(oracle_receipt.read_bytes())["dll_sha256"] == ORACLE_SHA256,
                "Diagnostic build receipt identity changed")
        self.dependencies = {str(path.resolve()): file_sha256(path) for path in (
            ROOT / "backpack_native/sim.py", ROOT / "simulator/gd_core_engine.py",
            ROOT / "native_sim_cpp/tools/_cmp_events.py", ROOT / "tools/verify_oracle.py",
            ROOT / "tools/prepare_native_stage0.py", ROOT / "tools/native_stage0_oracle.py",
            ROOT / "native_sim_cpp/stage0/oracle_snapshot.hpp", source_manifest, oracle_receipt,
            args.runtime_data)}
        self.runner_audit = producer_audit()
        reader_path=ROOT/'tools/native_stage0_oracle.py'
        reader_sha,reader_audit=oracle_reader_compatibility(reader_path)
        self.dependencies[str(reader_path.resolve())]=reader_sha
        self.runner_audit['oracle_reader_compatibility']=reader_audit
        self.dlls = {}
        for name, path, expected in (("production", args.reference_dll, PRODUCTION_SHA256),
                                     ("oracle", args.oracle_dll, ORACLE_SHA256)):
            require(file_sha256(path) == expected, f"Wrong explicit {name} DLL identity")
            self.dlls[name] = {"path": str(path.resolve()), "sha256": expected}
        # Separate from dlls/dependencies:the old per-input cache binding and
        # three producer ASTs remain unchanged when this optional path is used.
        self.assembly_spec, self.assembly_sim = None, None
        self.assembly_calls = self.assembly_initialization_attempts = 0
        self.assembly_cache_hits = self.assembly_cache_created = self.assembly_cache_imported = 0
        self.assembly_certificates, self.assembly_legacy_records = {}, None
        self.candidate_assembly_rows, self.candidate_assembly_error = None, None
        if getattr(args, 'assembly_reference_dll', None) is not None:
            self.assembly_spec = assembly_reference_identity(args.assembly_reference_dll,
                getattr(args,'assembly_reference_gate',None),
                observer_variant=getattr(args,'assembly_observer_variant','strict-v1'))
            self.assembly_reader = assembly_reader_identity(getattr(args,'assembly_observer_variant','strict-v1'))
            require(self.candidate_observed, 'Assembly comparison also requires candidate six-phase exports')
            observer.configure_assembly_library(candidate.lib)
            candidate.lib.gd_static_assembly_enable(1)

    def bind_observer(self, lib, *, optional=False):
        names = ("enable", "count", "status", "phase_mask", "size", "copy")
        present = [hasattr(lib, "gd_stage0_oracle_" + name) for name in names]
        require(not any(present) or all(present), "Partial gd_stage0_oracle interface")
        if not any(present):
            require(optional, "Required diagnostic observation interface missing")
            return False
        self.observer.configure_library(lib)
        require(lib.gd_stage0_oracle_size() == 480, "Oracle observation ABI differs")
        lib.gd_stage0_oracle_enable(1)
        return True

    def simulator(self, name):
        if name not in self.loaded:
            runtime_resource_guard()
            from backpack_native.sim import NativeSimulator as InstalledSimulator
            spec = self.dlls[name]
            sim = InstalledSimulator(lib_path=spec["path"], runtime_path=self.args.runtime_data)
            actual = loaded_identity(sim.lib, spec["path"])
            require(actual == spec, f"Loaded {name} DLL identity differs")
            require(json_sha256(sim.item_ids) == self.registry_sha256,
                    f"{name} registry IDs differ from the shared packed input")
            self.raw.bind_debug(sim.lib)
            sim.lib.gd_sim_set_dbg_events(1)
            sim.lib.gd_sim_set_dbg_item_origins(1)
            if name == "oracle":
                self.bind_observer(sim.lib)
            self.loaded[name] = sim
        return self.loaded[name]

    def read_candidate(self, sim):
        # Must be the first DLL observation immediately after run_cpp_fixture.
        snapshots = self.observer.read_snapshots(sim.lib) if self.candidate_observed else None
        if getattr(self, 'assembly_spec', None):
            self.candidate_assembly_rows, self.candidate_assembly_error = None, None
            try:
                self.candidate_assembly_rows = self.observer.read_assembly_rows(sim.lib)
            except (ValueError, RuntimeError, AttributeError) as error:
                self.candidate_assembly_error = str(error)
        return snapshots

    def assembly_simulator(self):
        if self.assembly_sim is None:
            require(not self.assembly_initialization_attempts, 'Assembly library initialization already failed')
            self.assembly_initialization_attempts += 1
            runtime_resource_guard()
            from backpack_native.sim import NativeSimulator as InstalledSimulator
            spec = self.assembly_spec
            sim = InstalledSimulator(lib_path=spec['path'], runtime_path=self.args.runtime_data)
            require(loaded_identity(sim.lib, spec['path']) == {key: spec[key] for key in ('path', 'sha256')},
                    'Loaded assembly reference identity differs')
            require(json_sha256(sim.item_ids) == self.registry_sha256, 'Assembly registry IDs differ')
            self.raw.bind_debug(sim.lib)
            sim.lib.gd_sim_set_dbg_item_origins(1)
            self.bind_observer(sim.lib)
            self.observer.configure_assembly_library(sim.lib)
            sim.lib.gd_static_assembly_enable(1)
            self.assembly_sim = sim
        return self.assembly_sim

    def remember_assembly_certificate(self, cid, path, binding, cached):
        if not getattr(self, 'assembly_spec', None):
            return
        self.assembly_certificates[cid] = {
            'input': binding,
            'certificate': {'path': str(Path(path).resolve()), 'sha256': file_sha256(path),
                'cache_key': cached['cache_key'], 'raw_sha256': cached['raw_sha256']}}

    def assembly_binding(self, cid, fx, paths, prepared, below_master, rng_state, *, options=None):
        known = self.assembly_certificates[cid]
        certificate, original = known['certificate'], known['input']
        require(file_sha256(certificate['path']) == certificate['sha256'],
                'Published raw certificate changed after authentication')
        # Detect candidate mutation of the shared actual inputs before either a
        # cache hit or a new oracle run. Never certify changed inputs under an
        # earlier raw witness key. No extra pack_side/native call is performed.
        actual = {'case_id': cid, 'fixture_sha256': json_sha256(fx),
            'packed': [self.raw.packed(side) for side in prepared],
            'options_abi_hex': bytes(self._options(fx, below_master, rng_state, options=options)).hex(),
            'replay_initial': fx.get('replay_initial'),
            'source_inputs': {str(path.resolve()): file_sha256(path) for path in paths}}
        require(all(json_sha256(actual[name]) == json_sha256(original[name]) for name in actual),
                'Assembly actual packed/options/replay/source inputs changed')
        binding = assembly_cache_binding(self.assembly_spec, self.assembly_reader, original, certificate)
        return binding, certificate

    def import_assembly_reference(self, cid, binding, certificate, reference):
        if self.assembly_legacy_records is None:
            self.assembly_legacy_records = assembly_import_index(self.assembly_reader)
        found = []
        for proof in self.assembly_legacy_records.get(cid, []):
            path = Path(proof['path'])
            require(file_sha256(path) == proof['sha256'], 'Immutable assembly import case changed')
            case = assembly_cache_json(path.read_bytes())
            check = case.get('assembly_check', {})
            previous = check.get('reference', {})
            if (previous.get('sha256') != binding['reference_dll_sha256'] or
                previous.get('build_record_sha256') != binding['reference_build_record_sha256'] or
                case.get('reference_cache', {}).get('sha256') != certificate['sha256']):
                continue  # other real input/DLL is not a cache hit
            require(check.get('executed') is True and check.get('reference_certified') is True and
                    check.get('reference_validation') == {'result_400B_first': None,
                        'raw_events_first': None, 'phase_first': None}, 'Uncertified assembly import')
            artifact = check['reference_rows']['artifact']
            stored, identity = read_assembly_cache(artifact['path'])
            require(all(identity[name] == artifact[name] for name in
                        ('sha256', 'raw_sha256', 'uncompressed_bytes')), 'Assembly import artifact changed')
            capture = stored['published_witness']
            source = {name: value for name, value in stored.items() if name != 'published_witness'}
            canonical = canonical_assembly_rows(source)
            require(check['canonical_sha256']['reference'] == json_sha256(canonical) and
                    check['reference_result_sha256'] == hashlib.sha256(bytes.fromhex(capture['result_abi_hex'])).hexdigest() and
                    check['reference_events_sha256'] == json_sha256(capture['events']) and
                    check['reference_phases_sha256'] == json_sha256(normalized_snapshots(capture['snapshots'])),
                    'Assembly import certificate hashes differ')
            document = assembly_cache_document(binding, certificate, source, capture,
                {'source': 'immutable_prior_native_witness', **proof, 'rows_artifact': artifact})
            validate_assembly_cache(document, binding, certificate, reference)
            found.append(document)
        require(len(found) <= 1, 'Ambiguous matching assembly reference imports')
        return found[0] if found else None

    def compare_assembly(self, cid, fx, paths, prepared, below_master, rng_state, reference, *, options=None):
        check = {'executed': True, 'passed': False, 'reference': self.assembly_spec,
                 'candidate_loaded': self.candidate_identity, 'reference_certified': False,
                 'diagnostic_only': True, 'all_mutable_state_proved': False}
        before_calls = self.assembly_calls
        capture, source, reference_artifact = {}, None, None
        try:
            binding, certificate = self.assembly_binding(cid, fx, paths, prepared, below_master, rng_state, options=options)
            key = json_sha256(binding)
            cache_cid = 'assembly--' + cid
            cache_label = 'reference--' + key
            cache_path = self.directory / (cache_cid + '.assembly.' + cache_label + '.json.gz')
            validated_binding = binding
            if not cache_path.exists():
                for previous in ASSEMBLY_PRIOR_COMPARISON_SHA256S:
                    prior_binding = assembly_prior_comparison_binding(binding, previous)
                    if prior_binding is None:
                        break
                    prior_key = json_sha256(prior_binding)
                    prior_path = self.directory / (cache_cid + '.assembly.reference--' + prior_key + '.json.gz')
                    if prior_path.exists():
                        cache_path, key, validated_binding = prior_path, prior_key, prior_binding
                        check['comparison_compatibility'] = {
                            'prior_comparison_sha256': prior_binding['reader']['comparison_ast_sha256'],
                            'current_comparison_sha256': binding['reader']['comparison_ast_sha256'],
                            'reference_only': True, 'old_artifact_unchanged': True}
                        break # A selected corrupt witness fails below;never try another namespace.
            check['reference_cache'] = {'path': str(cache_path), 'cache_key': key, 'reused': False, 'imported': False}
            if cache_path.exists():
                stored, reference_artifact = read_assembly_cache(cache_path)
                source, capture, source_rows, differences = validate_assembly_cache(
                    stored, validated_binding, certificate, reference)
                self.assembly_cache_hits += 1
                check['reference_cache']['reused'] = True
            else:
                stored = self.import_assembly_reference(cid, binding, certificate, reference)
                if stored is not None:
                    source, capture, source_rows, differences = validate_assembly_cache(stored, binding, certificate, reference)
                    check['reference_cache']['imported'] = True
                else:
                    sim = self.assembly_simulator()
                    runtime_resource_guard()
                    result = run_cpp_fixture(sim, fx, paths[-2], paths[-1], fx['native_activation_order'],
                        below_master, rng_state, prepared=prepared, options=options)
                    self.assembly_calls += 1
                    capture = {'result_abi_hex': bytes(result).hex(), 'timed_out': int(result.timed_out),
                               'formal_ev_capped': int(result.formal_ev_capped)}
                    capture['snapshots'] = self.observer.read_snapshots(sim.lib)
                    source = self.observer.read_assembly_rows(sim.lib)
                    capture['loaded'] = loaded_identity(sim.lib, self.assembly_spec['path'])
                    require(capture['loaded'] == {name: self.assembly_spec[name] for name in ('path', 'sha256')},
                            'Assembly reference loaded identity changed')
                    capture['last_error'] = native_last_error(sim.lib)
                    capture['events'] = self.raw.debug_rows(sim.lib)
                    stored = assembly_cache_document(binding, certificate, source, capture,
                        {'source': 'new_native_reference', 'runner_sha256': file_sha256(__file__)})
                    source, capture, source_rows, differences = validate_assembly_cache(stored, binding, certificate, reference)
                # Exclusive immutable publication. Existing/damaged records are
                # never replaced or silently rerun,even after a prior failure.
                reference_artifact = write_assembly_artifact(self.directory, cache_cid, cache_label, stored)
                if check['reference_cache']['imported']:
                    self.assembly_cache_imported += 1
                else:
                    self.assembly_cache_created += 1
            check['reference_validation'] = differences
            check['reference_certified'] = all(value is None for value in differences.values())
            check['reference_result_sha256'] = hashlib.sha256(bytes.fromhex(capture['result_abi_hex'])).hexdigest()
            check['reference_events_sha256'] = json_sha256(capture['events'])
            check['reference_phases_sha256'] = json_sha256(normalized_snapshots(capture['snapshots']))
            require(check['reference_certified'], 'Assembly diagnostic changed fixed production/reference witness')
            require(self.candidate_assembly_error is None, self.candidate_assembly_error)
            candidate_rows = canonical_assembly_rows(self.candidate_assembly_rows)
            check['first_difference'] = assembly_rows_first_difference(source_rows, candidate_rows)
            check['canonical_sha256'] = {'reference': stored['assembly_reference_cache']['canonical_sha256'],
                                        'candidate': json_sha256(candidate_rows)}
            check['passed'] = check['first_difference'] is None
        except (OSError, ValueError, RuntimeError, AttributeError, KeyError, TypeError) as error:
            check.update(error=str(error), error_type=type(error).__name__)
        for label, document in (('candidate', self.candidate_assembly_rows), ('reference', source)):
            if document is not None:
                stored = dict(document)
                if label == 'reference': stored['published_witness'] = capture
                artifact = reference_artifact if label == 'reference' and reference_artifact else write_assembly_artifact(self.args.out, cid, label, stored)
                check[label + '_rows'] = {'count': document.get('count'), 'status': document.get('status'),
                    'phase_mask': document.get('phase_mask'),
                    'artifact': artifact}
        check['new_reference_native_battles'] = self.assembly_calls - before_calls
        return check

    def reference(self, cid, fx, paths, prepared, below_master, rng_state, *, options=None):
        binding = {"case_id": cid, "fixture_sha256": json_sha256(fx), "dlls": self.dlls,
            "dependencies": self.dependencies,
            "producer_ast_sha256": json_sha256(self.runner_audit['producer_ast']),
            "registered_item_ids_sha256": self.registry_sha256,
            "source_inputs": {str(path.resolve()): file_sha256(path) for path in paths},
            "packed": [self.raw.packed(side) for side in prepared],
            "options_abi_hex": bytes(self._options(fx, below_master, rng_state, options=options)).hex(),
            "replay_initial": fx.get("replay_initial")}
        key = json_sha256(binding)
        require(re.fullmatch(r"[A-Za-z0-9_.-]+", cid) is not None, "Unsafe cache case id")
        path = self.directory / f"{cid}--{key}.json"
        matches = [path] if path.exists() else []
        if not matches:
            # Only inspect this case's immutable prior records. Never select a
            # successful result by outcome; equality is entirely input/identity.
            for prior in sorted(self.directory.glob(f'{cid}--*.json')):
                cached_binding = json.loads(prior.read_bytes()).get('binding', {})
                dependencies = dict(cached_binding.get('dependencies', {}))
                prior_runner = dependencies.pop(str(Path(__file__).resolve()), None)
                normalized = dict(cached_binding, dependencies=dependencies)
                if prior_runner == PRIOR_RUNNER_SHA256:
                    normalized['producer_ast_sha256'] = json_sha256(PRIOR_PRODUCER_AST)
                if normalized == binding:
                    require(prior_runner == PRIOR_RUNNER_SHA256 and file_sha256(prior) == PRIOR_CACHE_SHA256 and
                            self.runner_audit['prior_default_producer_ast_verified'],
                            'Prior reference producer/cache is not the audited 870f evidence')
                    matches.append(prior)
        require(len(matches) <= 1, 'Ambiguous matching raw reference artifacts')
        if matches:
            path = matches[0]
            def pairs(entries):
                out = {}
                for name, value in entries:
                    require(name not in out, "Duplicate cache JSON key")
                    out[name] = value
                return out
            cached = json.loads(path.read_bytes(), object_pairs_hook=pairs,
                                parse_constant=lambda value: require(False, "Nonfinite cache JSON"))
            original_binding = cached['binding']
            normalized = dict(original_binding)
            dependencies = dict(normalized['dependencies'])
            prior_runner = dependencies.pop(str(Path(__file__).resolve()), None)
            normalized['dependencies'] = dependencies
            compatibility = None
            if prior_runner is not None:
                require(prior_runner == PRIOR_RUNNER_SHA256 and file_sha256(path) == PRIOR_CACHE_SHA256 and
                        self.runner_audit['prior_default_producer_ast_verified'], 'Unaudited prior runner reference')
                normalized['producer_ast_sha256'] = json_sha256(PRIOR_PRODUCER_AST)
                compatibility = {'audited_prior_runner_sha256': prior_runner, 'prior_cache_sha256': file_sha256(path),
                    'prior_default_producer_ast_verified': True, 'old_artifact_unchanged': True}
            require(cached["schema"] == 1 and cached["cache_key"] == json_sha256(original_binding) and
                    normalized == binding, "Reference cache binding differs")
            require(cached["raw_sha256"] == json_sha256(cached["raw"]), "Reference cache raw hash differs")
            self.validate_reference(cached["raw"])
            self.remember_assembly_certificate(cid, path, binding, cached)
            self.hits += 1
            return cached["raw"], {"path": str(path), "sha256": file_sha256(path), "reused": True,
                                   'runner_audit': self.runner_audit, 'compatibility': compatibility}
        captures = {}
        try:
            for name in ("production", "oracle"):
                runtime_resource_guard()
                sim = self.simulator(name)
                result = run_cpp_fixture(sim, fx, paths[-2], paths[-1], fx["native_activation_order"],
                                         below_master, rng_state, prepared=prepared, options=options)
                self.reference_calls += 1
                captures[name] = {"result_abi_hex": bytes(result).hex(),
                    "timed_out": int(result.timed_out), "formal_ev_capped": int(result.formal_ev_capped)}
                captures[name]["snapshots"] = self.observer.read_snapshots(sim.lib) if name == "oracle" else None
                captures[name]["loaded"] = loaded_identity(sim.lib, self.dlls[name]["path"])
                captures[name]["last_error"] = native_last_error(sim.lib)
                captures[name]["events"] = self.raw.debug_rows(sim.lib)
            self.validate_reference(captures)
        except (ValueError, RuntimeError) as error:
            raise ReferenceFailure(str(error), captures) from error
        cached = {"schema": 1, "cache_key": key, "binding": binding, "raw": captures,
                  "raw_sha256": json_sha256(captures), "diagnostic_only": True,
                  "reference_native_battles": 2, "timing_samples": 0, 'runner_audit': self.runner_audit}
        with path.open("x", encoding="utf8", newline="\n") as stream:
            json.dump(cached, stream, ensure_ascii=False, indent=1, allow_nan=False)
            stream.write("\n")
        self.created += 1
        self.remember_assembly_certificate(cid, path, binding, cached)
        return captures, {"path": str(path), "sha256": file_sha256(path), "reused": False,
                          'runner_audit': self.runner_audit, 'compatibility': None}

    @staticmethod
    def _options(fx, below_master, rng_state, *, options=None):
        from backpack_native.sim import NativeSimulator as InstalledSimulator
        return InstalledSimulator.make_options(None, **(
            fixture_options(fx, below_master, rng_state) if options is None else options))

    def validate_reference(self, captures):
        for name in ("production", "oracle"):
            row = captures[name]
            require(row["loaded"] == self.dlls[name], f"Cached {name} loaded identity differs")
            require(len(bytes.fromhex(row["result_abi_hex"])) == 400, "Reference result is not 400B")
            require(row["last_error"] is None or row["last_error"] >= 0, f"{name} rejected replay")
            require(not row["timed_out"] and not row["formal_ev_capped"], f"{name} capped replay")
            require(row["events"], f"Empty {name} event observation")
        require(captures["production"]["result_abi_hex"] == captures["oracle"]["result_abi_hex"],
                "Diagnostic oracle changed production 400B result")
        require(captures["production"]["events"] == captures["oracle"]["events"],
                "Diagnostic oracle changed complete production debug lines/origins")
        validate_snapshots(captures["oracle"]["snapshots"])


def compare_native_case(sim, gem_origin, item_origin, args, fx, cid):
    rec = {"caseId": cid, "category": "missing_product", "missing_fields": [], "notes": []}
    original = args.original_dir / cid
    inputs = Path(args.fights_root) / cid
    path = original / "events.json"
    lineup_path = original / "lineups.json"
    proof = original / "reference_manifest.json"
    player_path = Path(args.align_root) / "lineups" / f"oracle_{cid}_player.json"
    opponent_path = Path(args.align_root) / "lineups" / f"oracle_{cid}_opponent.json"
    for required in (path, lineup_path, proof, original / "boundaries.json", inputs / "lineups.json",
                     inputs / "rng_state.txt", player_path, opponent_path):
        if not required.is_file():
            rec["notes"].append(str(required))
    if rec["notes"]:
        return rec
    event_bytes = path.read_bytes()
    doc = json.loads(event_bytes)
    lineup = json.loads(lineup_path.read_bytes())
    prepared = json.loads((inputs / "lineups.json").read_bytes())
    boundaries = json.loads((original / "boundaries.json").read_bytes())
    identity_fields = ("seed", "run_id", "round_id", "opp_run_id", "opp_round_id")
    rng_state = read_rng_state(inputs.parent, cid)
    order = fx.get("native_activation_order") or {}
    below_master = fx.get("below_master")
    controls = prepared["replay_controls"]
    original_controls = lineup["replay_controls"]
    util_time = (fx.get("replay_initial") or {}).get("util_time")
    original_rows, end = event_rows(doc)
    if (any(key not in doc or doc[key] != lineup.get(key) or doc[key] != prepared.get(key)
            for key in identity_fields)
            or int(doc["seed"]) != int(fx["seed"]) or int(doc["round_id"]) != int(fx["round_id"])
            or any(prepared[side] != lineup[side] for side in ("player", "opponent"))
            or rng_state != int(boundaries["prepare"]["state"]) & ((1 << 64) - 1)
            or controls["replay_initial"] != fx.get("replay_initial")
            or (util_time is not None and util_time != boundaries.get("combat_start", {}).get("util_time"))
            or controls["native_activation_order"] != order
            or any(sorted(order.get(side) or []) != list(range(len(fx[side]["items"])))
                   for side in ("player", "opponent"))
            or not isinstance(below_master, bool) or below_master != original_controls["below_master"]
            or float(fx["custom_health_multiplier"]) != float(original_controls["custom_health_multiplier"])
            or (args.below_master is not None and below_master != args.below_master)):
        rec["category"] = "input_mismatch"
        rec["notes"].append("Recording, prepared inputs or fixture disagree")
        return rec
    if end is None or len(doc["events"]) != doc["event_count"] or any(
            row["type"] in (111, 112) for row in original_rows):
        rec["category"] = "invalid_original_terminal"
        return rec
    reference_cache = getattr(args, "cache_context", None)
    prepared_sides, reference = None, None
    if reference_cache is not None:
        try:
            prepared_sides = prepare_cpp_fixture(sim, fx, player_path, opponent_path, order)
            source_paths = [path, lineup_path, proof, original / "boundaries.json",
                            inputs / "lineups.json", inputs / "rng_state.txt", player_path, opponent_path]
            reference, rec["reference_cache"] = reference_cache.reference(
                cid, fx, source_paths, prepared_sides, below_master, rng_state)
        except (ValueError, RuntimeError) as error:
            rec["category"] = "reference_invalid"
            rec["notes"].append(str(error))
            if isinstance(error, ReferenceFailure):
                rec["reference_failure_raw"] = error.raw
            return rec
    if getattr(args, "runtime_data", None) is not None:
        runtime_resource_guard()
    started = time.perf_counter()
    result = run_cpp_fixture(sim, fx, player_path, opponent_path, order, below_master, rng_state,
                             prepared=prepared_sides)
    snapshots, snapshot_error = None, None
    if reference_cache is not None:
        try:
            snapshots = reference_cache.read_candidate(sim)
        except (ValueError, RuntimeError) as error:
            snapshot_error = str(error)
    rec["wall_s"] = time.perf_counter() - started
    if reference_cache is not None:
        rec["candidate_result_abi_hex"] = bytes(result).hex()
        rec["reference_result_abi_hex"] = reference["production"]["result_abi_hex"]
        rec["result_400B_first"] = result_first_difference(
            rec["reference_result_abi_hex"], rec["candidate_result_abi_hex"])
        rec["candidate_snapshots"] = snapshots
        rec["phase_check"] = {"executed": False, "passed": None,
                              "reason": "candidate_has_no_observation_interface"}
        if reference_cache.candidate_observed:
            rec["phase_check"] = {"executed": True, "passed": False,
                                  "reason": "candidate_phase_validation_pending"}
        if snapshot_error is not None:
            rec["phase_check"]["validation_error"] = snapshot_error
    native_error = getattr(sim.lib,"gd_sim_last_error",None)
    if native_error is not None:
        native_error.argtypes=[];native_error.restype=ctypes.c_int32
        rec["native_last_error"]=native_error()
        if rec["native_last_error"] < 0:
            rec["category"]="native_rejected"
            rec["notes"].append(f"Candidate rejected input/execution: {rec['native_last_error']}")
            return rec
    if result.timed_out or result.formal_ev_capped or rec["wall_s"] > args.timeout:
        rec["category"] = "timeout"
        return rec
    lines = native_debug_lines(sim.lib)
    expected = [CE.py_row_canonical(row) for row in original_rows]
    canonical_cpp = canonical_parent_indices(lines)
    first = first_tuple_difference(canonical_cpp, canonical_parent_indices(expected))
    missing, gem_first = compare_gem_origins(gem_origin, lines, {"original": original_rows})
    winner = "player" if result.player_wins else "opponent"
    rec["winner"] = {"cpp": winner, "original": doc["winner"]}
    rec["winner_match"] = winner == doc["winner"]
    expected_end = 111 if result.player_wins else 112
    terminal_tick = round(float(result.combat_time) * 60)
    rec["natural_ending_match"] = (end["type"] == expected_end
                                   and round(float(end["timestamp"]) * 60) == terminal_tick
                                   and round(float(doc["combat_time"]) * 60) == terminal_tick)
    rec["events_cpp_vs_original"] = {
        "rows_cpp": len(lines), "rows_original": len(expected), "first_divergence": first,
        "cpp_row": lines[first] if first is not None and first < len(lines) else None,
        "original_row": expected[first] if first is not None and first < len(expected) else None,
    }
    rec["original_events_sha256"] = hashlib.sha256(event_bytes).hexdigest()
    rec["cpp_events_sha256"] = hashlib.sha256("\n".join(lines).encode("utf8")).hexdigest()
    rec["reference_manifest_sha256"] = hashlib.sha256(proof.read_bytes()).hexdigest()
    rec["strict_gem_first"] = gem_first
    rec["missing_fields"] = [f"{leg} gem identity" for leg in missing]
    item_first = None
    if item_origin is not None:
        missing_items, item_first = compare_item_origins(item_origin, canonical_cpp, original_rows)
        rec["strict_item_first"] = item_first
        rec["missing_fields"].extend(f"{leg} item identity" for leg in missing_items)
    if rec["missing_fields"]:
        rec["category"] = "missing_event_metadata"
    elif (first is None and gem_first is None and item_first is None
          and rec["winner_match"] and rec["natural_ending_match"]):
        rec["category"] = "pass"
    else:
        rec["category"] = "battle_semantic"
    if reference_cache is not None:
        expected_reference = reference["production"]
        try:
            candidate_events = reference_cache.raw.debug_rows(sim.lib)
            rec["candidate_raw_events"] = candidate_events
            rec["reference_raw_events_first"] = nested_first_difference(
                expected_reference["events"], candidate_events)
        except ValueError as error:
            rec["reference_raw_events_first"] = {"observation_error": str(error)}
        if snapshots is not None:
            rec["phase_check"] = {"executed": True, "passed": False, "first_difference": None}
            try:
                validate_snapshots(snapshots)
                phase_first = nested_first_difference(
                    normalized_snapshots(reference["oracle"]["snapshots"]), normalized_snapshots(snapshots))
                rec["phase_check"].update(passed=phase_first is None, first_difference=phase_first)
            except ValueError as error:
                rec["phase_check"]["validation_error"] = str(error)
        if (rec["result_400B_first"] is not None or rec["reference_raw_events_first"] is not None or
                rec["phase_check"]["passed"] is False):
            rec["category"] = "battle_semantic"
        if getattr(reference_cache, 'assembly_spec', None) is not None:
            rec['assembly_check'] = reference_cache.compare_assembly(
                cid, fx, source_paths, prepared_sides, below_master, rng_state, reference)
            if not rec['assembly_check']['passed']:
                rec['category'] = ('assembly_reference_invalid' if not rec['assembly_check']['reference_certified']
                    else 'assembly_observation_invalid' if 'error' in rec['assembly_check'] else 'assembly_semantic')
    return rec


def directed_keys(value, allowed, label, required=()):
    require(isinstance(value, dict), f"{label} must be an object")
    require(set(value) <= set(allowed) and set(required) <= set(value), f"Unknown/missing {label} fields")


def directed_path(value):
    require(isinstance(value, str) and value, "Expected explicit source path")
    path = Path(value)
    return (path if path.is_absolute() else ROOT / path).resolve()


DIRECTED_OPTION_TYPES = {
    'seed': 'bits', 'round_id': 'i32', 'below_master': 'bool',
    'custom_health_multiplier': 'f64', 'label_rng_enabled': 'bool',
    'native_activation_order': 'bool', 'reseed_after_player_character': 'bool',
    'formal_ev_gate': 'i32', 'max_ticks': 'i32', 'max_time': 'f64',
    'record_per_item': 'bool', 'rng_state': 'optional_bits',
}
DIRECTED_ITEM_TYPES = {
    'item_id': (0, 518), 'rotation': (-2147483648, 2147483647),
    'crafted': (-128, 127), 'storage': (-128, 127),
    'charge_frame_x': (-32768, 32767), 'charge_frame_y': (-32768, 32767),
    'n_sockets': (-32768, 8),
}
DIRECTED_SIDE_TYPES = {'char_class': 'class', **{key: 'f64' for key in
    ('health', 'stamina', 'base_max_stamina', 'regen', 'snapshot_stamina')}}


def directed_scalar(value, typ, label):
    if typ == 'bool':
        require(type(value) is bool, f"{label} requires bool")
    elif typ == 'f64':
        require(type(value) in (int, float), f"{label} requires a finite scalar")
        value = float(value)
        require(math.isfinite(value) and abs(value) <= 1e6, f"{label} outside finite business domain")
    elif typ == 'optional_bits' and value is None:
        pass
    else:
        require(type(value) is int, f"{label} requires integer")
        low, high = ((-2147483648, 2147483647) if typ == 'i32' else
                     (0, 6) if typ == 'class' else (-9223372036854775808, 18446744073709551615))
        require(low <= value <= high, f"{label} outside packed integer range")
    return value


def directed_options(spec, fx, rng_state):
    directed_keys(spec, ('from_prepared', 'overrides', 'values'), 'options')
    if 'values' in spec:
        require(set(spec) == {'values'}, 'options.values cannot be combined with inheritance')
        values = dict(spec['values'])
        require(set(values) == set(DIRECTED_OPTION_TYPES), 'options.values must specify all option fields')
    else:
        require(spec.get('from_prepared') is True, 'options must explicitly inherit or supply values')
        directed_keys(spec.get('overrides', {}), DIRECTED_OPTION_TYPES, 'option overrides')
        values = dict(max_ticks=20000, record_per_item=False,
                      **fixture_options(fx, fx['below_master'], rng_state))
        values.update(spec.get('overrides', {}))
    return {key: directed_scalar(values[key], typ, 'options.' + key)
            for key, typ in DIRECTED_OPTION_TYPES.items()}


def directed_replay(spec, fx):
    directed_keys(spec, ('from_prepared', 'value'), 'replay')
    if set(spec) == {'from_prepared'} and spec['from_prepared'] is True:
        initial = fx.get('replay_initial')
    else:
        require(set(spec) == {'value'}, 'replay must explicitly inherit or supply a value')
        initial = spec['value']
    if initial is not None:
        directed_keys(initial, ('activation_rng_state', 'idle_left', 'flickers', 'buff_state',
                               'engine_rng', 'native_scene_delays', 'util_time', 'host_rng_draws'),
                      'replay value', ('idle_left',))
    # Also rejects nonfinite JSON in any nested replay field; raw finite values
    # are then packed by the unchanged installed binding, not evaluated as code.
    json_sha256(initial)
    return initial


def set_directed_placement_count(item, count):
    """Write the actual ABI word, including the legacy binding's pad alias.

    ctypes permits arbitrary Python attributes on a Structure instance. Only
    a declared field descriptor can change the shared packed input's memory.
    This directed-input adapter does not replace either installed binding.
    """
    require(type(count) is int and 0 <= count <= 8,
            'Placement count requires an exact Int in0..8')
    require(isinstance(item, ctypes.Structure), 'Placement count needs a packed ctypes Structure')
    cls = type(item)
    fields = {row[0]: row[1] for row in cls._fields_ if len(row) == 2}
    name = 'n_placement_effects' if 'n_placement_effects' in fields else '_pad0'
    require(ctypes.sizeof(cls) == 96 and ctypes.alignment(cls) == 4 and
            fields.get(name) in (ctypes.c_uint16, ctypes.c_int16) and
            getattr(getattr(cls, name, None), 'offset', None) == 30 and
            getattr(getattr(cls, name, None), 'size', None) == 2,
            'Placement count descriptor differs from the frozen96B ABI word30')
    for field, offset, size in (('n_effects', 27, 1), ('n_sockets', 28, 2),
                                ('gems', 32, 32), ('effects', 64, 32)):
        descriptor = getattr(cls, field, None)
        require(getattr(descriptor, 'offset', None) == offset and
                getattr(descriptor, 'size', None) == size,
                'Packed item field layout differs: ' + field)
    require(fields.get('n_effects') is ctypes.c_uint8 and fields.get('n_sockets') is ctypes.c_int16,
            'Packed item count/socket field types differ')
    gems, effects = fields.get('gems'), fields.get('effects')
    require(isinstance(gems, type) and issubclass(gems, ctypes.Array) and
            gems._length_ == 8 and gems._type_ is ctypes.c_int32 and
            isinstance(effects, type) and issubclass(effects, ctypes.Array) and effects._length_ == 8,
            'Packed item arrays differ from the frozen ABI')
    effect = effects._type_
    require(issubclass(effect, ctypes.Structure) and ctypes.sizeof(effect) == 4 and
            effect._fields_ == [('trigger_type', ctypes.c_int16), ('stack_type', ctypes.c_int16)] and
            effect.trigger_type.offset == 0 and effect.stack_type.offset == 2,
            'Packed effect cells differ from the frozen two-Int16 ABI')
    setattr(item, name, count)
    raw = bytes(item)
    require(getattr(cls.from_buffer_copy(raw), name) == count and
            ctypes.c_uint16.from_buffer_copy(raw[30:32]).value == count,
            'Placement count did not persist in the actual ABI bytes')


def apply_directed_packed_overrides(packed, overrides):
    geometry_fields = ('occupied_off', 'n_occupied', 'collision_off', 'n_collision')
    affected_fields = ('n_affected_groups', 'affected_group_off')
    # Borrow only the original packer's authenticated same-side spans. Earlier
    # overrides cannot change the meaning of a later geometry source selector.
    geometry = [[(item.item_id, tuple(getattr(item, field) for field in geometry_fields))
                 for item in handle._items_buf[:handle.side.n_items]] for handle in packed]
    # Separate from occupied/collision geometry:copy only these two same-side
    # source span fields,and capture BEFORE any override can alter source kind
    # or affected spans. Missing fields remain usable by old selector-free pure
    # handles,but can never become a successful affected selector source.
    affected = [[(item.item_id, tuple(getattr(item, field, None) for field in affected_fields))
                 for item in handle._items_buf[:handle.side.n_items]] for handle in packed]
    original_placed = [[index for index,item in enumerate(handle._items_buf[:handle.side.n_items])
                        if not item.storage] for handle in packed]
    for override in overrides:
        directed_keys(override, ('side', 'item_index', 'expect_item_id', 'fields',
                                 'geometry_from_item_index', 'expect_geometry_item_id',
                                 'affected_from_item_index', 'expect_affected_item_id','effects','gems'), 'packed override',
                      ('side', 'item_index', 'expect_item_id', 'fields'))
        require(override['side'] in ('player', 'opponent'), 'Invalid packed side')
        side = 0 if override['side'] == 'player' else 1
        handle = packed[side]
        index = override['item_index']
        require(type(index) is int and 0 <= index < handle.side.n_items, 'Packed item index outside actual prefix')
        item = handle._items_buf[index]
        require(type(override['expect_item_id']) is int and item.item_id == override['expect_item_id'],
                'Directed item selector did not match expected source kind')
        directed_keys(override['fields'], DIRECTED_ITEM_TYPES, 'packed item fields')
        copy_geometry = 'geometry_from_item_index' in override
        copy_affected = 'affected_from_item_index' in override
        require(override['fields'] or copy_geometry or copy_affected or 'effects' in override or 'gems' in override, 'Empty packed override')
        require(copy_geometry == ('expect_geometry_item_id' in override),
                'Geometry copy requires both source index and expected source kind')
        if copy_geometry:
            source_index = override['geometry_from_item_index']
            require(type(source_index) is int and 0 <= source_index < handle.side.n_items,
                    'Geometry source index outside same-side actual prefix')
            source_kind, spans = geometry[side][source_index]
            require(type(override['expect_geometry_item_id']) is int and
                    source_kind == override['expect_geometry_item_id'], 'Geometry source kind differs')
            for field, value in zip(geometry_fields, spans):
                setattr(item, field, value)
        require(copy_affected == ('expect_affected_item_id' in override),
                'Affected copy requires both source index and expected source kind')
        if copy_affected:
            source_index = override['affected_from_item_index']
            require(type(source_index) is int and 0 <= source_index < handle.side.n_items,
                    'Affected source index outside same-side actual prefix')
            source_kind, spans = affected[side][source_index]
            require(type(override['expect_affected_item_id']) is int and
                    source_kind == override['expect_affected_item_id'], 'Affected source kind differs')
            require(all(type(value) is int for value in spans), 'Affected source span fields missing')
            for field, value in zip(affected_fields, spans):
                setattr(item, field, value)
        for field, value in override['fields'].items():
            low, high = DIRECTED_ITEM_TYPES[field]
            require(type(value) is int and low <= value <= high, f'Invalid packed item field {field}')
            setattr(item, field, value)
        if 'effects' in override:
            effects=override['effects']
            directed_keys(effects,('saved','placement'),'packed effects',('saved','placement'))
            require(all(isinstance(effects[key],list) for key in ('saved','placement')),'Effects require explicit lists')
            rows=effects['saved']+effects['placement']
            require(len(rows)<=8,'Packed effect capacity exceeded')
            for row in rows:
                require(isinstance(row,list) and len(row)==2 and
                        all(type(value) is int and -32768<=value<=32767 for value in row),
                        'Effect row requires two signed int16 values')
            item.n_effects=len(effects['saved'])
            set_directed_placement_count(item,len(effects['placement']))
            for index,(trigger,stack) in enumerate(rows):
                item.effects[index].trigger_type=trigger;item.effects[index].stack_type=stack
        if 'gems' in override:
            gems=override['gems']
            require(isinstance(gems,list) and len(gems)<=8 and
                    all(type(kind) is int and -1<=kind<=518 for kind in gems),
                    'Gem slots require an explicit list of at most eight kind IDs or -1 holes')
            item.n_gems=len(gems)
            for slot in range(8):item.gems[slot]=gems[slot] if slot<len(gems) else -1
    # Packed activation indices address the COMPACT placed prefix. Preserve
    # the source order by identity when a directed fixture moves tops into or
    # out of storage;never leave stale pre-edit indices or invent new turns.
    for handle,before in zip(packed,original_placed):
        after=[index for index,item in enumerate(handle._items_buf[:handle.side.n_items]) if not item.storage]
        if before==after:continue
        old=list(handle.side.activation_order[:handle.side.n_activation_order])
        require(all(0<=index<len(before) for index in old),'Original directed activation index outside placed prefix')
        compact={source:index for index,source in enumerate(after)}
        order=[compact[before[index]] for index in old if before[index] in compact]
        handle._ao_buf=(ctypes.c_int32*max(1,len(order)))(*order)
        handle.side.activation_order=handle._ao_buf
        handle.side.n_activation_order=len(order)


def prepare_directed_case(sim, spec):
    directed_keys(spec, ('fixture_id', 'source_case_id', 'change_description', 'prepared',
                         'packed_overrides', 'side_overrides', 'options', 'replay'),
                  'directed fixture', ('fixture_id', 'source_case_id', 'change_description',
                                       'prepared', 'options', 'replay'))
    for key in ('fixture_id', 'source_case_id'):
        require(isinstance(spec[key], str) and re.fullmatch(r'[A-Za-z0-9_.-]+', spec[key]) is not None
                and spec[key] not in ('.', '..'), f'Invalid {key}')
    require(isinstance(spec['change_description'], str) and spec['change_description'].strip(),
            'Directed fixture requires a concrete change description')
    source = spec['prepared']
    directed_keys(source, ('cases_json', 'fights_root', 'align_root'), 'prepared source',
                  ('cases_json', 'fights_root', 'align_root'))
    cases_path = directed_path(source['cases_json'])
    fights = directed_path(source['fights_root']) / spec['source_case_id']
    align = directed_path(source['align_root']) / 'lineups'
    player = align / ('oracle_' + spec['source_case_id'] + '_player.json')
    opponent = align / ('oracle_' + spec['source_case_id'] + '_opponent.json')
    # Suite path/hash and human change descriptions belong to the run's audit,
    # not this fixture's native-input identity. Adding another suite row must
    # not force unchanged reference inputs to run again.
    paths = [cases_path, fights / 'lineups.json', fights / 'rng_state.txt', player, opponent]
    require(all(path.is_file() for path in paths), 'Missing directed prepared input file')
    cases = json.loads(cases_path.read_bytes())['cases']
    matches = [case for case in cases if case['case_id'] == spec['source_case_id']]
    require(len(matches) == 1, 'Source case must identify exactly one prepared fixture')
    # Round-trip creates an owned JSON value: no mutation of another fixture's
    # source/replay, and no evaluation of fixture text.
    fx = json.loads(json.dumps(matches[0], allow_nan=False))
    prepared = json.loads((fights / 'lineups.json').read_bytes())
    require(all(prepared[key] == fx[key] for key in ('seed', 'round_id')), 'Prepared source identity differs')
    controls = prepared['replay_controls']
    require(controls['native_activation_order'] == fx['native_activation_order'] and
            controls['replay_initial'] == fx.get('replay_initial'), 'Prepared replay controls differ')
    order = fx['native_activation_order']
    require(all(sorted(order[side]) == list(range(len(fx[side]['items']))) for side in ('player', 'opponent')),
            'Prepared activation order is not a complete permutation')
    rng_state = read_rng_state(fights.parent, spec['source_case_id'])
    require(rng_state is not None, 'Prepared RNG state missing')
    # The only pack_side calls for this fixture. All three DLLs borrow these
    # same live handles, including unchanged geometry and replay source.
    packed = prepare_cpp_fixture(sim, fx, player, opponent, order)
    apply_directed_packed_overrides(packed, spec.get('packed_overrides', []))
    for override in spec.get('side_overrides', []):
        directed_keys(override, ('side', 'fields'), 'side override', ('side', 'fields'))
        require(override['side'] in ('player', 'opponent'), 'Invalid side override')
        side = packed[0 if override['side'] == 'player' else 1].side
        directed_keys(override['fields'], DIRECTED_SIDE_TYPES, 'packed side fields')
        require(override['fields'], 'Empty side override')
        for field, value in override['fields'].items():
            setattr(side, field, directed_scalar(value, DIRECTED_SIDE_TYPES[field], 'side.' + field))
    options = directed_options(spec['options'], fx, rng_state)
    fx['replay_initial'] = directed_replay(spec['replay'], fx)
    return fx, paths, packed, options


def compare_directed_case(sim, context, args, spec):
    rec = {'fixture_id': spec.get('fixture_id'), 'source_case_id': spec.get('source_case_id'),
           'change_description': spec.get('change_description'), 'category': 'directed_invalid',
           'fixture_specification': spec,
           'whole_corpus_case': False, 'whole_corpus_cases': 0, 'timing_samples': 0}
    try:
        fx, paths, packed, options = prepare_directed_case(sim, spec)
        rec['actual_input'] = {'packed': [context.raw.packed(side) for side in packed],
            'options_abi_hex': bytes(sim.make_options(**options)).hex(),
            'options': options, 'replay_initial': fx.get('replay_initial')}
        rec['actual_input_sha256'] = json_sha256(rec['actual_input'])
        reference, rec['reference_cache'] = context.reference(
            spec['fixture_id'], fx, paths, packed, options['below_master'], options['rng_state'], options=options)
        rec['reference_result_abi_hex'] = reference['production']['result_abi_hex']
        runtime_resource_guard()
        started = time.perf_counter()
        result = run_cpp_fixture(sim, fx, paths[-2], paths[-1], fx['native_activation_order'],
            options['below_master'], options['rng_state'], prepared=packed, options=options)
        rec['candidate_result_abi_hex'] = bytes(result).hex()
        rec['phase_check'] = {'executed': context.candidate_observed, 'passed': False,
                              'reason': 'candidate_has_no_observation_interface' if not context.candidate_observed else None}
        # First DLL observation, before error/events/identity calls.
        snapshots = context.read_candidate(sim)
        rec['candidate_snapshots'] = snapshots
        rec['wall_s'] = time.perf_counter() - started
        rec['native_last_error'] = native_last_error(sim.lib)
        if rec['native_last_error'] is not None and rec['native_last_error'] < 0:
            rec['category'] = 'native_rejected'
            return rec
        if result.timed_out or result.formal_ev_capped or rec['wall_s'] > args.timeout:
            rec['category'] = 'timeout'
            return rec
        rec['result_400B_first'] = result_first_difference(rec['reference_result_abi_hex'], rec['candidate_result_abi_hex'])
        rec['candidate_raw_events'] = context.raw.debug_rows(sim.lib)
        rec['raw_events_first'] = nested_first_difference(reference['production']['events'], rec['candidate_raw_events'])
        if snapshots is not None:
            validate_snapshots(snapshots)
            difference = nested_first_difference(normalized_snapshots(reference['oracle']['snapshots']),
                                                 normalized_snapshots(snapshots))
            rec['phase_check'].update(passed=difference is None, first_difference=difference)
        # Directed admission explicitly requires all three channels. A candidate
        # without observation exports is reported incomplete, never phase-pass.
        rec['category'] = ('phase_not_run' if snapshots is None else
            'pass' if rec['result_400B_first'] is None and rec['raw_events_first'] is None and
                      rec['phase_check']['passed'] else 'battle_semantic')
        if getattr(context, 'assembly_spec', None) is not None:
            rec['assembly_check'] = context.compare_assembly(spec['fixture_id'], fx, paths, packed,
                options['below_master'], options['rng_state'], reference, options=options)
            if not rec['assembly_check']['passed']:
                rec['category'] = ('assembly_reference_invalid' if not rec['assembly_check']['reference_certified']
                    else 'assembly_observation_invalid' if 'error' in rec['assembly_check'] else 'assembly_semantic')
    except ReferenceFailure as error:
        rec.update(category='reference_invalid', error=str(error), reference_failure_raw=error.raw)
    except (ValueError, RuntimeError, KeyError, TypeError) as error:
        rec.update(error=str(error), error_type=type(error).__name__)
        if 'candidate_result_abi_hex' in rec:
            rec['category'] = 'candidate_observation_invalid'
    return rec


def run_directed(args):
    path = args.directed_fixtures.resolve()
    document = json.loads(path.read_bytes())
    directed_keys(document, ('schema', 'fixtures'), 'directed document', ('schema', 'fixtures'))
    require(type(document['schema']) is int and document['schema'] == 1 and
            isinstance(document['fixtures'], list) and document['fixtures'],
            'Expected schema1 nonempty directed fixture list')
    ids = [row['fixture_id'] for row in document['fixtures']]
    require(all(isinstance(key, str) and re.fullmatch(r'[A-Za-z0-9_.-]+', key) and key not in ('.', '..')
                for key in ids) and len(ids) == len(set(ids)), 'Directed fixture IDs must be unique safe names')
    out = Path(args.out)
    require(not out.exists() or not any(out.iterdir()), 'Directed validation requires a new empty output scope')
    out.mkdir(parents=True, exist_ok=True)
    plan = {'schema': 1, 'reference_mode': 'directed-native-only', 'directed_fixtures': len(ids),
        'whole_corpus_cases': 0, 'fixture_file': str(path), 'fixture_sha256': file_sha256(path),
        'candidate_sha256': file_sha256(args.dll), 'production_sha256': file_sha256(args.reference_dll),
        'oracle_sha256': file_sha256(args.oracle_dll), 'runtime_sha256': file_sha256(args.runtime_data),
        'runner_sha256': file_sha256(__file__), 'fixture_ids': ids, 'timing_samples': 0,
        'raw_reference_contract': 'modified input -> actual production400B/events + validated diagnostic six-phase witness',
        'original_recording_is_modified_fixture_truth': False}
    if getattr(args, 'assembly_reference_dll', None) is not None:
        plan['assembly_reference'] = assembly_reference_identity(args.assembly_reference_dll,
            getattr(args,'assembly_reference_gate',None),
            observer_variant=getattr(args,'assembly_observer_variant','strict-v1'))
    with (out / 'plan.json').open('x', encoding='utf8') as stream:
        json.dump(plan, stream, ensure_ascii=False, indent=1, allow_nan=False)
    runtime_resource_guard()
    from backpack_native.sim import NativeSimulator as InstalledSimulator
    sim = InstalledSimulator(lib_path=args.dll, runtime_path=args.runtime_data)
    context = ReferenceCache(args, sim)
    records = []
    for spec in document['fixtures']:
        rec = compare_directed_case(sim, context, args, spec)
        with (out / (spec['fixture_id'] + '.json')).open('x', encoding='utf8') as stream:
            json.dump(rec, stream, ensure_ascii=False, indent=1, allow_nan=False)
        records.append(rec)
        print(json.dumps({'fixture_id': spec['fixture_id'], 'category': rec['category']}, ensure_ascii=False), flush=True)
    summary = {'reference_mode': 'directed-native-only', 'total': len(records),
        'passed': sum(row['category'] == 'pass' for row in records), 'whole_corpus_cases': 0,
        'category': {key: sum(row['category'] == key for row in records) for key in sorted({r['category'] for r in records})},
        'reference_cache': {'hits': context.hits, 'created': context.created,
                            'new_reference_native_battles': context.reference_calls},
        'candidate_loaded': context.candidate_identity, 'runner_sha256': plan['runner_sha256'],
        'phase_checks_executed': sum(r.get('phase_check', {}).get('executed') is True for r in records),
        'phase_checks_passed': sum(r.get('phase_check', {}).get('passed') is True for r in records),
        'timing_samples': 0, 'performance_acceptance': False}
    summary.update(assembly_summary(context, records))
    with (out / 'summary.json').open('x', encoding='utf8') as stream:
        json.dump(summary, stream, ensure_ascii=False, indent=1, allow_nan=False)
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    return 0 if summary['passed'] == len(records) else 1


def prepared_corpus_jobs(path):
    """Read explicit original-corpus partitions; never select cases by outcome."""
    def pairs(entries):
        value = {}
        for key, item in entries:
            require(key not in value, 'Duplicate prepared jobs JSON key')
            value[key] = item
        return value

    def read(path):
        return json.loads(path.read_bytes(), object_pairs_hook=pairs,
                          parse_constant=lambda value: require(False, 'Nonfinite prepared jobs JSON'))

    def safe_id(value):
        return (isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', value)
                and value.lower() not in {'plan', 'summary'}
                and value.split('.', 1)[0].upper() not in
                {'CON', 'PRN', 'AUX', 'NUL', *(f'COM{i}' for i in range(1, 10)),
                 *(f'LPT{i}' for i in range(1, 10))})

    path = Path(path).resolve()
    document = read(path)
    directed_keys(document, ('schema', 'jobs'), 'prepared corpus document', ('schema', 'jobs'))
    require(type(document['schema']) is int and document['schema'] == 1 and
            isinstance(document['jobs'], list) and document['jobs'], 'Expected schema1 nonempty jobs')
    seen, jobs = set(), []
    for index, spec in enumerate(document['jobs']):
        directed_keys(spec, ('cases_json', 'fights_root', 'align_root', 'original_dir', 'case_ids'),
                      'prepared corpus job',
                      ('cases_json', 'fights_root', 'align_root', 'original_dir', 'case_ids'))
        locations = {key: directed_path(spec[key]) for key in
                     ('cases_json', 'fights_root', 'align_root', 'original_dir')}
        require(locations['cases_json'].is_file(), 'Missing prepared cases JSON')
        require(all(locations[key].is_dir() for key in ('fights_root', 'align_root', 'original_dir')),
                'Missing explicit prepared corpus directory')
        require(locations['original_dir'] not in (locations['fights_root'], locations['align_root']),
                'Original recording root must be independent of prepared roots')
        ids = spec['case_ids']
        require(isinstance(ids, list) and ids and all(safe_id(cid) for cid in ids),
                'Expected nonempty explicit safe case_ids')
        folded = {cid.casefold() for cid in ids}
        require(len(folded) == len(ids) and not seen.intersection(folded),
                'Prepared corpus case IDs must be globally unique')
        manifest = read(locations['cases_json'])
        require(isinstance(manifest, dict) and isinstance(manifest.get('cases'), list),
                'Prepared cases JSON requires a cases array')
        cases, manifest_ids = {}, set()
        for fixture in manifest['cases']:
            require(isinstance(fixture, dict) and safe_id(fixture.get('case_id')),
                    'Invalid prepared manifest case_id')
            cid = fixture['case_id']
            require(cid.casefold() not in manifest_ids, 'Duplicate case_id in prepared manifest')
            manifest_ids.add(cid.casefold())
            cases[cid] = fixture
        require(all(cid in cases for cid in ids), 'Requested case missing from prepared manifest')
        seen.update(folded)
        jobs.append({'index': index, 'paths': locations, 'case_ids': ids,
                     'cases': {cid: cases[cid] for cid in ids},
                     'cases_sha256': file_sha256(locations['cases_json'])})
    return jobs


class PreparedCorpusReferenceCache(ReferenceCache):
    """Reuse the raw proof path, with at most one load attempt per reference."""
    def __init__(self, args, candidate):
        self.initialization_attempts = {}
        super().__init__(args, candidate)

    def simulator(self, name):
        if name in self.loaded:
            return self.loaded[name]
        require(name not in self.initialization_attempts, 'Reference initialization already failed: ' + name)
        self.initialization_attempts[name] = 1
        return super().simulator(name)


def prepared_corpus_summary(records, requested, context):
    """Describe the explicit requested set, without issuing a full-corpus certificate."""
    def checked(row):
        return 'result_400B_first' in row

    passed = sum(row['category'] == 'pass' for row in records)
    return {'reference_mode': 'prepared-corpus-native-only', 'total_requested': requested,
        'total': len(records), 'passed': passed,
        'status': 'passed' if len(records) == requested and passed == requested else 'failed',
        'category': {key: sum(row['category'] == key for row in records)
                     for key in sorted({row['category'] for row in records})},
        'whole_corpus_cases': len(records), 'whole_corpus_cases_passed': passed,
        'coverage_scope': 'subset' if requested < 2604 else 'explicit_prepared_cases',
        'corpus_denominator': 2604, 'full_2604_certificate': False,
        'coverage_note': 'Only the explicit case IDs are checked. Complete requested-set success does not authenticate the canonical 2604 membership.',
        'result_400B_checks_executed': sum(checked(row) for row in records),
        'result_400B_checks_passed': sum(checked(row) and row['result_400B_first'] is None for row in records),
        'raw_event_checks_executed': sum('reference_raw_events_first' in row for row in records),
        'raw_event_checks_passed': sum('reference_raw_events_first' in row and
                                      row['reference_raw_events_first'] is None for row in records),
        'phase_checks_executed': sum(row.get('phase_check', {}).get('executed') is True for row in records),
        'phase_checks_passed': sum(row.get('phase_check', {}).get('passed') is True for row in records),
        'phase_checks_not_run': requested - sum(row.get('phase_check', {}).get('executed') is True for row in records),
        'candidate_completed_native_battles': sum('candidate_result_abi_hex' in row for row in records),
        'strict_item_origins': True, 'strict_gem_origins': True,
        'reference_cache': {'path': str(context.directory), 'hits': context.hits, 'created': context.created,
            'new_reference_native_battles': context.reference_calls,
            'reference_initialization_attempts': dict(context.initialization_attempts),
            'reference_libraries_loaded': sorted(context.loaded)},
        'candidate_loaded': context.candidate_identity, 'candidate_initializations': 1,
        'candidate_initialization_attempts': 1,
        'candidate_observation_available': context.candidate_observed,
        'native_call_count_basis': 'Completed binding run_one calls; malformed inputs rejected before the DLL are not battles.',
        'timing_samples': 0, 'performance_acceptance': False, **assembly_summary(context, records)}


def run_prepared_corpus_jobs(args):
    require(args.native_only and args.runtime_data is not None and
            all(value is not None for value in (args.reference_dll, args.oracle_dll, args.reference_cache)),
            'Prepared corpus jobs require native-only/runtime/reference/oracle/cache')
    require(type(args.timeout) is int and args.timeout > 0, 'Expected positive per-case timeout')
    jobs = prepared_corpus_jobs(args.prepared_corpus_jobs)
    requested = sum(len(job['case_ids']) for job in jobs)
    out = Path(args.out).resolve()
    require(not out.exists(), 'Prepared corpus validation requires a new output scope')
    out.mkdir(parents=True)
    job_audit = [{'job_index': job['index'], **{key: str(path) for key, path in job['paths'].items()},
                  'cases_sha256': job['cases_sha256'], 'case_ids': job['case_ids']} for job in jobs]
    plan = {'schema': 1, 'reference_mode': 'prepared-corpus-native-only', 'jobs': job_audit,
        'jobs_file': str(args.prepared_corpus_jobs.resolve()),
        'jobs_sha256': file_sha256(args.prepared_corpus_jobs),
        'candidate_sha256': file_sha256(args.dll), 'production_sha256': file_sha256(args.reference_dll),
        'oracle_sha256': file_sha256(args.oracle_dll), 'runtime_sha256': file_sha256(args.runtime_data),
        'runner_sha256': file_sha256(__file__), 'producer_audit': producer_audit(),
        'total_requested': requested, 'strict_item_origins': True, 'strict_gem_origins': True,
        'timing_samples': 0, 'performance_acceptance': False, 'admission_filter_used': False,
        'suite_identity_policy': 'Jobs/suite and complete fixtures-file hashes are audit-only. Per-case raw cache binding is unchanged.'}
    if getattr(args, 'assembly_reference_dll', None) is not None:
        plan['assembly_reference'] = assembly_reference_identity(args.assembly_reference_dll,
            getattr(args,'assembly_reference_gate',None),
            observer_variant=getattr(args,'assembly_observer_variant','strict-v1'))
    with (out / 'plan.json').open('x', encoding='utf8') as stream:
        json.dump(plan, stream, ensure_ascii=False, indent=1, allow_nan=False)
    started = time.perf_counter()
    sim = None
    try:
        runtime_resource_guard()
        from backpack_native.sim import NativeSimulator as InstalledSimulator
        sim = InstalledSimulator(lib_path=args.dll, runtime_path=args.runtime_data)
        context = PreparedCorpusReferenceCache(args, sim)
        require(context.candidate_observed, 'Prepared corpus jobs require the candidate six-phase observation exports')
    except (OSError, ValueError, RuntimeError, AttributeError) as error:
        failed = {'reference_mode': plan['reference_mode'], 'initialized': False, 'status': 'failed',
            'total_requested': requested, 'total': 0, 'passed': 0, 'whole_corpus_cases': 0,
            'whole_corpus_cases_passed': 0, 'candidate_initializations': int(sim is not None),
            'candidate_initialization_attempts': 1, 'candidate_completed_native_battles': 0,
            'result_400B_checks_executed': 0, 'result_400B_checks_passed': 0,
            'raw_event_checks_executed': 0, 'raw_event_checks_passed': 0,
            'phase_checks_executed': 0, 'phase_checks_passed': 0, 'phase_checks_not_run': requested,
            'reference_cache': {'path': str(args.reference_cache.resolve()), 'hits': 0, 'created': 0,
                                'new_reference_native_battles': 0, 'reference_initialization_attempts': {},
                                'reference_libraries_loaded': []},
            'category': {'initialization_failure': 1}, 'error_type': type(error).__name__, 'error': str(error),
            'runner_sha256': plan['runner_sha256'], 'plan_sha256': file_sha256(out / 'plan.json'),
            'full_2604_certificate': False, 'timing_samples': 0, 'performance_acceptance': False}
        with (out / 'summary.json').open('x', encoding='utf8') as stream:
            json.dump(failed, stream, ensure_ascii=False, indent=1, allow_nan=False)
        print(json.dumps(failed, ensure_ascii=False), flush=True)
        return 2
    gem_origin, item_origin = sim.lib.gd_sim_dbg_event_gem_origin, sim.lib.gd_sim_dbg_event_item_origin
    records = []
    for job in jobs:
        case_args = argparse.Namespace(**{**vars(args), **job['paths'], 'cache_context': context,
                                         'strict_gem_origins': True, 'strict_item_origins': True})
        for cid in job['case_ids']:
            try:
                rec = compare_native_case(sim, gem_origin, item_origin, case_args, job['cases'][cid], cid)
            except (OSError, ValueError, RuntimeError, KeyError, TypeError, AttributeError) as error:
                rec = {'caseId': cid, 'category': 'input_or_execution_error', 'missing_fields': [],
                       'notes': [str(error)], 'error_type': type(error).__name__}
            rec['prepared_corpus_source'] = {key: value for key, value in job_audit[job['index']].items()
                                             if key != 'case_ids'}
            rec['whole_corpus_case'] = True
            with (out / (cid + '.json')).open('x', encoding='utf8') as stream:
                json.dump(rec, stream, ensure_ascii=False, indent=1, allow_nan=False)
            # Raw events/snapshots are already durable in this case's record.
            # Keep only the summary fields instead of retaining the complete
            # 2604-case raw event corpus in the validator's process memory.
            records.append({key: rec[key] for key in ('caseId', 'category', 'result_400B_first',
                'reference_raw_events_first', 'phase_check', 'candidate_result_abi_hex', 'assembly_check') if key in rec})
            print(json.dumps({'case_id': cid, 'category': rec['category'], 'completed': len(records),
                              'total': requested}, ensure_ascii=False), flush=True)
    summary = prepared_corpus_summary(records, requested, context)
    summary.update(initialized=True, runner_sha256=plan['runner_sha256'],
                   plan_sha256=file_sha256(out / 'plan.json'), wall_total_s=time.perf_counter() - started,
                   runtime_raw_sha256=plan['runtime_sha256'])
    with (out / 'summary.json').open('x', encoding='utf8') as stream:
        json.dump(summary, stream, ensure_ascii=False, indent=1, allow_nan=False)
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    return 0 if summary['status'] == 'passed' else 1


def main() -> int:
    ap = argparse.ArgumentParser(description='C++ 逐事件验收（四方对齐）')
    ap.add_argument('--cases-json', default=str(ROOT / 'gd_core_test' / 'expand_align_cases.json'))
    ap.add_argument('--case-ids', help='场次清单 JSON 或逗号/空白分隔 id')
    ap.add_argument('--directed-fixtures', type=Path,
                    help='Separate controlled packed-input fixtures, not original-recording/2604 coverage')
    ap.add_argument('--prepared-corpus-jobs', type=Path,
                    help='Schema1 explicit prepared/original corpus partitions in one native-only process')
    ap.add_argument('--fights-root', default=str(ROOT / 'output' / 'oracle' / 'expand' / 'fights'))
    ap.add_argument('--align-root', default=str(ROOT / 'output' / 'oracle' / 'align_expand'))
    ap.add_argument('--gdcore-dir', default=None, help='默认 <align-root>/gdcore')
    ap.add_argument('--py-dir', default=None, help='默认 <align-root>/py')
    ap.add_argument('--oracle-dir', default=None, help='默认 <fights-root>')
    ap.add_argument('--original-dir', type=Path,
                    help='Require an independent original native-frame events.json for each case')
    ap.add_argument('--native-only', action='store_true',
                    help='Check C++ directly against original recordings using native-derived fixtures')
    ap.add_argument('--dll', default=str(ROOT / 'native_sim_cpp' / 'native_sim' / 'libgdcore.dll'))
    ap.add_argument('--runtime-data', type=Path,
                    help='Explicit runtime JSON through the installed binding; prevents an implicit assets fallback')
    ap.add_argument('--reference-dll', type=Path, help='Explicit fixed 3539 production DLL for raw-cache bootstrap')
    ap.add_argument('--oracle-dll', type=Path, help='Explicit fixed 1208d106 diagnostic DLL for six-phase bootstrap')
    ap.add_argument('--assembly-reference-dll', type=Path,
                    help='Optional Wave-gated diagnostic twin:one extra replay per input and exact common assembly rows')
    ap.add_argument('--assembly-reference-gate', type=Path,
                    help='Explicit successful build gate for the selected assembly reference;default Wave1 gate')
    ap.add_argument('--assembly-observer-variant', choices=('strict-v1','bag-socket-null-v1'),default='strict-v1',
                    help='Explicit source observer identity;no automatic variant fallback')
    ap.add_argument('--reference-cache', type=Path,
                    help='Immutable per-input raw result/events/snapshots cache directory; never overwritten')
    ap.add_argument('--out', default=str(ROOT / 'output' / '_timing_four_way' / 'cpp_baseline'))
    ap.add_argument("--below-master", action=argparse.BooleanOptionalAction, default=None,
                    help="Check that the recorded GDScript replay uses this setting")
    ap.add_argument('--timeout', type=int, default=600, help='单场 wall clock 秒')
    ap.add_argument('--strict-gem-origins', action='store_true',
                    help='Require gem type, host item, owner, cell and socket index in all four streams')
    ap.add_argument('--strict-item-origins', action='store_true',
                    help='Require the original item identifier, owner and final board cell in native-only mode')
    args = ap.parse_args()
    cache_flags = (args.reference_dll, args.oracle_dll, args.reference_cache)
    cache_enabled = any(value is not None for value in cache_flags)
    if (args.assembly_reference_gate is not None or args.assembly_observer_variant!='strict-v1') and args.assembly_reference_dll is None:
        ap.error('--assembly-reference-gate/--assembly-observer-variant require --assembly-reference-dll')
    if args.assembly_reference_dll is not None and (not all(value is not None for value in cache_flags) or
            args.runtime_data is None or not (args.native_only or args.directed_fixtures is not None)):
        ap.error('--assembly-reference-dll requires runtime/reference/oracle/cache and native-only or directed-fixtures')
    if args.prepared_corpus_jobs is not None:
        if (args.directed_fixtures is not None or args.case_ids is not None or args.original_dir is not None or
                not args.native_only or args.runtime_data is None or
                not all(value is not None for value in cache_flags)):
            ap.error('--prepared-corpus-jobs requires --native-only and runtime/reference/oracle/cache; separate from directed/case-ids/original-dir')
        return run_prepared_corpus_jobs(args)
    if args.directed_fixtures is not None:
        if (not all(value is not None for value in cache_flags) or args.runtime_data is None or
                args.native_only or args.case_ids is not None or args.original_dir is not None):
            ap.error('--directed-fixtures requires runtime/reference/oracle/cache and is separate from --native-only/--case-ids/--original-dir')
        return run_directed(args)
    if args.case_ids is None:
        ap.error('--case-ids is required without --directed-fixtures')
    if cache_enabled and (not all(value is not None for value in cache_flags) or
                          not args.native_only or args.runtime_data is None):
        ap.error("--reference-dll/--oracle-dll/--reference-cache require each other, --native-only and --runtime-data")
    if cache_enabled:
        args.strict_item_origins = True
    if args.native_only:
        if not args.original_dir:
            ap.error("--native-only requires --original-dir")
        args.strict_gem_origins = True
    elif args.strict_item_origins:
        ap.error("--strict-item-origins requires --native-only")

    gdcore_dir = Path(args.gdcore_dir or (Path(args.align_root) / 'gdcore'))
    py_dir = Path(args.py_dir or (Path(args.align_root) / 'py'))
    oracle_dir = Path(args.oracle_dir or args.fights_root)
    if args.original_dir and args.original_dir.resolve() == oracle_dir.resolve():
        ap.error("--original-dir must point to a separate recording root")
    out_dir = Path(args.out)
    if cache_enabled and out_dir.exists() and any(out_dir.iterdir()):
        ap.error("Reference-cache validation requires a new empty output scope")
    out_dir.mkdir(parents=True, exist_ok=True)

    all_cases = {c['case_id']: c for c in json.load(
        io_open(args.cases_json, encoding='utf-8'))['cases']}
    ids = load_case_ids(args.case_ids)
    if not ids or len(set(ids)) != len(ids):
        ap.error("Expected a nonempty list of unique case IDs")
    print('场次 %d：夹具=%s below_master=%s' % (len(ids), args.cases_json, args.below_master))

    if args.runtime_data is not None:
        runtime_resource_guard()
        from backpack_native.sim import NativeSimulator as InstalledSimulator
        try:
            sim = InstalledSimulator(lib_path=args.dll, runtime_path=args.runtime_data)
        except OSError as error:
            failed = dict(initialized=False,total=len(ids),attempted_cases=0,passed=0,
                          category={'initialization_failure':1},error_type=type(error).__name__,error=str(error),
                          dll_sha256=hashlib.sha256(Path(args.dll).read_bytes()).hexdigest(),
                          runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                          runtime_raw_sha256=hashlib.sha256(args.runtime_data.read_bytes()).hexdigest())
            (out_dir/'summary.json').write_text(json.dumps(failed,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
            print(json.dumps(failed,ensure_ascii=False,indent=2))
            return 2
    else:
        sim = NativeSimulator(lib_path=args.dll)
    lib = sim.lib
    lib.gd_sim_set_dbg_events.argtypes = [ctypes.c_int32]
    lib.gd_sim_set_dbg_events.restype = None
    lib.gd_sim_dbg_event_count.argtypes = []
    lib.gd_sim_dbg_event_count.restype = ctypes.c_int32
    lib.gd_sim_dbg_event_line.argtypes = [ctypes.c_int32]
    lib.gd_sim_dbg_event_line.restype = ctypes.c_char_p
    if args.strict_gem_origins:
        try:
            gem_origin = lib.gd_sim_dbg_event_gem_origin
        except AttributeError:
            ap.error("--strict-gem-origins requires a DLL with gd_sim_dbg_event_gem_origin")
        gem_origin.argtypes = [ctypes.c_int32, ctypes.POINTER(ctypes.c_char_p),
                               ctypes.POINTER(ctypes.c_char_p), ctypes.POINTER(ctypes.c_int32)]
        gem_origin.restype = ctypes.c_int32
    item_origin = None
    if args.strict_item_origins:
        try:
            set_item_export = lib.gd_sim_set_dbg_item_origins
            item_origin = lib.gd_sim_dbg_event_item_origin
        except AttributeError:
            ap.error("--strict-item-origins requires a DLL with item origin export")
        set_item_export.argtypes = [ctypes.c_int32]
        set_item_export.restype = None
        set_item_export(1)
        item_origin.argtypes = [ctypes.c_int32, ctypes.POINTER(ctypes.c_char_p), ctypes.POINTER(ctypes.c_int32)]
        item_origin.restype = ctypes.c_int32

    args.cache_context = ReferenceCache(args, sim) if cache_enabled else None

    results = []
    event_names = _et_names()
    t_all = time.time()
    for n, cid in enumerate(ids, 1):
        rec = {'caseId': cid, 'category': None, 'missing_fields': [], 'notes': []}
        fx = all_cases.get(cid)
        if fx is None:
            rec['category'] = 'input_mismatch'
            rec['notes'].append('夹具缺该 case_id')
            results.append(rec)
            print('[%d/%d] %s input_mismatch（夹具缺）' % (n, len(ids), cid))
            continue

        if args.native_only:
            rec = compare_native_case(sim, gem_origin, item_origin, args, fx, cid)
            results.append(rec)
            difference = rec.get("events_cpp_vs_original", {}).get("first_divergence")
            print(f"[{n}/{len(ids)}] {cid} {rec['category']} | first={difference}")
            continue

        # ── 输入核对：三份回放产物 + rng_state + activation_order ──
        missing = []
        gd_ev_path = gdcore_dir / cid / 'events.json'
        py_ev_path = py_dir / cid / 'events.json'
        or_ev_path = oracle_dir / cid / 'events.json'
        original_path = args.original_dir / cid / 'events.json' if args.original_dir else None
        player_path = Path(args.align_root) / "lineups" / f"oracle_{cid}_player.json"
        opponent_path = Path(args.align_root) / "lineups" / f"oracle_{cid}_opponent.json"
        for tag, path in (("gdcore", gd_ev_path), ("py", py_ev_path), ("oracle", or_ev_path),
                          ("player lineup", player_path), ("opponent lineup", opponent_path)):
            if not path.is_file():
                missing.append(f"{tag}: {path}")
        if original_path is not None and not original_path.is_file():
            missing.append(f"original: {original_path}")
        rng_state = read_rng_state(Path(args.fights_root), cid)
        if rng_state is None:
            missing.append("Missing RNG state")
        if missing:
            rec['category'] = 'missing_product'
            rec['notes'] = missing
            results.append(rec)
            print('[%d/%d] %s missing_product %s' % (n, len(ids), cid, missing))
            continue

        gd_doc = json.load(io_open(gd_ev_path))
        pyd = json.load(io_open(py_ev_path))
        or_doc = json.load(io_open(or_ev_path))
        original_doc = json.load(io_open(original_path)) if original_path is not None else None
        if any(int(doc.get("seed", -1)) != int(fx["seed"]) for doc in (gd_doc, pyd, or_doc)):
            rec["category"] = "input_mismatch"
            rec["notes"].append("Replay seed differs from fixture")
        if original_doc is not None:
            identity_fields = ("seed", "run_id", "round_id", "opp_run_id", "opp_round_id")
            if any(k not in original_doc or original_doc[k] != or_doc.get(k) for k in identity_fields):
                rec["category"] = "input_mismatch"
                rec["notes"].append("Original replay seed or history case differs from Oracle")
        below_master = gd_doc.get("below_master")
        if not isinstance(below_master, bool) or (
            args.below_master is not None and below_master != args.below_master
        ):
            rec["category"] = "input_mismatch"
            rec["notes"].append("Missing or conflicting recorded below_master")
        if fx.get("below_master", below_master) != below_master or pyd.get("below_master", below_master) != below_master:
            rec["category"] = "input_mismatch"
            rec["notes"].append("Replay cooldown league differs from fixture or between simulators")
        health_multiplier = float(fx.get("custom_health_multiplier", 100.0))
        if any(doc.get("custom_health_multiplier", 100.0) != health_multiplier for doc in (gd_doc, pyd)):
            rec["category"] = "input_mismatch"
            rec["notes"].append("Recorded replay health multiplier differs from fixture")
        order = gd_doc.get("activation_order") or {}
        if any(sorted(order.get(side) or []) != list(range(len(fx[side]["items"])))
               for side in ("player", "opponent")):
            rec["category"] = "input_mismatch"
            rec["notes"].append("Recorded activation order is not a full permutation")
        rec["below_master"] = below_master
        if rec.get('category') == 'input_mismatch':
            results.append(rec)
            print('[%d/%d] %s input_mismatch %s' % (n, len(ids), cid, rec['notes']))
            continue

        # ── C++ 装配 + 运行 ──
        if args.runtime_data is not None:
            runtime_resource_guard()
        t0 = time.time()
        res = run_cpp_fixture(sim, fx, player_path, opponent_path, order, below_master, rng_state)
        cpp_wall = time.time() - t0
        if res.timed_out or cpp_wall > args.timeout:
            rec['category'] = 'timeout'
            results.append(rec)
            print('[%d/%d] %s timeout %.0fs' % (n, len(ids), cid, cpp_wall))
            continue

        # ── 三方事件流 ──
        nat_lines = native_debug_lines(lib)

        def coarse_seg(line):
            a = line.index('|origin=') + len('|origin=')
            b = line.index('|params=')
            return line[:a] + CE.coarse_origin(line[a:b]) + line[b:]

        nat_canon = [coarse_seg(x) for x in nat_lines]
        py_rows, py_end = event_rows(pyd)
        gd_rows, gd_end = event_rows(gd_doc)
        oracle_events, oracle_end = event_rows(or_doc)
        recorded_streams = {"oracle": oracle_events, "gd": gd_rows, "py": py_rows}
        endings = [oracle_end, gd_end, py_end]
        if original_doc is not None:
            original_events, original_end = event_rows(original_doc)
            recorded_streams["original"] = original_events
            endings.append(original_end)
        py_canon = [CE.py_row_canonical(r) for r in py_rows]
        gd_canon = [CE.py_row_canonical(r) for r in gd_rows]

        # 逐场结果
        rec['cpp'] = {'event_count': int(res.event_count), 'winner':
                      'player' if res.player_wins else 'opponent', 'ticks': int(res.ticks)}
        rec['gd'] = {'event_count': gd_doc.get('event_count'), 'winner': gd_doc.get('winner')}
        rec['py'] = {'event_count': pyd.get('event_count'), 'winner': pyd.get('winner')}
        rec['oracle'] = {'event_count': len(or_doc.get('events') or []),
                         'winner': or_doc.get('winner')}

        # 胜负：C++ vs gd/py vs oracle
        winners = {'cpp': rec['cpp']['winner'], 'gd': rec['gd']['winner'],
                   'py': rec['py']['winner'], 'oracle': rec['oracle'].get('winner')}
        if original_doc is not None:
            winners["original"] = original_doc.get("winner")
        rec['winner'] = winners
        rec['winner_match'] = len(set(winners.values())) == 1

        # 事件流：C++ vs gd（同为 gd_core 内核系，id/parent 可比）
        ev_first = first_difference(nat_canon, gd_canon)
        pygd_first = first_difference(py_canon, gd_canon)
        expected_end = 111 if res.player_wins else 112
        final_tick = round(float(res.combat_time) * 60)
        endings_match = all(
            row is not None and row["type"] == expected_end
            and round(float(row["timestamp"]) * 60) == final_tick
            for row in endings
        )
        rec["natural_ending_match"] = endings_match
        rec["events_cpp_vs_gd"] = {
            "rows_cpp": len(nat_canon), "rows_gd": len(gd_canon),
            "first_divergence": ev_first,
            "o_row": nat_canon[ev_first] if ev_first is not None and ev_first < len(nat_canon) else None,
            "g_row": gd_canon[ev_first] if ev_first is not None and ev_first < len(gd_canon) else None,
        }
        oracle_rows = list(map(_tuple_of, canonical_stream(str(or_ev_path), event_names)))
        gd_reference_rows = list(map(_tuple_of, canonical_stream(str(gd_ev_path), event_names)))
        oracle_first = first_tuple_difference(oracle_rows, gd_reference_rows)
        original_first = None
        if original_path is not None:
            original_rows = list(map(_tuple_of, canonical_stream(str(original_path), event_names)))
            original_first = first_tuple_difference(original_rows, oracle_rows)
            rec["events_original_vs_oracle_first"] = original_first
        rec["events_oracle_vs_gd_first"] = oracle_first
        rec["events_py_vs_gd_first"] = pygd_first
        gem_first = None
        if args.strict_gem_origins:
            missing_gems, gem_first = compare_gem_origins(gem_origin, nat_canon, recorded_streams)
            rec["missing_fields"].extend(f"{leg} gem identity" for leg in missing_gems)
            rec["strict_gem_first"] = gem_first
        elif any("|origin=o:gem|" in row for row in nat_canon):
            rec["missing_fields"].append("C++ debug gem host and socket index")
        if args.strict_gem_origins and rec["missing_fields"]:
            rec["category"] = "missing_event_metadata"
        elif (oracle_first is None and pygd_first is None and ev_first is None and gem_first is None
                and original_first is None and rec["winner_match"] and endings_match):
            rec["category"] = "pass"
        else:
            rec["category"] = "battle_semantic"
        results.append(rec)
        print('[%d/%d] %s %s | cpp=%d gd=%d py=%d | 首分歧=%s wall=%.1fs' % (
            n, len(ids), cid, rec['category'], len(nat_canon), len(gd_canon), len(py_canon),
            ev_first, cpp_wall))

    for rec in results:
        (out_dir / (rec["caseId"] + ".json")).write_text(
            json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")

    passed = sum(1 for r in results if r['category'] == 'pass')
    win_diff = sum(1 for r in results if r.get("winner_match") is False)
    summary = {
        'total': len(results), 'passed': passed,
        'reference_mode': 'native-only' if args.native_only else 'multi-leg',
        'category': {k: sum(1 for r in results if r['category'] == k)
                     for k in set(r['category'] for r in results)},
        'winner_mismatch': win_diff,
        'winner_unavailable': sum(1 for r in results if "winner_match" not in r),
        'cases_with_coarse_gem_origin': sum(
            any("gem" in field for field in r["missing_fields"]) for r in results),
        'strict_gem_origins': args.strict_gem_origins,
        'original_dir': str(args.original_dir) if args.original_dir else None,
        'first_divergences': [{'caseId': r['caseId'],
                               'first': r.get('events_cpp_vs_gd', {}).get('first_divergence'),
                               'rows_cpp': r.get('events_cpp_vs_gd', {}).get('rows_cpp'),
                               'rows_gd': r.get('events_cpp_vs_gd', {}).get('rows_gd'),
                               'o_row': r.get('events_cpp_vs_gd', {}).get('o_row'),
                               'g_row': r.get('events_cpp_vs_gd', {}).get('g_row'),
                               'first_gem': r.get('strict_gem_first'),
                               'first_original': r.get('events_original_vs_oracle_first')}
                              for r in results if r['category'] != 'pass'],
        'below_master_override': args.below_master,
        'dll': args.dll,
        'wall_total_s': round(time.time() - t_all, 1),
    }
    if args.native_only:
        summary['strict_item_origins'] = args.strict_item_origins
        summary['dll_sha256'] = hashlib.sha256(Path(args.dll).read_bytes()).hexdigest()
        summary['runner_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        if args.runtime_data is not None:
            summary['runtime_data_path'] = str(args.runtime_data.resolve())
            summary['runtime_raw_sha256'] = hashlib.sha256(args.runtime_data.read_bytes()).hexdigest()
        summary['fixtures_sha256'] = hashlib.sha256(Path(args.cases_json).read_bytes()).hexdigest()
        payload = json.dumps(sim.data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        summary['runtime_data_sha256'] = hashlib.sha256(payload.encode("utf8")).hexdigest()
        if args.cache_context is not None:
            context = args.cache_context
            summary.update(assembly_summary(context, results))
            summary['reference_cache'] = {
                'path': str(context.directory), 'hits': context.hits, 'created': context.created,
                'new_reference_native_battles': context.reference_calls,
                'candidate_loaded': context.candidate_identity,
                'candidate_observation_available': context.candidate_observed,
                'phase_checks_executed': sum(r.get('phase_check', {}).get('executed') is True for r in results),
                'phase_checks_passed': sum(r.get('phase_check', {}).get('passed') is True for r in results),
                'phase_checks_not_run': sum(r.get('phase_check', {}).get('executed') is not True for r in results),
                'published_private_state_exported': False,
                'private_state_source': 'Hash-bound diagnostic twin, individually checked against published result/events',
                'timing_samples': 0, 'performance_acceptance': False}
        for item, row in zip(summary['first_divergences'], (r for r in results if r['category'] != 'pass')):
            if args.strict_item_origins:
                item['first_item'] = row.get('strict_item_first')
            if (difference := row.get('events_cpp_vs_original')) is not None:
                item.update(difference)
                item['first'] = difference['first_divergence']
    io_open(out_dir / 'summary.json', 'w', encoding='utf-8').write(
        json.dumps(summary, ensure_ascii=False, indent=1))
    print('== 汇总 ==')
    print(json.dumps(summary, ensure_ascii=False, indent=1)[:800])
    return 0 if passed == len(results) else 1


if __name__ == '__main__':
    sys.exit(main())
