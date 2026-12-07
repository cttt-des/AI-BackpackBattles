"""Three original ArtifactStoneDeath23 expressions; no public Source/field family."""
import copy,json,re
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

POLICY='artifact_published_fatigue'
OWNER='gd_core_items/Exclusive/ArtifactStoneDeath.gd'
STONE='gd_core_items/Stone.gd'
ITEM='gd_core_items/Item.gd'
CORE='gd_core/CoreItem.gd'
CONTEXT='gd_core/CoreContext.gd'
COMBAT='gd_core/CoreCombat.gd'
CHAR='gd_core/CoreCharacter.gd'
SOURCE='gd_core/CoreDamageSource.gd'
KEY=CORE+'::inflictFatigueDamage'
UNIVERSE='6cccf196a7abb1192a751f88e3da657d329ba30873c404d558b3aa84dc13fe0c'
SOURCE_SHA='ccf038c659461dbbe088c92de62f55d26120b685e540d4383cb08d61fc8eda7c'
CLASS_SHA='0648f145264b53d484cbe818a21a0beaa23363bcaa84055052002906935d46e0'
METHODS={'onPrepare','canAffect','onFatigueDamageChanged','preHit','_readyInit'}
STONE_METHODS={'combatEnd','setBagOfStones','onPreDealDamage_late','preHit','doCooldownEffect','onDealtDamage','onHit','_readyInit'}
PARENT_READY={('calls',owner+'::_readyInit'):{'args':[],'cpp':'h.rule_base_ready({self})','result':'void'}for owner in (ITEM,CORE)}
INHERITED_DISPATCH={
 ('calls','item::doCooldownEffect'):{'args':[],'cpp':'h.rule_item_cooldown_effect({recv})','external_entry_required':['doCooldownEffect'],'result':'void'},
 ('calls','item::setBagOfStones'):{'args':[],'cpp':'h.rule_external_set_bag_of_stones({recv})','result':'void','phase':'after_setup','emits_signals':[],'external_entry_required':['setBagOfStones']}}
FIELDS={'lastFatigueDam','activationParticles'}
PATHS={'inflict':'$.body[0].expr','min':'$.body[0].init.left','bonus':'$.body[0].init.right'}
BINDINGS={'inflict':{'args':[],'result':'void','phase':'after_setup',
 'cpp':'h.rule_item_inflict_fatigue({self}, I64{{1}})','dispatches':['opponent']},
 'min':{'args':[],'result':'i64','phase':'after_setup','emits_signals':[],
 'ready_effect':'readonly_no_dispatch','cpp':'h.rule_artifact_fatigue_min()'},
 'bonus':{'args':['character'],'result':'i64','phase':'after_setup','emits_signals':[],
 'ready_effect':'readonly_no_dispatch','requires_nonnull_numeric_result':True,
 'cpp':'h.rule_artifact_bonus_fatigue({arg0})'}}
EXPECTED_SETTER='voidset_fatigue_damage(std::int64_tamount){published_fatigue_min_damage=amount;fatigue_source.min_damage=fatigue_source.max_damage=double(amount);}'

def digest(value):return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())
def fail(reason):raise T.Unsupported(POLICY,reason)

def strip_cpp(text):
    return re.sub(r'\s+','',re.sub(r'/\*.*?\*/|//[^\n]*','',text,flags=re.S))

