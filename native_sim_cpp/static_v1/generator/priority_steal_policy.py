"""HeartofDarkness's exact Int/Null/getBuffs/Regeneration priority call."""
import copy
import json
import frontend as F
import typed_pass as T

POLICY='priority_steal_consumer'
DOMAIN='exact_heart_darkness_default_buff_view_regeneration_priority'
OWNER='gd_core_items/HeartofDarkness.gd'
CORE='gd_core/CoreItem.gd'
CONST='gd_core/CoreConst.gd'
KEY=CORE+'::stealRandomBuff'
FIELD=OWNER+'::numStealedBuffs'
METHOD='doCooldownEffect'
METHOD_HASH='f67d3a48317775d09ec0a7527f0f43ed79ee91cd88d1e4825d9ba09e8194fb21'
ARGS=['i64','null','i64_enum_view','i64']
BINDING={'args':ARGS,'result':'void',
    'cpp':'h.rule_steal_random_buff_priority_enum({self}, {arg0}, no_event, {arg2}, {arg3})',
    'phase':'after_setup','dispatches':['opponent','character']}
REFS=tuple('native_sim_cpp/'+p for p in (
    'static_v1/generator/priority_steal_atoms.inc',
    'static_v1/generator/random_stack_atoms.inc',
    'static_v1/generator/steal_buff_atoms.inc',
    'static_v1/generator/steal_buff_selected_atoms.inc',
    'static_v1/generator/scalar_views.hpp','static_v1/generator/scalar_view_atoms.inc',
    'static_v1/runtime/buff_runtime.hpp','static_v1/runtime/event_runtime.hpp',
    'static_v1/runtime/event_bus.hpp','static_v1/runtime/visual_runtime.hpp',
    'stage0/rng.hpp','versions/1.1.10/gd_rt.cpp',
    'versions/1.1.10/gen/shards/shard_00.cpp','versions/1.1.10/gen/shards/shard_07.cpp',
    'versions/1.1.10/gen/shards/shard_15.cpp'))

def digest(value):
    return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def actual_node(program):
    target=program.method(OWNER,METHOD)
    if (target is None or target[0]!=OWNER or digest(target[1])!=METHOD_HASH or
            program.lineage(OWNER)!=[OWNER,'gd_core_items/Item.gd',CORE]):
        raise T.Unsupported(POLICY,'actual HeartofDarkness method/MRO changed')
    fn=target[1];node=fn.body[0].expr
    if (type(node).__name__!='CallExpr' or F.symbol_path(node.callee)!='stealRandomBuff' or len(node.args)!=4 or
        F.symbol_path(node.args[0])!='numStealedBuffs' or type(node.args[1]).__name__!='LitExpr' or node.args[1].kind!='null' or
        type(node.args[2]).__name__!='CallExpr' or F.symbol_path(node.args[2].callee)!='CoreConst.getBuffs' or node.args[2].args or
        F.symbol_path(node.args[3])!='CoreConst.EventType.Regeneration' or program.method(OWNER,'stealRandomBuff')[0]!=CORE):
        raise T.Unsupported(POLICY,'exact Int amount,Null parent,getBuffs and Regeneration Source call required')
    return fn,node

def make_policy(program,contract):
    fn,node=actual_node(program)
    rows=contract.get('calls',{}).get(KEY,[])
    rows=rows if isinstance(rows,list)else[rows]
    if [row for row in rows if row.get('args')==ARGS]!=[BINDING]:
        raise T.Unsupported(POLICY,'one exact new priority overload with open flush fanout required')
    if FIELD in contract.get('fields',{}):
        raise T.Unsupported(POLICY,'numStealedBuffs needs canonical generated field binding')
    decls=[v for v in program.classes[OWNER].decl.vars if v.name=='numStealedBuffs']
    if (len(decls)!=1 or decls[0].is_const or decls[0].type_ann is not None or decls[0].init is not None or
            program.fields(OWNER)['numStealedBuffs'][0]!=OWNER):
        raise T.Unsupported(POLICY,'actual owned amount declaration required')
    producer=contract.get('static_calls',{}).get('CoreConst.getBuffs',{})
    if producer!={'args':[],'cpp':'h.rule_core_const_buffs()','emits_signals':[],
        'producer_nonempty':True,'ready_effect':'readonly_no_dispatch','receiver_class':CONST,
        'receiver_symbol':'CoreConst','result':'i64_enum_view'}:
        raise T.Unsupported(POLICY,'existing exact getBuffs enum-view producer required')
    if program.by_name.get('CoreConst')!=CONST or 'CoreConst' in program.fields(OWNER):
        raise T.Unsupported(POLICY,'CoreConst class receiver is shadowed')
    registered=[i for i,row in enumerate(json.loads(F.RUNTIME.read_bytes())['items'].values())
        if row['script'].removeprefix('res://')==OWNER]
    if registered!=[217]:raise T.Unsupported(POLICY,'only actual registered HeartofDarkness217 is admitted')
    methods={}
    for owner,names in ((OWNER,('doCooldownEffect','_readyInit','onPrepare','onRegenChanged','getTriggerPriority','onStateChanged')),
        (CORE,('stealRandomBuff','pickRandomStacks','giveStacks','character','opponent')),
        ('gd_core/CoreUtil.gd',('dictAdd','dictSub')),
        ('gd_core/CoreCharacter.gd',('getStacks','loseStacks','gainStacks')),
        ('gd_core/CoreBuff.gd',('loseStacks','gainStacks','changeCurrentLogShowLabel')),
        (CONST,('getBuffs',))):
        for name in names:
            actual,method=program.method(owner,name)
            if actual!=owner:raise T.Unsupported(POLICY,'owned Source dependency required:'+owner+'::'+name)
            methods[owner+'::'+name]={'source_sha256':F.sha(program.sources[owner].encode()),'method_ast_sha256':digest(method)}
    writers=[]
    for owner,info in program.classes.items():
        fields=program.fields(owner)
        if 'numStealedBuffs' not in fields or fields['numStealedBuffs'][0]!=OWNER:continue
        for method in info.decl.funcs:
            for assignment,path,_ in F.walk(method.body):
                if type(assignment).__name__=='AssignStmt' and F.symbol_path(assignment.target)in('numStealedBuffs','self.numStealedBuffs'):
                    if owner!=OWNER or method.name!='_readyInit':
                        raise T.Unsupported(POLICY,'amount acquired another Source writer')
                    writers.append([owner,method.name,path,digest(assignment)])
    if len(writers)!=1:raise T.Unsupported(POLICY,'one original ready amount assignment required')
    keys=(KEY,CORE+'::opponent',CORE+'::character')
    return {'enabled':True,'domain':DOMAIN,'owner':OWNER,'registered_kinds':[217],'method':METHOD,
        'method_ast_sha256':digest(fn),'expression_ast_sha256':digest(node),
        'source_universe_sha256':digest({p:F.sha(s.encode())for p,s in program.sources.items()}),
        'field':FIELD,'field_ast_sha256':digest(decls[0]),'field_writers':writers,'methods':methods,
        'calls':copy.deepcopy({key:contract.get('calls',{}).get(key)for key in keys}),
        'static_calls':{'CoreConst.getBuffs':copy.deepcopy(producer)},
        'source_bindings':copy.deepcopy({key:contract.get('source_bindings',{}).get(key)for key in(*keys,'static::CoreConst.getBuffs')}),
        'primitive_files':[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in REFS],
        'fanout':'flush may emit any previously queued event;no emits_signals empty/closed fanout claim',
        'scope':'Only actual Int217/Null parent/fixed101..107 getBuffs view/Int102;old default and Fedora bindings remain unchanged.'}

