"""Ultima text checks use no Program. Root may inject existing _PROGRAM later."""
import copy,json,types,unittest
from pathlib import Path
import frontend as F
import typed_pass as T
import ultima_source_policy as P
from source_identifier_projection import cpp_function
G=Path(P.__file__).parent
class UltimaTextTests(unittest.TestCase):
 def test_current_raw_normalized_contract_and_actual_dependencies(self):
  m=json.loads((G/'host_contract.json').read_bytes());P.guard_contract(m);P.guard_contract(T.normalize_contract(m));P.check_static()
 def test_SourceNull_distinct_from_Lab_and_Prism_EMPTY(self):
  src=(F.NATIVE/P.OWNER).read_text(encoding='utf8');self.assertIn('var typesDict\n',src);self.assertNotIn('var typesDict:',src)
  self.assertEqual(P.INITIAL_KIND,'SourceNullUnobservableUntilPublished')
  ctor=cpp_function('native_sim_cpp/versions/1.1.10/gen/shards/shard_11.cpp','void Gd__gd_core_items__Exclusive__Ultima::init_fields(')
  self.assertIn('this->f_typesDict = gd::GdVal::null();',ctor);self.assertNotIn('from_dict',ctor)
  self.assertEqual(P._STATIC['own_fields'],['typesDict','speedPerSpell'])
 def test_live_and_cold_complete_nodes_and_JSON_shape(self):
  nodes=list(P._STATIC['nodes'].values())
  self.assertEqual(sum(r['kind']=='count'and not r['cold']for r in nodes),12)
  self.assertEqual(sum(r['kind']=='count'and r['cold']for r in nodes),4)
  self.assertEqual(sum(r['kind']=='publish'and not r['cold']for r in nodes),1)
  self.assertEqual(sum(r['kind']=='publish'and r['cold']for r in nodes),1)
  self.assertEqual(json.loads(json.dumps(P._STATIC['writers'])),P._STATIC['writers'])
  self.assertEqual({r['key']for r in nodes if r['kind']=='count'and not r['cold']}, {'CoreConst.Type.'+k for k in('Spell','Nature','Ice','Holy','Dark')})
  self.assertEqual(P._STATIC['slots'],{'Spell':18,'Nature':26,'Ice':28,'Holy':22,'Dark':25})
 def test_actual_named_parameter_protocol_and_key_tokens(self):
  m=json.loads((G/'host_contract.json').read_bytes())
  for key in('param_named','param_pos','param_modified','mutable_param_layout_authenticated','param_keys'):
   c=copy.deepcopy(m);c[key]={'speed':'luck'}if key=='param_keys'else False if key=='mutable_param_layout_authenticated'else'F64{{0}}'
   with self.subTest(key=key):
    with self.assertRaises(T.Unsupported):P.guard_contract(c)
 def test_producer_cold_alias_and_own_field_failclosed(self):
  m=json.loads((G/'host_contract.json').read_bytes())
  for section in P.SECTIONS:
   for method in('doCooldownEffect','onPrepare','getDescription','getAffectedItems','getTypes','hasType'):
    c=copy.deepcopy(m);c.setdefault(section,{})['foreign::'+method]={'args':[],'result':'void','cpp':'h.fake()'}
    with self.subTest(section=section,method=method):
     with self.assertRaises(T.Unsupported):P.guard_contract(c)
  for key in(P.OWNER+'::typesDict','item::typesDict'):
   c=copy.deepcopy(m);c['fields'][key]={'type':P.FAMILY,'cpp':'h.fake'}
   with self.assertRaises(T.Unsupported):P.guard_contract(c)
  for key in('gd_core/CoreItem.gd::getAffectedItems','item::getTypes','gd_core/CoreItem.gd::getTypes'):
   c=copy.deepcopy(m);c['calls'][key]={'args':[],'result':'item_array','cpp':'h.reenter_before_publication()'}
   with self.assertRaises(T.Unsupported):P.guard_contract(c)
  c=copy.deepcopy(m);c['entry_points']['getDescription']={'args':[],'result':'i64'}
  with self.assertRaises(T.Unsupported):P.guard_contract(c)
  c=copy.deepcopy(m);c['entry_points']['MethodShadow.Probe']={'method':'doCooldownEffect','args':[],'result':'void'}
  with self.assertRaises(T.Unsupported):P.guard_contract(c)
 def test_all_business_and_parent_tail_remain_Source(self):
  src=(F.NATIVE/P.OWNER).read_text(encoding='utf8')
  for phrase in('typesDict = countTypes(getAffectedItems())','giveLucky(typesDict[CoreConst.Type.Nature] * getP("luck"))','giveSpikes(typesDict[CoreConst.Type.Nature] * getP("spikes"))','giveBlock(typesDict[CoreConst.Type.Ice] * getBlock())','inflictCold(typesDict[CoreConst.Type.Ice] * getP("cold"))','stealRandomBuff(typesDict[CoreConst.Type.Dark])','onAfterEffectFinished()'):
   self.assertIn(phrase,src)
  text=Path(P.__file__).read_text(encoding='utf8')
  self.assertNotIn('rule_ultima_',text);self.assertEqual(P._STATIC['descriptor']['types'],[16,23])
  # Existing snapshot-at call type is emitted without nullable arithmetic.
  binding={'args':[],'result':'i64','cpp':'h.template rule_type_count_snapshot_at<26>({recv})'}
  value=T.Value('i64','call',[T.Value(P.FAMILY,'local',data='published')],{'key':'projection::ultima_count_at','receiver':True,'binding':binding})
  cfg=json.loads((G/'host_contract.json').read_bytes());lines,_=T.CppEmitter(cfg).expr(value,'');self.assertIn('rule_type_count_snapshot_at<26>','\n'.join(lines))

class UltimaExistingProgramTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=globals().get('_PROGRAM')
  if cls.p is None:raise unittest.SkipTest('Root existing Program factory pending;no new Program')
  cls.main=globals().get('_MAIN')or json.loads((G/'host_contract.json').read_bytes())
  cls.fragment=globals().get('_FRAGMENT')or P.make_fragment(cls.p,cls.main)
  cls.cfg=copy.deepcopy(cls.main);cls.cfg[P.POLICY]=cls.fragment[P.POLICY];cls.n=P.validate(cls.p,cls.cfg)
 def test_true_JSON_roundtrip_and_SourceNull_marker(self):
  self.assertEqual(json.loads(json.dumps(self.fragment)),self.fragment)
  self.assertEqual(P.field_candidate(self.p,self.cfg,P.FIELD)['initial_kind'],P.INITIAL_KIND)
  self.assertIsNone(P.field_candidate(self.p,self.cfg,'foreign::typesDict'))
  v=P.initializer(self.p,self.cfg,P.FIELD,P.FAMILY);self.assertEqual((v.type,v.op,v.data),(P.FAMILY,'constant','type_counts::Snapshot{}'))
  self.assertEqual(self.cfg[P.POLICY]['source_initial'],'SourceNull;unannotated var without initializer;not an allocated Dictionary')
 def lowerer(self,row,**changes):
  l=dict(owner=P.OWNER,leaf=P.OWNER,current_method=row['method'],locals={},program=self.p,contract=self.cfg,session=types.SimpleNamespace(_ultima_authenticated=True,_ultima_nodes=self.n))
  l.update(changes);return types.SimpleNamespace(**l)
 def test_only_original_live_nodes_cold_and_clones_reject(self):
  live=next(r for r in self.n['selected'].values()if not r['cold']);cold=next(r for r in self.n['selected'].values()if r['cold'])
  self.assertIs(P._scope(self.lowerer(live),live['node'],live['lower_path']),live)
  with self.assertRaises(T.Unsupported):P._scope(self.lowerer(cold),cold['node'],cold['lower_path'])
  with self.assertRaises(T.Unsupported):P._scope(self.lowerer(live),copy.deepcopy(live['node']),live['lower_path'])
  with self.assertRaises(T.Unsupported):P._scope(self.lowerer(live),live['node'],'$foreign')
  with self.assertRaises(T.Unsupported):P._scope(self.lowerer(live,locals={'typesDict':P.FAMILY}),live['node'],live['lower_path'])
 def test_off_missing_foreign_and_family_injection(self):
  for mode in('missing','off'):
   c=copy.deepcopy(self.cfg)
   if mode=='off':c[P.POLICY]['enabled']=False
   else:c.pop(P.POLICY)
   with self.assertRaises(T.Unsupported):P.validate(self.p,c)
  live=next(r for r in self.n['selected'].values()if not r['cold'])
  with self.assertRaises(T.Unsupported):P._scope(self.lowerer(live,owner=P.ITEM),live['node'],live['lower_path'])
  with self.assertRaises(T.Unsupported):P.initializer(self.p,self.cfg,P.FIELD,'item_dict')
 def test_full_AST_clone_and_Source_byte_drift(self):
  p=copy.copy(self.p);p.classes=dict(p.classes);p.classes[P.OWNER]=copy.deepcopy(p.classes[P.OWNER]);next(v for v in p.classes[P.OWNER].decl.vars if v.name=='typesDict').type_ann='Dictionary'
  with self.assertRaises(T.Unsupported):P.nodes(p)
  p=copy.copy(self.p);p.sources=dict(p.sources);p.sources[P.OWNER]+='\n# drift\n'
  with self.assertRaises(T.Unsupported):P.nodes(p)
 def test_complete_declaration_and_both_writers_preserved(self):
  self.assertEqual([r[0]for r in self.n['writers']],['onPrepare','getDescription'])
  self.assertIn(P.OWNER+'::getDescription',P.source_binding_inventory(self.p))
  p=copy.copy(self.p);p.by_tree={k:dict(v)for k,v in p.by_tree.items()};p.by_tree['gd_core_items']['CoreConst']=P.OWNER
  with self.assertRaises(T.Unsupported):P.nodes(p)
if __name__=='__main__':unittest.main()
