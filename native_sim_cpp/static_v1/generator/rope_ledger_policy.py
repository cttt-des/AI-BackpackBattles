"""Four exact Rope calls;no materialized Context dictionary Source type."""
import copy
import json
import frontend as F
import typed_pass as T

POLICY='rope_ledger_consumer'
OWNER='gd_core_items/Exclusive/Rope.gd'
CORE='gd_core/CoreItem.gd'
CTX='gd_core/CoreContext.gd'
COMBAT='gd_core/CoreCombat.gd'
UTIL='gd_core/CoreUtil.gd'
SOURCE_SHA='428f1a1609c4bcdb80de5a5c8e184c0f8cd944c1e73446148689407c6806acc2'
EXPECTED_METHODS={'gd_core/CoreItem.gd::setup': '18ec8b20ef6752b5fcc042c67a35abe88c54548702ec47fc7eda34b5617f679e', 'gd_core/CoreItem.gd::_readyInit': 'a027eea2df1e122a70ac17f11cdbcac661b4c8e29058fc7be5d98acfaec9b9a2', 'gd_core/CoreItem.gd::newItemTimer': '280b30b067b810c8c371c34dc00c05f10957b4cf7bdd50199b6f7ca004295979', 'gd_core/CoreUtil.gd::dictAdd': '064b28c4c83858dc430ca16d77a934880377f478c1cd05f2c1533f4d1c41329c', 'gd_core/CoreUtil.gd::dictSub': '494b650fc3f930095334393677302d36d07a04aecb586795f46612c2a80e240c', 'gd_core/CoreCombat.gd::combatEndDeferred': '291aa0e6d6ebcf836357233a373f932a0dd0ee0df2fa7c733ef2d374c531b4a2'}
REFS=tuple('native_sim_cpp/static_v1/'+p for p in (
    'generator/rope_ledger_atoms.inc','generator/dict_atoms.inc','generator/typed_dicts.hpp',
    'generator/prepare_dispatch_atoms.inc','generator/host_methods.inc',
    'runtime/rule_timers.hpp','runtime/core_runtime.hpp','runtime/core_frame.inc'))
FIELD_TYPES={'speedUpItem':'item','speedPerTrigger':'f64','maxSpeed':'f64','speedTimer':'timer'}
CTX_BINDING={'common_lifecycle_owned':True,'cpp':'h.rule_item_context(self)',
    'do_not_reinitialize_in_ready':True,'emits_signals':[],'field_id':'core_ctx',
    'phase':'after_setup','readonly':True,'source_annotation':'','source_initializer_ast':None,
    'storage':'base','type':'context'}
FACTORY={'cpp':'h.rule_new_item_timer({self}, rule_timers::NameKey{{{name_key}}}, MethodId{{{callback_id}}}, {arg0})',
    'emits_signals':[],'operation':'create','phase':'after_setup','result':'timer','timer_dispatch':'phase_only'}
CONNECTION={'binds':'not forwarded in frozenCPP;provided effects evaluated in source order then discarded',
    'cpp':'h.rule_connect_for_combat({self}, {arg0}, SignalKey{{{signal_key}}}, MethodId{{{callback_id}}})',
    'emits_signals':[],'emitters':{'combat_cpp':'h.rule_combat_emitter()',
    'context_cpp':'h.rule_context_emitter()','entity_cpp':'h.rule_entity_emitter({entity})'},
    'phase':'after_setup','receiver':'self,never emitter;literal leaf method closure mandatory',
    'receiver_field':CORE+'::ctx','source_method':CORE+'::connectForCombat'}
EXPECTED_NODES={'onTriggerItemActivated::get':'b898ce0220984b1a4411d7fc035beb4863475cb82ea15cd906c4d8afca4a33e2',
    'onTriggerItemActivated::add':'731824df30163e2b59655f9390cef4eca1fa19ff20687726e2ba41ead419ee47',
    'onSpeedTimeout::sub':'e65039e603fd80bbafd300141f718a697600f6bfbd062bb4837cf57f5a904502',
    'onSpeedTimeout::get':'b898ce0220984b1a4411d7fc035beb4863475cb82ea15cd906c4d8afca4a33e2'}

