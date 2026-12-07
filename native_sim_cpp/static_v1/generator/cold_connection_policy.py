"""Five REAL Node registrations unobserved by the sealed fresh public CABI.

Not a builtin::connect no-op binding and never CoreEventBus projection.
"""
import copy
import json
from pathlib import Path
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

POLICY='cold_connection_projection'
DOMAIN='sealed_fresh_cabi_five_unobserved_Node_dropped_registrations'
CORE='gd_core/CoreItem.gd'
ITEM='gd_core_items/Item.gd'
UNIVERSE='6cccf196a7abb1192a751f88e3da657d329ba30873c404d558b3aa84dc13fe0c'
NODE_INVENTORY='6ff3833ce348b0c753b1f44d75b51a6967916236914331f8dffb8a6f905665a6'
STATEMENT='28d55a88fb30843b4948ac7854ed0888d4288aa051572d0d25b69e094adbd328'
ENTRY={'args':[],'result':'void'}
NODE_NAMES=frozenset(('connect','disconnect','is_connected','emit_signal',
 'get_signal_connection_list','get_incoming_connections','get_signal_list','has_signal'))
EXACT_ROWS=[{'kind': 5, 'source': 'gd_core_items/Exclusive/AmuletUnidentified.gd', 'source_sha256': '82b2b936b5d4b4c6a91189cda70c774982d5c27075deb0ac8c2f049bf489abae', 'class_ast_sha256': '46ba54f58c2cb6e9f2579f973f98fea6e83002f3d4c0c4f736983ff98dcb8fc3', 'MRO': ['gd_core_items/Exclusive/AmuletUnidentified.gd', 'gd_core_items/Item.gd', 'gd_core/CoreItem.gd'], 'method_ast_sha256': 'f6d0d9cc09133bff81dd1d1af3ae8258c5d20aca7b83c9a525e36855b32b1baf', 'statement_path': '$.body[1]', 'statement_ast_sha256': '28d55a88fb30843b4948ac7854ed0888d4288aa051572d0d25b69e094adbd328', 'statement_ast': {'node': 'ExprStmt', 'expr': {'node': 'CallExpr', 'callee': {'node': 'IdentExpr', 'name': 'connect'}, 'args': [{'node': 'LitExpr', 'kind': 'str', 'val': 'dropped'}, {'node': 'IdentExpr', 'name': 'self'}, {'node': 'LitExpr', 'kind': 'str', 'val': 'onDropped'}]}}, 'frozen_cpp': {'path': 'native_sim_cpp/versions/1.1.10/gen/shards/shard_10.cpp', 'marker': 'gd::GdVal Gd__gd_core_items__Exclusive__AmuletUnidentified::fn__readyInit(', 'file_sha256': '996b0d01c231d6a1d3021d9bb07f3a7fb89cf8551cd58840b3672114c3c38d8e', 'function_sha256': '388fbbcf602080858d0aa1204ef010af2a252472c62bcf3503de201db4366794'}}, {'kind': 233, 'source': 'gd_core_items/Exclusive/Hypercube.gd', 'source_sha256': 'aa66e4265836cd9809a5af595005bf11d777b8380ac22c3a0d699c1c3db77560', 'class_ast_sha256': '9b00cab437ef35f05e493b2ebafd668d6a398acaa506126b627d8c58d1406904', 'MRO': ['gd_core_items/Exclusive/Hypercube.gd', 'gd_core_items/Item.gd', 'gd_core/CoreItem.gd'], 'method_ast_sha256': 'f6d0d9cc09133bff81dd1d1af3ae8258c5d20aca7b83c9a525e36855b32b1baf', 'statement_path': '$.body[1]', 'statement_ast_sha256': '28d55a88fb30843b4948ac7854ed0888d4288aa051572d0d25b69e094adbd328', 'statement_ast': {'node': 'ExprStmt', 'expr': {'node': 'CallExpr', 'callee': {'node': 'IdentExpr', 'name': 'connect'}, 'args': [{'node': 'LitExpr', 'kind': 'str', 'val': 'dropped'}, {'node': 'IdentExpr', 'name': 'self'}, {'node': 'LitExpr', 'kind': 'str', 'val': 'onDropped'}]}}, 'frozen_cpp': {'path': 'native_sim_cpp/versions/1.1.10/gen/shards/shard_11.cpp', 'marker': 'gd::GdVal Gd__gd_core_items__Exclusive__Hypercube::fn__readyInit(', 'file_sha256': '9ef9f3312ff63f98ddaaca62709181d489a0801e2004bedb64186ec9f0a8144e', 'function_sha256': '086188bd4c3360d8aae047ddd364fda11b503e8753b5d47aa2997dca479a5ad5'}}, {'kind': 262, 'source': 'gd_core_items/Exclusive/Lootbox.gd', 'source_sha256': '59917fc55dfd910d0dc68eb7902ab99b0337716ef9a5e8f54f9840d55f82608f', 'class_ast_sha256': '928a4523f81f815a88a0d3a4210f86ee60277115f5852d6f4122ae7202fba361', 'MRO': ['gd_core_items/Exclusive/Lootbox.gd', 'gd_core_items/Item.gd', 'gd_core/CoreItem.gd'], 'method_ast_sha256': '94fec2825a2c5c588578f9fc8cccf870610c44cda3c382527d8c624e01b0a35f', 'statement_path': '$.body[2]', 'statement_ast_sha256': '28d55a88fb30843b4948ac7854ed0888d4288aa051572d0d25b69e094adbd328', 'statement_ast': {'node': 'ExprStmt', 'expr': {'node': 'CallExpr', 'callee': {'node': 'IdentExpr', 'name': 'connect'}, 'args': [{'node': 'LitExpr', 'kind': 'str', 'val': 'dropped'}, {'node': 'IdentExpr', 'name': 'self'}, {'node': 'LitExpr', 'kind': 'str', 'val': 'onDropped'}]}}, 'frozen_cpp': {'path': 'native_sim_cpp/versions/1.1.10/gen/shards/shard_03.cpp', 'marker': 'gd::GdVal Gd__gd_core_items__Exclusive__Lootbox::fn__readyInit(', 'file_sha256': '963429b82c200074fbb0bee67c81b27890f500c65358f91821bdfa0f94a3f42b', 'function_sha256': '9559f440d0a81e3fabe10d490ad8b4a0cce2ee9972cc1a5597227506f9f49f13'}}, {'kind': 411, 'source': 'gd_core_items/Exclusive/Snowman.gd', 'source_sha256': 'e1b96e9e38a26ce003c15b25989240d75d03e14907e7cc8f0f91224ab7d3faa5', 'class_ast_sha256': 'ac536f48cbaa5b258a9b06ef5f4d3e5131bd8e88ae82d8708ef94a0dec279b9b', 'MRO': ['gd_core_items/Exclusive/Snowman.gd', 'gd_core_items/Item.gd', 'gd_core/CoreItem.gd'], 'method_ast_sha256': 'f1d2f8b92c39eae585a6583c489a8448bfacf0750351b830850d55f51b298500', 'statement_path': '$.body[2]', 'statement_ast_sha256': '28d55a88fb30843b4948ac7854ed0888d4288aa051572d0d25b69e094adbd328', 'statement_ast': {'node': 'ExprStmt', 'expr': {'node': 'CallExpr', 'callee': {'node': 'IdentExpr', 'name': 'connect'}, 'args': [{'node': 'LitExpr', 'kind': 'str', 'val': 'dropped'}, {'node': 'IdentExpr', 'name': 'self'}, {'node': 'LitExpr', 'kind': 'str', 'val': 'onDropped'}]}}, 'frozen_cpp': {'path': 'native_sim_cpp/versions/1.1.10/gen/shards/shard_09.cpp', 'marker': 'gd::GdVal Gd__gd_core_items__Exclusive__Snowman::fn__readyInit(', 'file_sha256': '8f9c79ea334aa66daf14db4de92d38790e693c1fb171d42ed08250d7183809cc', 'function_sha256': 'e3c0c2db018597d70f3da5bd8118c72272ce6d8b3f22b153df1543eb9840e9d2'}}, {'kind': 484, 'source': 'gd_core_items/Exclusive/UnidentifiedSkill.gd', 'source_sha256': '2a2baf1b643d4ee3cf0eeae73f329690e14dd5706cff9448448333acdd744793', 'class_ast_sha256': 'ee013bd3e0d918454bc8d5aa2d8c256b89bad61e90051e125daf0dd906cfbcc9', 'MRO': ['gd_core_items/Exclusive/UnidentifiedSkill.gd', 'gd_core_items/Item.gd', 'gd_core/CoreItem.gd'], 'method_ast_sha256': 'c408d65a3265263af909f31888e414c7de6e6cf63c479272a6d45751ad77264e', 'statement_path': '$.body[1]', 'statement_ast_sha256': '28d55a88fb30843b4948ac7854ed0888d4288aa051572d0d25b69e094adbd328', 'statement_ast': {'node': 'ExprStmt', 'expr': {'node': 'CallExpr', 'callee': {'node': 'IdentExpr', 'name': 'connect'}, 'args': [{'node': 'LitExpr', 'kind': 'str', 'val': 'dropped'}, {'node': 'IdentExpr', 'name': 'self'}, {'node': 'LitExpr', 'kind': 'str', 'val': 'onDropped'}]}}, 'frozen_cpp': {'path': 'native_sim_cpp/versions/1.1.10/gen/shards/shard_12.cpp', 'marker': 'gd::GdVal Gd__gd_core_items__Exclusive__UnidentifiedSkill::fn__readyInit(', 'file_sha256': '5a2f758498a2cce592d43e53c4ee8f4a9bc71b500a917c22f714cc3f057f9a34', 'function_sha256': 'a4e1ab7b2d28cd22c2e242c990edf7e6e0e1f58fea00a5cfebd3fbd1d08b2577'}}] # populated from independently sealed actual Source/CPP rows
COMMON_FROZEN={'backpack_native/gd_core_runtime.json': '850d14676efdc5b17f2fc0d8bcac2c1e4a7cf9b40c456ff48c6d9d082adfda4e', 'native_sim_cpp/static_v1/runtime/abi.hpp': '17fb9186e849add3f00b8ac17c7dc93d4c96bdbf5522a130d498dca98df2505e', 'native_sim_cpp/static_v1/runtime/assembly_oracle.hpp': 'e53b1493222d4b778aff620e31840c8c542b69226db97e91cf522d84a71127f7', 'native_sim_cpp/versions/1.1.10/engine_wrapper.cpp': 'e79389c751de59867441d19ef42c54cf67b4f00c38f34d5929f8c2bea5c0fac5', 'native_sim_cpp/versions/1.1.10/gd_rt.cpp': '4b1ed4ea1fff8b3fd4d4d9d20fcb95ff7bf50f7ee5da2dfe422ed3aa86e76167', 'native_sim_cpp/versions/1.1.10/gd_rt.hpp': '06fa03f13b844179debf66160dae988a4632b3a8f1dbd256204ddb8561b357f1', 'native_sim_cpp/versions/1.1.10/gen/shards/shard_03.cpp': '963429b82c200074fbb0bee67c81b27890f500c65358f91821bdfa0f94a3f42b', 'native_sim_cpp/versions/1.1.10/gen/shards/shard_09.cpp': '8f9c79ea334aa66daf14db4de92d38790e693c1fb171d42ed08250d7183809cc', 'native_sim_cpp/versions/1.1.10/gen/shards/shard_10.cpp': '996b0d01c231d6a1d3021d9bb07f3a7fb89cf8551cd58840b3672114c3c38d8e', 'native_sim_cpp/versions/1.1.10/gen/shards/shard_11.cpp': '9ef9f3312ff63f98ddaaca62709181d489a0801e2004bedb64186ec9f0a8144e', 'native_sim_cpp/versions/1.1.10/gen/shards/shard_12.cpp': '5a2f758498a2cce592d43e53c4ee8f4a9bc71b500a917c22f714cc3f057f9a34', 'native_sim_cpp/versions/1.1.10/native_inline_dispatch.hpp': '1df5501470b221ce4d6b0b32e11ae24bc9af869005f010919ebef42e47676f15'} # immutable actual reference/interface bytes,not a self-report
BASE_ROWS={'gd_core_items/Item.gd': ['4aeeab99c134462ba5abc80157ee7b676a17c644f1993d86dcd6c14f6300217e', 'f69432a18bb9bfb49825794377e993299848e45a989be20df4c201fcc428b972'], 'gd_core/CoreItem.gd': ['c7bd691b0e9236455b3567ce7287765d85e00f66b9bdcb20787759ead8f2277e', '4707dc95d98f6a6a9045cfbcd87acc872f2d85ee57e11275af57dad9fb0f2b23'], 'gd_core/Item.gd': ['d4faa2067b7a8eb0908858188d5343efbb57f6105e0ee67882973bb0f586fd0b', '6e1b33a7cbefd0af868bc98f9c550eb5d71131f2630b9c2feddb12fbde4b6efc']}
REFERENCE_IDENTITIES={'recipe_sha256': 'a86b0a56e25929e07fd42bf6f25a3b899dc7b446e079c8592c3227a66de71003', 'parser_effective_sha256': 'fdc56fd699aca95d38eed5f7b959c3201e8da122b43bf0ec2b34895b708e8b04', 'target_dll_sha256': '3539cf4415f7f96053a3635417354801e5e9076b77a8cf67c92149bbc66920a5'}
COLD_REFERENCE_SHA='3f88dd4216bc669bd01d593c448158cf9c5dbffbe3c53c23b1f914e10772928b'
FUNCTIONS=(
 ('native_sim_cpp/versions/1.1.10/gd_rt.cpp','GdVal call_method('),
 ('native_sim_cpp/versions/1.1.10/gd_rt.cpp','void GdObj::connect_signal('),
 ('native_sim_cpp/versions/1.1.10/gd_rt.cpp','void GdObj::disconnect_signal('),
 ('native_sim_cpp/versions/1.1.10/gd_rt.cpp','bool GdObj::is_connected_signal('),
 ('native_sim_cpp/versions/1.1.10/gd_rt.cpp','void GdObj::emit_signal('),
 ('native_sim_cpp/versions/1.1.10/gd_rt.cpp','uint64_t GdObj::get_instance_id('),
 ('native_sim_cpp/versions/1.1.10/gd_rt.cpp','void native_timer_observe_object('),
 ('native_sim_cpp/versions/1.1.10/native_inline_dispatch.hpp','GdVal native_inline_call('),
 ('native_sim_cpp/versions/1.1.10/engine_wrapper.cpp','static gd::GdVal build_single_item_obj('),
 ('native_sim_cpp/versions/1.1.10/engine_wrapper.cpp','static void build_side_items('))

