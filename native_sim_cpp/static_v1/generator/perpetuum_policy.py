"""Exact312 truth adapter and two EXISTING Source field transports; no leaf rewrite."""
import copy
import json
import frontend as F
import typed_pass as T

POLICY='perpetuum_consumers'
ITEM='gd_core_items/Exclusive/PerpetuumMobile.gd'
CORE='gd_core/CoreItem.gd'
DATA='gd_core/CoreItemData.gd'
CONST='gd_core/CoreConst.gd'
METHOD='isClassItem'
DICT=ITEM+'::usedStacks'
NUMBER=ITEM+'::staminaUsed'
UNIVERSE='6cccf196a7abb1192a751f88e3da657d329ba30873c404d558b3aa84dc13fe0c'
HASHES={ITEM:'5d2dca6baf9cc5ac061f600291520b13d36d98a2faf1dde0ae0a89e668639700',
 CORE:'c7bd691b0e9236455b3567ce7287765d85e00f66b9bdcb20787759ead8f2277e',
 DATA:'1e166d913af3ba6b58f5b33a40d8f85e66b0ead03f02c682b18fd91fb046c4c6',
 CONST:'a63c014e399b875d9b947477326d04badf69c570936b34918346aade2ec1d606'}
DECLS={ITEM:'bcf141f300062729933f180c298ea86fe424ae731102945df14a314e4f00bf75',
 CORE:'4707dc95d98f6a6a9045cfbcd87acc872f2d85ee57e11275af57dad9fb0f2b23',
 DATA:'6e766210e580b3543e1f7d5e9d7cd38256d729d4609ff20e5e745e5d753f9899',
 CONST:'dfd5ae7bfcccdd77cdc4de8013902d3aab81bc40608ca8d641ddd9a21cf77bc2'}
TRUTH={'args':['item'],'result':'bool','phase':'after_setup','emits_signals':[],
 'ready_effect':'readonly_no_dispatch','cpp':'h.rule_perpetuum_engineer_truth({arg0})'}
PRODUCERS={
 CORE+'::character':'6c2acf0fcc8f7696cf3e02119c7ff935a61a90fa7e0a6015cc5ffc7f114b92de',
 CORE+'::giveStacks':'26bbdb8c9cbaa4e238f51f0c7b9798ad82ad33334029f374ce5db9fd9c1eb5b8',
 CORE+'::giveStamina':'95e435ff5af0d768bc2a183c76c644840f88fd42b64e469e43497f5e7fef0a64',
 CORE+'::giveMaxStaminaTemporary':'1e5d582af6d0e4fe0098994507b638563b5da8d1a969f9c27f14e15b8560ba30',
 CORE+'::addSpeed':'a54384e6b443cef79c0c92bbbf30858373e522a394816602fbe9a6ac5eaaf1de',
 CORE+'::activate':'5ca50ffd0485fcb2941301269b1d03e71784f8f74850cf55c433eed970f80b0d',
 CORE+'::getNumAffectedItems':'2a584d52feaf38e621f6c1065ecdb4faedc60307ca0e74fb6df371aa78ba7d98',
 'event::getType':'e9d3a79cb1107645de21cb6d01e1ec92ed3b7f8f418221e69399e134c9008c4f',
 'item::isClassItem':'865f0a422219cbe10c5edfd709fd2c9622ef1a9ee90431ffbc1f4bf51eca6481'}
ATTRS={'item::descriptor':'e535e1499142899e39ea58b504fd80d9a9d4648b4028842b8ca960ffc2d36d55',
 'descriptor::classes':'2ae8bea195eb719b508c5f2b838070b33ddb770af0c1a79ab1b0c8275ae029bd'}
