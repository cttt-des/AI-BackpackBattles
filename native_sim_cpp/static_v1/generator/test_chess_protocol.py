"""Joint selected-Parser/IR protocol checks. No Program/Compiler instance/DLL."""
import copy,json,sys,types,unittest
from pathlib import Path
import frontend as F
import typed_pass as T
import chess_source_policy as S
import chess_protocol_policy as P
G=Path(P.__file__).parent

def source_fixture():
 recipe=json.loads((F.RECIPE/'recipe.json').read_bytes());z=recipe['generator'];q=F.module('chess_protocol_test_patch',F.NATIVE/'tools/rebuild_native_1110.py');raw=q.apply_bound_patch((F.ROOT/z['repository_path']).read_bytes(),(F.RECIPE/z['patch']).read_bytes(),z)
 parser=types.ModuleType('chess_protocol_test_parser');parser.__file__=str(F.ROOT/z['repository_path']);sys.modules[parser.__name__]=parser;exec(compile(raw,parser.__file__,'exec'),parser.__dict__)
 adapt={x['path']:x for x in recipe['gd_adaptations']};classes={};sources={}
 for owner in S._STATIC['classes']:
  b=(F.NATIVE/owner).read_bytes();F.require(F.sha(b)==recipe['repository_gd_sha256'][owner],'raw Source preimage drift')
  if owner in adapt:z=adapt[owner];b=q.apply_bound_patch(b,(F.RECIPE/z['patch']).read_bytes(),z)
  sources[owner]=b.decode();classes[owner]=types.SimpleNamespace(decl=parser.Parser(parser.lex_gdscript(sources[owner],owner),owner).parse_class(),source=owner,key=owner,outer=None)
 def lineage(owner):
  if owner in S.PIECE_LEAVES:return[owner,S.PIECE,S.ITEM,S.CORE]
  if owner in(S.PIECE,S.BOARD):return[owner,S.ITEM,S.CORE]
  if owner==S.ITEM:return[owner,S.CORE]
  return[owner]
 def method(owner,method,start_at_base=False):
  for source in lineage(owner)[int(start_at_base):]:
   for fn in classes[source].decl.funcs:
    if fn.name==method:return source,fn
  return None
 def fields(owner):
  result={}
  for source in reversed(lineage(owner)):
   result.update({v.name:(source,v)for v in classes[source].decl.vars})
  return result
 p=types.SimpleNamespace(classes=classes,sources=sources,parser=parser,lineage=lineage,method=method,fields=fields,identities={})
 return p,P.original_nodes(p),S.original_nodes(p)

class ChessProtocolTextTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.main=json.loads((G/'host_contract.json').read_bytes());cls.p,cls.nodes,cls.authority=source_fixture()
 def row(self,tag):return next(r for r in self.nodes.values()if r['tag']==tag)
 def lowerer(self,row,**changes):
  c=copy.copy(self.main);c[P.POLICY]={'enabled':True};c[S.POLICY]={'enabled':True};c['views']=dict(c.get('views',{}),**P.VIEWS)
  session=types.SimpleNamespace(program=self.p,_chess_protocol_nodes=self.nodes,_chess_nodes=self.authority,host_calls=set());session.require_host_dependencies=lambda *a:None
  values=dict(program=self.p,owner=row['owner'],leaf=S.PIECE_LEAVES[0]if row['owner']==S.PIECE else row['owner'],current_method=row['method'],locals={},fields={},contract=c,session=session,require_phase=lambda *a:None,used_fields={S.CORE+'::inventory':P._STATIC['inventory_field']})
  values.update(changes);return types.SimpleNamespace(**values)
 def test_raw_normalized_guard_static_and_actual_node_inventory(self):
  P.guard_contract(self.main);P.guard_contract(T.normalize_contract(self.main));P.check_static()
  self.assertEqual(set(self.nodes),set(P._STATIC['nodes']))
  for key,row in self.nodes.items():self.assertEqual(P.digest(row['node']),P._STATIC['nodes'][key]['ast'])
  self.assertEqual(set(self.authority),set(S._STATIC['nodes']))
  self.assertEqual({r['tag']for r in self.authority.values()},{'white_name','state_is_vector','foreign_pieceColor','foreign_numCaptures'})
  self.assertEqual(json.loads(json.dumps(P._STATIC)),P._STATIC)
 def test_both_policies_tables_helpers_aliases_and_private_types(self):
  c=copy.deepcopy(self.main);c['entry_points'].update(P.ENTRIES);c['helper_signatures'].update(P.HELPERS);c[P.POLICY]={'enabled':True};c[S.POLICY]={'enabled':True}
  P.guard_contract(c);S.guard_contract(c)
  for section,key in(('entry_points','chessOnPieceCaptured'),('entry_points','chessOnStateChangedCell'),('helper_signatures',S.PIECE+'::doCapturingEffect')):
   x=copy.deepcopy(c);x[section][key]['result']='event'
   with self.assertRaises(T.Unsupported):P.guard_contract(x)
  for section in S.SECTIONS:
   x=copy.deepcopy(self.main);x.setdefault(section,{})['foreignChessAlias']={'args':[P.CELL],'result':'void','cpp':'h.rule_chess_piece_moved({arg0}, {arg0})'}
   with self.assertRaises(T.Unsupported):P.guard_contract(x)
  for policy in(P.POLICY,S.POLICY):
   x=copy.deepcopy(c);x[policy]['enabled']=False
   with self.assertRaises(T.Unsupported):S.guard_contract(x)
 def test_all_exact_scopes_clone_foreign_path_shadow_off(self):
  for row in self.nodes.values():
   l=self.lowerer(row);P._scope(l,row['node'],row['path'])
   for changes in({'owner':S.CORE},{'leaf':'foreign'},{'current_method':'foreign'},{'locals':{'ChessPiece':'item'}}):
    with self.assertRaises(T.Unsupported):P._scope(self.lowerer(row,**changes),row['node'],row['path'])
   with self.assertRaises(T.Unsupported):P._scope(l,copy.deepcopy(row['node']),row['path'])
   with self.assertRaises(T.Unsupported):P._scope(l,row['node'],'$moved')
   for policy in(P.POLICY,S.POLICY):
    l=self.lowerer(row);l.contract[policy]['enabled']=False
    with self.assertRaises(T.Unsupported):P._scope(l,row['node'],row['path'])
   self.assertEqual(P.preanalysis_expression_path(self.lowerer(row),row['node']),row['path'])
 def test_private_helper_field_write_alias_and_exact_dependency_entry(self):
  c=copy.deepcopy(self.main);c['attributes']['item::foreign']={'type':'i64','cpp':'I64{0}','write':{'cpp':'h.rule_chess_piece_moved(self, {})'}}
  with self.assertRaises(T.Unsupported):P.guard_contract(c)
  row=P.ENTRIES['chessOnStateChangedCell'];cfg=copy.copy(self.main);cfg[P.POLICY]={'enabled':True};cfg[S.POLICY]={'enabled':True}
  self.assertTrue(P.dependency_entry(cfg,'chessOnStateChangedCell',row));self.assertFalse(P.dependency_entry(cfg,'foreign',row))
  with self.assertRaises(T.Unsupported):P.dependency_entry(cfg,'chessOnStateChangedCell',dict(row,args=['i64']))

 def test_foreign_calls_true_tags_and_argument_receiver_order(self):
  for row in self.nodes.values():
   if not row['tag'].startswith('foreign_'):continue
   node=row['node'];l=self.lowerer(row);expected=P.FOREIGN[row['tag'][len('foreign_'):]][0];trace=[]
   def expr(n,path):
    trace.append(path)
    if n is node.callee.recv:return T.Value('item','local',data='receiver')
    i=next(i for i,v in enumerate(node.args)if v is n);return T.Value(expected[i],'local',data='arg'+str(i))
   l.expr=expr;value=P.lower(l,node,row['path']);self.assertEqual(value.type,P.FOREIGN[row['tag'][len('foreign_'):]][1])
   if expected:self.assertEqual(T.evaluation_indices(value),list(range(1,len(expected)+1))+[0]);self.assertTrue(trace[-1].endswith('.recv'))
   lines,_=T.CppEmitter(l.contract).expr(value,'');self.assertIn('rule_chess_','\n'.join(lines))
 def test_dead_values_preserve_calls_and_descriptor_lookup_order(self):
  for row in self.nodes.values():
   tag=row['tag'];l=self.lowerer(row);trace=[]
   if tag=='dead_descriptors':
    l.expr=lambda n,path:(trace.append(n.args[0].val)or T.Value('descriptor','local',data='desc'))
    projected=P.lower_statement(l,row['node'],row['path']);self.assertEqual(len(projected),6);self.assertEqual(trace,[n.args[0].val for n in row['node'].val.elems]);self.assertEqual([s['op']for s in projected],['eval']*6)
   if tag in('null_pair_local','null_item_local','null_pair_return','dead_event_return'):
    projected=P.lower_statement(l,row['node'],row['path']);self.assertIsInstance(projected,list)
    self.assertNotIn('Event0',str(projected));T.CppEmitter(l.contract).statements(projected)
  row=next(r for r in self.nodes.values()if r['tag']=='dead_event_var'and r['owner']==S.PIECE);l=self.lowerer(row)
  l.expr=lambda n,path:T.Value('item','local',data='victim');requests=[]
  def compile_request(*args,**kwargs):requests.append((args,kwargs));return{'cpp_name':'capture_effect_request_spy','result':'void'}
  l.session.compile=compile_request
  projected=P.lower_statement(l,row['node'],row['path']);self.assertEqual(projected[0]['op'],'eval');self.assertTrue(requests[0][1]['discard_return'])
 def test_loop_capture_range_and_nearest_control_no_fakeI64(self):
  for tag,typ in(('for_cells',P.CELLS),('for_tiles',P.TILES),('for_range',P.RANGE)):
   row=self.row(tag);l=self.lowerer(row);value=T.Value(typ,'local',data='sequence');view=P.iteration_view(l,row['node'],row['path'],value)
   self.assertEqual(view['element'],'i64'if tag=='for_range'else P.CELL)
   if tag=='for_cells':self.assertTrue(view['chess_array_capture'])
  row=self.row('control');loop=self.row('for_range');l=self.lowerer(row)
  with self.assertRaises(T.Unsupported):P.authorize_control(l,row['node'],row['path'])
  with P.loop_scope(l,loop['node'],loop['path'],T.Value(P.RANGE,'local',data='range')):self.assertTrue(P.authorize_control(l,row['node'],row['path']))
  self.assertEqual(l._chess_protocol_loop_stack,())
  self.assertNotIn(P.CELL,T.NUMERIC);self.assertNotIn(P.CELLS,T.DICT_FAMILIES)
 def test_state_specialization_and_cell_arithmetic_tags(self):
  row=self.row('state_if');l=self.lowerer(row,locals={'state':'bool'});paths=[];l.statements=lambda body,path,**kw:(paths.append(path)or[{'op':'return','value':None}])
  self.assertEqual(P.lower_statement(l,row['node'],row['path'])[0]['op'],'return');self.assertEqual(paths,[row['path']+'.else'])
  row=self.row('null_captured');l=self.lowerer(row,locals={'state':P.CELL});self.assertEqual(P.lower(l,row['node'],row['path']).data,False)
  row=self.row('state_kind');l=self.lowerer(row,locals={'state':P.CELL});self.assertIn('is_vector',P.lower(l,row['node'],row['path']).data['binding']['cpp'])
  for row in self.nodes.values():
   if row['tag']not in('cell_add','cell_sub','cell_mul','cell_div'):continue
   l=self.lowerer(row);node=row['node'];l.expr=lambda n,path:T.Value('i64'if row['tag']=='cell_mul'and n is node.left else'f64'if row['tag']=='cell_div'and n is node.right else P.CELL,'local',data='arg')
   self.assertEqual(P.lower(l,node,row['path']).type,P.CELL)
 def test_Core_BlackRook_original_loop_transport_delta(self):
  fn=self.p.method(S.CORE,'changeAllItemsCritRate')[1]
  l=T.Lowerer(self.p,S.CORE,self.main);l.leaf=P.CORE_SOURCE_BRIDGE['leaf'];l.current_method=fn.name;l.locals['amount']='f64';l.session=types.SimpleNamespace(program=self.p,_chess_protocol_nodes=self.nodes,_chess_nodes=self.authority)
  ir=l.statements(fn.body,'$.body');cpp='\n'.join(T.CppEmitter(self.main).statements(ir))
  self.assertEqual(ir[0]['op'],'for_view');self.assertEqual(ir[0]['sequence'].type,'item_view');self.assertEqual(ir[0]['body'][0]['op'],'if')
  self.assertIn('h.rule_inventory_items(',cpp);self.assertIn('h.rule_can_be_empowered(',cpp);self.assertIn('h.template rule_more_change_crit_chance<true>',cpp);self.assertIn('const F64',cpp)
  self.assertLess(cpp.index('v_amount'),cpp.index('h.template rule_more_change_crit_chance<true>'))
 def test_Core_BlackRook_exact_gate_and_contract_delta(self):
  from unittest.mock import patch
  b=P.CORE_SOURCE_BRIDGE;c=copy.deepcopy(self.main);c[P.POLICY]={'enabled':True};c[S.POLICY]={'enabled':True};fn=self.p.method(S.CORE,b['method'])[1]
  session=types.SimpleNamespace(program=self.p,contract=c)
  # Only full immutable Program validation is an exterior port here;actual
  # Parser Source/AST/MRO/object identity and all config guards remain real.
  with patch.object(P,'validate',return_value=None)as full_program_port:
   self.assertTrue(P.core_method_allowed(session,b['leaf'],S.CORE,b['method'],['f64'],fn));self.assertEqual(full_program_port.call_count,1)
   self.assertFalse(P.core_method_allowed(session,b['leaf'],S.CORE,'foreign',[],fn))
   for leaf,args,node in(('foreign',['f64'],fn),(b['leaf'],['i64'],fn),(b['leaf'],['bool'],fn),(b['leaf'],['null'],fn),(b['leaf'],['f64'],copy.deepcopy(fn))):
    with self.assertRaises(T.Unsupported):P.core_method_allowed(session,leaf,S.CORE,b['method'],args,node)
   for policy in(P.POLICY,S.POLICY):
    for missing in(False,True):
     bad=copy.deepcopy(c)
     if missing:bad.pop(policy)
     else:bad[policy]['enabled']=False
     with self.assertRaises(T.Unsupported):P.core_method_allowed(types.SimpleNamespace(program=self.p,contract=bad),b['leaf'],S.CORE,b['method'],['f64'],fn)
  P.guard_contract(c);P.guard_contract(T.normalize_contract(c))
  for section,key,row in b['rows']:
   bad=copy.deepcopy(c)
   if section=='calls':
    changed=bad[section][key]
    if isinstance(changed,list):changed[1]['cpp']='h.fake({recv})'
    else:changed['cpp']='h.fake({recv})'
   else:bad[section][key]['result']='i64'
   with self.assertRaises(T.Unsupported):P.guard_contract(bad)
  for key in b['runtime_dependencies']:
   bad=copy.deepcopy(c);bad.setdefault('runtime_table_dependencies',{})[key]={'dispatch_mode':'foreign'}
   with self.assertRaises(T.Unsupported):P.guard_contract(bad)
  bad=copy.deepcopy(c);bad['source_bindings'][b['source_binding_key']]['method_ast_sha256']='0'*64
  with self.assertRaises(T.Unsupported):P.guard_contract(bad)
  bad=copy.deepcopy(c);bad['calls'][S.CORE+'::'+b['method']]={'args':['f64'],'result':'void','cpp':'h.skip({self})'}
  with self.assertRaises(T.Unsupported):P.guard_contract(bad)
  self.assertEqual(json.loads(json.dumps(b)),b)

 def test_real_Parser_and_Lowerer_nested_receiver_authority_delta(self):
  # Uses actual T._expr receiver path and C.helper_arguments code,without a
  # Compiler instance or Program. Only the helper result is an exterior port.
  import compile_rules as C
  for method,outer_name,local in(('onPrepare','push_back','item'),('capture','erase','eliminatedPiece')):
   fn=self.p.method(S.BOARD,method)[1];outer,walk_path=next((n,p)for n,p,_ in F.walk(fn)if type(n).__name__=='CallExpr'and type(n.callee).__name__=='AttrExpr'and n.callee.attr==outer_name and name_of(n.callee.recv)=='getPiecesForColor')
   inner=outer.callee.recv;field=inner.args[0];row=next(r for r in self.authority.values()if r['node']is field)
   cfg=copy.copy(self.main);cfg[S.POLICY]={'enabled':True};session=types.SimpleNamespace(program=self.p,_chess_nodes=self.authority,host_calls=set(),contract=cfg,is_unused_null_formal=lambda *a:False);session.require_host_dependencies=lambda *a:None
   l=T.Lowerer(self.p,S.BOARD,cfg);l.leaf=S.BOARD;l.current_method=method;l.session=session;l.locals[local]='item'
   original_expr=l.expr;seen=[]
   def expr(n,path):
    if n is inner:
     target=self.p.method(S.BOARD,'getPiecesForColor');values=C.Compiler.helper_arguments(session,l,target[1],S.BOARD+'::getPiecesForColor',inner.args,path);self.assertEqual(values[0].type,'i64');return T.Value('item_array','local',data='active')
    if n is field:seen.append(path);return S.lower(l,n,path)
    return original_expr(n,path)
   l.expr=expr;value=T.Lowerer._expr(l,outer,P.path_of(walk_path));self.assertEqual(value.type,'void');self.assertEqual(len(seen),1);self.assertEqual(S.lower_path(seen[0]),row['path'])
  self.assertEqual(len(self.authority),9)

def name_of(node):return F.symbol_path(node.callee)if type(node).__name__=='CallExpr'else None

class ChessProtocolExistingProgramTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=globals().get('_PROGRAM')
  if cls.p is None:raise unittest.SkipTest('Root existingProgram and actual shared hooks required;no F.load')
  cls.main=globals().get('_MAIN')or json.loads((G/'host_contract.json').read_bytes());cls.fragment=globals().get('_FRAGMENT')or P.make_fragment(cls.p,cls.main)
 def test_actual_factory_JSON_and_Source_nodes(self):self.assertEqual(json.loads(json.dumps(self.fragment)),self.fragment);P.nodes(self.p)
if __name__=='__main__':unittest.main()