def publication():
    # Fail until Root's REAL shared publisher has been installed. No fake
    # setter,old F64 cast or unproven counter alias is accepted by the factory.
    setter=cpp_function('native_sim_cpp/static_v1/runtime/core_frame.inc','void set_fatigue_damage(std::int64_t amount)')
    if strip_cpp(setter)!=EXPECTED_SETTER:fail('real exact published-I64 setter is not installed')
    header=(F.ROOT/'native_sim_cpp/static_v1/runtime/core_runtime.hpp').read_text(encoding='utf8')
    stripped=strip_cpp(header)
    if stripped.count('published_fatigue_min_damage')!=2 or 'I64published_fatigue_min_damage=0;'not in stripped:
        fail('exact Runtime I64 field/declaration/reset writer inventory differs')
    reset=cpp_function('native_sim_cpp/static_v1/runtime/core_runtime.hpp','void reset(bool generated=false)')
    if strip_cpp(reset).count('published_fatigue_min_damage=0;')!=1:fail('per-battle Int reset0 missing')
    if F.sha(strip_cpp(reset).replace('published_fatigue_min_damage=0;','').encode())!=RESET_BASE:fail('unrelated Runtime reset body changed')
    frame=(F.ROOT/'native_sim_cpp/static_v1/runtime/core_frame.inc').read_text(encoding='utf8')
    if strip_cpp(frame).count('published_fatigue_min_damage')!=1:fail('unproved shared publication writer')
    return {'setter_sha256':F.sha(setter.encode()),'reset_sha256':F.sha(reset.encode()),
      'type':'I64','initial':0,'publication':'original I64 amount before unchanged physical double assignment',
      'restart':'no mirror write in startFatigue/advanceTime;last publication survives',
      'end':'existing flush_combat_end set_fatigue_damage(0) resets mirror at original point'}

def canonical_class(program,owner):
    info=program.classes[owner];text=program.sources[info.source]
    decl=program.parser.Parser(program.parser.lex_gdscript(text,info.source),info.source).parse_class()
    if digest(decl)!=digest(info.decl):fail('Program AST does not match effective Source:'+owner)

def nodes(program):
    if digest({s:F.sha(t.encode())for s,t in program.sources.items()})!=UNIVERSE:fail('full effective Source universe changed')
    if F.sha(program.sources[OWNER].encode())!=SOURCE_SHA or digest(program.classes[OWNER].decl)!=CLASS_SHA:fail('original complete23 Source differs')
    for owner in (OWNER,STONE,ITEM,CORE,CONTEXT,COMBAT,CHAR,SOURCE):canonical_class(program,owner)
    if (program.lineage(OWNER)!=[OWNER,STONE,ITEM,CORE]or program.by_tree['gd_core_items'].get('ArtifactStoneDeath')!=OWNER or
        program.by_name.get('CoreContext')!=CONTEXT or program.by_name.get('CoreDamageSource')!=SOURCE or
        any(program.by_tree['gd_core_items'].get(n)is not None for n in ('CoreContext','CoreDamageSource'))):fail('actual MRO/class resolution changed')
    for name,target in (('CoreContext',CONTEXT),('CoreCharacter',CHAR),('CoreDamageSource',SOURCE)):
        if (program.by_name.get(name)!=target or program.by_tree['gd_core'].get(name)!=target or
            program.by_tree['gd_core_items'].get(name)is not None or OWNER+'::'+name in program.classes or CONTEXT+'::'+name in program.classes):fail('class/tree/inner shadow:'+name)
    if any(o!=OWNER and OWNER in program.lineage(o)for o in program.classes):fail('unproved derived Artifact')
    if {v.name for v in program.classes[OWNER].decl.vars}!=FIELDS or {fn.name for fn in program.classes[OWNER].decl.funcs}!=METHODS:
        fail('owned declarations changed')
    pre=program.method(OWNER,'preHit');cb=program.method(OWNER,'onFatigueDamageChanged')
    if pre[0]!=OWNER or cb[0]!=OWNER or pre[1].params or cb[1].params or len(pre[1].body)!=1:fail('original zero-arg methods required')
    call=pre[1].body[0].expr;minimum=cb[1].body[0].init.left;bonus=cb[1].body[0].init.right
    if (type(call).__name__!='CallExpr'or F.symbol_path(call.callee)!='inflictFatigueDamage'or call.args or
        type(minimum).__name__!='AttrExpr'or F.symbol_path(minimum)!='ctx.fatigueDamageSource.minDamage'):
        fail('original default call and complete min AttrExpr required')
    default=program.method(CORE,'inflictFatigueDamage')[1].params[0].default
    if type(default).__name__!='LitExpr'or default.kind!='int'or default.val!=1:fail('actual Source default must be Int1')
    for name in ('opponent','inflictFatigueDamage'):
        if program.method(OWNER,name)[0]!=CORE:fail('actual virtual helper declaration differs')
    if program.fields(OWNER).get('ctx',(None,))[0]!=CORE or program.fields(OWNER)['lastFatigueDam'][1].type_ann!='int':
        fail('canonical Context/annotated lastFatigue field required')
    if (type(bonus).__name__!='CallExpr' or type(bonus.callee).__name__!='AttrExpr' or
        bonus.callee.attr!='getBonusFatigueDamage' or bonus.args or
        type(bonus.callee.recv).__name__!='CallExpr' or F.symbol_path(bonus.callee.recv.callee)!='opponent' or bonus.callee.recv.args):
        fail('exact original fresh opponent bonus getter required')
    if program.method(CHAR,'getBonusFatigueDamage')[0]!=CHAR or program.by_name.get('CoreCharacter')!=CHAR or program.by_tree['gd_core_items'].get('CoreCharacter')is not None:fail('Character getter resolution differs')
    return {'inflict':call,'min':minimum,'bonus':bonus}

