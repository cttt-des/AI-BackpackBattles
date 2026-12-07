"""Phase1 final calibrated real200 replay protocol; no new native timer.

Reuse the existing worker, counters, interpolation, schedule and analysis.
Session orchestration follows calib_eval.run_session, with explicit AA/AB
filenames and current identity checks instead of historical experiment guards.
"""
import argparse,hashlib,json,random,shutil,statistics,sys,time
from pathlib import Path
import psutil
W=Path(__file__).parent;ROOT=Path.cwd();STAGE=ROOT/'output/_v1110'
sys.path.insert(0,str(STAGE))
import measure_damage_independent_pairs as engine
import time_damage_domain_mirrored as mirrored
from measurement_platform import topology
BASE=ROOT/'backpack_native/libgdcore.dll'
BASE_SHA='3539cf4415f7f96053a3635417354801e5e9076b77a8cf67c92149bbc66920a5'
PRIOR=STAGE/'native_perf50/damage_domain_consumers_20261129'
PROTOCOL=PRIOR/'mirrored_control_r2/independent_aa_plan.json'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_bytes())
ref=lambda p:dict(path=str(p.resolve()),sha256=sha(p))
def create(p,d):
 with p.open('x',encoding='utf8') as f:json.dump(d,f,indent=2)
def boundary(work):
 seal=load(work/'prepared_seal.json')
 for row in seal['identities']:assert sha(row['path'])==row['sha256'],row['path']
 m=load(work/'manifest.json')
 for row in m['identities']:assert sha(row['path'])==row['sha256'],row['path']
 for mode in ('aa','ab'):
  plan=load(work/f'independent_{mode}_plan.json')
  expected={'A':str((work/'baseline.dll').resolve()),
            'B':str((work/('baseline.dll' if mode=='aa' else 'candidate.dll')).resolve())}
  assert plan['paths']==expected and plan['mode']==mode
  assert plan['dll_sha256']=={k:sha(v) for k,v in expected.items()}
  assert plan['manifest']==ref(work/'manifest.json')
  assert plan['cache_sha256']==sha(work/'cached_real200_jobs.json')
 if (work/'control_seal.json').exists():
  for row in load(work/'control_seal.json')['identities']:
   assert sha(row['path'])==row['sha256'],row['path']
  gate=work/'independent_aa_gate.json'
  assert load(work/'net_interpretation_plan.json')['AA']==ref(gate)
  for i,h in load(gate)['source_sha256'].items():assert sha(work/f'independent_aa_session_{i}.json')==h
 assert sha(BASE)==BASE_SHA
 assert not any(p.info['name'] and p.info['name'].lower() in ('g++.exe','cc1plus.exe','lto1.exe','ld.exe')
                for p in psutil.process_iter(['name'])),'Compiler/linker active during formal timing'
 assert psutil.virtual_memory().available>=2*2**30,'Timing reserve below2GiB'