FILES=tuple('native_sim_cpp/'+p for p in (
 'static_v1/generator/perpetuum_atoms.inc','static_v1/generator/descriptor_atoms.inc',
 'static_v1/generator/descriptor_ref.hpp','static_v1/generator/class_item_atoms.inc',
 'static_v1/generator/host_methods.inc','static_v1/generator/temporary_stack_atoms.inc',
 'static_v1/generator/event_query_atoms.inc','static_v1/runtime/event_runtime.hpp',
 'static_v1/generator/water_event_truth_policy.py','static_v1/runtime/event_bus.hpp',
 'static_v1/runtime/startup_runtime.hpp','static_v1/runtime/replay_input.hpp',
 'static_v1/runtime/buff_runtime.hpp',
 'static_v1/generator/typed_dicts.hpp','static_v1/generator/dict_atoms.inc',
 'static_v1/runtime/core_runtime.hpp',
 'static_v1/runtime/numeric.hpp','static_v1/runtime/numeric_value.hpp',
 'static_v1/catalog/signal_schema.json','static_v1/catalog/catalog.hpp',
 'versions/1.1.10/engine_wrapper.cpp','versions/1.1.10/gd_rt.cpp',
 'versions/1.1.10/gen/shards/shard_00.cpp','versions/1.1.10/gen/shards/shard_02.cpp',
 'versions/1.1.10/gen/shards/shard_04.cpp','versions/1.1.10/gen/shards/shard_05.cpp',
 'versions/1.1.10/gen/shards/shard_11.cpp','versions/1.1.10/gen/shards/shard_12.cpp'))

def digest(value):
    return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def nodes(program):
    for owner,expected in HASHES.items():
        if (owner not in program.classes or program.classes[owner].source!=owner or
            F.sha(program.sources[owner].encode())!=expected or digest(program.classes[owner].decl)!=DECLS[owner]):
            raise T.Unsupported(POLICY,'complete actual Source differs:'+owner)
    if digest({k:F.sha(v.encode())for k,v in program.sources.items()})!=UNIVERSE:
        raise T.Unsupported(POLICY,'sealed Source universe/writers differ')
    for name,owner in [('PerpetuumMobile',ITEM),('CoreItem',CORE),('CoreItemData',DATA),
                       ('CoreConst',CONST),('Item','gd_core_items/Item.gd')]:
        if program.by_name.get(name)!=owner or program.by_tree[owner.split('/')[0]].get(name)!=owner:
            raise T.Unsupported(POLICY,'actual class identity differs:'+name)
    if program.lineage(ITEM)!=[ITEM,'gd_core_items/Item.gd',CORE]:
        raise T.Unsupported(POLICY,'actual312 MRO differs')
    declared=sorted(owner for owner,info in program.classes.items()
        if any(fn.name==METHOD for fn in info.decl.funcs))
    if declared!=sorted([CORE,DATA]):
        raise T.Unsupported(POLICY,'complete isClassItem override set differs')
    owner,fn=program.method(ITEM,'canAffect');call=fn.body[0].expr
    if (owner!=ITEM or len(fn.body)!=1 or len(fn.params)!=1 or fn.params[0].name!='item' or
        type(call).__name__!='CallExpr' or F.symbol_path(call.callee)!='item.isClassItem' or
        len(call.args)!=1 or F.symbol_path(call.args[0])!='CoreConst.Classes_Full.Engineer'):
        raise T.Unsupported(POLICY,'whole original Engineer truth expression required')
    return call

def field_manifests(program):
    nodes(program)
    result={}
    for name,family,methods in [('usedStacks','float_dict',{'onPrepare','onBuffChanged','doCooldownEffect'}),
                               ('staminaUsed',None,{'onPrepare','onStaminaUsed','doCooldownEffect'})]:
        decl=next(v for v in program.classes[ITEM].decl.vars if v.name==name)
        writers={}
        for fn in program.classes[ITEM].decl.funcs:
            writes=[]
            for node,_,_ in F.walk(fn.body):
                if type(node).__name__!='AssignStmt':continue
                target=node.target.recv if type(node.target).__name__=='IndexExpr' else node.target
                if F.symbol_path(target)in(name,'self.'+name):writes.append(digest(node))
            if writes:writers[ITEM+'::'+fn.name]={'method_ast_sha256':digest(fn),'writes':writes}
        if set(writers)!={ITEM+'::'+m for m in methods}:
            raise T.Unsupported(POLICY,'complete original field writer set required')
        proof={'effective_source_sha256':HASHES[ITEM],'field_ast_sha256':digest(decl),'writers':writers}
        if family:proof['family']=family
        result[ITEM+'::'+name]=proof
    return result

