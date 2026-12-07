"""SpellScrollIce419's two exact expressions; no general Result/Character API."""
import copy,json
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

POLICY='ice_lethal_consumer'
OWNER='gd_core_items/Exclusive/SpellScrollIce.gd'
ITEM='gd_core_items/Item.gd'
CORE='gd_core/CoreItem.gd'
CHAR='gd_core/CoreCharacter.gd'
RESULT='gd_core/CoreDamageResult.gd'
UNIVERSE='6cccf196a7abb1192a751f88e3da657d329ba30873c404d558b3aa84dc13fe0c'
CLASS_PINS={
 OWNER:'0b431bc243a9f39a43d7c0b0d92e920f0d61f247d9df803e2d2e52a94e66aca0',
 RESULT:'c0fc9a1dfdf3116725b2a63ac6305909d7bedb08ab8c45011049c172a14e8f86',
 'gd_core/CoreBuff.gd':'99e17dfa3a7debcabf03a0d609d265187e967d8c5d81e3c0ac03181680467acf',
 CHAR:'3812f22d04ed8f95cfdd85cb9c1357c63dde523a459f1737533394ed30845d91',
 ITEM:'f69432a18bb9bfb49825794377e993299848e45a989be20df4c201fcc428b972',
 CORE:'4707dc95d98f6a6a9045cfbcd87acc872f2d85ee57e11275af57dad9fb0f2b23'}
BODY_SHA='41d8b92b2b62e284760089d0f79c4175b758e7ce55c6edb6a9f2fea1e566e8c5'
PATHS={'lethal':'$.body[0].branches[0].body[0].branches[0].condition',
 'cold':'$.body[0].branches[0].body[0].branches[0].body[1].branches[0].body[1].expr'}
BINDINGS={'lethal':{'args':['character'],'result':'bool',
 'cpp':'h.rule_ice_will_be_lethal({recv}, {arg0})','phase':'after_setup','emits_signals':[]},
 'cold':{'args':['i64','item','event'],'result':'event',
 'cpp':'h.rule_ice_lose_cold({recv}, {arg0}, {arg1}, {arg2})','phase':'after_setup'}}
PRIMITIVES={
 CORE+'::character':{'args':[],'cpp':'h.rule_base_character({self})','result':'character'},
 CORE+'::opponent':{'args':[],'cpp':'h.rule_base_opponent({self})','result':'character'},
 'character::getCurrentHealth':{'args':[],'cpp':'h.rule_character_current_health({recv})',
  'emits_signals':[],'phase':'after_setup','ready_effect':'readonly_no_dispatch',
  'requires_nonnull_numeric_result':True,'result':'f64'},
 'character::getBlock':{'args':[],'cpp':'h.rule_character_stack({recv}, 100)','result':'i64'},
 'character::getCold':{'args':[],'cpp':'h.rule_character_stack({recv}, 110)','result':'i64'},
 'damage_result::getDamage':{'args':[],'cpp':'h.rule_damage_result_damage({recv})',
  'emits_signals':[],'phase':'after_setup','ready_effect':'readonly_no_dispatch','result':'i64'}}
EVENT={'cpp':'h.rule_damage_result_event({recv})','emits_signals':[],'phase':'after_setup',
 'readonly':True,'ready_effect':'readonly_no_dispatch','type':'event'}
CONNECT={'binds':'not forwarded in frozenCPP;provided effects evaluated in source order then discarded',
 'cpp':'h.rule_connect_for_combat({self}, {arg0}, SignalKey{{{signal_key}}}, MethodId{{{callback_id}}})',
 'emits_signals':[],'emitters':{'combat_cpp':'h.rule_combat_emitter()',
 'context_cpp':'h.rule_context_emitter()','entity_cpp':'h.rule_entity_emitter({entity})'},
 'phase':'after_setup','receiver':'self,never emitter;literal leaf method closure mandatory',
 'receiver_field':CORE+'::ctx','source_method':CORE+'::connectForCombat'}