def guard_contract(contract):
    for(section,key),row in CANONICAL.items():
        if contract.get(section,{}).get(key)!=row:fail('canonical Source/actor/parent binding missing or changed:'+key)
    protected={OWNER+'::'+m for m in METHODS}|{STONE+'::'+m for m in STONE_METHODS}|{ITEM+'::_readyInit',CORE+'::_readyInit',CHAR+'::getBonusFatigueDamage'}
    generic=METHODS|STONE_METHODS|{'item::'+m for m in METHODS|STONE_METHODS}|{'getBonusFatigueDamage','character::getBonusFatigueDamage'}
    for section in ('calls','literal_methods','literal_calls','static_calls','entries','helper_signatures','entry_points'):
        for key,rows in contract.get(section,{}).items():
            if (section,key)in CANONICAL:
                if rows!=CANONICAL[(section,key)]:fail('existing fatigue/actor contract changed:'+key)
                continue
            for row in rows if isinstance(rows,list)else[rows]:
                if not isinstance(row,dict):continue
                target=str(row.get('owner'))+'::'+str(row.get('method',key.rsplit('::',1)[-1]))
                if ('rule_artifact_'in str(row.get('cpp',''))or
                    'rule_item_inflict_fatigue'in str(row.get('cpp',''))or key in protected or
                    row.get('source_method')in protected or target in protected or
                    key in generic and any(k in row for k in ('cpp','source_method','owner')) or
                    section=='entry_points'and row.get('method',key)!=key and row.get('method')in METHODS|STONE_METHODS):
                    fail('private expression/whole Source cannot be Host aliased')
    for section in ('fields','attributes'):
        for key,row in contract.get(section,{}).items():
            if (any(key.endswith('::'+f)or key==f for f in FIELDS)or key in (CONTEXT+'::fatigueDamageSource','context::fatigueDamageSource')or
                isinstance(row,dict)and ('rule_artifact_'in str(row.get('cpp',''))or row.get('owner')==OWNER)):
                fail('no injected own fields or general Context Source API')

