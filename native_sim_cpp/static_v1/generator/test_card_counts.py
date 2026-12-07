"""One joint CardB text/IR suite; no Program construction or native execution."""
import copy,json,sys,types,unittest
from pathlib import Path
import frontend as F
import typed_pass as T
import card_chain_policy as A
import card_counts_policy as P
G=Path(P.__file__).parent

def source_fixture():
 recipe=json.loads((F.RECIPE/'recipe.json').read_bytes());z=recipe['generator'];patcher=F.module('card_counts_text_patch',F.NATIVE/'tools/rebuild_native_1110.py')
 raw=patcher.apply_bound_patch((F.ROOT/z['repository_path']).read_bytes(),(F.RECIPE/z['patch']).read_bytes(),z)
 parser=types.ModuleType('card_counts_text_parser');parser.__file__=str(F.ROOT/z['repository_path']);sys.modules[parser.__name__]=parser;exec(compile(raw,parser.__file__,'exec'),parser.__dict__)
 patches={x['path']:x for x in recipe['gd_adaptations']};classes={};sources={}
 for owner in dict.fromkeys((P.JOKER,P.REVERSE,A.CARD,A.DECK,A.HEART,*A.SIMPLE,'gd_core/CoreUtil.gd')):
  data=(F.NATIVE/owner).read_bytes();F.require(F.sha(data)==recipe['repository_gd_sha256'][owner],'actual Source preimage drift')
  if owner in patches:z=patches[owner];data=patcher.apply_bound_patch(data,(F.RECIPE/z['patch']).read_bytes(),z)
  sources[owner]=data.decode();decl=parser.Parser(parser.lex_gdscript(sources[owner],owner),owner).parse_class();classes[owner]=types.SimpleNamespace(decl=decl)
 p=types.SimpleNamespace(classes=classes,sources=sources,method=lambda owner,method:next(((owner,fn)for fn in classes[owner].decl.funcs if fn.name==method),None))
 return p,P.original_nodes(p)

class CardCountsTextTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.main=json.loads((G/'host_contract.json').read_bytes());cls.p,cls.nodes=source_fixture()
 def row(self,tag,owner=None):return next(r for r in self.nodes.values()if r['tag']==tag and(owner is None or r['owner']==owner))
 def lowerer(self,row,**changes):
  contract=copy.deepcopy(self.main);contract[P.POLICY]={'enabled':True};contract[A.POLICY]={'enabled':True};contract.setdefault('views',{})[P.FAMILY]=P.VIEW
  session=types.SimpleNamespace(program=self.p,_card_counts_nodes=self.nodes,_card_chain_nodes=A.original_nodes(self.p),host_calls=set());session.require_host_dependencies=lambda *args:None
  attrs=dict(owner=row['owner'],leaf=row['owner'],current_method=row['method'],locals={},fields={},program=self.p,contract=contract,session=session,require_phase=lambda *a:None)
  attrs.update(changes);return types.SimpleNamespace(**attrs)

 def test_real_reverse_prefix_receiver_path(self):
  row=self.row('prefix');contract=copy.deepcopy(self.main)
  contract[P.POLICY]={'enabled':True};contract[A.POLICY]={'enabled':True}
  session=types.SimpleNamespace(program=self.p,_card_counts_nodes=self.nodes,host_calls=set())
  session.require_host_dependencies=lambda *args:None
  program=types.SimpleNamespace(classes=self.p.classes,fields=lambda owner:{})
  class Actual(T.Lowerer):
   def _expr(inner,node,path):
    value=P.lower(inner,node,path)
    if value is not None:return value
    if type(node).__name__=='IdentExpr'and node.name=='chainPosition':return T.Value('i64','literal',data=0)
    return super()._expr(node,path)
  lower=Actual(program,P.REVERSE,contract);lower.program=self.p
  lower.leaf=P.REVERSE;lower.current_method='cardSecondaryEffectActive';lower.session=session
  expression=self.p.method(P.REVERSE,'cardSecondaryEffectActive')[1].body[0].expr
  value=lower.expr(expression,'$.body[0].expr');self.assertEqual(value.type,'bool')
  receiver=row['node'].callee.recv
  self.assertEqual(P.preanalysis_expression_path(lower,receiver),'$.body[0].expr.right.left.recv')
  with self.assertRaises(T.Unsupported):P.lower(lower,receiver,'$.body[0].expr.right.left.callee.recv')

 def test_private_crit_exact_call_and_public_alias_rejection(self):
  row=self.row('crit_stacks');node=row['node'];lower=self.lowerer(row);trace=[]
  def expr(n,path):
   trace.append(path)
   return T.Value('character'if n is node.callee.recv else'i64','local',data='character'if n is node.callee.recv else'pairs')
  lower.expr=expr;value=P.lower(lower,node,row['path'])
  self.assertEqual(value.type,'void');self.assertEqual(trace,[row['path']+'.args[0]',row['path']+'.recv'])
  self.assertTrue(value.data['args_before_receiver']);self.assertNotIn('ready_effect',value.data['binding'])
  self.assertTrue(value.data['binding']['forbidden_during_ready'])
  self.assertIn('CharacterState::crit_resist_stacks',value.data['binding']['cpp'])
  with self.assertRaises(T.Unsupported):P.lower(lower,copy.deepcopy(node),row['path'])
  with self.assertRaises(T.Unsupported):P.lower(self.lowerer(row,leaf=P.REVERSE),node,row['path'])
  baseline=copy.deepcopy(self.main);baseline['calls'].pop('character::gainCritResistStacks',None)
  P.guard_contract(baseline)
  for key in ('character::gainCritResistStacks','foreign::gainCritResistStacks'):
   for member in ('crit_resist_stacks','dodge_stacks'):
    bad=copy.deepcopy(baseline);bad['calls'][key]={'args':['i64'],'result':'void','cpp':'h.template rule_character_add_int<&battle::CharacterState::'+member+'>({recv}, {arg0})'}
    with self.assertRaises(T.Unsupported):P.guard_contract(bad)
 def test_baseline_all_nodes_JSON_and_real_Int_divmod(self):
  P.guard_contract(self.main);P.guard_contract(T.normalize_contract(self.main));P.check_static()
  self.assertEqual(set(self.nodes),set(P._STATIC['nodes']))
  for key,row in self.nodes.items():self.assertEqual(P.digest(row['node']),P._STATIC['nodes'][key]['ast'])
  self.assertEqual(json.loads(json.dumps(P._STATIC)),P._STATIC)
  div=next(r for r in P._STATIC['functions']if r['marker']=='GdVal gd_div(')
  from source_identifier_projection import cpp_function
  body=cpp_function(div['path'],div['marker']);self.assertIn('GdVal::from_int(a.i / b.i)',body)
  self.assertEqual(P.KEYS,[0,125,227,239,373,461,462,508]);self.assertNotIn('lovers',json.dumps(P.ENTRIES).lower())
 def test_mutations_rebind_same_local_and_preserve_argument_receiver_order(self):
  for tag,local in(('add_stmt','counter'),('append_stmt','descriptors')):
   row=self.row(tag);node=row['node'].expr;l=self.lowerer(row,locals={local:P.FAMILY});trace=[]
   def expr(n,path):
    trace.append(path)
    if n is node.callee.recv:return T.Value('core_util'if tag=='add_stmt'else P.FAMILY,'local',data='util'if tag=='add_stmt'else local)
    if tag=='add_stmt'and n is node.args[0]:return T.Value(P.FAMILY,'local',data=local)
    return T.Value('descriptor','local',data='live_descriptor')
   l.expr=expr;projected=P.lower_statement(l,row['node'],row['path']);self.assertIsInstance(projected,list);self.assertEqual(len(projected),1);stmt=projected[0];self.assertEqual(stmt['op'],'assign');self.assertEqual(stmt['target'].data,local)
   value=stmt['value'];self.assertEqual(value.type,P.FAMILY);self.assertTrue(value.data['args_before_receiver']);self.assertTrue(trace[-1].endswith('.recv'))
   lines=T.CppEmitter(l.contract).statements(projected);text='\n'.join(lines);self.assertIn('v_'+local+' = ',text);self.assertIn('rule_card_counts_',text)
   callrow=self.row('add_call'if tag=='add_stmt'else'append_call')
   with self.assertRaises(T.Unsupported):P.lower(self.lowerer(callrow),callrow['node'],callrow['path'])
 def test_key_iteration_present_only_exact_scope_and_no_generic_dictionary(self):
  keys=self.row('keys');present=self.row('present');l=self.lowerer(keys,locals={'counter':P.FAMILY,'cardType':'descriptor'})
  l.expr=lambda n,path:T.Value(P.FAMILY if n is present['node'].recv else'descriptor','local',data='counter'if n is present['node'].recv else'cardType')
  seq=T.Value(P.FAMILY,'local',data='counter');view=P.iteration_view(l,keys['node'],keys['path'],seq);self.assertEqual(view['element'],'descriptor')
  with self.assertRaises(T.Unsupported):P.lower(l,present['node'],present['path'])
  with P.loop_scope(l,keys['node'],keys['path'],seq):
   value=P.lower(l,present['node'],present['path']);self.assertEqual(value.type,'i64')
  self.assertIsNone(l._card_counts_key_scope)
  with self.assertRaises(T.Unsupported):P.iteration_view(l,copy.deepcopy(keys['node']),keys['path'],seq)
  self.assertNotIn(P.FAMILY,T.DICT_FAMILIES)
 def test_prefix_Null_result_reveal_field_alias_and_integer_bounds(self):
  row=self.row('prefix');l=self.lowerer(row);node=row['node'];trace=[]
  def expr(n,path):trace.append(path);return T.Value('item'if n is node.callee.recv else'i64','local',data='deck'if n is node.callee.recv else'position')
  l.expr=expr;value=P.lower(l,node,row['path']);self.assertEqual(value.type,'i64_choice');self.assertTrue(trace[-1].endswith('.recv'))
  self.assertEqual(T.evaluation_indices(value),[1,0])
  for row in self.nodes.values():
   if row['tag']=='integer':
    l=self.lowerer(row);sequence=T.Value('i64','local',data='bound');same,view=P.integer_iteration(l,row['node'],row['path'],sequence);self.assertIs(same,sequence);self.assertEqual(view['bound_range'],[0,65533])
  for tag in('field_deck','field_cards','reveal'):
   row=self.row(tag);l=self.lowerer(row);l.expr=lambda n,path:T.Value('item','local',data='receiver');v=P.lower(l,row['node'],row['path']);self.assertIn('rule_card_'if tag!='field_cards'else'rule_deck_cards',v.data['binding']['cpp'])
  row=self.row('inventory');l=self.lowerer(row);field=A.CORE+'::inventory';l.used_fields={field:A._STATIC['inventory_field']};l.expr=lambda *a:T.Value('inventory','field',data=field)
  self.assertEqual(P.lower(l,row['node'],row['path']).type,'item_view')
 def test_all_scope_off_missing_clone_foreign_shadow_and_preanalysis(self):
  for row in self.nodes.values():
   l=self.lowerer(row);P._scope(l,row['node'],row['path'],row['tag'])
   for mutation in({'owner':A.CORE},{'leaf':'gd_core_items/TheLovers.gd'},{'current_method':'getCardDescription'},{'locals':{'Card':'item'}}):
    with self.assertRaises(T.Unsupported):P._scope(self.lowerer(row,**mutation),row['node'],row['path'],row['tag'])
   with self.assertRaises(T.Unsupported):P._scope(l,copy.deepcopy(row['node']),row['path'],row['tag'])
   with self.assertRaises(T.Unsupported):P._scope(l,row['node'],'$moved',row['tag'])
   for policy in(A.POLICY,P.POLICY):
    for mode in('off','missing'):
     l=self.lowerer(row)
     if mode=='off':l.contract[policy]['enabled']=False
     else:l.contract.pop(policy)
     with self.assertRaises(T.Unsupported):P._scope(l,row['node'],row['path'],row['tag'])
   self.assertEqual(P.preanalysis_expression_path(self.lowerer(row),row['node']),row['path'])
  for owner,method,local in((P.JOKER,'countChain','counter'),(P.DECK,'countDuplicates','descriptors')):
   fn=self.p.method(owner,method)[1];stmt,path=next((n,p)for n,p,_ in F.walk(fn)if type(n).__name__=='VarStmt'and n.name==local);row=self.row('empty',owner);l=self.lowerer(row)
   self.assertEqual(P.local_projection(l,stmt,P.lower_path(path)),P.FAMILY)
 def test_Host_escape_aliases_both_policies_and_common_Card_extension(self):
  c=copy.deepcopy(self.main);c['entry_points'].update(P.ENTRIES)
  with self.assertRaises(T.Unsupported):A.guard_contract(c)
  c[A.POLICY]={'enabled':True};c[P.POLICY]={'enabled':True};P.guard_contract(c);A.guard_contract(c)
  for mode in('signature','offA','offB','foreign'):
   x=copy.deepcopy(c)
   if mode=='signature':x['entry_points']['cardRevealEffect']['args']=['event']
   elif mode=='offA':x[A.POLICY]['enabled']=False
   elif mode=='offB':x[P.POLICY]['enabled']=False
   else:x['entry_points']['foreignReveal']=dict(P.ENTRIES['cardRevealEffect'])
   with self.assertRaises(T.Unsupported):A.guard_contract(x)
  for section in P.SECTIONS:
   for row in({'args':[P.FAMILY],'result':'void','cpp':'h.fake()'}, {'args':[],'result':'void','method':'countChain'}, {'args':[],'result':'void','source_method':P.JOKER+'::doRevealEffect'}):
    x=copy.deepcopy(self.main);x.setdefault(section,{})['foreign::alias']=row
    with self.assertRaises(T.Unsupported):P.guard_contract(x)
  x=copy.deepcopy(self.main);x['attributes']['item::quads']={'type':'i64','cpp':'I64{999}'}
  with self.assertRaises(T.Unsupported):P.guard_contract(x)
  ar=next(r for r in A.original_nodes(self.p).values()if r['owner']==A.CARD);l=self.lowerer(ar,leaf=P.JOKER)
  self.assertTrue(P.authorize_common_leaf(l));A._scope(l,ar['node'],ar['path'],ar['tag'])
  l.contract[P.POLICY]['enabled']=False
  with self.assertRaises(T.Unsupported):A._scope(l,ar['node'],ar['path'],ar['tag'])

 # Changed integration surface only;Root runs this one after the joint suite.
 def test_actual_A_B_entries_and_disjoint_integer_handlers(self):
  c=copy.deepcopy(self.main);c['entry_points'].update(copy.deepcopy(A.ENTRIES));c['entry_points'].update(copy.deepcopy(P.ENTRIES));c[A.POLICY]={'enabled':True};c[P.POLICY]={'enabled':True}
  P.guard_contract(c);A.guard_contract(c)
  for key in tuple(A.ENTRIES)+tuple(P.ENTRIES):
   x=copy.deepcopy(c);x['entry_points'][key]['result']='event'
   with self.subTest(entry=key):
    with self.assertRaises(T.Unsupported):P.guard_contract(x)
  anodes=A.original_nodes(self.p);ar=next(r for r in anodes.values()if r['tag']=='integer');br=self.row('integer',P.DECK)
  al=self.lowerer(ar);bl=self.lowerer(br);sequence=T.Value('i64','local',data='chainLength')
  self.assertIsNone(P.integer_iteration(al,ar['node'],ar['path'],sequence))
  self.assertIsNone(A.integer_iteration(bl,br['node'],br['path'],sequence))
  with self.assertRaises(T.Unsupported):P.integer_iteration(self.lowerer(br,current_method='updateCards'),br['node'],br['path'],sequence)
  with self.assertRaises(T.Unsupported):A.integer_iteration(self.lowerer(ar,current_method='countDuplicates'),ar['node'],ar['path'],sequence)
  with self.assertRaises(T.Unsupported):P.authorize_table_leaf(self.p,self.main,P.JOKER)
  self.assertFalse(P.authorize_table_leaf(self.p,self.main,'gd_core_items/TheLovers.gd'))
  row=self.row('reveal');l=self.lowerer(row);l.expr=lambda n,path:T.Value('item','local',data='selected');value=P.lower(l,row['node'],row['path'])
  self.assertNotIn('ready_effect',value.data['binding']);self.assertNotIn('emits_signals',value.data['binding']);self.assertTrue(value.data['binding']['forbidden_during_ready'])

class CardCountsExistingProgramTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=globals().get('_PROGRAM')
  if cls.p is None:raise unittest.SkipTest('Root existing Program+real shared seams pending;no F.load')
  cls.main=globals().get('_MAIN')or json.loads((G/'host_contract.json').read_bytes());cls.fragment=globals().get('_FRAGMENT')or P.make_fragment(cls.p,cls.main)
 def test_true_factory_JSON_and_complete_Source_proof(self):
  self.assertEqual(json.loads(json.dumps(self.fragment)),self.fragment);P.nodes(self.p)
  self.assertEqual(self.fragment[P.POLICY]['registered_kinds'],[239,373])
 def test_full_Source_AST_and_tree_drift(self):
  p=copy.copy(self.p);p.sources=dict(p.sources);p.sources[P.JOKER]+='\n# drift\n'
  with self.assertRaises(T.Unsupported):P.nodes(p)
  p=copy.copy(self.p);p.by_tree={k:dict(v)for k,v in p.by_tree.items()};p.by_tree['gd_core_items']['Card']='gd_core/Card.gd'
  with self.assertRaises(T.Unsupported):P.nodes(p)
if __name__=='__main__':unittest.main()