def digest(value):
    return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def shape(program):
    if F.sha(program.sources[OWNER].encode())!=SOURCE_SHA or program.lineage(OWNER)!=[OWNER,'gd_core_items/Item.gd',CORE]:
        raise T.Unsupported(POLICY,'unchanged actual Rope Source/MRO required')
    if any(k!=OWNER and OWNER in program.lineage(k) for k in program.classes):
        raise T.Unsupported(POLICY,'Rope descendant is not an authenticated consumer')
    fields=program.fields(OWNER)
    if fields.get('ctx',(None,))[0]!=CORE or any(fields.get(n,(None,))[0]!=OWNER for n in FIELD_TYPES):
        raise T.Unsupported(POLICY,'Rope/Context declarations are shadowed')
    for key,expected in EXPECTED_METHODS.items():
        owner,name=key.rsplit('::',1);found=program.method(owner,name)
        if found is None or found[0]!=owner or digest(found[1])!=expected:
            raise T.Unsupported(POLICY,'actual common method changed:'+key)
    declarations=[v for v in program.classes[CTX].decl.vars if v.name=='rope_speedups']
    if (len(declarations)!=1 or declarations[0].is_const or
        type(declarations[0].init).__name__!='DictExpr' or
        any(n is not declarations[0].init for n,_,_ in F.walk(declarations[0].init))):
        raise T.Unsupported(POLICY,'Context ledger must start as the actual fresh empty Dictionary')
    nodes={};inventory=[]
    for owner,info in program.classes.items():
        for var in info.decl.vars:
            if owner==CTX and var.name=='rope_speedups':continue
            if any(type(n).__name__=='AttrExpr' and n.attr=='rope_speedups' or
                   type(n).__name__=='IdentExpr' and n.name=='rope_speedups'
                   for n,_,_ in F.walk(var.init)):
                raise T.Unsupported(POLICY,'ledger escaped through an initializer')
        for fn in info.decl.funcs:
            for n,path,_ in F.walk(fn.body):
                kind=type(n).__name__
                if kind=='LitExpr' and n.kind=='str' and n.val=='rope_speedups':
                    raise T.Unsupported(POLICY,'reflective ledger access is not certified')
                if kind=='IndexExpr' and F.symbol_path(n.recv)=='ctx':
                    raise T.Unsupported(POLICY,'indexed Context access is not certified')
                if kind=='IdentExpr' and n.name=='rope_speedups':
                    raise T.Unsupported(POLICY,'unqualified ledger access/alias is not certified')
                if kind=='AttrExpr' and n.attr=='rope_speedups':
                    inventory.append([owner,fn.name,path,F.symbol_path(n),digest(n)])
                if kind=='CallExpr':
                    spelling=F.symbol_path(n.callee)
                    if spelling in ('ctx.get','ctx.set','ctx.set_deferred','ctx.call','ctx.callv'):
                        raise T.Unsupported(POLICY,'reflective Context escape is not certified')
                    op={'ctx.rope_speedups.get':'get','ctx.util.dictAdd':'add','ctx.util.dictSub':'sub'}.get(spelling)
                    if owner==OWNER and op is not None:
                        nodes[(fn.name,op)]=n
    expected={(OWNER,'onTriggerItemActivated'),(OWNER,'onSpeedTimeout'),(COMBAT,'combatEndDeferred')}
    if (len(inventory)!=5 or any((r[0],r[1]) not in expected or r[3]!='ctx.rope_speedups' for r in inventory)
        or set(nodes)!={('onTriggerItemActivated','get'),('onTriggerItemActivated','add'),
                        ('onSpeedTimeout','get'),('onSpeedTimeout','sub')} or
        {m+'::'+op:digest(n)for (m,op),n in nodes.items()}!=EXPECTED_NODES):
        raise T.Unsupported(POLICY,'complete ledger get/add/sub/global-clear observer inventory changed')
    # The full common end-method fingerprint fixes clear AFTER all item ends,
    # and its Source rope -> cube -> sandbag order,not merely presence of clear.
    return nodes,inventory,declarations[0]

