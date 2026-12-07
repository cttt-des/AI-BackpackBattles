"""Exact Thor469 second ready-owned Source. No public Source resolver/API."""
import copy,json
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

POLICY='thor_owned_effect_source'
OWNER='gd_core_items/Exclusive/ThorsHammer.gd'
WEAPON='gd_core_items/Weapon.gd'
ITEM='gd_core_items/Item.gd'
CORE='gd_core/CoreItem.gd'
SOURCE='gd_core/CoreDamageSource.gd'
CHAR='gd_core/CoreCharacter.gd'
RESULT='gd_core/CoreDamageResult.gd'
CONST='gd_core/CoreConst.gd'
FAMILY='thor_effect_source'
FIELD=OWNER+'::effectDmgSource'
AMOUNT=OWNER+'::effectDmg'
FIELDS={'effectDmgSource','manaNeeded','effectDmg','blind'}
METHODS={'_readyInit','onDealtDamage'}
UNIVERSE='6cccf196a7abb1192a751f88e3da657d329ba30873c404d558b3aa84dc13fe0c'
SOURCE_SHA='d0852e9a6afa87c5fd1d055153dcdd73dc612e2e3243eb2f84f2f8e04dcab96d'
OBLIGATION='every actual instance calls reset_generated_rules before assembly and exactly one generated ready'
PATHS={'init':'$.body[4].val','new':'$.body[4].val.recv',
       'effect':'$.body[0].branches[0].body[1].branches[0].body[1].expr'}
NEW={'args':[],'result':FAMILY,'cpp':'h.rule_thor_source_new({self})',
     'phase':'after_setup','emits_signals':[],'ready_effect':'owned_source_only_no_scalar_read'}
INIT={'args':['item','i64','i64'],'result':FAMILY,
      'cpp':'h.rule_thor_source_init({recv}, {arg0}, {arg1}, {arg2})',
      'phase':'after_setup','emits_signals':[],'ready_effect':'owned_source_only_no_scalar_read'}
EFFECT={'args':['i64','event',FAMILY],'result':'damage_result',
        'cpp':'h.rule_thor_deal_effect_damage({self}, {arg0}, {arg1}, {arg2})',
        'phase':'after_setup','dispatches':['character','opponent']}
# EFFECT deliberately has no closed emits_signals/readonly annotation. Effect2
# omits only direct *attack* leaf hooks; every real Bus signal still fans out.
PRIVATE=('rule_thor_source_new','rule_thor_source_init','rule_thor_deal_effect_damage')
FILES=('native_sim_cpp/static_v1/generator/thor_source_atoms.inc',
 'native_sim_cpp/static_v1/generator/owned_effect_source_store.hpp',
 'native_sim_cpp/static_v1/runtime/growing_list.hpp',
 'native_sim_cpp/static_v1/runtime/battle_state.hpp',
 'native_sim_cpp/static_v1/runtime/damage_runtime.hpp',
 'native_sim_cpp/static_v1/runtime/core_runtime.hpp',
 'native_sim_cpp/static_v1/kernel_api.cpp')


def digest(value):
    return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def fail(reason):raise T.Unsupported(POLICY,reason)

def canonical_class(program,owner):
    info=program.classes[owner];text=program.sources[info.source]
    decl=program.parser.Parser(program.parser.lex_gdscript(text,info.source),info.source).parse_class()
    for inner in owner.split('::')[1:]:
        decl=next((v for v in decl.inner_classes if v.name==inner),None)
        if decl is None:fail('inner declaration differs from actual Source')
    if digest(decl)!=digest(info.decl):fail('Program AST differs from actual Source:'+owner)
    return digest(decl)

