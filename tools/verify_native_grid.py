"""Smoke-test grid selection on a candidate DLL, including repeated public calls.

Use the managed launcher. Every setting needs a fresh process because B1 latches
the environment on first use. No release DLL or build manifest is modified.
"""
from __future__ import annotations

import argparse
import ctypes as ct
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import psutil

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backpack_native.sim import BattleOptions, BattleResult, NativeSimulator, PackedSide
from tools.verify_native_phase3 import check


def probe(dll: Path) -> dict:
    sim = NativeSimulator(lib_path=dll, runtime_path=ROOT / "backpack_native/gd_core_runtime.json")
    case = json.loads((ROOT / "backpack_native/selftest_case.json").read_bytes())
    p, o = (sim.pack_side(case[k], strict=True) for k in ("player", "opponent"))
    lib = sim.lib
    lib.stage0_dispatches.restype = ct.c_uint64
    lib.stage0_run_batch.argtypes = [ct.POINTER(t) for t in
                                    (PackedSide, PackedSide, BattleOptions, BattleResult)] + [ct.c_int32]*3
    lib.stage0_copy_rng.argtypes = [ct.POINTER(ct.c_uint64), ct.c_uint32]
    if ct.sizeof(BattleResult) != 400:
        raise AssertionError("BattleResult ABI")
    flag = os.environ.get("BACKPACK_NATIVE_GRID")
    if flag is None:
        bits = 31
    elif 1 <= len(flag) <= 2 and flag.isascii() and flag.isdecimal() and int(flag) <= 31:
        bits = int(flag)
    else:
        bits = 0
    expected = 1 if bits & 4 else 59
    # Always before the first delayed callback. The last physical tick is
    # mandatory, even when all preceding waiting ticks have been folded.
    short = sim.make_options(seed=42, max_ticks=59, formal_ev_gate=500000)
    result = BattleResult()
    images = []
    for _ in range(2):
        lib.gd_sim_run_batch_training(1, ct.byref(p.side), ct.byref(o.side),
                                      ct.byref(short), ct.byref(result), 1)
        if (lib.gd_sim_last_error(), lib.stage0_failed_index(), result.ticks,
                lib.stage0_dispatches()) != (0, -1, 59, expected):
            raise AssertionError((flag, result.ticks, lib.stage0_dispatches()))
        images.append(bytes(result))
    if images[0] != images[1]:
        raise AssertionError("Repeated training call changed the result")

    def run(mode, options):
        rc = lib.stage0_run_batch(ct.byref(p.side), ct.byref(o.side), ct.byref(options),
                                  ct.byref(result), 1, mode, 1)
        rng = (ct.c_uint64*10)()
        if rc != 1 or lib.stage0_validate_log() != 1 or lib.stage0_copy_rng(rng, 10) != 1:
            raise AssertionError((flag, mode, rc, lib.stage0_last_error()))
        return bytes(result), bytes(rng), lib.stage0_event_count()

    for seed in (42, 43):
        options = sim.make_options(seed=seed, formal_ev_gate=500000, max_time=90.0)
        reference = run(2, options)
        for mode in (3, 1):
            if run(mode, options) != reference:
                raise AssertionError((flag, seed, mode))
    report = dict(flag=flag, dispatches=expected, short_sha256=hashlib.sha256(images[0]).hexdigest())
    if flag is None:
        report["batch_abi"] = check(sim)
    return report


def main():
    if not os.environ.get("NATIVE_BUILD_SESSION"):
        raise SystemExit("Run via output/_v1110/run_native_managed.py")
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    parser = argparse.ArgumentParser()
    parser.add_argument("--dll", type=Path, required=True)
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    dll = args.dll.resolve(strict=True)
    if args.worker:
        print(json.dumps(probe(dll)))
        return
    digest = hashlib.sha256(dll.read_bytes()).hexdigest()
    rows = []
    for flag in (None, "0", "4", "04", "31", "32", "031", "+4"):
        env = {k: v for k, v in os.environ.items() if not k.startswith("BACKPACK_NATIVE_")}
        if flag is not None:
            env["BACKPACK_NATIVE_GRID"] = flag
        output = subprocess.check_output(
            [sys.executable, "-B", "-X", "utf8", __file__, "--dll", str(dll), "--worker"],
            env=env, timeout=240)
        rows.append(json.loads(output))
    if len({r["short_sha256"] for r in rows}) != 1 or digest != hashlib.sha256(dll.read_bytes()).hexdigest():
        raise AssertionError("Short result or DLL changed")
    print(json.dumps(dict(dll_sha256=digest, runs=rows)))


if __name__ == "__main__":
    main()
