"""Two original consumers of the existing ordered random-stack selector."""
import copy
import json
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

POLICY='random_stack_consumers'
CORE='gd_core/CoreItem.gd'
ARMOR='gd_core_items/CorruptedArmor.gd'
GHOST='gd_core_items/Exclusive/Ghost.gd'
CONST='gd_core/CoreConst.gd'
CHAR='gd_core/CoreCharacter.gd'
EVENT='gd_core/CoreEvent.gd'
UNIVERSE='6cccf196a7abb1192a751f88e3da657d329ba30873c404d558b3aa84dc13fe0c'
PICK=CORE+'::pickRandomStacks'
USE=CORE+'::useRandomBuffs'
FIELD=ARMOR+'::movedDebuffs'
METHODS={'pickRandomStacks','useRandomBuffs'}
PICK_BINDING={'args':['i64_enum_view','i64','character'],'result':'stack_picks',
 'cpp':'h.rule_pick_positive_stacks_enum({arg0}, {arg1}, {arg2})','phase':'after_setup','emits_signals':[]}
USE_BINDING={'args':['i64'],'result':'use_one_buff_result',
 'cpp':'h.rule_use_one_random_buff({self}, {arg0})','phase':'after_setup','dispatches':['character']}
BINDINGS={PICK:PICK_BINDING,USE:USE_BINDING}
VIEWS={'stack_picks':{'cpp':'static_v1::buffs::Picked','element':'i64',
 'iteration':'snapshot_length','immutable_elements':True,
 'length_cpp':'({view}).count','element_cpp':'static_cast<I64>(({view}).entries[{index}].type)'},
 'use_one_buff_result':{'cpp':'static_v1::random_stacks::UseOneBuffResult'}}
CALL_DIGESTS={CORE+'::character':'6c2acf0fcc8f7696cf3e02119c7ff935a61a90fa7e0a6015cc5ffc7f114b92de',
 CORE+'::opponent':'f139f3896b01c1a5637a328157a92ebd4c2b83481de1800cee6d00a73629ea64',
 CORE+'::giveStacks':'26bbdb8c9cbaa4e238f51f0c7b9798ad82ad33334029f374ce5db9fd9c1eb5b8',
 'character::loseStacks':'d4dd81cb2298493fd53b23108eff28e2f662d4fdfa93d7c414644792397f3496',
 CORE+'::heal':'fe82c2c36a16eabe04740386aacafcff42b8ac18a76523083e9f7cfbd03b318d'}
ENUM_DIGESTS={'CoreConst.getBuffs':'4e3eae2df6ea150e4a3417b256f675a7a9dc7f4db5635dfa5c845d5bf05c88ce',
 'CoreConst.getDebuffs':'753ce2154578f06d907801ebf35d49e12c164379dc76215e435c89eeb2187196'}
COOLDOWN_DISPATCH_SHA='245cf7f829d863863675f11a02359db2b6494ac57bd7c6e99ba24496569576b6'
PARAMS_AST_SHA='d26aadbfb8bdeb24190486d967f57df55022da29c92eb037bb73b1e952b09595'
CPP_FUNCTIONS=(
 ('native_sim_cpp/static_v1/generator/random_stack_atoms.inc','buffs::Picked rule_random_pick_snapshot(',
  '7110b28e47036ad2fa8c510f94ddf1e59d4007fe99b61616a0c10e0931cd69a8'),
 ('native_sim_cpp/static_v1/generator/character_tail_atoms.inc','EventId rule_character_lose_buff_tail(',
  'b50dc85267bb4dca8e63f7f7640e19e50e171b7e81d843ea9a78ced074656b1f'),
 ('native_sim_cpp/static_v1/runtime/core_runtime.hpp','EventId create_stack_event(',
  'c05a288b0caa0f3a963b9f9096a5be156b8ee1716f729b9ec60bc5cff344d62e'))
