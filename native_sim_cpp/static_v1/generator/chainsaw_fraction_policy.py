"""Exact two default-list fraction calls;no public selector/stealStack expansion."""
import copy
import json
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

POLICY='chainsaw_fraction_consumers'
OWNER='gd_core_items/Exclusive/Chainsaw.gd'
CORE='gd_core/CoreItem.gd'
METHOD='onPreDealDamage_early'
FIELD=OWNER+'::removeBuffs'
METHOD_HASH='b3f713db2ec4c52d19b6a463bea704864bc59ae5f06bd5db86329ddaa5286ae5'
SOURCE_HASH='e1f2854c4264a3b2475c78ebbf834b196481ea826ad4bbbf94496c53f54000b6'
NAMES=('removeBuffsFraction','stealBuffsFraction')
CORE_HASHES={
    'removeBuffsFraction':'dd927feb36064f3c7a1311856fd19c87bdca17edc270a00114b85486495d6299',
    'stealBuffsFraction':'b185a47b380e3f03ea334b6ddaf546c9f5bf32951749c6215d9b66841cd72a67',
    'stealStack':'3a32d645ab8c9735373bc8697089178fd2ad8a73f99358304d7ec5288dd75d78'}
BINDINGS={CORE+'::'+name:{'args':['f64','i64'],'result':'void',
    'cpp':'h.rule_'+('remove' if name.startswith('remove') else 'steal')+'_buffs_fraction_default({self}, {arg0}, {arg1})',
    'phase':'after_setup','dispatches':['opponent']+(['character'] if name.startswith('steal') else [])}
    for name in NAMES}
# No emits_signals=[] or finite fanout claim:flush can publish older ANY signal.
FILES=tuple('native_sim_cpp/'+path for path in (
    'static_v1/generator/chainsaw_fraction_atoms.inc',
    'static_v1/generator/buff_fraction_atoms.inc','static_v1/generator/steal_stack_atoms.inc',
    'static_v1/generator/random_stack_atoms.inc','static_v1/runtime/buff_runtime.hpp',
    'static_v1/runtime/event_runtime.hpp','static_v1/runtime/rng.hpp',
    'static_v1/runtime/visual_runtime.hpp','static_v1/runtime/numeric.hpp',
    'versions/1.1.10/gd_rt.hpp','versions/1.1.10/gd_rt.cpp',
    'versions/1.1.10/native_godot_sort.hpp',
    'versions/1.1.10/gen/shards/shard_00.cpp','versions/1.1.10/gen/shards/shard_13.cpp'))
FUNCTIONS=(('native_sim_cpp/static_v1/runtime/core_runtime.hpp',
            'void begin_delayed_logging()'),
           ('native_sim_cpp/static_v1/runtime/core_runtime.hpp','void flush_logging()'))


def digest(value):
    return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())


def nodes(program):
    found=program.method(OWNER,METHOD)
    if (found is None or found[0]!=OWNER or digest(found[1])!=METHOD_HASH or
            F.sha(program.sources[OWNER].encode())!=SOURCE_HASH or
            program.lineage(OWNER)!=[OWNER,'gd_core_items/Weapon.gd','gd_core_items/Item.gd',CORE]):
        raise T.Unsupported(POLICY,'actual complete Chainsaw hit/charge/following slowdown Source changed')
    selected={}
    for node,_,_ in F.walk(found[1]):
        if type(node).__name__=='CallExpr' and F.symbol_path(node.callee) in NAMES:
            name=F.symbol_path(node.callee)
            if (name in selected or len(node.args)!=2 or F.symbol_path(node.args[0])!='removeBuffs' or
                    type(node.args[1]).__name__!='LitExpr' or node.args[1].kind!='int' or node.args[1].val!=1000):
                raise T.Unsupported(POLICY,'one original F64 field/Int1000 call per charge branch required')
            selected[name]=node
    if set(selected)!=set(NAMES):raise T.Unsupported(POLICY,'both actual calls required')
    for name,expected in CORE_HASHES.items():
        target=program.method(OWNER,name)
        if target is None or target[0]!=CORE or digest(target[1])!=expected:
            raise T.Unsupported(POLICY,'actual shared Core method/dispatch changed:'+name)
    if program.method(OWNER,'getStackFraction')[0]!=CORE:
        raise T.Unsupported(POLICY,'fraction kernel cannot bypass a Source override')
    fields=program.fields(OWNER)
    if fields.get('removeBuffs',(None,))[0]!=OWNER:
        raise T.Unsupported(POLICY,'removeBuffs must retain its actual declaring field')
    return selected


