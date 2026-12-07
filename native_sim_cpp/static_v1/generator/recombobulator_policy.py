"""Actual Recomb cache AST with one precise Array publication operation."""
import json
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

POLICY='recombobulator_cache_projection'
DOMAIN='exact_recombobulator_super_raw_query_primary_publish'
OWNER='gd_core_items/Exclusive/Recombobulator.gd'
ITEM='gd_core_items/Item.gd'
CORE='gd_core/CoreItem.gd'
ENTRY='cacheAffectedItemsForCombat'
FIELD=CORE+'::cachedAffectedItems'
ITEM_ALIASES={ITEM,'gd_core/Item.gd'}
ATOMS='native_sim_cpp/static_v1/generator/recombobulator_atoms.inc'
REFS=(ATOMS,'native_sim_cpp/static_v1/runtime/geometry_runtime.hpp',
      'native_sim_cpp/static_v1/runtime/affected_array_cache.hpp',
      'native_sim_cpp/static_v1/generator/typed_arrays.hpp',
      'native_sim_cpp/static_v1/runtime/battle_state.hpp',
      'native_sim_cpp/static_v1/kernel_api.cpp',
      'native_sim_cpp/static_v1/runtime/abi.hpp',
      'native_sim_cpp/versions/1.1.10/engine_wrapper.cpp',
      'native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp',
      'native_sim_cpp/versions/1.1.10/gen/shards/shard_06.cpp',
      'native_sim_cpp/versions/1.1.10/gen/shards/shard_08.cpp')
PUBLISH={'args':['item_array'],'result':'void','cpp':'h.rule_recomb_publish_primary({self}, {arg0})',
         'phase':'after_setup','emits_signals':[]}


def digest(value):return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())


def owned(program,owner,name):
    found=program.method(owner,name)
    if found is None or found[0]!=owner:raise T.Unsupported(POLICY,'exact lexical Source method required:'+name)
    return found[1]


def shape(program):
    fn=owned(program,OWNER,ENTRY)
    if fn.params or len(fn.body)!=3:raise T.Unsupported(POLICY,'actual three-node cache override required')
    base,query,write=fn.body
    if (type(base).__name__!='ExprStmt' or type(base.expr).__name__!='SuperCallExpr' or
        base.expr.method!=ENTRY or base.expr.args or type(query).__name__!='VarStmt' or query.name!='arr' or
        type(query.init).__name__!='CallExpr' or F.symbol_path(query.init.callee)!='getItemsInAffectedCells_cached' or query.init.args or
        type(write).__name__!='AssignStmt' or write.op!='=' or type(write.target).__name__!='IndexExpr' or
        F.symbol_path(write.target.recv)!='cachedAffectedItems' or F.symbol_path(write.target.key)!='CoreConst.Affected.Primary' or
        F.symbol_path(write.val)!='arr'):
        raise T.Unsupported(POLICY,'super/query/exact Primary assignment shape changed')
    starts={src:method for src,ci in program.classes.items() for method in ci.decl.funcs
            if method.name=='canStartNewRecipe'}
    bonds={src:field for src,ci in program.classes.items() for field in ci.decl.vars
           if field.name=='bondedBaseItem'}
    if set(starts)!=ITEM_ALIASES or set(bonds)!=ITEM_ALIASES:
        raise T.Unsupported(POLICY,'recipe method/bond field gained an override or shadow')
    for method in starts.values():
        expr=method.body[0].expr if len(method.body)==1 and type(method.body[0]).__name__=='ReturnStmt' else None
        left=expr.left if type(expr).__name__=='BinExpr' and expr.op=='and' else None
        first=left.expr if type(left).__name__=='UnaryExpr' and left.op=='not' else None
        second=expr.right if type(expr).__name__=='BinExpr' else None
        if (method.params or type(first).__name__!='CallExpr' or first.args or
            F.symbol_path(first.callee)!='isBaseItem' or type(second).__name__!='CallExpr' or second.args or
            F.symbol_path(second.callee)!='isAvailableForCrafting'):
            raise T.Unsupported(POLICY,'both actual Item aliases must retain the exact recipe predicate')
    if any(field.is_const or field.type_ann is not None or type(field.init).__name__!='LitExpr' or
           field.init.kind!='null' for field in bonds.values()):
        raise T.Unsupported(POLICY,'both Item alias bond declarations must remain SourceNull')
    for name in ('isBaseItem','isAvailableForCrafting'):
        declarations=[src for src,ci in program.classes.items() if any(f.name==name for f in ci.decl.funcs)]
        method=owned(program,CORE,name)
        if (declarations!=[CORE] or method.params or len(method.body)!=1 or type(method.body[0]).__name__!='ReturnStmt' or
            type(method.body[0].expr).__name__!='LitExpr' or method.body[0].expr.kind!='bool' or method.body[0].expr.val is not False):
            raise T.Unsupported(POLICY,'recipe predicates must remain unoverridden literal false')
    field=program.fields(OWNER)['bondedBaseItem']
    if (field[0]!=ITEM or field[1].type_ann is not None or type(field[1].init).__name__!='LitExpr' or field[1].init.kind!='null'):
        raise T.Unsupported(POLICY,'bondedBaseItem must retain the actual Item SourceNull declaration')
    for src,ci in program.classes.items():
        for node,_,_ in F.walk(ci.decl):
            if type(node).__name__=='AssignStmt':
                target=node.target
                if ((type(target).__name__=='IdentExpr' and target.name=='bondedBaseItem') or
                    (type(target).__name__=='AttrExpr' and target.attr=='bondedBaseItem')):
                    raise T.Unsupported(POLICY,'bondedBaseItem has a new Source write')
            if type(node).__name__=='LitExpr' and node.kind=='str' and node.val=='bondedBaseItem':
                raise T.Unsupported(POLICY,'bondedBaseItem has a reflection key')
    return fn


