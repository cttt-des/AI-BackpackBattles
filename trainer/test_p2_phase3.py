"""P2 复用开关的纯 Python 对照，所有战斗均由固定数据代替。"""
from copy import deepcopy
from itertools import product
import math
import random
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from trainer import p2_search as p2
from trainer import native_backend as backend


REPORT = 3_000_000
FIRST = REPORT + 1_000_000
SECOND = REPORT + 2_000_000
POOL = [{"n": 0}, {"n": 1}]
CONFIG = dict(seed=1000, seed_base=REPORT, seeds=2, workers=8,
              max_iters=10, patience=2, n_cands=6, topk=3, accept=0.02)


def _candidate(n):
    # 布局键相同，生命不同。第二个候选只在第一组种子胜过起点。
    return {"items": [{"id": "Bag", "at": [0, 0]}], "health_override": 100 + n,
            "_action": "change"}


def _number(cand):
    return cand["health_override"] - 100


class SearchTests(unittest.TestCase):
    def setUp(self):
        scoring = patch.object(p2, "analytic_score", return_value={"A": 0, "B": 0, "B_edges": 0})
        scoring.start()
        self.addCleanup(scoring.stop)

    def _lineage(self, confirm, **flags):
        # 两种确认方式将走不同轨迹，入选后下一轮的第一名由当前解决定。
        batches, proposals, logs = [], [], []
        rows = {
            0: {REPORT: "0000", FIRST: "0000", SECOND: "0000"},
            1: {REPORT: "0001", FIRST: "1100", SECOND: "0000"},
            2: {REPORT: "1100", FIRST: "1110", SECOND: "0111"},
        }

        def run(jobs, workers):
            cand, _, seed = jobs[0]
            self.assertEqual(workers, 8)
            self.assertEqual(jobs, [(cand, opp, seed + 10000*i + k)
                                    for i, opp in enumerate(POOL) for k in range(2)])
            batches.append((_number(cand), seed))
            return [int(w) for w in rows[_number(cand)][seed]]

        def propose(index, cur, rng, items, bags, n, menu):
            proposals.append((_number(cur), rng.random()))
            a, b = (_candidate(1), _candidate(2)) if not _number(cur) else (_candidate(2), _candidate(1))
            return [a, deepcopy(a), b, b]

        with patch.object(p2, "_run_jobs", run), patch.object(p2, "propose_candidates", propose):
            result = p2.search_lineage(None, _candidate(0), POOL, [], [],
                                       dict(CONFIG, confirm=confirm, **flags), logs.append)
        return (result, proposals, logs), batches

    def test_closed_loop_and_batch_counts(self):
        for confirm in (1, 2):
            control, original = self._lineage(confirm)
            result, proposals, logs = control
            steps = [{"iter": 0, "delta": 0.5, "wr": 0.25, "action": "change"},
                     {"iter": 1, "delta": 0.25, "wr": 0.5, "action": "change"}]
            if confirm == 2:
                steps = [{"iter": 0, "delta": 0.75, "wr": 0.5, "action": "change"}]
            self.assertEqual(result, (_candidate(2), 0.0, 0.5, steps))
            rng = random.Random(1000)
            starts = [0, 1, 2, 2] if confirm == 1 else [0, 2, 2]
            self.assertEqual(proposals, [(n, rng.random()) for n in starts])
            self.assertIn("patience 2 reached", logs[-1])
            self.assertEqual(sum("reject (noise)" in x for x in logs), 0 if confirm == 1 else 2)
            self.assertEqual(len(original), 17 if confirm == 1 else 18)
            for reuse, merge, pack in product((False, True), repeat=3):
                with self.subTest(confirm=confirm, reuse=reuse, merge=merge, pack=pack):
                    trace, calls = self._lineage(confirm, reuse_trials=reuse, merge_duplicates=merge,
                                                reuse_opponents=pack)
                    self.assertEqual(trace, control)
                    saved = reuse * (5 if confirm == 1 else 2) + merge * (2 if confirm == 1 else 4)
                    self.assertEqual(len(calls), len(original) - saved)
                    self.assertEqual([x for x in calls if x[1] == REPORT],
                                     [x for x in original if x[1] == REPORT])
                    if reuse and confirm == 1:
                        self.assertNotIn(SECOND, [s for _, s in calls])

    def test_proposal_duplicate_slots_and_rng(self):
        def move(index, cur, rng):
            return {"items": [{"id": "Bag", "at": [0, rng.randrange(1000)]}]}

        rng, ref = random.Random(1000), random.Random(1000)
        proposals = p2.propose_candidates(None, {}, rng, [], [], n=6, menu=[(move, 1)])
        for i in range(0, 6, 2):
            ref.choices([move], weights=[1])
            self.assertIs(proposals[i], proposals[i + 1])
            self.assertEqual(proposals[i]["items"][0]["at"], [0, ref.randrange(1000)])
        self.assertEqual(rng.getstate(), ref.getstate())

    def test_strict_accept_boundary(self):
        pool = [{} for _ in range(100)]

        def run(jobs, workers):
            return [_number(jobs[0][0])] * 4 + [0] * 196

        with patch.object(p2, "_run_jobs", run), \
             patch.object(p2, "propose_candidates", return_value=[_candidate(1)]):
            for accept in (math.nextafter(0.02, 0), 0.02, math.nextafter(0.02, 1)):
                cfg = dict(CONFIG, max_iters=1, accept=accept, reuse_trials=True, merge_duplicates=True)
                *_, steps = p2.search_lineage(None, _candidate(0), pool, [], [], cfg, lambda _: None)
                self.assertEqual([s["delta"].hex() for s in steps], [0.02.hex()] if accept < 0.02 else [])

    def test_invalid_samples_are_filtered_and_retried(self):
        with patch.object(p2, "_run_jobs", return_value=[-1, -1, 1, -1]) as run:
            cand = _candidate(1)
            self.assertEqual(p2.evaluate_player_wr(cand, POOL, FIRST, 2, 8)["per"], [0.0, 1.0])
            cache = {}
            for _ in range(2):
                self.assertEqual(p2._trial(cand, [0, 0], POOL, FIRST, 2, 8, cache), (0.5, None))
            self.assertEqual(run.call_count, 3)
            self.assertFalse(cache)

        def partial(jobs, workers):
            return [0] * 4 if not _number(jobs[0][0]) else [1, -1, 1, 1]

        with patch.object(p2, "_run_jobs", side_effect=partial) as run, \
             patch.object(p2, "propose_candidates", return_value=[cand]):
            cfg = dict(CONFIG, max_iters=1, reuse_trials=True, merge_duplicates=True)
            *_, steps = p2.search_lineage(None, _candidate(0), POOL, [], [], cfg, lambda _: None)
            self.assertEqual(steps[0]["delta"], 1.0)
            self.assertEqual([call.args[0][0][2] for call in run.call_args_list],
                             [REPORT, FIRST, FIRST, REPORT, FIRST])

    def test_full_candidate_content_including_mutation_and_seed(self):
        cache, cand = {}, _candidate(1)
        with patch.object(p2, "_run_jobs", return_value=[0] * 4) as run:
            for seed in (FIRST, SECOND):
                p2._trial(cand, [0, 0], POOL, seed, 2, 8, cache)
            for gems in ([None, 1], [1, None]):
                cand["items"][0]["gems"] = gems
                p2._trial(cand, [0, 0], POOL, FIRST, 2, 8, cache)
            p2._trial(deepcopy(cand), [0, 0], POOL, FIRST, 2, 8, cache)
            self.assertEqual(run.call_count, 4)

    def test_delta_subtracts_before_summing(self):
        base = [1.0, 0.0]
        with patch.object(p2, "_run_jobs", return_value=[1, 0, 0, 1, 1, 0]):
            delta = p2.paired_mean_delta({}, base, POOL, FIRST, 3, 8)
        self.assertEqual(delta.hex(), ((1/3 - 1 + 2/3) / 2).hex())
        self.assertNotEqual(delta, (1/3 + 2/3) / 2 - 0.5)

    def test_trial_key_includes_pool_order_nested_values_and_reference(self):
        pool = [{"items": [{"id": "Bag"}]}, {"items": []}]
        cache = {}
        with patch.object(p2, "_run_jobs", return_value=[0, 0]) as run:
            def trial(base):
                return p2._trial({}, base, pool, FIRST, 1, 8, cache)[0]

            self.assertEqual(trial([0, 0]), 0)
            pool.reverse()
            self.assertEqual(trial([0, 0]), 0)
            pool[1]["items"][0]["id"] = "Purse"
            self.assertEqual(trial([0, 0]), 0)
            self.assertEqual(trial([1, 0]), -0.5)
            self.assertEqual(trial([1, 0]), -0.5)
            self.assertEqual(run.call_count, 4)

    def test_private_pool_isolated_from_log_callback(self):
        pool = deepcopy(POOL)

        def log(_):
            pool[0]["n"] = 9
            pool.reverse()

        def run(jobs, workers):
            self.assertEqual([opp["n"] for _, opp, _ in jobs], [0, 0, 1, 1])
            return [0] * len(jobs)

        with patch.object(p2, "_run_jobs", run), \
             patch.object(p2, "propose_candidates", return_value=[_candidate(1)] * 2):
            cfg = dict(CONFIG, max_iters=1, merge_duplicates=True)
            p2.search_lineage(None, _candidate(0), pool, [], [], cfg, log)
        self.assertNotEqual(pool, POOL)


