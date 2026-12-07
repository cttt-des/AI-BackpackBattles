"""Only MagicRing's unobserved UI state and dead local count loop.

Business tables,display predicate,random effects and every retained AST node
are unchanged. No Ring body,Array representation or PackedEffect API is added.
"""
import json
import math
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

SECTION='ring_cold_projection'
DOMAIN='exact_magic_ring_cold_ui_and_dead_count'
OWNER='gd_core_items/Exclusive/MagicRing.gd'
LINEAGE=(OWNER,'gd_core_items/Item.gd','gd_core/CoreItem.gd')
COLD=('stackToColor','stones','symbols')
IGNORED=tuple(OWNER+'::'+name for name in COLD)
REMOVED={'_readyInit':(4,5,6),'sortEffects':(3,4)}
REFS=('native_sim_cpp/versions/1.1.10/gd_rt.hpp',
      'native_sim_cpp/versions/1.1.10/engine_wrapper.cpp',
      'native_sim_cpp/static_v1/kernel_api.cpp',
      'native_sim_cpp/static_v1/runtime/input_view.hpp',
      'native_sim_cpp/static_v1/runtime/observation.hpp')
FUNCTIONS=(
 ('native_sim_cpp/versions/1.1.10/gd_rt.cpp','GdVal make_color_from_args(const GdVal* args, int argc) {'),
 ('native_sim_cpp/versions/1.1.10/gen/shards/shard_10.cpp','void Gd__gd_core_items__Exclusive__MagicRing::init_fields('),
 ('native_sim_cpp/versions/1.1.10/gen/shards/shard_10.cpp','gd::GdVal Gd__gd_core_items__Exclusive__MagicRing::fn__readyInit('),
 ('native_sim_cpp/versions/1.1.10/gen/shards/shard_10.cpp','gd::GdVal Gd__gd_core_items__Exclusive__MagicRing::fn_sortEffects('))

def digest(value):
    return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def owned(program,name):
    found=program.method(OWNER,name)
    if found is None or found[0]!=OWNER:raise T.Unsupported(SECTION,'actual Ring method owner changed:'+name)
    return found[1]

