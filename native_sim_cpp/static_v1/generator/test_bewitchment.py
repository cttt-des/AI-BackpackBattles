"""Inject Root's coordinated _PROGRAM; this suite never calls F.load_program."""
import copy,json,sys,unittest
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import bewitchment_policy as P

class BewitchmentTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.program=globals().get('_PROGRAM')
  if cls.program is None:raise RuntimeError('Inject Root-coordinated existing _PROGRAM;no new F.load')
  cls.main=json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
  cls.fragment=globals().get('_FRAGMENT')or P.make_fragment(cls.program,cls.main)
 def cfg(self):
  result=copy.deepcopy(self.main);result[P.POLICY]=copy.deepcopy(self.fragment[P.POLICY]);return result
 def lowerer(self,which,config=None):
  selected=P.nodes(self.program);row=selected[which];trace=[]
  fields={P.OWNER+'::'+name:{'type':P.COUNT if name=='typesDict'else'i64',
   'storage':'rule','state':'actual_Bewitchment','member':name,'cpp':'actual_'+name}for name in P.OWN_FIELDS}
  l=SimpleNamespace(owner=P.OWNER,leaf=P.OWNER,current_method=row['method'],program=self.program,
   contract=self.cfg()if config is None else config,locals={'leastStacks':P.PICKS,'debuffType':'i64_choice','event':'event'},
   used_fields=copy.deepcopy(fields),session=SimpleNamespace(automatic_scalar_state=True,
     scalar_binding=lambda leaf,key:fields[key],host_calls=set(),require_host_dependencies=lambda *a:None),require_phase=lambda *a:None)
  def expr(node,path):
   trace.append(node);name=F.symbol_path(node)
   if type(node).__name__=='IndexExpr':return P.lower(l,node,path)
   if name in P.OWN_FIELDS:
    key=P.OWNER+'::'+name;return T.Value(fields[key]['type'],'field',data=key)
   if name in l.locals:return T.Value(l.locals[name],'local',data=name)
   if name and name.startswith('CoreConst.EventType.'):
    return T.Value('i64','constant',data={'Poison':108,'Blind':109,'Cold':110}[name.rsplit('.',1)[-1]])
   call=F.symbol_path(node.callee)if type(node).__name__=='CallExpr'else None
   typ={'getAffectedItems':'item_array','opponent':'character','CoreConst.getDebuffs':'i64_enum_view','getChance':'f64'}.get(call)
   if typ:return T.Value(typ,'call',data={'key':call})
   raise AssertionError((name,call,path))
  l.expr=expr;return l,row,trace
 def test_real_roundtrip_private_field_and_node_inventory(self):
  c=json.loads(json.dumps(self.cfg()));P.validate(self.program,c)
  self.assertEqual(P.make_policy(self.program,c),self.fragment[P.POLICY])
  self.assertEqual(P.field_candidate(self.program,c,P.FIELD)['inferred_type'],P.COUNT)
  self.assertIsNone(P.field_candidate(self.program,c,P.OWNER+'::manaNeeded'))
  self.assertEqual(len([k for k in P.nodes(self.program)if k.startswith('roll')]),3)
  self.assertEqual(P.VIEW['element'],'i64_choice')
  self.assertNotIn(P.FIELD,c['fields']);self.assertNotIn(P.COUNT,c['views'])
 def test_actual_parent_ready_bindings_cannot_be_bypassed(self):
  for(section,key),row in P.PARENT_READY.items():
   c=self.cfg();c[section][key]=dict(row,cpp='h.skip()')
   with self.assertRaises(T.Unsupported):P.guard_contract(c)
   c=self.cfg();c[section].pop(key)
   with self.assertRaises(T.Unsupported):P.guard_contract(c)
  for section in ('calls','literal_methods','literal_calls','static_calls','entries','helper_signatures','entry_points'):
   for owner in (P.ITEM,P.CORE):
    c=self.cfg();c.setdefault(section,{})['item::_readyInit']={'source_method':owner+'::_readyInit','args':[],'result':'void','cpp':'h.skip_source_ready({recv})'}
    with self.subTest(section=section,owner=owner),self.assertRaises(T.Unsupported):P.guard_contract(c)
 def test_three_condition_paths_match_normal_compiler_not_tuple_AST_paths(self):
  for i in range(3):
   l,row,_=self.lowerer('roll'+str(i))
   expected='$.body[0].branches[0].body['+str(i+2)+'].branches[0].condition'
   self.assertEqual(row['lower_path'],expected)
   self.assertNotEqual(row['path'],expected)
   with self.assertRaises(T.Unsupported):P.lower(l,row['node'],expected.replace('.condition','[0]'))
   self.assertEqual(P.lower(l,row['node'],expected).type,'bool')

 def test_original_producer_selector_and_outer_chance_evaluation(self):
  l,row,trace=self.lowerer('count_prepare');v=P.lower(l,row['node'],row['lower_path'])
  self.assertEqual((v.type,[x.type for x in v.children]),(P.COUNT,['item_array']))
  l,row,trace=self.lowerer('least');n=row['node'];v=P.lower(l,n,row['lower_path'])
  self.assertEqual(trace,n.args);self.assertEqual([x.type for x in v.children],['i64','character','i64_enum_view'])
  for i in range(3):
   l,row,trace=self.lowerer('roll'+str(i));n=row['node'];v=P.lower(l,n,row['lower_path'])
   self.assertEqual(trace,[n.args[0].left,n.args[0].right.recv])
   self.assertEqual([x.type for x in v.children],['f64',P.COUNT])
   self.assertIn('rule_bewitchment_roll<'+str(i)+'>',v.data['binding']['cpp'])
 def test_copyadd_rebinds_original_local_not_anf_reference(self):
  for i in range(3):
   l,row,trace=self.lowerer('add'+str(i));n=row['node']
   stmt=next(parent for child,_,parent in F.walk(self.program.method(P.OWNER,'doCooldownEffect')[1])if child is n)
   result=P.lower_statement(l,stmt,row['lower_path'].removesuffix('.expr'))
   self.assertEqual(trace,n.args);self.assertEqual(result[0]['op'],'assign')
   self.assertEqual((result[0]['target'].type,result[0]['target'].data),(P.PICKS,'leastStacks'))
   self.assertEqual(result[0]['value'].type,P.PICKS)
 def test_original_foreach_key_lookup_give_parent_and_open_signals(self):
  l,row,trace=self.lowerer('give');n=row['node'];v=P.lower(l,n,row['lower_path'])
  self.assertIs(trace[0],n.args[0]);self.assertIs(trace[1],n.args[1]);self.assertIs(trace[2],n.args[2]);self.assertIs(trace[-1],n.args[3])
  self.assertEqual([x.type for x in v.children],['character','i64_choice','i64','event'])
  self.assertEqual(len(v.data['binding']['emits_signals']),11)
  self.assertNotIn('ready_effect',v.data['binding'])
 def test_off_missing_cloned_foreign_shadow_and_canonical_field_negative(self):
  for which in ('count_prepare','least','roll0','give'):
   for mode in ('off','missing','clone','owner','leaf','path','shadow'):
    l,row,_=self.lowerer(which);node=row['node'];path=row['lower_path']
    if mode=='off':l.contract[P.POLICY]['enabled']=False
    elif mode=='missing':l.contract.pop(P.POLICY)
    elif mode=='clone':node=copy.deepcopy(node)
    elif mode=='owner':l.owner=P.CORE
    elif mode=='leaf':l.leaf=P.ITEM
    elif mode=='path':path='$.foreign'
    else:l.locals['typesDict']='item_array'
    with self.subTest(which=which,mode=mode),self.assertRaises(T.Unsupported):P.lower(l,node,path)
  l,row,_=self.lowerer('roll0');l.used_fields[P.FIELD]['cpp']='h.fake_counts()'
  with self.assertRaises(T.Unsupported):P.lower(l,row['node'],row['lower_path'])
 def test_Host_alias_description_entry_table_and_field_replacement_reject(self):
  for section in ('calls','literal_methods','static_calls','helper_signatures','entry_points'):
   bad=self.cfg();bad.setdefault(section,{})['foreign']={'args':[],'result':P.COUNT,'cpp':'h.rule_bewitchment_counts(0,{})'}
   with self.subTest(section=section),self.assertRaises(T.Unsupported):P.make_policy(self.program,bad)
  for name in P.OWN_FIELDS:
   bad=self.cfg();bad['fields'][P.OWNER+'::'+name]={'type':'i64','cpp':'h.fake()'}
   with self.subTest(field=name),self.assertRaises(T.Unsupported):P.make_policy(self.program,bad)
  for change in ('ui_entry','required','canonical','view','typed_hint'):
   bad=self.cfg()
   if change=='ui_entry':bad['entry_points']['foreign_ui']={'method':'getDescription','args':[],'result':'string'}
   elif change=='required':bad.setdefault('required_entries',[]).append('getDescription')
   elif change=='canonical':bad['calls'][P.CORE+'::rollChance'][0]['cpp']='h.fake()'
   elif change=='view':bad['views'][P.PICKS]={**P.VIEW,'element':'i64'}
   else:bad.setdefault('typed_dicts',{}).setdefault('fields',{})[P.FIELD]={'family':'float_dict'}
   with self.subTest(change=change),self.assertRaises(T.Unsupported):P.make_policy(self.program,bad)
 def test_Source_bytes_AST_MRO_enum_and_private_local_escape_reject(self):
  for mode in ('bytes','ast','mro','enum'):
   p=copy.copy(self.program)
   if mode=='bytes':p.sources=dict(p.sources);p.sources[P.OWNER]+='\n'
   elif mode in ('ast','mro'):
    p.classes=dict(p.classes);info=copy.deepcopy(p.classes[P.OWNER]);p.classes[P.OWNER]=info
    if mode=='mro':info.base=P.CORE
    else:next(f for f in info.decl.funcs if f.name=='doCooldownEffect').body.append(copy.deepcopy(next(f for f in info.decl.funcs if f.name=='doCooldownEffect').body[0]))
   else:p.by_name=dict(p.by_name);p.by_name['CoreConst']=P.OWNER
   with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.make_policy(p,self.cfg())
 def test_unrelated_fragment_name_does_not_intercept(self):
  l,_,_=self.lowerer('roll0')
  node=SimpleNamespace() # no structural private Source field or call.
  self.assertIsNone(P.lower(l,node,'$.ordinary'))
  # Existing old shared selector remains an application wrapper;new atom only
  # snapshots and never invokes rule_give_least_buffs/default-self behavior.
  atoms=Path(__file__).with_name('bewitchment_atoms.inc').read_text()
  self.assertNotIn('rule_give_least_buffs',atoms)
  self.assertIn('if(!counts.present) {',atoms)
  self.assertIn('return rule_roll_chance(self); // raw getBaseChance fallback.',atoms)
  self.assertIn('numeric::mul(original_chance,counts.values[Slot])',atoms)
  null_branch=atoms.split('if(!counts.present) {',1)[1].split('\n    }',1)[0]
  self.assertIn('const volatile F64 evaluated_chance=original_chance;',null_branch)
  self.assertIn('const volatile F64 evaluated_chance=original_chance;',atoms)

if __name__=='__main__':unittest.main()