def nodes(program):
    if (digest({s:F.sha(t.encode())for s,t in program.sources.items()})!=UNIVERSE or
        F.sha(program.sources[OWNER].encode())!=SOURCE_SHA):fail('complete effective Source bytes changed')
    for owner in (OWNER,WEAPON,ITEM,CORE,SOURCE,CHAR,RESULT,CONST):canonical_class(program,owner)
    if (program.lineage(OWNER)!=[OWNER,WEAPON,ITEM,CORE] or
        program.by_name.get('ThorsHammer')!=OWNER or program.by_tree['gd_core_items'].get('ThorsHammer')!=OWNER or
        program.by_name.get('CoreDamageSource')!=SOURCE or program.by_tree['gd_core_items'].get('CoreDamageSource')is not None or
        program.by_name.get('CoreConst')!=CONST):fail('actual MRO/class resolution differs')
    if any(o!=OWNER and OWNER in program.lineage(o)for o in program.classes):fail('unproved derived Thor leaf')
    info=program.classes[OWNER]
    if {v.name for v in info.decl.vars}!=FIELDS or {f.name for f in info.decl.funcs}!=METHODS:
        fail('complete owned declarations differ')
    ready=program.method(OWNER,'_readyInit');callback=program.method(OWNER,'onDealtDamage')
    if ready[0]!=OWNER or callback[0]!=OWNER or ready[1].params or len(ready[1].body)!=5:
        fail('actual complete ready/callback required')
    first=ready[1].body[0]
    if type(first).__name__!='ExprStmt' or type(first.expr).__name__!='SuperCallExpr' or first.expr.method!='_readyInit' or first.expr.args:
        fail('original Weapon super-ready must remain first')
    for stmt,name,param in zip(ready[1].body[1:4],('manaNeeded','effectDmg','blind'),('manat','dam','blind')):
        if (type(stmt).__name__!='AssignStmt' or stmt.op!='=' or F.symbol_path(stmt.target)!=name or
            F.symbol_path(stmt.val.callee)!='int' or len(stmt.val.args)!=1 or
            F.symbol_path(stmt.val.args[0].callee)!='getP' or len(stmt.val.args[0].args)!=1 or
            stmt.val.args[0].args[0].kind!='str' or stmt.val.args[0].args[0].val!=param):
            fail('original three Int param assignments/order required')
    assignment=ready[1].body[4];init=assignment.val
    new=init.callee.recv if type(init).__name__=='CallExpr' and type(init.callee).__name__=='AttrExpr' else None
    if (type(assignment).__name__!='AssignStmt' or assignment.op!='=' or F.symbol_path(assignment.target)!='effectDmgSource' or
        init.callee.attr!='init' or type(new).__name__!='CallExpr' or F.symbol_path(new.callee)!='CoreDamageSource.new' or new.args or
        [F.symbol_path(n)for n in init.args]!=['self','CoreDamageSource.Type.Effect','effectDmg']):
        fail('only original fresh new().init(self,Effect,effectDmg) assignment')
    effect=[n for n,_,_ in F.walk(callback[1])if type(n).__name__=='CallExpr' and F.symbol_path(n.callee)=='dealEffectDamage']
    if len(effect)!=1 or [F.symbol_path(a)for a in effect[0].args]!=['effectDmg','event','effectDmgSource']:
        fail('single original explicit Source consumer required')
    refs=[]
    for owner,info in program.classes.items():
        for fn in info.decl.funcs:
            for n,path,_ in F.walk(fn):
                kind=type(n).__name__
                if (kind=='IdentExpr'and n.name=='effectDmgSource' or kind=='AttrExpr'and n.attr=='effectDmgSource' or
                    kind=='LitExpr'and n.kind=='str'and 'effectDmgSource'in n.val):
                    canonical_class(program,owner);refs.append((owner,fn.name,n,path))
    if (len(refs)!=2 or {id(r[2])for r in refs}!={id(assignment.target),id(effect[0].args[2])} or
        any(r[0]!=OWNER for r in refs)):fail('owned Source acquired escape/alias/observer/writer/reflection')
    for name in ('getP','getP_m','character','opponent','dealEffectDamage'):
        if program.method(OWNER,name)[0]!=CORE:fail('actual inherited helper acquired an override:'+name)
    decl=program.fields(OWNER)['effectDmgSource'][1]
    if decl.type_ann or decl.is_const or decl.init is not None:fail('Source field must start unannotated Null')
    return {'ready':ready[1],'callback':callback[1],'init':init,'new':new,'effect':effect[0]}

def _rows(rows):return rows if isinstance(rows,list)else[rows]

def type_writer_inventory(program):
    result={}
    for owner,info in program.classes.items():
        for fn in info.decl.funcs:
            refs=[]
            for n,path,_ in F.walk(fn):
                kind=type(n).__name__
                if (kind=='AssignStmt' and (type(n.target).__name__=='AttrExpr' and n.target.attr in ('types','damageSource') or
                    type(n.target).__name__=='IdentExpr' and n.target.name=='types') or
                    kind=='CallExpr' and type(n.callee).__name__=='AttrExpr' and n.callee.attr in ('fromDamageSource','setItem','updateEffect') or
                    kind=='LitExpr' and n.kind=='str' and n.val in ('effectDmgSource','damageSource','types')):
                    refs.append([path,digest(n)])
            if refs:
                canonical_class(program,owner)
                result[owner+'::'+fn.name]={'method_ast_sha256':digest(fn),'references':refs}
    return result

