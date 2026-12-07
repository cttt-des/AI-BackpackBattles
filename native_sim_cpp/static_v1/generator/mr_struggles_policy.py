"""Three original Mr295 seams; no generic Event property or rewritten leaf."""
import copy
import json
from pathlib import Path
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function
import water_event_truth_policy as W

POLICY='mr_struggles_consumers'
OWNER='gd_core_items/MrStruggles.gd'
CORE='gd_core/CoreItem.gd'
CHAR='gd_core/CoreCharacter.gd'
EVENT='gd_core/CoreEvent.gd'
CONST='gd_core/CoreConst.gd'
RNG='gd_core/CoreRng.gd'
CONTEXT='gd_core/CoreContext.gd'
CALLER='native_sim_cpp/versions/1.1.10/gen/shards/shard_04.cpp'
GATE='native_sim_cpp/versions/1.1.10/native_inline_dispatch.hpp'
DEAD_PROOF_SHA='4b4697fe74c693086166b13203c255a399407e0ee24c2a451b6f809ae684be86'
METHOD='onDebuffed'
KEY=CORE+'::inflictFatigueDamage'
COUNT_KEY=CORE+'::checkTriggerCount'
COUNT_RUNTIME_SHA='ffebca0fd5af5537c5781019a24693667d335eba80bc1e3d15cd3aa2d3c33da5'
SIGNALS=('character_poison_changed','character_blind_changed','character_cold_changed')
OWN_FIELDS=('hasActivated','speedbuffTimer','activationParticles','healthThreshold',
            'bonusSpeed','fatigueDam','speedBuffParticles1','speedBuffParticles2')
SOURCE_HASHES={
    OWNER:'6520e0439e079205a73d5751a0382ec9664098b3de043d148323c464d9f62f93',
    CORE:'c7bd691b0e9236455b3567ce7287765d85e00f66b9bdcb20787759ead8f2277e',
    CHAR:'f057357214d169af1ce66114c42286801e69a321e7f1123cfab8f45419d42f15',
    EVENT:'4453ec447f939373134ef4bdc501220cc8069e5006b08956bb3bff1ee58271b1',
    CONST:'a63c014e399b875d9b947477326d04badf69c570936b34918346aade2ec1d606',
    RNG:'adb9a876ec7265a1e7e40f109a813aa19e40c0973b416aacb7833b31c61e57e8',
    CONTEXT:'954ea31ddab87ccd11b8c3d57c7951934c7b0d556c1493c47a13c0c12066e2f5',
    'gd_core/CoreBuff.gd':'52c9da913dc7ccad408df9652e4e1c27a047094af5b0a8629e8c5f72bd94a873',
    'gd_core/CoreCombatLog.gd':'1dbc23142c31182e9fdea9ab975f4c187d65e9f4a0b92a51a15cf8f2dd723cb0',
    'gd_core/CoreEventBus.gd':'c8dc2795827c6e6e71e627ed5b83e1278324a53322977d14a047c3b6496cf1b2'}
FATIGUE={'args':['i64'],'result':'void','phase':'after_setup',
    'cpp':'h.rule_item_inflict_fatigue({self}, {arg0})','dispatches':['opponent']}
COUNT={'args':['i64'],'result':'bool','phase':'after_setup','emits_signals':[],
    'cpp':'h.check_trigger_count({self}, {arg0})'}
DURATION={'args':[],'result':T.EVOLVING_NUMERIC,'phase':'after_setup',
    'ready_effect':'readonly_no_dispatch','emits_signals':[],
    'cpp':'h.rule_mr_duration_param_minus_one({recv})'}
FANOUT={'args':['character','character'],'result':'void','phase':'after_setup',
    'forbidden_during_ready':True,'emits_signals':[],
    'cpp':'h.rule_connect_character_buff({self}, {arg0}, {arg1}, {signal_key}, {callback_id})'}
TEMP_SIGNALS=tuple('character_'+name+'_changed'for name in
    ('block','lucky','regeneration','vampirism','spikes','mana','empower','heat','poison','blind','cold'))


def temporary_bindings():
    # Full actual 5arg overloads. Parent/duration evaluation and open fanout
    # must not be changed while retaining a recognizable function substring.
    return [{'args':['character','i64','i64',tag,'event'],
        'cpp':'h.rule_give_stacks_temporary({self}, {arg0}, {arg1}, {arg2}, {arg3}, {arg4})',
        'emits_signals':list(TEMP_SIGNALS),'phase':'after_setup','result':'event'}for tag in ('i64','f64')]