FILES=tuple('native_sim_cpp/'+s for s in (
 'static_v1/generator/random_stacks_ref.hpp','static_v1/generator/random_stacks_atoms.inc',
 'static_v1/generator/random_stack_atoms.inc','static_v1/generator/character_tail_atoms.inc',
 'static_v1/generator/scalar_views.hpp','static_v1/generator/scalar_view_atoms.inc',
 'static_v1/runtime/buff_runtime.hpp','static_v1/runtime/event_runtime.hpp','static_v1/runtime/event_bus.hpp',
 'static_v1/runtime/battle_state.hpp','static_v1/runtime/visual_runtime.hpp','static_v1/runtime/numeric.hpp',
 'static_v1/runtime/core_runtime.hpp',
 'versions/1.1.10/gd_rt.cpp','versions/1.1.10/gen/shards/shard_00.cpp',
 'versions/1.1.10/gen/shards/shard_02.cpp','versions/1.1.10/gen/shards/shard_03.cpp',
 'versions/1.1.10/gen/shards/shard_05.cpp','versions/1.1.10/gen/shards/shard_10.cpp',
 'versions/1.1.10/gen/shards/shard_11.cpp','versions/1.1.10/gen/shards/shard_12.cpp',
 'versions/1.1.10/gen/shards/shard_13.cpp'))
EXPECTED_METHODS={ARMOR:'b9f48752c7a6c3b8bd367718f69a6877afc582623c896a28e366c44f07786b87',
 GHOST:'71909d6ffcdf23c2c4957b2671175eb16f4f28932e5503996ac6d4b3e18cd40f'}
CLASS_SHA={ARMOR:'468111a1a71c27c9198610124c371619a0be2bf20d5abbe7f9be6342e47a75f5',
 GHOST:'4e1e3717e6ff72d101ecfde5783d18b726064ecacd26705093381ccf667aed07',
 'gd_core_items/Item.gd':'f69432a18bb9bfb49825794377e993299848e45a989be20df4c201fcc428b972',
 CORE:'4707dc95d98f6a6a9045cfbcd87acc872f2d85ee57e11275af57dad9fb0f2b23',
 CHAR:'3812f22d04ed8f95cfdd85cb9c1357c63dde523a459f1737533394ed30845d91',
 'gd_core/CoreBuff.gd':'99e17dfa3a7debcabf03a0d609d265187e967d8c5d81e3c0ac03181680467acf',
 CONST:'dfd5ae7bfcccdd77cdc4de8013902d3aab81bc40608ca8d641ddd9a21cf77bc2',
 'gd_core/CoreUtil.gd':'1462006985876b8dbdec3aec7a0557ad27e99ff31c90cd1572f53203ca55f522',
 EVENT:'88999cd3e7b166b59ab223fb7017597e52e185a70344cd476d537c5739993ee7',
 'gd_core/CoreEventBus.gd':'1470cd4ecca67ffed200667b1146d5368a267010b9d52fa2a07574805ccb6bcc',
 'gd_core/CoreCombatLog.gd':'668a2ce97900d2d85eb92a831b2ea45ca17098ca2e4e55e7626cb7466996ccbb',
 'gd_core/CoreHooks.gd':'18eef3727852f59b2cc362d411bf41c5504e067fd31b73a035950e6a370d0b1f',
 'gd_core/CoreContext.gd':'b75fb73dd2b515eaa781d2d5f32465d8918cf79dfa9a69fd6ac6a0d13fdeb142',
 'gd_core/CoreRng.gd':'c27133e9c8a31f4de9ab9c17d2712edba57c92596f531b8414573e4f3df518ba'}