METHODS={'canAffect','onPrepare','onCharacterAttacked','onShieldOrArmorActivated','_readyInit'}
FIELDS={'activated','coldInflicted','cold','maxCold'}
BASE_ENTRIES={'gainsStack_truth':{'args':['i64'],'method':'gainsStack','result':'bool',
 'stack_truth_projection':'numeric_or_null'},**{'onStateChanged_'+t:{'args':[t],
 'dependency_only':True,'method':'onStateChanged','result':'void'}for t in ('bool','i64','f64')}}
FROZEN={
 'native_sim_cpp/versions/1.1.10/gd_rt.hpp':'06fa03f13b844179debf66160dae988a4632b3a8f1dbd256204ddb8561b357f1',
 'native_sim_cpp/versions/1.1.10/gd_rt.cpp':'4b1ed4ea1fff8b3fd4d4d9d20fcb95ff7bf50f7ee5da2dfe422ed3aa86e76167',
 'native_sim_cpp/versions/1.1.10/native_inline_dispatch.hpp':'1df5501470b221ce4d6b0b32e11ae24bc9af869005f010919ebef42e47676f15',
 'native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp':'1861ed466b996863cb8bceff4b51b54002ff570adde15d750a15c1d3d4cb927b',
 'native_sim_cpp/versions/1.1.10/gen/shards/shard_02.cpp':'cd1a04c7102c76daf56dda7347168c0b86eaf55e35df1fd0fc7622c2f355a281',
 'native_sim_cpp/versions/1.1.10/gen/shards/shard_09.cpp':'8f9c79ea334aa66daf14db4de92d38790e693c1fb171d42ed08250d7183809cc',
 'native_sim_cpp/static_v1/runtime/numeric.hpp':'3c9560b022b774feddb35a89f7c9e9eba4c94293980d48b1c0a87dd273450994',
 'native_sim_cpp/static_v1/runtime/buff_runtime.hpp':'5649b5d7e5f543e683a131e1930fd13e11872fa36c94139420a1aa33fd4afe16',
 'native_sim_cpp/static_v1/catalog/signal_schema.json':'c2145cd1e2b22c7fb10948fa88d0605d049d806531f3383a69f4437311ad6c7a'}
FUNCTIONS=(
 ('native_sim_cpp/static_v1/generator/host_methods.inc','const damage::Result* rule_damage_result_state(','78ca07f485d648bc1c6d44172cee3a33ed5165becce975d3651555bffd624514'),
 ('native_sim_cpp/static_v1/generator/host_methods.inc','I64 rule_damage_result_damage(','bcd885b237996a183ad70e4794b52859a77c818af4040162cd8c661b0f3e3843'),
 ('native_sim_cpp/static_v1/generator/host_methods.inc','EventId rule_damage_result_event(','bdd3526aa2dc6b87671626a00c0ddcfb0d1cdfdf5834fd9afab52ba19e591512'),
 ('native_sim_cpp/static_v1/generator/host_methods.inc','I64 rule_character_stack(','bd4b289aabb2c48989db0e075801c94ba2b780d24c142f6c14b5033a23461f7e'),
 ('native_sim_cpp/static_v1/generator/host_methods.inc','EntityId rule_base_character(EntityId self)','ff2e67b3d97609f1e47da8ea47ca6bd89febd4a2ac34b0421d166048b187e459'),
 ('native_sim_cpp/static_v1/generator/host_methods.inc','EntityId rule_base_opponent(EntityId self)','fdc4dc3a4f76c960b0822afe8b5becdd8107ed342b60f75ecac807c24e769c72'),
 ('native_sim_cpp/static_v1/generator/character_scalar_atoms.inc','bool rule_character_require_scalar_result(','7bfe14025e160d1bc6bafeaa7bf8bcd3f8a7f422418378fa01fc2508c6a37e00'),
 ('native_sim_cpp/static_v1/generator/character_scalar_atoms.inc','F64 rule_character_current_health(','338ea34412745dfdc43d01f494a46f459ac7a29279b0d12913263950f7b1af5b'),
 ('native_sim_cpp/static_v1/runtime/damage_runtime.hpp','template<std::size_t Capacity=0> struct Pool','bcf974882ba4ab522e003793e5a86bb695c6b4244b1a78c9550a1c64111aab84'),
 ('native_sim_cpp/static_v1/runtime/damage_runtime.hpp','DamageId take_damage(Host& h,','01a5181757b8a56068c6ba4403d5d1613219d880560d1e095ae055eb33cf966f'),
 ('native_sim_cpp/static_v1/runtime/core_runtime.hpp','std::uint16_t damage_signal(','cd7a6b690fcb9ee14c590b6545226631bcce5b6b009c7670fc60b3dc44179117'),
 ('native_sim_cpp/static_v1/runtime/core_runtime.hpp','void emit_damage(','12b6af43da14bc947bc9221a32202e306d6b0fb71d44bad0aea6d3d67ce15cac'))