class NativeBatchTests(unittest.TestCase):
    def setUp(self):
        self.err = 0
        self.packs = []
        self.player, self.opponent = {"items": []}, {"items": [{"at": [1, 0]}]}
        self.jobs = [(self.player, self.opponent, 1), (self.player, self.opponent, 2)]

        def pack(lineup, strict):
            if "invalid" in lineup:
                raise ValueError()
            self.packs.append(lineup)
            return SimpleNamespace(round_id=1)

        self.sim = SimpleNamespace(
            lib=SimpleNamespace(gd_sim_last_error=lambda: self.err, stage0_failed_index=lambda: 1),
            make_options=lambda **kwargs: kwargs,
            pack_side=pack,
            run_batch=lambda batch, **kwargs: [
                SimpleNamespace(formal_ev_capped=0, player_wins=0) for _ in batch])
        loader = patch.object(backend, "load_native", return_value=self.sim)
        self.loader = loader.start()
        self.addCleanup(loader.stop)

    def test_failure_is_not_all_losses(self):
        self.err = -108
        invalid = [({"invalid": True}, self.opponent, 3)]
        self.assertEqual(backend.run_jobs(None, invalid, 2), [-1])
        with self.assertRaisesRegex(RuntimeError, "batch index 1, job 2"):
            backend.run_jobs(None, invalid + self.jobs, 2)
        self.err = 0
        self.assertEqual(backend.run_jobs(None, self.jobs, 2), [0, 0])

    def test_require_batch_status_before_running(self):
        exports = ("gd_sim_run_batch_training", "gd_sim_last_error", "stage0_failed_index")
        for missing in exports:
            lib = SimpleNamespace(**{symbol: object() for symbol in exports if symbol != missing})
            with self.assertRaisesRegex(ValueError, missing):
                backend._require_batch_api(lib)

    def test_single_player_slot_mutation_eviction_and_failed_pack(self):
        other = {"items": [{"id": "Bag"}]}
        with backend.frozen_opponent_pool([self.opponent]):
            backend.run_jobs(None, self.jobs, 2)
            backend.run_jobs(None, self.jobs, 2)
            self.player["items"].append({"id": "Purse"})
            backend.run_jobs(None, self.jobs, 2)
            backend.run_jobs(None, [(other, self.opponent, 17)], 2)
            backend.run_jobs(None, self.jobs, 2)
            self.player["invalid"] = True
            self.assertEqual(backend.run_jobs(None, self.jobs, 2), [-1, -1])
            del self.player["invalid"]
            self.assertEqual(backend.run_jobs(None, self.jobs, 2), [0, 0])
        self.assertEqual(sum(x is self.player for x in self.packs), 4)
        self.assertEqual(sum(x is self.opponent for x in self.packs), 1)
        self.assertEqual(sum(x is other for x in self.packs), 1)

    def test_pool_lifetime_content_and_runtime(self):
        with backend.frozen_opponent_pool([self.opponent]):
            backend.run_jobs(None, self.jobs, 2)
            backend.run_jobs(None, self.jobs, 2)
            self.opponent["items"][0]["at"][0] = 2
            backend.run_jobs(None, self.jobs, 2)
            self.loader.return_value = SimpleNamespace(**vars(self.sim))
            backend.run_jobs(None, self.jobs, 2)
        backend.run_jobs(None, self.jobs, 2)
        self.assertEqual(sum(x is self.opponent for x in self.packs), 4)
        self.assertEqual(sum(x is self.player for x in self.packs), 3)


if __name__ == "__main__":
    unittest.main()