def producer_inventory(program):
    """Complete effective emit inventory,not just a payload schema assertion."""
    import water_event_truth_policy as W
    factories,type_writers=W.source_inventory(program)
    emits=[];direct=[]
    for owner,info in program.classes.items():
        for fn in info.decl.funcs:
            for node,path,_ in F.walk(fn.body):
                if type(node).__name__!='CallExpr':continue
                callee=node.callee
                name=callee.attr if type(callee).__name__=='AttrExpr' else getattr(callee,'name','')
                if name in ('emitEvent','emitSignal','emitAndLog','queueSignal'):
                    emits.append({'owner':owner,'method':fn.name,'path':path,'method_sha256':digest(fn),
                       'call':F.serialize(node)})
                if name=='onBuffChanged':direct.append([owner,fn.name,path,digest(node)])
    if direct:raise T.Unsupported(POLICY,'no Source direct callback calls may bypass registered Buff producers')
    methods=[('gd_core/CoreCharacter.gd','_init'),('gd_core/CoreBuff.gd','init'),
      ('gd_core/CoreBuff.gd','gainStacks'),('gd_core/CoreBuff.gd','gainTemporary'),
      ('gd_core/CoreBuff.gd','changeCurrentLogShowLabel'),('gd_core/CoreBuff.gd','onTimeout'),
      ('gd_core/CoreCombatLog.gd','createEvent'),('gd_core/CoreCombatLog.gd','createEvent_Stack'),
      ('gd_core/CoreCombatLog.gd','createEvent_StackTemporary'),('gd_core/CoreCombatLog.gd','createEvent_StackTimeout'),
      ('gd_core/CoreEvent.gd','_init'),('gd_core/CoreEvent.gd','getType'),('gd_core/CoreEvent.gd','getParam'),
      ('gd_core/CoreEventBus.gd','queueSignal'),('gd_core/CoreEventBus.gd','flushLoggingQueue'),
      ('gd_core/CoreEventBus.gd','emitSignal'),('gd_core/CoreEventBus.gd','emitEvent'),('gd_core/CoreEventBus.gd','emitAndLog')]
    return {'all_Source_emits':emits,'direct_callback_calls':direct,'Event_factories':factories,
      'Event_type_writers':type_writers,'producer_methods':{o+'::'+m:digest(program.method(o,m)[1])for o,m in methods}}

