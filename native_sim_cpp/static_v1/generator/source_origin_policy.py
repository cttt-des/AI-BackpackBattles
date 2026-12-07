"""Exact Source-copy consumers and PuzzlebagT's separate Event-origin consumer."""
import json
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

SECTION='source_origin_consumers'
MECHA='gd_core_items/Exclusive/MechaBat.gd'
PIERCING='gd_core_items/PiercingArrow.gd'
PUZZLE='gd_core_items/Exclusive/PuzzlebagT.gd'
PUZZLE_SECTION='puzzlebag_event_origin'
EVENT='gd_core/CoreEvent.gd'
BAG='gd_core_items/Bag.gd'
PUZZLE_FIELD=PUZZLE+'::affectedInside'
PUZZLE_CARRY=PUZZLE+'::usedStacks'
PUZZLE_BINDINGS={
    'views':('origin',),
    'attributes':('event::origin',),
    'attribute_source_bindings':('event::origin',),
    'calls':(BAG+'::getAffectedItemsInside',BAG+'::prepare','item::usesBuffs'),
    'literal_callback_fanouts':('gd_core/CoreItem.gd::connectToCharacterBuffs',),
    'event_used_param':None,
}
PUZZLE_METHODS={
    PUZZLE:('onPrepare','onBuffChanged','canApplyEffect','getBagEffect','_readyInit'),
    BAG:('getAffectedItemsInside','getItemsInside','prepare'),
    EVENT:('_init','getParam','getType'),
    'gd_core/CoreCombatLog.gd':('createEvent','createEvent_Stack'),
    'gd_core/CoreBuff.gd':('changeCurrentLogShowLabel','loseStacks'),
    'gd_core/CoreItem.gd':('connectToCharacterBuffs',),
}
PUZZLE_FILES=(
    'native_sim_cpp/static_v1/generator/source_origin_policy.py',
    'native_sim_cpp/static_v1/generator/source_origin_atoms.inc',
    'native_sim_cpp/static_v1/generator/origin_atoms.inc',
    'native_sim_cpp/static_v1/generator/origin_ref.hpp',
    'native_sim_cpp/static_v1/generator/typed_arrays.hpp',
    'native_sim_cpp/static_v1/generator/typed_dicts.hpp',
    'native_sim_cpp/static_v1/generator/dict_atoms.inc',
    'native_sim_cpp/static_v1/generator/character_buff_fanout_atoms.inc',
    'native_sim_cpp/static_v1/generator/event_query_atoms.inc',
    'native_sim_cpp/static_v1/generator/item_trait_atoms.inc',
    'native_sim_cpp/static_v1/runtime/event_runtime.hpp',
    'native_sim_cpp/static_v1/runtime/event_bus.hpp',
    'native_sim_cpp/static_v1/runtime/buff_runtime.hpp',
    'native_sim_cpp/static_v1/runtime/item_array_cache.hpp',
    'native_sim_cpp/versions/1.1.10/gen/shards/shard_05.cpp',
    'native_sim_cpp/versions/1.1.10/gen/shards/shard_06.cpp',
    'native_sim_cpp/versions/1.1.10/gen/shards/shard_08.cpp',
    'native_sim_cpp/versions/1.1.10/gen/shards/shard_11.cpp',
    'native_sim_cpp/versions/1.1.10/gd_rt.cpp',
)
PUZZLE_FUNCTIONS=(
    ('native_sim_cpp/static_v1/runtime/core_runtime.hpp',
     '    EventId create_event(int type, events::Origin origin, EventId parent = no_event, int target = -999) {'),
    ('native_sim_cpp/static_v1/runtime/core_runtime.hpp',
     '    EventId create_stack_event(const buffs::StackEvent& value) {'),
    ('native_sim_cpp/static_v1/runtime/core_runtime.hpp',
     '    void emit_stack_changed(std::uint8_t side, int type, std::int64_t delta, EventId id) {'),
    ('native_sim_cpp/static_v1/generator/host_methods.inc','void rule_bag_prepare(EntityId self) {'),
    ('native_sim_cpp/static_v1/generator/host_methods.inc','arrays::ItemArray rule_affected_inside(EntityId self) {'),
    ('native_sim_cpp/static_v1/generator/host_methods.inc',
     'arrays::Result<arrays::ItemArray> rule_bag_fresh_affected_inside(EntityId self,bool placed) {'),
)


