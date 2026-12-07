"""Three exact Character calls;no public Character loss/scalar expansion."""
import copy
import json
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

POLICY='character_tail_consumers'
CORE='gd_core/CoreItem.gd'
CHAR='gd_core/CoreCharacter.gd'
CONST='gd_core/CoreConst.gd'
WING='gd_core_items/Exclusive/WingedBoots.gd'
WAR='gd_core_items/Exclusive/WarScythe.gd'
MRS='gd_core_items/Exclusive/MrsStruggles.gd'
# Complete caller methods,not an inferred first-blocker shape.
CALLERS={
    'changeDodgeStacks':(WING,'onDamaged',509,'dodges',
        'd0d56290eeca870aa4498a44cd138d0cee13edce13a5eaa44550674818fdc601'),
    'losePoison':(WAR,'onPreDealDamage_early',497,'poisonNeeded',
        '71a1c3a09876e3277ab9e01c8557f790b2f7dcb53ef35ef8185edc667dbb4b69'),
    'loseStacks':(MRS,'doCooldownEffect',296,None,
        '5819b00ed1706ee0604a49d1de7323e0f2910c79461c498ed6114bf71cea5dda')}
BINDINGS={
    'character::changeDodgeStacks':{'args':['i64'],'result':'void',
        'cpp':'h.rule_character_change_dodge_stacks({recv}, {arg0})',
        'phase':'after_setup','emits_signals':[]},
    'character::losePoison':{'args':['i64','item'],'result':'event',
        'cpp':'h.rule_character_lose_poison_tail({recv}, {arg0}, {arg1})','phase':'after_setup'},
    'character::loseStacks':{'args':['i64','i64','item'],'result':'event',
        'cpp':'h.rule_character_lose_buff_tail({recv}, {arg0}, {arg1}, {arg2})','phase':'after_setup'}}
# Loss is deliberately not readonly or declared signal-free. Its synchronous
# callback and subsequent label use the real Buff/EventStore/Bus/visual path.
FILES=tuple('native_sim_cpp/'+x for x in (
    'static_v1/generator/character_tail_atoms.inc',
    'static_v1/generator/shared_scalar_tail_atoms.inc',
    'static_v1/generator/scalar_views.hpp','static_v1/generator/scalar_view_atoms.inc',
    'static_v1/runtime/battle_state.hpp','static_v1/runtime/buff_runtime.hpp',
    'static_v1/runtime/event_runtime.hpp','static_v1/runtime/event_bus.hpp',
    'static_v1/runtime/visual_runtime.hpp','static_v1/runtime/numeric.hpp',
    'static_v1/runtime/rng.hpp','stage0/rng.hpp',
    'versions/1.1.10/gd_rt.hpp','versions/1.1.10/gd_rt.cpp',
    'versions/1.1.10/gen/shards/shard_00.cpp','versions/1.1.10/gen/shards/shard_02.cpp',
    'versions/1.1.10/gen/shards/shard_05.cpp','versions/1.1.10/gen/shards/shard_14.cpp'))
FUNCTIONS=(
    ('native_sim_cpp/static_v1/generator/host_methods.inc','EntityId rule_base_character(EntityId self)'),
    ('native_sim_cpp/static_v1/generator/host_methods.inc','EntityId rule_base_opponent(EntityId self)'))


def digest(value):
    return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())


