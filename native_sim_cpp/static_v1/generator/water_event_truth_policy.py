"""Only WaterElemental's original raw Event.type == Mana comparison.

No raw nullable property is exposed as Int. The surrounding two short circuits,
state transitions and all leaf business remain ordinary generated Source AST.
"""
import copy
import json
from pathlib import Path
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

POLICY='water_event_truth_projection'
OWNER='gd_core_items/Exclusive/WaterElemental.gd'
METHOD='onManaChanged'
EVENT='gd_core/CoreEvent.gd'
CORE='gd_core/CoreItem.gd'
CONST='gd_core/CoreConst.gd'
DOMAIN='exact_water498_raw_event_type_mana_comparison'
KEY='projection::water_event_is_mana'
BINDING={'args':['event'],'result':'bool','cpp':'h.rule_water_event_is_mana({arg0})',
         'phase':'after_setup','ready_effect':'readonly_no_dispatch','emits_signals':[]}
CALLBACK={'binds':'not forwarded in frozenCPP;provided effects evaluated in source order then discarded',
 'cpp':'h.rule_connect_for_combat({self}, {arg0}, SignalKey{{{signal_key}}}, MethodId{{{callback_id}}})',
 'emits_signals':[],
 'emitters':{'combat_cpp':'h.rule_combat_emitter()','context_cpp':'h.rule_context_emitter()',
             'entity_cpp':'h.rule_entity_emitter({entity})'},
 'phase':'after_setup','receiver':'self,never emitter;literal leaf method closure mandatory',
 'receiver_field':CORE+'::ctx','source_method':CORE+'::connectForCombat'}
METHOD_HASH='0fd1624a3963e5a63d94991ede814d5bc90e7c5add7963082e032429490ccee4'
# Fixed original effective bodies,not just a manifest a changed Program can
# refresh. These close the nullable/tagged Source factory,writer and Bus chain.
SOURCE_HASHES={
 OWNER:'278b961d0d75e7c1f73eb295330d1783fd7d8efdcb3765eee29b2b4fe645d157',
 EVENT:'4453ec447f939373134ef4bdc501220cc8069e5006b08956bb3bff1ee58271b1',
 'gd_core/CoreBuff.gd':'52c9da913dc7ccad408df9652e4e1c27a047094af5b0a8629e8c5f72bd94a873',
 'gd_core/CoreCombatLog.gd':'1dbc23142c31182e9fdea9ab975f4c187d65e9f4a0b92a51a15cf8f2dd723cb0',
 'gd_core/CoreCharacter.gd':'f057357214d169af1ce66114c42286801e69a321e7f1123cfab8f45419d42f15',
 'gd_core/CoreEventBus.gd':'c8dc2795827c6e6e71e627ed5b83e1278324a53322977d14a047c3b6496cf1b2',
 CONST:'a63c014e399b875d9b947477326d04badf69c570936b34918346aade2ec1d606'}
FILES=tuple('native_sim_cpp/'+s for s in (
 'static_v1/generator/water_event_truth_atoms.inc',
 'static_v1/generator/water_event_truth_policy.py',
 'static_v1/generator/event_query_atoms.inc',
 'static_v1/generator/compile_rules.py',
 'static_v1/catalog/signals.py','static_v1/catalog/signal_schema.json',
 'static_v1/runtime/types.hpp','static_v1/runtime/event_runtime.hpp',
 'static_v1/runtime/event_bus.hpp','static_v1/runtime/buff_runtime.hpp',
 'static_v1/runtime/startup_runtime.hpp','static_v1/runtime/replay_input.hpp',
 'versions/1.1.10/gen/shards/shard_00.cpp',
 'versions/1.1.10/gen/shards/shard_02.cpp',
 'versions/1.1.10/gen/shards/shard_03.cpp',
 'versions/1.1.10/gen/shards/shard_11.cpp',
 'versions/1.1.10/gen/shards/shard_12.cpp',
 'versions/1.1.10/gd_rt.hpp','versions/1.1.10/gd_rt.cpp'))