def shape(program):
    if program.lineage(OWNER)!=list(LINEAGE):raise T.Unsupported(SECTION,'actual Ring MRO changed')
    fields=program.fields(OWNER)
    for name in COLD:
        declaring,var=fields[name]
        if declaring!=OWNER or var.is_const or var.type_ann is not None:
            raise T.Unsupported(SECTION,'cold field is shadowed/annotated/constant:'+name)
        if name!='stackToColor' and var.init is not None:
            raise T.Unsupported(SECTION,'stones/symbols must retain SourceNull declarations')
    color=fields['stackToColor'][1].init
    if type(color).__name__!='DictExpr' or len(color.pairs)!=10:
        raise T.Unsupported(SECTION,'actual ten-entry unobserved Color initializer required')
    for key,value in color.pairs:
        if (type(key).__name__!='AttrExpr' or not (F.symbol_path(key) or '').startswith('CoreConst.EventType.') or
            type(value).__name__!='CallExpr' or F.symbol_path(value.callee)!='Color' or len(value.args)!=3):
            raise T.Unsupported(SECTION,'Color initializer acquired an observable expression')
        for scalar in value.args:
            if (type(scalar).__name__!='LitExpr' or scalar.kind not in ('int','float') or
                not math.isfinite(scalar.val) or scalar.kind=='int' and abs(scalar.val)>2**53):
                raise T.Unsupported(SECTION,'Color arguments must be exact Float loads or exactly convertible Int literals')
    ready,sort=owned(program,'_readyInit'),owned(program,'sortEffects')
    if ready.params or len(ready.body)!=8 or sort.params or len(sort.body)!=6:
        raise T.Unsupported(SECTION,'complete actual Ring ready/sort bodies required')
    for index,name in ((4,'stones'),(5,'symbols')):
        stmt=ready.body[index]
        if (type(stmt).__name__!='AssignStmt' or stmt.op!='=' or F.symbol_path(stmt.target)!=name or
            type(stmt.val).__name__!='ArrayExpr' or stmt.val.elems):
            raise T.Unsupported(SECTION,'actual adjacent empty UI Array stores required')
    conditional=ready.body[6]
    if (type(conditional).__name__!='IfStmt' or len(conditional.branches)!=1 or conditional.else_body):
        raise T.Unsupported(SECTION,'exact stones empty/pass guard changed')
    cond,body=conditional.branches[0]
    loop=body[0] if len(body)==1 else None
    if (type(cond).__name__!='CallExpr' or F.symbol_path(cond.callee)!='stones.empty' or cond.args or
        type(loop).__name__!='ForStmt' or loop.var!='i' or F.symbol_path(loop.seq)!='numEffects' or
        len(loop.body)!=1 or type(loop.body[0]).__name__!='PassStmt'):
        raise T.Unsupported(SECTION,'UI loop has a new read/effect')
    count,loop=sort.body[3:5]
    increment=loop.body[0] if type(loop).__name__=='ForStmt' and len(loop.body)==1 else None
    if (type(count).__name__!='VarStmt' or count.name!='effectI' or count.type_ann is not None or count.is_const or
        type(count.init).__name__!='LitExpr' or count.init.kind!='int' or count.init.val!=0 or
        type(loop).__name__!='ForStmt' or loop.var!='effect' or F.symbol_path(loop.seq)!='effects' or
        type(increment).__name__!='AssignStmt' or increment.op!='+=' or F.symbol_path(increment.target)!='effectI' or
        type(increment.val).__name__!='LitExpr' or increment.val.kind!='int' or increment.val.val!=1):
        raise T.Unsupported(SECTION,'only the actual unused Int0/count+=1 loop can be omitted')
    count_uses=[path for n,path,_ in F.walk(sort) if type(n).__name__=='IdentExpr' and n.name=='effectI']
    if count_uses!=['$.body[4].body[0].target']:
        raise T.Unsupported(SECTION,'local count acquired a new observer/alias')
    effect_field=fields['effects']
    if effect_field[0]!=OWNER or effect_field[1].type_ann!='Array' or effect_field[1].init is not None:
        raise T.Unsupported(SECTION,'count loop requires actual annotated nonnull Source Array')
    expected={(OWNER,'_readyInit','$.body[4].target','stones'),
              (OWNER,'_readyInit','$.body[5].target','symbols'),
              (OWNER,'_readyInit','$.body[6].branches[0][0].callee.recv','stones')}
    actual=set();declarations=[]
    for src,ci in program.classes.items():
        for var in ci.decl.vars:
            if var.name in COLD:declarations.append((src,var.name))
            for node,path,_ in F.walk(var.init):
                if ((type(node).__name__=='IdentExpr' and node.name in COLD) or
                    (type(node).__name__=='AttrExpr' and node.attr in COLD) or
                    (type(node).__name__=='LitExpr' and node.kind=='str' and node.val in COLD)):
                    raise T.Unsupported(SECTION,'cold UI field escaped through an initializer')
        for fn in ci.decl.funcs:
            for node,path,_ in F.walk(fn):
                if type(node).__name__=='IdentExpr' and node.name in COLD:actual.add((src,fn.name,path,node.name))
                if (type(node).__name__=='AttrExpr' and node.attr in COLD or
                    type(node).__name__=='LitExpr' and node.kind=='str' and node.val in COLD):
                    raise T.Unsupported(SECTION,'new UI attribute/reflection observer')
    if actual!=expected or set(declarations)!={(OWNER,name) for name in COLD}:
        raise T.Unsupported(SECTION,'complete cold-field declaration/read/write inventory changed')
    return {'_readyInit':ready,'sortEffects':sort},sorted(actual)

