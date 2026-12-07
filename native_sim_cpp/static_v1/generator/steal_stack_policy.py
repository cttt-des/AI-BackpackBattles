"""Exact Crow call to CoreItem.stealStack; no external Item/selector API."""
import copy
import json
import frontend as F
import typed_pass as T

POLICY='steal_stack_consumer'
DOMAIN='exact_crow_lucky_int_steal_stack'
OWNER='gd_core_items/Exclusive/Crow.gd'
CORE='gd_core/CoreItem.gd'
KEY=CORE+'::stealStack'
METHOD='doCooldownEffect'
REFS=tuple('native_sim_cpp/static_v1/'+p for p in (
    'generator/steal_stack_atoms.inc','generator/random_stack_atoms.inc',
    'runtime/buff_runtime.hpp','runtime/event_runtime.hpp','runtime/event_bus.hpp',
    'runtime/visual_runtime.hpp','runtime/rng.hpp','generator/host_methods.inc'))+(
    'native_sim_cpp/stage0/rng.hpp',)

def digest(value):
    return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def actual_node(program):
    owner,fn=program.method(OWNER,METHOD)
    nodes=[n for n,_,_ in F.walk(fn.body) if type(n).__name__=='CallExpr' and
        F.symbol_path(n.callee)=='stealStack']
    if (owner!=OWNER or len(nodes)!=1 or len(nodes[0].args)!=2 or
        F.symbol_path(nodes[0].args[0])!='CoreConst.EventType.Lucky' or
        F.symbol_path(nodes[0].args[1])!='luckToRemove'):
        raise T.Unsupported(POLICY,'exact actual Crow Lucky/luckToRemove call required')
    return fn,nodes[0]

def make_policy(program,contract):
    fn,node=actual_node(program)
    resolved=program.method(OWNER,'stealStack')
    if resolved is None or resolved[0]!=CORE:
        raise T.Unsupported(POLICY,'Crow stealStack must resolve the real common Core method')
    dependencies={}
    for owner,names in ((CORE,('stealStack','giveStacks','character','opponent')),
        ('gd_core/CoreCharacter.gd',('gainStacks','loseStacks')),
        ('gd_core/CoreBuff.gd',('gainStacks','loseStacks','changeCurrentLogShowLabel'))):
        for name in names:
            target=program.method(owner,name)
            if target is None or target[0]!=owner:
                raise T.Unsupported(POLICY,'actual common stack dependency is absent:'+owner+'::'+name)
            dependencies[owner+'::'+name]={'source_sha256':F.sha(program.sources[owner].encode()),
                'method_ast_sha256':digest(target[1])}
    return {'enabled':True,'domain':DOMAIN,
        'source_universe_sha256':digest({p:F.sha(text.encode())for p,text in program.sources.items()}),
        'caller':{'owner':OWNER,'method':METHOD,'source_sha256':F.sha(program.sources[OWNER].encode()),
            'method_ast_sha256':digest(fn),'expression_ast_sha256':digest(node)},
        'bindings':copy.deepcopy({key:contract.get('calls',{}).get(key)for key in
            (KEY,CORE+'::character',CORE+'::opponent')}),
        'source_bindings':copy.deepcopy({key:contract.get('source_bindings',{}).get(key)for key in
            (KEY,CORE+'::character',CORE+'::opponent')}),
        'by_name':{n:program.by_name.get(n)for n in ('Crow','CoreItem','CoreConst')},
        'dependencies':dependencies,
        'refs':[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in REFS]}

def resolved_target(lowerer,node):
    kind=type(node).__name__
    if kind=='SuperCallExpr':
        if node.method!='stealStack':return None
        return lowerer.program.method(lowerer.owner,node.method,start_at_base=True)
    if kind!='CallExpr':return None
    callee=node.callee
    if type(callee).__name__=='IdentExpr' and callee.name=='stealStack':
        if 'stealStack' in lowerer.locals:
            raise T.Unsupported('stealStack','stealStack is shadowed by a local/parameter')
        return lowerer.program.method(lowerer.leaf,'stealStack')
    if type(callee).__name__=='AttrExpr' and callee.attr=='stealStack':
        if F.symbol_path(callee.recv)!='self':
            raise T.Unsupported('stealStack','external Item.stealStack is not opened')
        return lowerer.program.method(lowerer.leaf,'stealStack')
    return None

def lower(lowerer,node,path):
    target=resolved_target(lowerer,node)
    if target is None or target[0]!=CORE:return None
    policy=lowerer.contract.get(POLICY,{})
    if (policy.get('enabled')is not True or lowerer.owner!=OWNER or lowerer.leaf!=OWNER or
        lowerer.current_method!=METHOD or policy!=make_policy(lowerer.program,lowerer.contract)):
        raise T.Unsupported(path,'Core.stealStack needs exact enabled Crow Source consumer proof')
    fn,actual=actual_node(lowerer.program)
    if (node is not actual or digest(node)!=policy['caller']['expression_ast_sha256'] or
        any(n in lowerer.locals for n in ('self','CoreConst','stealStack')) or
        lowerer.program.by_name.get('CoreConst')!='gd_core/CoreConst.gd'):
        raise T.Unsupported(path,'stealStack must retain its actual unshadowed Crow call node')
    values,binding=lowerer.session.bound_arguments(lowerer,KEY,node.args,path)
    if [v.type for v in values]!=['i64','i64'] or binding not in policy['bindings'][KEY]:
        raise T.Unsupported(path,'Crow stealStack supports only actual Int type/amount with default parent')
    if values[0].op!='literal' or values[0].data!=101:
        raise T.Unsupported(path,'Crow stealStack signal domain must remain Lucky101')
    lowerer.session.require_host_dependencies(lowerer.leaf,KEY,binding)
    lowerer.require_phase(binding,path)
    return T.Value('event','call',values,{'key':KEY,'receiver':False,'binding':binding})
