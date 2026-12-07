"""Only text/IR checks run without Program. Inject Root's existing _PROGRAM.
No Program/F.load,Compiler,target,Native or fake whole leaf is started here.
"""
import copy,json,types,unittest
from pathlib import Path
import frontend as F
import typed_pass as T
import rainbow_source_policy as P
G=Path(P.__file__).parent
class RainbowTextTests(unittest.TestCase):
 def test_current_Main_normalized_and_existing_actual_functions(self):
  main=json.loads((G/'host_contract.json').read_bytes())
  P.guard_contract(main);P.guard_contract(T.normalize_contract(main));P.check_static()
  self.assertEqual(P._STATIC['fanout']['payload'],['i64','event'])
  self.assertEqual(P._STATIC['fanout']['ordered_types'],list(range(101,108)))
 def test_exact_three_controls_and_separate_tuple_paths(self):
  self.assertEqual(P.PATHS['inventory_seq'],'$.body[1].seq')
  for tag in('inner_break','outer_continue','outer_break'):
   row=P._STATIC['nodes'][tag]
   self.assertEqual(P.lower_path('$.body'+row['walk_path'][1:]),row['path'])
   self.assertNotEqual(row['walk_path'],row['path'])
  self.assertIn('inner_for',P.PATHS);self.assertIn('outer_for',P.PATHS)
  self.assertNotIn('source_i64_loop_depth',Path(P.__file__).read_text(encoding='utf8'))
 def test_original_business_arrays_and_nonpositive_limit_unchanged(self):
  text=(F.NATIVE/P.OWNER).read_text(encoding='utf8')
  for phrase in('var allPotions = []','var potionsToTrigger = []','potionsToTrigger.push_back(potion)',
   'if potionsToTrigger.size() == numPotions:','potion.isA(triggeredPotion.descriptor)',
   'potion.triggerPotion(event)','amount < 0 and event.getParam("used", false)',
   'activate(null, false, false, null, false)'):
   self.assertIn(phrase,text)
  self.assertNotIn('numPotions <=',text)
  self.assertLess(text.index('ctx.rng.shuffleEngine'),text.index('var potionsToTrigger'))
  self.assertLess(text.index('if potionsToTrigger.size()'),text.index('potion.triggerPotion(event)'))
 def test_private_inventory_IR_no_new_Array_or_common_API(self):
  cfg=json.loads((G/'host_contract.json').read_bytes())
  field=P.CORE+'::inventory'
  value=T.Value('item_view','call',[T.Value('inventory','field',data=field)],
   {'key':'projection::rainbow_inventory_iteration','receiver':True,'binding':P.BINDING})
  lines,result=T.CppEmitter(cfg).expr(value,'');text='\n'.join(lines)
  self.assertIn('rule_inventory_iteration_items',text);self.assertIsNotNone(result)
  self.assertNotIn('rule_array',text);self.assertNotIn('rule_inventory_items(',text)
  import inventory_iteration_policy as I
  self.assertEqual(P.digest(I.TARGETS),P._STATIC['old_inventory_targets_sha256'])
  self.assertFalse(any(r['source']==P.OWNER for r in I.TARGETS))
 def test_Host_alias_ownfield_and_protocol_rejections(self):
  main=json.loads((G/'host_contract.json').read_bytes())
  for section in P.SECTIONS:
   for method in('onTriggerPotion','activate','getItems','isA'):
    c=copy.deepcopy(main);c.setdefault(section,{})['foreign::'+method]={'args':[],'result':'void','cpp':'h.skip()'}
    with self.subTest(section=section,method=method):
     with self.assertRaises(T.Unsupported):P.guard_contract(c)
  for method in('onTriggerPotion','onPrepare','onBuffsChanged'):
   c=copy.deepcopy(main);c['entry_points']['MethodShadow.Probe']={'method':method,'args':[],'result':'void'}
   with self.assertRaises(T.Unsupported):P.guard_contract(c)
  for field in P.FIELDS:
   c=copy.deepcopy(main);c['fields'][P.OWNER+'::'+field]={'type':'i64','cpp':'h.fake'}
   with self.assertRaises(T.Unsupported):P.guard_contract(c)
  for key,section in[('item::descriptor','attributes'),('item::isA','calls'),('gd_core/CoreItem.gd::giveMaxStaminaTemporary','calls')]:
   c=copy.deepcopy(main);c[section][key]={'args':[],'result':'i64','cpp':'h.fake()'}
   with self.assertRaises(T.Unsupported):P.guard_contract(c)
  c=copy.deepcopy(main);c['event_used_param']['cpp']='h.fake({recv})'
  with self.assertRaises(T.Unsupported):P.guard_contract(c)
 def test_preanalysis_is_original_node_recovery_not_diagnostic_authority(self):
  l=types.SimpleNamespace(owner=P.ITEM,leaf=P.ITEM,current_method=P.METHOD,program=None)
  self.assertIsNone(P.preanalysis_sequence_path(l,object()))
  self.assertEqual(P.BINDING['result'],'item_view');self.assertEqual(P.BINDING['args'],[])
  self.assertEqual(P._STATIC['producer_inventory_sha256'],'76e73f347e939ccb92942828be4c7b138a35debe41751e822d8d5a5bdd62d230')
  text=Path(P.__file__).read_text(encoding='utf8')
  self.assertIn('BOTH infer_nullable_locals AND infer_array_locals',text)
 def test_actual_parameter_templates_failclosed(self):
  main=json.loads((G/'host_contract.json').read_bytes())
  for key in('param_named','param_pos','param_modified','mutable_param_layout_authenticated'):
   c=copy.deepcopy(main);c[key]=False if key=='mutable_param_layout_authenticated'else'F64{0}'
   with self.subTest(key=key):
    with self.assertRaises(T.Unsupported):P.guard_contract(c)
  c=copy.deepcopy(main);c['param_keys']={'potions':'buffst'}
  with self.assertRaises(T.Unsupported):P.guard_contract(c)
 def test_only_existing_default_I64_stamina_and_static_effective_inventory(self):
  rows=next(v for s,k,v in P._STATIC['rows']if s=='calls'and k==P.CORE+'::giveMaxStaminaTemporary')
  new=[r for r in rows if r['args'][0]=='i64']
  self.assertEqual(len(new),1);self.assertEqual(new[0]['args'],['i64'])
  self.assertEqual(new[0]['cpp'],'h.rule_give_max_stamina_temporary({self}, {arg0}, no_event, true)')
  self.assertIn('getBuffs',P._STATIC['method_inventory']['gd_core/CoreConst.gd'])
  self.assertIn('_f32eng',P._STATIC['method_inventory']['gd_core/CoreCharacter.gd'])
  self.assertIn('rollPercent',P._STATIC['method_inventory']['gd_core/CoreRng.gd::BalancedRng'])

class RainbowExistingProgramTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=globals().get('_PROGRAM')
  if cls.p is None:raise unittest.SkipTest('Root existing Program factory pending;no new Program created')
  cls.main=globals().get('_MAIN')or json.loads((G/'host_contract.json').read_bytes())
  cls.fragment=globals().get('_FRAGMENT')or P.make_fragment(cls.p,cls.main)
  cls.cfg=copy.deepcopy(cls.main);cls.cfg[P.POLICY]=cls.fragment[P.POLICY]
  cls.n=P.validate(cls.p,cls.cfg)
 def lowerer(self,**changes):
  session=types.SimpleNamespace(_rainbow_nodes=self.n,host_calls=set(),require_host_dependencies=lambda *a:None)
  data=dict(owner=P.OWNER,leaf=P.OWNER,current_method=P.METHOD,locals={'event':'event'},fields={},program=self.p,
   contract=self.cfg,session=session,used_fields={},require_phase=lambda *a:None)
  data.update(changes);return types.SimpleNamespace(**data)
 def test_factory_roundtrip_and_complete_source_nodes(self):
  self.assertEqual(json.loads(json.dumps(self.fragment)),self.fragment)
  self.assertEqual(set(self.n['nodes']),set(P.PATHS))
  self.assertEqual(self.cfg[P.POLICY],P.make_policy(self.p,self.cfg))
 def test_inventory_preanalysis_both_paths_and_receiver_original(self):
  seq=self.n['nodes']['inventory_seq'];l=self.lowerer()
  self.assertEqual(P.preanalysis_sequence_path(l,seq),P.PATHS['inventory_seq'])
  self.assertIsNone(P.preanalysis_sequence_path(l,copy.deepcopy(seq)))
  field=P.CORE+'::inventory'
  l.expr=lambda node,path:T.Value('inventory','field',data=field)
  l.used_fields[field]=copy.deepcopy(P._STATIC['inventory_field'])
  result=P.lower(l,seq,P.preanalysis_sequence_path(l,seq))
  self.assertEqual(result.type,'item_view');self.assertEqual(result.data['binding'],P.BINDING)
  for diagnostic in('$array.sequence','$nullable.sequence'):
   with self.assertRaises(T.Unsupported):P.lower(l,seq,diagnostic)
  with self.assertRaises(T.Unsupported):P.lower(l,copy.deepcopy(seq),P.PATHS['inventory_seq'])
 def test_nested_scope_nearest_loop_controls_and_finally(self):
  l=self.lowerer();n=self.n['nodes'];outer=T.Value('item_array','local',data='allPotions');inner=T.Value('item_array','local',data='potionsToTrigger')
  with self.assertRaises(T.Unsupported):P.authorize_control(l,n['outer_break'],P.PATHS['outer_break'])
  with P.loop_scope(l,n['outer_for'],P.PATHS['outer_for'],outer):
   self.assertTrue(P.authorize_control(l,n['outer_continue'],P.PATHS['outer_continue']))
   with P.loop_scope(l,n['inner_for'],P.PATHS['inner_for'],inner):
    self.assertTrue(P.authorize_control(l,n['inner_break'],P.PATHS['inner_break']))
    with self.assertRaises(T.Unsupported):P.authorize_control(l,n['outer_break'],P.PATHS['outer_break'])
   self.assertTrue(P.authorize_control(l,n['outer_break'],P.PATHS['outer_break']))
   with self.assertRaises(T.Unsupported):P.authorize_control(l,n['inner_break'],P.PATHS['inner_break'])
   with self.assertRaises(T.Unsupported):P.authorize_control(l,copy.deepcopy(n['outer_break']),P.PATHS['outer_break'])
  self.assertEqual(l._rainbow_for_stack,());self.assertFalse(hasattr(l,'source_i64_loop_depth'))
  with self.assertRaises(RuntimeError):
   with P.loop_scope(l,n['outer_for'],P.PATHS['outer_for'],outer):raise RuntimeError('scope unwind')
  self.assertEqual(l._rainbow_for_stack,())
 def test_off_missing_foreign_shadow_and_wrong_path_failclosed(self):
  node=self.n['nodes']['inventory_seq'];path=P.PATHS['inventory_seq']
  for mode in('off','missing'):
   c=copy.deepcopy(self.cfg)
   if mode=='off':c[P.POLICY]['enabled']=False
   else:c.pop(P.POLICY)
   with self.assertRaises(T.Unsupported):P._scope(self.lowerer(contract=c),node,path,'inventory_seq')
  for change in({'owner':P.ITEM},{'leaf':P.ITEM},{'current_method':'MethodShadow.Probe'},{'locals':{'inventory':'inventory'}},{'fields':{'CoreConst':object()}}):
   with self.assertRaises(T.Unsupported):P._scope(self.lowerer(**change),node,path,'inventory_seq')
  with self.assertRaises(T.Unsupported):P._scope(self.lowerer(),node,'$[1].seq','inventory_seq')
  foreign=self.lowerer(owner=P.ITEM)
  with self.assertRaises(T.Unsupported):P.lower(foreign,node,path)
 def test_tree_class_clone_and_manual_callback_producer_failclosed(self):
  p=copy.copy(self.p);p.by_tree={k:dict(v)for k,v in p.by_tree.items()};p.by_tree['gd_core_items']['CoreConst']=P.OWNER
  with self.assertRaises(T.Unsupported):P.nodes(p)
  p=copy.copy(self.p);p.classes=dict(p.classes);p.classes[P.OWNER]=copy.deepcopy(p.classes[P.OWNER]);p.classes[P.OWNER].decl.funcs[0].name='foreign'
  with self.assertRaises(T.Unsupported):P.nodes(p)
  p=copy.copy(self.p);p.sources=dict(p.sources);p.sources[P.OWNER]+='\n# drift\n'
  with self.assertRaises(T.Unsupported):P.nodes(p)
  foreign='gd_core_items/AcornCollar.gd';p=copy.copy(self.p);p.classes=dict(p.classes);p.classes[foreign]=copy.deepcopy(p.classes[foreign])
  source='extends Reference\nfunc _rainbow_bad_direct():\n\tonBuffsChanged(1, null)\n'
  decl=p.parser.Parser(p.parser.lex_gdscript(source,foreign),foreign).parse_class();p.classes[foreign].decl.funcs.append(decl.funcs[0])
  with self.assertRaises(T.Unsupported):P.producers(p)
if __name__=='__main__':unittest.main()
