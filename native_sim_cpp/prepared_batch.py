"""Opt-in, reusable input snapshot for the repository's 1.1.10 Python binding."""

from collections.abc import Sequence

from backpack_native.sim import BattleOptions, BattleResult, NativeSimulator, PackedSide


class PreparedBatch:
    """Pack (player dict, opponent dict, make_options kwargs) triples once.

    Inputs must be stable during construction. Rebuild to pick up changes.
    Repeated references within the batch share packing, never across batches.
    This uses the regular pack_side defaults (no custom gem or activation views).
    Like NativeSimulator.run_batch, requires an initialized, stable registry.
    """

    def __init__(self, sim: NativeSimulator, pairs: Sequence, *, strict: bool = False):
        n = len(pairs)
        if n > 2**31 - 1:
            raise OverflowError("Batch size exceeds the native int32 range")
        if n > 65536:
            raise ValueError("Native batches support at most 65536 rows")
        self._lib = sim.lib
        self._players = (PackedSide * n)()
        self._opponents = (PackedSide * n)()
        self._options = (BattleOptions * n)()
        sides = {}
        options = {}

        def pack(side):
            if not isinstance(side, dict):
                raise TypeError("Expected a lineup dict")
            key = id(side)
            if key not in sides:
                # Hold the original as well, even for lazy sequences that
                # create a different object each time an index is read.
                sides[key] = (side, sim.pack_side(side, strict=strict))
            return sides[key][1].side

        for i in range(n):
            player, opponent, kwargs = pairs[i]
            self._players[i] = pack(player)
            self._opponents[i] = pack(opponent)
            key = id(kwargs)
            if key not in options:
                options[key] = (kwargs, sim.make_options(**kwargs))
            self._options[i] = options[key][1]
        # PackedSide contains pointers into arrays owned by these handles.
        self._handles = tuple(handle for _, handle in sides.values())

    def run(self, *, n_threads: int = 8, training: bool = False, seeds: Sequence[int] | None = None):
        """Run all rows, returning a fresh ctypes array in input order.

        Optional seeds override only this call's seed fields, following
        make_options' uint64 wrapping. Explicit RNG state is passed through unchanged.
        """
        opts = self._options
        n = len(opts)
        if not training and n > 1024:
            raise ValueError("Non-training batches support at most 1024 rows")
        if seeds is not None:
            if len(seeds) != n:
                raise ValueError("Expected one seed per row")
            opts = type(opts).from_buffer_copy(opts)
            for i in range(n):
                opts[i].seed = int(seeds[i]) & 0xFFFFFFFFFFFFFFFF
        results = (BattleResult * n)()
        if n:
            lib = self._lib
            run = lib.gd_sim_run_batch_training if training else lib.gd_sim_run_batch
            run(n, self._players, self._opponents, opts, results, int(n_threads))
            error = lib.gd_sim_last_error()
            if error:
                raise RuntimeError(f"Native batch failed ({error}), batch index {lib.stage0_failed_index()}")
        return results
