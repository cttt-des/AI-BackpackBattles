"""One actual Bomb useStacks expression; no new public Character binding."""
import copy
import json
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

POLICY='bomb_stack_consumer'
OWNER='gd_core_items/Exclusive/Bomb.gd'
CORE='gd_core/CoreItem.gd'
ITEM='gd_core_items/Item.gd'
CHAR='gd_core/CoreCharacter.gd'
CONST='gd_core/CoreConst.gd'
PATH='$.body[0].branches[0].body[2].body[2].expr'
KEY='projection::bomb_use_stacks'
UNIVERSE='6cccf196a7abb1192a751f88e3da657d329ba30873c404d558b3aa84dc13fe0c'
CLASS_SHA='d2be952447e72062ccf1cb7013f7284de585a3c6836da96bf534e2683c79e705'
BODY_SHA='cd729f0e6df86d708a7c7aba9a786b96d9a7591799c3dbcf34b49f3f1d31bd1b'
READY_SHA='2922dbf269eae86d589741684c58fd3f1f3c8d7d259cd010309314adaf1f895a'
CLASS_PINS={
 CORE:'4707dc95d98f6a6a9045cfbcd87acc872f2d85ee57e11275af57dad9fb0f2b23',
 ITEM:'f69432a18bb9bfb49825794377e993299848e45a989be20df4c201fcc428b972',
 CHAR:'3812f22d04ed8f95cfdd85cb9c1357c63dde523a459f1737533394ed30845d91',
 CONST:'dfd5ae7bfcccdd77cdc4de8013902d3aab81bc40608ca8d641ddd9a21cf77bc2',
 'gd_core/CoreBuff.gd':'99e17dfa3a7debcabf03a0d609d265187e967d8c5d81e3c0ac03181680467acf',
 'gd_core/CoreCombatLog.gd':'668a2ce97900d2d85eb92a831b2ea45ca17098ca2e4e55e7626cb7466996ccbb',
 'gd_core/CoreEventBus.gd':'1470cd4ecca67ffed200667b1146d5368a267010b9d52fa2a07574805ccb6bcc'}
BINDING={'args':['i64','i64','item'],'result':'event',
    'cpp':'h.rule_bomb_use_stacks({recv}, {arg0}, {arg1}, {arg2})',
    'phase':'after_setup'}
# The actual transition can synchronously dispatch or append to an existing
# delayed queue. NEVER add emits_signals:[], readonly or a closed fanout.
CHARACTER={'args':[],'cpp':'h.rule_base_character({self})','result':'character'}
STACKS=[{'args':['i64'],'cpp':'h.rule_sustain_get_stacks({recv}, {arg0})',
    'emits_signals':[],'phase':'after_setup','ready_effect':'readonly_no_dispatch','result':'i64'}]
BUFFS={'args':[],'cpp':'h.rule_core_const_buffs()','emits_signals':[],
    'producer_nonempty':True,'ready_effect':'readonly_no_dispatch',
    'receiver_class':CONST,'receiver_symbol':'CoreConst','result':'i64_enum_view'}
ENUM_VIEW={'borrowed_static_storage':True,'cpp':'static_v1::I64EnumView',
    'element':'i64','immutable_elements':True,'iteration':'snapshot_length'}
COOLDOWN={'args':[],'cpp':'h.rule_item_cooldown_effect({recv})',
    'external_entry_required':['doCooldownEffect'],'result':'void'}
# These existing common entries intentionally have a distinct typed external
# name. Permit their complete original rows,not arbitrary method remapping.
BASE_ENTRIES={'gainsStack_truth':{'args':['i64'],'method':'gainsStack',
    'result':'bool','stack_truth_projection':'numeric_or_null'},
    **{'onStateChanged_'+t:{'args':[t],'dependency_only':True,
        'method':'onStateChanged','result':'void'}for t in ('bool','i64','f64')}}
FROZEN={
 'static_v1/generator/scalar_views.hpp':'9932e97fb9d6f09a55ce61a3b9a3fdf21a2994190385544c7e5b3f27432ad76c',
 'static_v1/generator/scalar_view_atoms.inc':'acc0e50f4e30586630f2e0130b2b465c9b82de55ad2804e6e9285df38716dc8a',
 'static_v1/runtime/buff_runtime.hpp':'5649b5d7e5f543e683a131e1930fd13e11872fa36c94139420a1aa33fd4afe16',
 'static_v1/runtime/event_runtime.hpp':'8bdd08b254e8a7bdf7005be3a133d9ec7b48c2ff98064008409f92c296ed1d43',
 'versions/1.1.10/gen/shards/shard_00.cpp':'1861ed466b996863cb8bceff4b51b54002ff570adde15d750a15c1d3d4cb927b',
 'versions/1.1.10/gen/shards/shard_02.cpp':'cd1a04c7102c76daf56dda7347168c0b86eaf55e35df1fd0fc7622c2f355a281',
 'versions/1.1.10/gen/shards/shard_05.cpp':'7b36453e0df25ecd6e9c16e03fc5b425468c56986f7ec6eb76e69e7546cbb325',
 'versions/1.1.10/gen/shards/shard_07.cpp':'e04cd30a7943699b237e4146ea0a4d457243c2888e885c5ca05947dccb3cfff2',
 'versions/1.1.10/gen/shards/shard_10.cpp':'996b0d01c231d6a1d3021d9bb07f3a7fb89cf8551cd58840b3672114c3c38d8e'}