def digest(value):
    return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def nodes(program):
    if digest({s:F.sha(t.encode())for s,t in program.sources.items()})!=UNIVERSE:
        raise T.Unsupported(POLICY,'complete Source producer/writer universe differs')
    for owner,sha in CLASS_SHA.items():
        if owner not in program.classes or digest(program.classes[owner].decl)!=sha:
            raise T.Unsupported(POLICY,'actual producer/writer/observer class AST differs:'+owner)
    for owner,sha in EXPECTED_METHODS.items():
        found=program.method(owner,'doCooldownEffect')
        if (found is None or found[0]!=owner or digest(found[1])!=sha or
            program.lineage(owner)!=[owner,'gd_core_items/Item.gd',CORE]):
            raise T.Unsupported(POLICY,'actual complete leaf method/MRO differs:'+owner)
    for name in METHODS:
        if sorted(o for o,i in program.classes.items()if any(f.name==name for f in i.decl.funcs))!=[CORE]:
            raise T.Unsupported(POLICY,'selector must retain sole Core declaration:'+name)
    expected={'CorruptedArmor':'gd_core/CorruptedArmor.gd','Ghost':GHOST,'Item':'gd_core_items/Item.gd',
              'CoreItem':CORE,'CoreConst':CONST,'CoreCharacter':CHAR,'CoreEvent':EVENT,'CoreUtil':'gd_core/CoreUtil.gd'}
    if any(program.by_name.get(n)!=o for n,o in expected.items()):
        raise T.Unsupported(POLICY,'canonical class/name resolution differs')
    if program.by_tree['gd_core_items'].get('CorruptedArmor')!=ARMOR:
        raise T.Unsupported(POLICY,'legacy CorruptedArmor duplicate cannot replace registry leaf')
    if (program.by_tree['gd_core_items'].get('Ghost')!=GHOST or
        program.by_tree['gd_core_items'].get('Item')!='gd_core_items/Item.gd' or
        any(program.by_tree['gd_core'].get(n)!=expected[n]for n in ('CoreItem','CoreConst','CoreCharacter','CoreEvent','CoreUtil')) or
        program.by_tree['gd_core_items'].get('CoreConst')is not None):
        raise T.Unsupported(POLICY,'actual tree-local/class/inner-shadow resolution differs')
    armor=program.method(ARMOR,'doCooldownEffect')[1];ghost=program.method(GHOST,'doCooldownEffect')[1]
    loop=armor.body[1];loss=loop.body[0].init;branch=loop.body[1]
    result={'pick':armor.body[0].init,'picks_index':loss.args[1],'loss':loss,
      'amount':branch.branches[0][1][0].init.expr,'use':ghost.body[0].init,
      'present':ghost.body[1].branches[0][0],
      'first':ghost.body[1].branches[0][1][0].expr.args[1]}
    if (F.symbol_path(result['pick'].callee)!='pickRandomStacks' or len(result['pick'].args)!=3 or
        F.symbol_path(result['pick'].args[0].callee)!='CoreConst.getDebuffs' or
        F.symbol_path(result['pick'].args[1])!='movedDebuffs' or
        F.symbol_path(result['pick'].args[2].callee)!='character' or
        loop.var!='debuff' or F.symbol_path(loop.seq)!='cleansedDebuffs' or
        type(loss.callee).__name__!='AttrExpr' or loss.callee.attr!='loseStacks' or
        type(loss.callee.recv).__name__!='CallExpr' or F.symbol_path(loss.callee.recv.callee)!='character' or
        len(loss.args)!=3 or
        F.symbol_path(branch.branches[0][0])!='event' or
        F.symbol_path(result['amount'].callee)!='event.getAmount' or
        F.symbol_path(result['use'].callee)!='useRandomBuffs' or len(result['use'].args)!=1 or
        result['use'].args[0].kind!='int' or result['use'].args[0].val!=1 or
        result['present'].op!='!=' or result['present'].right.kind!='null' or
        result['first'].key.kind!='int' or result['first'].key.val!=0):
        raise T.Unsupported(POLICY,'actual local transport/cardinality/guard changed')
    declaration=program.fields(ARMOR).get('movedDebuffs')
    if declaration is None or declaration[0]!=ARMOR or declaration[1].type_ann!='int' or declaration[1].init is not None:
        raise T.Unsupported(POLICY,'movedDebuffs actual owned Int declaration required')
    return result

