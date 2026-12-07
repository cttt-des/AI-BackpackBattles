"""Small PURE scheduler/statistics tests. Never load a DLL or start a worker."""
import collections
import copy
import ctypes
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("corpus_pairs_tests", ROOT / "output/_v1110/bench_native_corpus.py")
B = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(B)


def small_spec(tier="tier1"):
    return dict(tier=tier, seed=2026120401, groups=3 if tier == "tier1" else 12,
                groups_per_session=3 if tier == "tier1" else 6, sessions=1 if tier == "tier1" else 2,
                pass_repeats=[4, 4] if tier == "tier1" else [4, 6, 4, 6],
                chunks=[list(range(i*25, (i+1)*25)) for i in range(8)],
                logical_cpu=6, sibling_cpu=7, coordinator_cpus=[0, 1], max_compute_workers=3,
                global_warmup_s_per_session=0 if tier == "tier1" else 120,
                global_short_full200_calls=1 if tier == "tier1" else 0,
                worker_warmup_full200_calls=1 if tier == "tier1" else 8,
                wall_cap_s=300 if tier == "tier1" else 1800,
                cpu_cap_s=300 if tier == "tier1" else 1800,
                AA_failure_retains_all_AB=True, bootstrap_seed=2026121401, bootstrap_replications=10000,
                aa_gate=dict(tier1_abs_cpu_median_pct=2., tier2_abs_pooled_cpu_pct=1.,
                             tier2_abs_pooled_wall_pct=1., tier2_abs_session_cpu_pct=1.5,
                             tier2_abs_session_wall_pct=2., tier2_halfwidth_cpu_pct=2.,
                             tier2_halfwidth_wall_pct=2.5))


def fake_groups(spec, ratio=1.25, aa_scale=1.):
    groups = []
    for session in range(spec["sessions"]):
        for group in range(spec["groups_per_session"]):
            costs = {c: {m: dict(A=100.+group, B=(100.+group)*(aa_scale if c == "AA" else 1/ratio))
                         for m in B.METRICS} for c in ("AA", "AB")}
            groups.append(dict(session=session, group=group, costs=costs,
                               equivalent_battles_per_comparison=25*8*sum(spec["pass_repeats"])))
    return groups