FUNCTIONS=(
 ('native_sim_cpp/static_v1/generator/host_methods.inc','EntityId rule_base_character(EntityId self)'),
 ('native_sim_cpp/static_v1/runtime/core_runtime.hpp','EventId create_stack_event('),
 ('native_sim_cpp/static_v1/runtime/core_runtime.hpp','void emit_stack_changed('),
 ('native_sim_cpp/static_v1/runtime/core_runtime.hpp','void buff_label('),
 ('native_sim_cpp/static_v1/generator/sustain_atoms.inc','I64 rule_sustain_get_stacks('))
FUNCTION_SHA=(
 'ff2e67b3d97609f1e47da8ea47ca6bd89febd4a2ac34b0421d166048b187e459',
 'c05a288b0caa0f3a963b9f9096a5be156b8ee1716f729b9ec60bc5cff344d62e',
 '32c74cd2ac21692b234ca6c516e559893976bb40fe5afe1e58182964227106fb',
 '4488ce6244d6512dcdaaad070183f8a0292ebb88ac4847240443a67498b29ef8',
 '16f309b8e684cadcdb4bfe7b2faef72a2493f3ddcfffa136e2d1a04e6e984b30')
FILES=tuple('native_sim_cpp/'+p for p in (
 'static_v1/generator/bomb_stack_atoms.inc','static_v1/runtime/battle_state.hpp',
 'static_v1/runtime/event_bus.hpp','static_v1/runtime/visual_runtime.hpp',
 'static_v1/runtime/numeric.hpp','static_v1/runtime/rng.hpp','stage0/rng.hpp',
 'versions/1.1.10/gd_rt.cpp','versions/1.1.10/gen/shards/shard_02.cpp',
 'versions/1.1.10/gen/shards/shard_05.cpp'))

def digest(value):
    return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def fail(reason):raise T.Unsupported(POLICY,reason)

def node(program):
    if digest({s:F.sha(t.encode())for s,t in program.sources.items()})!=UNIVERSE:
        fail('complete Source factory/writer/observer universe changed')
    for owner,sha in CLASS_PINS.items():
        if owner not in program.classes or digest(program.classes[owner].decl)!=sha:
            fail('actual producer/writer class AST changed:'+owner)
    if (program.lineage(OWNER)!=[OWNER,ITEM,CORE] or
        digest(program.classes[OWNER].decl)!=CLASS_SHA or
        program.by_name.get('Bomb')!=OWNER or program.by_tree['gd_core_items'].get('Bomb')!=OWNER or
        program.by_name.get('CoreConst')!=CONST):fail('actual Bomb class/MRO/resolution changed')
    fn=program.method(OWNER,'doCooldownEffect')
    ready=program.method(OWNER,'_readyInit')
    if (fn is None or fn[0]!=OWNER or digest(fn[1])!=BODY_SHA or
        ready is None or ready[0]!=OWNER or digest(ready[1])!=READY_SHA):
        fail('complete actual Bomb business/ready changed')
    calls=[(n,p)for n,p,_ in F.walk(fn[1])if type(n).__name__=='CallExpr'and
        type(n.callee).__name__=='AttrExpr'and n.callee.attr=='useStacks']
    if len(calls)!=1:fail('one actual useStacks expression required')
    n,path=calls[0]
    # F.walk's path belongs to the original FuncDecl; authenticate the whole
    # method above and the exact parent structure rather than accepting clones.
    loop=fn[1].body[0].branches[0][1][2]
    if (type(loop).__name__!='ForStmt' or loop.var!='buff' or
        F.symbol_path(loop.seq.callee)!='CoreConst.getBuffs' or loop.seq.args or
        len(loop.body)!=3 or loop.body[2].expr is not n or
        type(n.callee.recv).__name__!='CallExpr' or
        type(n.callee.recv.callee).__name__!='IdentExpr' or
        n.callee.recv.callee.name!='character' or n.callee.recv.args or
        len(n.args)!=3 or [F.symbol_path(a)for a in n.args]!=['buff','numStacks','self'] or
        program.method(OWNER,'character')[0]!=CORE or program.method(CHAR,'useStacks')[0]!=CHAR):
        fail('actual finite foreach/live receiver/Int local/self/defaultNull parent changed')
    for name in ('self','character','useStacks','CoreConst'):
        if name in program.fields(OWNER):fail('Source receiver/call/class shadow:'+name)
    return n

