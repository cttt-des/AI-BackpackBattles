"""Managed, isolated PreparedBatch checks against the existing Python binding."""
import argparse
import ctypes as c
import hashlib
import json
import os
from pathlib import Path
import sys
import gc
import weakref
from copy import deepcopy
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "backpack_native"
sys.path.insert(0, str(ROOT))

from backpack_native import sim as s
from native_sim_cpp.prepared_batch import PreparedBatch


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def raises(kind, fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except kind as exc:
        return str(exc)
    raise AssertionError(f"{kind.__name__} expected")


def main():
    if not __debug__ or not os.environ.get("NATIVE_BUILD_SESSION"):
        raise RuntimeError("Use the managed launcher with assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dll", type=Path, required=True)
    dll = parser.parse_args().dll.resolve(strict=True)
    case = A / "selftest_case.json"
    sim = s.NativeSimulator(lib_path=dll, runtime_path=A / "gd_core_runtime.json")
    assert c.sizeof(s.BattleResult) == 400
    fixture = json.loads(case.read_bytes())
    p, q = fixture["player"], fixture["opponent"]
    a = dict(seed=43, round_id=18, label_rng_enabled=False)
    b = dict(a, seed=29, record_per_item=True)
    pairs = [(p, q, a), (q, p, b), (deepcopy(p), q, a), (p, q, dict(a))] * 2
    frozen = deepcopy(pairs)
    seeds = [-1, 2**64, 2**80 + 33, -(2**65) + 19, 7, 8, 9, 10]

    observed = []
    pack_side = sim.pack_side
    def pack(*args, **kwargs):
        handle = pack_side(*args, **kwargs)
        observed.append(weakref.ref(handle))
        return handle

    # No mock call history retaining handles, inputs or options during GC.
    with patch.object(sim, "pack_side", pack), patch.object(sim, "make_options", wraps=sim.make_options) as make:
        batch = PreparedBatch(sim, pairs, strict=True)
        assert len(observed) == make.call_count == 3
    p["backpack"]["items"].clear()
    q.clear()
    a.update(seed=999, max_time=float("nan"))
    b.clear()
    pairs.clear()
    del p, q, fixture, a, b, pairs, make
    gc.collect()
    assert all(ref() is not None for ref in observed)

    def reference(training, nt, override):
        rows = []
        for i, (player, opponent, kwargs) in enumerate(frozen):
            opts = dict(kwargs, seed=override[i]) if override is not None else kwargs
            rows.append((player, opponent, sim.make_options(**opts)))
        result = sim.run_batch(rows, training=training, n_threads=nt)
        assert sim.lib.gd_sim_last_error() == 0 and len(result) == len(rows)
        return b"".join(bytes(row) for row in result)

    def check(training, nt, override=None):
        expected = reference(training, nt, override)
        with patch.object(sim, "pack_side", side_effect=AssertionError("repacked")), \
             patch.object(sim, "make_options", side_effect=AssertionError("rebuilt options")):
            got = batch.run(training=training, n_threads=nt, seeds=override)
        assert isinstance(got, s.BattleResult * len(frozen))
        assert bytes(got) == expected and len(expected) == 400 * len(frozen)
        return got

    empty = PreparedBatch(sim, [])
    for mode in (False, True):
        assert isinstance(empty.run(training=mode, seeds=[]), s.BattleResult * 0)
    raises(ValueError, empty.run, seeds=[1])
    p, q, a = frozen[0]
    handle = sim.pack_side(p)
    raises(TypeError, PreparedBatch, sim, [(handle, q, a)])
    raises(TypeError, PreparedBatch, sim, [(p, handle, a)])
    raises(TypeError, PreparedBatch, sim, [(p, q, sim.make_options())])
    unknown = dict(p, items=[dict(key="__no_such_item__", occupied=[])])
    raises(ValueError, PreparedBatch, sim, [(unknown, q, a)], strict=True)
    raises(OverflowError, PreparedBatch, sim, range(2**31))

    raises(ValueError, PreparedBatch, sim, range(65537))
    large = PreparedBatch(sim, [frozen[0]] * 1025)
    raises(ValueError, large.run)

    # Temporary dicts from indexed access must survive until deduplication ends.
    class Rows:
        def __len__(self):
            return 20

        def __getitem__(self, index):
            return p, q, dict(a, seed=index)

    rows = Rows()
    jobs = [(p, q, sim.make_options(**rows[i][2])) for i in range(len(rows))]
    expected = sim.run_batch(jobs, n_threads=8, training=True)
    assert sim.lib.gd_sim_last_error() == 0
    assert bytes(PreparedBatch(sim, rows).run(training=True)) == b"".join(map(bytes, expected))

    invalid = PreparedBatch(sim, [frozen[0], (p, q, dict(a, max_time=float("nan")))])
    errors = []
    checks = 0
    for mode in (False, True):
        for nt in (1, 8):
            original = check(mode, nt)
            saved = bytes(original)
            replaced = check(mode, nt, seeds)
            assert c.addressof(replaced) != c.addressof(original)
            assert bytes(replaced) != saved and bytes(original) == saved
            raises(ValueError, batch.run, training=mode, seeds=seeds[:-1])
            raises(ValueError, batch.run, training=mode, seeds=seeds + [1])
            raises(TypeError, batch.run, training=mode, seeds=seeds[:-1] + [object()])
            restored = check(mode, nt)
            assert bytes(restored) == bytes(original) == saved
            errors.append(raises(RuntimeError, invalid.run, training=mode, n_threads=nt))
            assert sim.lib.gd_sim_last_error() != 0 and sim.lib.stage0_failed_index() == 1
            assert bytes(check(mode, nt)) == saved
            assert bytes(original) == saved
            checks += 4
    print(json.dumps(dict(ok=True, dll=sha(dll), case=sha(case), rows=len(frozen), lazy_rows=len(rows),
                          unique_sides=len(observed), unique_options=3, result_bytes=400,
                          matched_batches=checks, threads=[1, 8], training=[False, True],
                          native_errors=errors)))


if __name__ == "__main__":
    main()