def _host_guard(program,contract):
    owned={o+'::'+f.name for o in (ARMOR,GHOST)for f in program.classes[o].decl.funcs}
    names={k.rsplit('::',1)[1]for k in owned}|METHODS|{'getAmount','loseStacks','useStacks'}
    protected=owned|{PICK,USE,EVENT+'::getAmount',CHAR+'::loseStacks',CHAR+'::useStacks'}
    for owner in (ARMOR,GHOST):
        if any(owner+'::'+v.name in contract.get('fields',{})for v in program.classes[owner].decl.vars):
            raise T.Unsupported(POLICY,'all actual owned state must remain canonical')
    for section in ('calls','literal_methods','literal_calls','static_calls','entries','helper_signatures','entry_points'):
        for key,rows in contract.get(section,{}).items():
            for row in rows if isinstance(rows,list)else[rows]:
                if not isinstance(row,dict):continue
                if section=='calls'and key in BINDINGS and row==BINDINGS[key]:continue
                if section=='calls'and key in CALL_DIGESTS and digest(row)==CALL_DIGESTS[key]:continue
                # Existing virtual table entry still reaches the real leaf;
                # it is not permission for a Host-authored leaf replacement.
                if section=='calls'and key=='item::doCooldownEffect'and digest(row)==COOLDOWN_DISPATCH_SHA:continue
                if row.get('result')in VIEWS or row.get('type')in VIEWS:
                    raise T.Unsupported(POLICY,'private local value has an unproved producer:'+section+':'+key)
                if any(isinstance(arg,str)and arg in VIEWS for arg in row.get('args',[])):
                    raise T.Unsupported(POLICY,'private local value cannot escape through foreign arguments:'+section+':'+key)
                target=str(row.get('owner'))+'::'+str(row.get('method',key.rsplit('::',1)[-1]))
                generic=key in names or key in {'item::'+n for n in names}|{'event::getAmount','character::loseStacks','character::useStacks'}
                if (key in protected or row.get('source_method')in protected or target in protected or
                    generic and any(k in row for k in ('cpp','source_method','owner')) or
                    section=='entry_points'and row.get('method')in names):
                    raise T.Unsupported(POLICY,'actual random-stack business/producer cannot be Host aliased/remapped:'+section+':'+key)
    for section in ('fields','attributes'):
        if any(row.get('type')in VIEWS for row in contract.get(section,{}).values()if isinstance(row,dict)):
            raise T.Unsupported(POLICY,'private local value cannot become a field/attribute')

def _writer_inventory(program):
    # Frozen full universe,not a self-reported tag schema. Text inventory is
    # supplementary evidence; Source hashing above also covers reflection.
    return {s:[[i+1,line.strip()]for i,line in enumerate(t.splitlines())if
        'setParam('in line or '.params['in line or '.params.'in line]
        for s,t in program.sources.items()if any(x in t for x in ('setParam(','.params[','.params.'))}

def params_ast_inventory(program):
    result={}
    for owner,info in program.classes.items():
        for fn in info.decl.funcs:
            relevant=False
            for node,_,_ in F.walk(fn):
                kind=type(node).__name__
                if (kind=='AttrExpr'and node.attr=='params' or
                    kind=='CallExpr'and _spelling(node)in ('setParam','getAmount','getAmountWithDefault') or
                    kind=='LitExpr'and node.kind=='str'and node.val in ('setParam','params','getAmount')):
                    relevant=True;break
            if relevant:result[owner+'::'+fn.name]=digest(fn)
    return result