FILES=tuple('native_sim_cpp/'+p for p in (
    'static_v1/generator/mr_struggles_atoms.inc','static_v1/generator/fatigue_atoms.inc',
    'static_v1/generator/character_modifier_atoms.inc','static_v1/generator/character_extra_atoms.inc',
    'static_v1/generator/character_buff_fanout_atoms.inc','static_v1/generator/event_query_atoms.inc',
    'static_v1/generator/temporary_stack_atoms.inc','static_v1/runtime/damage_runtime.hpp',
    'static_v1/runtime/buff_runtime.hpp','static_v1/runtime/event_runtime.hpp',
    'static_v1/runtime/event_bus.hpp','static_v1/runtime/numeric_value.hpp',
    'static_v1/runtime/replay_input.hpp','static_v1/runtime/startup_runtime.hpp',
    'static_v1/runtime/frame_runtime.hpp','static_v1/runtime/battle_state.hpp',
    'static_v1/catalog/signals.py','static_v1/catalog/signal_schema.json',
    'versions/1.1.10/native_inline_dispatch.hpp','versions/1.1.10/engine_wrapper.cpp',
    'versions/1.1.10/gen/shards/shard_00.cpp','versions/1.1.10/gen/shards/shard_02.cpp',
    'versions/1.1.10/gen/shards/shard_03.cpp',
    'versions/1.1.10/gen/shards/shard_04.cpp','versions/1.1.10/gen/shards/shard_05.cpp',
    'versions/1.1.10/gen/shards/shard_06.cpp','versions/1.1.10/gen/shards/shard_07.cpp',
    'versions/1.1.10/gen/shards/shard_11.cpp'))
FUNCTIONS=(
    ('native_sim_cpp/static_v1/generator/host_methods.inc','EntityId rule_opponent(EntityId self)'),
    ('native_sim_cpp/static_v1/runtime/core_frame.inc','bool check_trigger_count(EntityId id, std::int64_t limit) {'),
    ('native_sim_cpp/static_v1/runtime/core_frame.inc','void configure_replay_modes(bool native_frame, bool scene_delays, int label_mode, double util_time) {'),
    ('native_sim_cpp/static_v1/runtime/core_runtime.hpp','    EventId create_stack_event(const buffs::StackEvent& value) {'),
    ('native_sim_cpp/static_v1/runtime/core_runtime.hpp','    void emit_stack_changed(std::uint8_t side, int type, std::int64_t delta, EventId id) {'))


def digest(value):
    return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())


def nodes(program):
    for source,expected in SOURCE_HASHES.items():
        if (source not in program.sources or F.sha(program.sources[source].encode())!=expected or
            source!=OWNER and program.by_name.get(Path(source).stem)!=source):
            raise T.Unsupported(POLICY,'fixed actual Mr/producer Source or class resolution changed:'+source)
    if program.lineage(OWNER)!=[OWNER,'gd_core_items/Item.gd',CORE]:
        raise T.Unsupported(POLICY,'actual Mr295 MRO required')
    methods={name:program.method(OWNER,name) for name in ('onPrepare',METHOD,'doCooldownEffect','_readyInit')}
    if any(pair is None or pair[0]!=OWNER for pair in methods.values()):
        raise T.Unsupported(POLICY,'actual owned Mr methods required')
    prepare=methods['onPrepare'][1];loop=prepare.body[0];connect=loop.body[0].expr
    business=methods[METHOD][1].body[-1].branches[0][1][0].branches[0][1]
    raw=business[0].init;duration=business[1].init
    call=methods['doCooldownEffect'][1].body[0].expr
    if (type(loop).__name__!='ForStmt' or loop.var!='debuff' or
        F.symbol_path(loop.seq)!='CoreConst.getDebuffs()' or
        F.symbol_path(connect.callee)!='connectForCombat' or len(connect.args)!=3 or
        F.symbol_path(connect.args[0])!='character()' or
        F.symbol_path(connect.args[1])!='character().buffs[].signalName' or
        connect.args[1].recv.key.name!='debuff' or connect.args[2].val!=METHOD or
        type(raw).__name__!='AttrExpr' or F.symbol_path(raw)!='event.type' or
        F.symbol_path(duration.callee)!='event.getParam' or len(duration.args)!=2 or
        duration.args[0].val!='duration' or type(duration.args[1]).__name__!='UnaryExpr' or
        duration.args[1].op!='-' or duration.args[1].expr.kind!='int' or duration.args[1].expr.val!=1 or
        type(call.callee).__name__!='IdentExpr' or call.callee.name!='inflictFatigueDamage' or
        len(call.args)!=1 or F.symbol_path(call.args[0])!='fatigueDam'):
        raise T.Unsupported(POLICY,'original inline loop/discarded Int call/raw type/default Int-1 nodes required')
    trace=methods[METHOD][1].body[0]
    count=methods[METHOD][1].body[-1].branches[0][0]
    if (type(trace).__name__!='ExprStmt' or type(trace.expr).__name__!='CallExpr' or
        F.symbol_path(trace.expr.callee)!='ctx.rng.trace_diag' or len(trace.expr.args)!=4 or
        type(trace.expr.args[0]).__name__!='LitExpr' or trace.expr.args[0].kind!='str' or
        trace.expr.args[0].val!='MSROLL'):
        raise T.Unsupported(POLICY,'complete original first MSROLL diagnostic Expr required')
    if (type(count).__name__!='CallExpr' or type(count.callee).__name__!='IdentExpr' or
        count.callee.name!='checkTriggerCount' or len(count.args)!=1 or
        type(count.args[0]).__name__!='LitExpr' or count.args[0].kind!='int' or count.args[0].val!=10):
        raise T.Unsupported(POLICY,'original private checkTriggerCount Int10 condition required')
    return {'loop':loop,'connect':connect,'raw_type':raw,'duration':duration,'fatigue':call,'trace':trace,'count':count}


