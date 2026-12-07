"""Record actual semantic completion and the frozen AA stop;never infer AB."""
import hashlib,json,statistics
from pathlib import Path
W=Path(__file__).resolve().parent;A=W/'artifacts';T=A/'timing_final519'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_bytes())
ref=lambda p:dict(path=str(p),sha256=sha(p))
def create(p,v):
 with p.open('x',encoding='utf8') as f:json.dump(v,f,indent=2)
certificate=load(A/'final519_acceptance.json');semantics=load(A/'final519_semantics_root_review.json')
assert certificate['full2604'] and certificate['passed_originals']==2604 and certificate['final_pgo_lto']
assert certificate['semantic_review']==ref(A/'final519_semantics_root_review.json')
candidate=certificate['candidate'];assert sha(candidate['path'])==candidate['sha256']
gate=load(T/'independent_aa_gate.json');plan=load(T/'independent_aa_plan.json')
assert gate['passed'] is False and gate['independent_pairs']==12 and gate['all_samples_retained']
assert {k for k,v in gate['checks'].items()if not v}=={'cpu_s_block3'}
assert gate['block95_pct']['3']['cpu_s'][0]>0
assert plan['dll_sha256']['A']==plan['dll_sha256']['B']=='3539cf4415f7f96053a3635417354801e5e9076b77a8cf67c92149bbc66920a5'
assert not list(T.glob('independent_ab_session_*.json')),'AB must not begin after failed AA'
macros=[]
for i in (1,2):
 p=T/f'independent_aa_session_{i}.json';s=load(p)
 assert s['complete'] and s['partial_pair'] is None and s['plan_sha256']==sha(T/'independent_aa_plan.json')
 assert sha(p)==gate['source_sha256'][str(i)] and len(s['macros'])==6
 macros+=s['macros']
stats={}
for metric in ('cpu_s','wall_s','cycles'):
 values=[100*(1-r['costs'][metric]['B']/r['costs'][metric]['A'])for r in macros]
 assert all(v==r['reduction_pct'][metric]for v,r in zip(values,macros))
 assert statistics.median(values)==gate['median_pct'][metric]
 stats[metric]=dict(median=statistics.median(values),minimum=min(values),maximum=max(values),
  block2_95=gate['block95_pct']['2'][metric],block3_95=gate['block95_pct']['3'][metric])
review_path=A/'review_final519_aa_stop.json';aa_review=load(review_path)
protected={
 'backpack_native/libgdcore.dll':'3539cf4415f7f96053a3635417354801e5e9076b77a8cf67c92149bbc66920a5',
 'backpack_native/gd_core_runtime.json':'850d14676efdc5b17f2fc0d8bcac2c1e4a7cf9b40c456ff48c6d9d082adfda4e',
 'tools/_cpp_verify_events.py':'4da611c303ca01d1150f7c547404ac3abf323a0d9f15c42ea17f342530091268'}
for p,h in protected.items():assert sha(p)==h,p
result=dict(status='Source519 and finalPGO2604 semantics completed;formal performance stopped by frozen AA gate',
 source_closed_kinds=519,source=ref(A/'source_chess519_interfacefix.json'),
 candidate=candidate,final_pgo_lto=True,build=ref(A/'final519_pgo_attempt2/build_receipt.json'),
 semantic_certificate=ref(A/'final519_acceptance.json'),semantic_review=ref(A/'final519_semantics_root_review.json'),
 full2604=True,passed_originals=2604,directed_stamina_passed=1,raw_event_rows=semantics['raw_event_rows'],
 segmented_resume=True,reused_originals=11,new_originals=2593,
 AA=dict(passed=False,independent_pairs=12,sessions=2,all_samples_retained=True,
  gate=ref(T/'independent_aa_gate.json'),independent_review=ref(review_path),
  reduction_percentage_points_median_minimum_maximum=stats,
  failure='CPU block3 interval excludes zero',same_production_DLL_on_both_arms=True),
 AB=dict(started=False,independent_pairs=0,candidate_speedup_median=None,candidate_speedup_minimum=None,candidate_speedup_maximum=None),
 credible_net_benefit=None,phase1_semantics_complete=True,phase1_complete=False,
 performance_acceptance=False,active_runtime_modified=False,published=False,phase2A_started=False,
 scope='All frozen2604 originals and necessary stamina fixture. No unknown-input/all-mutable-state proof. Chess pieces cannot carry gems.',
 stop_rule='No AA resampling,AB samples,threshold changes or production replacement after failed control.',
 protected=protected)
out=A/'final519_result.json';create(out,result)
gp=W/'gate.json';g=load(gp);create(A/'gate_before_final519_result.json',g)
g.setdefault('candidate_semantics_history',[]).append(g.get('latest_candidate_semantics',{}))
g['latest_candidate_semantics']=dict(status='Final PGO/LTO519 passed canonical2604 and stamina1',candidate=candidate,
 source_closed_kinds=519,full2604=True,passed_originals=2604,final_pgo_lto=True,
 review=ref(A/'final519_semantics_root_review.json'),certificate=ref(A/'final519_acceptance.json'),performance_acceptance=False)
g['battle_acceptance']=dict(status='passed',cases=2604,directed_stamina=1,certificate=ref(A/'final519_acceptance.json'))
g['performance_gate']=dict(status='failed_AA_control;AB_not_started',gate=ref(T/'independent_aa_gate.json'),result=ref(out),passed=False)
g['phase1_semantics_complete']=True;g['phase1_complete']=False;g['wave_complete']=False
g['execution_control']=dict(state='stopped_by_frozen_AA_gate',result=ref(out),user_scope='Phase1 only;Phase2A not started')
g['final519_result']=ref(out)
gp.write_text(json.dumps(g,indent=2)+'\n',encoding='utf8')
print(json.dumps(dict(status=result['status'],passed_originals=2604,AA=stats,AB_started=False,performance_acceptance=False)))