def guard_contract(contract):
    protected={OWNER+'::'+m for m in METHODS}|{o+'::_readyInit'for o in (WEAPON,ITEM,CORE)}|{
      SOURCE+'::init',CORE+'::getP',CORE+'::getP_m',CORE+'::getModifiedEffectDamage',CORE+'::dealEffectDamage'}
    for section in ('calls','literal_methods','literal_calls','static_calls','entries','helper_signatures','entry_points'):
        for key,rows in contract.get(section,{}).items():
            # These old general bindings remain byte-for-byte canonical. No new
            # public overload is added for our private family.
            if (section,key)in CANONICAL_BINDINGS:
                if rows!=CANONICAL_BINDINGS[(section,key)]:fail('existing factory/effect/descriptor transport changed:'+key)
                continue
            for row in _rows(rows):
                if not isinstance(row,dict):continue
                target=str(row.get('owner'))+'::'+str(row.get('method',key.rsplit('::',1)[-1]))
                if (any(p in str(row.get('cpp',''))for p in PRIVATE) or FAMILY in row.get('args',[]) or row.get('result')==FAMILY or
                    key in protected or row.get('source_method')in protected or target in protected or
                    key in METHODS|{'item::'+m for m in METHODS}|{'item::getP','item::getP_m','damage_source::init'}and
                    any(k in row for k in ('cpp','owner','source_method'))):
                    fail('private identity/whole leaf/helper cannot be Host aliased:'+section+':'+key)
                if section=='entry_points' and row.get('method',key)!=key and row.get('method')in METHODS:
                    fail('entry cannot remap actual owned business')
    for section in ('fields','attributes'):
        for key,row in contract.get(section,{}).items():
            if (key in {o+'::'+f for o in (OWNER,'item')for f in FIELDS} or isinstance(row,dict)and
                (row.get('owner')==OWNER or row.get('type')==FAMILY or any(p in str(row.get('cpp',''))for p in PRIVATE))):
                fail('all owned fields must remain canonical generated storage')
    if FAMILY in contract.get('views',{}):fail('private stored identity is not a public view')

def effect_body():
    path='native_sim_cpp/static_v1/generator/effect_damage_atoms.inc'
    text=(F.ROOT/path).read_text(encoding='utf8')
    marker='DamageId rule_deal_effect_damage_source('if 'DamageId rule_deal_effect_damage_source('in text else'DamageId rule_deal_effect_damage_owned('
    fn=cpp_function(path,marker)
    return fn[fn.index('source.origin=self;'):fn.rfind('}')].strip()

def make_policy(program,contract):
    selected=nodes(program);guard_contract(contract)
    writers=type_writer_inventory(program)
    if OBLIGATION not in contract.get('cold_entry_obligations',[]):fail('fresh CABI exactly-one-ready proof missing')
    for (section,key),row in CANONICAL_BINDINGS.items():
        if contract.get(section,{}).get(key)!=row:fail('canonical binding missing:'+key)
    if contract.get('fields',{}).get(CORE+'::descriptor')!=DESCRIPTOR:fail('raw readonly descriptor producer changed')
    if F.sha(effect_body().encode())!=EFFECT_BODY_SHA:fail('shared effect business/arithmetic changed')
    for path,expected in FROZEN.items():
        if F.sha((F.ROOT/path).read_bytes())!=expected:fail('frozen CPP/factory boundary changed:'+path)
    for path,marker,expected in FUNCTIONS:
        if F.sha(cpp_function(path,marker).encode())!=expected:fail('real damage/source operation changed:'+marker)
    rows=list(json.loads(F.RUNTIME.read_bytes())['items'].values())
    if (F.sha(F.RUNTIME.read_bytes())!=RUNTIME_SHA or rows[469]['script'].removeprefix('res://')!=OWNER or
        rows[469]['descr']['namedParams'].get('dam')!=12.0):fail('actual469 descriptor/registry changed')
    return {'enabled':True,'domain':'exact469_fresh_ready_second_source_no_escape',
      'source_universe_sha256':UNIVERSE,'source_sha256':SOURCE_SHA,
      'nodes':{k:digest(v)for k,v in selected.items()},'field':FIELD,'family':FAMILY,'source_type_writers':writers,
      'bindings':{'new':copy.deepcopy(NEW),'init':copy.deepcopy(INIT),'effect':copy.deepcopy(EFFECT)},
      'canonical_bindings':[[s,k,copy.deepcopy(v)]for(s,k),v in CANONICAL_BINDINGS.items()],
      'descriptor':copy.deepcopy(DESCRIPTOR),'runtime_sha256':RUNTIME_SHA,
      'frozen':dict(FROZEN),'functions':[{'path':p,'marker':m,'sha256':s}for p,m,s in FUNCTIONS],
      'shared_effect_body_sha256':EFFECT_BODY_SHA,
      'files':[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in FILES],
      'lifetime':'reserve actual ready469 count including any slot/domain that executes generated ready;new publishes only at original factory;no postready create/growth;canonical cells reset before next battle;Refs cannot cross battle reset',
      'dispatch':'Only direct attack leaf hooks are absent:types are immutable[Effect2] on owned row,Result is independent copy,randDamage cannot convert Effect to attack. All existing Bus callbacks/labels/RNG/spikes/crit remain in shared take_damage.',
      'numeric':'init amount actual fixed dam12:Int exactly representable;no new generic Int Source API. UpdateEffect products/truncation remain original shared body. No new parameter/amount/Null domain.'}