def counter_proof(program,contract):
    if contract.get('calls',{}).get(COUNT_KEY)!=COUNT:
        raise T.Unsupported(POLICY,'exact private Int10 production count binding required')
    for section in ('entry_points','entries','helper_signatures','literal_methods','calls'):
        for key,row in contract.get(section,{}).items():
            rows=row if isinstance(row,list)else[row]
            if section=='calls' and key==COUNT_KEY:continue
            if key.rsplit('::',1)[-1]=='checkTriggerCount' or any(isinstance(r,dict)and
                (r.get('method')=='checkTriggerCount' or r.get('source_method')==COUNT_KEY)for r in rows):
                raise T.Unsupported(POLICY,'checkTriggerCount cannot acquire a public/helper/alternate Host entry')
    fields={}
    for name,member,tag,annotation,value in (
        ('triggersThisFrame','triggers_this_frame','i64','int',0),
        ('lastTriggerTime','last_trigger_time','f64','float',0.0)):
        expected={'common_lifecycle_owned':True,'cpp':'h.state().item(self).'+member,
            'do_not_reinitialize_in_ready':True,'field_id':'core_'+name,
            'proposal_sha256':'c9d2c23ef3647a2f514194ea03969c6f2cfb85d4205f68785539e4ca041c604b',
            'source_annotation':annotation,'source_initializer_ast':{'kind':annotation,'node':'LitExpr','val':value},
            'storage':'base','type':tag}
        if (contract.get('fields',{}).get(CORE+'::'+name)!=expected or
            program.fields(OWNER).get(name,(None,))[0]!=CORE):
            raise T.Unsupported(POLICY,'canonical lifecycle-owned base count/time fields required:'+name)
        fields[CORE+'::'+name]=expected
    time={'cpp':'h.rule_context_time({recv})','emits_signals':[],'phase':'after_setup','readonly':True,
        'ready_effect':'readonly_no_dispatch','type':'f64'}
    if contract.get('attributes',{}).get('context::time')!=time:
        raise T.Unsupported(POLICY,'actual live Context time binding required')
    fn=program.method(CORE,'checkTriggerCount')[1]
    init=fn.body[0]
    if (type(init).__name__!='VarStmt' or init.type_ann!='float' or
        type(init.init).__name__!='BinExpr' or init.init.op!='+' or
        F.symbol_path(init.init.left)!='ctx.replay_util_time' or F.symbol_path(init.init.right)!='ctx.time'):
        raise T.Unsupported(POLICY,'effective replayUtil offset then live time Source sum required')
    runtime=cpp_function('native_sim_cpp/static_v1/runtime/core_frame.inc',
        'bool check_trigger_count(EntityId id, std::int64_t limit) {')
    if F.sha(runtime.encode())!=COUNT_RUNTIME_SHA:
        raise T.Unsupported(POLICY,'existing production trigger count implementation changed')
    return {'binding':copy.deepcopy(COUNT),'canonical_fields':fields,'time_attribute':time,
        'runtime_function_sha256':COUNT_RUNTIME_SHA,
        'effective_method_ast_sha256':digest(fn),
        'frozen_function_sha256':F.sha(cpp_function('native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp',
            'gd::GdVal Gd__gd_core__CoreItem::fn_checkTriggerCount(').encode()),
        'context_replay_method_ast_sha256':digest(program.method(CONTEXT,'setReplayInitial')[1]),
        'context_replay_cpp_sha256':F.sha(cpp_function('native_sim_cpp/versions/1.1.10/gen/shards/shard_07.cpp',
            'gd::GdVal Gd__gd_core__CoreContext::fn_setReplayInitial(').encode()),
        'semantics':'Float time=replay_util_time+s.time,not raw ctx.time. time>Float(count) resets count=1 then writes lastTriggerTime=time without limit test;otherwise increment Int count then return false iff newcount>10. Equal time increments;lastTriggerTime stays unchanged on that path. No per-frame reset/lastTriggerTime comparison/RNG/event/extra hot range guards. Original finite callback/resource and signed-Int domain retained.'}