def guard_contract(contract):
    """Root calls unconditionally before Host lookup, including missing/off."""
    own={'_readyInit','doCooldownEffect'}
    protected={OWNER+'::'+m for m in own}|{CHAR+'::useStacks',CHAR+'::getStacks',CORE+'::character'}
    names=own|{'useStacks'}
    for section in ('calls','static_calls','literal_methods','literal_calls','entries','helper_signatures','entry_points'):
        for key,rows in contract.get(section,{}).items():
            for row in rows if isinstance(rows,list)else[rows]:
                if not isinstance(row,dict):continue
                if 'rule_bomb_use_stacks'in str(row.get('cpp','')):
                    fail('private bridge cannot be exported through another Host binding')
                if section=='calls'and key=='item::doCooldownEffect'and row==COOLDOWN:continue
                if section=='calls'and key==CORE+'::character'and row==CHARACTER:continue
                if section=='calls'and key=='character::getStacks'and rows==STACKS:continue
                target=str(row.get('owner'))+'::'+str(row.get('method',key.rsplit('::',1)[-1]))
                if (key in protected or row.get('source_method')in protected or target in protected or
                    key in names|{'item::'+m for m in names}|{'character::useStacks'}and
                    any(k in row for k in ('cpp','source_method','owner')) or
                    section=='entry_points'and row.get('method')in own and row.get('method')!=key):
                    fail('actual Bomb/Character Source cannot be Host overridden:'+section+':'+key)
                if key==KEY:fail('private bridge is not a general contract entry')
    for section in ('fields','attributes'):
        for key,row in contract.get(section,{}).items():
            if (key in {OWNER+'::damFactor',OWNER+'::activationParticles','item::damFactor','item::activationParticles'}or
                isinstance(row,dict)and row.get('owner')==OWNER):
                fail('Bomb fields must retain canonical Source storage')

def make_policy(program,contract):
    n=node(program);guard_contract(contract)
    import chess_protocol_policy as Chess
    for entry,row in contract.get('entry_points',{}).items():
        if Chess.authorize_entry_extension(contract,entry,row):continue
        if entry in BASE_ENTRIES and row==BASE_ENTRIES[entry]:continue
        if (isinstance(row,dict)and row.get('method',entry)!=entry and
            (program.method(OWNER,entry)is not None or program.method(OWNER,row.get('method',''))is not None)):
            fail('actual Bomb entry cannot remap an inherited Source method')
    for section,key,expected in (('calls',CORE+'::character',CHARACTER),
        ('calls','character::getStacks',STACKS),('static_calls','CoreConst.getBuffs',BUFFS)):
        if contract.get(section,{}).get(key)!=expected:fail('canonical live producer differs:'+key)
    if contract.get('views',{}).get('i64_enum_view')!=ENUM_VIEW:
        fail('complete immutable finite enum iteration schema changed')
    for path,sha in FROZEN.items():
        if F.sha((F.ROOT/'native_sim_cpp'/path).read_bytes())!=sha:fail('frozen primitive changed:'+path)
    for (path,marker),sha in zip(FUNCTIONS,FUNCTION_SHA):
        if F.sha(cpp_function(path,marker).encode())!=sha:fail('actual Character/event/label primitive changed:'+marker)
    runtime=list(json.loads(F.RUNTIME.read_bytes())['items'].values())
    if runtime[52]['script'].removeprefix('res://')!=OWNER:fail('actual registry52 changed')
    methods={}
    for owner,names in ((OWNER,('_readyInit','doCooldownEffect')),(CORE,('character','setup')),
        (CHAR,('getStacks','useStacks')),('gd_core/CoreBuff.gd',('loseStacks','changeCurrentLogShowLabel')),
        ('gd_core/CoreCombatLog.gd',('createEvent_Stack',)),(CONST,('getBuffs',)),
        ('gd_core/CoreEventBus.gd',('setLoggingMode','emitEvent','emitAndLog','flushLoggingQueue'))):
        for name in names:
            actual,fn=program.method(owner,name)
            methods[owner+'::'+name]={'owner':actual,'ast':digest(fn),
                'source_sha256':F.sha(program.sources[program.classes[actual].source].encode())}
    return {'enabled':True,'domain':'exact52_original_useStacks_Int_foreach_defaultNull_parent',
        'source_universe_sha256':UNIVERSE,'node_sha256':digest(n),'binding':copy.deepcopy(BINDING),
        'methods':methods,'primitives':copy.deepcopy({'character':CHARACTER,'getStacks':STACKS,'getBuffs':BUFFS,'enum_view':ENUM_VIEW}),
        'source_bindings':copy.deepcopy({k:contract.get('source_bindings',{}).get(k)for k in
            (CORE+'::character','character::getStacks','static::CoreConst.getBuffs')}),
        'frozen_cpp':dict(FROZEN),
        'functions':[{'path':p,'marker':m,'sha256':F.sha(cpp_function(p,m).encode())}for p,m in FUNCTIONS],
        'files':[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in FILES],
        'result':'Original nullable Event;actual caller discards it. No Event amount/type projection or new payload. Buff creates/logs/dispatches/labels through existing production hooks.',
        'fanout':'OPEN: no queue/mode/flush in bridge;original loop and delayed flush remain Source,including old queue and reentry.',
        'cost':'No per-item state,Source slot,selector,finite-key/receiver-range hot guard;one Nullreceiver branch plus existing Buff use.'}

