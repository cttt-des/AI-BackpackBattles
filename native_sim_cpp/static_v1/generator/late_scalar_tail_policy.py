"""Two prepare-owned Null scalars; proof IR only, without runtime defaults."""
import copy,json
import frontend as F
import typed_pass as T
from late_prepare_policy import ProofInputs
from source_identifier_projection import cpp_function

SECTION='late_scalar_tail_initialization'
CORE='gd_core/CoreItem.gd'
EVER='gd_core_items/Exclusive/Everburning.gd'
LONG='gd_core_items/Exclusive/LongSpear.gd'
FIELDS={EVER:'numFlames',LONG:'blockRemoval'}
READERS={EVER:'doCooldownEffect',LONG:'onPreDealDamage_early'}
ASTS={EVER:'92221f455a85abcee15c1bea189844ff3266c7ed98f7de99c1021061afe97771',
      LONG:'7ad5457d6a7d59a60ae74b0fb5f65237635a07566041477d133c6b7c60411a3b'}
UNIVERSE='6cccf196a7abb1192a751f88e3da657d329ba30873c404d558b3aa84dc13fe0c'
OWNED=CORE+'::isOwnedByOpponent'
OWNED_BINDING={'args':[],'cpp':'h.rule_base_is_owned_by_opponent({self})','result':'bool'}
BINDINGS={OWNED:OWNED_BINDING,
 CORE+'::prepare':{'args':[],'cpp':'h.rule_base_prepare({self})','dispatches':['cacheAffectedItemsForCombat','onPrepare'],'result':'void'},
 'gd_core_items/Item.gd::countAllInInventoryOfType':{'args':['descriptor'],'cpp':'h.rule_item_count_all_descriptor_items({self}, {arg0})','result':'i64','phase':'after_setup','emits_signals':[],'dispatches':['isOwnedByOpponent']},
 'gd_core_items/Item.gd::getAllInInventoryOfType':{'args':['descriptor'],'cpp':'h.rule_item_all_descriptor_items({self}, {arg0})','result':'item_array','phase':'after_setup','emits_signals':[],'dispatches':['isOwnedByOpponent']}}
FUNCTIONS=(
 ('native_sim_cpp/static_v1/generator/host_methods.inc','bool rule_base_is_owned_by_opponent(EntityId self) const'),
 ('native_sim_cpp/static_v1/generator/prepare_dispatch_atoms.inc','void rule_base_prepare(EntityId self)'),
 ('native_sim_cpp/static_v1/runtime/core_lifecycle.inc','void item_prepare(EntityId id)'),
 ('native_sim_cpp/static_v1/generator/host_methods.inc','void rule_prepare(EntityId self)'),
 ('native_sim_cpp/static_v1/generator/host_methods.inc','template<class Function> void rule_gems(EntityId self,Function fn)'),
 ('native_sim_cpp/static_v1/runtime/startup_runtime.hpp','template<class Host> Status prepare_items(Host& h)'),
 ('native_sim_cpp/static_v1/runtime/startup_runtime.hpp','template<class Host> Status activate_begin(Host& h)'),
 ('native_sim_cpp/static_v1/runtime/startup_runtime.hpp','template<class Host> Status prepare_common_item(Host& h, EntityId id)'))
FILES=tuple('native_sim_cpp/'+x for x in (
 'static_v1/generator/late_scalar_tail_policy.py','static_v1/generator/state_layout.py','static_v1/generator/compile_rules.py',
 'static_v1/generator/descriptor_inventory_atoms.inc','static_v1/generator/inventory_atoms.inc',
 'versions/1.1.10/gen/shards/shard_00.cpp','versions/1.1.10/gen/shards/shard_02.cpp'))

