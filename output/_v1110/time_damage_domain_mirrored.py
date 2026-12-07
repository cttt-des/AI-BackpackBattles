"""One finite control repair: exactly mirror placement for each real-input chunk."""
import argparse
import json
import math
from pathlib import Path
import random
import shutil
import time

import psutil
from damage_domain_prototype import WORK as PARENT, STAGE, boundary, sha
import measure_damage_independent_pairs as engine

WORK = PARENT / 'mirrored_control_r2'
engine.WORK = WORK
engine.boundary = boundary


def save(name, value):
    (WORK / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


def read(name):
    return json.loads((WORK / name).read_bytes())


def schedule(seed):
    rng = random.Random(seed)
    output = []
    for duo in range(2):
        patterns = ['ABBA'] * 4 + ['BAAB'] * 4
        rng.shuffle(patterns)
        for mirror in range(2):
            order = list(range(8)); rng.shuffle(order)
            output.append([(chunk, patterns[chunk] if mirror == 0 else patterns[chunk].translate(str.maketrans('AB', 'BA')))
                           for chunk in order])
    for chunk in range(8):
        assert sum(pattern == 'ABBA' for rows in output for k, pattern in rows if k == chunk) == 2
    assert all(sum(pattern == 'ABBA' for _, pattern in rows) == 4 for rows in output)
    return output


def prepare(mode):
    boundary()
    if mode == 'aa':
        assert not WORK.exists(), 'One bounded repair only; never overwrite a failed round'
        failed = json.loads((PARENT / 'independent_aa_gate.json').read_bytes())
        assert failed['passed'] is False
        assert json.loads((PARENT / 'additional_consumer_coverage.json').read_bytes())['passed']
        WORK.mkdir()
        for name in ('cached_real200_jobs.json', 'cached_jobs_receipt.json'):
            shutil.copyfile(PARENT / name, WORK / name)
        save('finite_revision_plan.json', dict(
            prior_control_sha256=sha(PARENT / 'independent_aa_gate.json'),
            diagnosis_sha256=sha(PARENT / 'failed_null_diagnosis.json'),
            sole_revision='Exactly two ABBA and two BAAB placements for every one of the eight fixed real-input chunks in each independent process pair; retain four of each pattern in every pass.',
            causal_limit='Prior control proves chunk/position imbalance exists, not that it uniquely explains the failed null. This revision removes that confound.',
            finite_budget='Exactly one revised A/A with twelve independent process pairs. If it fails, do not run A/B and do not retry for acceptance.',
            gates_unchanged=True, no_new_native_worker_or_DLL=True,
            all_prior_and_new_samples_retained=True, no_candidate_samples_examined=True,
            prior_control_preserved_and_used_in_AB_uncertainty_envelope=True))
    assert not (WORK / f'independent_{mode}_plan.json').exists()
    old = json.loads((PARENT / 'independent_aa_plan.json').read_bytes())
    assert sha(STAGE / 'damage_replay_worker.py') == old['worker_sha256']
    assert sha(STAGE / 'measurement_platform.py') == old['counter_sha256']
    assert sha(engine.__file__) == old['script_sha256']
    assert json.loads((PARENT / 'directed_consistency.json').read_bytes())['passed']
    assert json.loads((PARENT / 'real200_consistency.json').read_bytes())['passed']
    if mode == 'ab':
        control = read('independent_aa_gate.json'); assert control['passed']
        first = json.loads((PARENT / 'independent_aa_gate.json').read_bytes())
        limits = {str(b): {metric: max(0, control['block95_pct'][str(b)][metric][1], first['block95_pct'][str(b)][metric][1])
                          for metric in ('cpu_s', 'wall_s')} for b in (2, 3)}
        save('net_interpretation_plan.json', dict(frozen_before_AB=True,
            control_sha256=sha(WORK / 'independent_aa_gate.json'),
            first_failed_control_sha256=sha(PARENT / 'independent_aa_gate.json'),
            lower_endpoint_threshold_pct=limits,
            rule='Both metrics and both block lengths must exceed max(0, accepted revised control upper endpoint, first failed control upper endpoint). No point subtraction, no subpercent resolution or joint95 claim.'))
    sessions = []
    for index in (1, 2):
        seed = (291700 if mode == 'aa' else 291800) + index
        orders = [['A', 'B']] * 3 + [['B', 'A']] * 3
        random.Random(seed).shuffle(orders)
        sessions.append(dict(id=index, seed=seed, creation_orders=orders,
                             pair_schedules=[schedule(seed*100+pair) for pair in range(6)]))
    paths = dict(A=str(PARENT / 'baseline.dll'), B=str(PARENT / ('baseline.dll' if mode == 'aa' else 'domain.dll')))
    plan = dict(old)
    plan.update(mode=mode, sessions=sessions, paths=paths,
                dll_sha256={label: sha(path) for label, path in paths.items()},
                driver_sha256=sha(__file__),
                source_manifest_sha256=sha(PARENT / 'source_manifest.json'),
                semantic_receipt_sha256=sha(PARENT / 'real200_consistency.json'),
                additional_semantic_receipt_sha256=sha(PARENT / 'additional_consumer_coverage.json'),
                revision_sha256=sha(WORK / 'finite_revision_plan.json'),
                prior_round_retained=True, exact_chunk_placement_balance=True)
    assert plan['cache_sha256'] == sha(WORK / 'cached_real200_jobs.json')
    save(f'independent_{mode}_plan.json', plan)


def session(mode, index):
    boundary(); plan = read(f'independent_{mode}_plan.json')
    for path, key in [(Path(__file__), 'driver_sha256'), (Path(engine.__file__), 'script_sha256'),
                      (STAGE / 'damage_replay_worker.py', 'worker_sha256'),
                      (STAGE / 'measurement_platform.py', 'counter_sha256'),
                      (PARENT / 'source_manifest.json', 'source_manifest_sha256'),
                      (PARENT / 'real200_consistency.json', 'semantic_receipt_sha256'),
                      (PARENT / 'additional_consumer_coverage.json', 'additional_semantic_receipt_sha256')]:
        assert sha(path) == plan[key], path
    assert not (WORK / f'independent_{mode}_session_{index}.json').exists()
    for label, path in plan['paths'].items(): assert sha(path) == plan['dll_sha256'][label]
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    spec = plan['sessions'][index-1]; macros = []
    prime = engine.Arm(plan['paths']['A'], plan)
    try:
        start = time.perf_counter()
        while time.perf_counter()-start < plan['global_warmup_s']: prime.ask('run', list(range(200)))
    finally: prime.close()
    try:
        for pair, order in enumerate(spec['creation_orders']):
            arms = {}
            try:
                for label in order: arms[label] = engine.Arm(plan['paths'][label], plan)
                for _ in range(plan['warmup_full200_per_worker']):
                    for label in order: arms[label].ask('run', list(range(200)))
                for arm in arms.values(): arm.ask('gc')
                sums = {m: {'A': 0., 'B': 0.} for m in ('cpu_s', 'wall_s', 'cycles')}; windows = []
                for iteration, rows in enumerate(spec['pair_schedules'][pair]):
                    for chunk, pattern in rows:
                        before = psutil.cpu_times(percpu=True); values = []
                        for label in pattern:
                            row = arms[label].ask('run', plan['chunks'][chunk]); row['label'] = label; values.append(row)
                        for metric in sums:
                            costs = engine.pair_cost(values, metric)
                            for label in ('A', 'B'): sums[metric][label] += costs[label]
                        windows.append(dict(pass_id=iteration, chunk=chunk, pattern=pattern, arms=values,
                            sibling_busy_pct=engine.busy(before, psutil.cpu_times(percpu=True), plan['selected_core'][1])))
                macros.append(dict(pair=pair, creation_order=order, workers={k: a.ready for k, a in arms.items()},
                    costs=sums, reduction_pct={m: 100*(1-v['B']/v['A']) for m, v in sums.items()}, windows=windows))
                print('mirrored', mode, index, pair, 'complete', flush=True)
            finally:
                for arm in arms.values(): arm.close()
    finally:
        save(f'independent_{mode}_session_{index}.json', dict(plan_sha256=sha(WORK / f'independent_{mode}_plan.json'),
             spec=spec, macros=macros, exact_real_fights_per_pair=3200, all_samples_retained=True))
    boundary()


def analyze(mode):
    engine.analyze(mode)
    if mode == 'ab':
        data = read('independent_ab_assessment.json'); rule = read('net_interpretation_plan.json')
        checks = {str(b): {m: data['block95_pct'][str(b)][m][0] > rule['lower_endpoint_threshold_pct'][str(b)][m]
                          for m in ('cpu_s', 'wall_s')} for b in (2, 3)}
        data.update(credible_common_improvement=all(v for row in checks.values() for v in row.values()),
                    null_envelope_checks=checks, ordinary_build_evidence_only=True, deployment=False,
                    net_interpretation_plan_sha256=sha(WORK / 'net_interpretation_plan.json'))
        save('independent_ab_assessment.json', data); print(json.dumps(data, indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=('aa', 'ab', 'pipeline', 'preflight'))
    args = parser.parse_args()
    for seed in range(29170100, 29170206):
        assert len(schedule(seed)) == 4
    for pattern in ('ABBA', 'BAAB'):
        for ratio in (1., .95, 1.05):
            rows = [dict(label=label, midpoint=t, value=math.exp(.01*t)*(ratio if label == 'B' else 1))
                    for label, t in zip(pattern, (2, 11, 29, 44))]
            costs = engine.pair_cost(rows, 'value')
            assert abs(costs['B']/costs['A']-ratio) < 1e-12
    if args.mode == 'preflight':
        boundary(); print('Mirrored schedules and unchanged estimator preflight passed; no native samples.', flush=True); return
    for mode in (('aa', 'ab') if args.mode == 'pipeline' else (args.mode,)):
        prepare(mode); session(mode, 1); session(mode, 2); analyze(mode)
        if mode == 'aa' and not read('independent_aa_gate.json')['passed']:
            print('Finite repaired control failed; A/B prohibited, no further calibration retries.', flush=True); break


if __name__ == '__main__': main()
