"""Only Skill484's Shop If is false at the certified fresh ready point."""
import copy
import json
import frontend as F
import typed_pass as T
import cold_connection_policy as COLD
from source_identifier_projection import cpp_function

POLICY='cold_shop_ready_projection'
OWNER='gd_core_items/Exclusive/UnidentifiedSkill.gd'
CORE='gd_core/CoreItem.gd'
ITEM='gd_core_items/Item.gd'
CONST='gd_core/CoreConst.gd'
PATH='$.body[2]'
IF_SHA='d54c67865a5357ff68210e386dbecf07beba1a6fe4681fe76a5f2959b24ed8ba'
OWNER_FIELD={'common_lifecycle_owned':True,'cpp':'I64{h.state().item(self).owner_type}',
 'do_not_reinitialize_in_ready':True,'field_id':'core_owner_type','readonly':True,
 'source_annotation':'int','source_initializer':'CoreConst.Owner.Undefined',
 'source_phase':'source init_fields then common setup owner injection;no scalar pool or reset',
 'storage':'base','type':'i64'}
BASE_READY={'args':[],'cpp':'h.rule_base_ready({self})','result':'void'}
OWNER_ENUM={name:index for index,name in enumerate(('Shop','PlayerInventory','PlayerStorageBox','Opponent',
 'Title','RecipeBook','Tooltip','Socket','ItemLibrary','InfoPanelIcon','BuildViewer','BuildViewerIcon','GridStorage','Undefined'))}
FUNCTION_MARKERS=(
 ('native_sim_cpp/versions/1.1.10/engine_wrapper.cpp','static gd::GdVal build_single_item_obj('),
 ('native_sim_cpp/versions/1.1.10/engine_wrapper.cpp','static void build_side_items('),
 ('native_sim_cpp/versions/1.1.10/gen/shards/shard_12.cpp','gd::GdVal Gd__gd_core_items__Exclusive__UnidentifiedSkill::fn__readyInit('),
 ('native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp','gd::GdVal Gd__gd_core__CoreItem::fn__readyInit('),
 ('native_sim_cpp/versions/1.1.10/gen/shards/shard_06.cpp','gd::GdVal Gd__gd_core_items__Item::fn__readyInit('),
 ('native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp','gd::GdVal Gd__gd_core__CoreItem::fn_initSockets('),
 ('native_sim_cpp/static_v1/runtime/lifecycle.hpp','template<class Hooks> Result create_item('),
 ('native_sim_cpp/static_v1/runtime/lifecycle.hpp','template<class Hooks> Result assemble('),
 ('native_sim_cpp/static_v1/runtime/core_runtime.hpp','battle::Result ready(battle::BattleState& state,EntityId id)'),
 ('native_sim_cpp/static_v1/generator/host_methods.inc','void rule_base_ready('),
 ('native_sim_cpp/static_v1/generator/host_methods.inc','void rule_ready('),
 ('native_sim_cpp/static_v1/runtime/visual_runtime.hpp','Status accept_item_flicker('))