def digest(value):
    return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def fail(reason):raise T.Unsupported(POLICY,reason)

def call_name(node):
    if type(node).__name__!='CallExpr':return None
    callee=node.callee;kind=type(callee).__name__
    return callee.name if kind=='IdentExpr'else callee.attr if kind=='AttrExpr'else None

def inventories(program):
    node_calls=[];cold_refs=[];declarations=[]
    for owner,info in program.classes.items():
        for fn in info.decl.funcs:
            if fn.name in NODE_NAMES:declarations.append([owner,fn.name,digest(fn)])
            for node,path,_ in F.walk(fn.body):
                name=call_name(node)
                if name in NODE_NAMES:node_calls.append([owner,fn.name,path,name,digest(node)])
                kind=type(node).__name__
                reference=(kind=='LitExpr'and node.kind=='str'and node.val in ('dropped','onDropped'))or(
                    kind=='IdentExpr'and node.name=='onDropped')or(kind=='AttrExpr'and node.attr=='onDropped')
                if reference:cold_refs.append([owner,fn.name,path,digest(node)])
    return sorted(node_calls),sorted(cold_refs),sorted(declarations)

def protected():
    owners={r['source']for r in EXACT_ROWS}
    # Names of these five actual cold declarations;generic entry table names
    # would admit them on the five runtime actors even without a source owner.
    cold={'onDropped','identifyAmulet','getRelatedItemColumns','getRelatedItemHeight',
      'replaceWithCubes','getTextureSize','generateItems','replaceWithSnowballs',
      'getRecipeDescriptor','getSkillPool','identifySkill','getDescription','getRelatedItems'}
    return owners,cold

