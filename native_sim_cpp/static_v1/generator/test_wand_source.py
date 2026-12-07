"""Wand text/IR checks load one bound class,never a Program or DLL."""
import copy,json,sys,types,unittest
from pathlib import Path
import frontend as F
import typed_pass as T
import wand_source_policy as P
from source_identifier_projection import cpp_function
G=Path(P.__file__).parent
def source_fixture():
 r=json.loads((F.RECIPE/'recipe.json').read_bytes());row=r['generator'];q=F.module('wand_text_patcher',F.NATIVE/'tools/rebuild_native_1110.py')
 raw=q.apply_bound_patch((F.ROOT/row['repository_path']).read_bytes(),(F.RECIPE/row['patch']).read_bytes(),row)
 parser=types.ModuleType('wand_text_parser');parser.__file__=str(F.ROOT/row['repository_path']);sys.modules[parser.__name__]=parser;exec(compile(raw,parser.__file__,'exec'),parser.__dict__)
 raw=(F.NATIVE/P.OWNER).read_bytes();F.require(F.sha(raw)==r['repository_gd_sha256'][P.OWNER],'actual Sourcepreimage changed');assert not any(x['path']==P.OWNER for x in r['gd_adaptations'])
 d=parser.Parser(parser.lex_gdscript(raw.decode(),P.OWNER),P.OWNER).parse_class();methods={f.name:f for f in d.funcs}
 p=types.SimpleNamespace(classes={P.OWNER:None},method=lambda o,m:(P.OWNER,methods[m])if o==P.OWNER and m in methods else None)
 return d,p,P.original_nodes(p)

class WandTextTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.main=json.loads((G/'host_contract.json').read_bytes());cls.decl,cls.p,cls.n=source_fixture()
 def lowerer(self,tag,**kw):
  cfg=copy.deepcopy(self.main);cfg[P.POLICY]={'enabled':True};session=types.SimpleNamespace(program=self.p,_wand_nodes=self.n,automatic_scalar_state=True,host_calls=set())
  session.require_host_dependencies=lambda *a:None
  values=dict(owner=P.OWNER,leaf=P.OWNER,current_method=P.PATHS[tag][0],locals={},fields={},program=self.p,contract=cfg,session=session,require_phase=lambda *a:None)
  values.update(kw);return types.SimpleNamespace(**values)
 def test_raw_normalized_baseline_and_actual_pins(self):
  P.guard_contract(self.main);P.guard_contract(T.normalize_contract(self.main));P.check_static()
  self.assertNotIn('writer_surface',P._STATIC);self.assertNotIn('nonempty',P._STATIC)
 def test_SourceNull_ready_literal_and_ordered_three_trueInts(self):
  self.assertEqual(F.serialize(self.decl.vars),P._STATIC['fields']);self.assertEqual([f.name for f in self.decl.funcs],P._STATIC['classes'][P.OWNER]['methods'])
  self.assertEqual(P._STATIC['keys'],[['Mana','mana',105],['Lucky','luck',101],['Regeneration','regen',102]])
  ctor=cpp_function('native_sim_cpp/versions/1.1.10/gen/shards/shard_01.cpp','void Gd__gd_core_items__Exclusive__WandofDissonance::init_fields(')
  self.assertIn('this->f_availableBuffs = gd::GdVal::null();',ctor)
  self.assertEqual(set(self.n),set(P.PATHS));self.assertEqual(json.loads(json.dumps(P._STATIC)),P._STATIC)
  for tag,n in self.n.items():self.assertEqual(P.digest(n),P._STATIC['nodes'][tag]['ast'])
  l=self.lowerer('publish');trace=[]
  l.expr=lambda n,p:(trace.append(p)or T.Value('i64','call',[],{'key':'int','receiver':False,'binding':{'args':[],'result':'i64','cpp':'I64{1}'}}))
  v=P.lower(l,self.n['publish'],P.PATHS['publish'][1]);self.assertEqual(v.type,P.FAMILY);self.assertEqual(len(v.children),3)
  self.assertEqual(trace,[P.PATHS['publish'][1]+'.pairs['+str(i)+'][1]'for i in range(3)])
 def test_nullable_lookup_and_four_arguments_stay_ordered(self):
  l=self.lowerer('amount');field=P.FIELD;binding={'type':P.FAMILY,'cpp':'s.private_values'}
  l.used_fields={field:binding};l.session.scalar_binding=lambda *a:binding
  l.expr=lambda n,p:T.Value(P.FAMILY,'field',data=field)if F.symbol_path(n)=='availableBuffs'else T.Value('i64_choice','local',data='buffToGive')
  value=P.lower(l,self.n['amount'],P.PATHS['amount'][1]);self.assertEqual(value.type,'i64_choice');self.assertEqual(value.data['binding']['args'],['i64_choice'])
  l=self.lowerer('give');call=self.n['give'];trace=[]
  types_=['character','i64_choice','i64_choice','event'];names=['actual_character','buffToGive','amount','event']
  def expr(n,path):
   i=next(i for i,a in enumerate(call.args)if a is n);trace.append(i);return T.Value(types_[i],'local',data=names[i])
  l.expr=expr;v=P.lower(l,call,P.PATHS['give'][1]);self.assertEqual(trace,[0,1,2,3]);self.assertEqual(v.type,'event')
  self.assertEqual(T.evaluation_indices(v),[0,1,2,3]);self.assertEqual(v.data['binding']['emits_signals'],P._STATIC['give_signals'])
  lines,_=T.CppEmitter(self.main).expr(v,'');code='\n'.join(lines);self.assertIn('rule_wand_give(',code)
  l=self.lowerer('choice');self.assertIsNone(P.lower(l,self.n['choice'],P.PATHS['choice'][1])) # actual nullablepick stays ordinary Source
 def test_both_local_preanalysis_paths_and_scope_negatives(self):
  for tag in('most','choice','amount','publish'):
   l=self.lowerer(tag);self.assertEqual(P.preanalysis_expression_path(l,self.n[tag]),P.PATHS[tag][1]);self.assertIsNone(P.preanalysis_expression_path(l,copy.deepcopy(self.n[tag])))
  for tag in('publish','keys','amount','give'):
   l=self.lowerer(tag);P._scope(l,self.n[tag],P.PATHS[tag][1],tag)
   for changed in({'owner':P.ITEM},{'leaf':P.ITEM},{'locals':{'availableBuffs':P.FAMILY}},{'current_method':'foreign'}):
    with self.subTest(tag=tag,changed=changed):
     with self.assertRaises(T.Unsupported):P._scope(self.lowerer(tag,**changed),self.n[tag],P.PATHS[tag][1],tag)
   with self.assertRaises(T.Unsupported):P._scope(l,copy.deepcopy(self.n[tag]),P.PATHS[tag][1],tag)
   with self.assertRaises(T.Unsupported):P._scope(l,self.n[tag],'$foreign',tag)
   for mode in('off','missing'):
    l=self.lowerer(tag)
    if mode=='off':l.contract[P.POLICY]['enabled']=False
    else:l.contract.pop(P.POLICY)
    with self.assertRaises(T.Unsupported):P._scope(l,self.n[tag],P.PATHS[tag][1],tag)
 def test_local_Host_alias_fields_param_and_producer_guards(self):
  for section in P.SECTIONS:
   for method in('doCooldownEffect','_readyInit','getMostStacks','giveStacks','keys'):
    c=copy.deepcopy(self.main);c.setdefault(section,{})['foreign::'+method]={'args':[],'result':'void','cpp':'h.fake()'}
    with self.subTest(section=section,method=method):
     with self.assertRaises(T.Unsupported):P.guard_contract(c)
  for k in(P.FIELD,P.OWNER+'::effectDmg','item::healthUsed'):
   c=copy.deepcopy(self.main);c['fields'][k]={'type':'i64','cpp':'h.fake'}
   with self.assertRaises(T.Unsupported):P.guard_contract(c)
  for key in P._STATIC['protocol']:
   c=copy.deepcopy(self.main);c[key]={}
   with self.assertRaises(T.Unsupported):P.guard_contract(c)
  c=copy.deepcopy(self.main);c['calls'][P.CORE+'::getMostStacks']={'args':[],'result':'i64_array','cpp':'h.fake()'}
  with self.assertRaises(T.Unsupported):P.guard_contract(c)
  # No global executable-table snapshot:unrelated legitimate future rules are
  # not the nullable amount proof's nonnegative-current premise.
  c=copy.deepcopy(self.main);c['calls']['foreign::unrelated_readonly']={'args':[],'result':'i64','cpp':'I64{0}'};P.guard_contract(c)
 def test_actual_Null_amount_guard_and_component_scope(self):
  body=cpp_function('native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp','gd::GdVal Gd__gd_core__CoreItem::fn_giveStacks(')
  self.assertLess(body.index('gd::gd_gt(lv_amount'),body.index('fn_gainStacks')if 'fn_gainStacks'in body else body.index('SYM_GEN_gainStacks'))
  atom=(G/'wand_source_atoms.inc').read_text(encoding='utf8');self.assertLess(atom.index('if(!amount.present)return no_event;'),atom.index('return rule_random_stack_give'))
  self.assertNotIn('rule_wand_pick',atom);self.assertNotIn('numeric::round',atom)
  hpp=(G/'wand_source_types.hpp').read_text(encoding='utf8');self.assertIn('3*sizeof(I64)',hpp);self.assertIn('I64Choice::none()',hpp);self.assertNotIn('F64',hpp)
  cpp=(G.parent/'tests/wand_source_tests.cpp').read_text(encoding='utf8')
  for term in('0x8000u','0x40u','0x20u','rule_get_most_stacks_enum','rule_util_random_i64_choice','!amount.present','not whole496'):self.assertIn(term,cpp)
 def test_actual_raw_parameter_chain_and_exact_comparison_amounts(self):
  m=self.main;self.assertEqual(m['param_named'],'catalog::param<catalog::ParamKey::{key}>(h.rule_kind({self}))')
  data=(F.NATIVE/'gd_core/CoreItemData.gd').read_text(encoding='utf8');self.assertIn('return namedParams.get(index, 0.0)',data)
  source=(F.NATIVE/P.CORE).read_text(encoding='utf8');self.assertIn('return descriptor.getP(index)',source);self.assertIn('return getParamModified(paramName, baseVal)',source)
  ctor=cpp_function('native_sim_cpp/versions/1.1.10/engine_wrapper.cpp','Gd__gd_core__CoreItemData* build_descriptor_in_battle(');self.assertIn('gd::GdVal::from_float(np.second)',ctor)
  catalog=(F.ROOT/'native_sim_cpp/static_v1/catalog/catalog.hpp').read_text(encoding='utf8');self.assertIn('template<ParamKey P> constexpr double param(ItemKind k)',catalog)
  self.assertIn('Mutable modifiers use a distinct kind-local group slot.',catalog)
  runtime=json.loads(F.RUNTIME.read_bytes());name,row=list(runtime['items'].items())[496];self.assertEqual(name,'Wand of Dissonance')
  self.assertEqual([int(row['descr']['namedParams'][k])for k in('mana','luck','regen')],[4,3,3]);self.assertEqual(P._STATIC['raw_amounts'],{'Mana':4,'Lucky':3,'Regeneration':3})
  P.guard_contract(self.main);P.guard_contract(T.normalize_contract(self.main));P.check_static()

class WandExistingProgramTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=globals().get('_PROGRAM')
  if cls.p is None:raise unittest.SkipTest('Root existingProgram pending;no F.load here')
  cls.main=globals().get('_MAIN')or json.loads((G/'host_contract.json').read_bytes());cls.fragment=globals().get('_FRAGMENT')or P.make_fragment(cls.p,cls.main)
  cls.cfg=copy.deepcopy(cls.main);cls.cfg[P.POLICY]=cls.fragment[P.POLICY];cls.n=P.validate(cls.p,cls.cfg)
 def test_true_JSON_roundtrip_initial_and_fields(self):
  self.assertEqual(json.loads(json.dumps(self.fragment)),self.fragment);self.assertEqual(P.field_candidate(self.p,self.cfg,P.FIELD)['initial_kind'],P.INITIAL_KIND)
  self.assertEqual(P.initializer(self.p,self.cfg,P.FIELD,P.FAMILY).data,'wand_source::Buffs{}');self.assertIsNone(P.field_candidate(self.p,self.cfg,'foreign::availableBuffs'))
 def test_complete_AST_Source_and_tree_drift(self):
  p=copy.copy(self.p);p.sources=dict(p.sources);p.sources[P.OWNER]+='\n# drift\n'
  with self.assertRaises(T.Unsupported):P.nodes(p)
  p=copy.copy(self.p);p.classes=dict(p.classes);p.classes[P.OWNER]=copy.deepcopy(p.classes[P.OWNER]);p.classes[P.OWNER].decl.vars[2].type_ann='Dictionary'
  with self.assertRaises(T.Unsupported):P.nodes(p)
  p=copy.copy(self.p);p.by_tree={k:dict(v)for k,v in p.by_tree.items()};p.by_tree['gd_core_items']['CoreConst']=P.OWNER
  with self.assertRaises(T.Unsupported):P.nodes(p)
if __name__=='__main__':unittest.main()