FUNCTION_HASHES={'native_sim_cpp/versions/1.1.10/engine_wrapper.cpp::static gd::GdVal build_single_item_obj(': '70b2737c907b8e246da8cfceede88bb6bb49f4dede3d73b47da37b1210314182', 'native_sim_cpp/versions/1.1.10/engine_wrapper.cpp::static void build_side_items(': 'd88ec01ee5447c07838cbd61e3f867b08d10bb7eee7dddb1531df7e23db7935e', 'native_sim_cpp/versions/1.1.10/gen/shards/shard_12.cpp::gd::GdVal Gd__gd_core_items__Exclusive__UnidentifiedSkill::fn__readyInit(': 'a4e1ab7b2d28cd22c2e242c990edf7e6e0e1f58fea00a5cfebd3fbd1d08b2577', 'native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp::gd::GdVal Gd__gd_core__CoreItem::fn__readyInit(': '80b01c790141c121896d7d8ceb25327546023ae0550325d90ae2f1d0c4b5b4b6', 'native_sim_cpp/versions/1.1.10/gen/shards/shard_06.cpp::gd::GdVal Gd__gd_core_items__Item::fn__readyInit(': 'e9b8c3e04e1f093e377628dbd27a4f4b413c0f5278ebbba6e527cdd8964fe1ab', 'native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp::gd::GdVal Gd__gd_core__CoreItem::fn_initSockets(': '90b2687d8c21ca26e43b719bc6aab4a2d50ad0dc83893ef7fbe8c8ca101baad9', 'native_sim_cpp/static_v1/runtime/lifecycle.hpp::template<class Hooks> Result create_item(': '782f1584ba9ad67edf30d60ec8793c45c686e37ab342bed41bed5a9935dcc22f', 'native_sim_cpp/static_v1/runtime/lifecycle.hpp::template<class Hooks> Result assemble(': 'e05f902c78774279ce5c5f31f122461d3396c2b96f4596058e61c4b7d0f68cb1', 'native_sim_cpp/static_v1/runtime/core_runtime.hpp::battle::Result ready(battle::BattleState& state,EntityId id)': '68b9dd16b023721fb1d491a2137df26c67b2c5236ffba524ddc3c595ad932725', 'native_sim_cpp/static_v1/generator/host_methods.inc::void rule_base_ready(': '2430ad62bfd0578c982d9cddbc0d651c55541fee60eab1163e84fc88a389e0c9', 'native_sim_cpp/static_v1/generator/host_methods.inc::void rule_ready(': 'fcd0f401c5600aa57b0bd92b33f22c491c637c8bc4497fb06171833c792e46c5', 'native_sim_cpp/static_v1/runtime/visual_runtime.hpp::Status accept_item_flicker(': '9bcd4eefde10d411cff8389acc328bd743afdb5f1b39b7dda1c61bb76d222240'} # frozen exact text,filled without loading a Program
FILE_HASHES={'native_sim_cpp/static_v1/generator/cold_connection_policy.py': 'be3c1556ee7f9ff0fb39dd6c919e2347cd58b8d8bb5e9a7352d93652da1e968b', 'native_sim_cpp/static_v1/runtime/lifecycle.hpp': '44edd7c9324d3d25b4c4e411aeb2fbe2c44e98081ee12cff27e094468103070a', 'native_sim_cpp/static_v1/runtime/core_runtime.hpp': '5d70a609f41f1a26eff3b3dbb5ce94484ee4cdefb69aabbf2e58fc11a6b503ab', 'native_sim_cpp/static_v1/runtime/visual_runtime.hpp': 'd5eac87f154d6ce9663db700772ab84aac9be94356832a84e8a2769a8257038e', 'native_sim_cpp/static_v1/runtime/geometry_runtime.hpp': '7a0a34ca33ad2678f3e145f7ed27e88c579ebf96e33c1b031e0441bff24bbb28', 'native_sim_cpp/static_v1/runtime/battle_state.hpp': '35c6f5c63685d77bf76005b9ffcbb46000fb190fe096401fd35c669cbe8c5fd5', 'native_sim_cpp/static_v1/runtime/abi.hpp': '17fb9186e849add3f00b8ac17c7dc93d4c96bdbf5522a130d498dca98df2505e', 'native_sim_cpp/stage0/packed_input.hpp': '8808bc7b0b8b45f18f5eae0aca6bd13e95e0ec5036c7ad7543d38b18fe69821d'}

# Reviewed Thor Source-only reset/ready dependencies;no Item owner/factory effects.
FILE_HASHES['native_sim_cpp/static_v1/generator/owned_effect_source_store.hpp']='bd7b905b478e8759157a74ab7ec6146a9fd3a86480baca2d8d9c660f5a0c4b13'
FILE_HASHES['native_sim_cpp/static_v1/generator/thor_source_atoms.inc']='e97b6f6efa59ca23805b8c26e30cd19000fe7623d36601d474434eaebd69445e'

def digest(value):return COLD.digest(value)
def fail(reason):raise T.Unsupported(POLICY,reason)

def guard_contract(contract):
    # Root invokes this even when missing/off,before a Host binding could hide
    # the original Source ready method/condition from the projection hooks.
    COLD.guard_contract(contract)
    if contract.get('fields',{}).get(CORE+'::ownerType')!=OWNER_FIELD:
        fail('actual readonly lifecycle Int ownerType binding required')
    for owner in (CORE,ITEM):
        if contract.get('calls',{}).get(owner+'::_readyInit')!=BASE_READY:
            fail('actual flag-only base_ready primitive binding required')
    for section in ('calls','fields','attributes','literal_methods','literal_calls','helper_signatures','entries','static_calls'):
        for key,raw in contract.get(section,{}).items():
            if key.rsplit('::',1)[-1]=='ownerType'and(section!='fields'or key!=CORE+'::ownerType'):
                fail('new owner getter/setter/Host storage alias forbidden')
            for row in raw if isinstance(raw,list)else[raw]:
                if not isinstance(row,dict):continue
                target=row.get('source_method')
                base_alias=target in (CORE+'::_readyInit',ITEM+'::_readyInit')or(row.get('owner')in (CORE,ITEM)and row.get('method')=='_readyInit')
                if base_alias and not(section=='calls'and key in (CORE+'::_readyInit',ITEM+'::_readyInit')and row==BASE_READY):
                    fail('new base ready alias changes fresh constructor closure')
                if row.get('method')=='ownerType'or isinstance(target,str)and target.endswith('::ownerType'):
                    fail('foreign owner storage/access alias forbidden')
                if (key.endswith(('.new','::new'))or row.get('method')in ('new','_init'))and row.get('result')=='item':
                    fail('new Item factory is outside fresh CABI constructors')

