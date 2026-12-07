"""One pure full2604 pass through the unmodified verifier, stopping before DLLs."""
import ctypes,hashlib,json,sys,time,types,traceback
from pathlib import Path
import psutil
psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
ROOT=Path.cwd();W=Path(__file__).parent;A=W/'artifacts';sys.path.insert(0,str(ROOT))
def forbidden(*a,**kw):raise AssertionError('Pure preflight cannot load or run any DLL')
ctypes.CDLL=forbidden
from backpack_native import sim as N
from tools import _cpp_verify_events as V
N.NativeSimulator.__init__=forbidden;V.NativeSimulator.__init__=forbidden
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_bytes())
ref=lambda p:dict(path=str(p),sha256=sha(p))
base=Path('output/_v1110/static_v1/wave1/artifacts/all_prepared_jobs.json')
audit=Path('output/_v1110/static_v1/wave1/artifacts/corpus39_selection.json')
jobs=load(base)['jobs'];repairs=load(W/'prepared_input_repairs.json')['repairs']
for repair in repairs:
 cid=repair['case_id'];matches=[j for j in jobs if cid in j['case_ids']];assert len(matches)==1
 job=matches[0];assert{k:v for k,v in job.items()if k!='case_ids'}==repair['expected_original_job']
 for key in ('repair','independent_review','strict_Native'):
  assert sha(repair[key]['path'])==repair[key]['sha256']
 job['case_ids'].remove(cid);jobs.append(repair['replacement_job'])
jobs=[j for j in jobs if j['case_ids']]
ids=[cid for j in jobs for cid in j['case_ids']]
assert len(ids)==len(set(ids))==2604 and set(ids)=={c['case_id']for c in load(audit)['cases']}
jobpath=A/'full2604_identity_preflight_jobs.json'
if jobpath.exists():assert load(jobpath)==dict(schema=1,jobs=jobs)
else:
 with jobpath.open('x',encoding='utf8')as f:json.dump(dict(schema=1,jobs=jobs),f,indent=2)
runtime=load('backpack_native/gd_core_runtime.json')
class Port:
 data=runtime;item_ids={name:i for i,name in enumerate(runtime['items'])}
 _charge_frame_of=N.NativeSimulator._charge_frame_of
 def pack_side(self,*a,**kw):return N.NativeSimulator.pack_side(self,*a,**kw,strict=True)
class StopReference:
 calls=0
 def reference(self,*a,**kw):self.calls+=1;raise RuntimeError('PURE_FULL2604_STOP_BEFORE_ANY_DLL')
port=Port();stop=StopReference();rows=[];failed=[];start=time.perf_counter()
for job in V.prepared_corpus_jobs(jobpath):
 args=types.SimpleNamespace(original_dir=job['paths']['original_dir'],fights_root=job['paths']['fights_root'],
                            align_root=job['paths']['align_root'],below_master=None,cache_context=stop)
 for cid in job['case_ids']:
  previous=stop.calls
  try:
   rec=V.compare_native_case(port,None,None,args,job['cases'][cid],cid)
   passed=stop.calls==previous+1 and rec['category']=='reference_invalid'and rec['notes']==['PURE_FULL2604_STOP_BEFORE_ANY_DLL']
  except Exception as error:
   passed=False;rec=dict(caseId=cid,category='pure_preflight_exception',exception_type=type(error).__name__,traceback=traceback.format_exc())
  if not passed:failed.append(rec)
  rows.append(dict(case_id=cid,passed=passed))
  if len(rows)%128==0:print(json.dumps(dict(completed=len(rows),failed=len(failed))),flush=True)
assert len(rows)==2604
out=A/'full2604_identity_preflight.json'
with out.open('x',encoding='utf8')as f:json.dump(dict(status='passed'if not failed else'input preflight failures require repair before final Native',
 requested=2604,passed=2604-len(failed),failed=failed,rows=rows,usable_jobs=ref(jobpath),base_jobs=ref(base),audit=ref(audit),
 verifier=ref('tools/_cpp_verify_events.py'),runtime=ref('backpack_native/gd_core_runtime.json'),
 input_repairs=ref(W/'prepared_input_repairs.json'),actual_reference_sentinels=stop.calls,
 checks='original/prepared/fixture identity and controls,original terminal,and real strict CABI packing;stop at reference before Native',
 elapsed_s_diagnostic_only=time.perf_counter()-start,Native=0,source_closure_or_battle_acceptance=False,full2604_certificate=False),f,indent=2)
print(json.dumps(dict(preflight_cases=2604,passed=2604-len(failed),Native=0)),flush=True)
