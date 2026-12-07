"""Exact Thunder Item-charge callbacks,live flag and dead pure position."""
import copy
import json
from collections import Counter
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

POLICY='thunder_charge_consumers'
OWNER='gd_core_items/Exclusive/ThunderDrake.gd'
CORE='gd_core/CoreItem.gd'
ITEM='gd_core_items/Item.gd'
LEGACY='gd_core/Item.gd'
RNG='gd_core/CoreRng.gd'
PREFIX='gd_core_items/Exclusive/'
RECEIVED=['Chainsaw','ChargeSplitter','Coil','Eat-o-matic','ElectricTorch','Gigawatz',
          'MechaBat','PoisonGrenade','Resistor','Robodog','TeslaCoil']
LEFT=['Chainsaw','Eat-o-matic','ElectricTorch','MechaBat','Robodog']
CALLBACK_HASHES=dict(zip(RECEIVED,[
 'e1f2854c4264a3b2475c78ebbf834b196481ea826ad4bbbf94496c53f54000b6',
 '6aadc26bff7efa0bdc59928dc46644114aff0243c15b2439a4ccb8b2e0857724',
 '53c23d5b1b2aa7023942c55a829c4bac0617c9420e2e40ca154bcfe5f6c3f777',
 '3c64f28aeb5f442470609657074a109e092f050c1f12643a7316a590400c0568',
 '5b6f37309fb0c55eee70dfebe32ba19943841d43b905ac7bfaf51587c349eba6',
 'cc4bcac1bd0893c5f43e47d7df97d1345189a09d0ef1a821ca4c179dcdc858b4',
 'a146008280731478b923b58af53a46585d3dc7d64dfe95e48b1e2c6e3e242052',
 '61682dbd5b6de5ae9500801b946c0ecab00df4243699bef5808a07dee4ef3182',
 '7df51e948e31238ebd5aa8aa8bf3f9e87fb6933e7e2de3c15b46c99c5a8e4e1e',
 'ffb1b97a12decb6149fac2b5b2d2bac15bd96a5e29edb5a018dadc57fac05859',
 'a0d98a10233841a190fcce5195bf9b684c7c9f7e98769c915d7d8a9feb456d41']))
SOURCES={OWNER:'757503673d68bbd4f72ae548b3b8904a68976ca4bfe453547a956ba145dbcd12',
 CORE:'c7bd691b0e9236455b3567ce7287765d85e00f66b9bdcb20787759ead8f2277e',
 ITEM:'4aeeab99c134462ba5abc80157ee7b676a17c644f1993d86dcd6c14f6300217e',
 LEGACY:'d4faa2067b7a8eb0908858188d5343efbb57f6105e0ee67882973bb0f586fd0b',
 RNG:'adb9a876ec7265a1e7e40f109a813aa19e40c0973b416aacb7833b31c61e57e8',
 **{PREFIX+n+'.gd':h for n,h in CALLBACK_HASHES.items()}}
ALIASES={'onChargeReceived_item':{'method':'onChargeReceived','args':['item'],'result':'void','optional':True},
         'onChargeLeft_item':{'method':'onChargeLeft','args':['item'],'result':'void','optional':True}}
OLD_ENTRIES={m:{'args':['charge'],'optional':True,'result':'void'}for m in ('onChargeReceived','onChargeLeft')}
COMMON_ENTRIES={'_readyInit':{'args':[],'result':'void'},'onPrepare':{'args':[],'result':'void'},
 'onDealtDamage':{'args':['damage_result'],'result':'void'},'onCombatEnd':{'args':[],'result':'void'},
 'canAffect_lightning':{'args':['item'],'native_truth_projection':'numeric_or_null','result':'bool'},
 **{'onStateChanged_'+t:{'args':[t],'dependency_only':True,'method':'onStateChanged','result':'void'}for t in ('bool','f64','i64')}}
OLD_CALLS={CORE+'::'+name:{'args':['charge'],'cpp':'h.rule_charge_'+suffix+'({self}, {arg0})',
 'dispatches':[callback],'emits_signals':[],'phase':'after_setup','result':'void'}
 for name,suffix,callback in [('chargeReceived','received','onChargeReceived'),('chargeLeft','left','onChargeLeft')]}
RECEIVE={'args':['item'],'result':'void','cpp':'h.rule_thunder_charge_received({recv}, {arg0})',
         'phase':'after_setup','emits_signals':[],'dispatches':['onChargeReceived_item']}