def trace_projection(program,contract):
    """The frozen caller guards ALL argument evaluation,not a trace no-op."""
    dead=contract.get('source_dead_diagnostics',{})
    if (dead.get('enabled')is not True or dead.get('execution_domain')!='fresh_public_cabi_diagnostics_disabled' or
        digest(dead)!=DEAD_PROOF_SHA):
        raise T.Unsupported(POLICY,'complete existing fresh-CABI disabled diagnostics proof required')
    ctx={'common_lifecycle_owned':True,'cpp':'h.rule_item_context(self)',
        'do_not_reinitialize_in_ready':True,'emits_signals':[],'field_id':'core_ctx',
        'phase':'after_setup','readonly':True,'source_annotation':'','source_initializer_ast':None,
        'storage':'base','type':'context'}
    rng={'cpp':'h.rule_context_rng({recv})','emits_signals':[],'phase':'after_setup',
        'readonly':True,'ready_effect':'readonly_no_dispatch','type':'core_rng'}
    if contract.get('fields',{}).get(CORE+'::ctx')!=ctx or contract.get('attributes',{}).get('context::rng')!=rng:
        raise T.Unsupported(POLICY,'exact lifecycle Context/CoreRng binding required for frozen trace gate')
    if any(RNG+'::'+name in contract.get('fields',{}) or 'core_rng::'+name in contract.get('attributes',{})
        for name in ('oracle_trace','_stacktrace')):
        raise T.Unsupported(POLICY,'trace flags cannot acquire a Host storage or public getter domain')
    refs={r['path']:r['sha256']for row in dead['entries']for r in row['required_frozen_cpp']}
    for path,expected in refs.items():
        if F.sha((F.ROOT/path).read_bytes())!=expected:
            raise T.Unsupported(POLICY,'frozen exact Context/Rng/entry/gate implementation changed:'+path)
    raw=(F.RECIPE/'recipe.json').read_bytes();recipe=json.loads(raw)
    if (F.sha(raw)!=json.loads((F.RECIPE/'recipe.lock.json').read_bytes())['recipe_sha256'] or
        program.identities.get('recipe_sha256')!=F.sha(raw) or
        program.identities.get('target_dll_sha256')!=dead['reference_dll_sha256'] or
        program.identities.get('parser_effective_sha256')!=dead['parser_effective_sha256'] or
        recipe['target_dll_sha256']!=dead['reference_dll_sha256']):
        raise T.Unsupported(POLICY,'frozen trace recipe/parser/public-CABI identity changed')
    patch=next(row for row in recipe['postgen_patches']if row['path']=='gen/shards/shard_04.cpp')
    if (F.sha((F.RECIPE/patch['patch']).read_bytes())!=patch['patch_sha256'] or
        F.sha((F.ROOT/CALLER).read_bytes())!=patch['after_sha256']):
        raise T.Unsupported(POLICY,'actual Mr frozen caller/postgen gate output changed')
    function=cpp_function(CALLER,'gd::GdVal Gd__gd_core_items__MrStruggles::fn_onDebuffed(')
    guard='if (gd::native_trace_diag_enabled(this->f_ctx)) {'
    if function.count(guard)!=1:raise T.Unsupported(POLICY,'one original frozen Mr trace gate required')
    start=function.index(guard)+len(guard);depth=1;stop=start
    while depth and stop<len(function):
        depth+=(function[stop]=='{')-(function[stop]=='}');stop+=1
    if depth:raise T.Unsupported(POLICY,'unterminated frozen Mr trace region')
    region=function[start:stop-1];after=function[stop:]
    business=('fn_checkTriggerCount','fn_rollChance','fn_giveStacksTemporary')
    if ('SYM_GEN_trace_diag_1741'not in region or any(name in region for name in business) or
        not all(name in after for name in business)):
        raise T.Unsupported(POLICY,'only complete diagnostic arguments may be inside the frozen gate')
    gate=cpp_function(GATE,'inline bool native_trace_diag_enabled(const GdVal& ctx_val) {')
    return {'execution_domain':'fresh_public_cabi_diagnostics_disabled','existing_proof':copy.deepcopy(dead),
        'ctx_binding':ctx,'rng_binding':rng,'postgen_patch':patch,'recipe_sha256':F.sha(raw),
        'statement_ast_sha256':digest(nodes(program)['trace']),'source_path':'$.body[0]',
        'cpp_function_sha256':F.sha(function.encode()),'cpp_guarded_region_sha256':F.sha(region.encode()),
        'complete_gate_function_sha256':F.sha(gate.encode()),
        'frozen_cpp':[{'path':path,'sha256':expected}for path,expected in refs.items()],
        'boundary':'Exact fresh CoreContext/CoreRng metadata only. Gate falls back true for foreign/Null objects;those are NOT admitted. Original oracle_trace/_stacktrace defaults and empty-environment/entry proof remain mandatory. Whole first Expr+arguments absent only here;all subsequent Source business statements retained.'}