def digest(value):
    return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':')).encode())


def _puzzle_shape(program):
    if (program.lineage(PUZZLE)!=[PUZZLE,BAG,'gd_core_items/Item.gd','gd_core/CoreItem.gd'] or
            program.by_name.get('CoreEvent')!=EVENT or
            [key for key in program.classes if EVENT in program.lineage(key)]!=[EVENT]):
        raise T.Unsupported(PUZZLE_SECTION,'exact Puzzlebag/Event identities and MRO required')
    fields=program.fields(PUZZLE)
    for name,annotation in (('affectedInside','Array'),('usedStacks','Dictionary'),('refund',None)):
        own=[v for v in program.classes[PUZZLE].decl.vars if v.name==name]
        if (len(own)!=1 or own[0].is_const or own[0].init is not None or
                own[0].type_ann!=annotation or fields[name][0]!=PUZZLE):
            raise T.Unsupported(PUZZLE_SECTION,'actual owned state declaration changed:'+name)
    fn=program.method(PUZZLE,'onBuffChanged')
    if fn is None or fn[0]!=PUZZLE or [(p.name,p.type_ann,p.default) for p in fn[1].params]!=[
            ('amount',None,None),('event',None,None)]:
        raise T.Unsupported(PUZZLE_SECTION,'actual two-argument Buff callback required')
    candidates=[n for n,_,_ in F.walk(fn[1].body) if type(n).__name__=='BinExpr' and n.op=='in' and
        F.symbol_path(n.left)=='event.origin' and F.symbol_path(n.right)=='affectedInside']
    if len(candidates)!=1:
        raise T.Unsupported(PUZZLE_SECTION,'one exact event.origin membership required')
    # No local/parameter may replace the saved Array or callback Event. The
    # complete method hash also binds the original preceding and-guards and
    # every following carry/refund/parent/activation statement.
    if any(type(n).__name__=='VarStmt' and n.name in ('affectedInside','event')
           for n,_,_ in F.walk(fn[1].body)):
        raise T.Unsupported(PUZZLE_SECTION,'saved Array/Event was locally shadowed')
    prepare=program.method(PUZZLE,'onPrepare')
    stmt=prepare[1].body[0] if prepare and prepare[0]==PUZZLE and prepare[1].body else None
    if (type(stmt).__name__!='AssignStmt' or stmt.op!='=' or F.symbol_path(stmt.target)!='affectedInside' or
            type(stmt.val).__name__!='CallExpr' or F.symbol_path(stmt.val.callee)!='getAffectedItemsInside' or stmt.val.args):
        raise T.Unsupported(PUZZLE_SECTION,'saved Array must come from the original canonical Bag getter')
    guarded=prepare[1].body[1] if len(prepare[1].body)==2 else None
    branch=guarded.branches[0] if type(guarded).__name__=='IfStmt' and len(guarded.branches)==1 and not guarded.else_body else None
    condition,body=branch if branch else (None,[])
    connect=body[0].expr if len(body)==2 and type(body[0]).__name__=='ExprStmt' else None
    loop=body[1] if len(body)==2 else None
    zero=loop.body[0] if type(loop).__name__=='ForStmt' and len(loop.body)==1 else None
    if (type(condition).__name__!='UnaryExpr' or condition.op!='not' or
            type(condition.expr).__name__!='CallExpr' or F.symbol_path(condition.expr.callee)!='affectedInside.empty' or
            condition.expr.args or type(connect).__name__!='CallExpr' or
            F.symbol_path(connect.callee)!='connectToCharacterBuffs' or len(connect.args)!=1 or
            type(connect.args[0]).__name__!='LitExpr' or connect.args[0].kind!='str' or connect.args[0].val!='onBuffChanged' or
            type(loop).__name__!='ForStmt' or loop.var!='buff' or type(loop.seq).__name__!='CallExpr' or
            F.symbol_path(loop.seq.callee)!='CoreConst.getBuffs' or loop.seq.args or
            type(zero).__name__!='AssignStmt' or zero.op!='=' or type(zero.target).__name__!='IndexExpr' or
            F.symbol_path(zero.target.recv)!='usedStacks' or F.symbol_path(zero.target.key)!='buff' or
            type(zero.val).__name__!='LitExpr' or zero.val.kind!='float' or zero.val.val!=0.0):
        raise T.Unsupported(PUZZLE_SECTION,'actual nonempty guard,seven Buff registration and Float0 carry initialization required')
    writes=[];origin_writes=[]
    for owner,ci in program.classes.items():
        for method in ci.decl.funcs:
            for n,path,_ in F.walk(method.body):
                if type(n).__name__=='AssignStmt':
                    spelling=F.symbol_path(n.target)
                    if (type(n.target).__name__=='IndexExpr' and type(n.target.key).__name__=='LitExpr' and
                            n.target.key.kind=='str' and n.target.key.val=='origin'):
                        raise T.Unsupported(PUZZLE_SECTION,'indexed Origin mutation is not certified')
                    if spelling=='origin' or type(n.target).__name__=='AttrExpr' and n.target.attr=='origin':
                        origin_writes.append([owner,method.name,path,spelling,digest(n)])
                    if ((owner==PUZZLE and spelling=='affectedInside') or
                            type(n.target).__name__=='AttrExpr' and n.target.attr=='affectedInside'):
                        if owner!=PUZZLE or method.name!='onPrepare' or n is not stmt:
                            raise T.Unsupported(PUZZLE_SECTION,'saved Array acquired another writer/alias')
                        writes.append([owner,method.name,path,digest(n)])
                if (type(n).__name__=='CallExpr' and type(n.callee).__name__=='AttrExpr' and
                        n.callee.attr in ('set','set_deferred')):
                    # There is no such reflective setter in the actual Source
                    # universe. Do not guess an unknown key cannot name origin.
                    raise T.Unsupported(PUZZLE_SECTION,'Event origin could escape through a reflective setter')
    expected={(EVENT,'_init','$[3]','origin'),
              ('gd_core/CoreDamageSource.gd','fromDamageSource','$[6]','origin'),
              ('gd_core/CoreDamageSource.gd','init','$[0]','origin'),
              ('gd_core/CoreDamageSource.gd','updateEffect','$[0]','origin')}
    if len(writes)!=1 or {tuple(x[:4]) for x in origin_writes}!=expected or len(origin_writes)!=4:
        raise T.Unsupported(PUZZLE_SECTION,'complete Event/Source origin writer inventory changed')
    event_fields=[v for v in program.classes[EVENT].decl.vars if v.name=='origin']
    if (len(event_fields)!=1 or event_fields[0].is_const or event_fields[0].type_ann is not None or
            event_fields[0].init is not None):
        raise T.Unsupported(PUZZLE_SECTION,'actual Event.origin field declaration changed')
    init=program.method(EVENT,'_init')[1]
    if (F.symbol_path(init.body[3].target)!='origin' or F.symbol_path(init.body[3].val)!='_origin' or
            init.body[3].op!='='):
        raise T.Unsupported(PUZZLE_SECTION,'Event factory must copy its supplied Origin identity')
    return candidates[0],writes,origin_writes


