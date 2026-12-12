"""Use the versioned native simulator for trainer win-rate batches."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from functools import lru_cache
import hashlib
import importlib.util
import json
import marshal
import os
from pathlib import Path

from simulator.gd_core_engine import _MissingItem


DEFAULT_RUNTIME = Path(__file__).resolve().parents[1] / "dist/native_1_1_10"
_opponent_cache = ContextVar("opponent_cache", default=None)
_PLAYER_SLOT = object()


@contextmanager
def frozen_opponent_pool(pool):
    """Own packed opponents and at most one additional player for one search."""
    entries = {id(opponent): (opponent, None, None, None) for opponent in pool}
    token = _opponent_cache.set(entries)
    try:
        yield
    finally:
        _opponent_cache.reset(token)
        entries.clear()


def runtime_directory():
    selection = os.environ.get("BACKPACK_TRAINER_BACKEND", "auto")
    if selection == "python":
        return None
    directory = DEFAULT_RUNTIME if selection in ("auto", "native") else Path(selection)
    if selection == "auto" and not (directory / "manifest.json").is_file():
        return None
    return directory.resolve()


def _require_batch_api(lib):
    for symbol in ("gd_sim_run_batch_training", "gd_sim_last_error", "stage0_failed_index"):
        if not hasattr(lib, symbol):
            raise ValueError(f"The native trainer requires {symbol}")


@lru_cache(maxsize=1)
def load_native(directory):
    manifest = json.loads((directory / "manifest.json").read_bytes())
    if manifest["game_version"] != "1.1.10":
        raise ValueError("The trainer requires a 1.1.10 native runtime")
    binding = directory / "sim.py"
    dll = directory / manifest["library"]
    runtime = directory / "gd_core_runtime.json"
    for path in (binding, dll, runtime):
        with path.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if actual != manifest["sha256"][path.name]:
            raise ValueError(f"Unexpected contents in {path}")
    spec = importlib.util.spec_from_file_location("_backpack_trainer_native", binding)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    simulator = module.NativeSimulator(lib_path=dll, runtime_path=runtime)
    _require_batch_api(simulator.lib)
    return simulator


def run_jobs(directory, jobs, workers):
    sim = load_native(directory)
    packed = {}
    cache = _opponent_cache.get()

    def pack(lineup, *, player=False):
        key = id(lineup)
        if key not in packed:
            # Opponents own fixed entries. A change of candidate replaces
            # the single player slot without retaining an entire search tree.
            slot = key
            if cache is not None and player and key not in cache:
                slot = _PLAYER_SLOT
            entry = cache.get(slot) if cache is not None else None
            image = None
            if cache is not None and (slot is _PLAYER_SLOT or entry is not None):
                try:
                    image = marshal.dumps(lineup, 2)
                except (TypeError, ValueError, OverflowError):
                    pass
                if (image is not None and entry is not None and entry[0] is lineup
                        and entry[1] is sim and entry[2] == image):
                    packed[key] = entry[3]
                    return packed[key]
                if slot is _PLAYER_SLOT:
                    cache.pop(slot, None)
            try:
                packed[key] = sim.pack_side(lineup, strict=True)
            except (_MissingItem, TypeError, ValueError, KeyError):
                packed[key] = None
            if image is not None and packed[key] is not None:
                cache[slot] = (lineup, sim, image, packed[key])
        return packed[key]

    outcomes = [-1] * len(jobs)
    batches = []
    indices = []
    for index, (player, opponent, seed) in enumerate(jobs):
        player_side, opponent_side = pack(player, player=True), pack(opponent)
        if player_side is None or opponent_side is None:
            continue
        opts = sim.make_options(seed=seed, round_id=player_side.round_id,
                                below_master=bool(player.get("below_master", False)),
                                custom_health_multiplier=player.get("custom_health_multiplier", 100.0),
                                formal_ev_gate=500000, max_time=90.0)
        batches.append((player_side, opponent_side, opts))
        indices.append(index)
    if not batches:
        return outcomes
    results = sim.run_batch(batches, n_threads=workers, training=True)
    # The void ABI clears the whole output buffer on failure. Check the caller's
    # thread-local status before treating any zero as a legitimate defeat.
    error = sim.lib.gd_sim_last_error()
    if error:
        failed = sim.lib.stage0_failed_index()
        job = indices[failed] if 0 <= failed < len(indices) else None
        raise RuntimeError(f"Native batch failed ({error}), batch index {failed}, job {job}")
    for index, result in zip(indices, results, strict=True):
        if not result.formal_ev_capped:
            outcomes[index] = int(result.player_wins)
    return outcomes
