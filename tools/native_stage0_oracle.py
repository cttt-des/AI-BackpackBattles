"""Prepare a managed, diagnostic-only v0.6.3 oracle source copy.

No compilation, library load, native execution or timing occurs in this tool.
The caller owns subsequent builds and equivalence checks. The installed source,
runtime, generation recipe, release artifacts and previous receipts are read-only.
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "native_sim_cpp/versions/1.1.10"
MANIFEST = ROOT / "docs/validation/native_1_1_10_source.json"
HEADER = ROOT / "native_sim_cpp/stage0/oracle_snapshot.hpp"
ASSEMBLY_HEADER = ROOT / "native_sim_cpp/static_v1/runtime/assembly_oracle.hpp"
ASSEMBLY_SCHEMA = ROOT / "native_sim_cpp/static_v1/runtime/assembly_schema.hpp"
DLL_SHA256 = "3539cf4415f7f96053a3635417354801e5e9076b77a8cf67c92149bbc66920a5"
PHASES = {1: "post_assembly", 2: "post_replay_injection", 3: "post_prepare",
          4: "post_activate", 5: "post_tick_loop", 6: "post_result"}
EXPECTED_PHASE_MASK = 0x3F


class OracleScalar(ctypes.Structure):
    _fields_ = [("kind", ctypes.c_uint32), ("valid", ctypes.c_uint32),
                ("payload", ctypes.c_uint64 * 2)]


class OracleRng(ctypes.Structure):
    _fields_ = [("valid", ctypes.c_uint32), ("kind", ctypes.c_uint32),
                ("pcg_state", ctypes.c_uint64), ("pcg_inc", ctypes.c_uint64),
                ("current_seed", ctypes.c_uint64), ("inc", ctypes.c_uint64),
                ("randomized", ctypes.c_uint32), ("reserved", ctypes.c_uint32)]


class OracleSnapshot(ctypes.Structure):
    _fields_ = [("version", ctypes.c_uint32), ("byte_size", ctypes.c_uint32),
                ("phase", ctypes.c_uint32), ("ordinal", ctypes.c_uint32),
                ("run_id", ctypes.c_uint64), ("tick_index", ctypes.c_int64),
                ("mxcsr_entry", ctypes.c_uint32), ("mxcsr_before", ctypes.c_uint32),
                ("mxcsr_after", ctypes.c_uint32), ("status", ctypes.c_uint32),
                ("core_rng", OracleRng), ("math_rng", OracleRng),
                *[(name, OracleScalar) for name in (
                    "ctx_time", "ctx_combat_time", "frame_counter", "combat_time",
                    "activate_countdown", "activated", "fight_ended", "ctx_fight_ended",
                    "pending_deferred", "result", "timed_out", "fatigue_counter",
                    "draw_seq", "global_chain_open")]]


class AssemblyIdentity(ctypes.Structure):
    _fields_ = [(name, ctypes.c_int32) for name in ("domain", "side", "top", "slot")]


class AssemblyValue(ctypes.Structure):
    _fields_ = [("kind", ctypes.c_uint32), ("flags", ctypes.c_uint32),
                ("payload", ctypes.c_uint64 * 2), ("identity", AssemblyIdentity),
                ("reserved", ctypes.c_uint64)]


class AssemblyRow(ctypes.Structure):
    _fields_ = [("phase", ctypes.c_uint32), ("field", ctypes.c_uint32),
                ("owner", AssemblyIdentity), ("index", ctypes.c_int32),
                ("subindex", ctypes.c_int32), ("key", AssemblyValue), ("value", AssemblyValue)]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def layout(cls):
    return {"size": ctypes.sizeof(cls), "alignment": ctypes.alignment(cls),
            "fields": {name: {"offset": getattr(cls, name).offset,
                              "size": ctypes.sizeof(kind)} for name, kind in cls._fields_}}


def abi_layout():
    require(ctypes.sizeof(ctypes.c_void_p) == 8, "Oracle ABI requires a 64-bit process")
    require(ctypes.sizeof(OracleScalar) == 24 and ctypes.sizeof(OracleRng) == 48 and
            ctypes.sizeof(OracleSnapshot) == 480, "Unsupported ctypes ABI")
    require(OracleSnapshot.core_rng.offset == 48 and OracleSnapshot.ctx_time.offset == 144,
            "Unsupported ctypes field offsets")
    return {"version": 1, "structures": {cls.__name__: layout(cls) for cls in
            (OracleScalar, OracleRng, OracleSnapshot)}, "phases": PHASES,
            "scalar_encoding": "Original GdVal kind and integer payload words; Float/Vec2 are IEEE bits, never converted to Python float",
            "tick_index": "-1 before ticks; post_activate uses zero-based current tick; post_tick_loop/post_result use completed tick count"}


def configure_library(lib):
    """Bind an explicitly loaded diagnostic DLL; this function does not load one."""
    signatures = {
        "gd_stage0_oracle_enable": ([ctypes.c_int32], None),
        "gd_stage0_oracle_count": ([], ctypes.c_uint32),
        "gd_stage0_oracle_status": ([], ctypes.c_uint32),
        "gd_stage0_oracle_phase_mask": ([], ctypes.c_uint32),
        "gd_stage0_oracle_size": ([], ctypes.c_uint32),
        "gd_stage0_oracle_copy": ([ctypes.c_uint32, ctypes.POINTER(OracleSnapshot),
                                   ctypes.c_uint32], ctypes.c_int32),
    }
    abi_layout()
    for name, (args, result) in signatures.items():
        function = getattr(lib, name)
        function.argtypes, function.restype = args, result


def _integers(value):
    if isinstance(value, ctypes.Array):
        return [_integers(entry) for entry in value]
    if isinstance(value, ctypes.Structure):
        return {name: _integers(getattr(value, name)) for name, _ in value._fields_}
    return value


def read_snapshots(lib):
    """Read TLS records on the SAME native caller thread, before another run."""
    require(lib.gd_stage0_oracle_size() == ctypes.sizeof(OracleSnapshot), "Diagnostic ABI mismatch")
    count = lib.gd_stage0_oracle_count()
    require(0 <= count <= 16, "Diagnostic snapshot overflow")
    rows = []
    for index in range(count):
        snapshot = OracleSnapshot()
        require(lib.gd_stage0_oracle_copy(index, ctypes.byref(snapshot), ctypes.sizeof(snapshot)) == 1,
                f"Cannot copy oracle snapshot {index}")
        row = _integers(snapshot)
        row["phase_name"] = PHASES.get(snapshot.phase, "unknown")
        rows.append(row)
    return {"status": lib.gd_stage0_oracle_status(), "phase_mask": lib.gd_stage0_oracle_phase_mask(),
            "count": count, "snapshots": rows,
            "diagnostic_only": True,
            "not_proved": ["complete RNG call trace", "BalancedRng/BalancedRange adapter state",
                           "all mutable object state", "performance equivalence"]}


def assembly_field_names():
    """Read fixed schema names for diagnostics;never reflect on a battle object."""
    source = ASSEMBLY_SCHEMA.read_text(encoding="utf8")
    macro_part = source.split("namespace static_v1::assembly", 1)[0]
    fields = ["Invalid", *re.findall(r"\bX\((\w+),", macro_part)]
    tail = source.split("#undef STATIC_ASSEMBLY_ENUM", 1)[1].split("Count", 1)[0]
    fields.extend(re.findall(r"\b(?:Char|Buff|Item)\w+", tail))
    require(len(fields) == len(set(fields)), "Assembly field schema has duplicates")
    return fields


def assembly_abi_layout():
    require(ctypes.sizeof(ctypes.c_void_p) == 8, "Assembly ABI requires a 64-bit process")
    require(ctypes.sizeof(AssemblyIdentity) == 16 and ctypes.sizeof(AssemblyValue) == 48 and
            ctypes.sizeof(AssemblyRow) == 128 and AssemblyRow.key.offset == 32 and
            AssemblyRow.value.offset == 80, "Unsupported assembly ctypes ABI")
    return {"version": 1, "structures": {cls.__name__: layout(cls) for cls in
            (AssemblyIdentity, AssemblyValue, AssemblyRow)},
            "phases": {1: "post_assembly", 2: "post_replay_injection", 3: "post_prepare"},
            "fields": dict(enumerate(assembly_field_names())),
            "identity_domains": {0: "Null", 1: "Character", 2: "InputTop", 3: "InputGem",
                                 4: "DescriptorWireKind", 5: "Inventory", 6: "BuffRawType"},
            "source_schema_sha256": sha(ASSEMBLY_SCHEMA),
            "container_rows": "root index/subindex=-1 stores Kind+len;array index i;dictionary index preserves insertion order and children use subindex j",
            "values": "Original frozen scalar GdVal Kind,IEEE/I64 bits;Obj uses canonical identity only;ItemCurrentAffected inner Dict is explicitly projected to ordered keys Arr;no addresses or floating serialization",
            "projection_excludes": ["all mutable/private leaf state", "RNG adapters", "raw paramMult/Add dictionaries",
                                    "getP_m arithmetic", "timer callback objects", "UI state"],
            "stack_scalar_projection": "ItemBuffPower/Amplification read exact Int keys100..110 with Float1/Float0 defaults;not raw dictionary presence/layout equivalence"}


def configure_assembly_library(lib):
    """Bind ONLY an already-loaded new assembly diagnostic DLL."""
    assembly_abi_layout()
    signatures = {
        "gd_static_assembly_enable": ([ctypes.c_int32], None),
        "gd_static_assembly_abi": ([], ctypes.c_uint32),
        "gd_static_assembly_count": ([], ctypes.c_uint32),
        "gd_static_assembly_status": ([], ctypes.c_uint32),
        "gd_static_assembly_phase_mask": ([], ctypes.c_uint32),
        "gd_static_assembly_row_size": ([], ctypes.c_uint32),
        "gd_static_assembly_copy": ([ctypes.c_uint32, ctypes.POINTER(AssemblyRow), ctypes.c_uint32], ctypes.c_int32),
    }
    for name, (args, result) in signatures.items():
        function = getattr(lib, name)
        function.argtypes, function.restype = args, result


def read_assembly_rows(lib):
    """Same-thread actual rows after one call;status/mask remain explicit gates."""
    require(lib.gd_static_assembly_abi() == 1 and lib.gd_static_assembly_row_size() == ctypes.sizeof(AssemblyRow),
            "Assembly diagnostic ABI mismatch")
    count = lib.gd_static_assembly_count()
    require(0 <= count <= 1000000, "Assembly diagnostic row capacity exceeded")
    rows = []
    names = assembly_field_names()
    for index in range(count):
        row = AssemblyRow()
        require(lib.gd_static_assembly_copy(index, ctypes.byref(row), ctypes.sizeof(row)) == 1,
                f"Cannot copy assembly row {index}")
        value = _integers(row)
        require(0 < row.field < len(names) and 1 <= row.phase <= 3, "Unknown assembly field/phase")
        value["field_name"] = names[row.field]
        rows.append(value)
    return {"schema_version": 1, "diagnostic_only": True, "count": count,
            "status": lib.gd_static_assembly_status(), "phase_mask": lib.gd_static_assembly_phase_mask(),
            "expected_phase_mask": 7, "rows": rows, "scope": "explicit common initial-state projection only",
            "all_mutable_state_proved": False}


def local_path(root, relative):
    require(relative and "\\" not in relative and not Path(relative).is_absolute(),
            f"Invalid relative source path: {relative}")
    path = (root / relative).resolve()
    require(path != root.resolve() and path.is_relative_to(root.resolve()),
            f"Source path escapes root: {relative}")
    return path


def verify_reference():
    manifest = json.loads(MANIFEST.read_bytes())
    require(manifest["dll_sha256"] == DLL_SHA256 and len(manifest["files"]) == 714,
            "Unexpected v0.6.3 source/DLL reference")
    files = manifest["files"]
    actual = {path.relative_to(SOURCE).as_posix() for path in SOURCE.rglob("*") if path.is_file()}
    require(actual == set(files), "Frozen source inventory changed")
    for name, expected in files.items():
        require(sha(local_path(SOURCE, name)) == expected, f"Frozen source changed: {name}")
    libraries = {}
    for name in ("backpack_native/libgdcore.dll", "dist/native_1_1_10/libgdcore.dll"):
        path = ROOT / name
        require(sha(path) == DLL_SHA256, f"Reference DLL changed: {name}")
        libraries[name] = DLL_SHA256
    return manifest, libraries


def managed_destination(destination):
    session_name = os.environ.get("NATIVE_BUILD_SESSION")
    require(session_name, "Use the existing managed launcher")
    session = Path(session_name).resolve()
    allowed = Path("D:/CodexNativeBuilds/work").resolve()
    require(session != allowed and session.is_relative_to(allowed) and str(session).isascii(),
            "Expected an ASCII managed session below D:/CodexNativeBuilds/work")
    destination = Path(destination).resolve()
    require(destination != session and destination.is_relative_to(session) and
            str(destination).isascii(), "Destination must be a child of the current managed session")
    require(not destination.exists(), "Refuse to overwrite an existing source copy")
    return destination, session


def replace_once(text, before, after, label):
    require(text.count(before) == 1, f"Source anchor changed: {label}")
    return text.replace(before, after, 1)


EXPORTS = r'''
// Stage 0 diagnostic-only exports. Never use this DLL as a timing baseline.
extern "C" void gd_stage0_oracle_enable(int32_t enabled) {
    gd::stage0_oracle::enable(enabled != 0);
}
extern "C" uint32_t gd_stage0_oracle_count() {
    return gd::stage0_oracle::state.count;
}
extern "C" uint32_t gd_stage0_oracle_status() {
    return gd::stage0_oracle::state.errors;
}
extern "C" uint32_t gd_stage0_oracle_phase_mask() {
    return gd::stage0_oracle::state.phase_mask;
}
extern "C" uint32_t gd_stage0_oracle_size() {
    return sizeof(gd::stage0_oracle::Snapshot);
}
extern "C" int32_t gd_stage0_oracle_copy(
        uint32_t index, gd::stage0_oracle::Snapshot* output, uint32_t bytes) {
    return gd::stage0_oracle::copy(index, output, bytes);
}
'''


ASSEMBLY_EXPORTS = r'''
// Optional initial-state projection;autoexport follows the original DLL policy.
extern "C" void gd_static_assembly_enable(int32_t enabled) { gd::assembly_oracle::enable(enabled != 0); }
extern "C" uint32_t gd_static_assembly_abi() { return static_v1::assembly::version; }
extern "C" uint32_t gd_static_assembly_count() { return static_cast<uint32_t>(gd::assembly_oracle::state.rows.size()); }
extern "C" uint32_t gd_static_assembly_status() { return gd::assembly_oracle::state.status; }
extern "C" uint32_t gd_static_assembly_phase_mask() { return gd::assembly_oracle::state.phase_mask; }
extern "C" uint32_t gd_static_assembly_row_size() { return sizeof(static_v1::assembly::Row); }
extern "C" int32_t gd_static_assembly_copy(uint32_t index, static_v1::assembly::Row* output, uint32_t bytes) {
    return gd::assembly_oracle::copy(index, output, bytes);
}
'''


def inject_assembly_observer(wrapper, newline):
    """Optional additive patch AFTER the unchanged 480B wrapper injection."""
    def w(value): return value.replace("\n", newline)
    wrapper = '#include "assembly_oracle.hpp"' + newline + wrapper
    wrapper = replace_once(wrapper, w("    gd::stage0_oracle::begin_run(battle);"),
        w("    gd::stage0_oracle::begin_run(battle);\n    gd::assembly_oracle::begin_run();"), "assembly run entry")
    for phase, label in ((1, "post_assembly"), (2, "post_replay_injection"), (3, "post_prepare")):
        anchor = w(f"    gd::stage0_oracle::capture(battle, ctx_obj, combat_obj, gd::stage0_oracle::{label}, -1);")
        wrapper = replace_once(wrapper, anchor, anchor + w(f"\n    gd::assembly_oracle::capture({phase}u, p_chr, o_chr);"),
                               "assembly " + label)
    wrapper = replace_once(wrapper, w("        if (iv.is_null()) continue;\n\n        // Match the ring's _ready -> addItem -> setData sequence."),
        w("        if (iv.is_null()) continue;\n        gd::assembly_oracle::note_item(iv.obj, proto.cls, owner_type == 1 ? 0 : 1, i, -1, pi.item_id);\n\n"
          "        // Match the ring's _ready -> addItem -> setData sequence."), "assembly top identity")
    wrapper = replace_once(wrapper, w("            gd::GdVal sg_args[2] = {gd::GdVal::from_int(gi), gv};"),
        w("            gd::assembly_oracle::note_item(gv.obj, gproto.cls, owner_type == 1 ? 0 : 1, i, gi, gid);\n"
          "            gd::GdVal sg_args[2] = {gd::GdVal::from_int(gi), gv};"), "assembly gem identity")
    return wrapper + w(ASSEMBLY_EXPORTS)


def prepare_source_copy(destination, assembly_observer=False):
    """Copy all authenticated sources and inject only the observer into that copy.

    Returns a receipt for the caller to persist. This does NOT compile or run it.
    """
    destination, session = managed_destination(destination)
    manifest, libraries = verify_reference()
    abi = abi_layout()
    script_sha, header_sha = sha(__file__), sha(HEADER)
    wrapper_name = "engine_wrapper.cpp"
    shard_name = "gen/shards/shard_03.cpp"
    originals = {name: local_path(SOURCE, name).read_bytes() for name in (wrapper_name, shard_name)}
    # Decode without universal-newline translation and retain each file's original bytes elsewhere.
    wrapper = originals[wrapper_name].decode("utf8")
    shard = originals[shard_name].decode("utf8")
    wrapper_newline = "\r\n" if "\r\n" in wrapper else "\n"
    shard_newline = "\r\n" if "\r\n" in shard else "\n"
    # Match this frozen source's actual line endings; all anchor counts must be exactly one.
    def w(value): return value.replace("\n", wrapper_newline)
    def s(value): return value.replace("\n", shard_newline)
    wrapper = '#include "stage0_oracle_snapshot.hpp"' + wrapper_newline + wrapper
    wrapper = replace_once(wrapper, w("    std::memset(&out, 0, sizeof(BattleResult));"),
        w("    gd::stage0_oracle::begin_run(battle);\n    std::memset(&out, 0, sizeof(BattleResult));"), "run entry")
    wrapper = replace_once(wrapper, w("    // ★ 神谕 rng_state 直灌：真源 py 腿 ctx.set_state（gd_core_engine.py:1209-1210）——"),
        w("    gd::stage0_oracle::capture(battle, ctx_obj, combat_obj, gd::stage0_oracle::post_assembly, -1);\n\n"
          "    // ★ 神谕 rng_state 直灌：真源 py 腿 ctx.set_state（gd_core_engine.py:1209-1210）——"), "post assembly")
    wrapper = replace_once(wrapper, w("    // ★ 夹具 activation_order 直通（最高优先级）：真 Godot 全局链洗牌的终序。"),
        w("    gd::stage0_oracle::capture(battle, ctx_obj, combat_obj, gd::stage0_oracle::post_replay_injection, -1);\n\n"
          "    // ★ 夹具 activation_order 直通（最高优先级）：真 Godot 全局链洗牌的终序。"), "replay configuration")
    wrapper = replace_once(wrapper, w("    const int32_t max_ticks = opts.max_ticks > 0 ? opts.max_ticks : 20000;"),
        w("    gd::stage0_oracle::capture(battle, ctx_obj, combat_obj, gd::stage0_oracle::post_prepare, -1);\n\n"
          "    const int32_t max_ticks = opts.max_ticks > 0 ? opts.max_ticks : 20000;"), "post prepare")
    wrapper = replace_once(wrapper, w("        combat_obj->fn_physicsTick(tick_args, host ? 2 : 1);"),
        w("        gd::stage0_oracle::before_tick(ticks);\n        combat_obj->fn_physicsTick(tick_args, host ? 2 : 1);"), "current tick")
    wrapper = replace_once(wrapper, w("    if (g_dbg_item_origins && g_dbg_enabled.load(std::memory_order_relaxed)) {"),
        w("    gd::stage0_oracle::capture(battle, ctx_obj, combat_obj, gd::stage0_oracle::post_tick_loop, ticks);\n\n"
          "    if (g_dbg_item_origins && g_dbg_enabled.load(std::memory_order_relaxed)) {"), "post tick loop")
    wrapper = replace_once(wrapper, w("}\n\nstatic thread_local gd::BattleCtx tl_battle_ctx(1u << 20);"),
        w("    gd::stage0_oracle::capture(battle, ctx_obj, combat_obj, gd::stage0_oracle::post_result, ticks);\n"
          "    gd::stage0_oracle::end_run();\n}\n\nstatic thread_local gd::BattleCtx tl_battle_ctx(1u << 20);"), "post result")
    wrapper += w(EXPORTS)
    shard = '#include "../../stage0_oracle_snapshot.hpp"' + shard_newline + shard
    # This exact tail occurs at activateItems completion, after all timer-seen rebuilds.
    shard = replace_once(shard,
        s("    return gd::GdVal::null();\n}\ngd::GdVal Gd__gd_core__CoreCombat::fn_clashTrainingSwords"),
        s("    gd::stage0_oracle::activated(gd_ctx, this);\n    return gd::GdVal::null();\n}\n"
          "gd::GdVal Gd__gd_core__CoreCombat::fn_clashTrainingSwords"), "activateItems completion")
    assembly_abi = assembly_abi_layout() if assembly_observer else None
    assembly_inputs = {name: (path, sha(path)) for name, path in (
        ("assembly_oracle.hpp", ASSEMBLY_HEADER), ("assembly_schema.hpp", ASSEMBLY_SCHEMA))} if assembly_observer else {}
    if assembly_observer:
        wrapper = inject_assembly_observer(wrapper, wrapper_newline)
    modified = {wrapper_name: wrapper.encode("utf8"), shard_name: shard.encode("utf8")}
    # All dependency/anchor validation above precedes any filesystem mutation.
    shutil.copytree(SOURCE, destination)
    for name, expected in manifest["files"].items():
        require(sha(local_path(destination, name)) == expected, f"Copied source changed: {name}")
    for name, data in modified.items():
        local_path(destination, name).write_bytes(data)
    installed_header = destination / "stage0_oracle_snapshot.hpp"
    require(not installed_header.exists(), "Oracle header collided with existing input")
    shutil.copyfile(HEADER, installed_header)
    require(sha(installed_header) == header_sha, "Copied observer changed")
    for name, (path, digest) in assembly_inputs.items():
        target = destination / name
        require(not target.exists(), "Assembly header collided with existing input")
        shutil.copyfile(path, target)
        require(sha(target) == digest and sha(path) == digest, "Assembly observer inputs changed")
    require(sha(__file__) == script_sha and sha(HEADER) == header_sha, "Observer inputs changed")
    for name, digest in manifest["files"].items():
        require(sha(local_path(SOURCE, name)) == digest, f"Active source changed during preparation: {name}")
    receipt = {"schema": 1, "diagnostic_only": True, "not_a_performance_baseline": True,
            "compilation": False, "native_execution": False, "timing_samples": 0,
            "baseline_dll_sha256": DLL_SHA256, "baseline_libraries": libraries,
            "source_manifest_sha256": sha(MANIFEST), "source_files": manifest["files"],
            "tool_sha256": script_sha, "observer_sha256": header_sha,
            "source_copy": str(destination), "managed_session": str(session),
            "modified_files": {name: {"before_sha256": hashlib.sha256(originals[name]).hexdigest(),
                                      "after_sha256": hashlib.sha256(data).hexdigest()}
                               for name, data in modified.items()},
            "added_file": {"path": "stage0_oracle_snapshot.hpp", "sha256": header_sha},
            "abi": abi, "capacity": 16, "expected_complete_phase_mask": EXPECTED_PHASE_MASK,
            "replay_phase": "After opts.rng_state and ReplayInitial are installed; engine restoration still occurs in prepare/activate at original positions",
            "terminal_phase": "post_tick_loop is the actual loop exit, without flushing pending deferred work; post_result follows original origin/result getters",
            "activation_phase": "End of real activateItems, after rebuildTimerSeen; not merely startBattle return",
            "limitations": ["Final RNG/checkpoint states do not prove the complete call sequence",
                            "BalancedRng/BalancedRange expectedWins/wins/lastResult/extraLuck and other adapter state are not captured",
                            "Scalar phase projection is not all item/character/container state",
                            "Capture reads current exact CoreContext/CoreCombat/CoreRng factory objects",
                            "run_id and ordinal are observer metadata, not compared as battle state across repeated runs",
                            "Freeze the native caller entry MXCSR before comparing phase snapshots",
                            "TLS records must be read on the same native thread before the next run",
                            "Multi-worker batch snapshots are outside this diagnostic interface",
                            "Validate unchanged event identities, 400B result, phase coverage, MXCSR restoration and repeated-run behavior before using as an oracle"]}
    if assembly_observer:
        receipt["assembly_observer"] = {"enabled_in_build": True, "default_runtime_enabled": False,
            "abi": assembly_abi, "expected_phase_mask": 7,
            "added_files": {name: digest for name, (_, digest) in assembly_inputs.items()},
            "registration": "wrapper actual construction order;original input top index and socket index,including unattached excess gems",
            "projection_only": True, "all_mutable_state_proved": False,
            "semantic_validation_required": "new diagnostic vs3539/1208 raw events+400B+480B phases+MXCSR+repeat;candidate same row ABI;no old receipt promoted"}
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", type=Path, required=True)
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--assembly-observer", action="store_true",
                        help="Add optional three-phase common initial-state canonical projection exports")
    args = parser.parse_args()
    destination, session = managed_destination(args.destination)
    receipt_path = (args.receipt or destination.parent / "oracle_source_copy_receipt.json").resolve()
    require(receipt_path.is_relative_to(session) and not receipt_path.exists(),
            "Receipt must be a new file inside the current managed session")
    require(not receipt_path.is_relative_to(destination), "Store the receipt outside the source copy")
    receipt = prepare_source_copy(destination, assembly_observer=args.assembly_observer)
    with receipt_path.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(receipt, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps({"source_copy": str(destination), "receipt": str(receipt_path),
                      "source_files_verified": 714, "snapshot_size": ctypes.sizeof(OracleSnapshot),
                      "diagnostic_only": True, "native_execution": False}, ensure_ascii=False))


if __name__ == "__main__":
    main()