def puzzlebag_dict_field_policy(program):
    """One additional field in the EXISTING I64->F64 family,not a new container."""
    decl=next(v for v in program.classes[PUZZLE].decl.vars if v.name=='usedStacks')
    if decl.type_ann!='Dictionary' or decl.init is not None or decl.is_const:
        raise T.Unsupported(PUZZLE_SECTION,'carry needs its actual annotated empty Dictionary')
    writers={}
    # Match the existing typed_pass.dict_field_policy writer inventory exactly.
    for owner,info in program.classes.items():
        fields=program.fields(owner)
        if 'usedStacks' not in fields or fields['usedStacks'][0]!=PUZZLE:continue
        for fn in info.decl.funcs:
            matches=[]
            shadows={arg.name for arg in fn.params}|{n.name for n,_,_ in F.walk(fn.body) if type(n).__name__=='VarStmt'}
            for node,_,_ in F.walk(fn.body):
                if type(node).__name__!='AssignStmt':continue
                target=node.target.recv if type(node.target).__name__=='IndexExpr' else node.target
                name=target.name if type(target).__name__=='IdentExpr' else (
                    target.attr if type(target).__name__=='AttrExpr' and F.symbol_path(target.recv)=='self' else None)
                if name=='usedStacks' and not(type(target).__name__=='IdentExpr' and name in shadows):
                    matches.append(digest(node))
            if matches:writers[owner+'::'+fn.name]={'method_ast_sha256':digest(fn),'writes':matches}
    if set(writers)!={PUZZLE+'::onPrepare',PUZZLE+'::onBuffChanged'} or sorted(len(v['writes']) for v in writers.values())!=[1,2]:
        raise T.Unsupported(PUZZLE_SECTION,'carry must retain its exact prepare/Float-RMW writer inventory')
    return {'family':'float_dict','effective_source_sha256':F.sha(program.sources[PUZZLE].encode()),
            'field_ast_sha256':digest(decl),'writers':writers}