def strings(value):
    if isinstance(value,str):yield value
    elif isinstance(value,dict):
        for key,part in value.items():yield from strings(key);yield from strings(part)
    elif isinstance(value,(list,tuple)):
        for part in value:yield from strings(part)

def guard_contract(contract):
    """Root calls unconditionally before Host selection,including off/missing.

    With no replacement/observer this admits nothing by itself:the original
    unbound builtin remains blocked unless exact statement proof is enabled.
    """
    owners,cold=protected()
    for section in ('calls','literal_methods','literal_calls','helper_signatures','entries',
                    'static_calls','attributes','fields','views','literal_signal_emits',
                    'literal_bus_connections','literal_callback_fanouts','callback_connect'):
        for key,raw in contract.get(section,{}).items():
            if key.rsplit('::',1)[-1]in NODE_NAMES|{'onDropped'}or any(key.startswith(o+'::')for o in owners):
                fail('cold ready/Node connection Host binding cannot bypass original Source:'+key)
            for row in raw if isinstance(raw,list)else[raw]:
                if any(s in ('dropped','onDropped')or any(s.startswith(o+'::')for o in owners)for s in strings(row)):
                    fail('new dropped observer/Host Source alias requires renewed closure')
                if isinstance(row,dict)and row.get('owner')in owners:
                    fail('cold owner/method Host alias requires renewed closure')
                if isinstance(row,dict)and row.get('method')in NODE_NAMES|{'onDropped'}:
                    fail('Node builtin method alias cannot be installed')
    if contract.get('entry_points',{}).get('_readyInit')!=ENTRY:fail('actual zeroarg ready entry must remain exact')
    for key,row in contract.get('entry_points',{}).items():
        method=row.get('method',key)
        if method in cold|NODE_NAMES or key in cold|NODE_NAMES:
            fail('cold/Node signal observation is not a public battle entry')
        if method=='_readyInit'and(key!='_readyInit'or row!=ENTRY):fail('new ready alias changes the sealed entry domain')
        if any(s in ('dropped','onDropped')or any(s.startswith(o+'::')for o in owners)for s in strings(row)):
            fail('cold Source entry remap forbidden')
        if row.get('owner')in owners:fail('cold owner entry alias forbidden')