def make_policy(program,contract):
    guard_contract(contract);selected=nodes(program);publisher=publication()
    if contract.get('callback_connect')!=CONNECT:fail('complete signal connection binding differs')
    for(section,key),row in CANONICAL.items():
        if contract.get(section,{}).get(key)!=row:fail('canonical Context/actor/fatigue binding missing')
    for path,sha in FROZEN.items():
        if F.sha((F.ROOT/path).read_bytes())!=sha:fail('frozen Source/Null/int operator/installation changed:'+path)
    for path,marker,sha in FUNCTIONS:
        if F.sha(cpp_function(path,marker).encode())!=sha:fail('actual Source primitive/frame transition changed:'+marker)
    schema=json.loads((F.ROOT/'native_sim_cpp/static_v1/catalog/signal_schema.json').read_bytes())
    signal=next(r for r in schema['signals']if r['name']=='fatigue_damage_changed')
    if signal['key']!=101 or signal['payload']!=[] or {(r['owner'],r['method'])for r in signal['emit_sites']}!={(CHAR,'addFatigueDamage'),(COMBAT,'dealFatigueDamage')}:
        fail('real callback producer/payload changed')
    rows=list(json.loads(F.RUNTIME.read_bytes())['items'].values())
    if rows[23]['script'].removeprefix('res://')!=OWNER:fail('actual23 registry changed')
    return {'enabled':True,'domain':'only23_original_min_Int_attr_bonus_Int_getter_and_default1_discarded_call',
      'source_universe_sha256':UNIVERSE,'nodes':{k:digest(v)for k,v in selected.items()},
      'bindings':copy.deepcopy(BINDINGS),'publication':publisher,'signal':copy.deepcopy(signal),'callback_connect':copy.deepcopy(CONNECT),
      'actors':'Actual23 MRO Core.opponent uses setup side;fresh wrapper constructs both characters and links0/1 before item prepare. No Source write to opponent after setup in fixed universe. Null numeric result remains strict stop968;not fabricated Int0.',
      'canonical':[[s,k,copy.deepcopy(v)]for(s,k),v in CANONICAL.items()],
      'functions':[{'path':p,'marker':m,'sha256':s}for p,m,s in FUNCTIONS],
      'frozen':dict(FROZEN),'component_cpp':{'path':'native_sim_cpp/static_v1/tests/artifact_fatigue_tests.cpp',
        'sha256':F.sha((F.ROOT/'native_sim_cpp/static_v1/tests/artifact_fatigue_tests.cpp').read_bytes()),'native_passed':False},'files':[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in FILES],
      'numeric':'Read exact current published Int,not physicalF64 or resettable counter. Original Int sum/diff/last assignment remains before foreach;Float getChance multiply remains inside original body.',
      'limits':'Does not repair/prove old physicalDouble fatigue damage/FP for large domain,nor demonstrate a surviving whole-CABI large-counter case. No Source object/newfamily/actor/amount/Null widening.',
      'inflict':'Original defaultInt1 through existing atom;two fresh opponent lookups around synchronous101 fanout,current sharedSource/no_event,self ignored by callee. No closed emits annotation.'}

def validate(program,contract):
    proof=contract.get(POLICY,{})
    if proof.get('enabled')is not True or proof!=make_policy(program,contract):fail('exact proof missing/off/different')

def lower(lowerer,node,path):
    kind=type(node).__name__
    inflict=kind=='SuperCallExpr'and node.method=='inflictFatigueDamage'or kind=='CallExpr'and(
      type(node.callee).__name__=='IdentExpr'and node.callee.name=='inflictFatigueDamage'or
      type(node.callee).__name__=='AttrExpr'and node.callee.attr=='inflictFatigueDamage')
    minimum=kind=='AttrExpr'and F.symbol_path(node)=='ctx.fatigueDamageSource.minDamage'
    bonus=kind=='CallExpr'and type(node.callee).__name__=='AttrExpr'and node.callee.attr=='getBonusFatigueDamage'
    if not(inflict or minimum or bonus):return None
    if lowerer.owner!=OWNER:
        # Do not block legitimate ancestor/default Mr calls,or admit an actual
        # original private expression transplanted into a foreign owner.
        original_pre=lowerer.program.method(OWNER,'preHit')[1].body[0].expr
        original_sum=lowerer.program.method(OWNER,'onFatigueDamageChanged')[1].body[0].init
        if node is original_pre or node is original_sum.left or node is original_sum.right:fail('original private node borrowed by foreign owner')
        return None
    method='preHit'if inflict else'onFatigueDamageChanged';which='inflict'if inflict else'min'if minimum else'bonus'
    if lowerer.leaf!=OWNER or lowerer.current_method!=method or path!=PATHS[which]:fail('only actual23 owner/leaf/method/path')
    if {'self','ctx','opponent','inflictFatigueDamage','getBonusFatigueDamage'}&set(lowerer.locals):fail('original Context/actor/call shadow')
    if not getattr(lowerer.session,'_artifact_fatigue_authenticated',False):
        validate(lowerer.program,lowerer.contract);lowerer.session._artifact_fatigue_authenticated=True
    if nodes(lowerer.program)[which]is not node:fail('new/cloned/moved expression is not original Source')
    values=[]
    if which=='bonus':
        # This expression stays an ordinary virtual opponent() call at its
        # ORIGINAL RHS evaluation point;no actor cache or coalescing.
        actor=lowerer.expr(node.callee.recv,path+'.callee.recv')
        if actor.type!='character':fail('original typed Character transport required')
        values=[actor]
    binding=copy.deepcopy(BINDINGS[which]);key='projection::artifact_fatigue_'+which
    lowerer.session.require_host_dependencies(OWNER,key,binding);lowerer.require_phase(binding,path)
    return T.Value(binding['result'],'call',values,{'key':key,'receiver':False,'binding':binding})