def _puzzle_bindings(program,contract):
    if contract.get('views',{}).get('origin')!={'cpp':'static_v1::OriginRef'}:
        raise T.Unsupported(PUZZLE_SECTION,'existing tagged Origin representation required')
    # This private carry is owned by the generated declaring-state layout.
    # Hashing an override into a freshly made proof cannot certify its storage.
    if PUZZLE_CARRY in contract.get('fields',{}):
        raise T.Unsupported(PUZZLE_SECTION,'Puzzlebag carry field binding must use canonical generated declaring-state storage;explicit overrides are not admitted')
    typed=contract.get('typed_dicts',{})
    if (not T.dicts_enabled(contract) or typed.get('domain')!='source_item_item_and_i64_f64' or
            typed.get('fields',{}).get(PUZZLE_CARRY)!=puzzlebag_dict_field_policy(program)):
        raise T.Unsupported(PUZZLE_SECTION,'existing FloatDict field needs its exact additional Source/writer policy')
    attr=contract.get('attributes',{}).get('event::origin')
    if attr!={'cpp':'h.rule_event_origin({recv})','emits_signals':[],'phase':'after_setup',
              'readonly':True,'ready_effect':'readonly_no_dispatch','type':'origin'}:
        raise T.Unsupported(PUZZLE_SECTION,'exact readonly Event-origin getter binding required')
    proof=contract.get('attribute_source_bindings',{}).get('event::origin',{})
    decl=next(v for v in program.classes[EVENT].decl.vars if v.name=='origin')
    if (proof.get('source')!=EVENT or proof.get('field')!='origin' or
            proof.get('effective_source_sha256')!=F.sha(program.sources[EVENT].encode()) or
            proof.get('field_ast_sha256')!=digest(decl)):
        raise T.Unsupported(PUZZLE_SECTION,'Event getter needs its actual source-field proof')
    for key,cpp,dispatches in ((BAG+'::getAffectedItemsInside','h.rule_affected_inside({self})',['canApplyEffect']),
                               (BAG+'::prepare','h.rule_bag_prepare({self})',['canApplyEffect','onPrepare'])):
        row=contract.get('calls',{}).get(key,{})
        if row.get('args')!=[] or row.get('cpp')!=cpp or row.get('dispatches')!=dispatches or \
                row.get('result')!=('item_array' if key.endswith('getAffectedItemsInside') else 'void'):
            raise T.Unsupported(PUZZLE_SECTION,'canonical Bag getter/prepare binding changed')
    fan=contract.get('literal_callback_fanouts',{}).get('gd_core/CoreItem.gd::connectToCharacterBuffs',{})
    if (fan.get('ordered_types')!=list(range(101,108)) or fan.get('payload')!=['i64','event'] or
            fan.get('getter_entry')!='character' or fan.get('source_method')!='gd_core/CoreItem.gd::connectToCharacterBuffs'):
        raise T.Unsupported(PUZZLE_SECTION,'only the actual seven Buff Event callback producers are certified')
    used=contract.get('event_used_param',{})
    getter=program.method(EVENT,'getParam')
    if (used.get('enabled') is not True or used.get('source')!=EVENT or used.get('method')!='getParam' or
            used.get('cpp')!='h.rule_event_used_param({recv})' or getter is None or
            used.get('effective_source_sha256')!=F.sha(program.sources[EVENT].encode()) or
            used.get('method_ast_sha256')!=digest(getter[1])):
        raise T.Unsupported(PUZZLE_SECTION,'actual used/Boolfalse short-circuit getter required')
    for key,row in contract.get('attributes',{}).items():
        src=contract.get('attribute_source_bindings',{}).get(key,{})
        if (key=='event::origin' or src.get('source')==EVENT and src.get('field')=='origin') and row.get('write'):
            raise T.Unsupported(PUZZLE_SECTION,'Event origin cannot gain a writable property surface')
    for section in ('calls','static_calls','literal_calls','literal_methods'):
        if any(key.startswith('event::') and key.rsplit('::',1)[-1] in ('set','set_deferred','setOrigin')
               for key in contract.get(section,{})):
            raise T.Unsupported(PUZZLE_SECTION,'reflective Event origin mutation is not admitted')
    result={}
    result['typed_dicts_carry']={'domain':typed['domain'],'field':digest(typed['fields'][PUZZLE_CARRY]),
                                'float_key_coherence':digest(typed.get('float_key_coherence'))}
    for table,keys in PUZZLE_BINDINGS.items():
        if keys is None:
            row=contract.get(table)
            if not row:raise T.Unsupported(PUZZLE_SECTION,'mandatory producer binding missing:'+table)
            result[table]=digest(row)
        else:
            rows=contract.get(table,{})
            if any(key not in rows for key in keys):
                raise T.Unsupported(PUZZLE_SECTION,'mandatory producer/cache binding missing:'+table)
            result[table]={key:digest(rows[key]) for key in keys}
    return result