def prepare(work,certificate):
 proof=load(certificate)
 assert proof['full2604'] is True and proof['passed_originals']==2604
 assert proof['final_pgo_lto'] is True and proof['independent_review_passed'] is True
 candidate=Path(proof['candidate']['path']);assert sha(candidate)==proof['candidate']['sha256']
 assert sha(BASE)==BASE_SHA
 assert not work.exists();work.mkdir(parents=True)
 for name,source in [('baseline.dll',BASE),('candidate.dll',candidate),
                     ('cached_real200_jobs.json',PRIOR/'cached_real200_jobs.json')]:
  shutil.copyfile(source,work/name);assert sha(source)==sha(work/name)
 old=load(PROTOCOL);current=topology()
 assert old['selected_core']==[6,7] and old['logical_cpu']==6
 assert [6,7] in current['physical_core_logical_cpus'] and 6 in current['allowed_logical_cpus']
 assert old['sessions_count']==2 and old['pairs_per_session']==6 and old['passes_per_pair']==4
 assert old['global_warmup_s']==120 and old['warmup_full200_per_worker']==8
 assert sorted(i for chunk in old['chunks'] for i in chunk)==list(range(200))
 assert len(old['chunks'])==8 and all(len(c)==25 for c in old['chunks'])
 paths={'A':str((work/'baseline.dll').resolve()),'B':str((work/'candidate.dll').resolve())}
 identities=[ref(p) for p in [Path(__file__),certificate,PROTOCOL,BASE,candidate,
  STAGE/'measure_damage_independent_pairs.py',STAGE/'time_damage_domain_mirrored.py',
  STAGE/'damage_replay_worker.py',STAGE/'measurement_platform.py',
  STAGE/'sim_native/native_sim_cpp/native_sim/sim.py',STAGE/'sim_native/assets/gd_core_runtime.json',
  work/'baseline.dll',work/'candidate.dll',work/'cached_real200_jobs.json']]
 create(work/'manifest.json',dict(identities=identities,topology=current,
  protocol='two sessions,6 independent pairs each,4 mirrored passes,8 real25-case chunks',
  AA='current production DLL against itself;fresh control;failure stops AB without resampling',
  interpret='Freeze AA upper envelope before AB;all windows and pair extrema retained',
  scope='real200 full original replays;not arbitrary training workloads or batch throughput',
  no_compilation_or_parallel_native_diagnostics=True))
 for mode in ('aa','ab'):
  sessions=[]
  for index in (1,2):
   seed=6120600+(0 if mode=='aa' else 100)+index
   orders=[['A','B']]*3+[['B','A']]*3;random.Random(seed).shuffle(orders)
   sessions.append(dict(id=index,seed=seed,creation_orders=orders,
    pair_schedules=[mirrored.schedule(seed*100+pair) for pair in range(6)]))
  pp=dict(paths);pp['B']=pp['A'] if mode=='aa' else pp['B']
  p={k:old[k] for k in ('logical_cpu','selected_core','chunks','gate','sessions_count',
   'pairs_per_session','passes_per_pair','global_warmup_s','warmup_full200_per_worker')}
  p.update(mode=mode,paths=pp,dll_sha256={k:sha(v) for k,v in pp.items()},sessions=sessions,
   cache_sha256=sha(work/'cached_real200_jobs.json'),manifest=ref(work/'manifest.json'))
  create(work/f'independent_{mode}_plan.json',p)
 create(work/'prepared_seal.json',dict(identities=[ref(work/name) for name in
  ('manifest.json','independent_aa_plan.json','independent_ab_plan.json')],
  frozen_before_any_sample=True))
 print(json.dumps(dict(prepared=True,work=str(work),Native=0,timing_samples=0)),flush=True)
def session(work,mode,index):
 boundary(work);engine.WORK=work;plan=load(work/f'independent_{mode}_plan.json')
 if mode=='ab':
  assert (work/'control_seal.json').exists()
  assert load(work/'independent_aa_gate.json')['passed']
  assert (work/'net_interpretation_plan.json').exists()
 if index==2:assert len(load(work/f'independent_{mode}_session_1.json')['macros'])==6
 out=work/f'independent_{mode}_session_{index}.json';assert not out.exists()
 create(work/f'independent_{mode}_session_{index}_started.json',dict(plan=ref(work/f'independent_{mode}_plan.json')))
 psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
 spec=plan['sessions'][index-1];macros=[];partial_pair=None
 prime=engine.Arm(plan['paths']['A'],plan)
 try:
  started=time.perf_counter()
  while time.perf_counter()-started<plan['global_warmup_s']:prime.ask('run',list(range(200)))
 finally:prime.close()
 try:
  for pair,order in enumerate(spec['creation_orders']):
   arms={}
   try:
    for label in order:arms[label]=engine.Arm(plan['paths'][label],plan)
    for _ in range(plan['warmup_full200_per_worker']):
     for label in order:arms[label].ask('run',list(range(200)))
    for arm in arms.values():arm.ask('gc')
    sums={m:{'A':0.,'B':0.} for m in ('cpu_s','wall_s','cycles')};windows=[]
    partial_pair=dict(pair=pair,creation_order=order,workers={k:a.ready for k,a in arms.items()},costs=sums,windows=windows)
    for iteration,rows in enumerate(spec['pair_schedules'][pair]):
     for chunk,pattern in rows:
      before=psutil.cpu_times(percpu=True);values=[]
      window=dict(pass_id=iteration,chunk=chunk,pattern=pattern,arms=values);windows.append(window)
      for label in pattern:
       row=arms[label].ask('run',plan['chunks'][chunk]);row['label']=label;values.append(row)
       assert row['verified_cases']==25 and row['logical_cpu']==6
      for metric in sums:
       costs=engine.pair_cost(values,metric)
       for label in ('A','B'):sums[metric][label]+=costs[label]
      window['sibling_busy_pct']=engine.busy(before,psutil.cpu_times(percpu=True),plan['selected_core'][1])
    macros.append(dict(**partial_pair,reduction_pct={m:100*(1-v['B']/v['A']) for m,v in sums.items()}));partial_pair=None
    print(json.dumps(dict(mode=mode,session=index,pair=pair+1,reduction_pct=macros[-1]['reduction_pct'])),flush=True)
   finally:
    for arm in arms.values():arm.close()
 finally:
  create(out,dict(plan_sha256=sha(work/f'independent_{mode}_plan.json'),spec=spec,macros=macros,
   exact_real_fights_per_pair=3200,interpolated_fight_equivalents_per_label=800,
   all_samples_retained=True,complete=len(macros)==6,partial_pair=partial_pair))
 boundary(work)