def make_fragment(program,main):
    proof=make_policy(program,main);deps={}
    for owner,names in ((OWNER,tuple(sorted(METHODS))),(CORE,('inflictFatigueDamage','opponent','character','setup')),
      (CONTEXT,('_init','_newDamageSource')),(SOURCE,('init','setDamage')),
      (COMBAT,('startFatigue','dealFatigueDamage','advanceTime','endCombat')),
      (CHAR,('getBonusFatigueDamage','addFatigueDamage','takeFatigueDamage'))):
        for name in names:
            actual,fn=program.method(owner,name)
            deps['artifact_fatigue_dependency::'+owner+'::'+name]={'source':actual,'method':name,
              'effective_source_sha256':F.sha(program.sources[program.classes[actual].source].encode()),'method_ast_sha256':digest(fn),
              'frozen_cpp':[{'path':p,'sha256':s}for p,s in FROZEN.items()if '/gen/shards/'in p]}
    return {'schema_version':1,'fragment_only':True,'native_passed':False,POLICY:proof,'source_bindings':deps,
      'integration':{'C':'global guard/validate/report;prehook before Mr owner rejection and generic attribute/call. No public calls/fields/newtypes.',
        'Runtime':'Root adds I64 published_fatigue_min_damage=0,reset0,setter stores amount before original double assignment. start/restart do not update;end existing set0 does. Real publication required before factory.',
        'Host':'include artifact_fatigue_atoms.inc after character_scalar utility and shared Mr inflict atom;private getters return I64 publication/bonus member.',
        'pending':'Source finite23/managed component/Native not executed. Exact original bonus getter uses unchanged RHS opponent evaluation and nonnull scalar-result utility;no public Character API. No broad physicalDouble fatigue claim.'}}