def nodes(program):
    selected={}
    for name,(owner,method,_,field,expected) in CALLERS.items():
        found=program.method(owner,method)
        lineage=[owner]+(['gd_core_items/Weapon.gd']if owner==WAR else[])+['gd_core_items/Item.gd',CORE]
        if found is None or found[0]!=owner or digest(found[1])!=expected or program.lineage(owner)!=lineage:
            raise T.Unsupported(POLICY,'actual complete Character consumer/MRO changed:'+name)
        matches=[n for n,_,_ in F.walk(found[1].body) if type(n).__name__=='CallExpr' and
                 type(n.callee).__name__=='AttrExpr' and n.callee.attr==name]
        if len(matches)!=1:raise T.Unsupported(POLICY,'one actual Character expression required:'+name)
        node=matches[0];actor='character'if owner==WING else'opponent'
        if (type(node.callee.recv).__name__!='CallExpr' or
            F.symbol_path(node.callee.recv.callee)!=actor or node.callee.recv.args or
            type(node.callee.recv.callee).__name__!='IdentExpr' or
            program.method(owner,actor)[0]!=CORE):
            raise T.Unsupported(POLICY,'actual bare Core actor receiver required:'+name)
        if len(node.args)!=len(BINDINGS['character::'+name]['args']):
            raise T.Unsupported(POLICY,'actual omitted parent/signature required:'+name)
        if field:
            declarations=[d for d in program.classes[owner].decl.vars if d.name==field]
            if (len(declarations)!=1 or declarations[0].type_ann is not None or
                declarations[0].init is not None or declarations[0].is_const or
                program.fields(owner).get(field,(None,))[0]!=owner or
                F.symbol_path(node.args[0])!=field):
                raise T.Unsupported(POLICY,'actual Null-until-ready owned Int amount required')
        if owner==MRS:
            loop=found[1].body[0]
            if (type(loop).__name__!='ForStmt' or loop.var!='buff' or
                type(loop.seq).__name__!='CallExpr' or F.symbol_path(loop.seq.callee)!='CoreConst.getBuffs' or
                loop.seq.args or len(loop.body)!=1 or loop.body[0].expr is not node or
                F.symbol_path(node.args[0])!='buff' or type(node.args[1]).__name__!='LitExpr' or
                node.args[1].kind!='int' or node.args[1].val!=1):
                raise T.Unsupported(POLICY,'original immutable getBuffs/Int1 foreach required')
        if owner!=WING and (type(node.args[-1]).__name__!='IdentExpr' or node.args[-1].name!='self'):
            raise T.Unsupported(POLICY,'actual Item self origin required')
        for spelling in (*CALLERS,'character','opponent','CoreConst'):
            if spelling in program.fields(owner):raise T.Unsupported(POLICY,'method/class receiver shadowed:'+spelling)
        selected[name]=node
    return selected


def make_policy(program,contract):
    selected=nodes(program)
    for key,binding in BINDINGS.items():
        if contract.get('calls',{}).get(key)!=binding:
            raise T.Unsupported(POLICY,'exact Character binding/result/fanout differs:'+key)
    for owner,_,_,field,_ in CALLERS.values():
        if field and owner+'::'+field in contract.get('fields',{}):
            raise T.Unsupported(POLICY,'amount must retain canonical generated state')
    runtime=json.loads(F.RUNTIME.read_bytes())['items']
    for owner,_,kind,_,_ in CALLERS.values():
        if [i for i,r in enumerate(runtime.values())if r['script'].removeprefix('res://')==owner]!=[kind]:
            raise T.Unsupported(POLICY,'actual registry consumer changed')
    producer=contract.get('static_calls',{}).get('CoreConst.getBuffs')
    if producer!={'args':[],'cpp':'h.rule_core_const_buffs()','emits_signals':[],
        'producer_nonempty':True,'ready_effect':'readonly_no_dispatch','receiver_class':CONST,
        'receiver_symbol':'CoreConst','result':'i64_enum_view'}:
        raise T.Unsupported(POLICY,'existing immutable enum-view producer required')
    if program.by_name.get('CoreConst')!=CONST:raise T.Unsupported(POLICY,'CoreConst class receiver changed')
    dependencies={CORE:('character','opponent','setup'),
        CHAR:('changeDodgeStacks','losePoison','loseStacks','takeDamage'),
        'gd_core/CoreBuff.gd':('loseStacks','changeCurrentLogShowLabel'),
        'gd_core/CoreCombatLog.gd':('snapshotCharacterStat',),
        'gd_core/CoreHooks.gd':('snapshotCharacterStat',),CONST:('getBuffs',),
        **{owner:('_readyInit',method,'onPrepare')for owner,method,_,_,_ in CALLERS.values()}}
    methods={}
    for owner,names in dependencies.items():
        for method in names:
            actual,fn=program.method(owner,method)
            # onPrepare is inherited only when the real leaf lacks an override.
            methods[owner+'::'+method]={'actual_owner':actual,'method_ast_sha256':digest(fn),
                'effective_source_sha256':F.sha(program.sources[program.classes[actual].source].encode())}
    keys=(*BINDINGS,CORE+'::character',CORE+'::opponent')
    return {'enabled':True,'domain':'exact_winged_boots_war_scythe_mrs_struggles_character_tail',
        'source_universe_sha256':digest({src:F.sha(text.encode())for src,text in program.sources.items()}),
        'nodes':{name:digest(n)for name,n in selected.items()},
        'lineages':{owner:program.lineage(owner)for owner,_,_,_,_ in CALLERS.values()},
        'methods':methods,'bindings':copy.deepcopy(BINDINGS),
        'source_bindings':copy.deepcopy({key:contract.get('source_bindings',{}).get(key)for key in keys}),
        'producer':copy.deepcopy(producer),'producer_source':copy.deepcopy(contract.get('source_bindings',{}).get('static::CoreConst.getBuffs')),
        'primitive_files':[{'path':path,'sha256':F.sha((F.ROOT/path).read_bytes())}for path in FILES],
        'runtime_functions':[{'path':path,'marker':marker,'sha256':F.sha(cpp_function(path,marker).encode())}for path,marker in FUNCTIONS],
        'source_domain':'After-setup Character identity or Null;Int amounts only;fixed Poison108 or immutable Buff101..107;default Null parent;normal used=false.',
        'fanout':'Losses remain open synchronous/delayed Buff dispatch;no flush,batching or readonly assertion.'}


