"""Reuse one Program for a named combined probe or a single whole emission."""
import gc,importlib,json,sys,time
from pathlib import Path
import source_contract_tools as U
G=U.G;A=Path(__file__).parent/'artifacts';sys.path.insert(0,str(G.resolve()))
p=globals()['PROGRAM'];name=globals()['OUTPUT_NAME'];targets=globals().get('TARGETS')
assert type(name)is str and name.replace('_','').isalnum()
out=A/(name+'.json');assert not any(q.exists()for q in (out,out.with_suffix('.hpp'),out.with_suffix('.inc')))
for module in ('typed_pass','state_layout','compile_rules'):importlib.reload(importlib.import_module(module))
import compile_rules as C
raw=(G/'host_contract.json').read_bytes();cfg=json.loads(raw);cfg.pop('target_item_ids',None)
if targets is not None:cfg['target_item_ids']=list(targets)
start=time.perf_counter();r,h=C.build(p,cfg,automatic_scalar_state=True);elapsed=time.perf_counter()-start
r['scan_all']=targets is None;r['contract_sha256']=U.sha(raw)
r['author_scope']=dict(base_Main_sha256=U.sha(raw),scan_all=targets is None,
 finite_target_ids=targets,whole_build_invocations=int(targets is None),existing_program_reused=True,
 build_wall_s_diagnostic_only=elapsed)
for path,text in ((out,json.dumps(r,indent=2,allow_nan=False)),(out.with_suffix('.hpp'),h),
                  (out.with_suffix('.inc'),r['scalar_host_include'])):
 with path.open('x',encoding='utf8',newline='\n')as f:f.write(text+'\n')
closed=set(r['body_closed_item_ids']);summary=dict(closed=len(closed),elapsed_s=elapsed,Main_sha256=U.sha(raw),report=str(out))
if targets is not None:
 summary['closed_ids']=sorted(closed);summary['blocked']=[dict(item_id=row['item_id'],blocked=row['blocked'])for row in r['items']if row['blocked']]
if globals().get('PRIOR_REPORT')is not None:
 old=set(json.loads(Path(globals()['PRIOR_REPORT']).read_bytes())['body_closed_item_ids'])
 summary.update(added=sorted(closed-old),lost=sorted(old-closed));assert not old-closed
 if globals().get('EXPECTED_ADDED')is not None:assert closed-old==set(globals()['EXPECTED_ADDED'])
print(json.dumps(summary),flush=True)
del r,h,cfg;gc.collect()