# Text-captured actual dependencies;factory requires real shared publication.
_STATIC=json.loads(r'''{"canonical":[["calls","gd_core/CoreItem.gd::inflictFatigueDamage",{"args":["i64"],"result":"void","phase":"after_setup","cpp":"h.rule_item_inflict_fatigue({self}, {arg0})","dispatches":["opponent"]}],["calls","gd_core/CoreItem.gd::opponent",{"args":[],"cpp":"h.rule_base_opponent({self})","result":"character"}],["calls","gd_core/CoreItem.gd::character",{"args":[],"cpp":"h.rule_base_character({self})","result":"character"}],["fields","gd_core/CoreItem.gd::ctx",{"common_lifecycle_owned":true,"cpp":"h.rule_item_context(self)","do_not_reinitialize_in_ready":true,"emits_signals":[],"field_id":"core_ctx","phase":"after_setup","readonly":true,"source_annotation":"","source_initializer_ast":null,"storage":"base","type":"context"}],["attributes","context::combat",{"type":"combat_service","cpp":"h.rule_context_combat_ref({recv})","readonly":true,"phase":"after_setup","ready_effect":"readonly_no_dispatch","emits_signals":[]}]],"frozen":{"native_sim_cpp/generation/1.1.10/recipe.json":"a86b0a56e25929e07fd42bf6f25a3b899dc7b446e079c8592c3227a66de71003","native_sim_cpp/generation/1.1.10/recipe.lock.json":"aeef5b3a5f523e3491c4e5db6a077a433eb51594f3eb6d4e838067d594796a5d","native_sim_cpp/versions/1.1.10/gd_rt.hpp":"06fa03f13b844179debf66160dae988a4632b3a8f1dbd256204ddb8561b357f1","native_sim_cpp/versions/1.1.10/gd_rt.cpp":"4b1ed4ea1fff8b3fd4d4d9d20fcb95ff7bf50f7ee5da2dfe422ed3aa86e76167","native_sim_cpp/versions/1.1.10/native_inline_dispatch.hpp":"1df5501470b221ce4d6b0b32e11ae24bc9af869005f010919ebef42e47676f15","native_sim_cpp/static_v1/generator/mr_struggles_atoms.inc":"c81919a0a57642c60b350484ab5f9e7944a8e1999c0fb626c4877959538dfaf5","native_sim_cpp/static_v1/generator/character_modifier_atoms.inc":"a1050aaae57120929f1e893e55680ab958682773ee8ef928537e30a3375ae96b","native_sim_cpp/static_v1/generator/character_extra_atoms.inc":"f5ce644fd22944d765a229a88c3deba64688326b3a11d0e86b7708cb5c6b324b","native_sim_cpp/static_v1/generator/fatigue_atoms.inc":"73364191ffb39d5a4c20a82968d1eb563e75938a505169a802afc1c54401997d","native_sim_cpp/static_v1/runtime/frame_runtime.hpp":"712ece36c622347e407532448d6bcb63e768b1a49ab995b8d085b04fd58085a5","native_sim_cpp/static_v1/runtime/battle_state.hpp":"35c6f5c63685d77bf76005b9ffcbb46000fb190fe096401fd35c669cbe8c5fd5","native_sim_cpp/static_v1/runtime/construction.hpp":"baadd95f798eeb3f4ccdfebc1115dc1e5db29cab623a8b84fa52e4cc7955cdac","native_sim_cpp/static_v1/runtime/lifecycle.hpp":"44edd7c9324d3d25b4c4e411aeb2fbe2c44e98081ee12cff27e094468103070a","native_sim_cpp/static_v1/runtime/numeric.hpp":"3c9560b022b774feddb35a89f7c9e9eba4c94293980d48b1c0a87dd273450994","native_sim_cpp/static_v1/runtime/types.hpp":"0d5a4dc2dbd94b0e3dae1aa45c4644d4ec089b20c2c9927e06e7a2a4d6685956","native_sim_cpp/static_v1/catalog/signal_schema.json":"c2145cd1e2b22c7fb10948fa88d0605d049d806531f3383a69f4437311ad6c7a","native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp":"1861ed466b996863cb8bceff4b51b54002ff570adde15d750a15c1d3d4cb927b","native_sim_cpp/versions/1.1.10/gen/shards/shard_02.cpp":"cd1a04c7102c76daf56dda7347168c0b86eaf55e35df1fd0fc7622c2f355a281","native_sim_cpp/versions/1.1.10/gen/shards/shard_03.cpp":"963429b82c200074fbb0bee67c81b27890f500c65358f91821bdfa0f94a3f42b","native_sim_cpp/versions/1.1.10/gen/shards/shard_05.cpp":"7b36453e0df25ecd6e9c16e03fc5b425468c56986f7ec6eb76e69e7546cbb325"},"functions":[["native_sim_cpp/static_v1/generator/host_methods.inc","EntityId rule_base_opponent(EntityId self)","fdc4dc3a4f76c960b0822afe8b5becdd8107ed342b60f75ecac807c24e769c72"],["native_sim_cpp/static_v1/generator/host_methods.inc","EntityId rule_base_character(EntityId self)","ff2e67b3d97609f1e47da8ea47ca6bd89febd4a2ac34b0421d166048b187e459"],["native_sim_cpp/static_v1/generator/context_atoms.inc","const ContextRef rule_item_context(","153c4cba9f80662a86103506d73697525d97488623345ccb465f21bb7040644b"],["native_sim_cpp/static_v1/generator/character_scalar_atoms.inc","bool rule_character_require_scalar_result(","7bfe14025e160d1bc6bafeaa7bf8bcd3f8a7f422418378fa01fc2508c6a37e00"],["native_sim_cpp/static_v1/runtime/frame_runtime.hpp","template<class Host> void start_fatigue(","fc67e11d78df87e321c3ddd484412bf88797b8e8db7f3193da01a2ce49392470"],["native_sim_cpp/static_v1/runtime/frame_runtime.hpp","template<class Host> void fatigue_damage(","9ba7706702a6d1c8743aac10650a06ee045d712ac269a09249fbd7d5c5cf8b2c"],["native_sim_cpp/static_v1/runtime/frame_runtime.hpp","template<class Host> void advance_time(","3a773d8ee4e407ab200991e945301f747d95cefc4f80af44f3ccaa61f8ea9af6"],["native_sim_cpp/static_v1/runtime/frame_runtime.hpp","template<class Host> void flush_combat_end(","31b24c938392474506251e8498a8199b0d916910229429dc30d7e47fa2954264"]],"files":["native_sim_cpp/static_v1/generator/artifact_fatigue_atoms.inc","native_sim_cpp/static_v1/runtime/core_runtime.hpp","native_sim_cpp/static_v1/runtime/core_frame.inc","native_sim_cpp/static_v1/runtime/frame_runtime.hpp","native_sim_cpp/static_v1/runtime/battle_state.hpp","native_sim_cpp/static_v1/runtime/lifecycle.hpp","native_sim_cpp/static_v1/runtime/construction.hpp","native_sim_cpp/static_v1/runtime/event_bus.hpp","native_sim_cpp/static_v1/runtime/startup_runtime.hpp","native_sim_cpp/static_v1/runtime/damage_runtime.hpp","native_sim_cpp/static_v1/kernel_api.cpp"]}''')
CANONICAL={(s,k):v for s,k,v in _STATIC["canonical"]}|PARENT_READY|INHERITED_DISPATCH
FROZEN=_STATIC["frozen"]
FUNCTIONS=_STATIC["functions"]
FILES=_STATIC["files"]
RESET_BASE='b626ec0d385b2a6b4914246b1a678cee2d60d73601a790068c0a9794b2c8a442'

CONNECT={'binds': 'not forwarded in frozenCPP;provided effects evaluated in source order then discarded', 'cpp': 'h.rule_connect_for_combat({self}, {arg0}, SignalKey{{{signal_key}}}, MethodId{{{callback_id}}})', 'emits_signals': [], 'emitters': {'combat_cpp': 'h.rule_combat_emitter()', 'context_cpp': 'h.rule_context_emitter()', 'entity_cpp': 'h.rule_entity_emitter({entity})'}, 'phase': 'after_setup', 'receiver': 'self,never emitter;literal leaf method closure mandatory', 'receiver_field': 'gd_core/CoreItem.gd::ctx', 'source_method': 'gd_core/CoreItem.gd::connectForCombat'}

FROZEN.update({'native_sim_cpp/versions/1.1.10/gen/shards/shard_10.cpp': '996b0d01c231d6a1d3021d9bb07f3a7fb89cf8551cd58840b3672114c3c38d8e', 'native_sim_cpp/versions/1.1.10/engine_wrapper.cpp': 'e79389c751de59867441d19ef42c54cf67b4f00c38f34d5929f8c2bea5c0fac5'})
