"""Cupcake text/IR tests. Existing Program injection is an explicit later step."""
import copy,json,types,unittest
from pathlib import Path
import frontend as F
import typed_pass as T
import cupcake_source_policy as P
G=Path(P.__file__).parent

class CupcakeTextTests(unittest.TestCase):
 def test_Main_and_frozen_actual_functions(self):
  P.guard_contract(json.loads((G/'host_contract.json').read_bytes()));P.check_static()
  self.assertEqual(P._STATIC['most_enum']['result'],'i64_array')
  self.assertIn('rule_get_most_stacks_enum',P._STATIC['most_enum']['cpp'])
 def test_independent_compiler_paths_and_static_inventory(self):
  self.assertEqual(P.PATHS['shuffle'],'$.body[0].branches[0].body[2].expr')
  self.assertEqual(P.PATHS['for'],'$.body[0].branches[0].body[3]')
  self.assertEqual(P.PATHS['break'],'$.body[0].branches[0].body[3].body[4].branches[0].body[0]')
  self.assertEqual(P.lower_path('$.body[0].branches[0][1][3].body[4].branches[0][1][0]'),P.PATHS['break'])
  self.assertEqual(P.lower_path('$.body[0].branches[0][0].expr'),'$.body[0].branches[0].condition.expr')
  self.assertIn('getBuffs',P._STATIC['method_inventory'][P.CONST])
  self.assertIn('_f32eng',P._STATIC['method_inventory']['gd_core/CoreCharacter.gd'])
 def test_source_algorithm_not_replaced_or_clamped(self):
  source=(F.NATIVE/P.OWNER).read_text(encoding='utf8')
  for text in ('var buffsLeft = buffRemoval','min(cur, buffsLeft)','buffsLeft -= buffsRemoved','if buffsLeft == 0:',
               'getMostStacks(opponent(), CoreConst.getBuffs())','ctx.util.pickRandomElement(oppoMostBuffs)'):
   self.assertIn(text,source)
  atom=(G/'cupcake_source_atoms.inc').read_text(encoding='utf8')
  self.assertIn('s.rng.math.randi()%(i+1)',atom);self.assertIn('values.node->slots',atom)
  self.assertNotIn('buffRemoval',atom);self.assertNotIn('getMostStacks',atom)
  self.assertIn('rule_random_null_stack',atom);self.assertIn('amount,no_event',atom)
  self.assertNotIn('source_i64_loop_depth',Path(P.__file__).read_text(encoding='utf8'))
 def test_shuffle_IR_arguments_before_receiver_no_value_copy(self):
  cfg=json.loads((G/'host_contract.json').read_bytes())
  recv=T.Value('core_rng','call',[],{'key':'test_rng','receiver':False,'binding':{'result':'core_rng','cpp':'h.review_rng()'}})
  arr=T.Value('i64_array','local',data='ownMostBuffs')
  v=T.Value('void','call',[recv,arr],{'key':'projection::cupcake_shuffle','receiver':True,
      'binding':{'result':'void','cpp':'h.rule_cupcake_shuffle({recv}, {arg0})'},'args_before_receiver':True})
  lines,_=T.CppEmitter(cfg).expr(v,'');code='\n'.join(lines)
  self.assertLess(code.index('v_ownMostBuffs'),code.index('review_rng()'))
  self.assertIn('rule_cupcake_shuffle',code);self.assertNotIn('duplicate',code)
 def test_alias_descriptor_static_and_ownfield_negatives(self):
  main=json.loads((G/'host_contract.json').read_bytes())
  for section,key in [('calls',P.CORE+'::getMostStacks'),('calls','character::getStacks'),
    ('calls','builtin::min'),('calls','damage_result::hasHit'),('attributes','context::rng'),
    ('attributes','context::util'),('static_calls','CoreConst.getBuffs')]:
   cfg=copy.deepcopy(main);old=cfg[section][key];row=copy.deepcopy(old[0]if isinstance(old,list)else old);row['cpp']='h.fake()';cfg[section][key]=row
   with self.subTest(section=section,key=key):
    with self.assertRaises(T.Unsupported):P.guard_contract(cfg)
  for section in P.SECTIONS:
   for form in ('foreign','owner','source_method','item','bare'):
    cfg=copy.deepcopy(main);key='foreign';row={'args':[],'result':'void','cpp':'h.skip()'}
    if form=='foreign':key='foreign::getMostStacks'
    elif form=='owner':row.update(owner=P.CORE,method='getMostStacks')
    elif form=='source_method':row['source_method']=P.CORE+'::getMostStacks'
    elif form=='item':key='item::getMostStacks'
    else:key='getMostStacks'
    cfg.setdefault(section,{})[key]=row
    with self.assertRaises(T.Unsupported):P.guard_contract(cfg)
  for field in P.FIELDS:
   cfg=copy.deepcopy(main);cfg['fields'][P.OWNER+'::'+field]={'type':'i64','cpp':'h.fake'}
   with self.assertRaises(T.Unsupported):P.guard_contract(cfg)
  cfg=copy.deepcopy(main);cfg['entry_points']['foreign']={'method':P.METHOD,'args':['damage_result'],'result':'void'}
  with self.assertRaises(T.Unsupported):P.guard_contract(cfg)
 def test_choice_give_IR_original_Character_pick_amount_order(self):
  cfg=json.loads((G/'host_contract.json').read_bytes())
  vals=[T.Value(typ,'call',[],{'key':key,'receiver':False,'binding':{'result':typ,'cpp':'h.'+key+'()'}})
    for typ,key in [('character','review_character'),('i64_choice','review_choice'),('i64','review_gain')]]
  v=T.Value('event','call',vals,{'key':'projection::cupcake_give_choice','receiver':False,
    'binding':{'result':'event','cpp':'h.rule_cupcake_give_choice({self}, {arg0}, {arg1}, {arg2})'}})
  lines,_=T.CppEmitter(cfg).expr(v,'');s='\n'.join(lines)
  self.assertLess(s.index('review_character()'),s.index('review_choice()'));self.assertLess(s.index('review_choice()'),s.index('review_gain()'))

class CupcakeExistingProgramTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=globals().get('_PROGRAM')
  if cls.p is None:raise unittest.SkipTest('Root existing Program factory pending;no new Program')
  cls.main=globals().get('_MAIN')or json.loads((G/'host_contract.json').read_bytes())
  cls.fragment=globals().get('_FRAGMENT')or P.make_fragment(cls.p,cls.main)
  cls.cfg=copy.deepcopy(cls.main);cls.cfg[P.POLICY]=cls.fragment[P.POLICY];cls.n=P.validate(cls.p,cls.cfg)
 def lowerer(self,**changes):
  d=dict(owner=P.OWNER,leaf=P.OWNER,current_method=P.METHOD,program=self.p,contract=self.cfg,fields={},
   locals={'damageRes':'damage_result','ownMostBuffs':'i64_array','buffType':'i64'},session=types.SimpleNamespace(_cupcake_source_nodes=self.n))
  d.update(changes);return types.SimpleNamespace(**d)
 def test_roundtrip_five_original_nodes_and_ready(self):
  self.assertEqual(json.loads(json.dumps(self.fragment)),self.fragment)
  self.assertEqual(set(self.n['selected']),{'shuffle','for','loss','break','give'})
  self.assertEqual(self.cfg[P.POLICY],P.make_policy(self.p,self.cfg))
 def test_exact_array_scope_break_and_finally_no_permission_leak(self):
  l=self.lowerer();loop=self.n['selected']['for']['node'];br=self.n['selected']['break']['node']
  with self.assertRaises(T.Unsupported):P.authorize_control(l,br,P.PATHS['break'])
  with P.loop_scope(l,loop,P.PATHS['for'],T.Value('i64_array','local',data='ownMostBuffs')):
   self.assertTrue(P.authorize_control(l,br,P.PATHS['break']))
   with self.assertRaises(T.Unsupported):P.authorize_control(l,copy.deepcopy(br),P.PATHS['break'])
   with self.assertRaises(T.Unsupported):P.authorize_control(l,br,'$[0].branches[0][1]')
  self.assertIsNone(l._cupcake_active_for)
  self.assertFalse(hasattr(l,'source_i64_loop_depth'))
 def test_off_missing_tree_clone_and_foreign_cases(self):
  for mode in('off','missing'):
   cfg=copy.deepcopy(self.cfg)
   if mode=='off':cfg[P.POLICY]['enabled']=False
   else:cfg.pop(P.POLICY)
   with self.assertRaises(T.Unsupported):P._scope(self.lowerer(contract=cfg),self.n['selected']['shuffle']['node'],P.PATHS['shuffle'],'shuffle')
  for key,value in [('owner',P.WEAPON),('leaf',P.WEAPON),('current_method','onPrepare')]:
   with self.assertRaises(T.Unsupported):P._scope(self.lowerer(**{key:value}),self.n['selected']['shuffle']['node'],P.PATHS['shuffle'],'shuffle')
  p=copy.copy(self.p);p.by_tree={k:dict(v)for k,v in p.by_tree.items()};p.by_tree['gd_core_items']['CoreConst']=P.OWNER
  with self.assertRaises(T.Unsupported):P.nodes(p)

if __name__=='__main__':unittest.main()
