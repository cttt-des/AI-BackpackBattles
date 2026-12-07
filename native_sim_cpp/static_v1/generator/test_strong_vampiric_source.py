"""Bounded checks;ExistingProgramTests run only by Root's existing Program."""
import ast,copy,json,unittest
from pathlib import Path
from types import SimpleNamespace
import frontend as F
import typed_pass as T
import strong_vampiric_source_policy as P
_PROGRAM=None

def main():return json.loads((Path(__file__).parent/'host_contract.json').read_bytes())

class TextTests(unittest.TestCase):
 def test_actual_main_raw_and_normalized_rows(self):
  c=main();P.guard_contract(c);P.guard_contract(T.normalize_contract(copy.deepcopy(c)));P.check_static()
 def test_canonical_missing_and_altered_producer(self):
  for section,key,_ in P._STATIC['rows']:
   if section=='literal_methods' and key=='descriptor::getP':
    for value in(None,{'args':[],'result':'f64','cpp':'h.fake_parameter()'}):
     c=main()
     if value is None:c[section].pop(key)
     else:c[section][key]=value
     with self.assertRaises(T.Unsupported):P.guard_contract(c)
    break
  else:self.fail('actual getP producer inventory missing')
 def test_foreign_bare_qualified_and_entry_alias(self):
  for section,key,row in(
   ('calls','foreign::onLifestealTimeout',{'args':[],'result':'void','cpp':'h.fake()'}),
   ('calls','lifestealGiven.push_back',{'args':['f64'],'result':'void','cpp':'h.fake()'}),
   ('entry_points','fake_timeout',{'method':'onLifestealTimeout','owner':'foreign','args':[]}),
   ('runtime_table_dependencies','foreign::onLifestealTimeout',{'source_method':P.OWNER+'::onLifestealTimeout','entries':['fake']}),
   ('attributes',P.FIELD,{'type':P.FAMILY,'storage':'host','cpp':'h.fake()'}),
   ('fields',P.CUR,{'type':'f64','storage':'host','cpp':'h.fake()'})):
   c=main();c.setdefault(section,{})[key]=row
   with self.assertRaises(T.Unsupported):P.guard_contract(c)
 def test_parameter_and_array_protocol_injection(self):
  for key,value in(('param_keys',{'lifesteal':'dur'}),('param_named','F64{0}'),('mutable_param_layout_authenticated',1)):
   c=main();c[key]=value
   with self.assertRaises(T.Unsupported):P.guard_contract(c)
  c=main();c.setdefault('typed_arrays',{}).setdefault('fields',{})[P.FIELD]={'element':'i64'}
  with self.assertRaises(T.Unsupported):P.guard_contract(c)
 def test_private_schema_off_missing_wrong_field(self):
  for proof in({}, {'enabled':False},{'enabled':True,'owner':P.OWNER,'field':'foreign','family':P.FAMILY,'cpp':P.CPP,'source_universe_sha256':P._STATIC['universe']}):
   with self.assertRaises(T.Unsupported):P.cpp_schema({P.POLICY:proof})
  c={P.POLICY:{'enabled':True,'owner':P.OWNER,'field':P.FIELD,'family':P.FAMILY,'cpp':P.CPP,'source_universe_sha256':P._STATIC['universe']}}
  self.assertEqual(P.cpp_schema(c),P.CPP)
 def test_path_namespace_and_no_substring_capture(self):
  self.assertEqual(P.lower_path('$.body[0].branches[2][0].right.expr'),'$.body[0].branches[2].condition.right.expr')
  self.assertEqual(P.lower_path('$.body[0].branches[2][1][0]'),'$.body[0].branches[2].body[0]')
  # Actual frontend dataclasses are parser-owned;an unrelated local spelling
  # must not be intercepted by an arbitrary substring scan.
  IdentExpr=type('IdentExpr',(),{})
  n=IdentExpr();n.name='lifestealGiven_note'
  self.assertFalse(P.touches(n))
  n.name='lifestealGiven'
  self.assertIsNone(P.lower(SimpleNamespace(owner=P.OWNER),n,'$.receiver'))
 def test_components_preserve_empty_null_and_no_leaf_rewrite(self):
  h=(Path(__file__).parent/'strong_vampiric_source_types.hpp').read_text()
  a=(Path(__file__).parent/'strong_vampiric_source_atoms.inc').read_text()
  self.assertIn('numeric::sub(current,oldest.value)',h)
  self.assertIn(': F64{0.0}',h)
  self.assertIn('std::bit_cast<I64>(value)',h)
  self.assertNotIn('rule_heal',a);self.assertNotIn('0.35',a)

class ExistingProgramTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  if _PROGRAM is None:raise unittest.SkipTest('Root must inject existing Program;no implicit F.load')
  cls.p=_PROGRAM
 def test_factory_json_and_exact_source_nodes(self):
  c=main();fragment=P.make_fragment(self.p,c);c[P.POLICY]=fragment[P.POLICY]
  c=json.loads(json.dumps(c));found=P.validate(self.p,c)
  self.assertEqual(set(found),{'clear','push','subpop'})
  self.assertEqual(P.initial_metadata(self.p,c,P.FIELD)['initial_kind'],'Array')
  self.assertEqual(P.initializer(self.p,c,P.FIELD,P.FAMILY).type,P.FAMILY)
 def test_source_mutation_and_missing_proof_fail(self):
  c=main();c[P.POLICY]=P.make_policy(self.p,c)
  for proof in(None,{'enabled':False}):
   altered=copy.deepcopy(c)
   if proof is None:altered.pop(P.POLICY)
   else:altered[P.POLICY]=proof
   with self.assertRaises(T.Unsupported):P.validate(self.p,altered)
  fn=self.p.method(P.OWNER,'onLifestealTimeout')[1]
  old=fn.body[0].op
  try:
   fn.body[0].op='+='
   with self.assertRaises(T.Unsupported):P.nodes(self.p)
  finally:fn.body[0].op=old
 def test_three_statement_ir_order_and_foreign_slot_rejected(self):
  c=main();c[P.POLICY]=P.make_policy(self.p,c);nodes=P.validate(self.p,c)
  for tag,node in nodes.items():
   trace=[];bindings={P.FIELD:{'type':P.FAMILY},P.CUR:{'type':'f64'}}
   session=SimpleNamespace(program=self.p,automatic_scalar_state=True,_strong_vampiric_nodes=nodes,
    scalar_binding=lambda leaf,key:bindings[key],require_host_dependencies=lambda *a:None,host_calls=set())
   lower=SimpleNamespace(owner=P.OWNER,leaf=P.OWNER,locals={},program=self.p,contract=c,session=session,
    current_method=P.PATHS[tag][0],used_fields={},require_phase=lambda *a:None)
   def expr(n,path):
    symbol=F.symbol_path(n);trace.append(symbol)
    if symbol=='amount':return T.Value('f64','local',data='amount')
    key=P.FIELD if symbol=='lifestealGiven'else P.CUR
    # Match the actual SourceLowerer normalization for the frozen float annotation.
    lower.used_fields[key]=dict(bindings[key])
    if key==P.CUR:lower.used_fields[key]['annotation_scalar']='f64'
    return T.Value(bindings[key]['type'],'field',data=key)
   lower.expr=expr
   result=P.lower_statement(lower,node,P.PATHS[tag][1]);self.assertEqual(len(result),1)
   self.assertEqual(trace,{'clear':['lifestealGiven'],'push':['amount','lifestealGiven'],'subpop':['curLifesteal','lifestealGiven']}[tag])
   self.assertEqual(result[0]['op'],'assign'if tag=='subpop'else'eval')
   with self.assertRaises(T.Unsupported):P.lower_statement(lower,node,P.PATHS[tag][1]+'.wrong')
   lower.leaf='foreign'
   with self.assertRaises(T.Unsupported):P.lower_statement(lower,node,P.PATHS[tag][1])
  self.assertIsNone(P.field_candidate(self.p,c,'foreign::lifestealGiven'))

if __name__=='__main__':unittest.main()