def bindings(program,contract):
    if contract.get('fields',{}).get(CORE+'::ctx')!=CTX_BINDING:
        raise T.Unsupported(POLICY,'actual readonly lifecycle-owned Context field binding required')
    if contract.get('timer_factories',{}).get(CORE+'::newItemTimer')!=FACTORY:
        raise T.Unsupported(POLICY,'actual owner-bound generated ItemTimer factory required')
    if contract.get('callback_connect')!=CONNECTION:
        raise T.Unsupported(POLICY,'actual Rope self callback receiver binding required')
    start=contract.get('calls',{}).get('timer::start',[])
    if ({'args':['f64'],'cpp':'h.rule_timer_start({recv}, {arg0})','emits_signals':[],'result':'void'} not in start or
        contract.get('calls',{}).get('timer::stop')!={'args':[],'cpp':'h.rule_timer_stop({recv})','emits_signals':[],'result':'void'}):
        raise T.Unsupported(POLICY,'actual timer start/stop operations required')
    for name in FIELD_TYPES:
        if OWNER+'::'+name in contract.get('fields',{}):
            raise T.Unsupported(POLICY,'Rope field requires canonical declaring-state storage:'+name)
    if CTX+'::rope_speedups' in contract.get('fields',{}):
        raise T.Unsupported(POLICY,'ledger cannot acquire materialized Source field storage')
    for table in ('attributes','calls','literal_methods','literal_calls','static_calls'):
        for key,row in contract.get(table,{}).items():
            if key=='context::rope_speedups' or key.startswith('context::') and key.rsplit('::',1)[-1] in ('get','set','set_deferred','call','callv'):
                raise T.Unsupported(POLICY,'generic Context ledger/reflection surface is not opened')
    return {'ctx':copy.deepcopy(CTX_BINDING),'factory':copy.deepcopy(FACTORY),
        'connection':copy.deepcopy(CONNECTION),'timer_start':copy.deepcopy(start),
        'timer_stop':copy.deepcopy(contract['calls']['timer::stop'])}

def make_policy(program,contract):
    nodes,inventory,decl=shape(program)
    return {'enabled':True,'domain':'exact_rope_context_item_float_ledger',
        'source_universe_sha256':digest({p:F.sha(s.encode())for p,s in program.sources.items()}),
        'owner':OWNER,'source_sha256':SOURCE_SHA,'nodes':{m+'::'+op:digest(n)for (m,op),n in nodes.items()},
        'observer_inventory':inventory,'context_declaration_sha256':digest(decl),
        'common_methods':copy.deepcopy(EXPECTED_METHODS),'bindings':bindings(program,contract),
        'refs':[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in REFS]}

def lower(lowerer,node,path):
    kind=type(node).__name__
    if kind=='AttrExpr' and node.attr=='rope_speedups':
        raise T.Unsupported(path,'Context ledger has no materialized/foreign Source value')
    if kind!='CallExpr':return None
    # Inspect actual property access,not substrings of unrelated symbols such
    # as abs(rope_speedups_note). Real foreign/nested ledger properties must
    # still reach the exact owner/node proof below and be rejected.
    touches=any(type(part).__name__=='AttrExpr' and part.attr=='rope_speedups'
                for part,_,_ in F.walk(node))
    if not touches:return None
    if lowerer.owner!=OWNER or lowerer.leaf!=OWNER or lowerer.current_method not in ('onTriggerItemActivated','onSpeedTimeout'):
        raise T.Unsupported(path,'ledger only admits its actual Rope callbacks')
    if any(name in lowerer.locals for name in ('self','ctx','speedUpItem','speedPerTrigger')):
        raise T.Unsupported(path,'ledger Context/key/amount is locally shadowed')
    policy=lowerer.contract.get(POLICY,{})
    if policy.get('enabled') is not True or policy!=make_policy(lowerer.program,lowerer.contract):
        raise T.Unsupported(path,'complete enabled Rope singleton/owner/Source proof required')
    nodes,_,_=shape(lowerer.program)
    op=next((op for (method,op),actual in nodes.items()if method==lowerer.current_method and actual is node),None)
    if op is None:raise T.Unsupported(path,'actual Rope node identity required')
    session=getattr(lowerer,'session',None)
    if session is None or not session.automatic_scalar_state:
        raise T.Unsupported(path,'Rope canonical generated state is required')
    args=node.args if op=='get' else node.args[1:]
    values=[lowerer.expr(a,path+'.ledger_arg['+str(i)+']')for i,a in enumerate(args)]
    if [v.type for v in values]!=['item','f64']:
        raise T.Unsupported(path,'Rope ledger key/amount must retain Item/Float tags')
    for name in ('speedUpItem',) if op=='get' else ('speedUpItem','speedPerTrigger'):
        key=OWNER+'::'+name;canonical=session.scalar_binding(OWNER,key)
        if lowerer.used_fields.get(key)!=canonical or canonical.get('type')!=FIELD_TYPES[name] or canonical.get('storage')!='rule':
            raise T.Unsupported(path,'Rope canonical field binding changed:'+name)
    binding={'args':['item','f64'],'result':'f64','cpp':'h.rule_rope_ledger_'+op+'({arg0}, {arg1})',
        'phase':'after_setup','emits_signals':[]}
    if op=='get':binding['ready_effect']='readonly_no_dispatch'
    lowerer.require_phase(binding,path)
    return T.Value('f64','call',values,{'key':'rope_ledger_private::'+op,'receiver':False,'binding':binding})
