"""Exact omitted-own-Source damage getter;no general getMinDamage API."""
import json
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

SECTION='dark_lantern_min_damage'
OWNER='gd_core_items/Exclusive/DarkLantern.gd'
CORE='gd_core/CoreItem.gd'
METHOD='onReincarnate'
ATOMS='native_sim_cpp/static_v1/generator/dark_lantern_damage_atoms.inc'
RUNTIME='native_sim_cpp/static_v1/runtime/damage_runtime.hpp'
BINDING={'args':[],'result':'i64','cpp':'h.rule_dark_lantern_min_damage({self})',
         'phase':'after_setup','ready_effect':'readonly_no_dispatch','emits_signals':[]}

def digest(value):
    return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def owned(program,owner,name):
    row=program.method(owner,name)
    if row is None or row[0]!=owner:raise T.Unsupported(SECTION,'exact Source owner changed:'+name)
    return row[1]

def make_policy(program,contract):
    fn=owned(program,OWNER,METHOD)
    calls=[n for n,_,_ in F.walk(fn) if type(n).__name__=='CallExpr' and F.symbol_path(n.callee)=='getMinDamage']
    if len(calls)!=1 or calls[0].args:raise T.Unsupported(SECTION,'one actual omitted-own-Source getter required')
    for name in ('character','hasCharacter','canBeEmpowered','isWeapon','canDamage','getMinDamage','getTypedDamageFactor'):
        if program.method(OWNER,name)[0]!=CORE:raise T.Unsupported(SECTION,'Dark getter dependency override:'+name)
    ready=owned(program,OWNER,'_readyInit')
    factories=[n for n,_,_ in F.walk(ready) if type(n).__name__=='CallExpr' and F.symbol_path(n.callee)=='CoreDamageSource.new']
    if len(factories)!=1:raise T.Unsupported(SECTION,'one real ready-owned Source factory required')
    runtime=json.loads(F.RUNTIME.read_bytes());meta=list(runtime['items'].values())[123]
    if meta['script'].removeprefix('res://')!=OWNER:raise T.Unsupported(SECTION,'actual kind123 changed')
    # Source hasCharacter is placed&&nonnull character_;the same CABI setup
    # proof is already used by the existing getSpeed/advanceSeconds bridge.
    setup_proof='native_sim_cpp/static_v1/generator/cooldown_more_atoms_contract.json'
    refs=(ATOMS,'native_sim_cpp/static_v1/runtime/numeric.hpp',
          'native_sim_cpp/static_v1/runtime/battle_state.hpp',
          'native_sim_cpp/static_v1/runtime/lifecycle.hpp',
          'native_sim_cpp/static_v1/kernel_api.cpp',
          'native_sim_cpp/versions/1.1.10/engine_wrapper.cpp',setup_proof)
    markers=((RUNTIME,'std::int64_t item_damage_bound_with_character(Host& h,EntityId id,const Source& s,bool high) {'),
             (RUNTIME,'template<class Host> std::int64_t item_damage_bound(Host& h,EntityId id,const Source& s,bool high) {'),
             ('native_sim_cpp/static_v1/generator/host_methods.inc','DamageId rule_create_damage_source(EntityId self) {'),
             ('native_sim_cpp/static_v1/generator/host_methods.inc','DamageId rule_set_damage_source_item(DamageId handle,EntityId self) {'))
    return {'enabled':True,'domain':'exact_dark_lantern_own_source_min_bound','kind':123,
            'source_universe_sha256':digest({name:F.sha(text.encode()) for name,text in program.sources.items()}),
            'lineage':program.lineage(OWNER),'method_ast_sha256':digest(fn),
            'expression_ast_sha256':digest(calls[0]),'ready_ast_sha256':digest(ready),
            'source_methods':{CORE+'::'+name:digest(owned(program,CORE,name)) for name in
                ('getMinDamage','hasCharacter','canBeEmpowered','isWeapon','canDamage','getTypedDamageFactor','character')},
            'descriptor':meta['descr'],'binding':BINDING,
            'source_field':contract.get('fields',{}).get(CORE+'::damageSource'),
            'factory_binding':contract.get('static_calls',{}).get('CoreDamageSource.new'),
            'set_item_binding':contract.get('calls',{}).get('damage_source::setItem'),
            'refs':[{'path':name,'sha256':F.sha((F.ROOT/name).read_bytes())} for name in refs],
            'runtime_functions':[{'path':path,'marker':marker,'sha256':F.sha(cpp_function(path,marker).encode())} for path,marker in markers],
            'proof':'Only actual DarkLantern onReincarnate bare zeroarg call. Source ownership is the existing single ready-owned damageSource;live overrides/bonuses/factors/type order retained. Core character/canBeEmpowered/isWeapon dependencies are actual inherited methods. All CABI setup objects have nonnull character_;therefore hasCharacter equals placed,including an unplaced nongem script constructed in a socket. Placed reuses existing damage bound with compile-time Character=true;unplaced skips exactly character empower/type-factor work with Character=false. Old four-argument damage-bound interface stays Character=true. No arbitrary getter receiver,explicit Source argument,handwritten leaf or always-placed assumption.'}

def validate(program,contract):
    expected=make_policy(program,contract)
    actual=contract.get(SECTION)
    # Compiler deterministically installs only this accessor on base fields.
    if actual and isinstance(actual.get('source_field'),dict) and actual['source_field']!=expected['source_field']:
        expanded=dict(actual['source_field'],cpp='h.template field<Field::damage_source>(self)')
        if expected['source_field']==expanded:expected['source_field']=actual['source_field']
    if actual!=expected:raise T.Unsupported(SECTION,'complete Dark omitted-Source getter proof changed')

def lower(lowerer,node,path):
    if (lowerer.contract.get(SECTION,{}).get('enabled') is not True or
        lowerer.owner!=OWNER or lowerer.leaf!=OWNER or lowerer.current_method!=METHOD or
        type(node).__name__!='CallExpr' or F.symbol_path(node.callee)!='getMinDamage'):
        return None
    validate(lowerer.program,lowerer.contract)
    fn=owned(lowerer.program,OWNER,METHOD)
    if (node.args or 'getMinDamage' in lowerer.locals or
        not any(n is node for n,_,_ in F.walk(fn)) or
        digest(node)!=lowerer.contract[SECTION]['expression_ast_sha256']):
        raise T.Unsupported(path,'Dark getter requires its actual unshadowed omitted-Source call')
    lowerer.require_phase(BINDING,path);lowerer.session.host_calls.add('projection::dark_min_damage')
    return T.Value('i64','call',[],{'key':'projection::dark_min_damage','receiver':False,'binding':BINDING})