FUNCTIONS=(('native_sim_cpp/static_v1/runtime/core_runtime.hpp',
            '    EventId create_stack_event(const buffs::StackEvent& value) {'),
           ('native_sim_cpp/static_v1/runtime/core_runtime.hpp',
            '    void emit_stack_changed(std::uint8_t side, int type, std::int64_t delta, EventId id) {'))


def digest(value):
    return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())


def nodes(program):
    for source,expected in SOURCE_HASHES.items():
        if source not in program.sources or F.sha(program.sources[source].encode())!=expected:
            raise T.Unsupported(POLICY,'fixed effective Source factory/writer/tag/Bus body changed:'+source)
    target=program.method(OWNER,METHOD)
    if (target is None or target[0]!=OWNER or digest(target[1])!=METHOD_HASH or
        program.lineage(OWNER)!=[OWNER,'gd_core_items/Weapon.gd','gd_core_items/Item.gd',CORE] or
        any(program.by_name.get(Path(source).stem)!=source for source in SOURCE_HASHES)):
        raise T.Unsupported(POLICY,'actual Water498 callback/MRO/class resolution changed')
    fn=target[1];condition=fn.body[0].branches[0][0]
    comparison=condition.left.right
    if (type(condition).__name__!='BinExpr' or condition.op!='and' or
        type(condition.left).__name__!='BinExpr' or condition.left.op!='and' or
        F.symbol_path(condition.left.left.left)!='amount' or condition.left.left.op!='<' or
        type(condition.left.left.right).__name__!='LitExpr' or condition.left.left.right.kind!='int' or condition.left.left.right.val!=0 or
        type(comparison).__name__!='BinExpr' or comparison.op!='==' or
        type(comparison.left).__name__!='AttrExpr' or comparison.left.attr!='type' or
        type(comparison.left.recv).__name__!='IdentExpr' or comparison.left.recv.name!='event' or
        F.symbol_path(comparison.right)!='CoreConst.EventType.Mana' or
        type(condition.right).__name__!='CallExpr' or F.symbol_path(condition.right.callee)!='event.getParam' or
        [F.serialize(a)for a in condition.right.args]!=[{'node':'LitExpr','kind':'str','val':'used'},{'node':'LitExpr','kind':'bool','val':False}]):
        raise T.Unsupported(POLICY,'original negative amount/type105/used false short circuit required')
    prepare=program.method(OWNER,'onPrepare')
    connect=prepare[1].body[0].expr
    if (prepare[0]!=OWNER or F.symbol_path(connect.callee)!='connectForCombat' or
        len(connect.args)!=3 or F.symbol_path(connect.args[0].callee)!='character' or connect.args[0].args or
        [a.val for a in connect.args[1:]]!=['character_mana_changed',METHOD]):
        raise T.Unsupported(POLICY,'one original Character Mana connection required')
    if any(name in program.fields(OWNER)for name in ('CoreConst','CoreEvent','event','amount')):
        raise T.Unsupported(POLICY,'callback classes/parameters cannot be shadowed by fields')
    return fn,condition,comparison,connect


def source_inventory(program):
    factories=[];writers=[]
    for owner,info in program.classes.items():
        for fn in info.decl.funcs:
            for node,path,_ in F.walk(fn):
                kind=type(node).__name__
                if kind=='CallExpr':
                    callee=F.symbol_path(node.callee)or''
                    if callee=='CoreEvent.new':factories.append([owner,fn.name,path,digest(node)])
                    if callee.rsplit('.',1)[-1]in('set','set_deferred','set_indexed') and any(
                        type(a).__name__=='LitExpr'and a.kind=='str'and a.val=='type'for a in node.args):
                        raise T.Unsupported(POLICY,'reflective type writer is outside the closed Event domain')
                    if any(type(a).__name__=='LitExpr'and a.kind=='str'and a.val=='character_mana_changed'for a in node.args):
                        if callee.rsplit('.',1)[-1]!='connectForCombat':
                            raise T.Unsupported(POLICY,'new explicit Mana producer/queue requires new payload proof')
                if kind=='AssignStmt':
                    if type(node.target).__name__=='AttrExpr'and node.target.attr=='type':
                        raise T.Unsupported(POLICY,'new external type writer outside original Event constructor')
                    if (program.fields(owner).get('type',(None,))[0]==EVENT and
                        F.symbol_path(node.target)in('type','self.type')):
                        writers.append([owner,fn.name,path,digest(node)])
    if (len(factories)!=1 or factories[0][:3]!=['gd_core/CoreCombatLog.gd','createEvent','$.body[1].init'] or
        len(writers)!=1 or writers[0][:3]!=[EVENT,'_init','$.body[4]']):
        raise T.Unsupported(POLICY,'only original CoreCombatLog factory/CoreEvent constructor type writer allowed')
    return factories,writers