def source_inventory(program):
    # Existing exact closed factory/type-writer proof; retain Water's domain.
    factories,writers=W.source_inventory(program)
    duration_writes=[];emissions=[]
    for owner,info in program.classes.items():
        for fn in info.decl.funcs:
            for node,path,_ in F.walk(fn):
                if type(node).__name__=='AssignStmt' and type(node.target).__name__=='AttrExpr' and node.target.attr in ('oracle_trace','_stacktrace'):
                    raise T.Unsupported(POLICY,'external trace flag writer invalidates fresh trace-off domain')
                if type(node).__name__!='CallExpr':continue
                name=F.symbol_path(node.callee)or''
                short=name.rsplit('.',1)[-1]
                if short in ('set','set_deferred','set_indexed','setParam') and any(
                    type(a).__name__=='LitExpr' and a.kind=='str' and a.val in ('duration','params') for a in node.args):
                    if owner!='gd_core/CoreCombatLog.gd' or short!='setParam':
                        raise T.Unsupported(POLICY,'external/reflective duration producer requires new payload proof')
                    duration_writes.append([owner,fn.name,path,digest(node)])
                if short in ('set','set_deferred','set_indexed') and any(
                    type(a).__name__=='LitExpr' and a.kind=='str' and a.val in ('oracle_trace','_stacktrace')for a in node.args):
                    raise T.Unsupported(POLICY,'reflective trace flag writer invalidates fresh trace-off domain')
                if any(type(a).__name__=='LitExpr' and a.kind=='str' and a.val in SIGNALS for a in node.args):
                    if short!='connectForCombat':
                        raise T.Unsupported(POLICY,'explicit symbolic Debuff signal producer outside original CoreBuff')
                if short=='onDebuffed' and (type(node.callee).__name__=='AttrExpr' or
                    program.method(owner,METHOD) and program.method(owner,METHOD)[0]==OWNER):
                    raise T.Unsupported(POLICY,'Mr callback cannot escape to ordinary/public method calls')
                if short=='emitEvent' and any(F.symbol_path(a)=='signalName' for a in node.args):
                    # The fixed Bus emitSignal wrapper forwards its formal
                    # name with Null log-event and unchanged arguments. It is
                    # routing, not a new producer of a Debuff payload; exposed
                    # generated emitSignal names remain the finite old domain.
                    if owner=='gd_core/CoreEventBus.gd' and fn.name=='emitSignal':continue
                    if owner!='gd_core/CoreBuff.gd':
                        raise T.Unsupported(POLICY,'new dynamic Buff signal producer requires new event proof')
                    emissions.append([owner,fn.name,path,digest(node)])
    if len(emissions)!=2:
        raise T.Unsupported(POLICY,'two original CoreBuff gain/loss emitEvent producers required')
    return {'factories':factories,'type_writers':writers,'duration_writes':duration_writes,'buff_emissions':emissions}