FUNCTIONS+=(( 'native_sim_cpp/static_v1/generator/host_methods.inc','void rule_connect_for_combat(',
 '158b46d9a0f97c418673e6140a929d0cb35c4d90736bd9f861d93036261ca3ac'),)
GETTER_SLICES=(0,1,2,3,6,7)
FILES=tuple('native_sim_cpp/static_v1/'+p for p in ('generator/ice_lethal_atoms.inc',
 'runtime/damage_runtime.hpp','runtime/battle_state.hpp','runtime/event_runtime.hpp',
 'runtime/event_bus.hpp','runtime/visual_runtime.hpp','runtime/rng.hpp'))

def digest(value):return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())
def fail(message):raise T.Unsupported(POLICY,message)

def nodes(program):
    if digest({s:F.sha(t.encode())for s,t in program.sources.items()})!=UNIVERSE:
        fail('complete Source producer/writer universe changed')
    for owner,sha in CLASS_PINS.items():
        if owner not in program.classes or digest(program.classes[owner].decl)!=sha:
            fail('actual class/producer/getter AST changed:'+owner)
    if (program.lineage(OWNER)!=[OWNER,ITEM,CORE] or program.by_name.get('SpellScrollIce')!=OWNER or
        program.by_tree['gd_core_items'].get('SpellScrollIce')!=OWNER or
        program.by_name.get('CoreDamageResult')!=RESULT or program.by_name.get('CoreCharacter')!=CHAR):
        fail('actual419 MRO/class resolution changed')
    fn=program.method(OWNER,'onCharacterAttacked')
    if fn is None or fn[0]!=OWNER or digest(fn[1])!=BODY_SHA:fail('complete original callback changed')
    first=fn[1].body[0].branches[0][1][0]
    lethal=first.branches[0][0];cold=first.branches[0][1][1].branches[0][1][1].expr
    if (type(lethal).__name__!='CallExpr' or F.symbol_path(lethal.callee)!='damageRes.willBeLethal' or
        len(lethal.args)!=1 or type(lethal.args[0]).__name__!='CallExpr' or
        F.symbol_path(lethal.args[0].callee)!='character' or lethal.args[0].args or
        type(cold).__name__!='CallExpr' or type(cold.callee).__name__!='AttrExpr' or
        cold.callee.attr!='loseCold' or type(cold.callee.recv).__name__!='CallExpr' or
        F.symbol_path(cold.callee.recv.callee)!='opponent' or cold.callee.recv.args or
        [F.symbol_path(a)for a in cold.args]!=['opponentCold','self','damageRes.event']):
        fail('exact original conditional/loss/defaults/local identities required')
    for name in ('character','opponent'):
        if program.method(OWNER,name)[0]!=CORE:fail('live actor must resolve to original Core getter')
    if set(program.fields(OWNER))&{'character','opponent','willBeLethal','loseCold','damageRes','self'}:
        fail('actual Source receiver/call/local shadow')
    return {'lethal':lethal,'cold':cold}