def make_puzzlebag_policy(program,contract):
    node,writes,origin_writes=_puzzle_shape(program)
    bindings=_puzzle_bindings(program,contract)
    registered=[index for index,row in enumerate(json.loads(F.RUNTIME.read_bytes())['items'].values())
                if row['script'].removeprefix('res://')==PUZZLE]
    if registered!=[348]:
        raise T.Unsupported(PUZZLE_SECTION,'actual PuzzlebagT registration changed')
    methods={}
    for owner,names in PUZZLE_METHODS.items():
        for name in names:
            found=program.method(owner,name)
            if found is None or found[0]!=owner:
                raise T.Unsupported(PUZZLE_SECTION,'actual Source producer/cache method missing:'+owner+'::'+name)
            methods[owner+'::'+name]={'source_sha256':F.sha(program.sources[program.classes[owner].source].encode()),
                                     'method_ast_sha256':digest(found[1])}
    fields={}
    for owner,names in ((PUZZLE,('affectedInside','usedStacks','refund')),
                        (BAG,('cachedInsideItems','cachedAffectedInsideItems')),(EVENT,('origin',))):
        for name in names:
            decl=next(v for v in program.classes[owner].decl.vars if v.name==name)
            fields[owner+'::'+name]=digest(decl)
    return {'enabled':True,'domain':'exact_puzzlebag_t_event_origin_saved_item_array',
        'owner':PUZZLE,'method':'onBuffChanged','expression_ast_sha256':digest(node),
        'source_universe_sha256':digest({k:F.sha(v.encode()) for k,v in program.sources.items()}),
        'recipe_sha256':program.identities.get('recipe_sha256'),
        'runtime_sha256':F.sha(F.RUNTIME.read_bytes()),'registered_kinds':registered,
        'methods':methods,'fields':fields,'saved_array_writers':writes,'origin_writers':origin_writes,
        'contract_bindings':bindings,
        'runtime_functions':[{'path':path,'marker':marker,'sha256':F.sha(cpp_function(path,marker).encode())}
                             for path,marker in PUZZLE_FUNCTIONS],
        'primitive_files':[{'path':path,'sha256':F.sha((F.ROOT/path).read_bytes())} for path in PUZZLE_FILES],
        'origin_domains':['Item identity (including Gem object)','Character0','Character1','Null','enum/stack tag'],
        'producer_scope':'Only the unchanged seven actual Buff-change Event producers and their Int/Event callback payload are admitted;comparison tag cases do not open arbitrary Event factories,external callback injection,Origin casts or methods.',
        'actor_lifecycle_boundary':'Membership reads the actual saved field and opens no new actor/producer API. Whole-actor acceptance still needs the shared Bag initialEmpty versus publishedNull/unplaced path and nullable assembly-observer fixes. Body closure or absence of corpus gem instances does not certify that shape. Gem-origin events retain their own identity,not their host.',
        'proof':'Event factory stores a by-value Origin,not a link to mutable DamageSource.origin. Event IDs/store survive nested creation;Origin getter copies the current value. Saved Bag Array and FloatDict carry use the actual generated declaring-state fields;explicit carry overrides cannot be certified by remaking this policy. The Array is the saved header,not a fresh query. Equality is identity/tag equality with no callbacks;no item cast or new producer is opened.'}