def make_policy(program,contract):
    fn=shape(program)
    methods={OWNER:(ENTRY,'canAffect','doCooldownEffect','getCounterValue'),
             ITEM:('canStartNewRecipe',),CORE:('isBaseItem','isAvailableForCrafting',ENTRY,'prepare',
                  'getItemsInAffectedCells_cached','getAffectedCellsInInventory_cached','getAffectedItems','getAffectedGoldValue'),
             'gd_core/CoreGrid.gd':('getItemsInCells',)}
    return {'enabled':True,'domain':DOMAIN,'kinds':[432,486],'owner':OWNER,
        'source_universe_sha256':digest({src:F.sha(text.encode()) for src,text in program.sources.items()}),
        'declaration_inventory':{
            'canStartNewRecipe':{src:digest(owned(program,src,'canStartNewRecipe')) for src in sorted(ITEM_ALIASES)},
            'bondedBaseItem':{src:digest(next(v for v in program.classes[src].decl.vars if v.name=='bondedBaseItem'))
                              for src in sorted(ITEM_ALIASES)}},
        'recipe_sha256':program.identities.get('recipe_sha256'),'reference_dll_sha256':program.identities.get('target_dll_sha256'),
        'parser_effective_sha256':program.identities.get('parser_effective_sha256'),
        'runtime_raw_sha256':F.sha(F.RUNTIME.read_bytes()),
        'methods':{src+'::'+name:digest(owned(program,src,name))for src,names in methods.items()for name in names},
        'field_ast_sha256':digest(program.fields(OWNER)['cachedAffectedItems'][1]),
        'bonded_field_ast_sha256':digest(program.fields(OWNER)['bondedBaseItem'][1]),
        'publish_binding':PUBLISH,
        'contract_bindings':{section:{key:contract.get(section,{}).get(key)for key in keys}for section,keys in {
            'entry_points':(ENTRY,), 'calls':('item::canStartNewRecipe',CORE+'::getItemsInAffectedCells_cached',CORE+'::'+ENTRY),
            'attributes':('item::bondedBaseItem',)}.items()},
        'cache_base_cpp_sha256':F.sha(cpp_function('native_sim_cpp/static_v1/generator/host_methods.inc',
            'void rule_cache_affected_items_for_combat(EntityId self) {').encode()),
        'refs':[{'path':path,'sha256':F.sha((F.ROOT/path).read_bytes())}for path in REFS],
        'proof':'Core recipe predicates are actual unoverridden false methods;the inherited Item bond field is SourceNull with no Source write/reflection key or sealed CABI input. The real override remains super then fresh cached-cell raw query then Primary publication,without canAffect filtering. Other colors retain their individual base headers;replacement never mutates old aliases. Repeated prepare publishes four new base arrays then one new raw Primary array. getAffectedGoldValue remains an independent fresh query with canAffect filtering. Runtime base_prepare MUST dispatch the actual cache entry before RNG reset/gems/onPrepare;pure generation is not runtime acceptance.'}


def validate(program,contract):
    if contract.get(POLICY)!=make_policy(program,contract):raise T.Unsupported(POLICY,'complete Recomb Source/array/ABI contract differs')
    if contract.get('attributes',{}).get('item::bondedBaseItem',{}).get('readonly') is not True:
        raise T.Unsupported(POLICY,'bonded field must be readonly SourceNull')
    runtime=json.loads(F.RUNTIME.read_bytes())
    for kind in (432,486):
        if list(runtime['items'].values())[kind]['script'].removeprefix('res://')!=OWNER:
            raise T.Unsupported(POLICY,'registered Recomb kind identity changed')
    return shape(program)


def lower_statements(lowerer,body,path):
    if (lowerer.contract.get(POLICY,{}).get('enabled') is not True or lowerer.owner!=OWNER or
        lowerer.leaf!=OWNER or lowerer.current_method!=ENTRY):return None
    cached=getattr(lowerer.session,'_recomb_cache_nodes',None)
    if cached is None:cached=lowerer.session._recomb_cache_nodes=validate(lowerer.program,lowerer.contract)
    if path!='$.body' or len(body)!=3 or any(a is not b for a,b in zip(body,cached.body)):return None
    primary=lowerer.enum('CoreConst.Affected.Primary')
    if ('cachedAffectedItems' in lowerer.locals or lowerer.fields.get('cachedAffectedItems',(None,))[0]!=CORE or
        'CoreConst' in lowerer.locals or 'CoreConst' in lowerer.fields or
        primary is None or primary.type!='i64' or primary.data!=0):
        raise T.Unsupported(path,'actual cached field and Primary Int0 must be unshadowed')
    result=T.Lowerer.statements(lowerer,body[:2],path)
    value=lowerer.expr(body[2].val,'$.body[2].val')
    if value.type!='item_array' or value.op!='local' or value.data!='arr':
        raise T.Unsupported(path,'publication must consume the real raw query local')
    lowerer.session.host_calls.add('projection::recomb_publish_primary')
    lowerer.origin_guards.clear()
    lowerer.session.recombobulator_cache_audit={'domain':DOMAIN,'method_ast_sha256':digest(cached),
        'source_super_and_query_retained':True,'fresh_primary_publication':True,'native_passed':False}
    return result+[{'op':'eval','value':T.Value('void','call',[value],
        {'key':'projection::recomb_publish_primary','receiver':False,'binding':PUBLISH})}]