def make_policy(program,contract):
    selected=nodes(program);_host_guard(program,contract)
    params=params_ast_inventory(program)
    if digest(params)!=PARAMS_AST_SHA:
        raise T.Unsupported(POLICY,'complete Event params writer/observer AST inventory differs')
    for key,row in BINDINGS.items():
        if contract.get('calls',{}).get(key)!=row:raise T.Unsupported(POLICY,'exact private Core binding differs:'+key)
    for key,row in VIEWS.items():
        if contract.get('views',{}).get(key)!=row:raise T.Unsupported(POLICY,'private local value/view schema differs:'+key)
    for key,sha in CALL_DIGESTS.items():
        if digest(contract.get('calls',{}).get(key))!=sha:raise T.Unsupported(POLICY,'canonical live primitive differs:'+key)
    for key,sha in ENUM_DIGESTS.items():
        if digest(contract.get('static_calls',{}).get(key))!=sha:raise T.Unsupported(POLICY,'canonical immutable enum producer differs:'+key)
    for path,marker,sha in CPP_FUNCTIONS:
        if F.sha(cpp_function(path,marker).encode())!=sha:raise T.Unsupported(POLICY,'existing shared primitive changed:'+marker)
    runtime=list(json.loads(F.RUNTIME.read_bytes())['items'].values())
    if runtime[103]['script'].removeprefix('res://')!=ARMOR or runtime[199]['script'].removeprefix('res://')!=GHOST:
        raise T.Unsupported(POLICY,'actual registry103/199 differs')
    return {'enabled':True,'domain':'exact103_fixed_debuff_Int_picks_and199_literal_one_use',
      'source_universe_sha256':UNIVERSE,'node_sha256':{k:digest(v)for k,v in selected.items()},
      'producer_writer_class_ast_sha256':copy.deepcopy(CLASS_SHA),
      'owned_methods':{o:{f.name:digest(f)for f in program.classes[o].decl.funcs}for o in (ARMOR,GHOST)},
      'owned_fields':{o:{v.name:digest(v)for v in program.classes[o].decl.vars}for o in (ARMOR,GHOST)},
      'bindings':copy.deepcopy(BINDINGS),'views':copy.deepcopy(VIEWS),
      'primitive_bindings':{k:copy.deepcopy(contract['calls'][k])for k in CALL_DIGESTS},
      'enum_producers':{k:copy.deepcopy(contract['static_calls'][k])for k in ENUM_DIGESTS},
      'source_bindings':copy.deepcopy({k:contract.get('source_bindings',{}).get(k)for k in (*CALL_DIGESTS,'static::CoreConst.getBuffs','static::CoreConst.getDebuffs')}),
      'event_param_writer_inventory':_writer_inventory(program),
      'event_params_ast_inventory':params,
      'files':[{'path':path,'sha256':F.sha((F.ROOT/path).read_bytes())}for path in FILES],
      'event_amount_domain':'103 truth-guarded CoreCharacter.loseStacks -> CoreBuff.changeCurrentLogShowLabel -> CoreCombatLog.createEvent_Stack amount:Int. Only factories write params; actual event handle survives synchronous nested creation in deque. No arbitrary Event/Null/Float reader.',
      'fanout':'103 keeps original mode and synchronous loss/gain.199 empty returns without mode change/flush;nonempty flush remains OPEN to old queue and nested live callbacks.',
      'scope':'Private local values only;fixed108..110 or101..107;Int requests/defaultNull priority;199 literal1 only. No generic IntDict/EventArray,extra state,Source leaf replacement or new queue.'}

def validate(program,contract):
    if contract.get(POLICY,{}).get('enabled')is not True or contract[POLICY]!=make_policy(program,contract):
        raise T.Unsupported(POLICY,'complete random-stack Source/transport proof missing/off/drifted')

def guard_core_compile(owner,method):
    # These private Host calls are emitted ONLY by the authenticated expression
    # prehook. They are not permission to compile a public/bound Core wrapper.
    # Root must call this before Compiler.compile's Host binding lookup, even
    # with this policy missing/off (the same ordering required by consume).
    if owner==CORE and method in METHODS:
        raise T.Unsupported(owner+'::'+method,'private selector transport cannot be a Core/external entry')

def _spelling(node):
    if type(node).__name__=='SuperCallExpr':return node.method
    if type(node).__name__=='CallExpr':
        callee=node.callee
        if type(callee).__name__=='IdentExpr':return callee.name
        if type(callee).__name__=='AttrExpr':return callee.attr
    return None

