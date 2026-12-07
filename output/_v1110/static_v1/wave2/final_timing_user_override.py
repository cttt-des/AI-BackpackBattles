"""Explicit user-authorized AB after failed AA;original seals stay unchanged.

Only the AA passed prerequisite is replaced. Existing session measurements,
workers, schedules, warmup, output checking and identity boundaries are reused.
"""
import argparse,ast,importlib.util,json
from pathlib import Path
W=Path(__file__).resolve().parent;A=W/'artifacts'
BASE=W/'final_timing.py'
spec=importlib.util.spec_from_file_location('_final519_timing_override_base',BASE)
B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)
PLAN_NAME='explicit_user_AB_override_plan.json'
EXPECTED_BASE='56604864a041722503e4ea48f95143b309c0ec2c341b1dbc740e74c841029ad5'
OLD="  assert load(work/'independent_aa_gate.json')['passed']"
NEW='  assert explicit_user_override(work)'

def session_source():
 assert B.sha(BASE)==EXPECTED_BASE
 source=BASE.read_text(encoding='utf8');tree=ast.parse(source)
 fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='session')
 text=ast.get_source_segment(source,fn)
 assert text.count(OLD)==1 and NEW not in text
 modified=text.replace(OLD,NEW)
 assert modified.replace(NEW,OLD)==text
 return text,modified

def explicit_user_override(work):
 plan=B.load(work/PLAN_NAME)
 assert plan['user_instruction']=='忽略门禁，直接开始A/B测速。'
 assert plan['AA_pass_requirement_overridden'] is True
 assert plan['driver']==B.ref(Path(__file__)) and plan['base_driver']==B.ref(BASE)
 for row in plan['frozen_inputs']:assert B.sha(row['path'])==row['sha256']
 assert B.load(work/'independent_aa_gate.json')['passed'] is False
 B.boundary(work)
 return True

def prepare(work):
 B.boundary(work);original,modified=session_source()
 assert not list(work.glob('independent_ab_session_*.json'))
 B.create(work/PLAN_NAME,dict(user_instruction='忽略门禁，直接开始A/B测速。',
  AA_pass_requirement_overridden=True,AA_calibration_passed=False,
  driver=B.ref(Path(__file__)),base_driver=B.ref(BASE),
  frozen_inputs=[B.ref(work/name)for name in ('manifest.json','prepared_seal.json','control_seal.json',
   'independent_ab_plan.json','independent_aa_gate.json','net_interpretation_plan.json',
   'independent_aa_session_1.json','independent_aa_session_2.json')],
  scope='Only AA passed prerequisite overridden. Original AA result,thresholds,seals and all samples retained. AB measurement protocol unchanged.',
  session_patch=dict(before=OLD,after=NEW,original_sha256=B.hashlib.sha256(original.encode()).hexdigest(),
   executed_sha256=B.hashlib.sha256(modified.encode()).hexdigest()),
  reporting='Report actual AB median/minimum/maximum with failed-AA and user-override annotation;do not relabel AA as passed.',
  original_AA_stop_result=B.ref(A/'final519_result.json'),timing_samples_before_AB=0))
 print(json.dumps(dict(user_override_recorded=True,AA_passed=False,AB_started=False)),flush=True)

def session(work,index):
 explicit_user_override(work);_,modified=session_source()
 namespace=dict(B.__dict__);namespace['explicit_user_override']=explicit_user_override
 exec(compile(modified,str(Path(__file__))+'::authorized_original_session','exec'),namespace)
 namespace['session'](work,'ab',index)
 B.create(work/f'independent_ab_session_{index}_user_override.json',dict(
  user_authorization=B.ref(work/PLAN_NAME),session=B.ref(work/f'independent_ab_session_{index}.json'),
  AA_calibration_passed=False,AA_pass_requirement_overridden=True))
 explicit_user_override(work)

def analyze(work):
 explicit_user_override(work)
 for i in (1,2):
  row=B.load(work/f'independent_ab_session_{i}_user_override.json')
  assert row['user_authorization']==B.ref(work/PLAN_NAME)
  assert row['session']==B.ref(work/f'independent_ab_session_{i}.json')
 B.analyze(work,'ab')
 report=B.load(work/'net_assessment.json')
 B.create(work/'user_authorized_AB_assessment.json',dict(
  user_authorization=B.ref(work/PLAN_NAME),AA_calibration_passed=False,AA_pass_requirement_overridden=True,
  measurement_assessment=B.ref(work/'net_assessment.json'),
  raw_assessment=B.ref(work/'independent_ab_assessment.json'),
  speedup_pair_extrema=report['speedup_pair_extrema'],
  CPU_fights_per_second_pair_extrema=report['CPU_fights_per_second_pair_extrema'],
  numerical_AB_intervals_exceed_AA_envelope=report['credible_common_improvement'],
  calibrated_performance_acceptance=False,all_samples_retained=True,
  scope='User-authorized AB despite failed AA calibration;report measurements with this qualification.'))
 print(json.dumps(B.load(work/'user_authorized_AB_assessment.json')),flush=True)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','session','analyze'])
 p.add_argument('--work',type=Path,default=A/'timing_final519');p.add_argument('--index',type=int,choices=[1,2])
 args=p.parse_args()
 if args.action=='prepare':prepare(args.work)
 elif args.action=='session':assert args.index;session(args.work,args.index)
 else:analyze(args.work)