def validate(program,contract):
    proof=contract.get(POLICY,{})
    if proof.get('enabled')is not True or proof!=make_policy(program,contract):fail('exact proof missing/disabled/different')

def field_candidate(program,contract,key):
    if key!=FIELD:return None
    validate(program,contract)
    return {'inferred_type':FAMILY,'types':[FAMILY],'exact_source_policy':POLICY}

def authorize_factory(compiler,leaf,fn,key,args,node):
    # Call for the precise offending new() before ordinary single-self shape
    # rejection. False never relaxes existing primary/Rat factory checks.
    if leaf!=OWNER or key!=OWNER+'::_readyInit':return False
    validate(compiler.program,compiler.contract);actual=nodes(compiler.program)
    if fn is not actual['ready'] or args or node is not actual['new']:
        fail('factory exception requires original Thor ready/new node identity')
    return True

def _field(lowerer,value,key,typ):
    if not lowerer.session.automatic_scalar_state:fail('canonical generated state is mandatory')
    binding=lowerer.session.scalar_binding(lowerer.leaf,key)
    if value.op!='field' or value.data!=key or value.type!=typ or binding.get('type')!=typ or lowerer.used_fields.get(key)!=binding:
        fail('actual Source-owned generated field binding required:'+key)

def lower(lowerer,node,path):
    kind=type(node).__name__
    name=node.method if kind=='SuperCallExpr' else F.symbol_path(node.callee)if kind=='CallExpr'else None
    relevant=name in ('CoreDamageSource.new','dealEffectDamage','self.dealEffectDamage') or name and name.endswith('.init')
    if not relevant:return None
    if lowerer.owner!=OWNER:
        if lowerer.leaf==OWNER:
            if lowerer.owner==WEAPON and lowerer.current_method=='_readyInit':
                canonical_class(lowerer.program,WEAPON)
                parent=lowerer.program.method(WEAPON,'_readyInit')
                factories=[n for n,_,_ in F.walk(parent[1])if type(n).__name__=='CallExpr'and F.symbol_path(n.callee)=='CoreDamageSource.new']
                if len(factories)==1 and node is factories[0]:return None
            fail('actual Thor expression cannot acquire a foreign declaring owner')
        return None
    if lowerer.leaf!=OWNER or lowerer.current_method not in METHODS or kind!='CallExpr':fail('only actual Thor owner/leaf/method calls')
    if {'self','CoreDamageSource','CoreConst','getP','effectDmgSource','effectDmg','dealEffectDamage'}&set(lowerer.locals):
        fail('original Source class/self/state/helper is shadowed')
    if not getattr(lowerer.session,'_thor_source_authenticated',False):
        validate(lowerer.program,lowerer.contract);lowerer.session._thor_source_authenticated=True
    actual=nodes(lowerer.program)
    which=next((k for k in ('init','new','effect')if node is actual[k]),None)
    if which is None or path!=PATHS[which] or lowerer.current_method!=('_readyInit'if which!='effect'else'onDealtDamage'):
        fail('new/cloned/foreign expression is not exact Source node/path')
    binding=copy.deepcopy({'new':NEW,'init':INIT,'effect':EFFECT}[which]);children=[]
    data={'key':'projection::thor_'+which,'receiver':which=='init','binding':binding}
    if which!='new':
        values=[lowerer.expr(a,path+'.args['+str(i)+']')for i,a in enumerate(node.args)]
        if [v.type for v in values]!=binding['args']:fail('actual finite tagged arguments required')
        if which=='init':
            if values[0].op!='self' or values[1].op not in ('literal','constant') or values[1].data!=2:
                fail('original self origin and Effect2 literal required')
            _field(lowerer,values[2],AMOUNT,'i64')
            receiver=lowerer.expr(node.callee.recv,path+'.recv')
            if receiver.type!=FAMILY or receiver.op!='call' or receiver.data.get('key')!='projection::thor_new' or receiver.data.get('binding')!=NEW:
                fail('init receiver must be the original fresh private factory')
            children=[receiver,*values];data.update(args_before_receiver=True,evaluation_order=[1,2,3,0])
        else:
            _field(lowerer,values[0],AMOUNT,'i64');_field(lowerer,values[2],FIELD,FAMILY)
            if values[1].op!='local' or values[1].data!='event' or lowerer.locals.get('event')!='event':
                fail('original live mana Event local required')
            children=values
    lowerer.session.require_host_dependencies(lowerer.leaf,data['key'],binding);lowerer.require_phase(binding,path)
    return T.Value(binding['result'],'call',children,data)