def make_policy(program,contract):
    call=nodes(program);proofs=field_manifests(program)
    # Entry aliases are resolved before normal Source lowering. Keep each
    # actual PP business/lifecycle entry on its real method,including inherited
    # prepare/combatStart/trigger wrappers,without banning ordinary signatures.
    for name,row in contract.get('entry_points',{}).items():
        if (isinstance(row,dict) and program.method(ITEM,name) is not None and
            row.get('method',name)!=name):
            raise T.Unsupported(POLICY,'actual312 entry cannot remap its Source method:'+name)
    for field in program.classes[ITEM].decl.vars:
        if ITEM+'::'+field.name in contract.get('fields',{}):
            raise T.Unsupported(POLICY,'all actual own fields remain canonical')
    declared={fn.name for fn in program.classes[ITEM].decl.funcs};owned={ITEM+'::'+n for n in declared}
    for section in ('calls','literal_methods','entries','entry_points','helper_signatures'):
        for key,rows in contract.get(section,{}).items():
            # Existing external virtual dispatch compiles the real target
            # entry;it is not a replacement leaf. No other same-name Host
            # implementation is admitted,and this row must remain exact.
            if section=='calls'and key=='item::doCooldownEffect'and digest(rows)=='245cf7f829d863863675f11a02359db2b6494ac57bd7c6e99ba24496569576b6':
                continue
            for row in rows if isinstance(rows,list)else[rows]:
                if key in owned or isinstance(row,dict)and(row.get('source_method')in owned or
                    row.get('owner')==ITEM and row.get('method',key.rsplit('::',1)[-1])in declared or
                    key in declared|{'item::'+m for m in declared} and
                    any(k in row for k in ('cpp','source_method','owner'))):
                    raise T.Unsupported(POLICY,'actual312 Source cannot be Host aliased')
    for key,expected in PRODUCERS.items():
        if digest(contract.get('calls',{}).get(key))!=expected:
            raise T.Unsupported(POLICY,'complete actual primitive binding differs:'+key)
    for key,expected in ATTRS.items():
        if digest(contract.get('attributes',{}).get(key))!=expected:
            raise T.Unsupported(POLICY,'live descriptor binding differs:'+key)
    if digest(contract.get('attribute_source_bindings',{}).get('descriptor::classes'))!='0f3876ab99d2504d2904dd6c5c66177f366e2e492ad0cd920e8608335ffe4051':
        raise T.Unsupported(POLICY,'actual descriptor Source scalar binding differs')
    if digest(contract.get('literal_callback_fanouts',{}).get(CORE+'::connectToCharacterBuffs'))!='1ca62cc39e2c777802697415e2094d2da23fdce67f05beb1f0f685a9acedacf8':
        raise T.Unsupported(POLICY,'complete original sevenBuff fanout required')
    if contract.get('entry_points',{}).get('canAffect')!={'args':['item'],
         'native_truth_projection':'numeric_or_null','result':'bool'}:
        raise T.Unsupported(POLICY,'original native-truth entry required')
    if any(contract.get(section,{}).get('enabled')is not True for section in
           ('typed_dicts','numeric_evolution','typed_arrays')):
        raise T.Unsupported(POLICY,'existing Dict/numeric/keys Array features must remain enabled')
    for section,expected in {'event_used_param':'8fe9c7d5944d903d057e4d8bd5a7c3690afac2e71d3728ff0ab992f06301e7a5',
         'callback_connect':'56b709d7919ddb6e28ae00b445fe9d8635f60d0124c6178aad6998a944ecd606'}.items():
        if digest(contract.get(section))!=expected:
            raise T.Unsupported(POLICY,'complete real callback/query contract differs:'+section)
    if contract.get('typed_dicts',{}).get('fields',{}).get(DICT)!=proofs[DICT] or \
       contract.get('numeric_evolution',{}).get('fields',{}).get(NUMBER)!=proofs[NUMBER]:
        raise T.Unsupported(POLICY,'exact312 existing-family field manifests required')
    T.dict_field_policy(program,contract,{ITEM});T.numeric_field_policy(program,contract,{ITEM})
    if contract['numeric_evolution'].get('same_cpp_host_joins')is not True:
        raise T.Unsupported(POLICY,'existing mixed-tag Float consumer joins required')
    runtime=json.loads(F.RUNTIME.read_bytes())['items']
    if [i for i,row in enumerate(runtime.values())if row['script'].removeprefix('res://')==ITEM]!=[312]:
        raise T.Unsupported(POLICY,'actual registry312 identity differs')
    schema=json.loads((F.ROOT/'native_sim_cpp/static_v1/catalog/signal_schema.json').read_bytes())
    signal=next(r for r in schema['signals']if r['name']=='character_used_stamina')
    if signal['payload']!=['f64']:raise T.Unsupported(POLICY,'actual Float stamina payload required')
    producers=producer_inventory(program)
    if digest(producers)!='76e73f347e939ccb92942828be4c7b138a35debe41751e822d8d5a5bdd62d230':
        raise T.Unsupported(POLICY,'fixed complete emit/factory/type/lifetime producer inventory differs')
    return {'enabled':True,'domain':'actual312_engineer6_truth_and_existing_float_dict_int_float_fields',
      'source_universe_sha256':UNIVERSE,'sources':copy.deepcopy(HASHES),'node_sha256':digest(call),
      'owned_methods':{fn.name:digest(fn)for fn in program.classes[ITEM].decl.funcs},
      'fields':proofs,'truth_binding':copy.deepcopy(TRUTH),'stamina_signal':signal,
      'producer_bindings':{k:copy.deepcopy(contract['calls'][k])for k in PRODUCERS},
      'descriptor_bindings':{k:copy.deepcopy(contract['attributes'][k])for k in ATTRS},
      'descriptor_source_bindings':{k:copy.deepcopy(contract.get('attribute_source_bindings',{}).get(k))for k in ATTRS},
      'callback_fanout':copy.deepcopy(contract.get('literal_callback_fanouts',{}).get(CORE+'::connectToCharacterBuffs')),
      'event_reader_domain':'Registered sevenBuff Bus callbacks only. CoreBuff.gainStacks/changeCurrentLogShowLabel create Stack/Temporary/Timeout Event before emit([event.getAmount(),event]);negative read path has a real stable Event,including LoggingNone/Delayed queue. No public negativeamount+no_event callback is opened:existing event_used_param remains strict on Null. amount>=0 preserves shortcircuit without query.',
      'producer_inventory':producers,
      'producer_reason':'All53 effective emit calls inventoried;only CoreBuff.gainTemporary/changeCurrentLogShowLabel emit a variable signalName outside Bus forwarding,zero sevenBuff literal emitters,zero direct onBuffChanged calls. CoreCharacter._init builds stackType100..110 from CoreConst.getStacks and derives matching character_<enumlower>_changed;CoreBuff.init assigns type/isBuff/signalName. Sevenbuff101..107 callbacks thus have originalInt type/amount. gainTemporary positiveamount and item truth constructStack/Temporary;changeCurrentLogShowLabel requireschange>0 and item truth then constructsStack/Timeout;itemNull/setStacks/reset do not emit. CoreCombatLog.createEvent always allocatesCoreEvent independent ofLoggingMode. Queue captures the same Event object/arguments;Runtime EventStore deque/opaque handles survive nestedcreation until nextbattle reset;Bus pending captures EventArgs byvalue and flushes stablehandles. CABI setup/replay beforeprepare has no external Event/callback input. This is not equivalence for arbitrary negativeamount+NullEvent.',
      'primitive_files':[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in FILES],
      'boundary':'Only original312 canAffect Native truth;legalNull false;EngineerInt6 only. All business leafs remain original Lowerer. Fresh peritemDict;repeatprepare sameheader,seventypedFloat0writes and duplicate connections;keys snapshot/live values/subtract before synchronous give/currentcharacter/defaultNull. Float0 ctor/Int0prepare/Floatcallback/Int0reset. No new family/coercion/loop/queue or generalized NullBool.'}