def make_policy(program,contract):
    selected=nodes(program)
    if [i for i,r in enumerate(json.loads(F.RUNTIME.read_bytes())['items'].values())
        if r['script'].removeprefix('res://')==OWNER]!=[295]:
        raise T.Unsupported(POLICY,'actual registry Mr295 required')
    if contract.get('calls',{}).get(KEY)!=FATIGUE or not T.numeric_fields_enabled(contract):
        raise T.Unsupported(POLICY,'exact discarded Int fatigue atom and numeric tags required')
    for field in OWN_FIELDS:
        if OWNER+'::'+field in contract.get('fields',{}):
            raise T.Unsupported(POLICY,'all Mr own fields require canonical generated storage:'+field)
    if ('event::type' in contract.get('attributes',{}) or
        'CoreEvent.new' in contract.get('static_calls',{})):
        raise T.Unsupported(POLICY,'no generic nullable Event attribute/factory authorization')
    for section in ('entry_points','entries','helper_signatures','calls','literal_methods'):
        for key,row in contract.get(section,{}).items():
            if key.rsplit('::',1)[-1]==METHOD or isinstance(row,dict) and row.get('method')==METHOD:
                raise T.Unsupported(POLICY,'Mr callback is not a public helper entry')
    # Compiler.compile selects a qualified Host call before lowering its body.
    # Preserve EVERY actual declared Mr method,not just the callback: otherwise
    # a refreshed policy could bless skipping ready/fanout/business Source.
    # Global unqualified entry signatures and required Core atoms are retained.
    declared={fn.name for fn in program.classes[OWNER].decl.funcs}
    owned_keys={OWNER+'::'+name for name in declared}
    for section in ('entry_points','entries','helper_signatures','calls','literal_methods'):
        for key,rows in contract.get(section,{}).items():
            rows=rows if isinstance(rows,list)else[rows]
            if key in owned_keys or any(isinstance(row,dict) and (
                row.get('source_method')in owned_keys or
                row.get('owner')==OWNER and row.get('method',key.rsplit('::',1)[-1])in declared)
                for row in rows):
                raise T.Unsupported(POLICY,'Mr declared methods must retain their actual Source bodies:'+section+':'+key)
    for actor in ('character','opponent'):
        if contract.get('calls',{}).get(CORE+'::'+actor)!={'args':[],'cpp':'h.rule_base_'+actor+'({self})','result':'character'}:
            raise T.Unsupported(POLICY,'original Core actor lowering/virtual dispatch required')
    expected=[{'args':[tag],'cpp':'h.rule_character_add_fatigue_damage({recv}, {arg0})',
        'emits_signals':['fatigue_damage_changed'],'phase':'after_setup','result':'void'}for tag in ('i64','f64','bool')]
    if contract.get('calls',{}).get('character::addFatigueDamage')!=expected:
        raise T.Unsupported(POLICY,'original Int assignment then101 fanout primitive required')
    take=[{'args':args,'cpp':cpp,'phase':'after_setup','result':'void'}for args,cpp in
        (([],'h.rule_character_take_fatigue({recv})'),(['item'],'h.rule_character_take_fatigue({recv}, {arg0})'),
         (['null'],'h.rule_character_take_fatigue({recv})'))]
    if contract.get('calls',{}).get('character::takeFatigueDamage')!=take:
        raise T.Unsupported(POLICY,'original current shared Source primitive required')
    temp=contract['calls'][CORE+'::giveStacksTemporary']
    wanted=temporary_bindings()
    actual=[row for row in temp if row.get('args')in [r['args']for r in wanted]]
    if actual!=wanted:
        raise T.Unsupported(POLICY,'complete original 5arg temporary bindings/parent/duration/fanout required')
    binding=T.join_numeric_bindings(contract,temp,
        ['character','i64','i64',T.EVOLVING_NUMERIC,'event'],POLICY)
    if (binding is None or binding['result']!='event' or 'ready_effect'in binding or
        'h.rule_give_stacks_temporary(' not in binding['cpp']):
        raise T.Unsupported(POLICY,'existing full temporary Stack gain numeric join/fanout required')
    schema=json.loads((F.ROOT/'native_sim_cpp/static_v1/catalog/signal_schema.json').read_bytes())
    by_name={row['name']:row for row in schema['signals']}
    rows=[by_name[name]for name in SIGNALS]
    if any(row['payload']!=['i64','event'] or row['transport']!='core_event_bus' or
        {(site['owner'],site['method'],site['effective_sha256'])for site in row['emit_sites']}!={
            ('gd_core/CoreBuff.gd',method,SOURCE_HASHES['gd_core/CoreBuff.gd'])for method in
            ('gainTemporary','changeCurrentLogShowLabel')} for row in rows):
        raise T.Unsupported(POLICY,'actual symbolic three Debuff signal payload required')
    methods={}
    for owner,names in {OWNER:('onPrepare',METHOD,'doCooldownEffect','onDamaged','onSpeedbuffTimeout','onCombatEnd','_readyInit'),
        CORE:('inflictFatigueDamage','character','opponent','setup','giveStacksTemporary','connectForCombat'),
        CHAR:('addFatigueDamage','takeFatigueDamage','takeDamage'),EVENT:('_init','getParam'),
        CONST:('getDebuffs',),'gd_core/CoreEventBus.gd':('emitEvent','emitAndLog','flushLoggingQueue'),
        'gd_core/CoreCombatLog.gd':('createEvent','createEvent_Stack','createEvent_StackTemporary')}.items():
        for name in names:
            actual,fn=program.method(owner,name)
            methods[owner+'::'+name]={'owner':actual,'ast_sha256':digest(fn)}
    return {'enabled':True,'domain':'exact_mr295_fatigue_inline_debuff_callback',
        'source_universe_sha256':digest({k:F.sha(v.encode())for k,v in program.sources.items()}),
        'sources':copy.deepcopy(SOURCE_HASHES),'methods':methods,
        'nodes':{k:digest(v)for k,v in selected.items()},'producer_inventory':source_inventory(program),
        'signals':copy.deepcopy(rows),'debuff_types':[108,109,110],
        'binding':copy.deepcopy(FATIGUE),'duration':copy.deepcopy(DURATION),'fanout':copy.deepcopy(FANOUT),
        'temporary_bindings':copy.deepcopy(actual),'temporary_join':copy.deepcopy(binding),
        'trace_projection':trace_projection(program,contract),
        'counter':counter_proof(program,contract),
        'source_bindings':copy.deepcopy({k:contract.get('source_bindings',{}).get(k)for k in
            (CORE+'::character',CORE+'::opponent','character::addFatigueDamage','character::takeFatigueDamage',CORE+'::giveStacksTemporary')}),
        'producer_surfaces':{k:copy.deepcopy(contract.get(k,{}))for k in
            ('literal_signal_emits','literal_bus_connections','literal_callback_fanouts','callback_connect')},
        'primitive_files':[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in FILES],
        'runtime_functions':[{'path':p,'marker':m,'sha256':F.sha(cpp_function(p,m).encode())}for p,m in FUNCTIONS],
        'boundaries':{'types':'Debuff Event.type108..110,not catalog SignalKey numbers; symbolic signal producers only.',
            'logging':'gd_native_create_event sh05:437 always constructs Event/params in both paths,including LoggingNone. emitEvent queues onlyDelayed; callback payload Event survives log suppression. EventStore deque and delayed captured Arguments retain handle until reset.',
            'duration':'Original Buff temporary Float duration or absent Int-1; Int transport preserved. Null/Bool/custom mutable duration producers are outside this Source domain.',
            'fatigue':'Two live virtual opponent calls around101; current shared Source,no_event parent;self ignored by takeFatigue,never damage/event origin. Open synchronous fanout.'}}