def make_fragment(program,main):
    proof=make_policy(program,main);deps={}
    frozen=[{'path':p,'sha256':s}for p,s in FROZEN.items()if '/gen/shards/'in p]
    for owner,names in ((OWNER,tuple(sorted(METHODS))),(WEAPON,('_readyInit',)),
      (SOURCE,('init','setDamage','updateEffect','randDamage','isAttack','setItem')),
      (CORE,('getP','getP_m','dealEffectDamage','getModifiedEffectDamage','character','opponent')),
      (CHAR,('takeDamage',))):
        for name in names:
            actual,fn=program.method(owner,name)
            deps['thor_source_dependency::'+owner+'::'+name]={'source':actual,'method':name,
              'effective_source_sha256':F.sha(program.sources[program.classes[actual].source].encode()),
              'method_ast_sha256':digest(fn),'frozen_cpp':copy.deepcopy(frozen)}
    return {'schema_version':1,'fragment_only':True,'native_passed':False,POLICY:proof,'source_bindings':deps,
      'private_stored_identity':{'family':FAMILY,'cpp':'thor_sources::Ref','null_cpp':'thor_sources::null','field':FIELD,
        'scope':'not a public view/annotation,Source handle conversion or Main.fields binding'},
      'component':{'path':'native_sim_cpp/static_v1/tests/thor_source_tests.cpp',
        'sha256':F.sha((F.ROOT/'native_sim_cpp/static_v1/tests/thor_source_tests.cpp').read_bytes()),
        'compiled':False,'ran':False,'scope':'Store/new/init/private transport;real shared damage/RNG;recording actor/event/signal exteriors;not whole469 or Mana/Blind lifecycle'},
      'integration':{'T':'CPP_TYPES[family]=thor_sources::Ref;IDENTITIES[family]=thor_sources::null;identity truth as Ref!=null;no ANNOTATIONS/view/public API. Include identity in STORED_TYPES. Exact field_candidate only;reject foreign private-family type hints/candidates.',
        'C':'unconditional guard_contract;enabled global validate/cache/report;lower prehook before ordinary new/AttrCall/Core binding. check_factory_ownership per-node authorize_factory before restricted shape check;only original second new is exempt,all other checks/counts unchanged.',
        'S':'canonical effectDmgSource Null identity initializer;ordinary ready-before-read proof and generated assignment. No Main.fields injection/preinitialized handle/nonnull lie.',
        'Runtime':'include header before generated state;own Store thor_effect_sources. reset at every battle reset,begin_battle(actual ready469 count) before ready;allocation failure stops battle;no same-battle growth/reset after ready.',
        'Host':'extract old effect body beginning source.origin=self into rule_deal_effect_damage_source(self,N,parent,Source&) without changing body;old guard/default wrapper delegates;new atoms include after it. Common resolver/getters unchanged.',
        'old_proof_migration':'effect_damage_atoms_contract implementation SHA + Main runtime_cpp_helpers + fragment_sources need rebinding only AFTER saving original guard prefix and exact body comparison. test_effect_damage attachment check must separately check old owned guard/delegate and shared body order;do not refresh hashes alone. No other old *policy.py hardpin found by bounded rg.',
        'pending':'factory/pure/finite whole469/Native not yet executed;old effect default/guard and Rat/common-source regressions must retain matching evidence.'}}

