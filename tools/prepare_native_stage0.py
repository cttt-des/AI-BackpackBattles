"""Freeze the Stage 0 inputs and v0.6.3 reference, without building or timing.

Run prepare through output/_v1110/run_native_managed.py. verify is read-only.
The bundle is immutable: choose a new directory for a changed specification.
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "docs/validation/native_stage0_fixture_selection.json"
DEFAULT_BUNDLE = ROOT / "output/_v1110/track3_stage0"
DLL_SHA = "3539cf4415f7f96053a3635417354801e5e9076b77a8cf67c92149bbc66920a5"
SOURCE = ROOT / "native_sim_cpp/versions/1.1.10"
sys.dont_write_bytecode = True


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def canonical(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf8")


def load(path):
    return json.loads(Path(path).read_bytes())


def write(path, data):
    with Path(path).open("x", encoding="utf8", newline="\n") as stream:
        stream.write(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def relative(path):
    return Path(path).resolve().relative_to(ROOT).as_posix()


def local_file(name):
    path = (ROOT / name).resolve()
    require(path.is_relative_to(ROOT) and path.is_file(), f"Missing/local-only path: {name}")
    return path


def git(*args):
    return subprocess.check_output(["git", "--no-optional-locks", *args], cwd=ROOT,
                                   encoding="utf8").strip()


def source_check():
    manifest = load(ROOT / "docs/validation/native_1_1_10_source.json")
    require(manifest["dll_sha256"] == DLL_SHA, "Unexpected source baseline")
    require(len(manifest["files"]) == 714, "Unexpected source coverage")
    for name, digest in manifest["files"].items():
        path = local_file("native_sim_cpp/versions/1.1.10/" + name)
        require(sha(path) == digest, f"Source changed: {name}")
    return len(manifest["files"])


def value(obj):
    # Pointer-free data; f64 is expressed as bits, including NaN and signed zero.
    if isinstance(obj, float):
        return {"f64_bits": struct.pack(">d", obj).hex()}
    if isinstance(obj, ctypes.Array):
        return [value(x) for x in obj]
    if isinstance(obj, ctypes.Structure):
        return {name: value(getattr(obj, name)) for name, *_ in obj._fields_
                if not issubclass(type(getattr(obj, name)), ctypes._Pointer)}
    return obj


def packed(handle):
    return {"side": value(handle.side), "items": value(handle._items_buf),
            "cells_xy": value(handle._cells_buf), "affected_groups": value(handle._aff_buf),
            "activation_order": value(handle._ao_buf), "round_id": handle.round_id}


def layout(cls):
    return {"size": ctypes.sizeof(cls), "alignment": ctypes.alignment(cls),
            "fields": {name: {"offset": getattr(cls, name).offset, "size": ctypes.sizeof(kind)}
                       for name, kind, *_ in cls._fields_}}


def check_side(mod, sim, args, kwargs):
    require(len(args) == 1, "Expected one lineup positional argument")
    require(set(kwargs) <= {"gem_lens", "activation_order"}, "Unexpected packing option")
    entries = mod._extract_placed_entries(args[0], sim.data)
    require(0 < len(entries) <= 64, "Stage0 per-item result capacity exceeded")
    cells = groups = 0
    for entry in entries:
        require(len(entry.get("gems") or []) <= 8, "Gem truncation")
        effects = entry.get("effects") or []
        placement = entry.get("placement_effects") or []
        require(len(effects) + len(placement) <= 8, "Effect truncation")
        require(not placement or len(placement) == len(effects), "Invalid placement effects")
        for effect in effects + placement:
            require(all(type(effect.get(k)) is int and -32768 <= effect[k] <= 32767
                        for k in ("triggerType", "stackType")), "Effect integer narrowing")
        rotation = entry.get("rotation", entry.get("r", 0)) or 0
        require(rotation in (0, 90, 180, 270), "Non-cardinal rotation")
        for rows in [entry.get("occupied") or [], entry.get("collision") or [],
                     *(entry.get("affected") or {}).values()]:
            require(len(rows) <= 65535, "Cell count overflow")
            for xy in rows:
                require(len(xy) == 2 and all(type(x) is int and -32768 <= x <= 32767 for x in xy),
                        "Cell coordinate narrowing")
            cells += len(rows)
        groups += len(entry.get("affected") or {})
        require(all(-2147483648 <= int(k) <= 2147483647 for k in (entry.get("affected") or {})),
                "Affected color narrowing")
        charge = sim._charge_frame_of(entry.get("key") or entry.get("id"), rotation)
        require(all(-32768 <= x <= 32767 for x in charge), "Charge coordinate narrowing")
    require(cells <= 65535 and groups <= 65535, "Packed offset narrowing")
    gems = kwargs.get("gem_lens")
    require(gems is None or (len(gems) == len(entries) and
            all(type(n) is int and 0 <= n <= 8 for n in gems)), "Invalid socket lengths")
    order = kwargs.get("activation_order")
    require(order is None or sorted(order) == list(range(len(entries))), "Invalid activation order")
    return sim.pack_side(*args, **kwargs, strict=True)


def bind_debug(lib):
    for name in ("gd_sim_set_dbg_events", "gd_sim_set_dbg_item_origins"):
        fn = getattr(lib, name); fn.argtypes = [ctypes.c_int32]; fn.restype = None
    lib.gd_sim_dbg_event_count.argtypes = []; lib.gd_sim_dbg_event_count.restype = ctypes.c_int32
    lib.gd_sim_dbg_event_line.argtypes = [ctypes.c_int32]; lib.gd_sim_dbg_event_line.restype = ctypes.c_char_p
    lib.gd_sim_dbg_event_item_origin.argtypes = [ctypes.c_int32, ctypes.POINTER(ctypes.c_char_p), ctypes.POINTER(ctypes.c_int32)]
    lib.gd_sim_dbg_event_item_origin.restype = ctypes.c_int32
    lib.gd_sim_dbg_event_gem_origin.argtypes = [ctypes.c_int32, ctypes.POINTER(ctypes.c_char_p), ctypes.POINTER(ctypes.c_char_p), ctypes.POINTER(ctypes.c_int32)]
    lib.gd_sim_dbg_event_gem_origin.restype = ctypes.c_int32


def debug_rows(lib):
    rows = []
    for i in range(lib.gd_sim_dbg_event_count()):
        item = ctypes.c_char_p(); gem = ctypes.c_char_p(); host = ctypes.c_char_p()
        cell = (ctypes.c_int32 * 3)(); coords = (ctypes.c_int32 * 4)()
        si = lib.gd_sim_dbg_event_item_origin(i, ctypes.byref(item), cell)
        sg = lib.gd_sim_dbg_event_gem_origin(i, ctypes.byref(gem), ctypes.byref(host), coords)
        line = lib.gd_sim_dbg_event_line(i).decode("utf8")
        require(si >= 0 and sg >= 0, f"Missing strict event origin at {i}")
        origin = line.split("|", 6)[5].removeprefix("origin=")
        # Same classification as native_sim_cpp/tools/_cmp_events.py:53–58.
        is_gem = origin == "o:gem" or (origin.startswith("o:item:") and origin.endswith("#7"))
        require(not origin.startswith("o:item:") or is_gem or si == 1, f"Missing item identity at {i}")
        require(not is_gem or sg == 1, f"Missing gem identity at {i}")
        rows.append({"line": line,
                     "item": [item.value.decode("utf8"), *cell] if si == 1 else None,
                     "gem": [gem.value.decode("utf8"), host.value.decode("utf8"), *coords] if sg == 1 else None})
    require(rows, "Empty native event reference")
    return rows


def result_data(result):
    require(not result.formal_ev_capped and not result.timed_out, "Capped/non-natural baseline")
    return {"fields": value(result), "abi_bytes_hex": bytes(result).hex()}


def prepare(bundle):
    require(os.environ.get("NATIVE_BUILD_SESSION"), "Use the managed launcher")
    require(not bundle.exists(), "Bundle already exists; verify it or use a new --bundle")
    import psutil
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    head, index = git("rev-parse", "HEAD"), sha(ROOT / ".git/index")
    source_count = source_check()
    selection = load(SPEC)
    cache_path = local_file(selection["source_cache"])
    require(sha(cache_path) == selection["source_cache_sha256"], "Fixture cache identity changed")
    cache = load(cache_path)
    require(len(cache["jobs"]) == selection["source_jobs_count"], "Fixture denominator changed")
    selected = [row["case_id"] for row in selection["selected"]]
    require(1 <= len(selected) <= 2 and len(set(selected)) == len(selected), "Expected 1–2 distinct cases")
    jobs = []
    for cid in selected:
        matches = [job for job in cache["jobs"] if job["case_id"] == cid]
        require(len(matches) == 1, f"Non-unique/missing case: {cid}")
        spec = next(row for row in selection["selected"] if row["case_id"] == cid)
        job_bytes = json.dumps(matches[0], ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("utf8")
        require(hashlib.sha256(job_bytes).hexdigest() == spec["source_job_sha256"], f"Job changed: {cid}")
        jobs.append(matches[0])
    manifest_path = ROOT / "backpack_native/manifest.json"
    manifest = load(manifest_path)
    require(cache["binding_sha256"] == manifest["sha256"]["sim.py"] and
            cache["runtime_sha256"] == manifest["sha256"]["gd_core_runtime.json"],
            "Cache binding/runtime identity mismatch")
    dependencies = {relative(SPEC): sha(SPEC), relative(cache_path): sha(cache_path),
                    relative(Path(__file__)): sha(__file__)}
    for row in selection["selected"]:
        sources = row["raw_dependencies"] + [{"path": row["canonical_fixture_index"], "sha256": row["canonical_fixture_index_sha256"]}]
        for source in sources:
            path = local_file(source["path"])
            require(sha(path) == source["sha256"], f"Original dependency changed: {source['path']}")
            dependencies[source["path"]] = source["sha256"]
    asset = local_file(selection["assets_path"])
    require(sha(asset) == selection["assets_sha256"], "Item metadata changed")
    dependencies[selection["assets_path"]] = selection["assets_sha256"]
    for name in ["backpack_native/manifest.json", "docs/validation/native_1_1_10_source.json",
                 "docs/validation/native_1_1_10_full_gate.json", "native_sim_cpp/generation/1.1.10/recipe.json",
                 "native_sim_cpp/generation/1.1.10/recipe.lock.json", "simulator/gd_core_engine.py",
                 "docs/native_stage0_semantics.md", "docs/native_stage0_preflight.md",
                 "docs/C++模拟器Track3路径规划_2026-12-02.md", "output/_v1110/run_native_managed.py",
                 "output/_v1110/native_build_storage.py"]:
        dependencies[name] = sha(local_file(name))
    for name, expected in manifest["sha256"].items():
        path = local_file("backpack_native/" + name)
        require(sha(path) == expected, f"Runtime manifest mismatch: {name}")
        dependencies[relative(path)] = expected
    require(manifest["sha256"]["libgdcore.dll"] == DLL_SHA, "Wrong DLL")
    gate_path = ROOT / "docs/validation/native_1_1_10_full_gate.json"; gate = load(gate_path)
    require(sha(gate_path) == manifest["gate_sha256"] and gate["complete"], "Invalid baseline gate")
    runtime_path = ROOT / "backpack_native/gd_core_runtime.json"
    runtime_canonical_sha = hashlib.sha256(canonical(load(runtime_path))).hexdigest()
    require(runtime_canonical_sha == gate["runtime_data_sha256"], "Runtime semantic identity mismatch")
    sys.path.insert(0, str(ROOT))
    from backpack_native import sim as mod
    sim = mod.NativeSimulator(ROOT / "backpack_native/libgdcore.dll", runtime_path=runtime_path)
    bind_debug(sim.lib)
    abi = {name: layout(getattr(mod, name)) for name in ["PackedEffect", "PackedAffectedGroup", "PackedItem",
           "PackedSide", "BattleOptions", "BattleResult", "ReplayInitial", "PackedFlicker",
           "ReplayBuffState", "PackedReplayBuff", "ReplayEngineRng", "ReplayHostDraw"]}
    require(abi["BattleResult"]["size"] == 400 and abi["PackedSide"]["size"] == 96, "Unsupported ABI")
    outputs = {}; summary = []
    for job in jobs:
        cid = job["case_id"]
        require(len(job["side_calls"]) == 2, "Expected two full sides")
        handles = [check_side(mod, sim, *call) for call in job["side_calls"]]
        strict_runs = []
        old_hash = cache["case_hashes"][next(i for i, x in enumerate(cache["jobs"]) if x["case_id"] == cid)]
        for _ in range(2):
            sim.lib.gd_sim_set_dbg_events(1); sim.lib.gd_sim_set_dbg_item_origins(1)
            result = sim.run_one(*handles, **job["options"])
            require(hashlib.sha256(bytes(result)).hexdigest() == old_hash,
                    f"Replay differs from existing accepted result: {cid}")
            strict_runs.append({"result": result_data(result), "events": debug_rows(sim.lib)})
        require(strict_runs[0] == strict_runs[1], f"Replay is not deterministic: {cid}")
        sim.lib.gd_sim_set_dbg_events(0); sim.lib.gd_sim_set_dbg_item_origins(0)
        # A separate production-style initialization contract; not a replay shortcut.
        training_handles = [check_side(mod, sim, call[0], {k: v for k, v in call[1].items()
                            if k != "activation_order"}) for call in job["side_calls"]]
        training_options = [{"seed": seed, "round_id": training_handles[0].round_id,
                            "formal_ev_gate": 500000, "max_time": 90.0} for seed in [42, 20261202]]
        pairs = [(training_handles[0], training_handles[1], sim.make_options(**opt)) for opt in training_options]
        training = sim.run_batch(pairs, n_threads=1, training=True)
        repeated = sim.run_batch(pairs, n_threads=1, training=True)
        require([bytes(x) for x in training] == [bytes(x) for x in repeated], f"Training is not deterministic: {cid}")
        outputs[cid + ".json"] = {"case_id": cid, "job": job,
            "packed_replay": [packed(h) for h in handles], "strict_replay": strict_runs[0],
            "training": {"derivation": "Same full geometry and gem_lens; remove injected activation_order; no replay_initial/rng_state; make_options defaults plus explicit options.",
                         "packed": [packed(h) for h in training_handles],
                         "options": [value(opt) for _, _, opt in pairs],
                         "results": [result_data(r) for r in training]}}
        summary.append({"case_id": cid, "replay_events": len(strict_runs[0]["events"]),
                        "replay_ticks": result.ticks, "training_seeds": [42, 20261202]})
    require(git("rev-parse", "HEAD") == head and sha(ROOT / ".git/index") == index, "Git identity changed")
    require(all(sha(local_file(p)) == h for p, h in dependencies.items()), "Dependency changed during prepare")
    bundle.mkdir(parents=True)
    for name, data in outputs.items():
        write(bundle / name, data)
    write(bundle / "abi.json", {"structures": abi, "item_ids": sim.item_ids,
                               "float_encoding": "IEEE-754 f64 big-endian hex; no process pointers serialized"})
    receipt = {"schema": 1, "status": "preflight_reference_ready_not_prototype_validated",
        "baseline_dll_sha256": DLL_SHA, "runtime_canonical_sha256": runtime_canonical_sha,
        "head": head, "index_sha256": index, "source_files_verified": source_count,
        "dependencies": dependencies, "artifacts": {p.name: sha(p) for p in sorted(bundle.iterdir())},
        "cases": summary, "replay_repetitions": 2, "training_repetitions": 2,
        "native_threads": 1, "priority": "BelowNormal", "builds": 0, "timing_samples": 0,
        "not_proved": ["prototype equivalence", "dynamic mechanism hits for every selected item",
                       "RNG/floating environment final-state equality", "population representativeness",
                       "speedup", "DES statistical equivalence"]}
    write(bundle / "receipt.json", receipt)
    print(json.dumps({k: v for k, v in receipt.items() if k not in {"dependencies", "artifacts"}}, ensure_ascii=False, indent=2))


def verify(bundle):
    receipt = load(bundle / "receipt.json")
    require(receipt["schema"] == 1 and receipt["status"] == "preflight_reference_ready_not_prototype_validated",
            "Unsupported receipt")
    require(receipt["baseline_dll_sha256"] == DLL_SHA, "Wrong reference baseline")
    expected_artifacts = {"abi.json"} | {case["case_id"] + ".json" for case in receipt["cases"]}
    require(set(receipt["artifacts"]) == expected_artifacts, "Incomplete artifact registry")
    require({p.name for p in bundle.iterdir()} == expected_artifacts | {"receipt.json"},
            "Unexpected bundle contents")
    for name, expected in receipt["dependencies"].items():
        require(sha(local_file(name)) == expected, f"Dependency changed: {name}")
    for name, expected in receipt["artifacts"].items():
        path = (bundle / name).resolve()
        require(path.is_relative_to(bundle), f"Artifact escaped bundle: {name}")
        require(sha(path) == expected, f"Artifact changed: {name}")
    source_check()
    print(json.dumps({"status": "verified", "cases": len(receipt["cases"]),
                      "source_files_verified": 714, "native_runs": 0}, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "verify"])
    parser.add_argument("--bundle", type=Path, default=DEFAULT_BUNDLE)
    args = parser.parse_args()
    bundle = args.bundle.resolve()
    require(bundle.is_relative_to(ROOT / "output/_v1110") and bundle != ROOT / "output/_v1110", "Bundle must be under output/_v1110")
    {"prepare": prepare, "verify": verify}[args.action](bundle)


if __name__ == "__main__":
    main()