LEAVE=dict(RECEIVE,cpp='h.rule_thunder_charge_left({recv}, {arg0})',dispatches=['onChargeLeft_item'])
FLAG={'args':[],'result':'bool','cpp':'h.rule_thunder_charge_effect({recv})',
      'phase':'after_setup','readonly':True,'ready_effect':'readonly_no_dispatch','emits_signals':[]}
ZAP={'args':['f64','f64'],'result':'void','cpp':'h.rule_thunder_zap_rng({recv}, {arg0}, {arg1})',
     'phase':'after_setup','emits_signals':[]}
RNG_BINDING={'args':['f64','f64'],'cpp':'h.rule_core_rng_randf_range({recv}, {arg0}, {arg1})',
             'emits_signals':[],'result':'f64'}
CONTEXT={'common_lifecycle_owned':True,'cpp':'h.rule_item_context(self)',
 'do_not_reinitialize_in_ready':True,'emits_signals':[],'field_id':'core_ctx','phase':'after_setup',
 'readonly':True,'source_annotation':'','source_initializer_ast':None,'storage':'base','type':'context'}
RNG_ATTRIBUTE={'cpp':'h.rule_context_rng({recv})','emits_signals':[],'phase':'after_setup',
 'readonly':True,'ready_effect':'readonly_no_dispatch','type':'core_rng'}
COUNTER={'common_lifecycle_owned':True,'cpp':'h.state().item(self).num_charges',
 'do_not_reinitialize_in_ready':True,'field_id':'core_numCharges',
 'proposal_sha256':'c9d2c23ef3647a2f514194ea03969c6f2cfb85d4205f68785539e4ca041c604b',
 'source_annotation':'int','source_initializer_ast':{'kind':'int','node':'LitExpr','val':0},'storage':'base','type':'i64'}
FILES=tuple('native_sim_cpp/'+p for p in (
 'static_v1/generator/thunder_charge_atoms.inc','static_v1/generator/charge_atoms.inc',
 'static_v1/generator/context_atoms.inc','static_v1/generator/context_ref.hpp',
 'static_v1/runtime/battle_state.hpp','static_v1/runtime/lifecycle.hpp','static_v1/runtime/numeric.hpp',
 'stage0/rng.hpp','static_v1/runtime/rng.hpp','static_v1/catalog/catalog.hpp',
 'static_v1/catalog/catalog.json','static_v1/catalog/generate_catalog.py',
 'versions/1.1.10/gd_rt.hpp','versions/1.1.10/gd_rt.cpp','versions/1.1.10/engine_wrapper.cpp',
 'versions/1.1.10/gen/shards/shard_00.cpp','versions/1.1.10/gen/shards/shard_01.cpp',
 'versions/1.1.10/gen/shards/shard_03.cpp','versions/1.1.10/gen/shards/shard_06.cpp'))

