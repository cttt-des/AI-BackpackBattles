"""Check the packaged and extracted release APIs and print a JSON report to stdout."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def load_distribution():
    """Check the extracted runtime against the package before importing its binding."""
    directory = ROOT / "dist/native_1_1_10"
    manifest = json.loads((directory / "manifest.json").read_bytes())
    package = json.loads((ROOT / "backpack_native/manifest.json").read_bytes())
    if manifest != package or manifest["game_version"] != "1.1.10" or manifest["library"] != "libgdcore.dll":
        raise ValueError("Expected the matching 1.1.10 native release")
    for name in ("sim.py", "libgdcore.dll", "gd_core_runtime.json"):
        with (directory / name).open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != manifest["sha256"][name]:
                raise ValueError(f"Native distribution checksum failed for {name}")
    spec = importlib.util.spec_from_file_location("_native_dist_api", directory / "sim.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    sim = module.NativeSimulator(lib_path=directory / "libgdcore.dll",
                                 runtime_path=directory / "gd_core_runtime.json")
    for symbol in ("gd_sim_run_batch_training", "gd_sim_last_error", "stage0_failed_index"):
        if not hasattr(sim.lib, symbol):
            raise ValueError(f"Native distribution missing {symbol}")
    return sim


def main():
    if not __debug__:
        raise RuntimeError("Release verification requires Python assertions")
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
        records = [bytes(result) for result in sim.run_batch(pairs, n_threads=1, training=True)]
        assert not sim.lib.gd_sim_last_error()
        assert len(records) == len(pairs) and all(len(row) == 400 for row in records)
        return records

    reference = results(explicit)
    assert results(default) == reference
    assert results(load_distribution()) == reference
    report = dict(status="passed", workers_compatibility=[1, 2, 8],
                  default_vs_explicit="same runtime and full400B results",
                  distribution_runtime="same manifest and full400B results",
                  multithreading_speedup_claimed=False,
                  dll_sha256=hashlib.sha256((ROOT / "backpack_native/libgdcore.dll").read_bytes()).hexdigest(),
                  binding_sha256=hashlib.sha256((ROOT / "backpack_native/sim.py").read_bytes()).hexdigest())
    print(json.dumps(report))


if __name__ == "__main__":
    main()
