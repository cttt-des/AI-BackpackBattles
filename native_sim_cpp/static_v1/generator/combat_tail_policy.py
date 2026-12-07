"""Two exact common atoms;no leaf rewrite or arbitrary damage-type indexing."""
import copy
import json
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

POLICY='combat_tail_consumers'
CORE='gd_core/CoreItem.gd'
CHAR='gd_core/CoreCharacter.gd'
STONE='gd_core_items/Exclusive/StoneShoes.gd'
RIB='gd_core_items/RibSawBlade.gd'
KATANA='gd_core_items/Exclusive/Katana.gd'
SOURCE_HASHES={STONE:'0ef7435210b64e5cbf0b2f8f0d4c7bae88bf2c36558f3c31e66ce1a8add67187',
    RIB:'117b1383c7c99d935d2c382046a116e7a153e29555719689890c9582d1233666',
    KATANA:'2ed3d48d077685941d686abf76b68618ac1840d02b9d01c013683a7db507cdbb'}
BINDINGS={
    'character::changeTypedDamageFactor':{'args':['i64','f64'],'result':'void',
        'cpp':'h.rule_combat_tail_ranged_factor({recv}, {arg0}, {arg1})',
        'phase':'after_setup','emits_signals':[]},
    'item::purgeDamage':{'args':['f64'],'result':'void',
        'cpp':'h.rule_combat_tail_purge_damage({recv}, {arg0})',
        'phase':'after_setup','emits_signals':[]}}
NAMES={'changeTypedDamageFactor','purgeDamage'}
LINEAGES={STONE:[STONE,'gd_core_items/Item.gd',CORE],
    RIB:[RIB,'gd_core_items/Weapon.gd','gd_core_items/Item.gd',CORE],
    KATANA:[KATANA,RIB,'gd_core_items/Weapon.gd','gd_core_items/Item.gd',CORE]}
FILES=tuple('native_sim_cpp/'+p for p in (
    'static_v1/generator/combat_tail_atoms.inc','static_v1/generator/shared_scalar_tail_atoms.inc',
    'static_v1/generator/services_atoms.inc','static_v1/runtime/battle_state.hpp',
    'static_v1/runtime/core_runtime.hpp','static_v1/runtime/core_lifecycle.inc',
    'static_v1/runtime/numeric.hpp','static_v1/runtime/visual_runtime.hpp',
    'static_v1/runtime/rng.hpp','stage0/rng.hpp',
    'versions/1.1.10/engine_wrapper.cpp','versions/1.1.10/gd_rt.cpp',
    'versions/1.1.10/gen/shards/shard_00.cpp','versions/1.1.10/gen/shards/shard_02.cpp',
    'versions/1.1.10/gen/shards/shard_03.cpp',
    'versions/1.1.10/gen/shards/shard_04.cpp','versions/1.1.10/gen/shards/shard_05.cpp',
    'versions/1.1.10/gen/shards/shard_09.cpp','versions/1.1.10/gen/shards/shard_14.cpp'))
FUNCTIONS=(('native_sim_cpp/static_v1/generator/host_methods.inc','EntityId rule_base_character(EntityId self)'),
    ('native_sim_cpp/static_v1/generator/host_methods.inc','EntityId rule_base_opponent(EntityId self)'),
    ('native_sim_cpp/static_v1/generator/host_methods.inc','EntityId rule_character(EntityId self)'),
    ('native_sim_cpp/static_v1/generator/host_methods.inc','EntityId rule_opponent(EntityId self)'))
DEPENDENCIES={CHAR:('changeTypedDamageFactor','changeEffectDamageFactor','cleanse','_init'),
    CORE:('purgeDamage','character','opponent','spawnLabel','setup'),
    'gd_core_items/Gems/Gem.gd':('character',),
    'gd_core/CoreDamageSource.gd':('hasType',),
    'gd_core/CoreCombatLog.gd':('snapshotItemTooltipStat','snapshotCharacterStat'),
    'gd_core/CoreHooks.gd':('snapshotItemTooltipStat','snapshotCharacterStat','spawnLabelOnItem')}