def _authenticate(lowerer,node,which,path):
    owner=GHOST if which in ('use','present','first')else ARMOR
    if lowerer.owner!=owner or lowerer.leaf!=owner or lowerer.current_method!='doCooldownEffect':
        raise T.Unsupported(path,'random-stack transport is sealed to actual owner/leaf/method')
    if {'self','CoreConst','pickRandomStacks','useRandomBuffs','character','opponent','giveStacks','heal','movedDebuffs'}&set(lowerer.locals):
        raise T.Unsupported(path,'actual Source class/method/field is shadowed')
    if not getattr(lowerer.session,'_random_stacks_authenticated',False):
        validate(lowerer.program,lowerer.contract);lowerer.session._random_stacks_authenticated=True
    if nodes(lowerer.program)[which]is not node:
        raise T.Unsupported(path,'new/cloned expression is not actual Source node')

def _call(lowerer,key,binding,children,*,receiver=False,args_before_receiver=False):
    lowerer.session.require_host_dependencies(lowerer.leaf,key,binding)
    lowerer.session.host_calls.add(key);lowerer.require_phase(binding,key)
    return T.Value(binding['result'],'call',children,{'key':key,'binding':binding,
        'receiver':receiver,'args_before_receiver':args_before_receiver})

def lower(lowerer,node,path):
    name=_spelling(node);kind=type(node).__name__
    if name in METHODS:
        which='pick'if name=='pickRandomStacks'else'use'
    elif lowerer.owner==ARMOR and name in ('loseStacks','getAmount'):
        which='loss'if name=='loseStacks'else'amount'
    elif kind=='IndexExpr'and F.symbol_path(node.recv)=='cleansedDebuffs':which='picks_index'
    elif kind=='IndexExpr'and F.symbol_path(node.recv)=='useEvents':which='first'
    elif kind=='BinExpr'and node.op in ('==','!=')and (F.symbol_path(node.left)=='useEvents'or F.symbol_path(node.right)=='useEvents'):which='present'
    else:return None
    _authenticate(lowerer,node,which,path)
    if which=='pick':
        values=[lowerer.expr(a,path+'.args['+str(i)+']')for i,a in enumerate(node.args)]
        if ([v.type for v in values]!=PICK_BINDING['args']or values[0].op!='call'or
            values[0].data.get('key')!='static::CoreConst.getDebuffs'or values[0].children or
            values[1].op!='field'or values[1].data!=FIELD or values[2].op!='call'or
            values[2].data.get('key')!=CORE+'::character'or values[2].children):
            raise T.Unsupported(path,'actual fixed enum/owned Int/live character inputs required')
        if not lowerer.session.automatic_scalar_state:raise T.Unsupported(path,'owned Int requires canonical generated state')
        canonical=lowerer.session.scalar_binding(ARMOR,FIELD)
        expected=dict(canonical,annotation_scalar='i64')
        if canonical.get('type')!='i64'or lowerer.used_fields.get(FIELD)!=expected:
            raise T.Unsupported(path,'owned Int binding differs from canonical state')
        return _call(lowerer,PICK,PICK_BINDING,values)
    if which=='use':
        value=lowerer.expr(node.args[0],path+'.number')
        if value.type!='i64'or value.op!='literal'or value.data!=1:raise T.Unsupported(path,'cardinality-one literal Int required')
        return _call(lowerer,USE,USE_BINDING,[value])
    if which=='loss':
        receiver=lowerer.expr(node.callee.recv,path+'.recv')
        values=[lowerer.expr(a,path+'.args['+str(i)+']')for i,a in enumerate(node.args)]
        if (receiver.type!='character'or receiver.op!='call'or receiver.children or
            receiver.data.get('key')!=CORE+'::character'or [v.type for v in values]!=['i64','i64','item']or
            values[0].op!='local'or values[0].data!='debuff'or values[2].op!='self'):
            raise T.Unsupported(path,'actual live actor/finite key/Int count/self loss required')
        return _call(lowerer,'character::loseStacks',lowerer.contract['calls']['character::loseStacks'],
                     [receiver,*values],receiver=True,args_before_receiver=True)
    if which=='amount':
        value=lowerer.expr(node.callee.recv,path+'.event')
        if value.type!='event'or value.op!='local'or value.data!='event':raise T.Unsupported(path,'actual loss Event local required')
        binding={'args':['event'],'result':'i64','cpp':'h.rule_stack_loss_event_amount({arg0})','emits_signals':[]}
        return _call(lowerer,'projection::stack_loss_amount',binding,[value])
    recv=lowerer.expr(node.left if which=='present'else node.recv,path+'.local')
    expected='stack_picks'if which=='picks_index'else'use_one_buff_result'
    local='cleansedDebuffs'if which=='picks_index'else'useEvents'
    if recv.type!=expected or recv.op!='local'or recv.data!=local:
        raise T.Unsupported(path,'actual private unescaped result local required')
    if which=='picks_index':
        key=lowerer.expr(node.key,path+'.key')
        if key.type!='i64'or key.op!='local'or key.data!='debuff':raise T.Unsupported(path,'same picked foreach key required')
        binding={'args':['stack_picks','i64'],'result':'i64','cpp':'h.rule_stack_picks_amount({arg0}, {arg1})','emits_signals':[]}
        return _call(lowerer,'projection::stack_picks_amount',binding,[recv,key])
    binding={'args':['use_one_buff_result'],'result':'bool'if which=='present'else'event',
      'cpp':'({arg0}).present'if which=='present'else'({arg0}).first','emits_signals':[]}
    return _call(lowerer,'projection::use_one_'+which,binding,[recv])