def validate(program,contract):
    if contract.get(POLICY,{}).get('enabled')is not True or contract[POLICY]!=make_policy(program,contract):
        raise T.Unsupported(POLICY,'complete312 policy missing or changed')

def component_cpp(program,contract):
    """Three real methods via normal Lowerer,not Session/whole312 admission.

    Private test fields supply exterior storage. No such fields are added to
    the fragment/Main. Character dispatch exterior remains a live fixture.
    """
    cfg=copy.deepcopy(contract)
    cfg.setdefault('fields',{}).update({NUMBER:{'type':'int_float','cpp':'h.spent'},
      DICT:{'type':'float_dict','cpp':'h.buckets'},ITEM+'::buffRefund':{'type':'f64','cpp':'h.buff_scale'},
      ITEM+'::staminaRefund':{'type':'f64','cpp':'h.stamina_scale'}})
    cfg.setdefault('entries',{})[ITEM+'::onStaminaUsed']={'args':['f64'],'result':'void'}
    cfg['entries'][ITEM+'::onBuffChanged']={'args':['i64','event'],'result':'void'}
    methods={name:T.Lowerer(program,ITEM,cfg).lower(name)for name in ('onStaminaUsed','onBuffChanged','doCooldownEffect')}
    return {'names':{k:v['cpp_name']for k,v in methods.items()},
            'pieces':{k:T.CppEmitter(cfg).method(v)for k,v in methods.items()},
            'cpp':'\n'.join(T.CppEmitter(cfg).method(ir)for ir in methods.values())}

def lower(lowerer,node,path):
    kind=type(node).__name__
    named=(kind=='SuperCallExpr'and node.method==METHOD or kind=='CallExpr'and
        (type(node.callee).__name__=='IdentExpr'and node.callee.name==METHOD or
         type(node.callee).__name__=='AttrExpr'and node.callee.attr==METHOD))
    if not named:return None
    # Existing omitted/literalNull consumers belong to the old family. All
    # nonnull argument shapes remain closed outside this actual Source node.
    ordinary=not node.args or len(node.args)==1 and type(node.args[0]).__name__=='LitExpr'and node.args[0].kind=='null'
    if ordinary and lowerer.owner!=ITEM:return None
    if (lowerer.owner!=ITEM or lowerer.leaf!=ITEM or lowerer.current_method!='canAffect' or
        not getattr(lowerer,'native_truth_entry',False) or kind!='CallExpr'):
        raise T.Unsupported(path,'nonnull class argument only at original312 Native truth')
    own={v.name for v in lowerer.program.classes[ITEM].decl.vars}
    if (own|{'self','ctx','CoreConst',METHOD})&set(lowerer.locals):
        raise T.Unsupported(path,'actual312 state or constant receiver shadowed')
    if not getattr(lowerer.session,'_perpetuum_authenticated',False):
        validate(lowerer.program,lowerer.contract);lowerer.session._perpetuum_authenticated=True
    if nodes(lowerer.program)is not node or lowerer.locals.get('item')!='item':
        raise T.Unsupported(path,'original actual Item parameter/node required')
    value=lowerer.expr(node.callee.recv,path+'.item')
    if value.type!='item' or value.op!='local' or value.data!='item':
        raise T.Unsupported(path,'actual nullable Item transport required')
    lowerer.require_phase(TRUTH,path);lowerer.session.host_calls.add('projection::perpetuum_engineer_truth')
    return T.Value('bool','call',[value],{'key':'projection::perpetuum_engineer_truth','receiver':False,'binding':TRUTH})

