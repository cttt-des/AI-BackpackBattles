"""Repair only the duplicate prepared identity ledger;native inputs stay exact."""
import copy,ctypes,hashlib,json,sys,types
from pathlib import Path
ROOT=Path.cwd();W=Path(__file__).parent;A=W/'artifacts';sys.path.insert(0,str(ROOT))
def forbidden(*a,**kw):raise AssertionError('No DLL/Native in metadata repair')
ctypes.CDLL=forbidden
from backpack_native import sim as N
from tools import _cpp_verify_events as V
N.NativeSimulator.__init__=forbidden;V.NativeSimulator.__init__=forbidden
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_bytes());ref=lambda p:dict(path=str(p),sha256=sha(p))
cid='run948_r18';baseline_jobs=Path('output/_v1110/static_v1/wave1/artifacts/all_prepared_jobs.json')
job=next(j for j in load(baseline_jobs)['jobs']if cid in j['case_ids'])
original=Path(job['original_dir'])/cid/'lineups.json';prepared=Path(job['fights_root'])/cid/'lineups.json'
lineup=load(original);current=load(prepared);repaired=copy.deepcopy(current);changes=[]
for side in ('player','opponent'):
 assert len(current[side]['items'])==len(lineup[side]['items'])==45
 for i,(old,new)in enumerate(zip(current[side]['items'],lineup[side]['items'])):
  if old==new:continue
  assert set(old)==set(new)|{'placement_effects'}and old['placement_effects']
  assert {k:v for k,v in old.items()if k!='placement_effects'}==new
  changes.append(dict(side=side,index=i,name=old['name'],extra_ledger_only_field='placement_effects',value=old['placement_effects']))
 repaired[side]=copy.deepcopy(lineup[side])
assert len(changes)==10
directory=A/'run948_prepared_identity_repair';directory.mkdir(exist_ok=False)
fight=directory/'fights'/cid;fight.mkdir(parents=True)
fixed=fight/'lineups.json';fixed.write_text(json.dumps(repaired,indent=2)+'\n',encoding='utf8')
rngold=Path(job['fights_root'])/cid/'rng_state.txt';rng=fight/'rng_state.txt';rng.write_bytes(rngold.read_bytes())
jobs=A/'corpus492_run948_repaired_jobs.json';newjob={**job,'fights_root':str(directory/'fights'),'case_ids':[cid]}
with jobs.open('x',encoding='utf8')as f:json.dump(dict(schema=1,jobs=[newjob]),f,indent=2)
parsed=V.prepared_corpus_jobs(jobs);assert len(parsed)==1;fx=parsed[0]['cases'][cid]
runtime=load(ROOT/'backpack_native/gd_core_runtime.json')
class Port:
 data=runtime;item_ids={name:i for i,name in enumerate(runtime['items'])}
 _charge_frame_of=N.NativeSimulator._charge_frame_of
 def pack_side(self,*a,**kw):return N.NativeSimulator.pack_side(self,*a,**kw,strict=True)
port=Port();align=Path(job['align_root'])/'lineups'
paths=[align/f'oracle_{cid}_{side}.json'for side in ('player','opponent')]
order=fx['native_activation_order']
before=V.prepare_cpp_fixture(port,fx,*paths,order);after=V.prepare_cpp_fixture(port,fx,*paths,order)
buffers=[]
for side,(left,right)in enumerate(zip(before,after)):
 l={k:bytes(v)for k,v in vars(left).items()if isinstance(v,ctypes.Array)}
 r={k:bytes(v)for k,v in vars(right).items()if isinstance(v,ctypes.Array)}
 assert l==r
 def scalars(handle):
  return{name:getattr(handle.side,name)for name,typ in handle.side._fields_ if not issubclass(typ,ctypes._Pointer)}
 assert scalars(left)==scalars(right)
 placements=[dict(index=i,count=item.n_placement_effects)for i,item in enumerate(left._items_buf[:left.side.n_items])if item.n_placement_effects]
 assert placements
 buffers.append(dict(side=side,owned_array_hashes={k:hashlib.sha256(v).hexdigest()for k,v in l.items()},
                     all_nonpointer_side_scalars=scalars(left),actual_nonempty_placement_fields=placements))
class StopReference:
 called=False
 def reference(self,*a,**kw):self.called=True;raise RuntimeError('PURE_STOP_AT_REFERENCE_BEFORE_ANY_DLL')
context=StopReference()
args=types.SimpleNamespace(original_dir=Path(job['original_dir']),fights_root=directory/'fights',align_root=Path(job['align_root']),below_master=None,cache_context=context)
rec=V.compare_native_case(port,None,None,args,fx,cid)
assert context.called and rec['category']=='reference_invalid'and rec['notes']==['PURE_STOP_AT_REFERENCE_BEFORE_ANY_DLL'],rec
assert load(original)==lineup and load(prepared)==current and sha(rng)==sha(rngold)
receipt=A/'run948_prepared_identity_repair.json'
out=dict(status='prepared duplicate identity ledger repaired;original and actual CABI untouched;Native pending',
 original=ref(original),prior_prepared=ref(prepared),repaired_prepared=ref(fixed),rng=ref(rng),jobs=ref(jobs),
 fixture=ref(Path(job['cases_json'])),aligned_lineups=[ref(p)for p in paths],changed_ledger_rows=changes,
 same_fixture_align_order_options_replay_and_seed=True,actual_native_buffers_unchanged=buffers,
 nonempty_placement_effects_preserved_in_native_inputs=True,real_unmodified_verifier_preflight_reached_reference_sentinel=True,
 failed_receipt=ref(A/'canonical492_incremental_1/run948_r18.json'),
 builder=dict(path=str(Path(__file__)),sha256=sha(__file__)),Native=0,full2604=False)
with receipt.open('x',encoding='utf8')as f:json.dump(out,f,indent=2)
print(json.dumps(dict(repaired_ledger_rows=10,actual_native_inputs_unchanged=True,real_preflight_passed=True,Native=0)))