def validate(program,contract):
    proof=contract.get(POLICY,{})
    if proof.get('enabled')is not True or proof!=make_policy(program,contract):
        fail('complete Source/primitive authorization missing or different')

def lower(lowerer,n,path):
    kind=type(n).__name__
    spelling=(n.method if kind=='SuperCallExpr'else
        n.callee.name if kind=='CallExpr'and type(n.callee).__name__=='IdentExpr'else
        n.callee.attr if kind=='CallExpr'and type(n.callee).__name__=='AttrExpr'else None)
    if spelling!='useStacks':return None
    # Other consumers keep their ordinary lowering/rejection. This bridge
    # neither authorizes nor steals their Character calls.
    if lowerer.owner!=OWNER:
        if n is node(lowerer.program):fail('actual Bomb node cannot be moved to another owner')
        return None
    if (lowerer.leaf!=OWNER or lowerer.current_method!='doCooldownEffect' or
        kind!='CallExpr' or type(n.callee).__name__!='AttrExpr' or path!=PATH):
        fail('bridge requires actual Bomb leaf/method/AttrCall/path')
    if {'self','character','useStacks','CoreConst','damFactor'}&set(lowerer.locals):
        fail('actual Source actor/method/state is shadowed')
    if not getattr(lowerer.session,'_bomb_stack_authenticated',False):
        validate(lowerer.program,lowerer.contract);lowerer.session._bomb_stack_authenticated=True
    if node(lowerer.program)is not n:fail('new/cloned/foreign node is outside exact Source')
    # Build values in Source argument order; emitter ANF also records that
    # arguments precede the virtual receiver (including a Null void call).
    values=[lowerer.expr(a,path+'.args['+str(i)+']')for i,a in enumerate(n.args)]
    receiver=lowerer.expr(n.callee.recv,path+'.recv')
    if ([v.type for v in values]!=BINDING['args']or
        [(v.op,v.data)for v in values]!=[('local','buff'),('local','numStacks'),('self',None)]or
        receiver.type!='character'or receiver.op!='call'or receiver.children or
        receiver.data.get('key')!=CORE+'::character'or receiver.data.get('binding')!=CHARACTER):
        fail('actual Int foreach key/count/self and live canonical Character required')
    lowerer.session.require_host_dependencies(lowerer.leaf,KEY,BINDING)
    lowerer.require_phase(BINDING,path)
    return T.Value('event','call',[receiver,*values],{'key':KEY,'receiver':True,
        'binding':copy.deepcopy(BINDING),'args_before_receiver':True,'evaluation_order':[1,2,3,0]})

def make_fragment(program,main):
    proof=make_policy(program,main)
    deps={}
    frozen=[{'path':'native_sim_cpp/'+p,'sha256':s}for p,s in FROZEN.items()if '/gen/'in p]
    for key,row in proof['methods'].items():
        source,name=key.rsplit('::',1)
        deps['bomb_stack_dependency::'+key]={'source':row['owner'],'method':name,
            'effective_source_sha256':row['source_sha256'],'method_ast_sha256':row['ast'],
            'frozen_cpp':copy.deepcopy(frozen)}
    return {'schema_version':1,'fragment_only':True,'native_passed':False,POLICY:proof,
        'source_bindings':deps,
        'integration':{
            'Compiler':'Global validate when enabled;guard_contract before Host override lookup even off/missing;expression prehook lower before generic AttrCall. Record private host key;no new calls/static_calls/entries/fields.',
            'Host':'Include bomb_stack_atoms.inc inside Runtime after Host exposes existing stacks/stop. Reuse actual stacks.use and production Event/Bus/visual hooks.',
            'scope':'Only actual Bomb52 doCooldownEffect original useStacks ExprStmt. All loop/queue/count/consume/effect Source stays normal Lowerer. Root finite target and Native still required;no whole52 claim.'}}
