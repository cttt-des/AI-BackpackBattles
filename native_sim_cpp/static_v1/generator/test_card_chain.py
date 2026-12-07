"""One CardA text/IR suite. No Program/DLL construction;Root may inject p."""
import copy,json,sys,types,unittest
from pathlib import Path
import frontend as F
import typed_pass as T
import card_chain_policy as P
from source_identifier_projection import cpp_function
G=Path(P.__file__).parent
def source_fixture():
 r=json.loads((F.RECIPE/'recipe.json').read_bytes());z=r['generator'];q=F.module('card_text_patch',F.NATIVE/'tools/rebuild_native_1110.py');raw=q.apply_bound_patch((F.ROOT/z['repository_path']).read_bytes(),(F.RECIPE/z['patch']).read_bytes(),z)
 parser=types.ModuleType('card_text_parser');parser.__file__=str(F.ROOT/z['repository_path']);sys.modules[parser.__name__]=parser;exec(compile(raw,parser.__file__,'exec'),parser.__dict__)
 classes={};patches={x['path']:x for x in r['gd_adaptations']}
 for o in(P.CARD,P.DECK,P.HEART,*P.SIMPLE):
  b=(F.NATIVE/o).read_bytes();F.require(F.sha(b)==r['repository_gd_sha256'][o],'actualpreimagechanged')
  if o in patches:z=patches[o];b=q.apply_bound_patch(b,(F.RECIPE/z['patch']).read_bytes(),z)
  d=parser.Parser(parser.lex_gdscript(b.decode(),o),o).parse_class();classes[o]=types.SimpleNamespace(decl=d)
 p=types.SimpleNamespace(classes=classes,method=lambda o,m:next(((o,f)for f in classes[o].decl.funcs if f.name==m),None))
 return p,P.original_nodes(p)
class CardTextTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.main=json.loads((G/'host_contract.json').read_bytes());cls.p,cls.n=source_fixture()
 def row(self,tag):return next(r for r in self.n.values()if r['tag']==tag)
 def lowerer(self,r,**kw):
  c=copy.deepcopy(self.main);c[P.POLICY]={'enabled':True};session=types.SimpleNamespace(program=self.p,_card_chain_nodes=self.n,automatic_scalar_state=True,host_calls=set());session.require_host_dependencies=lambda *a:None
  v=dict(owner=r['owner'],leaf=P.SIMPLE[0]if r['owner']==P.CARD else r['owner'],current_method=r['method'],locals={},fields={},program=self.p,contract=c,session=session,require_phase=lambda *a:None)
  v.update(kw);return types.SimpleNamespace(**v)
 def test_raw_normalized_baseline_static_and_table_schema(self):
  P.guard_contract(self.main);P.guard_contract(T.normalize_contract(self.main));P.check_static()
  c=copy.deepcopy(self.main);c['entry_points'].update(copy.deepcopy(P.ENTRIES));P.guard_contract(c)
  self.assertEqual(P.ENTRIES['cardNotifyChainPosition']['args'],['item','i64','i64'])
  self.assertEqual(P.FIELD_TABLES['cardFieldDeck']['source_field'],P.CARD+'::deck')
  self.assertEqual(P.FIELD_TABLES['deckFieldCards']['result'],'item_array')
 def test_dynamic_type_lifecycle_fields_and_exact_mutable_flag(self):
  P.guard_contract(self.main);P.guard_contract(T.normalize_contract(self.main))
  for section in ('calls','runtime_table_dependencies'):
   for owner in (P.CORE,'item'):
    for method in ('addDynamicType','removeDynamicType'):
     key=owner+'::'+method
     for mode in ('replace','missing'):
      c=copy.deepcopy(self.main)
      if mode=='missing':c[section].pop(key)
      elif section=='calls':c[section][key]['cpp']='h.rule_dynamic_add_type({recv}, I64{12}, {arg1})'
      else:c[section][key]['entries']=[]
      with self.subTest(section=section,key=key,mode=mode):
       with self.assertRaises(T.Unsupported):P.guard_contract(c)
  for field in ('iterationCooldown','triggerTime','placed'):
   key=P.CORE+'::'+field
   for mode in ('replace','missing','attribute_alias'):
    c=copy.deepcopy(self.main)
    if mode=='replace':c['fields'][key]['cpp']='h.state().item(self).trigger_time'
    elif mode=='missing':c['fields'].pop(key)
    else:c['attributes']['item::'+field]={'type':'f64','cpp':'h.fake()'}
    # triggerTime's own canonical cpp is already trigger_time: change it distinctly.
    if mode=='replace'and field=='triggerTime':c['fields'][key]['cpp']='h.state().item(self).iteration_cooldown'
    with self.subTest(field=field,mode=mode):
     with self.assertRaises(T.Unsupported):P.guard_contract(c)
  for bad in (1,0,None,'true'):
   c=copy.deepcopy(self.main);c['mutable_param_layout_authenticated']=bad
   with self.assertRaises(T.Unsupported):P.guard_contract(c)
  self.assertEqual(json.loads(json.dumps(P._STATIC)),P._STATIC)
 def test_actual_all_nodes_Source_initials_and_existing_class_is(self):
  self.assertEqual(set(self.n),set(P._STATIC['nodes']));self.assertEqual(len(self.n),16)
  for key,r in self.n.items():self.assertEqual(P.digest(r['node']),P._STATIC['nodes'][key]['ast'])
  for o in(P.CARD,P.DECK):self.assertEqual(F.serialize(self.p.classes[o].decl.vars),P._STATIC['fields'][o])
  fields={v.name:v for v in self.p.classes[P.CARD].decl.vars};self.assertIsNone(fields['deck'].init)if fields['deck'].init is None else self.assertEqual(fields['deck'].init.kind,'null')
  self.assertEqual(fields['chainPosition'].init.op,'-');self.assertEqual(fields['faceUp'].init.val,True)
  # is Card is already a certified normal Source class test;no second kind map.
  self.assertEqual(T.SOURCE_ITEM_CLASSES['Card'],P.CARD);self.assertNotIn('is_card',[r['tag']for r in self.n.values()])
  self.assertEqual(json.loads(json.dumps(P._STATIC)),P._STATIC)
 def test_private_calls_order_and_no_Event_or_Float_payload(self):
  for tag in('notify','next','start','defer'):
   r=self.row(tag);l=self.lowerer(r);node=r['node'];trace=[]
   def expr(n,path):
    trace.append(path)
    if n is node.callee.recv:return T.Value('context'if tag=='defer'else'item','local',data='receiver')
    if tag=='notify':
     i=next(i for i,a in enumerate(node.args)if a is n);return T.Value('item'if i==0 else'i64','local',data='arg'+str(i))
    return T.Value('item','local',data='captured_card')
   l.expr=expr;v=P.lower(l,node,r['path']);self.assertEqual(v.type,'item'if tag=='next'else'void')
   if v.data['binding']['args']:
    self.assertTrue(v.data['args_before_receiver']);self.assertEqual(T.evaluation_indices(v),list(range(1,len(v.children)))+[0]);self.assertTrue(trace[-1].endswith('.recv'))
   lines,_=T.CppEmitter(self.main).expr(v,'');self.assertIn('rule_card_','\n'.join(lines));self.assertNotIn('EventArgs','\n'.join(lines))
  # The empty argument Array/string literal are fixed and cannot alias/escape.
  self.assertEqual(self.row('defer')['node'].args[2].elems,[])
 def test_same_field_getters_Heart_origin_and_preanalysis(self):
  for tag in('field_deck','field_chainPosition','field_cards'):
   r=self.row(tag);l=self.lowerer(r);l.expr=lambda n,path:T.Value('item','local',data='actual_receiver')
   v=P.lower(l,r['node'],r['path']);self.assertEqual(v.type,P.GETTERS[r['node'].attr][0]);self.assertEqual(v.data['binding']['cpp'],P.GETTERS[r['node'].attr][1])
   self.assertEqual(P.preanalysis_expression_path(l,r['node']),r['path'])
  r=self.row('origin');l=self.lowerer(r);l.expr=lambda *a:T.Value('event','local',data='event');v=P.lower(l,r['node'],r['path']);self.assertEqual(v.type,'item');self.assertIn('activated_origin',v.data['binding']['cpp'])
  r=self.row('inventory');l=self.lowerer(r);field=P.CORE+'::inventory';l.used_fields={field:P._STATIC['inventory_field']};l.expr=lambda *a:T.Value('inventory','field',data=field)
  v=P.lower(l,r['node'],r['path']);self.assertEqual(v.type,'item_view');self.assertEqual(P.preanalysis_expression_path(l,r['node']),'$.body[0].seq')
 def test_real_Lowerer_canAffect_else_operator_paths_are_exact(self):
  # The AST and traversals below are production Parser and T.Lowerer. Only
  # ordinary field storage/hasType/backend dependencies are fixture adapters;
  # this checks paths/authority, not Source evaluation or a whole Card leaf.
  original=self.p.method(P.CARD,'canAffect')[1]
  actual_fields=[r for r in self.n.values()if r['owner']==P.CARD and r['method']=='canAffect']
  expected=['$.body[0].branches[0].body[0].expr.right.left.left',
            '$.body[0].branches[0].body[0].expr.right.right.left',
            '$.body[0].else[0].expr.right.expr']
  self.assertEqual([r['path']for r in actual_fields],expected)
  self.assertEqual(actual_fields[2]['walk_path'],'$.body[0].else_body[0].expr.right.expr')
  self.assertEqual(P.digest(actual_fields[2]['node']),P._STATIC['nodes'][P.CARD+'::canAffect:'+actual_fields[2]['walk_path']]['ast'])
  test=self
  class PathLowerer(T.Lowerer):
   def __init__(self,leaf):
    program=types.SimpleNamespace(classes=test.p.classes,method=test.p.method,fields=lambda owner:{})
    super().__init__(program,P.CARD,test.main)
    self.leaf=leaf;self.current_method='canAffect';self.locals={'item':'item'}
    self.contract=copy.deepcopy(test.main);self.contract[P.POLICY]={'enabled':True}
    self.session=types.SimpleNamespace(program=program,_card_chain_nodes=test.n,host_calls=set(),require_host_dependencies=lambda *a:None)
    self.paths=[]
   def _expr(self,node,path):
    if type(node).__name__=='AttrExpr'and node.attr in P.GETTERS:
     self.paths.append(path)
     return P.lower(self,node,path)
    if type(node).__name__=='IdentExpr':
     if node.name=='item':return T.Value('item','local',data='item')
     if node.name in('placed','deck','chainPosition'):
      return T.Value({'placed':'bool','deck':'item','chainPosition':'i64'}[node.name],'field',data=P.CARD+'::'+node.name)
    if P.name(node)=='item.hasType':
     return T.Value('bool','call',[self.expr(node.callee.recv,path+'.recv')],
       {'key':'fixture::hasType','receiver':True,'binding':{'args':[],'result':'bool','cpp':'fixture_has_type({recv})','ready_effect':'readonly_no_dispatch'}})
    return super()._expr(node,path)
  for leaf in P.SIMPLE:
   l=PathLowerer(leaf);body=l.statements(original.body,'$.body')
   self.assertEqual(l.paths,expected);self.assertEqual(body[0]['op'],'if')
   self.assertEqual(body[0]['else'][0]['value'].data,'and')
   # Retain clone, old synthetic path, wrong owner, locals and leaf denial.
   r=actual_fields[2]
   for bad_path in(r['walk_path'],'$.body[0].else[0].expr.right','$.body[0].else[1].expr.right.expr'):
    with self.assertRaises(T.Unsupported):P._scope(l,r['node'],bad_path,r['tag'])
   with self.assertRaises(T.Unsupported):P._scope(l,copy.deepcopy(r['node']),r['path'],r['tag'])
   for key,value in(('owner',P.ITEM),('current_method','onItemAdded'),('leaf',P.DECK),('locals',{'deck':'item'})):
    old=getattr(l,key);setattr(l,key,value)
    with self.assertRaises(T.Unsupported):P._scope(l,r['node'],r['path'],r['tag'])
    setattr(l,key,old)
 def test_scope_clone_off_missing_excluded_while_integer_UI(self):
  for r in self.n.values():
   l=self.lowerer(r);P._scope(l,r['node'],r['path'],r['tag'])
   for bad in({'owner':P.ITEM},{'leaf':'gd_core_items/Exclusive/Joker.gd'},{'locals':{'Card':'item'}}):
    with self.assertRaises(T.Unsupported):P._scope(self.lowerer(r,**bad),r['node'],r['path'],r['tag'])
   with self.assertRaises(T.Unsupported):P._scope(l,copy.deepcopy(r['node']),r['path'],r['tag'])
   with self.assertRaises(T.Unsupported):P._scope(l,r['node'],'$moved',r['tag'])
   for mode in('off','missing'):
    l=self.lowerer(r)
    if mode=='off':l.contract[P.POLICY]['enabled']=False
    else:l.contract.pop(P.POLICY)
    with self.assertRaises(T.Unsupported):P._scope(l,r['node'],r['path'],r['tag'])
  r=self.row('integer');l=self.lowerer(r);v=T.Value('i64','local',data='chainLength');a,view=P.integer_iteration(l,r['node'],r['path'],v);self.assertIs(a,v);self.assertTrue(view['source_i64_sequence']);self.assertEqual(view['bound_range'],[0,65533])
  r=self.row('ui_skip');self.assertTrue(P.skip_statement(self.lowerer(r),r['node'],r['path']))
  r=self.row('while');l=self.lowerer(r)
  # Real manifest requires p.sources;no factory or Program is fabricated here.
  self.assertEqual(r['path'],'$.body[2].branches[0].body[2]');self.assertFalse(any(type(n).__name__ in('BreakStmt','ContinueStmt')for n,_,_ in F.walk(r['node'].body)))
 def test_aliases_observers_signatures_and_exact_install_deltas(self):
  for section in P.SECTIONS:
   for method in('notifyChainPosition','startActivation','getCooldown','_readyInit'):
    c=copy.deepcopy(self.main);c.setdefault(section,{})['foreign::'+method]={'args':[],'result':'void','cpp':'h.fake()'}
    with self.subTest(section=section,method=method):
     with self.assertRaises(T.Unsupported):P.guard_contract(c)
  c=copy.deepcopy(self.main);c['entry_points']['cardNotifyChainPosition']=dict(P.ENTRIES['cardNotifyChainPosition'],args=['item','f64','event'])
  with self.assertRaises(T.Unsupported):P.guard_contract(c)
  c=copy.deepcopy(self.main);c['attributes']['context::_deferred']={'type':'item_array','cpp':'h.observe_queue()'}
  with self.assertRaises(T.Unsupported):P.guard_contract(c)
  c=copy.deepcopy(self.main);c['fields'][P.CARD+'::activeFront']={'type':'bool','cpp':'true'}
  with self.assertRaises(T.Unsupported):P.guard_contract(c)
  for r in P._STATIC['functions']:
   if 'installed_sha256'in r:self.assertNotEqual(r['sha256'],r['installed_sha256']);self.assertIn('card_',r['installed_body'])
  hpp=(G/'card_chain_types.hpp').read_text(encoding='utf8');self.assertIn('batch.swap(pending_)',hpp);self.assertIn('if(batch[n]!=no_entity)',hpp);self.assertNotIn('fight_ended',hpp)
  atom=(G/'card_chain_atoms.inc').read_text(encoding='utf8');self.assertNotIn('chainPosition =',atom);self.assertNotIn('iterationCooldown =',atom)
  cpp=(G.parent/'tests/card_chain_tests.cpp').read_text(encoding='utf8')
  for term in('0x8000u','0x40u','0x20u','not whole7','three separate Item/I64/I64','recursiveflush'):self.assertIn(term,cpp)

class CardExistingProgramTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=globals().get('_PROGRAM')
  if cls.p is None:raise unittest.SkipTest('Root existingp and exact runtime installation pending;no F.load')
  cls.main=globals().get('_MAIN')or json.loads((G/'host_contract.json').read_bytes());cls.fragment=globals().get('_FRAGMENT')or P.make_fragment(cls.p,cls.main)
  cls.cfg=copy.deepcopy(cls.main);cls.cfg['entry_points'].update(P.ENTRIES);cls.cfg[P.POLICY]=cls.fragment[P.POLICY];cls.n=P.validate(cls.p,cls.cfg)
 def test_true_JSON_and_exact_nullable_fields(self):
  self.assertEqual(json.loads(json.dumps(self.fragment)),self.fragment);self.assertEqual(P.field_candidate(self.p,self.cfg,P.CARD+'::deck')['inferred_type'],'item');self.assertEqual(P.initializer(self.p,self.cfg,P.CARD+'::deck','item').data,'no_entity')
  self.assertEqual(P.field_candidate(self.p,self.cfg,P.DECK+'::cards')['inferred_type'],'item_array');self.assertIsNone(P.field_candidate(self.p,self.cfg,'foreign::deck'))
 def test_Source_AST_tree_and_field_drift(self):
  p=copy.copy(self.p);p.sources=dict(p.sources);p.sources[P.CARD]+='\n# drift\n'
  with self.assertRaises(T.Unsupported):P.nodes(p)
  p=copy.copy(self.p);p.by_tree={k:dict(v)for k,v in p.by_tree.items()};p.by_tree['gd_core_items']['Card']='gd_core/Card.gd'
  with self.assertRaises(T.Unsupported):P.nodes(p)
if __name__=='__main__':unittest.main()