def shape(program):
    # This reuses the original5 complete Source/class/MRO and actual frozen
    # real-connect proof,not a new declaration or a default-zero owner shortcut.
    COLD.nodes(program)
    fn=program.method(OWNER,'_readyInit')[1]
    if len(fn.body)!=3 or digest(fn.body[2])!=IF_SHA:fail('only original484 whole Shop If admitted')
    stmt=fn.body[2]
    if type(stmt).__name__!='IfStmt'or len(stmt.branches)!=1 or stmt.else_body:
        fail('actual one-branch Shop condition required')
    condition,body=stmt.branches[0]
    if (type(condition).__name__!='BinExpr'or condition.op!='=='or F.symbol_path(condition.left)!='ownerType'or
        F.symbol_path(condition.right)!='CoreConst.Owner.Shop'or len(body)!=1 or type(body[0]).__name__!='ExprStmt'):
        fail('exact Int owner==Shop condition required')
    call=body[0].expr
    if (type(call).__name__!='CallExpr'or F.symbol_path(call.callee)!='ctx.defer'or len(call.args)!=3 or
        F.symbol_path(call.args[0])!='self'or type(call.args[1]).__name__!='LitExpr'or call.args[1].kind!='str'or call.args[1].val!='getSkillPool'or
        type(call.args[2]).__name__!='ArrayExpr'or call.args[2].elems):fail('actual Shop-only defer statement differs')
    if program.by_name.get('CoreConst')!=CONST or program.by_tree['gd_core'].get('CoreConst')!=CONST:
        fail('actual unshadowed CoreConst class identity required')
    enums=[e for e in program.classes[CONST].decl.enums if e.name=='Owner']
    if len(enums)!=1 or dict(enums[0].members)!=OWNER_ENUM:fail('actual complete Owner enum with Shop0 required')
    owner,decl=program.fields(OWNER)['ownerType']
    if owner!=CORE or decl.type_ann!='int'or F.symbol_path(decl.init)!='CoreConst.Owner.Undefined':fail('actual Core annotated owner field required')
    # All Source ready calls are lexical super calls within ready. No ordinary,
    # reflected or deferred ready/factory path may introduce a Shop object.
    ready_calls=[];writers=[];factories=[]
    for scope,info in program.classes.items():
        for f in info.decl.funcs:
            shadows={x.name for x in f.params}|{n.name for n,_,_ in F.walk(f.body)if type(n).__name__=='VarStmt'}
            for n,path,_ in F.walk(f.body):
                kind=type(n).__name__
                if kind=='SuperCallExpr'and n.method=='_readyInit':
                    if f.name!='_readyInit':fail('new non-ready super reentry requires renewed lifetime proof')
                    ready_calls.append([scope,f.name,path,digest(n)])
                if (kind=='CallExpr'and COLD.call_name(n)=='_readyInit')or(kind=='LitExpr'and n.kind=='str'and n.val=='_readyInit'):
                    fail('ordinary/reflected/deferred ready entry outside constructors')
                if kind=='AssignStmt':
                    target=F.symbol_path(n.target)
                    relevant=(type(n.target).__name__=='AttrExpr'and n.target.attr=='ownerType')or(
                      target=='ownerType'and'ownerType'not in shadows and program.fields(scope).get('ownerType',(None,))[0]==CORE)
                    if relevant:
                        value=F.symbol_path(n.val)
                        allowed=(scope,f.name,target,value)in ((CORE,'addToInventory','ownerType','CoreConst.Owner.PlayerInventory'),
                          (CORE,'addToInventory','ownerType','CoreConst.Owner.Opponent'),(CORE,'setGem','gem.ownerType','CoreConst.Owner.Socket'))
                        if not allowed or n.op!='=':fail('new owner writer invalidates fresh ready domain')
                        writers.append([scope,f.name,path,target,value,digest(n)])
                if kind=='CallExpr':
                    callee=n.callee
                    if type(callee).__name__=='AttrExpr'and callee.attr=='new'and type(callee.recv).__name__=='IdentExpr':
                        symbol=callee.recv.name;resolved=program.by_tree[scope.split('/')[0]].get(symbol)or program.by_name.get(symbol)
                        if resolved in program.classes and CORE in program.lineage(resolved):factories.append([scope,f.name,path,resolved])
                    if any(type(arg).__name__=='LitExpr'and arg.kind=='str'and arg.val=='ownerType'for arg in n.args)and COLD.call_name(n)in ('set','set_deferred','set_indexed'):
                        fail('reflective owner writer outside CABI domain')
    if len(writers)!=3 or factories:fail('complete three owner writes/no Source Item factory inventory required')
    for owner in (CORE,ITEM):
        ready=program.method(owner,'_readyInit')[1]
        if any(type(n).__name__=='AssignStmt'and F.symbol_path(n.target).endswith('ownerType')for n,_,_ in F.walk(ready.body)):
            fail('base ready must not change owner')
    init=program.method(CORE,'initSockets')[1]
    if len(init.body)!=1 or type(init.body[0]).__name__!='PassStmt':fail('actual initSockets is empty/no callbacks')
    return stmt,ready_calls,writers

