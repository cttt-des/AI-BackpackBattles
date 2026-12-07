"""One bounded same-DLL empirical background-load calibration,not a CPU quota.

Reuse the frozen real200 worker;log(wall)=a+b*background_load_percentage.
Keep the first24 samples and every raw observation,including weak fits.
"""
import hashlib,importlib.util,json,math,os,statistics,subprocess,sys,time
from pathlib import Path
import psutil
W=Path(__file__).resolve().parent;A=W/'artifacts';OUT=A/'final519_load20'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def create(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2)
if len(sys.argv)>1 and sys.argv[1]=='_load':
 psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
 start=time.perf_counter();deadline=start+120
 while time.perf_counter()<deadline:
  cycle=time.perf_counter();duty=.2 if int((cycle-start)/10)%2==0 else .85
  stop=min(deadline,cycle+.02*duty)
  while time.perf_counter()<stop:pass
  rest=min(deadline,cycle+.02)-time.perf_counter()
  if rest>0:time.sleep(rest)
 sys.exit(0)

def fit(rows):
 xs=[r['background_load_pct']for r in rows];ys=[math.log(r['wall_s'])for r in rows]
 x=statistics.mean(xs);y=statistics.mean(ys);den=sum((v-x)**2 for v in xs)
 assert den>0,'No observed load variation;no empirical slope can be fitted'
 b=sum((a-x)*(c-y)for a,c in zip(xs,ys))/den;a=y-b*x
 pred=[a+b*v for v in xs];sst=sum((v-y)**2 for v in ys)
 return a,b,1-sum((u-v)**2 for u,v in zip(ys,pred))/sst if sst else None

def main():
 assert os.environ.get('NATIVE_BUILD_SESSION'),'Use managed launcher'
 assert psutil.virtual_memory().available>=3.2*2**30
 spec=importlib.util.spec_from_file_location('_final519_load20_timing',W/'final_timing.py')
 B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)
 work=A/'timing_final519';B.boundary(work);B.engine.WORK=work;plan=B.load(work/'independent_ab_plan.json')
 assert plan['dll_sha256']['B']=='9aa945f028700ae972b69efd29dd9ca254ae717da77de5975ba5955a2e106912'
 psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
 logical=psutil.cpu_count();assert logical==8
 OUT.mkdir(exist_ok=False)
 settings=dict(candidate=dict(path=plan['paths']['B'],sha256=plan['dll_sha256']['B']),
  cache=B.ref(work/'cached_real200_jobs.json'),driver=B.ref(Path(__file__)),
  formula='log(wall_s)=a+b*background_load_pct;fps20=fps_observed*exp(b*(background_load_pct-20))',
  definition='background_load_pct=system_load_after-100*main_thread_cpu_s/(wall_s*8)',
  samples=24,fights_per_sample=200,workers=1,priority='BelowNormal',logical_cpus=logical,
  warmup_s=30,background_workers=2,background_period_s=.02,background_phase_s=10,
  background_duties=[.2,.85],background_max_s=120,CPU_affinity=6,
  interpretation='Empirical background20 estimate,not20% simulation quota;not additional AB evidence')
 create(OUT/'plan.json',settings)
 arm=None;loads=[];samples=[];error=None;started=time.perf_counter()
 try:
  arm=B.engine.Arm(plan['paths']['B'],plan)
  for _ in range(2):loads.append(subprocess.Popen([sys.executable,'-u',__file__,'_load'],creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS))
  warm=time.perf_counter()
  while time.perf_counter()-warm<30:arm.ask('run',list(range(200)))
  arm.ask('gc')
  for i in range(24):
   assert psutil.virtual_memory().available>=2*2**30
   before=psutil.cpu_percent(interval=None);battery_before=psutil.sensors_battery()
   row=arm.ask('run',list(range(200)))
   system_after=psutil.cpu_percent(interval=None);battery_after=psutil.sensors_battery()
   assert row['verified_cases']==200 and row['logical_cpu']==6 and row['wall_s']>0 and row['cpu_s']>0
   background=system_after-100*row['cpu_s']/(row['wall_s']*logical)
   sample=dict(index=i,**row,fights_per_second=200/row['wall_s'],load_pct_before=before,
    system_load_pct=system_after,background_load_pct=background,
    on_ac_before=None if battery_before is None else battery_before.power_plugged,
    on_ac_after=None if battery_after is None else battery_after.power_plugged)
   samples.append(sample);print(json.dumps(sample),flush=True)
 except BaseException as ex:error=dict(type=type(ex).__name__,message=str(ex));raise
 finally:
  try:
   if arm is not None:arm.close()
  finally:
   for p in loads:
    if p.poll()is None:p.terminate()
    p.wait(timeout=10)
   create(OUT/'raw24.json',dict(plan=B.ref(OUT/'plan.json'),samples=samples,error=error,all_samples_retained=True,elapsed_s=time.perf_counter()-started))
 assert len(samples)==24
 a,b,r2=fit(samples);normalized=[r['fights_per_second']*math.exp(b*(r['background_load_pct']-20))for r in samples]
 errors=[]
 for begin in range(0,24,4):
  train=samples[:begin]+samples[begin+4:];aa,bb,_=fit(train)
  errors.extend(abs(math.exp(aa+bb*r['background_load_pct'])/r['wall_s']-1)for r in samples[begin:begin+4])
 loads_seen=[r['background_load_pct']for r in samples];p90=sorted(errors)[math.ceil(.9*len(errors))-1]
 result=dict(candidate=settings['candidate'],raw=B.ref(OUT/'raw24.json'),plan=B.ref(OUT/'plan.json'),
  sample_count=24,background_load_range_pct=[min(loads_seen),max(loads_seen)],reference_load_pct=20,
  reference_is_extrapolation=not min(loads_seen)<=20<=max(loads_seen),
  log_wall_intercept=a,log_wall_slope_per_load_point=b,r_squared_log_wall=r2,
  fitted_fights_per_second_at20=200/math.exp(a+b*20),
  normalized_sample_FPS=dict(median=statistics.median(normalized),minimum=min(normalized),maximum=max(normalized)),
  normalized_samples=normalized,group4_holdout_relative_time_error=dict(median=statistics.median(errors),p90=p90),
  observed_wall_FPS=dict(median=statistics.median(r['fights_per_second']for r in samples),minimum=min(r['fights_per_second']for r in samples),maximum=max(r['fights_per_second']for r in samples)),
  same_DLL=True,empirical_estimate_only=True,new_AB_or_semantic_claim=False)
 B.boundary(work);assert settings['driver']==B.ref(Path(__file__))
 create(OUT/'estimate.json',result);print(json.dumps(result),flush=True)

if __name__=='__main__':main()