def make_fragment(program,main):
    cfg=copy.deepcopy(main);cfg.setdefault('calls',{}).update(copy.deepcopy(BINDINGS))
    cfg.setdefault('views',{}).update(copy.deepcopy(VIEWS))
    frozen=[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in FILES if '/gen/shards/'in p]
    deps={}
    for owner,names in ((CORE,('pickRandomStacks','useRandomBuffs','character','opponent','giveStacks')),
      (CHAR,('getStacks','loseStacks','useStacks')),('gd_core/CoreBuff.gd',('getStacks','loseStacks','changeCurrentLogShowLabel')),
      (EVENT,('getAmount','setParam')),('gd_core/CoreCombatLog.gd',('createEvent','createEvent_Stack')),
      ('gd_core/CoreEventBus.gd',('setLoggingMode','queueSignal','emitEvent','emitAndLog','flushLoggingQueue')),
      ('gd_core/CoreUtil.gd',('dictAdd','dictSub')),(CONST,('getBuffs','getDebuffs'))):
        for name in names:
            actual,fn=program.method(owner,name)
            deps['random_stacks_dependency::'+owner+'::'+name]={'source':actual,'method':name,
              'effective_source_sha256':F.sha(program.sources[actual].encode()),'method_ast_sha256':digest(fn),
              'frozen_cpp':copy.deepcopy(frozen)}
    return {'schema_version':1,'fragment_only':True,'native_passed':False,'calls':copy.deepcopy(BINDINGS),
      'views':copy.deepcopy(VIEWS),POLICY:make_policy(program,cfg),'dependency_source_bindings':deps,
      'integration':{'prehook':'random_stacks_policy.lower BEFORE character_tail_policy and generic call/index/comparison paths;run even policy off/missing.',
        'Compiler':'global validate/report;guard_core_compile(owner,method) BEFORE any Host lookup,even missing/off. Only expression prehook emits new private Host call. No new external entry.',
        'Host':'add random_stacks_ref.hpp to Main includes before generated rules;include atoms after random_stack_atoms.inc and character_tail_atoms.inc.',
        'fanout':'use binding deliberately has no closed emits_signals;flush can emit arbitrary old queue and nested live callbacks.',
        'targets_pending':[103,199],'scope':'No normal Compiler whole/target or Native run by author before Root shared integration.'}}