def make_policy(program,contract):
    guard_contract(contract);COLD.validate(program,contract)
    stmt,ready,writers=shape(program)
    for path,expected in FILE_HASHES.items():
        if F.sha((F.ROOT/path).read_bytes())!=expected:fail('fresh lifecycle/interface implementation changed;cannot be remade:'+path)
    functions=[]
    for path,marker in FUNCTION_MARKERS:
        text=cpp_function(path,marker);actual=F.sha(text.encode())
        if actual!=FUNCTION_HASHES[path+'::'+marker]:fail('exact constructor/base ready primitive changed:'+marker)
        functions.append({'path':path,'marker':marker,'sha256':actual})
    ctor=cpp_function(*FUNCTION_MARKERS[0]);build=cpp_function(*FUNCTION_MARKERS[1]);runtime=cpp_function(*FUNCTION_MARKERS[6])
    if ctor.index('ci->f_ownerType = gd::GdVal::from_int(owner_type);')>ctor.index('SYM_GEN__readyInit_140'):
        fail('original owner injection must precede ready')
    if 'if (pi.storage) continue;'not in build or '7 /* CoreConst.Owner.Socket */'not in build:
        fail('original storage skip/socket constructor domain differs')
    if runtime.index('i.owner_type = gem ? 7 : (side == 0 ? 1 : 3);')>runtime.index('hooks.ready(s, id)'):
        fail('candidate lifecycle owner injection must precede ready')
    return {'enabled':True,'domain':'exact484_fresh_ctor_IntOwner137_notShop0_wholeIf',
      'owner':OWNER,'kind':484,'method':'_readyInit','path':PATH,'if_ast_sha256':IF_SHA,
      'class_source_proof':'cold_connection_projection complete5 AST/MRO/source+actual Node producer proof required',
      'owner_field':copy.deepcopy(OWNER_FIELD),'Owner_enum':dict(OWNER_ENUM),'fresh_owner_values':[1,3,7],
      'base_ready_bindings':{o+'::_readyInit':dict(BASE_READY)for o in (CORE,ITEM)},
      'Source_super_ready_calls':ready,'Source_owner_writes':writers,'Source_Item_factories':[],
      'files':dict(FILE_HASHES),'functions':functions,
      'semantics':'Only Int equality is evaluated in condition and alwaysfalse at fresh point. No deferred body argument/queue executes. No FP/RNG work suppressed;no generic defer implementation or Shop admission.',
      'integration':'unconditional guard_contract before Host binding;enabled validate returns actual If map for _cold_shop_ready_node;skip_statement only exact484 ready wholeIf;cold connection projection remains separate'}

def validate(program,contract):
    guard_contract(contract)
    if contract.get(POLICY,{}).get('enabled')is not True or contract[POLICY]!=make_policy(program,contract):
        fail('exact fresh Shop-ready proof missing/off/drifted')
    return {'statement':shape(program)[0],'path':PATH,'if_ast_sha256':IF_SHA}

def skip_statement(lowerer,stmt,path):
    if lowerer.owner!=OWNER or type(stmt).__name__!='IfStmt':return False
    cfg=getattr(lowerer.session,'contract',lowerer.contract)
    guard_contract(cfg)
    if cfg.get(POLICY,{}).get('enabled')is not True:return False
    if (lowerer.leaf!=OWNER or lowerer.current_method!='_readyInit'or set(lowerer.locals)&{'ownerType','CoreConst','self','ctx'}or
        lowerer.fields.get('ownerType',(None,))[0]!=CORE or 'CoreConst'in lowerer.fields):
        fail('only actual484 fresh ready owner/enum scope admitted')
    cached=getattr(lowerer.session,'_cold_shop_ready_node',None)
    if cached is None:cached=validate(lowerer.program,cfg);lowerer.session._cold_shop_ready_node=cached
    if stmt is not cached['statement']or path!=PATH or digest(stmt)!=IF_SHA:
        fail('exact original Shop If identity/path required')
    lowerer.session.pruned_cold_shop_ready_if={'owner':OWNER,'path':PATH,'if_ast_sha256':IF_SHA,'fresh_owner_values':[1,3,7]}
    return True