# Mechanically captured from the current actual CPP/contract; no Program loaded.
FROZEN={
  "native_sim_cpp/versions/1.1.10/gen/shards/shard_10.cpp": "996b0d01c231d6a1d3021d9bb07f3a7fb89cf8551cd58840b3672114c3c38d8e",
  "native_sim_cpp/versions/1.1.10/gen/shards/shard_15.cpp": "f74c8b1b4dca1102fb8a62dc8198a6a731fe6f1e1cc8d966c95772c2cc5cb1f7",
  "native_sim_cpp/versions/1.1.10/engine_wrapper.cpp": "e79389c751de59867441d19ef42c54cf67b4f00c38f34d5929f8c2bea5c0fac5",
  "native_sim_cpp/versions/1.1.10/native_inline_dispatch.hpp": "1df5501470b221ce4d6b0b32e11ae24bc9af869005f010919ebef42e47676f15"
}
FUNCTIONS=[
  [
    "native_sim_cpp/static_v1/runtime/damage_runtime.hpp",
    "DamageId take_damage(Host& h,",
    "01a5181757b8a56068c6ba4403d5d1613219d880560d1e095ae055eb33cf966f"
  ],
  [
    "native_sim_cpp/static_v1/runtime/damage_runtime.hpp",
    "template<std::size_t Capacity=0> struct Pool",
    "bcf974882ba4ab522e003793e5a86bb695c6b4244b1a78c9550a1c64111aab84"
  ],
  [
    "native_sim_cpp/static_v1/generator/host_methods.inc",
    "template<catalog::ParamKey P> F64 rule_descriptor_param(",
    "cd0e22bfac42b242bb9a0e72225ebff722a383e77ded94aaa25704288369fa47"
  ],
  [
    "native_sim_cpp/static_v1/generator/host_methods.inc",
    "DescriptorRef rule_item_descriptor(",
    "39e4da87fc9848e1df169d6b83d1cfd75ac6ed58ea7a60f1c2dd0b6d1634a094"
  ]
]
EFFECT_BODY_SHA="770a73b18a595b4bf1d6300c0e90d131823fab6f4e55ebe64c29b5c19639d069"
CANONICAL_BINDINGS={(s,k):v for s,k,v in json.loads(r'''[["static_calls","CoreDamageSource.new",{"args":[],"cpp":"h.rule_create_damage_source({self})","emits_signals":[],"phase":"after_setup","ready_effect":"owned_source_only_no_scalar_read","restriction":"single_self_damage_source_assignment","result":"damage_source"}],["calls","gd_core/CoreItem.gd::dealEffectDamage",[{"args":["i64"],"result":"damage_result","cpp":"h.rule_deal_effect_damage_owned({self}, {arg0})","phase":"after_setup","dispatches":["character","opponent","onPreDealDamage_early","onPreDealDamage_late","onDealtDamage"]},{"args":["i64","event"],"result":"damage_result","cpp":"h.rule_deal_effect_damage_owned({self}, {arg0}, {arg1})","phase":"after_setup","dispatches":["character","opponent","onPreDealDamage_early","onPreDealDamage_late","onDealtDamage"]},{"args":["i64","null"],"result":"damage_result","cpp":"h.rule_deal_effect_damage_owned({self}, {arg0}, no_event)","phase":"after_setup","dispatches":["character","opponent","onPreDealDamage_early","onPreDealDamage_late","onDealtDamage"]},{"args":["i64","event","null"],"result":"damage_result","cpp":"h.rule_deal_effect_damage_owned({self}, {arg0}, {arg1})","phase":"after_setup","dispatches":["character","opponent","onPreDealDamage_early","onPreDealDamage_late","onDealtDamage"]},{"args":["i64","null","null"],"result":"damage_result","cpp":"h.rule_deal_effect_damage_owned({self}, {arg0}, no_event)","phase":"after_setup","dispatches":["character","opponent","onPreDealDamage_early","onPreDealDamage_late","onDealtDamage"]},{"args":["f64"],"result":"damage_result","cpp":"h.rule_deal_effect_damage_owned({self}, {arg0})","phase":"after_setup","dispatches":["character","opponent","onPreDealDamage_early","onPreDealDamage_late","onDealtDamage"]},{"args":["f64","event"],"result":"damage_result","cpp":"h.rule_deal_effect_damage_owned({self}, {arg0}, {arg1})","phase":"after_setup","dispatches":["character","opponent","onPreDealDamage_early","onPreDealDamage_late","onDealtDamage"]},{"args":["f64","null"],"result":"damage_result","cpp":"h.rule_deal_effect_damage_owned({self}, {arg0}, no_event)","phase":"after_setup","dispatches":["character","opponent","onPreDealDamage_early","onPreDealDamage_late","onDealtDamage"]},{"args":["f64","event","null"],"result":"damage_result","cpp":"h.rule_deal_effect_damage_owned({self}, {arg0}, {arg1})","phase":"after_setup","dispatches":["character","opponent","onPreDealDamage_early","onPreDealDamage_late","onDealtDamage"]},{"args":["f64","null","null"],"result":"damage_result","cpp":"h.rule_deal_effect_damage_owned({self}, {arg0}, no_event)","phase":"after_setup","dispatches":["character","opponent","onPreDealDamage_early","onPreDealDamage_late","onDealtDamage"]}]],["literal_methods","descriptor::getP",{"cpp":"h.template rule_descriptor_param<catalog::ParamKey::{key}>({recv})","keys":{"acc":"acc","accuracy":"accuracy","activations":"activations","advance":"advance","ampbonus":"ampbonus","attackspeed":"attackspeed","attackst":"attackst","bagweight":"bagweight","basecd":"basecd","blind":"blind","blind_self":"blind_self","block":"block","block2":"block2","blockbonus":"blockbonus","blockfactor":"blockfactor","blockfordam":"blockfordam","blockpercard":"blockpercard","blockperhealth":"blockperhealth","blockremoval":"blockremoval","blockt":"blockt","bonus_damblock":"bonus_damblock","bonuschance":"bonuschance","bonusdam":"bonusdam","bonusdur":"bonusdur","bonusspeed":"bonusspeed","bonusvalue":"bonusvalue","bookchance":"bookchance","buff":"buff","buffedcd":"buffedcd","buffedstam":"buffedstam","buffremoval":"buffremoval","buffs":"buffs","buffs2":"buffs2","buffs_amulet":"buffs_amulet","buffst":"buffst","buffsteal":"buffsteal","cards":"cards","cd":"cd","cdadvance":"cdadvance","cdadvance_base":"cdadvance_base","cdadvance_bonus":"cdadvance_bonus","cdincrease":"cdincrease","chance":"chance","chance_vamp":"chance_vamp","charges":"charges","cleanse":"cleanse","cleanses":"cleanses","cold":"cold","cold2":"cold2","coldonhit":"coldonhit","coldresist":"coldresist","coldt":"coldt","crit":"crit","critchance":"critchance","critdam":"critdam","crits":"crits","dam":"dam","dam_blind":"dam_blind","dam_empower":"dam_empower","dam_flat":"dam_flat","dam_perm":"dam_perm","dam_spikes":"dam_spikes","dam_temp":"dam_temp","dam_tile":"dam_tile","damagegain":"damagegain","damagereduction":"damagereduction","damblock":"damblock","damblock2":"damblock2","dambonus":"dambonus","dambuff":"dambuff","damfactor":"damfactor","damforpoison":"damforpoison","damincrease":"damincrease","dampercard":"dampercard","damperdebuff":"damperdebuff","damperheat":"damperheat","damperspike":"damperspike","damreduction":"damreduction","damresistance":"damresistance","damt":"damt","darkspeed":"darkspeed","debuffs":"debuffs","debufft":"debufft","delay":"delay","dmgreduction":"dmgreduction","dodge":"dodge","dur":"dur","dur_1":"dur_1","dur_base":"dur_base","dur_blind":"dur_blind","dur_bonus":"dur_bonus","dur_cold":"dur_cold","dur_dmgreduction":"dur_dmgreduction","dur_invu":"dur_invu","dur_rage":"dur_rage","dur_resist":"dur_resist","dur_self_stun":"dur_self_stun","dur_speed":"dur_speed","dur_stun":"dur_stun","dur_stun_amulet":"dur_stun_amulet","dur_stunself":"dur_stunself","dur_unhealing":"dur_unhealing","effects":"effects","empower":"empower","empower_holy":"empower_holy","empowerdam":"empowerdam","empowert":"empowert","fatigue":"fatigue","fatiguemana":"fatiguemana","fire":"fire","flatsteal":"flatsteal","foodspeed":"foodspeed","gain":"gain","gained":"gained","gempower":"gempower","gold":"gold","gold1":"gold1","gold2":"gold2","goldvalue":"goldvalue","hatch":"hatch","heal":"heal","heal_bonus":"heal_bonus","heal_dark":"heal_dark","heal_food":"heal_food","heal_regen":"heal_regen","healamp":"healamp","healingreduction":"healingreduction","healreduction":"healreduction","health":"health","healthamp":"healthamp","healthreduction":"healthreduction","healtht":"healtht","healtht_opp":"healtht_opp","heat":"heat","heat1":"heat1","heat2":"heat2","heatt":"heatt","heatt1":"heatt1","heatt2":"heatt2","heatt3":"heatt3","hits":"hits","insideitems":"insideitems","lifesteal":"lifesteal","lifesteal_factor":"lifesteal_factor","lifesteal_scaling":"lifesteal_scaling","lifesteal_weapon":"lifesteal_weapon","luck":"luck","luck2":"luck2","luckneeded":"luckneeded","luckt":"luckt","lucky":"lucky","mana":"mana","mana1":"mana1","mana2":"mana2","manacost":"manacost","manaforblock":"manaforblock","manaonhit":"manaonhit","manat":"manat","manat1":"manat1","manat2":"manat2","manat3":"manat3","max":"max","max1":"max1","max2":"max2","max_regen":"max_regen","maxblock":"maxblock","maxhealth":"maxhealth","maxhealth_base":"maxhealth_base","maxhealth_bonus":"maxhealth_bonus","maxhealth_item":"maxhealth_item","maxhealth_spell":"maxhealth_spell","maxhealth_use":"maxhealth_use","maxspeed":"maxspeed","maxspikes":"maxspikes","maxspikes_food":"maxspikes_food","maxstamina":"maxstamina","missdam":"missdam","num":"num","opphpt":"opphpt","ownhpt":"ownhpt","penalty":"penalty","petspeed":"petspeed","poison":"poison","poison2":"poison2","poisononhit":"poisononhit","poisonperspike":"poisonperspike","poisonpierce":"poisonpierce","poisont":"poisont","pos":"pos","potions":"potions","purge":"purge","ragedamreduction":"ragedamreduction","ragespeed":"ragespeed","reflect":"reflect","refund":"refund","refund_buffs":"refund_buffs","refund_stamina":"refund_stamina","regen":"regen","regen_holy":"regen_holy","regeneration":"regeneration","regent":"regent","reincarnate_health":"reincarnate_health","remove":"remove","resist":"resist","revealspeed":"revealspeed","round1":"round1","round2":"round2","sale":"sale","sales":"sales","scale1":"scale1","scale2":"scale2","scale3":"scale3","scale4":"scale4","selfdam":"selfdam","skillround":"skillround","slow":"slow","speed":"speed","speed2":"speed2","speed3":"speed3","speed_blind":"speed_blind","speed_cold":"speed_cold","speed_dark":"speed_dark","speed_rage":"speed_rage","speedbonus":"speedbonus","speedbuff":"speedbuff","speedincrease":"speedincrease","speedperspike":"speedperspike","speedreduction":"speedreduction","spikedam":"spikedam","spikes":"spikes","spikest":"spikest","stamina":"stamina","stamina2":"stamina2","staminacost":"staminacost","staminaregen":"staminaregen","staminat":"staminat","staminat1":"staminat1","staminat2":"staminat2","steal":"steal","time":"time","unhealing":"unhealing","unhealing2":"unhealing2","uniques":"uniques","uniquest":"uniquest","use":"use","used":"used","value":"value","vamp":"vamp","vampirism":"vampirism","vampirism2":"vampirism2","weight":"weight"},"phase":"after_setup","ready_effect":"readonly_no_dispatch","result":"f64"}]]''')}
DESCRIPTOR=json.loads(r'''{"common_lifecycle_owned":true,"cpp":"h.rule_item_descriptor(self)","do_not_reinitialize_in_ready":true,"field_id":"core_descriptor","phase":"after_setup","readonly":true,"storage":"base","type":"descriptor"}''')
RUNTIME_SHA="850d14676efdc5b17f2fc0d8bcac2c1e4a7cf9b40c456ff48c6d9d082adfda4e"
FROZEN['native_sim_cpp/static_v1/catalog/catalog.hpp']="eb01f0575a399b1bd64d28ac19e201f5e62fdaeb43bc1212d97bd04311a804e1"
for _owner in (ITEM,CORE):
    CANONICAL_BINDINGS[('calls',_owner+'::_readyInit')]={'args':[],'cpp':'h.rule_base_ready({self})','result':'void'}
