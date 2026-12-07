"""Managed release API smoke; reuses final-DLL semantics rather than re-running the corpus."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    if not os.environ.get("NATIVE_BUILD_SESSION"):
        raise RuntimeError("Run through output/_v1110/run_native_managed.py")
    import psutil
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    from backpack_native import get_simulator, run_mc
    from backpack_native.sim import NativeSimulator
    case = json.loads((ROOT / "backpack_native/selftest_case.json").read_bytes())
    player, opponent = case["player"], case["opponent"]
    for workers in (1, 2, 8):
        assert run_mc(player, opponent, seed=42, runs=2, workers=workers) == case["expected"], workers
    explicit = get_simulator()
    default = NativeSimulator()
    assert default.data == explicit.data
    def results(sim):
        p, o = sim.pack_side(player, strict=True), sim.pack_side(opponent, strict=True)
        pairs = [(p, o, sim.make_options(seed=seed, round_id=p.round_id,
                  formal_ev_gate=500000, max_time=90.0)) for seed in (42, 43)]
        return [bytes(result) for result in sim.run_batch(pairs, n_threads=1, training=True)]
    assert results(default) == results(explicit)
    from trainer.native_backend import DEFAULT_RUNTIME, load_native
    assert results(load_native(DEFAULT_RUNTIME)) == results(explicit)
    report = dict(status="passed", workers_compatibility=[1, 2, 8],
                  default_vs_explicit="same runtime and full400B results",
                  trainer_runtime="same manifest and full400B results",
                  multithreading_speedup_claimed=False,
                  dll_sha256=hashlib.sha256((ROOT / "backpack_native/libgdcore.dll").read_bytes()).hexdigest(),
                  binding_sha256=hashlib.sha256((ROOT / "backpack_native/sim.py").read_bytes()).hexdigest())
    destination = ROOT / "docs/validation/static519_release_api.json"
    destination.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