def guard_contract(contract):
    protected={OWNER+'::'+m for m in METHODS}|{RESULT+'::willBeLethal',CHAR+'::loseCold',
        CORE+'::character',CORE+'::opponent',CHAR+'::getCurrentHealth',CHAR+'::getBlock',
        CHAR+'::getCold',RESULT+'::getDamage'}
    names=METHODS|{'willBeLethal','loseCold'}
    for section in ('calls','static_calls','literal_methods','literal_calls','entries','helper_signatures','entry_points'):
        for key,rows in contract.get(section,{}).items():
            for row in rows if isinstance(rows,list)else[rows]:
                if not isinstance(row,dict):continue
                if 'rule_ice_will_be_lethal'in str(row.get('cpp',''))or 'rule_ice_lose_cold'in str(row.get('cpp','')):
                    fail('private expression bridge cannot be exposed by Host alias')
                if section=='calls'and key in PRIMITIVES and row==PRIMITIVES[key]:continue
                target=str(row.get('owner'))+'::'+str(row.get('method',key.rsplit('::',1)[-1]))
                if (key in protected or row.get('source_method')in protected or target in protected or
                    key in names|{'item::'+m for m in names}|{'damage_result::willBeLethal','character::loseCold'}and
                    any(k in row for k in ('cpp','source_method','owner'))or
                    section=='entry_points'and row.get('method')in METHODS and row.get('method')!=key):
                    fail('actual leaf/producer/getter cannot be Host replaced:'+section+':'+key)
    for section in ('fields','attributes'):
        for key,row in contract.get(section,{}).items():
            if isinstance(row,dict)and any(name in str(row.get('cpp',''))for name in ('rule_ice_will_be_lethal','rule_ice_lose_cold')):
                fail('private expression bridge cannot escape through a field/attribute')
            if key in {o+'::'+f for o in (OWNER,'item')for f in FIELDS}or isinstance(row,dict)and row.get('owner')==OWNER:
                fail('all actual owned fields must remain canonical generated storage')