def make_policy(program,contract):
    fn,condition,comparison,connect=nodes(program)
    ids=[i for i,r in enumerate(json.loads(F.RUNTIME.read_bytes())['items'].values())
         if r['script'].removeprefix('res://')==OWNER]
    if ids!=[498]:raise T.Unsupported(POLICY,'actual registry consumer must remain Water498')
    factories,writers=source_inventory(program)
    if 'event::type'in contract.get('attributes',{}):
        raise T.Unsupported(POLICY,'raw nullable Event.type must not acquire a generic scalar attribute')
    if 'CoreEvent.new'in contract.get('static_calls',{}):
        raise T.Unsupported(POLICY,'no public/default-null Event factory may enter the opaque producer domain')
    for section in ('entry_points','entries','helper_signatures','calls','literal_methods'):
        for key,value in contract.get(section,{}).items():
            if key.rsplit('::',1)[-1]==METHOD or isinstance(value,dict)and value.get('method')==METHOD:
                raise T.Unsupported(POLICY,'callback cannot become an ordinary/public entry:'+section)
    expected_getter={'args':[],'cpp':'h.rule_event_type({recv})','result':'i64','phase':'after_setup','emits_signals':[]}
    if contract.get('calls',{}).get('event::getType')!=expected_getter:
        raise T.Unsupported(POLICY,'existing strict Event scalar getter binding changed')
    callback=contract.get('callback_connect',{})
    if callback!=CALLBACK:
        raise T.Unsupported(POLICY,'original self-receiver callback transport required')
    used=contract.get('event_used_param',{})
    if (used.get('enabled')is not True or used.get('source')!=EVENT or used.get('method')!='getParam' or
        used.get('cpp')!='h.rule_event_used_param({recv})'):
        raise T.Unsupported(POLICY,'original used false getter contract required')
    schema_path=Path(__file__).resolve().parents[1]/'catalog'/'signals.py'
    schema=F.module('water_event_truth_signals',schema_path).load_schema()
    signal=schema['by_name']['character_mana_changed']
    if (signal.get('key')!=8 or signal.get('payload')!=['i64','event'] or
        {s['method']for s in signal['emit_sites']}!={'gainTemporary','changeCurrentLogShowLabel'} or
        any(s['source']!='gd_core/CoreBuff.gd'for s in signal['emit_sites'])):
        raise T.Unsupported(POLICY,'actual Int/Event Mana producer schema changed')
    decl=next(v for v in program.classes[EVENT].decl.vars if v.name=='type')
    if decl.type_ann is not None or decl.init is not None:
        raise T.Unsupported(POLICY,'raw Source Event.type must retain its nullable unannotated declaration')
    return {'enabled':True,'domain':DOMAIN,'owner':OWNER,'leaf_ids':ids,'method':METHOD,
        'source_universe_sha256':digest({s:F.sha(t.encode())for s,t in program.sources.items()}),
        'fixed_sources':dict(SOURCE_HASHES),'method_ast_sha256':digest(fn),
        'condition_ast_sha256':digest(condition),'comparison_ast_sha256':digest(comparison),
        'connection_ast_sha256':digest(connect),'type_field_ast_sha256':digest(decl),
        'event_factories':factories,'event_type_writers':writers,
        'signal':copy.deepcopy(signal),'signal_schema_identity':{k:schema[k]for k in
            ('runtime_raw_sha256','recipe_sha256','parser_effective_sha256','source_dll_sha256','cpp_sources')},
        'binding':copy.deepcopy(BINDING),'callback_connect':copy.deepcopy(callback),
        'event_used_param':copy.deepcopy(used),'event_getter':expected_getter,
        'producer_surfaces':{k:copy.deepcopy(contract.get(k,{}))for k in
            ('literal_signal_emits','literal_bus_connections','literal_callback_fanouts')},
        'primitive_files':[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in FILES],
        'runtime_functions':[{'path':p,'marker':m,'function_sha256':F.sha(cpp_function(p,m).encode())}for p,m in FUNCTIONS],
        'boundary':'Only whole nullable comparison. no_event is false;nonnull EventId is an opaque valid current-battle producer handle,not arbitrary integer input. Source Null/raw Float types are not converted to Int. Gain/loss/timeout emit only constructed Stack events;itemNull/setStacks/reset do not emit;old queue captures EventArgs/handle,EventStore deque survives nested creation until reset.'}