def validate(program,contract):
    policy=contract.get(POLICY,{})
    if policy.get('enabled')is not True or policy!=make_policy(program,contract):
        raise T.Unsupported(POLICY,'complete Character tail Source/primitive proof missing or changed')


def lower(lowerer,node,path):
    kind=type(node).__name__;name=None
    if kind=='SuperCallExpr' and node.method in CALLERS:name=node.method
    elif kind=='CallExpr':
        if type(node.callee).__name__=='IdentExpr' and node.callee.name in CALLERS:name=node.callee.name
        elif type(node.callee).__name__=='AttrExpr' and node.callee.attr in CALLERS:name=node.callee.attr
    if name is None:return None
    owner,method,_,field,_=CALLERS[name]
    if (lowerer.owner!=owner or lowerer.leaf!=owner or lowerer.current_method!=method or
        kind!='CallExpr' or type(node.callee).__name__!='AttrExpr'):
        raise T.Unsupported(path,'Character tail call is sealed to its actual owner/method/node')
    forbidden={'self','character','opponent','CoreConst',*CALLERS}
    if field:forbidden.add(field)
    if forbidden&set(lowerer.locals):raise T.Unsupported(path,'Character actor/call/amount is shadowed')
    # buff is an intended foreach local;the complete method/node pins its writer.
    if not getattr(lowerer.session,'_character_tail_authenticated',False):
        validate(lowerer.program,lowerer.contract)
        lowerer.session._character_tail_authenticated=True
    if nodes(lowerer.program)[name] is not node:
        raise T.Unsupported(path,'cloned/new Character tail call is not the actual Source expression')
    receiver=lowerer.expr(node.callee.recv,path+'.recv')
    values=[lowerer.expr(arg,path+'.args['+str(i)+']')for i,arg in enumerate(node.args)]
    binding=BINDINGS['character::'+name]
    actor='character'if owner==WING else'opponent'
    if (receiver.type!='character' or receiver.op!='call' or receiver.children or
        receiver.data.get('key')!=CORE+'::'+actor or
        receiver.data.get('binding')!=lowerer.contract['calls'][CORE+'::'+actor] or
        [v.type for v in values]!=binding['args']):
        raise T.Unsupported(path,'actual live Core actor and exact Int/Item argument tags required')
    if field:
        session=lowerer.session;key=owner+'::'+field
        if not session.automatic_scalar_state:raise T.Unsupported(path,'amount needs canonical generated state')
        canonical=session.scalar_binding(owner,key)
        if (values[0].op!='field' or values[0].data!=key or canonical.get('type')!='i64' or
            lowerer.used_fields.get(key)!=canonical):
            raise T.Unsupported(path,'actual owned generated Int amount field required')
    else:
        if values[0].op!='local' or values[0].data!='buff' or values[1].op!='literal' or values[1].data!=1:
            raise T.Unsupported(path,'original finite foreach local and Int1 required')
    if owner!=WING and (values[-1].op!='self' or values[-1].type!='item'):
        raise T.Unsupported(path,'actual Item self origin required')
    key='character::'+name
    lowerer.session.require_host_dependencies(lowerer.leaf,key,binding)
    lowerer.require_phase(binding,path)
    return T.Value(binding['result'],'call',[receiver,*values],{'key':key,'receiver':True,'binding':binding})