def make_policy(program,contract):
    selected=nodes(program);guard_contract(contract)
    import chess_protocol_policy as Chess
    for entry,row in contract.get('entry_points',{}).items():
        if Chess.authorize_entry_extension(contract,entry,row):continue
        if entry in BASE_ENTRIES and row==BASE_ENTRIES[entry]:continue
        if isinstance(row,dict)and row.get('method',entry)!=entry and (
            program.method(OWNER,entry)is not None or program.method(OWNER,row.get('method',''))is not None):
            fail('actual inherited entry cannot remap Source business')
    for key,row in PRIMITIVES.items():
        if contract.get('calls',{}).get(key)!=row:fail('complete real getter binding changed:'+key)
    if contract.get('attributes',{}).get('damage_result::event')!=EVENT:fail('live nullable parent getter changed')
    if contract.get('callback_connect')!=CONNECT:fail('complete real callback connection binding changed')
    for path,sha in FROZEN.items():
        if F.sha((F.ROOT/path).read_bytes())!=sha:fail('frozen scalar/Null/operator/signal implementation changed:'+path)
    for path,marker,sha in FUNCTIONS:
        if F.sha(cpp_function(path,marker).encode())!=sha:fail('real producer/getter/pool implementation changed:'+marker)
    runtime=list(json.loads(F.RUNTIME.read_bytes())['items'].values())
    if [i for i,r in enumerate(runtime)if r['script'].removeprefix('res://')==OWNER]!=[419]:fail('actual registry419 changed')
    schema=json.loads((F.ROOT/'native_sim_cpp/static_v1/catalog/signal_schema.json').read_bytes())
    signals=[r for r in schema['signals']if r['name']=='pre_take_damage_late']
    if (len(signals)!=1 or signals[0]['key']!=35 or signals[0]['payload']!=['damage_result'] or
        len(signals[0]['emit_sites'])!=1 or signals[0]['emit_sites'][0]['owner']!=CHAR or
        signals[0]['emit_sites'][0]['method']!='takeDamage'):fail('actual Result producer payload domain changed')
    methods={}
    for owner,names in ((OWNER,tuple(sorted(METHODS))),(RESULT,('willBeLethal','reset','getDamage')),
        (CHAR,('_init','takeDamage','getCurrentHealth','getBlock','getCold','loseCold','loseStacks')),
        (CORE,('character','opponent','setup','connectForCombat')),('gd_core/CoreBuff.gd',('loseStacks','changeCurrentLogShowLabel'))):
        for name in names:
            actual,fn=program.method(owner,name)
            methods[owner+'::'+name]={'owner':actual,'ast':digest(fn),'source_sha256':F.sha(program.sources[program.classes[actual].source].encode())}
    return {'enabled':True,'domain':'actual419_two_original_callback_expressions_only',
        'source_universe_sha256':UNIVERSE,'nodes':{k:digest(v)for k,v in selected.items()},
        'bindings':copy.deepcopy(BINDINGS),'primitives':copy.deepcopy(PRIMITIVES),'parent_attribute':copy.deepcopy(EVENT),
        'methods':methods,'signal_payload_producer':copy.deepcopy(signals[0]),'callback_connect':copy.deepcopy(CONNECT),
        'frozen_cpp':dict(FROZEN),'functions':[{'path':p,'marker':m,'sha256':s}for p,m,s in FUNCTIONS],
        'files':[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in FILES],
        'getter_source_bindings':copy.deepcopy({k:contract.get('source_bindings',{}).get(k)for k in (*PRIMITIVES,'damage_result::event')}),
        'Null':'Only original if observes Null result via truth=false. NullCharacter:Null+Null ->Null;gd_ge(Int,Null)=gd_le_slow(Null,Int)=false,0FP. No numeric0 substitute,nullableNumber or general Result API.',
        'numeric':'damage Int;curHealth Float;Block Int. Execute original F64 health+IntBlock,then gd_le(sum,IntDamage) with original casts/FP. Getter reads commute:actual sealed CoreCharacter getters are field reads,no dispatch/FP/RNG/signal.',
        'lifetime':'pre_take_damage_late passes actual fresh Result id after allocation,prior to block/health subtraction. Pool monotonic/stable through nested damage. Live fields read per call,no cache. Core takeDamage writes result.event after this phase;retain original live parent getter anyway.',
        'loss':'Actual getCold Int local;CoreCharacter.loseCold forwards to annotated-Int loseStacks/CoreBuff.loseStacks. Nullable Event kept;ordinary used=false,full protection/labels/synchronous/open-delayed fanout. No new queue/flush/state/Source.',
        'cost':'Two private Null sentinel tests plus existing getter checks and real add/compare;Cold Nulltarget/status path plus existing Buff lose. No hot common getter changes or additional pool/range/key guards.'}

def validate(program,contract):
    proof=contract.get(POLICY,{})
    if proof.get('enabled')is not True or proof!=make_policy(program,contract):fail('complete exact Source/primitive proof missing/different')

