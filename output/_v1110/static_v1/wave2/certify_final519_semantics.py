"""Root issues a semantic certificate only from actual final-DLL2604 receipts.

Read-only until the new certificate/review and current gate pointer are written.
Does not run battles, manufacture coverage, or grant performance acceptance.
"""
import argparse,hashlib,json
from pathlib import Path
W=Path(__file__).parent;A=W/'artifacts';D=A/'final519_validation_1';P=A/'final519_pgo_attempt2'
assert Path.cwd().resolve()==Path(__file__).resolve().parents[4],'Run from the repository ROOT'
parser=argparse.ArgumentParser();parser.add_argument('--validation',type=Path,default=D)
D=parser.parse_args().validation.resolve();assert D.is_relative_to(A.resolve())
load=lambda p:json.loads(Path(p).read_bytes())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
ref=lambda p:dict(path=str(p),sha256=sha(p))
def create(p,v):
 with p.open('x',encoding='utf8') as f:json.dump(v,f,indent=2)
def bound(row):
 assert sha(row['path'])==row['sha256'],row['path']
 return load(row['path'])
source=bound(load(A/'final519_source_root_review.json')['source'])
source_review=load(A/'final519_source_root_review.json')
assert source_review['source_prerequisite_passed'] and source_review['generated_cpp_unchanged']
independent=bound(source_review['independent_source_review'])
assert independent['source_review_passed'] and independent['pgo_plan_source_prerequisite_satisfied']
assert source['contract_sha256']==sha('native_sim_cpp/static_v1/generator/host_contract.json')
assert source['body_kinds']==519 and source['eligible_canonical_cases']==2604
result=load(D/'result.json');admission=bound(result['admission'])
segmented=result.get('complete_original2604_across_segments') is True
assert result['status']=='requested-strict-validation-passed'
if not segmented:assert result['complete_original2604_this_invocation'] is True and admission['retry_failed_from'] is None
assert admission['original2604_exact_membership'] is True
assert admission['strict400B_Raw_origins_6phase_assembly'] is True
assert admission['bag_socket_variant_added'] is False
candidate=result['candidate'];assert sha(candidate['path'])==candidate['sha256']
assert candidate==admission['candidate']
for row in admission['PGO'].values():assert sha(row['path'])==row['sha256']
build=load(P/'build_receipt.json');frozen=load(P/'frozen_plan.json')
assert build['status']=='build-and800-differential-passed' and build['plan_sha256']==sha(P/'frozen_plan.json')
assert frozen['attestation']=='Root-reviewed519-and-ordinary-semantics' and frozen['closed_kind_count']==519
assert build['stages'][1]['phase']=='use' and build['stages'][1]['artifact_sha256']==candidate['sha256']
assert build['exported_files']['candidate_pgo_lto.dll']==candidate['sha256']
assert Path(frozen['prerequisites']['source_review']['path']).resolve()==(A/'final519_source_root_review.json').resolve()
assert frozen['prerequisites']['source_review']['sha256']==sha(A/'final519_source_root_review.json')
for row in frozen['prerequisites'].values():assert sha(row['path'])==row['sha256']
jobs=bound(load(A/'chess519_pre_native_plan.json')['full_usable_jobs'])
ids=[cid for j in jobs['jobs'] for cid in j['case_ids']]
assert len(ids)==len(set(ids))==2604
selected=admission['selected_ids'];assert len(selected)==len(set(selected)) and set(selected)<=set(ids)
if not segmented:assert ids==selected
assert {x['name'] for x in result['groups']}=={'canonical','stamina'}
group=next(x for x in result['groups'] if x['name']=='canonical')
summary=bound(group['summary']);new_inventory=bound(group['records']);new_count=len(selected)
assert summary['total_requested']==summary['total']==summary['passed']==new_count
assert summary['candidate_loaded']['sha256']==candidate['sha256']
for field in ('result_400B_checks_executed','result_400B_checks_passed','raw_event_checks_executed','raw_event_checks_passed','phase_checks_executed','phase_checks_passed','candidate_completed_native_battles'):
 assert summary[field]==new_count,field
assert summary['strict_item_origins'] is True and summary['strict_gem_origins'] is True and summary['phase_checks_not_run']==0
assert summary['assembly_observation']['checks_executed']==summary['assembly_observation']['checks_passed']==new_count
assert len(new_inventory)==new_count and {Path(r['path']).stem for r in new_inventory}==set(selected)
if segmented:
 reused_inventory=bound(result['reused_records']);inventory=bound(result['original2604_union_records'])
 reused_ids=[Path(r['path']).stem for r in reused_inventory]
 assert len(reused_ids)==len(set(reused_ids)) and not set(reused_ids)&set(selected)
 assert set(reused_ids)|set(selected)==set(ids)
 assert result['original2604_ordered_ids_sha256']==hashlib.sha256(json.dumps(ids,separators=(',',':')).encode()).hexdigest()
 assert [Path(r['path']).stem for r in inventory]==ids
 expected={Path(r['path']).stem:r for r in [*reused_inventory,*new_inventory]}
 assert all(r==expected[Path(r['path']).stem]for r in inventory)
 prefix_input_review_path=A/'review_final519_paused_prefix_input_delta.json'
 assert sha(prefix_input_review_path)=='85cbf19975924823e9016fc6e57b0cc34bc5e92b2ca4afba82303af1e62b156f'
 prefix_inputs=load(prefix_input_review_path)
 assert prefix_inputs['case_count']==11 and prefix_inputs['source_input_leaf_checks']==88
 assert {r['case_id']for r in prefix_inputs['cases']}==set(reused_ids)
 verified_leaves={}
 for case in prefix_inputs['cases']:
  assert case['record']=={k:v for k,v in expected[case['case_id']].items()if k in ('path','sha256')}
  for leaf in [case['record'],case['reference_cache'],case['fixture_manifest'],*case['leaf_checks']]:
   if leaf['path']not in verified_leaves:verified_leaves[leaf['path']]=sha(leaf['path'])
   assert verified_leaves[leaf['path']]==leaf['sha256'],leaf['path']