FUNCTIONS+=[["native_sim_cpp/static_v1/generator/host_methods.inc", "void rule_base_ready(EntityId self)", "2430ad62bfd0578c982d9cddbc0d651c55541fee60eab1163e84fc88a389e0c9"], ["native_sim_cpp/static_v1/generator/host_methods.inc", "DamageId rule_create_damage_source(EntityId self)", "afecfba06ae36e97a911a9159b23655e7d2fd549be3a64ebebb1aadf795953f3"], ["native_sim_cpp/static_v1/generator/host_methods.inc", "DamageId rule_set_damage_source_item(DamageId handle,EntityId self)", "396896da283b92b27338a577292054f2a11c3dcbb956e6b98a89d1ab419323ad"]]


# Reviewed default dynamic result storage;bounded algorithms retained exactly.
FUNCTIONS += [('native_sim_cpp/static_v1/runtime/damage_runtime.hpp', 'class ResultPages', '53ab6673ea695138ddc91904471285e78741f02f1221ef09e090cc9820d9d630'), ('native_sim_cpp/static_v1/runtime/damage_runtime.hpp', 'template<> struct Pool<0>', 'ef7fd33ded98e2e2419bf2411478177e32c9675e04d1115bee47a71e17d7e91e'), ('native_sim_cpp/static_v1/runtime/damage_runtime.hpp', 'template<std::size_t Capacity=0> struct RuntimeState', '367834e2be1789cf2e064683d00fa35c70d03fb198789bf71987532e5e33de89')]