def make_policy(program,contract):
    selected=nodes(program)
    ids=[i for i,row in enumerate(json.loads(F.RUNTIME.read_bytes())['items'].values())
         if row['script'].removeprefix('res://')==OWNER]
    if ids!=[83]:raise T.Unsupported(POLICY,'actual registry consumer must be Chainsaw83')
    if FIELD in contract.get('fields',{}):
        raise T.Unsupported(POLICY,'removeBuffs must use generated canonical state,not an injected Host field')
    if any(contract.get('calls',{}).get(key)!=binding for key,binding in BINDINGS.items()):
        raise T.Unsupported(POLICY,'shared fraction binding signature/metadata changed')
    declarations=[v for v in program.classes[OWNER].decl.vars if v.name=='removeBuffs']
    if len(declarations)!=1 or declarations[0].is_const or declarations[0].type_ann or declarations[0].init is not None:
        raise T.Unsupported(POLICY,'actual Source Null-until-ready removeBuffs declaration required')
    for name in (*NAMES,'getStackFraction','stealStack'):
        if name in program.fields(OWNER):raise T.Unsupported(POLICY,'fraction method shadowed by a Source field')
    source_methods={OWNER:('_readyInit',METHOD,'onPrepare','onChargeReceived','onChargeLeft','playPickupSound'),
        CORE:('removeBuffsFraction','stealBuffsFraction','getStackFraction','stealStack','giveStacks','character','opponent'),
        'gd_core/CoreConst.gd':('getBuffs',),
        'gd_core/CoreCharacter.gd':('loseStacks','gainStacks'),
        'gd_core/CoreEventBus.gd':('setLoggingMode','flushLoggingQueue')}
    return {'enabled':True,'domain':'exact_chainsaw_two_default_fraction_calls',
        'owner':OWNER,'leaf_ids':ids,'method':METHOD,'field':FIELD,'field_ast_sha256':digest(declarations[0]),
        'source_universe_sha256':digest({src:F.sha(text.encode())for src,text in program.sources.items()}),
        'expressions':{name:digest(node) for name,node in selected.items()},
        'methods':{src+'::'+name:{'source_sha256':F.sha(program.sources[src].encode()),
                                  'method_ast_sha256':digest(program.method(src,name)[1])}
                   for src,names in source_methods.items() for name in names},
        'bindings':copy.deepcopy(BINDINGS),
        'primitive_files':[{'path':path,'sha256':F.sha((F.ROOT/path).read_bytes())}for path in FILES],
        'runtime_functions':[{'path':path,'marker':marker,'function_sha256':F.sha(cpp_function(path,marker).encode())}
                             for path,marker in FUNCTIONS],
        'fanout':'Open,not readonly:flush may publish a preexisting arbitrary queued event;preserve unknown boundary.'}


def lower(lowerer,node,path):
    kind=type(node).__name__;name=None
    if kind=='SuperCallExpr' and node.method in NAMES:name=node.method
    elif kind=='CallExpr':
        if F.symbol_path(node.callee) in NAMES:name=F.symbol_path(node.callee)
        elif type(node.callee).__name__=='AttrExpr' and node.callee.attr in NAMES:name=node.callee.attr
    if name is None:return None
    # Recognize before generic bound-call return,including missing/off policy,
    # foreign bare/self/super callers and Source method/local shadow attempts.
    if (lowerer.owner!=OWNER or lowerer.leaf!=OWNER or lowerer.current_method!=METHOD or
            kind!='CallExpr' or type(node.callee).__name__!='IdentExpr'):
        raise T.Unsupported(path,'fraction bridge is sealed to actual bare Chainsaw hit/charge calls')
    if any(n in lowerer.locals for n in (*NAMES,'removeBuffs','self')):
        raise T.Unsupported(path,'fraction caller/field name is shadowed')
    if not getattr(lowerer.session,'_chainsaw_fraction_authenticated',False):
        policy=lowerer.contract.get(POLICY,{})
        if policy.get('enabled') is not True or policy!=make_policy(lowerer.program,lowerer.contract):
            raise T.Unsupported(path,'complete Chainsaw fraction Source/primitive proof missing or changed')
        lowerer.session._chainsaw_fraction_authenticated=True
    if nodes(lowerer.program)[name] is not node:
        raise T.Unsupported(path,'cloned/new fraction expression is not its original Source node')
    session=lowerer.session
    if not session.automatic_scalar_state:raise T.Unsupported(path,'fraction requires canonical generated state')
    values=[lowerer.expr(arg,path+'.args['+str(i)+']') for i,arg in enumerate(node.args)]
    canonical=session.scalar_binding(OWNER,FIELD)
    if ([value.type for value in values]!=['f64','i64'] or
            lowerer.fields.get('removeBuffs',(None,))[0]!=OWNER or
            lowerer.used_fields.get(FIELD)!=canonical or canonical.get('type')!='f64' or
            values[0].op!='field' or values[0].data!=FIELD or values[1].op!='literal' or values[1].data!=1000):
        raise T.Unsupported(path,'fraction retains exact generated F64 field and Int1000 without coercion')
    key=CORE+'::'+name;binding=BINDINGS[key]
    session.require_host_dependencies(lowerer.leaf,key,binding)
    lowerer.require_phase(binding,path)
    return T.Value('void','call',values,{'key':key,'receiver':False,'binding':binding})