def nodes(program):
    if len(program.sources)!=663 or digest({k:F.sha(v.encode())for k,v in program.sources.items()})!=UNIVERSE:
        fail('complete sealed Source universe changed')
    if any(program.identities.get(k)!=v for k,v in REFERENCE_IDENTITIES.items()):fail('actual frozen parser/recipe/reference identity differs')
    for owner,row in BASE_ROWS.items():
        if F.sha(program.sources[owner].encode())!=row[0]or digest(program.classes[owner].decl)!=row[1]:
            fail('complete Item/Core inheritance Source differs')
    registry=json.loads(F.RUNTIME.read_bytes())['items'];result={}
    for row in EXACT_ROWS:
        owner=row['source'];info=program.classes.get(owner)
        if (info is None or info.source!=owner or F.sha(program.sources[owner].encode())!=row['source_sha256']or
            digest(info.decl)!=row['class_ast_sha256']or program.lineage(owner)!=row['MRO']or
            program.by_name.get(Path(owner).stem)!=owner or program.by_tree['gd_core_items'].get(Path(owner).stem)!=owner or
            [i for i,v in enumerate(registry.values())if v['script'].removeprefix('res://')==owner]!=[row['kind']]):
            fail('actual five runtime kinds/class/MRO/whole Source changed')
        selected=program.method(owner,'_readyInit')
        if selected is None or selected[0]!=owner or selected[1].params or selected[1].is_static:
            fail('actual declared zeroarg instance ready required')
        fn=selected[1];index=int(row['statement_path'].split('[')[1][:-1]);stmt=fn.body[index]
        if digest(fn)!=row['method_ast_sha256']or digest(stmt)!=STATEMENT or F.serialize(stmt)!=row['statement_ast']:
            fail('complete ready and exact literal/self connection statement changed')
        if program.method(owner,'connect')is not None or any(v.name in ('connect','self')for base in program.lineage(owner)for v in program.classes[base].decl.vars):
            fail('Node builtin connect is overridden/shadowed')
        if any(owner in program.lineage(other)[1:]for other in program.classes):fail('new derived producer needs explicit admission')
        result[owner]={'statement':stmt,'path':row['statement_path'],'statement_ast_sha256':STATEMENT}
    node_calls,cold_refs,declarations=inventories(program)
    if digest(node_calls)!=NODE_INVENTORY or digest(cold_refs)!=COLD_REFERENCE_SHA or declarations:
        fail('complete Node emission/observer/reflection/override inventory changed')
    actual_dropped=sorted(o for o,i in program.classes.items()if any(f.name=='onDropped'for f in i.decl.funcs))
    if actual_dropped!=sorted(result):fail('complete cold callback declaration inventory changed')
    return result,node_calls,cold_refs

