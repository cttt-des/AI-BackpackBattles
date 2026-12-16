"""Directed tests for the public no-log batch ABI. Use run_native_managed.py."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import ctypes as ct
import hashlib
import json
import os
from pathlib import Path
import random
import sys
from threading import Barrier

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backpack_native.sim import BattleResult, NativeSimulator, PackedSide, BattleOptions


def check(sim, cycles=1000):
    if ct.sizeof(BattleResult) != 400:
        raise RuntimeError("Unexpected BattleResult ABI")
    lib = sim.lib
    case = json.loads((ROOT / "backpack_native/selftest_case.json").read_bytes())
    player, opponent = (sim.pack_side(case[k], strict=True) for k in ("player", "opponent"))
    stats = dict(batches=0, comparisons=0, cycles=cycles)

    def batch(rows, nt, *, bad=()):
        n = len(rows)
        a = (PackedSide*n)(*[row[0].side for row in rows])
        b = (PackedSide*n)(*[row[1].side for row in rows])
        opts = (BattleOptions*n)(*[row[2] for row in rows])
        results = (BattleResult*n)()
        ct.memset(results, 0xA5, ct.sizeof(results))
        for i in bad:
            # The pointer ABI has no allocation length. A fabricated large
            # count would ask the validator to walk beyond the item buffer.
            a[i].n_items = -1
        lib.gd_sim_run_batch_training(n, a, b, opts, results, nt)
        error = lib.gd_sim_last_error()
        failed = lib.stage0_failed_index()
        stats["batches"] += 1
        if error:
            if any(bytes(results)):
                raise AssertionError(("failure did not clear outputs", error, failed))
        elif failed != -1:
            raise AssertionError(("stale failure", failed))
        return error, failed, [bytes(r) for r in results]

    def expect(rows, nt, expected):
        error, failed, got = batch(rows, nt)
        if error or got != expected:
            pos = next((i for i, r in enumerate(got) if r != expected[i]), None)
            raise AssertionError(("batch mismatch", stats["batches"], nt, error, failed, pos))
        stats["comparisons"] += len(rows)

    # Same lineup, both a cold and a warm out-of-domain options check.
    invalid = sim.make_options(custom_health_multiplier=-1000001.0)
    row = [(player, opponent, invalid)]
    cold = batch(row, 1)
    if cold[:2] != (-5, 0):
        raise AssertionError(("cold domain", cold[:2]))
    normal = [(player, opponent, sim.make_options(seed=42))]
    if batch(normal, 1)[0] or batch(row, 1) != cold:
        raise AssertionError("warm domain must reject the same options")
    # Magic Ring reads the seed during assembly. Alternate both seed and
    # reseed on identical packed inputs, then revisit the first configuration.
    # Mode 2 never borrows an opening image, even after an identical request.
    modes = lib.stage0_run_batch
    modes.argtypes = [ct.POINTER(PackedSide), ct.POINTER(PackedSide),
                      ct.POINTER(BattleOptions), ct.POINTER(BattleResult),
                      ct.c_int32, ct.c_int32, ct.c_int32]
    modes.restype = ct.c_int32
    if not any(p.items[i].item_id == 273 for p in (player.side, opponent.side)
               for i in range(p.n_items)):
        raise AssertionError("expected a seed-dependent opening fixture")
    alternating = [(player, opponent, sim.make_options(
        seed=42+i%2, reseed_after_player_character=bool(i & 2),
        label_rng_enabled=bool(i & 4), record_per_item=bool(i & 8),
        formal_ev_gate=500000, max_time=90.0)) for i in range(16)]
    reference = []
    for p, o, opt in alternating:
        result = BattleResult()
        if modes(ct.byref(p.side), ct.byref(o.side), ct.byref(opt), ct.byref(result), 1, 2, 0) != 1:
            raise AssertionError("seed-dependent frame reference failed")
        reference.append(bytes(result))
    for nt in (1, 8, 3, 1):
        expect(alternating + alternating[::-1], nt, reference + reference[::-1])
    # Exercise a one-off seed, return to the original, then request the
    # replacement three times. Explicit combat RNG state can vary on a hit.
    switches = []
    switch_reference = []
    for i, seed in enumerate((900, 901, 900, 902, 902, 902, 900)):
        opt = sim.make_options(seed=seed, reseed_after_player_character=seed == 902,
                               rng_state=0x123456789ABCDEF0 + i,
                               formal_ev_gate=500000, max_time=90.0)
        result = BattleResult()
        if modes(ct.byref(player.side), ct.byref(opponent.side), ct.byref(opt),
                 ct.byref(result), 1, 2, 0) != 1:
            raise AssertionError("seed switch frame reference failed")
        switches.append((player, opponent, opt))
        switch_reference.append(bytes(result))
    for nt in (1, 8, 1):
        expect(switches * 4, nt, switch_reference * 4)
    # A fresh allocation of identical contents must supersede all old borrows.
    order = list(range(player.side.n_items))
    first = sim.pack_side(case["player"], activation_order=order)
    second = sim.pack_side(case["player"], activation_order=order)
    options = sim.make_options(seed=43)
    rc, _, ref = batch([(first, opponent, options)], 1)
    if rc:
        raise AssertionError(("activation order", rc))
    for i, value in enumerate(reversed(order)):
        first.side.activation_order[i] = value
    expect([(second, opponent, options)], 1, ref)

    # A tiny, varied set keeps repeated pool lifecycle checks affordable.
    rows = [(player, opponent, sim.make_options(seed=100+i, max_ticks=2+i%4,
             record_per_item=bool(i%2), reseed_after_player_character=bool(i%3)))
            for i in range(32)]
    rc, _, expected = batch(rows, 1)
    if rc:
        raise AssertionError(("short batch", rc))
    for nt in (2, 3, 2, 3, 2, 4, 8, 2):
        expect(rows, nt, expected)
    # Unlike invalid side counts, option errors keep every row in the
    # same digest group. Stealing must preserve the first original error.
    faulty = rows.copy()
    faulty[3] = (player, opponent, sim.make_options(max_time=float("nan")))
    for i in (7, 15, 23, 31):
        faulty[i] = (player, opponent, invalid)
    for nt in (1, 2, 3, 8):
        if batch(faulty, nt)[:2] != (-104, 3):
            raise AssertionError(("same-group failure order", nt))
        expect(rows, nt, expected)
    for bad in ((3, 7), (3, 7, 15, 23, 31), tuple(range(3, 32))):
        reference = batch(rows, 1, bad=bad)
        if reference[:2] != (-105, 3):  # -100 - input::Error::item_count
            raise AssertionError(("serial failure", reference[:2]))
        for nt in (2, 4, 8):
            if batch(rows, nt, bad=bad) != reference:
                raise AssertionError(("failure order", nt, bad))
            expect(rows, nt, expected)
    rng = random.Random(76)
    for n in (0, 1, 15, 16, 17, 1023, 1024, 1025, 2000):
        indices = [i%32 for i in range(n)]
        rng.shuffle(indices)
        expect([rows[i] for i in indices], 8, [expected[i] for i in indices])
    for i in range(cycles):
        nt = (2, 3, 2, 4, 8)[i%5]
        pos = i%32
        expect(rows[pos:]+rows[:pos], nt, expected[pos:]+expected[:pos])
    # Keep an error on one caller while the other completes a valid batch.
    # The native status must belong to the caller, independent of worker count.
    checkpoint = Barrier(2, timeout=30)

    def fail_then_read():
        error, index, _ = batch(rows, 3, bad=(3, 7))
        checkpoint.wait()
        checkpoint.wait()
        if (error >= 0 or index != 3 or lib.gd_sim_last_error() != error
                or lib.stage0_failed_index() != index):
            raise AssertionError("thread-local error leaked across callers")
        expect(rows, 3, expected)

    def succeed_between_reads():
        checkpoint.wait()
        expect(rows, 8, expected)
        checkpoint.wait()
        expect(rows, 2, expected)

    with ThreadPoolExecutor(max_workers=2) as callers:
        futures = [callers.submit(fn) for fn in (fail_then_read, succeed_between_reads)]
        for f in futures:
            f.result()
    return stats


def main():
    if not os.environ.get("NATIVE_BUILD_SESSION"):
        raise SystemExit("Run via output/_v1110/run_native_managed.py")
    import psutil
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    parser = argparse.ArgumentParser()
    parser.add_argument("--dll", required=True, type=Path)
    args = parser.parse_args()
    result = check(NativeSimulator(lib_path=args.dll.resolve()))
    print(json.dumps(dict(result, dll_sha256=hashlib.sha256(args.dll.read_bytes()).hexdigest())))


if __name__ == "__main__":
    main()