def digest(v):
    return F.sha(json.dumps(F.serialize(v),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def shape(program):
    for o,h in SOURCES.items():
        if o not in program.classes or program.classes[o].source!=o or F.sha(program.sources[o].encode())!=h:
            raise T.Unsupported(POLICY,'complete actual Source differs:'+o)
    if program.lineage(OWNER)!=[OWNER,'gd_core_items/Weapon.gd',ITEM,CORE] or program.by_name.get('Item')!=ITEM:
        raise T.Unsupported(POLICY,'actual Thunder Item MRO required')
    declarations={m:sorted(o for o,i in program.classes.items()if any(f.name==m for f in i.decl.funcs))
                  for m in ('onChargeReceived','onChargeLeft','getGlobalCenter','chargeReceived','chargeLeft')}
    expected={'onChargeReceived':sorted(PREFIX+n+'.gd'for n in RECEIVED),
              'onChargeLeft':sorted(PREFIX+n+'.gd'for n in LEFT),
              'getGlobalCenter':sorted([ITEM,LEGACY]),'chargeReceived':[CORE],'chargeLeft':[CORE]}
    if declarations!=expected:raise T.Unsupported(POLICY,'complete callback/center declaration inventory differs')
    for field in ('hasOnChargeReceivedEffect','hasOnChargeLeftEffect'):
        declared=[o for o,i in program.classes.items()if any(v.name==field for v in i.decl.vars)]
        if declared!=[CORE]:raise T.Unsupported(POLICY,'charge effect flag must keep its sole Core declaration')
        declaration=next(v for v in program.classes[CORE].decl.vars if v.name==field)
        if declaration.type_ann or type(declaration.init).__name__!='LitExpr'or declaration.init.kind!='bool'or declaration.init.val is not False:
            raise T.Unsupported(POLICY,'actual latent Bool-false flag initializer required')
    callbacks={}
    for method,names in [('onChargeReceived',RECEIVED),('onChargeLeft',LEFT)]:
        for name in names:
            o=PREFIX+name+'.gd';fn=program.method(o,method)[1]
            if len(fn.params)!=1 or fn.params[0].name!='_charge' or fn.params[0].type_ann or fn.params[0].default is not None:
                raise T.Unsupported(POLICY,'actual unannotated unused charge formal required')
            if any(type(n).__name__=='IdentExpr'and n.name=='_charge'for n,_,_ in F.walk(fn.body)):
                raise T.Unsupported(POLICY,'callback now observes/stores/forwards charge argument')
            callbacks[o+'::'+method]={'ast_sha256':digest(fn),'formal_reads':0,'MRO':program.lineage(o)}
    nodes={}
    expected_calls={'onDealtDamage':('chargeLeft',),'onBuffEnded':('chargeLeft',),'zapItem':('chargeReceived',)}
    for method,names in expected_calls.items():
        fn=program.method(OWNER,method)[1]
        for name in names:
            found=[n for n,_,_ in F.walk(fn.body)if type(n).__name__=='CallExpr'and
                   type(n.callee).__name__=='AttrExpr'and n.callee.attr==name]
            if len(found)!=1 or F.symbol_path(found[0].callee.recv)!='item' or len(found[0].args)!=1 or F.symbol_path(found[0].args[0])!='self':
                raise T.Unsupported(POLICY,'actual foreach Item charge call required')
            nodes[method+'::'+name]=found[0]
    fn=program.method(OWNER,'zapItem')[1]
    flags=[n for n,_,_ in F.walk(fn.body)if type(n).__name__=='AttrExpr'and n.attr=='hasOnChargeReceivedEffect']
    rng=[n for n,_,_ in F.walk(fn.body)if type(n).__name__=='CallExpr'and
         type(n.callee).__name__=='AttrExpr'and n.callee.attr=='randf_range']
    dead=[n for n,_,_ in F.walk(fn.body)if type(n).__name__=='VarStmt'and n.name=='targetPos']
    if len(flags)!=1 or F.symbol_path(flags[0].recv)!='item' or len(rng)!=1 or len(dead)!=1:
        raise T.Unsupported(POLICY,'one live flag/range/dead position required')
    call=rng[0]
    if F.symbol_path(call.callee.recv)!='ctx.rng' or len(call.args)!=2 or any(type(x).__name__!='LitExpr'or x.kind!='float'for x in call.args)or[x.val for x in call.args]!=[4.0,4.02]:
        raise T.Unsupported(POLICY,'actual literal4..4.02 draw required')
    init=dead[0].init
    if (dead[0].type_ann or type(init).__name__!='CallExpr'or type(init.callee).__name__!='AttrExpr' or
        F.symbol_path(init.callee.recv)!='item'or init.callee.attr!='getGlobalCenter'or init.args or
        any(type(n).__name__=='IdentExpr'and n.name=='targetPos'for n,_,_ in F.walk(fn.body))):
        raise T.Unsupported(POLICY,'position must be exact unobserved pure local')
    for o in (ITEM,LEGACY):
        center=program.method(o,'getGlobalCenter')[1]
        if len(center.body)!=1 or type(center.body[0]).__name__!='ReturnStmt'or F.symbol_path(center.body[0].expr)!='Vector2.ZERO':
            raise T.Unsupported(POLICY,'actual center must return only Vector2.ZERO')
    nodes.update(flag=flags[0],rng=rng[0],dead=dead[0])
    return nodes,callbacks,declarations

def make_policy(program,contract):
    nodes,callbacks,declarations=shape(program)
    for k,v in {**OLD_ENTRIES,**ALIASES}.items():
        if contract.get('entry_points',{}).get(k)!=v:raise T.Unsupported(POLICY,'exact callback entry/alias mapping required:'+k)
    order=list(contract['entry_points'])
    for old in OLD_ENTRIES:
        if order.index(old)>order.index(old+'_item'):
            raise T.Unsupported(POLICY,'existing motion callback closure must precede its Item alias')
    for k,v in OLD_CALLS.items():
        if contract.get('calls',{}).get(k)!=v:raise T.Unsupported(POLICY,'old ChargeRef bridge must remain exact')
    rows=contract.get('calls',{}).get('core_rng::randf_range',[])
    if [r for r in rows if r.get('args')==['f64','f64']]!=[RNG_BINDING]:
        raise T.Unsupported(POLICY,'actual existing Float RNG producer required')
    num=contract.get('fields',{}).get(CORE+'::numCharges',{})
    if num!=COUNTER:
        raise T.Unsupported(POLICY,'canonical live Int charge counter required')
    if contract.get('fields',{}).get(CORE+'::ctx')!=CONTEXT or contract.get('attributes',{}).get('context::rng')!=RNG_ATTRIBUTE:
        raise T.Unsupported(POLICY,'canonical readonly Context and core RNG singleton required')
    protected={o+'::'+m for o,i in program.classes.items()for m in ('onChargeReceived','onChargeLeft','getGlobalCenter')if any(f.name==m for f in i.decl.funcs)}
    protected|={OWNER+'::'+f.name for f in program.classes[OWNER].decl.funcs}
    forbidden={'item::chargeReceived','item::chargeLeft','item::hasOnChargeReceivedEffect',
               'item::zapItem','item::onBuffEnded','item::getGlobalCenter','item::onChargeReceived','item::onChargeLeft',
               CORE+'::hasOnChargeReceivedEffect',CORE+'::hasOnChargeLeftEffect'}
    for section in ('calls','literal_methods','literal_calls','helper_signatures','attributes','fields','entries','static_calls','literal_signal_emits'):
        for key,rows in contract.get(section,{}).items():
            for row in rows if isinstance(rows,list)else[rows]:
                if key in protected|forbidden or isinstance(row,dict)and(
                    row.get('source_method')in protected or str(row.get('owner'))+'::'+str(row.get('method',key.rsplit('::',1)[-1]))in protected):
                    raise T.Unsupported(POLICY,'new Host alias/replacement bypasses original Source')
    import chess_protocol_policy as Chess
    for key,row in contract.get('entry_points',{}).items():
        if Chess.authorize_entry_extension(contract,key,row):continue
        target=str(row.get('owner'))+'::'+str(row.get('method',''))
        if key not in {*OLD_ENTRIES,*ALIASES}and(row.get('method')in OLD_ENTRIES or row.get('source_method')in protected or target in protected):
            raise T.Unsupported(POLICY,'foreign callback entry remap forbidden')
        own_names={f.name for f in program.classes[OWNER].decl.funcs}
        if row.get('method',key)in own_names and (key not in COMMON_ENTRIES or row!=COMMON_ENTRIES[key]):
            raise T.Unsupported(POLICY,'new/remapped Thunder entry bypasses actual caller closure')
    for v in program.classes[OWNER].decl.vars:
        if OWNER+'::'+v.name in contract.get('fields',{}):raise T.Unsupported(POLICY,'Thunder own state must remain canonical')
    runtime=json.loads(F.RUNTIME.read_bytes());cat=json.loads((F.ROOT/'native_sim_cpp/static_v1/catalog/catalog.json').read_bytes())
    if cat['runtime_raw_sha256']!=F.sha(F.RUNTIME.read_bytes())or cat['generation_recipe_sha256']!=program.identities['recipe_sha256']:
        raise T.Unsupported(POLICY,'catalog/runtime/recipe identity differs')
    flags=[]
    for index,((_,r),meta)in enumerate(zip(runtime['items'].items(),cat['items'])):
        o=r['script'].removeprefix('res://')
        actual=[program.method(o,m)is not None for m in ('onChargeReceived','onChargeLeft')]
        if meta['item_id']!=index or [meta['fields']['charge_received'],meta['fields']['charge_left']]!=actual:
            raise T.Unsupported(POLICY,'catalog flags differ from complete actual MRO methods')
        flags.append([index,o,*actual])
    if len(flags)!=519 or flags[470][1]!=OWNER:raise T.Unsupported(POLICY,'actual complete519 registry required')
    inventory=[];accesses=Counter();writers=[]
    for o,info in program.classes.items():
        for fn in info.decl.funcs:
            for n,path,parent in F.walk(fn.body):
                name=n.name if type(n).__name__=='IdentExpr'else n.attr if type(n).__name__=='AttrExpr'else None
                if name in ('hasOnChargeReceivedEffect','hasOnChargeLeftEffect'):
                    inventory.append([o,fn.name,path,digest(n)])
                    accesses[o,fn.name,name]+=1
                    if o not in (CORE,OWNER,ITEM,LEGACY)or(o in (ITEM,LEGACY)and fn.name!='_readyInit'):
                        raise T.Unsupported(POLICY,'new flag observer/writer requires renewed closure')
                    if type(parent).__name__=='AssignStmt'and parent.target is n:
                        value=parent.val;callback='onChargeReceived'if name=='hasOnChargeReceivedEffect'else'onChargeLeft'
                        if (o not in (CORE,ITEM,LEGACY)or fn.name!='_readyInit'or parent.op!='='or
                            type(value).__name__!='CallExpr'or F.symbol_path(value.callee)!='has_method'or len(value.args)!=1 or
                            type(value.args[0]).__name__!='LitExpr'or value.args[0].kind!='str'or value.args[0].val!=callback):
                            raise T.Unsupported(POLICY,'only actual ready has_method flag writers admitted')
                        writers.append([o,fn.name,path,digest(parent)])
    expected=Counter({(o,'_readyInit',f):1 for o in (CORE,ITEM,LEGACY)for f in ('hasOnChargeReceivedEffect','hasOnChargeLeftEffect')})
    expected.update({(CORE,'reactsToCharges',f):1 for f in ('hasOnChargeReceivedEffect','hasOnChargeLeftEffect')})
    expected.update({(CORE,'_chargeEnterCell','hasOnChargeReceivedEffect'):1,(CORE,'chargeReceived','hasOnChargeReceivedEffect'):1,
                     (CORE,'chargeLeft','hasOnChargeLeftEffect'):1,(OWNER,'zapItem','hasOnChargeReceivedEffect'):1})
    if accesses!=expected or len(writers)!=6:raise T.Unsupported(POLICY,'complete exact flag observer/ready writer inventory differs')
    return {'enabled':True,'domain':'exact470_item_charge_alias_live_flag_dead_center',
      'sources':copy.deepcopy(SOURCES),'source_universe_sha256':digest({o:F.sha(s.encode())for o,s in program.sources.items()}),
      'callbacks':callbacks,'declarations':declarations,'nodes':{k:digest(v)for k,v in nodes.items()},
      'registry_flags':flags,'flag_accesses':inventory,'flag_writers':writers,'entry_aliases':copy.deepcopy(ALIASES),
      'old_entries':copy.deepcopy(OLD_ENTRIES),'old_calls':copy.deepcopy(OLD_CALLS),
      'bindings':{'receive':RECEIVE,'left':LEAVE,'flag':FLAG,'rng':ZAP},
      'files':[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in FILES]}

def validate(program,contract):
    if contract.get(POLICY,{}).get('enabled')is not True or contract[POLICY]!=make_policy(program,contract):
        raise T.Unsupported(POLICY,'exact complete Thunder charge proof missing/off/drifted')

def authenticate(lowerer,path):
    if (lowerer.owner,lowerer.leaf)!=(OWNER,OWNER) or set(lowerer.locals)&{'self','ctx','CoreConst'}:
        raise T.Unsupported(path,'actual unshadowed Thunder Source context required')
    if not getattr(lowerer.session,'_thunder_charge_authenticated',False):
        validate(lowerer.program,lowerer.contract);lowerer.session._thunder_charge_authenticated=True

def lower(lowerer,node,path):
    kind=type(node).__name__
    name=node.method if kind=='SuperCallExpr'else node.callee.attr if kind=='CallExpr'and type(node.callee).__name__=='AttrExpr'else node.callee.name if kind=='CallExpr'and type(node.callee).__name__=='IdentExpr'else None
    flag=kind=='AttrExpr'and node.attr=='hasOnChargeReceivedEffect'
    rng=name=='randf_range'and lowerer.owner==OWNER
    if name not in ('chargeReceived','chargeLeft')and not flag and not rng:return None
    if lowerer.owner==CORE and lowerer.current_method=='_chargeEnterCell':
        fn=lowerer.program.method(CORE,'_chargeEnterCell')[1]
        old=[n for n,_,_ in F.walk(fn.body)if type(n).__name__=='CallExpr'and type(n.callee).__name__=='AttrExpr'and n.callee.attr in ('chargeReceived','chargeLeft')]
        old += [n for n,_,_ in F.walk(fn.body)if type(n).__name__=='AttrExpr'and n.attr=='hasOnChargeReceivedEffect']
        if not any(n is node for n in old)or lowerer.contract.get('calls',{}).get(CORE+'::'+str(name))!=OLD_CALLS.get(CORE+'::'+str(name)):
            raise T.Unsupported(path,'old motion exception requires its actual node/binding')
        return None # unchanged actual old motion path,not a generic escape
    authenticate(lowerer,path)
    nodes,_,_=shape(lowerer.program);method=lowerer.current_method
    if flag:
        if method!='zapItem'or node is not nodes['flag']:raise T.Unsupported(path,'exact postcallback flag node required')
        recv=lowerer.expr(node.recv,path+'.recv')
        if recv.type!='item'or recv.op!='local'or recv.data!='item':raise T.Unsupported(path,'nonnull captured actual item required')
        lowerer.require_phase(FLAG,path)
        return T.Value('bool','call',[recv],{'key':'projection::thunder_charge_flag','receiver':True,'binding':FLAG})
    if rng:
        if method!='zapItem'or node is not nodes['rng']:raise T.Unsupported(path,'exact unused zap RNG node required')
        binding=ZAP;key='projection::thunder_zap_rng'
    else:
        if kind!='CallExpr'or type(node.callee).__name__!='AttrExpr'or node is not nodes.get(str(method)+'::'+str(name)):
            raise T.Unsupported(path,'exact Thunder Item-charge caller required')
        binding=RECEIVE if name=='chargeReceived'else LEAVE;key='projection::thunder_'+name
    recv=lowerer.expr(node.callee.recv,path+'.recv');values=[lowerer.expr(a,path+'.args')for a in node.args]
    if [v.type for v in values]!=binding['args']or recv.type!=('core_rng'if rng else'item'):
        raise T.Unsupported(path,'exact Item/Float argument identities required')
    if not rng and(values[0].op!='self'or recv.op!='local'or recv.data!='item'):
        raise T.Unsupported(path,'actual self emitter and captured receiver required')
    if rng and([v.data for v in values]!=[4.0,4.02]or any(v.op!='literal'for v in values)):
        raise T.Unsupported(path,'actual two Float range literals required')
    lowerer.session.require_host_dependencies(lowerer.leaf,key,binding)
    lowerer.require_phase(binding,path)
    return T.Value('void','call',[recv,*values],{'key':key,'receiver':True,'binding':binding,'args_before_receiver':True})

def skip_statement(lowerer,stmt,path):
    if type(stmt).__name__!='VarStmt'or stmt.name!='targetPos':return False
    if lowerer.owner!=OWNER:return False
    authenticate(lowerer,path)
    if lowerer.current_method!='zapItem'or stmt is not shape(lowerer.program)[0]['dead']:
        raise T.Unsupported(path,'only exact dead pure center statement may be projected')
    # Ident receiver has no effects;pure Vector2.ZERO return has no FP work.
    return True

def make_fragment(program,main):
    cfg=copy.deepcopy(main);cfg['entry_points'].update(copy.deepcopy(ALIASES))
    proof=make_policy(program,cfg)
    return {'schema_version':1,'fragment_only':True,'native_passed':False,'entry_points':copy.deepcopy(ALIASES),
      POLICY:proof,'cpp_member_includes':['thunder_charge_atoms.inc'],
      'integration':{'prehook':'lower for CallExpr+AttrExpr before generic lookup;skip_statement at existing source-dead-statement hook',
        'old_path':'Do not replace old ChargeRef bindings/tables;new aliases compile SAME original callback bodies with Item formal.',
        'generation_order':'Preserve old callback entries before new Item aliases,as current C.build iterates Main insertion order. Standalone new-first ChargeSplitter needs the old motion closure first;do not suppress its forward dependencies.',
        'known_existing_blocker':'TeslaCoil460 old and new callback closure retains the existing onStateChanged numeric-vs-Null equality rejection;its actual body_closed entrance remains required,no nil-slot fallback. Other15 callback specializations must retain original business IR.',
        'Host':'include after context_atoms.inc;generated alias declarations/table must precede Host inclusion',
        'count_package':'Independent;does NOT assume lightningMultiplicity lookup present (cold overlap disproved totality).',
        'admission':'Flag true implies generated item-alias callback slot present under ordinary body_closed entrance;no extra hot checks or silent callback omission.'}}