def validate(program,contract):
    if contract.get(POLICY,{}).get('enabled')is not True or contract[POLICY]!=make_policy(program,contract):
        raise T.Unsupported(POLICY,'complete fixed Mr Source/producer/primitive proof missing or changed')


def authenticate(lowerer,path):
    if not getattr(lowerer.session,'_mr295_authenticated',False):
        validate(lowerer.program,lowerer.contract)
        lowerer.session._mr295_authenticated=True
    forbidden={'self','character','opponent','ctx','CoreConst','CoreEvent',*OWN_FIELDS,
        'inflictFatigueDamage','checkTriggerCount','triggersThisFrame','lastTriggerTime'}
    if forbidden&set(lowerer.locals):raise T.Unsupported(path,'Mr class/actor/owned state is shadowed')


def lower_statements(lowerer,body,path):
    if lowerer.owner!=OWNER or lowerer.current_method not in ('onPrepare',METHOD):return None
    if path!='$.body':return None # original nested business remains ordinary lowering
    actual=lowerer.program.method(OWNER,lowerer.current_method)[1]
    if body is not actual.body:raise T.Unsupported(path,'original Mr method body identity required')
    if lowerer.leaf!=OWNER:raise T.Unsupported(path,'inline Mr fanout has no derived leaf authorization')
    authenticate(lowerer,path);selected=nodes(lowerer.program)
    if lowerer.current_method==METHOD:
        record=lowerer.session.callbacks.get((OWNER,OWNER,METHOD,('i64','event')))
        if (record is None or record.get('error') or record.get('provided')!=['i64','event'] or
            lowerer.locals.get('amount')!='i64' or lowerer.locals.get('event')!='event' or
            lowerer.fields.get('ctx',(None,))[0]!=CORE or body[0]is not selected['trace']):
            raise T.Unsupported(path,'trace projection needs original registered callback/exact lifecycle context')
        audit=getattr(lowerer.session,'pruned_mr_diagnostics',None)
        if audit is None:audit=lowerer.session.pruned_mr_diagnostics={}
        audit[(OWNER,METHOD,'$.body[0]')]=copy.deepcopy(lowerer.contract[POLICY]['trace_projection'])
        # The frozen CPP gate excludes this entire first Expr AND arguments.
        # No business statement is rebuilt;all remaining nodes use the normal
        # Lowerer,including checkTriggerCount/rollChance and their exact order.
        return T.Lowerer.statements(lowerer,body[1:],path+'.after_original_trace_expr')
    loop=selected['loop'];connect=selected['connect']
    callback=lowerer.session.callback(OWNER,METHOD,['i64','event'],path+'.original_debuff_callback')
    calls=[]
    for row in lowerer.contract[POLICY]['signals']:
        if lowerer.session.signals()['by_name'].get(row['name'])!=row:
            raise T.Unsupported(path,'Compiler actual symbolic Debuff producer schema changed')
        first=lowerer.expr(connect.args[0],path+'.first_character')
        second=lowerer.expr(connect.args[1].recv.recv.recv,path+'.second_character')
        if first.type!='character' or second.type!='character':
            raise T.Unsupported(path,'two original virtual nullable Character getters required')
        bound=dict(FANOUT,registers_callback=callback['method_id'],registered_signal=row['name'],emitter_domain='character')
        bound['cpp']=bound['cpp'].replace('{signal_key}',str(row['key'])).replace('{callback_id}',str(callback['method_id']))
        lowerer.require_phase(bound,path)
        calls.append({'op':'eval','value':T.Value('void','call',[first,second],
            {'key':'projection::mr_inline_debuff','receiver':False,'binding':bound})})
    lowerer.session.host_calls.add('projection::mr_inline_debuff')
    # The original tail nodes remain unchanged. This explicit subpath avoids
    # pretending the projected loop's diagnostic indices are original ones.
    calls.extend(T.Lowerer.statements(lowerer,body[1:],path+'.after_original_debuff_loop'))
    return calls