def candidate(lowerer,node):
    kind=type(node).__name__
    if kind=='SuperCallExpr':
        if node.method!='stealRandomBuff':return False
        target=lowerer.program.method(lowerer.owner,node.method,start_at_base=True)
    elif kind=='CallExpr':
        callee=node.callee
        if type(callee).__name__=='IdentExpr' and callee.name=='stealRandomBuff':
            target=lowerer.program.method(lowerer.leaf,callee.name)
        elif type(callee).__name__=='AttrExpr' and callee.attr=='stealRandomBuff':
            target=lowerer.program.method(lowerer.leaf,callee.attr)if F.symbol_path(callee.recv)=='self'else None
            if len(node.args)>=4 and not(type(node.args[3]).__name__=='LitExpr' and node.args[3].kind=='null') and F.symbol_path(callee.recv)!='self':
                raise T.Unsupported('priority_steal','external Item priority steal is not opened')
        else:return False
    else:return False
    if target is None or target[0]!=CORE or len(node.args)<4:return False
    # Every formerly admitted4arg shape has literalNull priority. Do not touch
    # those,Coil's shorter defaults or Fedora's3arg selected IntArray overload.
    return not(type(node.args[3]).__name__=='LitExpr' and node.args[3].kind=='null')

def lower(lowerer,node,path):
    if not candidate(lowerer,node):return None
    policy=lowerer.contract.get(POLICY,{})
    if (policy.get('enabled')is not True or lowerer.owner!=OWNER or lowerer.leaf!=OWNER or
            lowerer.current_method!=METHOD or policy!=make_policy(lowerer.program,lowerer.contract)):
        raise T.Unsupported(path,'nonnull priority steal needs exact enabled HeartofDarkness consumer proof')
    _,actual=actual_node(lowerer.program)
    if (node is not actual or {'self','CoreConst','numStealedBuffs','stealRandomBuff'}&set(lowerer.locals)):
        raise T.Unsupported(path,'priority steal must retain its actual unshadowed Source call node')
    values,binding=lowerer.session.bound_arguments(lowerer,KEY,node.args,path)
    if ([v.type for v in values]!=ARGS or binding!=BINDING or values[0].op!='field' or values[0].data!=FIELD or
            values[1].op!='null_selector' or values[2].op!='call' or
            values[2].data.get('key')!='static::CoreConst.getBuffs' or values[2].children or
            values[2].data.get('binding')!=lowerer.contract['static_calls']['CoreConst.getBuffs'] or
            values[3].op!='literal' or values[3].data!=102):
        raise T.Unsupported(path,'priority steal must retain Int field,Null selector,actual enum producer and Int102')
    session=lowerer.session
    if not session.automatic_scalar_state:
        raise T.Unsupported(path,'priority amount requires canonical generated state')
    canonical=session.scalar_binding(OWNER,FIELD)
    if canonical.get('type')!='i64' or lowerer.used_fields.get(FIELD)!=canonical:
        raise T.Unsupported(path,'priority amount actual field binding differs from canonical generated state')
    session.require_host_dependencies(lowerer.leaf,KEY,binding)
    lowerer.require_phase(binding,path)
    session.host_calls.add(KEY)
    return T.Value('void','call',values,{'key':KEY,'receiver':False,'binding':binding})