def make_policy(program,contract):
    guard_contract(contract);selected,node_calls,cold_refs=nodes(program)
    for path,expected in COMMON_FROZEN.items():
        if F.sha((F.ROOT/path).read_bytes())!=expected:fail('actual reference/interface witness changed;cannot be remade:'+path)
    functions=[]
    for path,marker in FUNCTIONS:
        text=cpp_function(path,marker);functions.append({'path':path,'marker':marker,'sha256':F.sha(text.encode())})
    registration=cpp_function(FUNCTIONS[1][0],FUNCTIONS[1][1])
    if 'arena.make<GdConn>()'not in registration or 'conns_head_ = c'not in registration or 'tail->next = c'not in registration:
        fail('reference connect must remain actual registration,not a claimed no-op')
    rows=copy.deepcopy(EXACT_ROWS)
    for row in rows:
        witness=row['frozen_cpp'];body=cpp_function(witness['path'],witness['marker'])
        if F.sha((F.ROOT/witness['path']).read_bytes())!=witness['file_sha256']or F.sha(body.encode())!=witness['function_sha256']or body.count('gd::SYM_connect')!=1:
            fail('actual ready three-argument Node caller differs')
    return {'enabled':True,'domain':DOMAIN,'source_universe_sha256':UNIVERSE,
      'reference_identities':dict(REFERENCE_IDENTITIES),'entries':rows,'base_declarations':copy.deepcopy(BASE_ROWS),
      'Node_builtin_inventory':node_calls,'cold_reference_inventory':cold_refs,
      'real_registration_not_noop':True,'frozen_files':dict(COMMON_FROZEN),'frozen_functions':functions,
      'admission':'fresh public CABI only;real private dropped registration has no emitter/observer/cold entry. No generic Node API or CoreBus change.',
      'work_removed':'only the exact five unobserved registration ExprStmt,including pure literal/self arguments;arena GdConn allocation/list append/dispatch,not FP/RNG/business callbacks',
      'remaining_Source':'all other ready statements,base call,fields,Shop branch and original callback definitions untouched',
      'integration_obligation':'unconditional guard_contract before Host selection;enabled validate returns actual stmt map cached as _cold_connection_nodes;skip_statement at existing dead-statement hook. No target/Native acceptance is implied.'}