def lower(lowerer,n,path):
    kind=type(n).__name__
    name=(n.method if kind=='SuperCallExpr'else n.callee.name if kind=='CallExpr'and type(n.callee).__name__=='IdentExpr'else
        n.callee.attr if kind=='CallExpr'and type(n.callee).__name__=='AttrExpr'else None)
    if name not in ('willBeLethal','loseCold'):return None
    which='lethal'if name=='willBeLethal'else'cold'
    if lowerer.owner!=OWNER:
        if n is nodes(lowerer.program)[which]:fail('actual node cannot be transplanted to foreign owner')
        return None
    if (lowerer.leaf!=OWNER or lowerer.current_method!='onCharacterAttacked'or kind!='CallExpr'or
        type(n.callee).__name__!='AttrExpr'or path!=PATHS[which]):fail('only original419 callback AttrCall/path is authorized')
    if ({'self','character','opponent','willBeLethal','loseCold','CoreConst'}|FIELDS)&set(lowerer.locals):
        fail('actual Source receiver/call/state is shadowed')
    if not getattr(lowerer.session,'_ice_lethal_authenticated',False):
        validate(lowerer.program,lowerer.contract);lowerer.session._ice_lethal_authenticated=True
    if nodes(lowerer.program)[which]is not n:fail('new/cloned expression is not original Source')
    values=[lowerer.expr(a,path+'.args['+str(i)+']')for i,a in enumerate(n.args)]
    receiver=lowerer.expr(n.callee.recv,path+'.recv')
    if [v.type for v in values]!=BINDINGS[which]['args']:fail('actual finite tagged arguments required')
    if which=='lethal':
        actor=values[0]
        if (receiver.type!='damage_result'or receiver.op!='local'or receiver.data!='damageRes'or
            actor.op!='call'or actor.children or actor.data.get('key')!=CORE+'::character'or
            actor.data.get('binding')!=PRIMITIVES[CORE+'::character']):fail('original Result local/live Core Character required')
    else:
        parent=values[2]
        if (values[0].op!='local'or values[0].data!='opponentCold'or values[1].op!='self'or
            parent.op!='call'or parent.data.get('key')!='damage_result::event'or parent.data.get('binding')!=EVENT or
            len(parent.children)!=1 or parent.children[0].type!='damage_result'or parent.children[0].op!='local'or
            parent.children[0].data!='damageRes'or receiver.type!='character'or receiver.op!='call'or receiver.children or
            receiver.data.get('key')!=CORE+'::opponent'or receiver.data.get('binding')!=PRIMITIVES[CORE+'::opponent']):
            fail('original Int Cold local/self/live Result parent/live opponent required')
    binding=copy.deepcopy(BINDINGS[which]);key='projection::ice_'+which
    lowerer.session.require_host_dependencies(lowerer.leaf,key,binding);lowerer.require_phase(binding,path)
    return T.Value(binding['result'],'call',[receiver,*values],{'key':key,'receiver':True,
        'binding':binding,'args_before_receiver':True,'evaluation_order':list(range(1,len(values)+1))+[0]})

def make_fragment(program,main):
    proof=make_policy(program,main);deps={}
    frozen=[{'path':p,'sha256':s}for p,s in FROZEN.items()if '/gen/'in p]
    for key,row in proof['methods'].items():
        _,method=key.rsplit('::',1)
        deps['ice_lethal_dependency::'+key]={'source':row['owner'],'method':method,
            'effective_source_sha256':row['source_sha256'],'method_ast_sha256':row['ast'],'frozen_cpp':copy.deepcopy(frozen)}
    return {'schema_version':1,'fragment_only':True,'native_passed':False,POLICY:proof,'source_bindings':deps,
        'integration':{'Compiler':'Unconditional guard_contract before Host override;enabled global validate+cache. Expr prehook lower before ordinary bound AttrCall. No generic calls/entries/fields/result API.',
            'Host':'Include ice_lethal_atoms.inc inside Runtime after existing strict Result/Character getters and stacks/stop. No Runtime/shared getter change.',
            'scope':'Original419 whole Leaf remains Source;two expressions only. Root normal target/component/Native acceptance still pending.'}}

# Reviewed default dynamic result storage;bounded algorithms retained exactly.
FUNCTIONS += (('native_sim_cpp/static_v1/runtime/damage_runtime.hpp', 'class ResultPages', '53ab6673ea695138ddc91904471285e78741f02f1221ef09e090cc9820d9d630'), ('native_sim_cpp/static_v1/runtime/damage_runtime.hpp', 'template<> struct Pool<0>', 'ef7fd33ded98e2e2419bf2411478177e32c9675e04d1115bee47a71e17d7e91e'), ('native_sim_cpp/static_v1/runtime/damage_runtime.hpp', 'template<std::size_t Capacity=0> struct RuntimeState', '367834e2be1789cf2e064683d00fa35c70d03fb198789bf71987532e5e33de89'))