def lower(lowerer,node,path):
    kind=type(node).__name__
    count=(kind=='SuperCallExpr'and node.method=='checkTriggerCount' or kind=='CallExpr'and
        (type(node.callee).__name__=='IdentExpr'and node.callee.name=='checkTriggerCount' or
         type(node.callee).__name__=='AttrExpr'and node.callee.attr=='checkTriggerCount'))
    fatigue=(kind=='SuperCallExpr' and node.method=='inflictFatigueDamage' or kind=='CallExpr' and
        (type(node.callee).__name__=='IdentExpr' and node.callee.name=='inflictFatigueDamage' or
         type(node.callee).__name__=='AttrExpr' and node.callee.attr=='inflictFatigueDamage'))
    raw=(kind=='AttrExpr' and node.attr=='type' and type(node.recv).__name__=='IdentExpr' and
         lowerer.locals.get(node.recv.name)=='event')
    duration=(kind=='CallExpr' and type(node.callee).__name__=='AttrExpr' and node.callee.attr=='getParam' and
        lowerer.owner==OWNER and lowerer.current_method==METHOD)
    if not(fatigue or count or raw or duration):return None
    # Other Event readers keep the existing Water/ExtraAngy/generic rules.
    if not(fatigue or count) and (lowerer.owner!=OWNER or lowerer.current_method!=METHOD):return None
    method='doCooldownEffect'if fatigue else METHOD
    if lowerer.owner!=OWNER or lowerer.leaf!=OWNER or lowerer.current_method!=method:
        raise T.Unsupported(path,'Mr seam is sealed to the original actual owner/method')
    authenticate(lowerer,path);selected=nodes(lowerer.program)
    expected=selected['fatigue'if fatigue else'count'if count else'raw_type'if raw else'duration']
    if node is not expected:raise T.Unsupported(path,'original unshadowed Mr node identity required')
    if fatigue:
        value=lowerer.expr(node.args[0],path+'.amount');key=OWNER+'::fatigueDam'
        canonical=lowerer.session.scalar_binding(OWNER,key)
        if (not lowerer.session.automatic_scalar_state or value.type!='i64' or value.op!='field' or
            value.data!=key or canonical.get('type')!='i64' or lowerer.used_fields.get(key)!=canonical):
            raise T.Unsupported(path,'actual ready-owned canonical generated Int fatigueDam required')
        lowerer.session.require_host_dependencies(OWNER,KEY,FATIGUE)
        lowerer.require_phase(FATIGUE,path)
        return T.Value('void','call',[value],{'key':KEY,'receiver':False,'binding':FATIGUE})
    record=lowerer.session.callbacks.get((OWNER,OWNER,METHOD,('i64','event')))
    if (record is None or record.get('error') or record.get('provided')!=['i64','event'] or
        lowerer.locals.get('amount')!='i64' or lowerer.locals.get('event')!='event'):
        raise T.Unsupported(path,'actual registered three-Debuff callback payload required')
    if count:
        limit=lowerer.expr(node.args[0],path+'.limit')
        if limit.type!='i64' or limit.op!='literal' or limit.data!=10:
            raise T.Unsupported(path,'only original Int10 Source condition enters count primitive')
        lowerer.require_phase(COUNT,path);lowerer.session.host_calls.add(COUNT_KEY)
        return T.Value('bool','call',[limit],{'key':COUNT_KEY,'receiver':False,'binding':COUNT})
    receiver=lowerer.expr(node.recv if raw else node.callee.recv,path+'.event')
    if receiver.type!='event' or receiver.op!='local' or receiver.data!='event':
        raise T.Unsupported(path,'original stable callback EventId required')
    if raw:
        binding=lowerer.contract['calls']['event::getType']
        if binding!={'args':[],'cpp':'h.rule_event_type({recv})','result':'i64','phase':'after_setup','emits_signals':[]}:
            raise T.Unsupported(path,'existing strict Event type getter required')
        key='projection::mr_event_type';result='i64'
    else:binding=DURATION;key='projection::mr_duration_minus_one';result=T.EVOLVING_NUMERIC
    lowerer.require_phase(binding,path);lowerer.session.host_calls.add(key)
    return T.Value(result,'call',[receiver],{'key':key,'receiver':True,'binding':binding})