def digest(value):
    return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def nodes(program):
    for owner,expected in SOURCE_HASHES.items():
        if (owner not in program.classes or program.classes[owner].source!=owner or
            F.sha(program.sources[owner].encode())!=expected or program.lineage(owner)!=LINEAGES[owner]):
            raise T.Unsupported(POLICY,'actual full consumer Source/MRO differs:'+owner)
    if program.by_name.get('CoreDamageSource')!='gd_core/CoreDamageSource.gd':
        raise T.Unsupported(POLICY,'CoreDamageSource class identity changed')
    result={}
    for owner,method,name in ((STONE,'onDamaged','changeTypedDamageFactor'),
        (STONE,'onBuffTimeout','changeTypedDamageFactor'),(RIB,'onPreDealDamage_early','purgeDamage')):
        actual,fn=program.method(owner,method)
        found=[n for n,_,_ in F.walk(fn.body) if type(n).__name__=='CallExpr' and
            type(n.callee).__name__=='AttrExpr' and n.callee.attr==name]
        if actual!=owner or len(found)!=1:
            raise T.Unsupported(POLICY,'one actual common call required:'+method)
        node=found[0]
        if owner==STONE:
            if (type(node.callee.recv).__name__!='CallExpr' or
                type(node.callee.recv.callee).__name__!='IdentExpr' or
                F.symbol_path(node.callee.recv.callee)!='opponent' or node.callee.recv.args or
                len(node.args)!=2 or F.symbol_path(node.args[0])!='CoreDamageSource.Type.Ranged' or
                program.method(owner,'opponent')[0]!=CORE):
                raise T.Unsupported(POLICY,'actual opponent/Int Ranged call required')
        elif F.symbol_path(node.callee.recv)!='weapon' or len(node.args)!=1 or F.symbol_path(node.args[0])!='removeDam':
            raise T.Unsupported(POLICY,'actual RibSaw live foreach receiver/amount required')
        for spelling in ('self','opponent','CoreDamageSource',*NAMES):
            if spelling in program.fields(owner):raise T.Unsupported(POLICY,'consumer receiver shadowed:'+spelling)
        result[owner+'::'+method]=node
    return result

def make_policy(program,contract):
    selected=nodes(program)
    for key,binding in BINDINGS.items():
        if contract.get('calls',{}).get(key)!=binding:
            raise T.Unsupported(POLICY,'exact scalar binding differs:'+key)
    # All owned fields,including unused/cold vars and inherited Katana state,
    # remain canonical generated state. Re-making this policy cannot bless a
    # Main field/template injection that skips ready/super computations.
    declared={owner:{fn.name for fn in program.classes[owner].decl.funcs}
        for owner in SOURCE_HASHES}
    owned_methods={owner+'::'+method for owner,names in declared.items()for method in names}
    for section in ('entry_points','entries','helper_signatures','calls','literal_methods'):
        for key,rows in contract.get(section,{}).items():
            rows=rows if isinstance(rows,list)else[rows]
            if key in owned_methods or any(isinstance(row,dict)and(
                row.get('source_method')in owned_methods or
                row.get('owner')in declared and
                row.get('method',key.rsplit('::',1)[-1])in declared[row['owner']])for row in rows):
                raise T.Unsupported(POLICY,'consumer methods must retain actual Source lowering:'+section+':'+key)
    for owner in SOURCE_HASHES:
        for field in program.classes[owner].decl.vars:
            key=owner+'::'+field.name
            if key in contract.get('fields',{}):
                raise T.Unsupported(POLICY,'owned field must remain canonical generated state:'+key)
    runtime=json.loads(F.RUNTIME.read_bytes())['items']
    for owner,ids in ((STONE,[445]),(RIB,[374]),(KATANA,[243])):
        if [i for i,r in enumerate(runtime.values()) if r['script'].removeprefix('res://')==owner]!=ids:
            raise T.Unsupported(POLICY,'registry consumer identity differs')
    if sorted(c for c in program.classes if RIB in program.lineage(c))!=sorted([RIB,KATANA]):
        raise T.Unsupported(POLICY,'RibSaw descendant/inner-class set differs')
    methods={}
    for owner,names in DEPENDENCIES.items():
        for method in names:
            found=program.method(owner,method)
            if found is None:raise T.Unsupported(POLICY,'Source dependency missing:'+method)
            actual,fn=found
            methods[owner+'::'+method]={'owner':actual,'ast_sha256':digest(fn)}
    keys=(*BINDINGS,CORE+'::opponent')
    return {'enabled':True,'domain':'exact_stone_ranged_and_ribsaw_katana_purge_float',
        'source_universe_sha256':digest({src:F.sha(text.encode())for src,text in program.sources.items()}),
        'nodes':{key:digest(n)for key,n in selected.items()},'lineages':copy.deepcopy(LINEAGES),
        'methods':methods,'bindings':copy.deepcopy(BINDINGS),
        'source_bindings':copy.deepcopy({k:contract.get('source_bindings',{}).get(k)for k in keys}),
        'dependencies':copy.deepcopy({k:contract.get('source_bindings',{}).get(k)for k in contract.get('source_bindings',{})
            if k in [o+'::'+m for o,names in DEPENDENCIES.items()for m in names]}),
        'primitive_files':[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in FILES],
        'functions':[{'path':p,'marker':m,'sha256':F.sha(cpp_function(p,m).encode())}for p,m in FUNCTIONS],
        'proof':'Ranged key1 and Float amount only;no arbitrary Dict index. Source universe binds all overrides/writers and installed empty hooks. Character snapshot loop is readonly Int/identity/getter work with no FP/RNG/signal/observable write in sealed CABI,as existing Effect bridge. Purge keeps original Float min/positive branch and removable/min/max write order,2 real virtual character snapshots,negative argument and real label/RNG. Its two label coordinates are consumed through volatile F64 without new arithmetic/conversion/draw,so inlining cannot erase the frozen cross-TU Float-return RNG work. This is the new purge bridge only,not a claim about every existing/PGO caller. Source leaves/super/actor calls remain generated.'}