def make_policy(program):
    methods,inventory=shape(program)
    runtime=json.loads(F.RUNTIME.read_bytes());rows=list(runtime['items'].values())
    if any(rows[k]['script'].removeprefix('res://')!=OWNER for k in (273,459)):
        raise T.Unsupported(SECTION,'actual two Ring registrations changed')
    return {'enabled':True,'domain':DOMAIN,'owner':OWNER,'kinds':[273,459],'lineage':list(LINEAGE),
        'recipe_sha256':program.identities.get('recipe_sha256'),'reference_dll_sha256':program.identities.get('target_dll_sha256'),
        'source_universe_sha256':digest({src:F.sha(text.encode()) for src,text in program.sources.items()}),
        'class_AST_sha256':digest(program.classes[OWNER].decl),
        # Public proof builders must return the SAME shape before and after
        # Main's JSON write/read. Internal inventory uses tuples for set checks.
        'read_write_inventory':[list(row) for row in inventory],
        'methods':{name:digest(owned(program,name)) for name in
            ('_readyInit','sortEffects','randEffects','setCraftedEffects','isOnlyForDisplay','getTypes','hasType')},
        'omitted_fields':{key:digest(program.fields(OWNER)[key.rsplit('::',1)[1]][1]) for key in IGNORED},
        'allowed_ignored_fields':list(IGNORED),'removed_statement_indices':{name:list(indices) for name,indices in REMOVED.items()},
        'refs':[{'path':path,'sha256':F.sha((F.ROOT/path).read_bytes())} for path in REFS],
        'cpp_functions':[{'path':path,'marker':marker,'sha256':F.sha(cpp_function(path,marker).encode())} for path,marker in FUNCTIONS],
        'proof':{'Color':'Actual make_color_from_args argc3 loads Float doubles or converts exact small Int literals;GdColor stores doubles. No Float32 quantization,arithmetic,RNG,signal or dispatched constructor. The Int-key Dict/Color objects have no admitted observer.',
                 'ready':'Fresh stones=[] then empty test and integer for/Pass has no event,callback,RNG,FP or escaping value. symbols is write-only. Keep super,numEffects/threshold work and the complete original library/crafted/random branch.',
                 'sort':'effectI is local Int0 with only +=1 write and no read;effects is actual annotated Array. GdArr length uint32 bounds count below2^32,so no Int64 overflow. Array iteration copies inert reference cells with no user iteration/finalization dispatch. Keep gainedStacks reset,Map/Array clear,business loop and Inventory callback exactly.',
                 'scope':'Only real MagicRing leaf/MRO;no new UI/get/set/reflection entry. isOnlyForDisplay and stackToTypes stay real Source. This policy supplies no Effect containers or handwritten Ring behavior.'}}

def _cold_name(value):
    if isinstance(value,str):return value in COLD or any(value.endswith(sep+name) for sep in ('::','.') for name in COLD)
    if isinstance(value,dict):return any(_cold_name(k) or _cold_name(v) for k,v in value.items())
    if isinstance(value,(list,tuple)):return any(_cold_name(v) for v in value)
    return False

def validate(program,contract):
    expected=json.loads(json.dumps(make_policy(program)))
    if contract.get(SECTION)!=expected:raise T.Unsupported(SECTION,'complete Ring Source/UI/counter proof differs')
    for section in ('fields','attributes','calls','static_calls','literal_calls','literal_methods','entry_points','entries',
                    'helper_signatures','timer_factories','literal_callback_fanouts','literal_bus_connections'):
        if _cold_name(contract.get(section,{})):
            raise T.Unsupported(SECTION,'omitted cold UI field acquired public/storage/reflective binding')
    return shape(program)[0]

def ignored_fields(program,contract,leaf):
    """Exact audit_initializers exception;never a global user-supplied skip list."""
    if leaf!=OWNER or contract.get(SECTION,{}).get('enabled') is not True:return frozenset()
    validate(program,contract);return frozenset(IGNORED)

def lower_statements(lowerer,body,path):
    if (lowerer.contract.get(SECTION,{}).get('enabled') is not True or lowerer.owner!=OWNER or
        lowerer.leaf!=OWNER or lowerer.current_method not in REMOVED):return None
    methods=validate(lowerer.program,lowerer.contract);fn=methods[lowerer.current_method]
    if path!='$.body' or len(body)!=len(fn.body) or any(a is not b for a,b in zip(body,fn.body)):return None
    for name in (*COLD,'numEffects','effects','effectDict','ringTypes'):
        if name in lowerer.locals or lowerer.fields.get(name,(None,))[0]!=OWNER:
            raise T.Unsupported(path,'projected Ring field is shadowed:'+name)
    if 'effectI' in lowerer.locals or 'ctx' in lowerer.locals or lowerer.fields.get('ctx',(None,))[0]!='gd_core/CoreItem.gd':
        raise T.Unsupported(path,'Ring counter/context is shadowed')
    if any(name in lowerer.locals or name in lowerer.fields for name in ('CoreConst','Color')):
        raise T.Unsupported(path,'Ring enum/Color builtin is shadowed')
    audit=getattr(lowerer.session,'ring_projection_audit',None)
    if audit is None:audit=lowerer.session.ring_projection_audit={}
    indices=REMOVED[lowerer.current_method]
    audit[lowerer.current_method]={'domain':DOMAIN,'method_AST_sha256':digest(fn),
        'omitted_indices':list(indices),'retained_original_AST_objects':True,'native_passed':False}
    retained=[node for index,node in enumerate(body) if index not in indices]
    return T.Lowerer.statements(lowerer,retained,path)