def make_fragment(program,main):
    cfg=copy.deepcopy(main);proofs=field_manifests(program)
    cfg['typed_dicts']['fields'][DICT]=proofs[DICT]
    cfg['numeric_evolution']['fields'][NUMBER]=proofs[NUMBER]
    refs=[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in FILES]
    def source(owner,method):
        actual,fn=program.method(owner,method)
        return {'source':actual,'method':method,'effective_source_sha256':F.sha(program.sources[actual].encode()),
            'method_ast_sha256':digest(fn),'frozen_cpp':copy.deepcopy(refs)}
    deps={o+'::'+n:source(o,n)for o,n in [(CORE,METHOD),(DATA,METHOD),(DATA,'isAvailableFor'),
        (CORE,'connectToCharacterBuffs'),('gd_core/CoreEventBus.gd','connectEvent'),
        ('gd_core/CoreEventBus.gd','emitEvent'),('gd_core/CoreEventBus.gd','emitAndLog'),
        ('gd_core/CoreEventBus.gd','flushLoggingQueue'),('gd_core/CoreEventBus.gd','queueSignal'),
        ('gd_core/CoreBuff.gd','init'),('gd_core/CoreBuff.gd','gainStacks'),('gd_core/CoreBuff.gd','gainTemporary'),
        ('gd_core/CoreBuff.gd','changeCurrentLogShowLabel'),('gd_core/CoreBuff.gd','onTimeout'),
        ('gd_core/CoreCombatLog.gd','createEvent_Stack'),('gd_core/CoreCombatLog.gd','createEvent_StackTimeout'),
        ('gd_core/CoreCombatLog.gd','createEvent_StackTemporary'),('gd_core/CoreCombatLog.gd','createEvent'),
        ('gd_core/CoreEvent.gd','_init'),('gd_core/CoreEvent.gd','getType'),('gd_core/CoreEvent.gd','getParam'),
        ('gd_core/CoreCharacter.gd','_init'),
        ('gd_core/CoreCharacter.gd','useStamina'),('gd_core/CoreCharacter.gd','gainStamina')]}
    return {'schema_version':1,'fragment_only':True,'native_passed':False,
      'typed_dicts':{'fields':{DICT:proofs[DICT]}},'numeric_evolution':{'fields':{NUMBER:proofs[NUMBER]}},
      'dependency_source_bindings':deps,POLICY:make_policy(program,cfg),
      'component_source_probe':{'source_sha256':F.sha(component_cpp(program,cfg)['cpp'].encode()),
         'methods':['onStaminaUsed','onBuffChanged','doCooldownEffect'],
         'scope':'normal Lowerer actual methods;fixture field/actor exterior,not Session virtual table,ready registration or whole312'},
      'integration':{'prehook':'perpetuum_policy.lower before generic bound-call path;must run even policy off/missing',
        'Host':'include perpetuum_atoms.inc after descriptor helpers','merge':'UNION only fields into existing typed_dicts/numeric_evolution;keep old policies/domains/fields. Merge dependencies into source_bindings.',
        'no_new_entries':'No item::isClassItem(i64),no synthetic leaf/callback binding. Root genuine target312 after hook integration;author does not claim whole312.',
        'runtime_work':'one private Int mask predicate;existing orderedFloatDict and two-tag numeric transports;retain all arithmetic/dispatch/listener/label/RNG.'}}