else:inventory=new_inventory
assert len(inventory)==2604 and {Path(r['path']).stem for r in inventory}==set(ids)
rows=0
for item in inventory:
 r=bound(item);cid=Path(item['path']).stem
 assert r['caseId']==cid and r['category']=='pass' and r['native_last_error']==0,cid
 assert len(bytes.fromhex(r['candidate_result_abi_hex']))==400 and r['candidate_result_abi_hex']==r['reference_result_abi_hex'],cid
 assert all(r[k] is None for k in ('result_400B_first','reference_raw_events_first','strict_item_first','strict_gem_first')),cid
 assert r['natural_ending_match'] is True and r['winner_match'] is True and not r['missing_fields'],cid
 snap=r['candidate_snapshots'];assert snap['status']==0 and snap['count']==6 and snap['phase_mask']==63,cid
 assert [x['phase']for x in snap['snapshots']]==[1,2,3,4,5,6] and r['phase_check']['passed'] is True,cid
 assembly=r['assembly_check'];assert assembly['passed'] and assembly['reference_certified'] and assembly['candidate_loaded']['sha256']==candidate['sha256'],cid
 rows+=len(r['candidate_raw_events'])
stamina_group=next(x for x in result['groups']if x['name']=='stamina')
ss=bound(stamina_group['summary']);sr=bound(stamina_group['record'])
assert ss['total']==ss['passed']==1 and ss['candidate_loaded']['sha256']==candidate['sha256']
assert sr['category']=='pass' and sr['result_400B_first'] is None and sr['raw_events_first'] is None
assert sr['candidate_result_abi_hex']==sr['reference_result_abi_hex'] and sr['phase_check']['passed']
assert sr['assembly_check']['passed'] and sr['assembly_check']['candidate_loaded']['sha256']==candidate['sha256']
fixture=Path(stamina_group['record']['path']).name
assert sr['actual_input_sha256']==load(A/'directed492_stamina_1'/fixture)['actual_input_sha256']
driver_plan=bound(admission['driver_plan'])
driver_sha=driver_plan['driver']['sha256']if segmented else driver_plan['driver_sha256']
assert sha(admission['runner']['path'])==admission['runner']['sha256']==driver_sha
if segmented:assert Path(driver_plan['driver']['path']).resolve()==Path(admission['runner']['path']).resolve()
driver_review_path=A/('review_final519_resume_driver.json'if segmented else'review_final519_validation_attempt2_driver.json');driver_review=load(driver_review_path)
assert driver_review['status']==('accepted_for_defined_resume_scope;actualPGO2604pending'if segmented else'accepted_for_defined_driver_scope;actualPGO2604pending')
assert driver_review['driver']['sha256']==admission['runner']['sha256'] and driver_review['plan']['sha256']==admission['driver_plan']['sha256']
protected_plan=bound(admission['base_driver_plan'])if segmented else driver_plan
for path,expected in protected_plan['protected'].items():assert sha(path)==expected,path
review=dict(status='Root inspected all2604 final PGO DLL raw receipts and unchanged stamina1',
 candidate=candidate,validation_result=ref(D/'result.json'),admission=result['admission'],
 canonical_summary=group['summary'],new_canonical_receipts=group['records'],
 canonical_receipts=result['original2604_union_records']if segmented else group['records'],
 segmented_resume=segmented,new_originals_checked=new_count,reused_originals_checked=2604-new_count,
 paused_prefix_input_review=ref(prefix_input_review_path)if segmented else None,
 passed_originals=2604,raw_event_rows=rows,directed_stamina=stamina_group,
 source_review=ref(A/'final519_source_root_review.json'),independent_source_review=source_review['independent_source_review'],
 independent_validation_driver_review=ref(driver_review_path),
 final_pgo_build=ref(P/'build_receipt.json'),all_400B_raw_origins_sixphase_assembly_passed=True,
 full2604=True,final_pgo_lto=True,performance_acceptance=False,timing_samples=0,
 scope='Exact frozen2604 originals and directed stamina only;not all unknown inputs or all mutable private state. Chess pieces cannot carry gems.')
review_path=A/'final519_semantics_root_review.json';create(review_path,review)
certificate=dict(full2604=True,passed_originals=2604,final_pgo_lto=True,independent_review_passed=True,
 independent_review_scope='Independent Source and validation-driver reviews;Root inspects actual final-DLL2604 receipts. No independent Native execution is claimed.',
 candidate=candidate,source_closed_kinds=519,semantic_review=ref(review_path),
 independent_source_review=source_review['independent_source_review'],
 independent_validation_driver_review=ref(driver_review_path),
 phase1_semantics_complete=True,phase1_complete=False,performance_acceptance=False,timing_samples=0,
 active_runtime_modified=False)
certificate_path=A/'final519_acceptance.json';create(certificate_path,certificate)
gate_path=W/'gate.json';gate=load(gate_path)
gate['final519_semantics']={**certificate,'certificate':ref(certificate_path)}
gate_path.write_text(json.dumps(gate,indent=2)+'\n',encoding='utf8')
print(json.dumps(dict(full2604=True,passed_originals=2604,raw_event_rows=rows,final_pgo_lto=True,performance_acceptance=False)))