def digest(v):
    return F.sha(json.dumps(F.serialize(v),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def fail(message):raise T.Unsupported(SECTION,message)

def make_policy(program,contract):
    if digest({src:F.sha(text.encode()) for src,text in program.sources.items()})!=UNIVERSE:
        fail('frozen complete Source universe changed')
    if contract.get('entry_points',{}).get('prepare')!={'args':[],'result':'void'}:
        fail('actual outer prepare entry signature differs')
    leaves={}
    for leaf,field in FIELDS.items():
        expected=[leaf]+(['gd_core_items/Weapon.gd'] if leaf==LONG else [])+['gd_core_items/Item.gd',CORE]
        if program.lineage(leaf)!=expected or digest(program.classes[leaf].decl)!=ASTS[leaf]:
            fail('complete actual leaf AST/MRO differs:'+leaf)
        owner,decl=program.fields(leaf)[field]
        if owner!=leaf or decl.init is not None or decl.type_ann is not None:
            fail('actual unannotated Source Null field differs:'+field)
        methods={leaf+'::'+fn.name for fn in program.classes[leaf].decl.funcs}
        for section in ('calls','literal_methods','entries','entry_points','helper_signatures'):
            for key,rows in contract.get(section,{}).items():
                for row in rows if isinstance(rows,list) else [rows]:
                    if key in methods or isinstance(row,dict) and (
                        row.get('source_method') in methods or row.get('owner')==leaf and
                        leaf+'::'+row.get('method',key.rsplit('::',1)[-1]) in methods):
                        fail('owned method must retain actual Source lowering:'+section+':'+key)
        if any(leaf+'::'+decl.name in contract.get('fields',{}) for decl in program.classes[leaf].decl.vars):
            fail('owned state must retain canonical generated storage:'+leaf)
        # No opaque Host expression can read or write the deferred slot.
        for section in ('calls','attributes','literal_methods','literal_calls','helper_signatures','entries'):
            for key,row in contract.get(section,{}).items():
                if field in json.dumps(row):fail('external Host access to deferred field:'+key)
        leaves[leaf]=dict(deferred_fields=[leaf+'::'+field],reader=READERS[leaf],lineage=expected,
            complete_leaf_ast_sha256=ASTS[leaf],proof_patch_keys=[OWNED] if leaf==EVER else [])
    actual,fn=program.method(CORE,'isOwnedByOpponent')
    if actual!=CORE or digest(fn)!='3c880af81fde5a0096a109b66e677df28b7f96ace12a9cac71d0053661e63633':
        fail('actual owner-type equality getter changed')
    overrides=sorted(owner for owner,info in program.classes.items()
        if any(fn.name=='isOwnedByOpponent' for fn in info.decl.funcs))
    if (overrides!=[CORE,'gd_core_items/Gems/Gem.gd'] or
        any(program.method(leaf,'isOwnedByOpponent')[0]!=CORE for leaf in FIELDS) or
        any(contract.get('calls',{}).get(k)!=v for k,v in BINDINGS.items())):
        fail('Source getter override or exact Host binding differs')
    return dict(enabled=True,domain='exact159_261_ready_then_actual_prepare',source_universe_sha256=UNIVERSE,
        leaves=leaves,bindings=copy.deepcopy(BINDINGS),outer_prepare_entry={'args':[],'result':'void'},
        primitive_files=[dict(path=p,sha256=F.sha((F.ROOT/p).read_bytes())) for p in FILES],
        functions=[dict(path=p,marker=m,sha256=F.sha(cpp_function(p,m).encode())) for p,m in FUNCTIONS],
        proof='Source Null remains uninitialized until the real prepare assignment. Existing definite-assignment/live-listener proof checks ready,prepare and repeat prepare. Only159 proof copies mark its real owner-type equality getter signal-free;no runtime body,scalar default,dispatch or effect is removed.261 needs no metadata patch. Gem preparation finishes each parent before activation as the existing PoisonSpear boundary.')

def authenticate(program,contract,leaf):
    policy=contract.get(SECTION,{})
    if leaf not in FIELDS or policy.get('enabled') is not True:return None
    if policy!=make_policy(program,contract):fail('complete prepare Source/primitive proof differs')
    return policy['leaves'][leaf]

def proof_inputs(program,contract,leaf,ready,methods,resolve_entry,*,prepare,callbacks=None):
    policy=authenticate(program,contract,leaf)
    if policy is None:fail('exact Source prepare policy required')
    originals=[r for r in methods if r.get('leaf')==leaf];index={r['cpp_name']:r for r in originals}
    for entry,name in ((ready,'_readyInit'),(prepare,'onPrepare')):
        if entry is None or entry.get('owner')!=leaf or entry.get('name')!=name or index.get(entry['cpp_name']) is not entry:
            fail('not the compiled actual '+name)
    cloned=copy.deepcopy(originals);copied={r['cpp_name']:r for r in cloned};patched=0
    def walk(v):
        nonlocal patched
        if isinstance(v,T.Value):
            if v.op=='call' and v.data.get('key') in policy['proof_patch_keys']:
                if v.data['binding']!=OWNED_BINDING:fail('IR getter binding differs')
                v.data['binding']=dict(v.data['binding'],emits_signals=[]);patched+=1
            for x in v.children:walk(x)
        elif isinstance(v,dict):
            for x in v.values():walk(x)
        elif isinstance(v,(list,tuple)):
            for x in v:walk(x)
    for ir in cloned:walk(ir['body'])
    def resolved(name):
        target=resolve_entry(name)
        if target is None or target.get('leaf')!=leaf or target['cpp_name'] not in copied:
            fail('missing precompiled actual entry:'+name)
        return copied[target['cpp_name']]
    return ProofInputs(copied[ready['cpp_name']],cloned,copied[prepare['cpp_name']],resolved,
        {k:copy.deepcopy(r) for k,r in (callbacks or {}).items() if r.get('leaf',leaf)==leaf},
        tuple(policy['deferred_fields']),dict(leaf=leaf,policy_sha256=digest(contract[SECTION]),proof_only=True,
        patched_owner_getter_calls=patched,runtime_initialization_added=False,native_admission=False,
        sequence=['ready','prepare_with_ready_listeners','repeat_prepare_with_live_listeners']))