def validate(program,contract):
    guard_contract(contract)
    if contract.get(POLICY,{}).get('enabled')is not True or contract[POLICY]!=make_policy(program,contract):
        fail('exact cold connection proof missing/off/drifted')
    return nodes(program)[0]

def skip_statement(lowerer,stmt,path):
    owners,_=protected()
    if lowerer.owner not in owners:return False
    if type(stmt).__name__!='ExprStmt'or call_name(stmt.expr)!='connect':return False
    cfg=getattr(lowerer.session,'contract',lowerer.contract)
    guard_contract(cfg)
    if cfg.get(POLICY,{}).get('enabled')is not True:return False
    if lowerer.leaf!=lowerer.owner or lowerer.current_method!='_readyInit'or set(lowerer.locals)&{'self','connect'}:
        fail('only actual unshadowed five ready producers may project Node connection')
    cache=getattr(lowerer.session,'_cold_connection_nodes',None)
    if cache is None:
        cache=validate(lowerer.program,cfg);lowerer.session._cold_connection_nodes=cache
    row=cache[lowerer.owner]
    if stmt is not row['statement']or path!=row['path']or digest(stmt)!=row['statement_ast_sha256']:
        fail('exact original connection ExprStmt identity/path required')
    audit=getattr(lowerer.session,'pruned_cold_connection_nodes',None)
    if audit is None:audit=lowerer.session.pruned_cold_connection_nodes={}
    audit[(lowerer.leaf,lowerer.current_method,path)]={'statement_ast_sha256':STATEMENT,'real_registration_unobserved':True,'other_Source_untouched':True}
    return True