def validate_puzzlebag(program,contract):
    expected=make_puzzlebag_policy(program,contract)
    if contract.get(PUZZLE_SECTION)!=expected:
        raise T.Unsupported(PUZZLE_SECTION,'complete Puzzlebag Event/field/producer proof differs')
    return expected


def _puzzle_membership(lowerer,node,left,right,path):
    actual,_,_=_puzzle_shape(lowerer.program)
    if (lowerer.owner!=PUZZLE or getattr(lowerer,'leaf',None)!=PUZZLE or
            getattr(lowerer,'current_method',None)!='onBuffChanged' or node is not actual or
            lowerer.locals.get('event')!='event' or lowerer.locals.get('amount')!='i64' or
            'affectedInside' in lowerer.locals or
            lowerer.fields.get('affectedInside',(None,))[0]!=PUZZLE):
        raise T.Unsupported(path,'Puzzlebag membership needs its actual unshadowed callback node/field')
    validate_puzzlebag(lowerer.program,lowerer.contract)
    if (left.type!='origin' or left.op!='call' or left.data.get('key')!='event::origin' or
            len(left.children)!=1 or left.children[0].type!='event' or left.children[0].op!='local' or
            left.children[0].data!=lowerer.local_cpp_names.get('event','event') or
            right.type!='item_array' or right.op!='field' or right.data!=PUZZLE_FIELD or
            not T.arrays_enabled(lowerer.contract)):
        raise T.Unsupported(path,'Puzzlebag retains exact Event-origin and saved ItemArray producers')
    session=getattr(lowerer,'session',None)
    if session is None or not session.automatic_scalar_state:
        raise T.Unsupported(path,'Puzzlebag saved field requires canonical generated declaring-state storage')
    canonical=session.scalar_binding(PUZZLE,PUZZLE_FIELD)
    if lowerer.used_fields.get(PUZZLE_FIELD)!=canonical or canonical.get('type')!='item_array':
        raise T.Unsupported(path,'Puzzlebag saved Array field binding differs from its Source layout')
    if ('usedStacks' in lowerer.locals or lowerer.fields.get('usedStacks',(None,))[0]!=PUZZLE):
        raise T.Unsupported(path,'Puzzlebag carry field binding needs its actual unshadowed declaration')
    carry=lowerer.field('usedStacks',path+'.carry')
    canonical_carry=session.scalar_binding(PUZZLE,PUZZLE_CARRY)
    if (carry.op!='field' or carry.data!=PUZZLE_CARRY or
            lowerer.used_fields.get(PUZZLE_CARRY)!=canonical_carry or
            canonical_carry.get('type')!='float_dict' or canonical_carry.get('storage')!='rule'):
        raise T.Unsupported(path,'Puzzlebag carry field binding differs from its Source layout')
    binding={'args':['origin'],'result':'bool','cpp':'h.rule_source_origin_in_items({recv}, {arg0})',
             'phase':'after_setup','ready_effect':'readonly_no_dispatch','emits_signals':[]}
    lowerer.require_phase(binding,path)
    return T.Value('bool','call',[right,left],{'key':'item_array::source_origin_in','receiver':True,
        'binding':binding,'args_before_receiver':True,
        'operand_order_proof':'exact_event_origin_value_and_canonical_saved_bag_header'})


