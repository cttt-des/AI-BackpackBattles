"""Lovers text/IR only;no Program,Compiler or native execution by default."""
import copy,json,sys,types,unittest
from pathlib import Path
import frontend as F
import typed_pass as T
import card_chain_policy as A
import lovers_source_policy as P
G=Path(P.__file__).parent

def source_fixture():
 recipe=json.loads((F.RECIPE/'recipe.json').read_bytes());z=recipe['generator'];patcher=F.module('lover_test_patch',F.NATIVE/'tools/rebuild_native_1110.py');data=patcher.apply_bound_patch((F.ROOT/z['repository_path']).read_bytes(),(F.RECIPE/z['patch']).read_bytes(),z)
 parser=types.ModuleType('lover_test_parser');parser.__file__=str(F.ROOT/z['repository_path']);sys.modules[parser.__name__]=parser;exec(compile(data,parser.__file__,'exec'),parser.__dict__)
 patches={x['path']:x for x in recipe['gd_adaptations']};classes={};sources={}
 for owner in(P.OWNER,P.CONTEXT):
  b=(F.NATIVE/owner).read_bytes();F.require(F.sha(b)==recipe['repository_gd_sha256'][owner],'Source preimage changed')
  if owner in patches:z=patches[owner];b=patcher.apply_bound_patch(b,(F.RECIPE/z['patch']).read_bytes(),z)
  sources[owner]=b.decode();classes[owner]=types.SimpleNamespace(decl=parser.Parser(parser.lex_gdscript(sources[owner],owner),owner).parse_class())
 p=types.SimpleNamespace(classes=classes,sources=sources);return p,P.original_nodes(p)

class LoversTextTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.main=json.loads((G/'host_contract.json').read_bytes());cls.p,cls.n=source_fixture()
 def lowerer(self,row,**changes):
  c=copy.deepcopy(self.main);c[P.POLICY]={'enabled':True};c[A.POLICY]={'enabled':True}
  session=types.SimpleNamespace(program=self.p,_lovers_nodes=self.n,host_calls=set());session.require_host_dependencies=lambda *a:None
  d=dict(program=self.p,owner=P.OWNER,leaf=P.OWNER,current_method=row['method'],locals={},fields={},contract=c,session=session,require_phase=lambda *a:None,used_fields={A.CORE+'::ctx':P._STATIC['context_field']})
  d.update(changes);return types.SimpleNamespace(**d)
 def test_baseline_static_JSON_and_complete_class_schema(self):
  P.guard_contract(self.main);P.guard_contract(T.normalize_contract(self.main));P.check_static()
  for row in P._STATIC['classes'].values():self.assertTrue({'ast','source','methods','MRO'}<=set(row))
  self.assertEqual(json.loads(json.dumps(P._STATIC)),P._STATIC)
  self.assertEqual(P.FIELD_TABLE_EXTENSIONS,{'cardFieldDeck':[P.OWNER],'cardFieldPosition':[P.OWNER]})
 def test_four_effective_nodes_source_business_and_fields(self):
  self.assertEqual(len(self.n),4);self.assertEqual(set(self.n),set(P._STATIC['nodes']))
  for key,row in self.n.items():self.assertEqual(P.digest(row['node']),P._STATIC['nodes'][key]['ast'])
  self.assertEqual(P.digest(self.p.classes[P.OWNER].decl),P._STATIC['classes'][P.OWNER]['ast'])
  fields={v.name:v for v in self.p.classes[P.OWNER].decl.vars};self.assertEqual(set(fields),{'particle_draw_frame','particle_start_phase','particle_hidden_at','healAmp','dam','regen'})
  self.assertEqual(fields['particle_draw_frame'].init.op,'-');self.assertEqual(fields['particle_start_phase'].init.val,0)
  self.assertIn('stealLife(dam, getP_m("lifesteal") / 100.0)',self.p.sources[P.OWNER]);self.assertIn('particle_hidden_at = next_idle + 76',self.p.sources[P.OWNER]);self.assertIn('func prepare():',self.p.sources[P.OWNER])
 def test_typed_private_expressions_and_args_before_receiver(self):
  for row in self.n.values():
   l=self.lowerer(row);node=row['node'];trace=[]
   def expr(n,path):
    trace.append(path)
    if row['tag']=='restart'and n in node.args:
     i=next(i for i,v in enumerate(node.args)if v is n);return T.Value('bool'if i==2 else'i64','local',data='a'+str(i))
    return T.Value('context','field',data=A.CORE+'::ctx')
   l.expr=expr;value=P.lower(l,node,row['path']);self.assertEqual(value.type,'i64'if row['tag']in('restart','particle_draw_frame')else'bool')
   if row['tag']=='restart':self.assertEqual(T.evaluation_indices(value),[1,2,3,0]);self.assertTrue(value.data['binding']['forbidden_during_ready'])
   else:self.assertEqual(value.data['binding']['ready_effect'],'readonly_no_dispatch')
   self.assertTrue(trace[-1].endswith('.recv'));lines,_=T.CppEmitter(l.contract).expr(value,'');self.assertIn('rule_lovers_','\n'.join(lines))
   l.used_fields[A.CORE+'::ctx']=dict(P._STATIC['context_field'],cpp='h.fake_context()')
   with self.assertRaises(T.Unsupported):P.lower(l,node,row['path'])
 def test_scope_clone_foreign_shadow_off_missing_and_recovery(self):
  for row in self.n.values():
   l=self.lowerer(row);P._scope(l,row['node'],row['path'],row['tag']);self.assertEqual(P.preanalysis_expression_path(l,row['node']),row['path'])
   for changes in({'owner':A.CARD},{'leaf':'gd_core_items/Exclusive/Joker.gd'},{'current_method':'_readyInit'},{'locals':{'ctx':'context'}}):
    with self.assertRaises(T.Unsupported):P._scope(self.lowerer(row,**changes),row['node'],row['path'],row['tag'])
   with self.assertRaises(T.Unsupported):P._scope(l,copy.deepcopy(row['node']),row['path'],row['tag'])
   with self.assertRaises(T.Unsupported):P._scope(l,row['node'],'$other',row['tag'])
   for policy in(A.POLICY,P.POLICY):
    for mode in('off','missing'):
     l=self.lowerer(row)
     if mode=='off':l.contract[policy]['enabled']=False
     else:l.contract.pop(policy)
     with self.assertRaises(T.Unsupported):P._scope(l,row['node'],row['path'],row['tag'])
  row=next(iter(self.n.values()));l=self.lowerer(row,owner=A.CARD);self.assertTrue(P.authorize_common_leaf(l));l.contract[A.POLICY]['enabled']=False
  with self.assertRaises(T.Unsupported):P.authorize_common_leaf(l)
  with self.assertRaises(T.Unsupported):P.authorize_table_leaf(self.p,self.main,P.OWNER)
  self.assertFalse(P.authorize_table_leaf(self.p,self.main,'foreign'))
 def test_Host_alias_private_fields_getters_producers_failclosed(self):
  for section in P.SECTIONS:
   for row in({'args':[],'result':'i64','method':'restartLoversParticleDraws'},{'args':[],'result':'void','source_method':P.OWNER+'::doRevealEffect'},{'args':[],'result':'void','owner':P.OWNER}):
    c=copy.deepcopy(self.main);c.setdefault(section,{})['foreign::entry']=row
    with self.assertRaises(T.Unsupported):P.guard_contract(c)
  for section,key in(('attributes','context::native_frame_rng'),('fields',P.OWNER+'::particle_start_phase'),('attributes','item::dam')):
   c=copy.deepcopy(self.main);c[section][key]={'type':'i64','cpp':'I64{0}'}
   with self.assertRaises(T.Unsupported):P.guard_contract(c)
  for key in('context::scheduleParticleDraws',A.CORE+'::stealLife','character::addHealingEfficiency'):
   c=copy.deepcopy(self.main);rows=c['calls'][key];row=rows[0]if isinstance(rows,list)else rows;row['cpp']='h.fake()'
   with self.assertRaises(T.Unsupported):P.guard_contract(c)
 def test_shared_delta_exact_three_aggregate_checks_and_component_scope(self):
  delta=P._STATIC['shared_state_delta'];before=(F.ROOT/delta['path']).read_text();after=delta['after_text'].replace('\r\n','\n')
  self.assertEqual(after.count('before_physics>max_aggregate_count-extra'),1);self.assertEqual(after.count('next < -max_aggregate_count || next > max_aggregate_count'),1);self.assertEqual(after.count('next_pending < -max_aggregate_count || next_pending > max_aggregate_count'),1);self.assertEqual(after.count('count>max_count'),1);self.assertIn('counts.size()>ring_size',after);self.assertIn('if(count<0)',after)
  self.assertIn('static_assert(sizeof(State)==144)',after)
  fresh=next(v for v in self.p.classes[P.CONTEXT].decl.vars if v.name=='LOVERS_PARTICLE_DRAWS');restart=next(v for v in self.p.classes[P.CONTEXT].decl.vars if v.name=='LOVERS_PARTICLE_RESTART_DRAWS')
  self.assertEqual(sum(v.val for v in fresh.init.elems),140);self.assertEqual(sum(v.val for v in restart.init.elems),140);self.assertEqual(len(fresh.init.elems),14);self.assertEqual(len(restart.init.elems),15)
  self.assertEqual(65533*140+1000000,10174620)
  hpp=(G/'lovers_source_types.hpp').read_text();self.assertIn('volatile F64 previous_as_float',hpp);self.assertNotIn('randi',hpp)
  cpp=(G.parent/'tests/lovers_source_tests.cpp').read_text()
  for term in('0x8000u','0x40u','0x20u','volatile I64 runtime_previous','not whole leaf','mxcsr_modes'):self.assertIn(term,cpp)

 def test_actual_existing_Ternary_condition_path(self):
  fn=next(f for f in self.p.classes[P.OWNER].decl.funcs if f.name=='doRevealEffect')
  ternary,walk_path=next((n,p)for n,p,_ in F.walk(fn)if type(n).__name__=='TernaryExpr')
  row=next(r for r in self.n.values()if r['tag']=='_critical_shake_after_idle');l=self.lowerer(row)
  l.expr=lambda n,path:T.Value('context','field',data=A.CORE+'::ctx')
  probe=types.SimpleNamespace(owner=P.OWNER,origin_guards=set())
  probe.truth_expr=lambda n,path:P.lower(l,n,path)
  probe.expr=lambda n,path:T.Value('i64','literal',data=n.val)
  result=T.Lowerer._expr(probe,ternary,P.compiler_path(walk_path))
  self.assertEqual(result.type,'i64');self.assertEqual(result.children[0].type,'bool')
  self.assertTrue(row['path'].endswith('.condition'));self.assertTrue(row['walk_path'].endswith('.cond_e'))

 def test_private_cpp_tokens_three_actual_witnesses(self):
  P.guard_contract(self.main)
  for kind in ('foreign_lovers','existing_lovers','foreign_particle','field_alias'):
   c=copy.deepcopy(self.main)
   if kind=='foreign_lovers':c['calls']['foreign::alias']={'args':[],'result':'i64','cpp':'h.rule_lovers_particle_frame(ContextRef{})'}
   elif kind=='existing_lovers':
    row=c['calls']['character::getPoison'];row=row[0]if isinstance(row,list)else row
    row['cpp']='h.rule_lovers_restart(ContextRef{}, I64{-1}, I64{0}, false)'
   elif kind=='foreign_particle':c['calls']['foreign::alias']={'args':[],'result':'void','cpp':'h.rule_particle_math_draws(I64{1})'}
   else:c['attributes']['item::foreignCounter']={'type':'i64','cpp':'h.rule_lovers_particle_frame(ContextRef{})'}
   with self.subTest(kind=kind):
    with self.assertRaises(T.Unsupported):P.guard_contract(c)
  self.assertFalse(P.private_cpp({'cpp':'h.my_rule_lovers_ordinary()'}))
  self.assertTrue(P.private_cpp({'write':{'cpp':'h.rule_particle_math_draws(I64{1})'}}))
  from source_identifier_projection import cpp_function
  path='native_sim_cpp/static_v1/generator/particle_draws_atoms.inc'
  body=cpp_function(path,'void rule_particle_math_draws(')
  self.assertIn('while(count>visual::max_shakes)',body)
  self.assertIn('checked_visual(visuals.math_draws(s,visual::max_shakes))',body)
  for marker in('void rule_particle_begin(','void rule_particle_step('):self.assertIn('rule_particle_math_draws(count)',cpp_function(path,marker))
  cpp=(G.parent/'tests/lovers_source_tests.cpp').read_text()
  for term in('#include "../generator/particle_draws_atoms.inc"','visual::Runtime visuals','battle::BattleState s','gd::gd_ge(gd::GdVal::from_int(previous)','actual_particle_atoms_chunk_pipeline','9\'174\'710','I64{2147483647}'):
   self.assertIn(term,cpp)
  self.assertNotIn('volatile F64 converted',cpp)

class LoversExistingProgramTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=globals().get('_PROGRAM')
  if cls.p is None:raise unittest.SkipTest('Root existing Program and real shared installation pending;no F.load')
  cls.main=globals().get('_MAIN')or json.loads((G/'host_contract.json').read_bytes());cls.fragment=globals().get('_FRAGMENT')or P.make_fragment(cls.p,cls.main)
 def test_factory_JSON_and_true_Source_inventory(self):self.assertEqual(json.loads(json.dumps(self.fragment)),self.fragment);P.nodes(self.p)
 def test_Source_universe_and_tree_shadow_reject(self):
  p=copy.copy(self.p);p.sources=dict(p.sources);p.sources[P.OWNER]+='\n# drift\n'
  with self.assertRaises(T.Unsupported):P.nodes(p)
  p=copy.copy(self.p);p.by_tree={k:dict(v)for k,v in p.by_tree.items()};p.by_tree['gd_core_items']['Card']='gd_core/Card.gd'
  with self.assertRaises(T.Unsupported):P.nodes(p)
if __name__=='__main__':unittest.main()