def _type_attr(node):
    return type(node).__name__=='AttrExpr'and node.attr=='type'


def candidate(node):
    return (type(node).__name__=='BinExpr'and node.op=='=='and
            (_type_attr(node.left)or _type_attr(node.right)))


def _typed_event_local_attr(lowerer,node):
    return (_type_attr(node)and type(node.recv).__name__=='IdentExpr'and
            lowerer.locals.get(node.recv.name)=='event')


def lower(lowerer,node,path):
    if _typed_event_local_attr(lowerer,node):
        # Whole comparison consumes only the receiver,never this raw property.
        # A foreign/escaped raw read must not fall through if a config happens
        # to inject an unsafe generic Event.type -> Int binding later.
        raise T.Unsupported(path,'raw nullable Event.type is outside the exact whole Water comparison')
    if not candidate(node):return None
    if (lowerer.owner!=OWNER and
        not any(_typed_event_local_attr(lowerer,side)for side in (node.left,node.right))):
        # Other owners may have unrelated .type properties. They remain the
        # responsibility of ordinary lowering;this policy owns only typed
        # EventId-local reads there. The actual Water owner still reaches the
        # complete owner/leaf/method/node/payload checks even with bad locals.
        return None
    # Identify before generic numeric comparison/attribute lowering. A missing
    # policy or a foreign raw-type comparison cannot borrow this exception.
    if lowerer.owner!=OWNER or lowerer.leaf!=OWNER or lowerer.current_method!=METHOD:
        raise T.Unsupported(path,'nullable Event.type comparison is sealed to actual Water498 callback')
    policy=lowerer.contract.get(POLICY,{})
    if policy.get('enabled')is not True or policy!=make_policy(lowerer.program,lowerer.contract):
        raise T.Unsupported(path,'complete Water Event comparison producer/Source proof missing or changed')
    _,_,actual,_=nodes(lowerer.program)
    if node is not actual or {'CoreConst','CoreEvent','self'}&set(lowerer.locals):
        raise T.Unsupported(path,'original unshadowed Water comparison node required')
    if lowerer.locals.get('amount')!='i64' or lowerer.locals.get('event')!='event':
        raise T.Unsupported(path,'actual Int amount/EventId callback payload required')
    session=lowerer.session
    record=session.callbacks.get((OWNER,OWNER,METHOD,('i64','event')))
    if (record is None or record.get('error') or record.get('provided')!=['i64','event'] or
        record.get('owner')!=OWNER or record.get('leaf')!=OWNER):
        raise T.Unsupported(path,'original registered callback closure required,not a public helper call')
    signal=session.signals()['by_name'].get('character_mana_changed')
    if signal!=policy['signal']:
        raise T.Unsupported(path,'Compiler actual Mana producer schema differs')
    value=lowerer.expr(node.left.recv,path+'.event')
    constant=lowerer.expr(node.right,path+'.mana')
    if (value.type!='event' or value.op!='local' or constant.type!='i64' or
        constant.op!='literal' or constant.data!=105):
        raise T.Unsupported(path,'original EventId parameter and Source Int Mana105 required')
    lowerer.require_phase(BINDING,path)
    session.host_calls.add(KEY)
    return T.Value('bool','call',[value],{'key':KEY,'receiver':False,'binding':BINDING})