def authorize(lowerer,node,operation,path):
    policy=lowerer.contract.get(SECTION,{})
    row=policy.get('consumers',{}).get(operation,{})
    required_bindings={'attributes':{'damage_source::origin','damage_result::damageSource'},
                       'calls':{'gd_core/CoreItem.gd::getAffectedItems'}}
    required_functions={
        ('native_sim_cpp/static_v1/runtime/damage_runtime.hpp','template<class Host> DamageId take_damage(Host& h,std::uint8_t defender,const Source& incoming,EventId parent) {'),
        ('native_sim_cpp/static_v1/runtime/core_runtime.hpp','    void emit_damage(EntityId emitter, damage::Signal signal, int id) {')}
    required_primitives={'native_sim_cpp/static_v1/generator/damage_source_atoms.inc',
                         'native_sim_cpp/static_v1/generator/source_origin_atoms.inc',
                         'native_sim_cpp/static_v1/generator/origin_ref.hpp'}
    supplied=policy.get('contract_bindings',{})
    if ({key:set(value) for key,value in supplied.items()}!=required_bindings or
            {(ref.get('path'),ref.get('marker')) for ref in policy.get('runtime_functions',[])}!=required_functions or
            {ref.get('path') for ref in policy.get('primitive_files',[])}!=required_primitives):
        raise T.Unsupported(path,'Source origin consumer proof inventory changed')
    if (policy.get('enabled') is not True or policy.get('domain')!='exact_source_origin_consumers' or
            lowerer.owner!=row.get('owner') or lowerer.leaf!=row.get('owner') or
            lowerer.current_method!=row.get('method') or
            F.sha(lowerer.program.sources[lowerer.owner].encode())!=row.get('source_sha256') or
            digest(node)!=row.get('expression_ast_sha256') or
            digest(lowerer.program.identities.get('sources'))!=policy.get('source_universe_sha256')):
        raise T.Unsupported(path,'Source origin consumer needs its exact caller and Source proof')
    for table,bindings in policy.get('contract_bindings',{}).items():
        for key,expected in bindings.items():
            if digest(lowerer.contract.get(table,{}).get(key))!=expected:
                raise T.Unsupported(path,'Source origin consumer binding changed:'+key)
    for ref in policy['runtime_functions']:
        if F.sha(cpp_function(ref['path'],ref['marker']).encode())!=ref['sha256']:
            raise T.Unsupported(path,'Source origin signal/handle producer changed')
    for ref in policy['primitive_files']:
        if F.sha((F.ROOT/ref['path']).read_bytes())!=ref['sha256']:
            raise T.Unsupported(path,'Source origin primitive changed')


def membership(lowerer,node,left,right,path):
    if lowerer.owner==PUZZLE:
        return _puzzle_membership(lowerer,node,left,right,path)
    authorize(lowerer,node,'mecha_membership',path)
    if left.type!='origin' or right.type!='item_array' or not T.arrays_enabled(lowerer.contract):
        raise T.Unsupported(path,'Source membership retains exact Origin and ItemArray families')
    # This exact Source copy's origin is immutable throughout the RHS query;
    # capture its value first,then inspect the live resulting Array once.
    binding={'args':['origin'],'result':'bool','cpp':'h.rule_source_origin_in_items({recv}, {arg0})',
        'phase':'after_setup','ready_effect':'readonly_no_dispatch','emits_signals':[]}
    lowerer.require_phase(binding,path)
    return T.Value('bool','call',[right,left],{'key':'item_array::source_origin_in','receiver':True,
        'binding':binding,'args_before_receiver':True,'operand_order_proof':'exact_immutable_result_source_origin'})


def remove_block(lowerer,node,receiver,args,path):
    authorize(lowerer,node,'piercing_remove_block',path)
    if receiver.type!='origin' or len(args)!=1:
        raise T.Unsupported(path,'Item-signal Source origin removeBlock requires its original one argument')
    amount=lowerer.expr(args[0],path+'.args[0]')
    if amount.type!='i64':raise T.Unsupported(path,'Piercing Source blockRemoval must retain Int tag')
    binding={'args':['i64'],'result':'void',
        'cpp':'h.rule_source_origin_remove_block_item_signal({recv}, {arg0})','phase':'after_setup',
        'dispatches':['opponent'],'emits_signals':['character_block_changed']}
    lowerer.require_phase(binding,path)
    return T.Value('void','call',[receiver,amount],{'key':'origin::piercing_removeBlock','receiver':True,
        'binding':binding,'args_before_receiver':True,'source_item_signal_proof':True})