def validate(program,contract):
    policy=contract.get(POLICY,{})
    if policy.get('enabled')is not True or policy!=make_policy(program,contract):
        raise T.Unsupported(POLICY,'complete combat-tail Source/primitive proof missing or changed')

def lower(lowerer,node,path):
    kind=type(node).__name__;name=None
    if kind=='SuperCallExpr' and node.method in NAMES:name=node.method
    elif kind=='CallExpr':
        if type(node.callee).__name__=='IdentExpr' and node.callee.name in NAMES:name=node.callee.name
        elif type(node.callee).__name__=='AttrExpr' and node.callee.attr in NAMES:name=node.callee.attr
    if name is None:return None
    ranged=name=='changeTypedDamageFactor'
    owner=STONE if ranged else RIB
    methods=('onDamaged','onBuffTimeout')if ranged else('onPreDealDamage_early',)
    leaves=(STONE,)if ranged else(RIB,KATANA)
    if (lowerer.owner!=owner or lowerer.leaf not in leaves or lowerer.current_method not in methods or
        kind!='CallExpr' or type(node.callee).__name__!='AttrExpr'):
        raise T.Unsupported(path,'common combat call is limited to exact Source owner/leaf/method')
    forbidden={'self','opponent','CoreDamageSource','damReduction','removeDam',*NAMES}
    if forbidden&set(lowerer.locals):raise T.Unsupported(path,'actor/amount/class receiver is shadowed')
    if not getattr(lowerer.session,'_combat_tail_authenticated',False):
        validate(lowerer.program,lowerer.contract)
        lowerer.session._combat_tail_authenticated=True
    if nodes(lowerer.program)[owner+'::'+lowerer.current_method]is not node:
        raise T.Unsupported(path,'cloned/new call is not the actual Source expression')
    receiver=lowerer.expr(node.callee.recv,path+'.recv')
    values=[lowerer.expr(arg,path+'.args['+str(i)+']')for i,arg in enumerate(node.args)]
    key='character::changeTypedDamageFactor'if ranged else'item::purgeDamage'
    binding=BINDINGS[key]
    if receiver.type!=('character'if ranged else'item')or [v.type for v in values]!=binding['args']:
        raise T.Unsupported(path,'actual nullable actor and Float amount transport required')
    if ranged:
        if (receiver.op!='call' or receiver.children or receiver.data.get('key')!=CORE+'::opponent' or
            receiver.data.get('binding')!=lowerer.contract['calls'][CORE+'::opponent'] or
            values[0].op!='literal' or values[0].data!=1):
            raise T.Unsupported(path,'actual live opponent and Int1 required')
    elif receiver.op!='local' or receiver.data!='weapon' or lowerer.locals.get('weapon')!='item':
        raise T.Unsupported(path,'actual foreach weapon local required')
    value=values[-1]
    if ranged and lowerer.current_method=='onDamaged':
        if value.op!='unary' or value.data!='-':
            raise T.Unsupported(path,'actual negative reduction required')
        value=value.children[0]
    field=owner+'::'+('damReduction'if ranged else'removeDam')
    if not lowerer.session.automatic_scalar_state:
        raise T.Unsupported(path,'amount requires canonical generated state')
    canonical=lowerer.session.scalar_binding(lowerer.leaf,field)
    if (value.op!='field' or value.data!=field or canonical.get('type')!='f64' or
        lowerer.used_fields.get(field)!=canonical):
        raise T.Unsupported(path,'actual canonical Float amount field required')
    lowerer.session.require_host_dependencies(lowerer.leaf,key,binding)
    lowerer.require_phase(binding,path)
    return T.Value('void','call',[receiver,*values],{'key':key,'receiver':True,'binding':binding})
