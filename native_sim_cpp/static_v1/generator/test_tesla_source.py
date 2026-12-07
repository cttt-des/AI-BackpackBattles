"""No Program is loaded here. Root may inject an existing _PROGRAM later."""
import copy,json,sys,types,unittest
from pathlib import Path
import frontend as F
import typed_pass as T
import tesla_source_policy as P
G=Path(P.__file__).parent

def source_fixture():
 # Bind/replay only the parser and ONE Tesla Source,not F.load_inputs/Program.
 recipe=json.loads((F.RECIPE/'recipe.json').read_bytes());row=recipe['generator']
 patch=F.module('tesla_text_patch_reader',F.NATIVE/'tools/rebuild_native_1110.py')
 raw=patch.apply_bound_patch((F.ROOT/row['repository_path']).read_bytes(),(F.RECIPE/row['patch']).read_bytes(),row)
 parser=types.ModuleType('tesla_text_bound_parser');parser.__file__=str(F.ROOT/row['repository_path']);sys.modules[parser.__name__]=parser
 exec(compile(raw,parser.__file__,'exec'),parser.__dict__)
 raw=(F.NATIVE/P.OWNER).read_bytes();F.require(F.sha(raw)==recipe['repository_gd_sha256'][P.OWNER],'actual Tesla preimage drift')
 assert not any(r['path']==P.OWNER for r in recipe['gd_adaptations'])
 decl=parser.Parser(parser.lex_gdscript(raw.decode(),P.OWNER),P.OWNER).parse_class()
 lookup={fn.name:fn for fn in decl.funcs}
 fixture=types.SimpleNamespace(classes={P.OWNER:None},method=lambda o,m:(P.OWNER,lookup[m])if o==P.OWNER and m in lookup else None)
 return decl,fixture,P.original_nodes(fixture)

class TeslaTextTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.main=json.loads((G/'host_contract.json').read_bytes());cls.decl,cls.fixture,cls.selected=source_fixture()
 def lowerer(self,tag,**kw):
  cfg=copy.deepcopy(self.main);cfg[P.POLICY]={'enabled':True,'while':{'exact_test_port':True}}
  session=types.SimpleNamespace(_tesla_nodes=self.selected,automatic_scalar_state=True)
  values=dict(owner=P.OWNER,leaf=P.OWNER,current_method=P.PATHS[tag][0],locals={},fields={},program=self.fixture,contract=cfg,session=session)
  values.update(kw);return types.SimpleNamespace(**values)
 def test_raw_normalize_and_actual_static_dependencies(self):
  P.guard_contract(self.main);P.guard_contract(T.normalize_contract(self.main));P.check_static()
  self.assertEqual(P.BOUND_CPP,__import__('evil_hat_source_policy').BOUND_CPP)
 def test_exact_zap_void_projection_preserves_FP_and_argument_order(self):
  from source_identifier_projection import cpp_function
  l=self.lowerer('zap');node=self.selected['zap'];trace=[]
  def expr(n,path):
   trace.append(path)
   if n is node.callee.recv:return T.Value('core_rng','constant',data='CoreRngRef{}')
   return T.Value('f64','literal',data=n.val)
  l.expr=expr;l.require_phase=lambda *a:None;l.session.host_calls=set();l.session.require_host_dependencies=lambda *a:None
  value=P.lower(l,node,P.PATHS['zap'][1]);self.assertEqual(value.type,'void');self.assertEqual(value.data['binding'],__import__('thunder_charge_policy').ZAP)
  self.assertEqual(T.evaluation_indices(value),[1,2,0]);self.assertTrue(trace[0].endswith('.args[0]'));self.assertTrue(trace[1].endswith('.args[1]'));self.assertTrue(trace[2].endswith('.recv'))
  code='\n'.join(T.CppEmitter(self.main).statements([{'op':'eval','value':value}],''));self.assertIn('h.rule_thunder_zap_rng(',code);self.assertNotIn('h.rule_core_rng_randf_range(',code)
  body=cpp_function('native_sim_cpp/static_v1/generator/thunder_charge_atoms.inc','void rule_thunder_zap_rng(');self.assertIn('const volatile F64 draw=rule_core_rng_randf_range(rng,low,high);',body)
  self.assertEqual(P._STATIC['nodes']['zap']['walk_path'],'$.body[0].body[3].branches[0][1][1].expr')
  with self.assertRaises(T.Unsupported):P.lower(l,copy.deepcopy(node),P.PATHS['zap'][1])
  with self.assertRaises(T.Unsupported):P.lower(l,node,'$moved')
  l.locals={'ctx':'context'}
  with self.assertRaises(T.Unsupported):P.lower(l,node,P.PATHS['zap'][1])
  P.guard_contract(self.main);P.guard_contract(T.normalize_contract(self.main));P.check_static()
  for section,key in(('fields',P.CORE+'::ctx'),('attributes','context::rng')):
   c=copy.deepcopy(self.main);c[section][key]['cpp']='h.fake_rng()'
   with self.assertRaises(T.Unsupported):P.guard_contract(c)
  self.assertIn('native_sim_cpp/versions/1.1.10/native_scalar_equal.hpp',P._STATIC['files'])
 def test_session_identity_cache_preserves_authorization(self):
  from unittest.mock import patch
  l=self.lowerer('inert_if');l.session.program=self.fixture
  with patch.object(P,'original_nodes',side_effect=AssertionError('authenticated cache must avoid walks')):
   for _ in range(64):
    self.assertTrue(P.skip_statement(l,self.selected['inert_if'],P.PATHS['inert_if'][1]))
    self.assertFalse(P.skip_statement(l,object(),'$foreign'))
   foreign=self.lowerer('inert_if',owner=P.ITEM);foreign.session=l.session
   with self.assertRaises(T.Unsupported):P.skip_statement(foreign,self.selected['inert_if'],P.PATHS['inert_if'][1])
   l.contract[P.POLICY]['enabled']=False
   with self.assertRaises(T.Unsupported):P.skip_statement(l,self.selected['inert_if'],P.PATHS['inert_if'][1])
  l=self.lowerer('inert_if');del l.session._tesla_nodes
  with patch.object(P,'original_nodes',wraps=P.original_nodes)as scan:
   for _ in range(64):self.assertFalse(P.skip_statement(l,object(),'$foreign'))
   self.assertEqual(scan.call_count,1)
  l=self.lowerer('inert_if');l.session.program=object()
  with self.assertRaises(T.Unsupported):P.skip_statement(l,self.selected['inert_if'],P.PATHS['inert_if'][1])
 def test_complete_own_declaration_and_seven_original_nodes(self):
  self.assertEqual(F.serialize(self.decl.vars),P._STATIC['fields'])
  self.assertEqual([fn.name for fn in self.decl.funcs],P._STATIC['classes'][P.OWNER]['methods'])
  self.assertEqual(set(self.selected),set(P.PATHS))
  for k,n in self.selected.items():self.assertEqual(P.digest(n),P._STATIC['nodes'][k]['ast'])
  self.assertEqual(json.loads(json.dumps(P._STATIC)),P._STATIC)
 def test_both_sequence_and_view_and_emitter_snapshot(self):
  l=self.lowerer('integer');field=P.OWNER+'::numCollectedCharges';binding={'type':'i64','cpp':'s.count'}
  l.used_fields={field:binding};l.session.scalar_binding=lambda leaf,key:binding
  seq=T.Value('i64','field',data=field)
  projected,view=P.integer_iteration(l,self.selected['integer'],P.PATHS['integer'][1],seq)
  self.assertIs(projected.children[0],seq);self.assertTrue(view['source_i64_sequence']);self.assertIn('std::uint32_t',projected.data['binding']['cpp'])
  cfg=copy.deepcopy(self.main);cfg['fields'][field]=binding
  body={'op':'for_view','sequence':projected,'name':'i','body':[],'view':view,'reuse_local':False}
  code='\n'.join(T.CppEmitter(cfg).statements([body],''));self.assertIn('static_cast<std::uint32_t>',code);self.assertIn('for (I64 ',code)
  for bad in('f64','bool','null'):
   with self.subTest(bad=bad):
    with self.assertRaises(T.Unsupported):P.integer_iteration(l,self.selected['integer'],P.PATHS['integer'][1],T.Value(bad,'field',data=field))
 def test_exact_while_and_only_three_inert_statements(self):
  l=self.lowerer('while');self.assertEqual(P.authorize_while(l,self.selected['while'],P.PATHS['while'][1]),{'exact_test_port':True})
  for tag in('inert_if','null_cooldown','null_shop'):
   l=self.lowerer(tag);self.assertTrue(P.skip_statement(l,self.selected[tag],P.PATHS[tag][1]))
   with self.assertRaises(T.Unsupported):P.skip_statement(l,copy.deepcopy(self.selected[tag]),P.PATHS[tag][1])
  prepare=next(f for f in self.decl.funcs if f.name=='onPrepare')
  self.assertFalse(P.skip_statement(self.lowerer('inventory_seq'),prepare.body[0],'$.body[0]')) # real setState remains
  body=next(f for f in self.decl.funcs if f.name=='advanceItem').body[0].body
  self.assertFalse(any(type(n).__name__ in('BreakStmt','ContinueStmt')for n,_,_ in F.walk(body)))
 def test_off_missing_foreign_clone_shadow_and_path(self):
  for tag in P.PATHS:
   node=self.selected[tag];l=self.lowerer(tag);P._scope(l,node,P.PATHS[tag][1],tag)
   for changed in({'owner':P.ITEM},{'leaf':P.ITEM},{'current_method':'foreign'},{'locals':{'itemsToAdvance':'item_array'}}):
    with self.subTest(tag=tag,changed=changed):
     with self.assertRaises(T.Unsupported):P._scope(self.lowerer(tag,**changed),node,P.PATHS[tag][1],tag)
   with self.assertRaises(T.Unsupported):P._scope(l,copy.deepcopy(node),P.PATHS[tag][1],tag)
   with self.assertRaises(T.Unsupported):P._scope(l,node,'$foreign',tag)
   for mode in('off','missing'):
    l=self.lowerer(tag)
    if mode=='off':l.contract[P.POLICY]['enabled']=False
    else:l.contract.pop(P.POLICY)
    with self.assertRaises(T.Unsupported):P._scope(l,node,P.PATHS[tag][1],tag)
 def test_private_inventory_and_both_preanalysis_path_contract(self):
  l=self.lowerer('inventory_seq');node=self.selected['inventory_seq'];field=P.CORE+'::inventory'
  self.assertEqual(P.preanalysis_sequence_path(l,node),'$.body[7].seq');self.assertIsNone(P.preanalysis_sequence_path(l,copy.deepcopy(node)))
  l.used_fields={field:copy.deepcopy(P._STATIC['inventory_field'])};l.expr=lambda n,p:T.Value('inventory','field',data=field)
  calls=[];l.session.require_host_dependencies=lambda *a:calls.append(a);l.session.host_calls=set();l.require_phase=lambda *a:None
  result=P.lower(l,node,'$.body[7].seq');self.assertEqual(result.type,'item_view');self.assertEqual(result.data['binding'],P.BINDING);self.assertEqual(len(calls),1)
  l.used_fields[field]={'type':'inventory','cpp':'h.fake'}
  with self.assertRaises(T.Unsupported):P.lower(l,node,'$.body[7].seq')
 def test_Host_alias_param_entryorder_and_forward_scope_guards(self):
  for section in P.SECTIONS:
   for method in('advanceItem','onStateChanged','_readyInit','trigger','advanceCooldownSeconds','getAffectedItems'):
    c=copy.deepcopy(self.main);c.setdefault(section,{})['foreign::'+method]={'args':[],'result':'void','cpp':'h.fake()'}
    with self.subTest(section=section,method=method):
     with self.assertRaises(T.Unsupported):P.guard_contract(c)
  for key in P._STATIC['protocol']:
   c=copy.deepcopy(self.main);c[key]={}
   with self.subTest(protocol=key):
    with self.assertRaises(T.Unsupported):P.guard_contract(c)
  c=copy.deepcopy(self.main);c['entry_points']=dict(reversed(list(c['entry_points'].items())))
  with self.assertRaises(T.Unsupported):P.guard_contract(c)
  c=copy.deepcopy(self.main);c['runtime_table_dependencies']['item::advanceCooldownSeconds']={'entries':['trigger']}
  with self.assertRaises(T.Unsupported):P.guard_contract(c)
  compiler=types.SimpleNamespace(program=self.fixture,contract={})
  self.assertFalse(P.authorize_runtime_forward(compiler,P.ITEM,'item::advanceCooldownSeconds',{}))
  with self.assertRaises(T.Unsupported):P.authorize_runtime_forward(compiler,P.OWNER,'item::advanceCooldownSeconds',{})

class TeslaExistingProgramTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=globals().get('_PROGRAM')
  if cls.p is None:raise unittest.SkipTest('Root existing Program pending;never F.load here')
  cls.main=globals().get('_MAIN')or json.loads((G/'host_contract.json').read_bytes())
  cls.fragment=globals().get('_FRAGMENT')or P.make_fragment(cls.p,cls.main)
  cls.cfg=copy.deepcopy(cls.main);cls.cfg[P.POLICY]=cls.fragment[P.POLICY];cls.n=P.validate(cls.p,cls.cfg)
 def test_factory_true_JSON_roundtrip_and_complete_nodes(self):
  self.assertEqual(json.loads(json.dumps(self.fragment)),self.fragment);self.assertEqual(set(self.n),set(P.PATHS));self.assertFalse(self.fragment['native_passed'])
 def test_source_bytes_AST_tree_and_field_drift(self):
  p=copy.copy(self.p);p.sources=dict(p.sources);p.sources[P.OWNER]+='\n# changed\n'
  with self.assertRaises(T.Unsupported):P.nodes(p)
  p=copy.copy(self.p);p.classes=dict(p.classes);p.classes[P.OWNER]=copy.deepcopy(p.classes[P.OWNER]);p.classes[P.OWNER].decl.vars[0].type_ann=None
  with self.assertRaises(T.Unsupported):P.nodes(p)
  p=copy.copy(self.p);p.by_tree={k:dict(v)for k,v in p.by_tree.items()};p.by_tree['gd_core_items']['CoreRng']=P.OWNER
  with self.assertRaises(T.Unsupported):P.nodes(p)
if __name__=='__main__':unittest.main()