class CorpusPairTests(unittest.TestCase):
    def test_whole200_schedule_balance_and_capacity(self):
        for tier, expected_total in (("tier1", 38400), ("tier2", 384000)):
            spec = small_spec(tier); B.validate_pairs_spec(spec)
            total = 0
            for session in range(spec["sessions"]):
                for group in range(spec["groups_per_session"]):
                    windows = list(B.pair_schedule(spec, session, group))
                    by_key = collections.defaultdict(list)
                    for w in windows:
                        self.assertEqual(len(w["indices"]), 25*w["repeat"])
                        self.assertEqual(set(w["indices"]), set(spec["chunks"][w["chunk"]]))
                        by_key[w["comparison"], w["chunk"]].append(w["pattern"])
                        total += 4*len(w["indices"])
                    for patterns in by_key.values():
                        self.assertEqual(patterns.count("ABBA"), len(spec["pass_repeats"])//2)
                        self.assertEqual(patterns.count("BAAB"), len(spec["pass_repeats"])//2)
                    for p in range(len(spec["pass_repeats"])):
                        for comparison in ("AA", "AB"):
                            actual = [i for w in windows if w["pass"] == p and w["comparison"] == comparison
                                      for i in set(w["indices"])]
                            self.assertEqual(sorted(actual), list(range(200)))
                    self.assertEqual([windows[i]["comparison"] for i in (0, 1)],
                                     ["AA", "AB"] if (session+group)%2 == 0 else ["AB", "AA"])
            self.assertEqual(total, expected_total)

    def test_three_and_six_creation_orders_balance_positions(self):
        for seed in range(12):
            for n in (3, 6):
                spec = dict(seed=seed)
                orders = [B.creation_order(spec, i) for i in range(n)]
                for label in ("A", "AA", "B"):
                    self.assertEqual(collections.Counter(row.index(label) for row in orders),
                                     {0:n//3, 1:n//3, 2:n//3})
                if n == 6:
                    self.assertEqual(len({tuple(row) for row in orders}), 6)

    def test_source_pair_cost_cancels_log_drift_with_irregular_midpoints(self):
        engine, _ = B.pairs_dependencies()
        import math
        for pattern in ("ABBA", "BAAB"):
            rows = [dict(label=k, midpoint=t, metric=math.exp(.01*t)*(1 if k == "A" else .8))
                    for k, t in zip(pattern, (2.,11.,29.,44.))]
            cost = engine.pair_cost(rows, "metric")
            self.assertAlmostEqual(cost["A"]/cost["B"], 1.25, places=12)

    def test_AA_failure_retains_AB_no_point_subtraction(self):
        spec = small_spec(); groups = fake_groups(spec, ratio=1.4, aa_scale=1.03)
        result = B.analyze_pairs(spec, groups)
        self.assertFalse(result["calibrated"])
        self.assertFalse(result["credible_positive"])
        self.assertEqual(result["status"], "uncalibrated_AB_retained")
        self.assertAlmostEqual(result["comparisons"]["AB"]["metrics"]["cpu_s"]["ratio_A_over_B"]["median"], 1.4)
        self.assertEqual(len(result["comparisons"]["AB"]["raw_group_costs"]), 3)

    def test_AA_envelope_can_block_positive_point_without_discarding_it(self):
        spec = small_spec(); groups = fake_groups(spec, ratio=1.01)
        groups[0]["costs"]["AA"]["cpu_s"]["B"] *= 1.02
        result = B.analyze_pairs(spec, groups)
        self.assertTrue(result["calibrated"])
        self.assertFalse(result["credible_positive"])
        self.assertFalse(result["positive_beyond_observed_AA"]["cpu_s"])

    def test_unresolved_clock_is_not_epsilon_repaired_or_sample_dropped(self):
        spec = small_spec(); groups = fake_groups(spec)
        groups[1]["costs"]["AA"]["cpu_s"] = None
        result = B.analyze_pairs(spec, groups)
        self.assertFalse(result["calibrated"])
        self.assertEqual(result["comparisons"]["AA"]["metrics"]["cpu_s"]["status"],
                         "clock_unresolved_all_groups_retained")
        self.assertEqual(result["comparisons"]["AB"]["metrics"]["cycles"]["groups"], 3)

    def test_group_normalization_and_smallN_CI_coverage(self):
        spec = small_spec(); groups = fake_groups(spec)
        r = B.analyze_pairs(spec, groups)["comparisons"]["AB"]["metrics"]["cpu_s"]
        self.assertEqual(r["A_per_battle"]["median"], 101/1600)
        self.assertEqual(r["ratio_intervals"]["order_minmax"]["nominal_marginal_coverage"], .75)
        self.assertAlmostEqual(r["B_battles_per_second"]["median"], 1600/(101/1.25))
        with self.assertRaises(ValueError):
            B.analyze_pairs(spec, groups[:2])

    def test_Tier2_two_sessions_and_original_calibration_criteria(self):
        spec = small_spec("tier2")
        # Exercise the estimator cheaply; production specification remains 10000.
        spec["bootstrap_replications"] = 64
        groups = fake_groups(spec)
        r = B.analyze_pairs(spec, groups)
        self.assertTrue(r["credible_positive"])
        self.assertEqual(set(r["comparisons"]["AB"]["metrics"]["cpu_s"]["ratio_intervals"]),
                         {"session_block2", "session_block3"})
        for g in groups[6:]:
            g["costs"]["AA"]["cpu_s"]["B"] *= 1.016
        r = B.analyze_pairs(spec, groups)
        self.assertFalse(r["AA_checks"]["AA_cpu_sessions"])
        self.assertFalse(r["credible_positive"])

    def test_no_reduced_or_changed_protocol_is_admitted(self):
        for field, value in [("chunks", [[0]]*8), ("pass_repeats", [1,1]),
                             ("logical_cpu", 2), ("worker_warmup_full200_calls", 0),
                             ("wall_cap_s", 301), ("AA_failure_retains_all_AB", False)]:
            spec = small_spec(); spec[field] = value
            with self.assertRaises(ValueError, msg=field):
                B.validate_pairs_spec(spec)

    def test_raw_arm_and_group_extremes_are_separate(self):
        rows = [dict(kind="measured", comparison="AB", worker_label="A", verified_cases=n,
                     cpu_s=t, wall_s=t*2, cycles=t*100) for n,t in [(100,1.),(150,3.)]]
        r = B.raw_arm_summary(rows)["AB:A"]
        self.assertEqual((r["arms"],r["verified_battles"]), (2,250))
        self.assertEqual(r["raw_arm"]["cpu_s"]["maximum"], 3.)
        self.assertEqual(r["per_battle"]["cpu_s"]["maximum"], .02)

    def test_retired_accounting_is_constant_and_pid_reuse_is_allowed(self):
        budget = B.PairBudget.__new__(B.PairBudget)
        budget.live, budget.retired, budget.retired_cpu = {}, [], 0.
        budget.child_times = lambda p: dict(created=p.created,cpu_s=p.cpu)
        old = SimpleNamespace(proc=SimpleNamespace(pid=42, created=10., cpu=2.,returncode=0))
        budget.register(old); budget.retire(old); budget.register(old)
        self.assertFalse(budget.live)
        new = SimpleNamespace(proc=SimpleNamespace(pid=42, created=20., cpu=3.,returncode=0))
        budget.register(new); self.assertEqual(len(budget.live), 1)
        budget.retire(new)
        self.assertEqual(budget.retired_cpu, 5.)
        self.assertEqual([x["created"] for x in budget.retired], [10.,20.])

    def test_gate_never_promotes_incomplete_Phase1(self):
        g = dict(latest_candidate_semantics=dict(candidate_sha256="a"), wave_complete=False, strict_A_complete=False)
        B.validate_timing_gate(g,dict(tier="tier1",candidate=dict(sha256="a")))
        with self.assertRaises(ValueError):
            B.validate_timing_gate(g,dict(tier="tier2",candidate=dict(sha256="a")))
        with self.assertRaises(ValueError):
            B.validate_timing_gate(g,dict(tier="tier1",candidate=dict(sha256="b")))
        g['strict_A_complete']=True
        g['full_corpus_semantics']=dict(candidate_sha256='a',canonical_membership_verified=True,
            cases_passed=2604,cases_total=2604,result_400B_checks_passed=2604,
            raw_event_checks_passed=2604,phase_checks_passed=2604)
        B.validate_timing_gate(g,dict(tier='tier2',candidate=dict(sha256='a')))
        self.assertFalse(g['wave_complete']) # Performance acceptance has not run.
        g['full_corpus_semantics']['phase_checks_passed']=2603
        with self.assertRaises(ValueError):B.validate_timing_gate(g,dict(tier='tier2',candidate=dict(sha256='a')))

    def test_unmanaged_timing_is_rejected_before_native_work(self):
        with mock.patch.dict(B.os.environ,{},clear=True),\
             mock.patch.object(B,'pairs_dependencies',side_effect=AssertionError('Native forbidden')):
            with self.assertRaises(ValueError):B.run_pairs_session('absent-plan.json',1)

    def test_pairs_spec_only_reads_and_does_not_start_a_worker(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); stage=root/"output/_v1110"; stage.mkdir(parents=True)
            def put(relative, value):
                p=root/relative; p.parent.mkdir(parents=True,exist_ok=True)
                p.write_text(json.dumps(value),encoding="utf-8"); return p
            binding=put("output/_v1110/sim_native/native_sim_cpp/native_sim/sim.py",{})
            runtime=put("output/_v1110/sim_native/assets/gd_core_runtime.json",{})
            put("backpack_native/gd_core_runtime.json",{})
            baseline=put("baseline.dll",{"baseline":1}); candidate=put("candidate.dll",{"candidate":1})
            cache=put("cache/cached_real200_jobs.json",dict(jobs=[dict(case_id=f"case{i}") for i in range(200)],
                      case_hashes=["f"*64]*200,binding_sha256=B.file_sha(binding),runtime_sha256=B.file_sha(runtime),
                      result_sha256="d"*64))
            put("cache/cached_jobs_receipt.json",dict(passed=True,cache_sha256=B.file_sha(cache)))
            gate=put("gate.json",dict(latest_candidate_semantics=dict(candidate_sha256=B.file_sha(candidate))))
            for name in ["measure_damage_independent_pairs.py","damage_replay_worker.py","measurement_platform.py"]:
                put("output/_v1110/"+name,{})
            with mock.patch.multiple(B, STAGE=stage,REPO=root,CACHE=cache,CACHE_SHA=B.file_sha(cache),
                                     RUNTIME_SHA=B.file_sha(runtime),BASELINE_SHA=B.file_sha(baseline)), \
                 mock.patch.object(ctypes,"CDLL",side_effect=AssertionError("Native forbidden")), \
                 mock.patch.object(B,"pairs_dependencies",side_effect=AssertionError("Worker forbidden")):
                spec=B.pairs_spec(candidate,baseline,gate)
                self.assertEqual(spec["measured_battles_total"],38400)
                self.assertFalse(spec["phase1_completion_claimed"])
                self.assertEqual(spec["window_battles"],[100])
                self.assertEqual(spec["cache"]["path"],str(cache.resolve()))

    def test_runner_roundtrip_counts_keeps_AA_AB_and_refuses_replay_PURE(self):
        engine, _ = B.pairs_dependencies()
        class ImmediatePool:
            def __init__(self, **kw): pass
            def submit(self, fn):
                value=fn(); return SimpleNamespace(done=lambda:True,result=lambda:value)
            def shutdown(self, **kw): pass
        class Budget:
            def __init__(self,*a): pass
            def register(self,*a): pass
            def guard(self): return self.usage()
            def retire(self,*a): pass
            def usage(self): return dict(wall_s=1.,cpu_s=.5,retired_workers=[],live_workers=[])
        class Process:
            def __init__(self,pid=None): self.pid=pid; self.aff=[6] if pid else list(range(8)); self.priority=16384
            def cpu_affinity(self,x=None):
                if x is not None:self.aff=x
                return self.aff
            def nice(self,x=None):
                if x is not None:self.priority=x
                return self.priority
            def create_time(self):return float(self.pid or 1)
        clock=[1000.]; created=[]
        class Arm:
            def __init__(self,path,plan):
                self.proc=SimpleNamespace(pid=100+len(created),returncode=0,poll=lambda:0)
                created.append(self);self.scale=.8 if path.name=='candidate.dll' else 1.
                self.ready=dict(result_sha256='d'*64,cache_sha256=cache_sha,dll_sha256=B.file_sha(path))
            def ask(self,op,indices=None):
                if op=='gc':return {}
                clock[0]+=1
                return dict(cpu_s=len(indices)*.001*self.scale,wall_s=len(indices)*.002*self.scale,
                            cycles=len(indices)*100*self.scale,midpoint=clock[0],logical_cpu=6,verified_cases=len(indices))
            def close(self):pass
        fake=SimpleNamespace(Arm=Arm,WORK='original',pair_cost=engine.pair_cost,busy=lambda *a:0.)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            def put(name,text):
                p=root/name;p.write_text(text,encoding='utf-8');return p
            baseline=put('baseline.dll','baseline');candidate=put('candidate.dll','candidate')
            cache=put('cache.json','{}');cache_sha=B.file_sha(cache)
            gate=put('gate.json',json.dumps(dict(latest_candidate_semantics=dict(candidate_sha256=B.file_sha(candidate)))))
            spec=small_spec();spec.update(protocol='real200-interleaved-independent-AA-AB-v1',
                baseline=B.source_identity(baseline),candidate=B.source_identity(candidate),gate=B.source_identity(gate),
                cache=B.source_identity(cache),cache_receipt=B.source_identity(cache),expected_result_sha256='d'*64,
                dependencies={n:B.source_identity(cache) for n in ['runner','engine','worker','platform','binding','runtime']},
                measured_battles_total=38400)
            plan=put('plan.json',json.dumps(dict(comparison_timing=spec)))
            placeholder=put('timing_ab.json',json.dumps(dict(schema_version=1,status='not_run',samples=0)))
            placeholder_sha=B.file_sha(placeholder)
            topo=SimpleNamespace(topology=lambda:dict(physical_core_logical_cpus=[[0,1],[2,3],[4,5],[6,7]]))
            with mock.patch.multiple(B,CACHE_SHA=cache_sha,PairBudget=Budget,ThreadPoolExecutor=ImmediatePool), \
                 mock.patch.object(B,'pairs_managed_guard',return_value=None), \
                 mock.patch.object(B,'pairs_dependencies',return_value=(fake,topo)), \
                 mock.patch.object(B.psutil,'Process',Process), \
                 mock.patch.object(ctypes,'CDLL',side_effect=AssertionError('Native forbidden')):
                r=B.run_pairs_session(plan,1)
                self.assertEqual(r['status'],'complete')
                self.assertEqual(r['initial_placeholder']['sha256'],placeholder_sha)
                self.assertEqual(r['counts']['measured_battles'],38400)
                self.assertEqual(r['counts']['initialization_verified_battles'],2000)
                self.assertEqual(r['counts']['worker_warmup_battles'],1800)
                self.assertEqual(r['counts']['global_warmup_battles'],200)
                self.assertEqual(r['counts']['verified_public_calls'],42400)
                self.assertEqual(set(r['analysis']['comparisons']),{'AA','AB'})
                self.assertFalse(r['phase1_completion_claimed'])
                with self.assertRaises(ValueError):B.run_pairs_session(plan,1)
            self.assertEqual(fake.WORK,'original')


if __name__ == "__main__":
    unittest.main()
