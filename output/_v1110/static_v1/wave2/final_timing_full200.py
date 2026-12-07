"""Larger real200 windows after a preserved zero-CPU short-window failure.

No simulator,worker,counter,interpolation or original sealed data changes.
New sessions and statistics are separate from the original25-case windows.
"""
import argparse,ast,copy,importlib.util,json,statistics
from pathlib import Path
W=Path(__file__).resolve().parent;A=W/'artifacts';MODE='ab_full200'
spec=importlib.util.spec_from_file_location('_full200_authorized_base',W/'final_timing_user_override.py')
O=importlib.util.module_from_spec(spec);spec.loader.exec_module(O);B=O.B
AUTH='explicit_user_AB_full200_plan.json'
PATCHES=[(" if mode=='ab':"," if mode=='ab_full200':"),
 (O.OLD,'  assert authorized_full200(work)'),
 ("assert row['verified_cases']==25 and", "assert row['verified_cases']==200 and"),
 ('exact_real_fights_per_pair=3200,interpolated_fight_equivalents_per_label=800,',
  'exact_real_fights_per_pair=25600,interpolated_fight_equivalents_per_label=6400,')]

def source():
 original,_=O.session_source();changed=original
 for old,new in PATCHES:
  assert changed.count(old)==1;changed=changed.replace(old,new)
 restored=changed
 for old,new in reversed(PATCHES):assert restored.count(new)==1;restored=restored.replace(new,old)
 assert restored==original
 return original,changed

def authorized_full200(work):
 O.explicit_user_override(work);p=B.load(work/AUTH)
 assert p['driver']==B.ref(Path(__file__)) and p['AA_calibration_passed'] is False
 assert p['user_authorization']==B.ref(work/O.PLAN_NAME)
 for r in p['inputs']:assert B.sha(r['path'])==r['sha256']
 plan=B.load(work/f'independent_{MODE}_plan.json');old=B.load(work/'independent_ab_plan.json')
 expected=copy.deepcopy(old);expected.update(mode=MODE,chunks=[list(range(200))for _ in range(8)],
  window_real_fights=200,original_window_real_fights=25,interpolated_fight_equivalents_per_label=6400)
 assert plan==expected
 return True

def prepare(work):
 O.explicit_user_override(work);original,changed=source()
 assert not list(work.glob(f'independent_{MODE}_session_*.json'))
 previous=work/'independent_ab_session_1.json';partial=B.load(previous)
 assert partial['complete'] is False and len(partial['macros'])==5 and partial['partial_pair']['pair']==5
 last=partial['partial_pair']['windows'][-1]['arms'][-1]
 assert last['cpu_s']==0 and last['wall_s']>0 and last['cycles']>0
 plan=copy.deepcopy(B.load(work/'independent_ab_plan.json'))
 plan.update(mode=MODE,chunks=[list(range(200))for _ in range(8)],window_real_fights=200,
  original_window_real_fights=25,interpolated_fight_equivalents_per_label=6400)
 B.create(work/f'independent_{MODE}_plan.json',plan)
 B.create(work/AUTH,dict(driver=B.ref(Path(__file__)),user_authorization=B.ref(work/O.PLAN_NAME),
  AA_calibration_passed=False,AA_pass_requirement_overridden=True,
  inputs=[B.ref(p)for p in [W/'final_timing_user_override.py',work/O.PLAN_NAME,
   work/'independent_ab_plan.json',previous,work/f'independent_{MODE}_plan.json']],
  reason='Observed short-window CPU=0 with positive wall/cycles;log interpolation undefined. Expand every arm to full200;retain all old complete and partial windows separately.',
  changes=PATCHES,original_session_sha256=B.hashlib.sha256(original.encode()).hexdigest(),
  executed_session_sha256=B.hashlib.sha256(changed.encode()).hexdigest(),
  real_fights_per_pair=25600,interpolated_equivalent_fights_per_label=6400,
  normalization='200-fight cost=macro/32;CPU fights_per_second=6400/macroCPU. Old25-window samples not pooled.',
  original_short_window_result=B.ref(previous),zero_reading=last,
  reporting='Observed full200-window AB despite failed original AA;not calibrated performance acceptance.'))
 print(json.dumps(dict(prepared=True,window_real_fights=200,old_samples_preserved=True,AA_passed=False)),flush=True)

def session(work,index):
 authorized_full200(work);_,changed=source()
 namespace=dict(B.__dict__);namespace['authorized_full200']=authorized_full200
 exec(compile(changed,str(Path(__file__))+'::full200_original_session','exec'),namespace)
 namespace['session'](work,MODE,index)
 B.create(work/f'independent_{MODE}_session_{index}_authorization.json',dict(
  authorization=B.ref(work/AUTH),session=B.ref(work/f'independent_{MODE}_session_{index}.json')))
 authorized_full200(work)

def analyze(work):
 authorized_full200(work);macros=[]
 for i in (1,2):
  p=work/f'independent_{MODE}_session_{i}.json';s=B.load(p)
  assert s['complete'] and s['partial_pair'] is None and len(s['macros'])==6
  assert s['plan_sha256']==B.sha(work/f'independent_{MODE}_plan.json')
  assert s['exact_real_fights_per_pair']==25600 and s['interpolated_fight_equivalents_per_label']==6400
  auth=B.load(work/f'independent_{MODE}_session_{i}_authorization.json')
  assert auth['authorization']==B.ref(work/AUTH)and auth['session']==B.ref(p)
  macros+=s['macros']
 assert not (work/f'independent_{MODE}_assessment.json').exists()
 B.engine.WORK=work;B.engine.boundary=lambda:authorized_full200(work);B.engine.analyze(MODE)
 raw=B.load(work/f'independent_{MODE}_assessment.json')
 def summary(v):return dict(median=statistics.median(v),minimum=min(v),maximum=max(v))
 speed={m:summary([r['costs'][m]['A']/r['costs'][m]['B']for r in macros])for m in ('cpu_s','wall_s','cycles')}
 fps={label:summary([6400/r['costs']['cpu_s'][label]for r in macros])for label in ('A','B')}
 costs={m:{label:summary([r['costs'][m][label]/32 for r in macros])for label in ('A','B')}for m in ('cpu_s','wall_s')}
 report=dict(user_authorization=B.ref(work/O.PLAN_NAME),resolution_plan=B.ref(work/AUTH),
  AA_calibration_passed=False,AA_pass_requirement_overridden=True,calibrated_performance_acceptance=False,
  independent_pairs=12,window_real_fights=200,raw_assessment=B.ref(work/f'independent_{MODE}_assessment.json'),
  reduction_percent=raw['median_pct'],block95_percent=raw['block95_pct'],
  speedup_pair_extrema=speed,CPU_fights_per_second_pair_extrema=fps,cost_per200_pair_extrema=costs,
  old_short_window_samples=B.ref(work/'independent_ab_session_1.json'),old_samples_pooled=False,
  all_samples_retained=True,scope='User-authorized descriptive AB with full200 windows;original AA calibration failed.')
 B.create(work/'user_authorized_AB_full200_assessment.json',report)
 print(json.dumps(report),flush=True)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','session','analyze'])
 p.add_argument('--work',type=Path,default=A/'timing_final519');p.add_argument('--index',type=int,choices=[1,2]);args=p.parse_args()
 if args.action=='prepare':prepare(args.work)
 elif args.action=='session':assert args.index;session(args.work,args.index)
 else:analyze(args.work)