def analyze(work,mode):
 boundary(work);engine.WORK=work;engine.boundary=lambda:boundary(work)
 for index in (1,2):
  s=load(work/f'independent_{mode}_session_{index}.json')
  assert s['complete'] and s['plan_sha256']==sha(work/f'independent_{mode}_plan.json')
 target=work/f"independent_{mode}_{'gate' if mode=='aa' else 'assessment'}.json"
 assert not target.exists();engine.analyze(mode)
 result=load(target)
 if mode=='aa':
  limits={str(b):{m:max(0.,result['block95_pct'][str(b)][m][1]) for m in ('cpu_s','wall_s')} for b in (2,3)}
  create(work/'net_interpretation_plan.json',dict(frozen_before_AB=True,AA=ref(target),lower_endpoint_threshold_pct=limits))
  create(work/'control_seal.json',dict(identities=[ref(work/name) for name in
   ('independent_aa_gate.json','net_interpretation_plan.json','independent_aa_session_1.json','independent_aa_session_2.json')],
   frozen_before_AB=True))
  assert result['passed'],'Fresh A/A failed;stop without repeating or taking AB samples'
  return
 rule=load(work/'net_interpretation_plan.json');checks={}
 for b in ('2','3'):
  for m in ('cpu_s','wall_s'):
   threshold=rule['lower_endpoint_threshold_pct'][b].get(m,0.)
   checks[b+'_'+m]=result['block95_pct'][b][m][0]>threshold
 macros=[r for i in (1,2) for r in load(work/f'independent_ab_session_{i}.json')['macros']]
 extrema={}
 for m in ('cpu_s','wall_s','cycles'):
  ratios=[r['costs'][m]['A']/r['costs'][m]['B'] for r in macros]
  extrema[m]=dict(median=statistics.median(ratios),minimum=min(ratios),maximum=max(ratios))
 throughput={label:dict(zip(('median','minimum','maximum'),(statistics.median(v),min(v),max(v))))
  for label in ('A','B') for v in [[800/r['costs']['cpu_s'][label] for r in macros]]}
 create(work/'net_assessment.json',dict(credible_common_improvement=all(checks.values()),checks=checks,
  cycles_auxiliary_positive={b:result['block95_pct'][b]['cycles'][0]>0 for b in ('2','3')},
  speedup_pair_extrema=extrema,CPU_fights_per_second_pair_extrema=throughput,
  confidence_scope='Frozen two-session block2/3 bootstrap description;12 independent process pairs',
  raw_assessment=ref(target),AA=ref(work/'independent_aa_gate.json'),all_samples_retained=True))
def main():
 p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','session','analyze'])
 p.add_argument('--work',type=Path,default=W/'artifacts/timing_final519')
 p.add_argument('--certificate',type=Path,default=W/'artifacts/final519_acceptance.json')
 p.add_argument('--mode',choices=['aa','ab']);p.add_argument('--index',type=int,choices=[1,2]);a=p.parse_args()
 if a.action=='prepare':prepare(a.work,a.certificate)
 elif a.action=='session':assert a.mode and a.index;session(a.work,a.mode,a.index)
 else:assert a.mode;analyze(a.work,a.mode)
if __name__=='__main__':main()
