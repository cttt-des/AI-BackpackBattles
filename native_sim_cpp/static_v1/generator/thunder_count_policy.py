"""Exact470 cached-cell producer + two complete Nullable-index consumers.

No ordinary ItemIndexDict read or Nullable numeric family is introduced.
Root owns source_item_dict_policy/Compiler/typed_pass/Host integration.
"""
import copy
import json
from pathlib import Path
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

POLICY='thunder_count_consumers'
OWNER='gd_core_items/Exclusive/ThunderDrake.gd'
CORE='gd_core/CoreItem.gd'
GRID='gd_core/CoreGrid.gd'
UTIL='gd_core/CoreUtil.gd'
CONST='gd_core/CoreConst.gd'
FIELD=OWNER+'::lightningMultiplicity'
FAMILY='item_index_dict'
METHOD='countItemsInAffectedCells_cached'
UNIVERSE='6cccf196a7abb1192a751f88e3da657d329ba30873c404d558b3aa84dc13fe0c'
SOURCES={OWNER:'757503673d68bbd4f72ae548b3b8904a68976ca4bfe453547a956ba145dbcd12',
 CORE:'c7bd691b0e9236455b3567ce7287765d85e00f66b9bdcb20787759ead8f2277e',
 GRID:'7a5b537c596f871fbc9bae325ba3f649c741b23608ee9289344624b798b8b8e3',
 UTIL:'e922b4cf8014763995f714636f4f4f579b53d34d73241c4fc5a58987610b450e',
 CONST:'a63c014e399b875d9b947477326d04badf69c570936b34918346aade2ec1d606'}
DECLS={OWNER:'e20413f6f6577b32da34b180596534260f7b1c9b9a73dcd6b093ef0a7fef337e',
 CORE:'4707dc95d98f6a6a9045cfbcd87acc872f2d85ee57e11275af57dad9fb0f2b23',
 GRID:'acd2ce25c7d748bb5b42816a69dcdceca7772812aa18e195c800e7df414177da',
 UTIL:'1462006985876b8dbdec3aec7a0557ad27e99ff31c90cd1572f53203ca55f522',
 CONST:'dfd5ae7bfcccdd77cdc4de8013902d3aab81bc40608ca8d641ddd9a21cf77bc2'}
DECLARATIONS={'addSpeed':[CORE],'reduceSpeed':[CORE],'countItemsInCells':[GRID],
 METHOD:[CORE],'character':[CORE,'gd_core_items/Gems/Gem.gd']}
FROZEN={
 'native_sim_cpp/versions/1.1.10/engine_wrapper.cpp':'e79389c751de59867441d19ef42c54cf67b4f00c38f34d5929f8c2bea5c0fac5',
 'native_sim_cpp/versions/1.1.10/gd_rt.hpp':'06fa03f13b844179debf66160dae988a4632b3a8f1dbd256204ddb8561b357f1',
 'native_sim_cpp/versions/1.1.10/gd_rt.cpp':'4b1ed4ea1fff8b3fd4d4d9d20fcb95ff7bf50f7ee5da2dfe422ed3aa86e76167',
 'native_sim_cpp/versions/1.1.10/native_resolved_dispatch.hpp':'db355016294525f370993ec1c76ed8dfce6955e66f244808c5c94a707c3729bb',
 'native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp':'1861ed466b996863cb8bceff4b51b54002ff570adde15d750a15c1d3d4cb927b',
 'native_sim_cpp/versions/1.1.10/gen/shards/shard_03.cpp':'963429b82c200074fbb0bee67c81b27890f500c65358f91821bdfa0f94a3f42b',
 'native_sim_cpp/versions/1.1.10/gen/shards/shard_05.cpp':'7b36453e0df25ecd6e9c16e03fc5b425468c56986f7ec6eb76e69e7546cbb325',
 'native_sim_cpp/versions/1.1.10/gen/shards/shard_10.cpp':'996b0d01c231d6a1d3021d9bb07f3a7fb89cf8551cd58840b3672114c3c38d8e',
 'native_sim_cpp/versions/1.1.10/gen/shards/shard_13.cpp':'6a4d15be2fa0fca35e5117b5272988d144b5afb554ee95be6372b407cf666194',
 'native_sim_cpp/versions/1.1.10/gen/shards/shard_14.cpp':'ee260132972412b206dc456ea5ab6522c72dd887c1020017e22d2f76a9bdcbe3'}
BINDING_HASHES={CORE+'::addSpeed':'a54384e6b443cef79c0c92bbbf30858373e522a394816602fbe9a6ac5eaaf1de',
 CORE+'::reduceSpeed':'d1ba6c3049775f0dda1afe12bc1ea637f027c5df623f849c6591d5b8d48f2537',
 'item::addSpeed':'d7290be13cc47785a54a01c907baf54c9be69cbe539d3e83d3f4aa10d3204842',
 'item::reduceSpeed':'ec60190b59fb43d485340da9c1a9438be907536f8c5a360cc93c1fd519d645b3',
 CORE+'::character':'6c2acf0fcc8f7696cf3e02119c7ff935a61a90fa7e0a6015cc5ffc7f114b92de',
 CORE+'::getAffectedItems':'e474621ce1ffb45f8e48d15f29e102991aa43edba3c487ad5d3930ed74bb3a32'}
SPEED_FIELD={'common_lifecycle_owned':True,'cpp':'h.state().item(self).speed_scale',
 'do_not_reinitialize_in_ready':True,'field_id':'core_speedScale',
 'proposal_sha256':'c9d2c23ef3647a2f514194ea03969c6f2cfb85d4205f68785539e4ca041c604b',
 'source_annotation':'float','source_initializer_ast':{'kind':'float','node':'LitExpr','val':0.0},
 'storage':'base','type':'f64'}
FILES=tuple('native_sim_cpp/'+p for p in (
 'static_v1/generator/thunder_count_atoms.inc','static_v1/generator/typed_dicts.hpp',
 'static_v1/generator/dict_atoms.inc','static_v1/generator/typed_arrays.hpp',
 'static_v1/generator/source_item_dict_policy.py','static_v1/generator/state_layout.py',
 'static_v1/generator/typed_pass.py','static_v1/generator/mr_struggles_policy.py',
 'static_v1/generator/gem_base.inc','static_v1/generator/scalar_common_atoms.inc',
 'static_v1/generator/host_methods.inc','static_v1/generator/prepare_dispatch_atoms.inc',
 'static_v1/runtime/core_runtime.hpp','static_v1/runtime/core_lifecycle.inc',
 'static_v1/runtime/geometry_runtime.hpp','static_v1/runtime/lifecycle.hpp',
 'static_v1/runtime/input_view.hpp','static_v1/runtime/battle_state.hpp',
 'static_v1/runtime/affected_array_cache.hpp',
 'static_v1/runtime/numeric.hpp','static_v1/catalog/catalog.hpp',
 'versions/1.1.10/engine_wrapper.cpp','versions/1.1.10/gd_rt.hpp',
 'versions/1.1.10/gd_rt.cpp','versions/1.1.10/native_resolved_dispatch.hpp',
 'versions/1.1.10/gen/shards/shard_00.cpp','versions/1.1.10/gen/shards/shard_03.cpp',
 'versions/1.1.10/gen/shards/shard_05.cpp','versions/1.1.10/gen/shards/shard_10.cpp',
 'versions/1.1.10/gen/shards/shard_13.cpp','versions/1.1.10/gen/shards/shard_14.cpp'))
DEPS={CORE:(METHOD,'getOwnOrPlayerInventory','getAffectedCellsInInventory_cached',
 'cacheAffectedCells','cacheAffectedItemsForCombat','getAffectedItems','onItemAdded',
 'isItemAffected','addSpeed','reduceSpeed','character','getAffectedCells_noRotate'),
 GRID:('countItemsInCells','addItem','addItemCells','getItemsInCells'),
 UTIL:('dictAdd',),'gd_core/CoreCombatLog.gd':('snapshotItemTooltipStat',),
 'gd_core/CoreHooks.gd':('snapshotItemTooltipStat',),'gd_core_items/Gems/Gem.gd':('character',)}
COMPONENT_SLICES=tuple(('native_sim_cpp/static_v1/generator/dict_atoms.inc',m)for m in
 ('void rule_dict_status(','template<class T> static T rule_dict_failure_payload(',
  'template<class T> T rule_dict_value(','bool rule_dict_ready() const noexcept',
  'dicts::ItemIndexDict rule_item_index_dict_empty(',
  'template<class K,class V> requires dicts::Family<K,V>\nvoid rule_dict_set('))+(
 ('native_sim_cpp/static_v1/runtime/core_runtime.hpp','bool finite(double,EntityId=no_entity) const'),
 ('native_sim_cpp/static_v1/runtime/core_runtime.hpp','void add_speed(EntityId id, double amount)'),
 ('native_sim_cpp/static_v1/generator/gem_base.inc','template<class N> void rule_gem_item_add_speed('),
 ('native_sim_cpp/static_v1/generator/scalar_common_atoms.inc','template<class N>\nvoid rule_scalar_reduce_speed('),
 *((('native_sim_cpp/static_v1/generator/host_methods.inc',m))for m in
   ('bool rule_is_item_affected(','void rule_base_item_added(','void rule_cache_affected_items_for_combat(')))

def digest(v):
    return F.sha(json.dumps(F.serialize(v),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def fail(message):raise T.Unsupported(POLICY,message)

def nodes(program):
    if digest({k:F.sha(v.encode())for k,v in program.sources.items()})!=UNIVERSE:
        fail('sealed Source universe/writers differ')
    for source,expected in SOURCES.items():
        if (F.sha(program.sources[source].encode())!=expected or digest(program.classes[source].decl)!=DECLS[source] or
            program.by_name.get(Path(source).stem)!=source or
            program.by_tree[source.split('/')[0]].get(Path(source).stem)!=source):
            fail('complete actual Source/class identity differs:'+source)
    if any('lightningMultiplicity'in text for source,text in program.sources.items()if source!=OWNER):
        fail('no foreign field observer/writer or escaping alias admitted')
    declared={m:sorted(o for o,i in program.classes.items()if any(fn.name==m for fn in i.decl.funcs))for m in DECLARATIONS}
    if declared!=DECLARATIONS:fail('complete speed/count/character declaration inventory differs')
    if program.lineage(OWNER)!=[OWNER,'gd_core_items/Weapon.gd','gd_core_items/Item.gd',CORE]:
        fail('actual470 MRO differs')
    for name in DEPS[CORE]:
        if program.method(OWNER,name)[0]!=CORE:fail('unexpected geometry/speed override:'+name)
    producer=[];reads=[];consumers={}
    for fn in program.classes[OWNER].decl.funcs:
        for n,_,_ in F.walk(fn.body):
            if type(n).__name__=='CallExpr' and F.symbol_path(n.callee)==METHOD:
                if fn.name!='onPrepare' or len(n.args)!=1 or F.symbol_path(n.args[0])!='CoreConst.Affected.Lightning':
                    fail('actual IntLightning cached count producer required')
                producer.append(n)
            if type(n).__name__=='IndexExpr' and F.symbol_path(n.recv)=='lightningMultiplicity':
                if F.symbol_path(n.key)!='item':fail('actual foreach Item key required')
                reads.append(n)
            if type(n).__name__=='CallExpr' and type(n.callee).__name__=='AttrExpr' and n.callee.attr in ('addSpeed','reduceSpeed'):
                if (F.symbol_path(n.callee.recv)!='item' or len(n.args)!=1 or
                    type(n.args[0]).__name__!='BinExpr' or n.args[0].op!='*' or
                    F.symbol_path(n.args[0].left)!='buffSpeed' or
                    type(n.args[0].right).__name__!='IndexExpr' or
                    F.symbol_path(n.args[0].right.recv)!='lightningMultiplicity' or
                    F.symbol_path(n.args[0].right.key)!='item'):
                    fail('complete original Float-times-index speed call required')
                expected='onDealtDamage' if n.callee.attr=='addSpeed'else'onBuffEnded'
                if fn.name!=expected or expected in consumers:fail('one original speed call per method required')
                consumers[expected]=n
    if len(producer)!=1 or len(reads)!=2 or set(consumers)!={'onDealtDamage','onBuffEnded'}:
        fail('actual one producer/two opaque consumers required')
    if {id(c.args[0].right)for c in consumers.values()}!={id(n)for n in reads}:
        fail('no independent ItemIndexDict reads admitted')
    return {'producer':producer[0],**consumers}

def field_manifest(program):
    selected=nodes(program);decl=program.fields(OWNER)['lightningMultiplicity'][1]
    if decl.type_ann!='Dictionary' or decl.init is not None or decl.is_const:
        fail('original fresh annotated Dictionary declaration required')
    uses={};writers={};assignments=[]
    for fn in program.classes[OWNER].decl.funcs:
        accesses=[];writes=[]
        for n,_,_ in F.walk(fn.body):
            if F.symbol_path(n) in ('lightningMultiplicity','self.lightningMultiplicity'):accesses.append(digest(n))
            if type(n).__name__=='AssignStmt' and F.symbol_path(n.target)=='lightningMultiplicity':
                writes.append(digest(n));assignments.append((fn.name,n))
        if accesses:uses[OWNER+'::'+fn.name]={'method_ast_sha256':digest(fn),'accesses':accesses}
        if writes:writers[OWNER+'::'+fn.name]={'method_ast_sha256':digest(fn),'writes':writes}
    if (set(uses)!={OWNER+'::'+n for n in ('onPrepare','onDealtDamage','onBuffEnded')} or
        len(assignments)!=1 or assignments[0][0]!='onPrepare' or
        assignments[0][1].op!='=' or assignments[0][1].val is not selected['producer']):
        fail('whole fresh rebind/reader inventory differs')
    return {'family':FAMILY,'allowed_leaves':[OWNER],'effective_source_sha256':SOURCES[OWNER],
        'field_ast_sha256':digest(decl),'uses':uses,'writers':writers,
        'assignment_ast_sha256':digest(assignments[0][1]),'producer_ast_sha256':digest(selected['producer']),
        'opaque_consumers':{m:digest(selected[m])for m in ('onDealtDamage','onBuffEnded')}}

def trace_proof(program,contract):
    # Reuse the complete already-bound fresh Context/Rng/recipe/flag proof,
    # not a new self-reported trace=false switch.
    import mr_struggles_policy as M
    common=M.trace_projection(program,contract)
    caller='native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp'
    body=cpp_function(caller,'gd::GdVal Gd__gd_core__CoreItem::fn_addSpeed(')
    if body.count('if(!native_dead_speed_trace) {')!=1 or 'native_resolved_cached_generated'not in body:
        fail('actual complete speed trace-off gate required')
    return {'common':common,'actual_speed_function_sha256':F.sha(body.encode()),
      'domain':'fresh CABI native_event_kernel=true;generated cached row;real descriptor String,Int owner,Float speed,Vec2 Int16 cells;exact Context/CoreRng flags false. Both Numeric and Null amount tags satisfy the actual gate.'}

def make_policy(program,contract):
    selected=nodes(program);field=field_manifest(program)
    if any(F.sha((F.ROOT/p).read_bytes())!=sha for p,sha in FROZEN.items()):
        fail('frozen CPP/reference producer changed;cannot be remade')
    if contract.get('fields',{}).get(CORE+'::speedScale')!=SPEED_FIELD:
        fail('canonical annotated Float speedScale storage required')
    for key,expected in BINDING_HASHES.items():
        if digest(contract.get('calls',{}).get(key))!=expected:
            fail('complete speed/character/cached-array binding differs:'+key)
    if contract.get('entry_points',{}).get('character')!={'args':[],'result':'character'}:
        fail('actual virtual character snapshot entry required')
    own={fn.name for fn in program.classes[OWNER].decl.funcs};qualified={OWNER+'::'+n for n in own}
    for name,row in contract.get('entry_points',{}).items():
        if isinstance(row,dict) and program.method(OWNER,name) is not None and row.get('method',name)!=name:
            fail('actual470 entry cannot remap its Source method:'+name)
    for v in program.classes[OWNER].decl.vars:
        if OWNER+'::'+v.name in contract.get('fields',{}):fail('own fields must retain canonical generated storage')
    for section in ('calls','literal_methods','entries','entry_points','helper_signatures'):
        for key,raw in contract.get(section,{}).items():
            for row in raw if isinstance(raw,list)else[raw]:
                if key in qualified or isinstance(row,dict)and(row.get('source_method')in qualified or
                    row.get('owner')==OWNER and row.get('method',key.rsplit('::',1)[-1])in own or
                    key in own|{'item::'+m for m in own} and any(k in row for k in ('cpp','source_method','owner'))):
                    fail('actual470 methods cannot be Host aliased')
    # The old families and all ordinary IndexExpr behavior remain untouched.
    # This optional field has NO public Host return/argument/lookup binding.
    for key,raw in contract.get('calls',{}).items():
        if key.endswith('::'+METHOD):fail('count producer is private to original Source node')
        if key.startswith(FAMILY+'::'):fail('no general ItemIndexDict method/index read is admitted')
        for row in raw if isinstance(raw,list)else[raw]:
            if isinstance(row,dict)and(row.get('result')==FAMILY or FAMILY in row.get('args',[])) and key!='core_util::arrayAsIndexDict':
                fail('no new ItemIndexDict API escape')
    runtime=json.loads(F.RUNTIME.read_bytes())['items']
    if [i for i,r in enumerate(runtime.values())if r['script'].removeprefix('res://')==OWNER]!=[470]:fail('actual registry470 identity differs')
    if runtime[list(runtime)[470]]['rot']['0'] is None:fail('real descriptor geometry required')
    methods={o+'::'+m:digest(program.method(o,m)[1])for o,names in DEPS.items()for m in names}
    return {'enabled':True,'domain':'exact470_cached_count_and_two_complete_null_speed_consumers',
      'source_universe_sha256':UNIVERSE,'sources':dict(SOURCES),'field':field,
      'declarations':copy.deepcopy(DECLARATIONS),
      'frozen_cpp':dict(FROZEN),
      'nodes':{k:digest(n)for k,n in selected.items()},'methods':methods,
      'speed_bindings':{k:copy.deepcopy(contract['calls'][k])for k in
        (CORE+'::addSpeed',CORE+'::reduceSpeed','item::addSpeed','item::reduceSpeed')},
      'speed_field':copy.deepcopy(SPEED_FIELD),
      'trace_off':trace_proof(program,contract),
      'primitive_files':[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in FILES],
      'runtime_functions':[{'path':p,'marker':m,'sha256':F.sha(cpp_function(p,m).encode())}for p,m in COMPONENT_SLICES],
      'totality':False,'missing_semantics':'Null product and Float+/-Null -> annotated Float+0;two live snapshots;never count0/error',
      'cold_counterexample':cold_plan()}

def validate(program,contract):
    if contract.get(POLICY,{}).get('enabled')is not True or contract[POLICY]!=make_policy(program,contract):
        fail('complete exact470 count/nullable consumer policy missing/off/drifted')

def field_policy(program,contract,owner_scope=None):
    """Pre-auto-storage contract helper. Root's field-schema delegation uses
    field_manifest after Compiler-wide validation,not a second global validate
    on Lowerer's copy containing canonical generated field bindings.
    """
    if contract.get(POLICY,{}).get('enabled')is not True:return {}
    if owner_scope is not None and OWNER not in set(owner_scope):return {}
    validate(program,contract);return {FIELD:copy.deepcopy(contract[POLICY]['field'])}

def lower(lowerer,node,path):
    kind=type(node).__name__
    name=node.method if kind=='SuperCallExpr'else(node.callee.name if kind=='CallExpr'and type(node.callee).__name__=='IdentExpr'
      else node.callee.attr if kind=='CallExpr'and type(node.callee).__name__=='AttrExpr'else None)
    producer=name==METHOD
    uses_dict=any((type(n).__name__=='IdentExpr'and n.name=='lightningMultiplicity')or
                 (type(n).__name__=='AttrExpr'and n.attr=='lightningMultiplicity')for n,_,_ in F.walk(node))
    consumer=name in ('addSpeed','reduceSpeed')and uses_dict
    if not producer and not consumer:return None
    if lowerer.owner!=OWNER or lowerer.leaf!=OWNER or kind!='CallExpr':fail('only exact470 producer/complete speed call admitted')
    if ({v.name for v in lowerer.program.classes[OWNER].decl.vars}|{'self','CoreConst',METHOD})&set(lowerer.locals):
        fail('actual470 state/constant/producer is shadowed')
    if not getattr(lowerer.session,'_thunder_count_authenticated',False):
        validate(lowerer.program,lowerer.contract);lowerer.session._thunder_count_authenticated=True
    selected=nodes(lowerer.program)
    expected='onPrepare'if producer else'onDealtDamage'if name=='addSpeed'else'onBuffEnded'
    if lowerer.current_method!=expected or selected['producer'if producer else expected]is not node:
        fail('original actual Source node/method identity required')
    if producer:
        values=[T.Value('item','self')]
        binding={'args':['item'],'result':FAMILY,'phase':'after_setup','emits_signals':[],
                 'cpp':'h.rule_thunder_count({arg0})'}
        key='projection::thunder_count'
    else:
        if lowerer.locals.get('item')!='item':fail('original foreach Item local required')
        product=node.args[0];index=product.right
        values=[lowerer.expr(product.left,path+'.scale'),lowerer.expr(index.recv,path+'.dict'),
                lowerer.expr(index.key,path+'.key'),lowerer.expr(node.callee.recv,path+'.receiver')]
        if [v.type for v in values]!=['f64',FAMILY,'item','item']:fail('actual Float/ItemIndexDict/Item tags required')
        if (values[0].op!='field' or values[0].data!=OWNER+'::buffSpeed' or
            values[1].op!='field' or values[1].data!=FIELD or
            any(v.op!='local'for v in values[2:]) or values[2].data!=values[3].data):
            fail('original live fields and same pure Item local required')
        binding={'args':['f64',FAMILY,'item','item'],'result':'void','phase':'after_setup','emits_signals':[],
          'cpp':'h.template rule_thunder_count_speed<'+('true'if name=='reduceSpeed'else'false')+'>({arg0}, {arg1}, {arg2}, {arg3})',
          'external_entry_required':['character']}
        key='projection::thunder_count_'+name
    lowerer.require_phase(binding,path);lowerer.session.host_calls.add(key)
    return T.Value(binding['result'],'call',values,{'key':key,'receiver':False,'binding':binding})

def cold_plan():
    return {'status':'legal CABI counterexample,not natural replacement;Native pending',
      'placement_order':[{'kind':470,'occupied':[[0,0]],'collision':[[0,0]],'affected_groups':{'3':[[1,0]]}},
                         {'kind':516,'occupied':[[1,0]],'collision':[[0,0]]},
                         {'kind':516,'occupied':[[1,0]],'collision':[[0,0]]}],
      'other_fields':'All sides/storage/effects/gems/replay/options must use actual normal CABI metadata. No overlap/shape filter added. Opponent one516;health10000,stamina100,seed1,max_time90 are proposed new directed input,not a mutated original receipt.',
      'assertions':['input_view accepts overlapping spans','currentAffectedItems[3] and cached array keep A then B',
       'filledCells[(1,0)] has B;fresh count Dict only B:1','missing A resets old nonzero speed to +0 with no FP product/add and two snapshots',
       'subsequent present B applies normal original Float*Int speed update','retain original counters/hit branch/charge callbacks/timer/RNG'],
      'directed_observability_revision':{
       'id':'thunder470_overlap_count_null_with_gloves203',
       'placement_order':[{'kind':470,'occupied':[[0,0]],'collision':[[0,0]],'affected_groups':{'3':[[1,0]]}},
        {'kind':203,'occupied':[[0,2]],'collision':[[0,0]],'affected_groups':{'0':[[1,0]]}},
        {'kind':516,'occupied':[[1,0]],'collision':[[0,0]]},
        {'kind':516,'occupied':[[1,0]],'collision':[[0,0]]}],
       'reason':'Three-item minimal counterexample proves missing but may start A at0. Add actual already-closed GlovesofHaste203 BEFORE A/B:its cached Primary array retains both,onCombatStart original getP1(20)/100 addsFloat0.2 to BOTH. First inactive third hit then missingA MUST reset0.2->+0,presentB adds0.2*1. Never inject a private speed field or give absent count a fabricated value.',
       'Source':'gd_core_items/GlovesofHaste.gd SHAfa9abe30ef995041a445801357dbf417ab442097f4f03817cc97ac1cf2d13db9;203 present in scan_combat_stamina closed set;this is a newCABI fixture,not a canonical case.',
       'receipt_scope':'Bind exact new packed/options/replay bytes and reference/candidate DLL hashes. Require natural sameinput strict raw/400B/phases/RNG/FP+assembly parity and Gloves activation/Thunder successful hits. Public speed reset may be inferred from Source/timing,not asserted directly observable without a combat-field observer. Component directly checks state.',
       'not_executed':True},
      'stop':'No Native pass or whole470 closure claimed;Root must form exact fixture bytes and reference/candidate receipts without restricting frozen domain.'}

def make_fragment(program,main):
    return {'schema_version':1,'fragment_only':True,'native_passed':False,
      POLICY:make_policy(program,main),'source_item_dict_field':{FIELD:field_manifest(program)},
      'cpp_member_includes':['thunder_count_atoms.inc'],
      'dependency_source_bindings':{POLICY+'::'+o+'::'+m:{'source':o,'method':m,
       'effective_source_sha256':F.sha(program.sources[o].encode()),'method_ast_sha256':digest(program.method(o,m)[1]),
       'frozen_cpp':[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in FILES]}
       for o,names in DEPS.items()for m in names},
      'integration':{'prehook':'lower before generic call path;no IndexExpr hook/lookup API',
       'validation':'Compiler validates original Main once and sets _thunder_count_authenticated=True BEFORE automatic field binding. source_item_dict schema delegates field_manifest and checks proof.field equality;do not revalidate Main guards on post-auto-storage Lowerer cfg.',
       'field':'Root source_item_dict optional470 schema/facts/targets delegates field_manifest;constructor uses existing fresh ItemIndexStore factory. No old field changes.',
       'evaluation':'speed,live Dict header,key,receiver in this exact order;ordinary emitter children0..3',
       'Host':'geometry and dict helpers available;include after gem_base/scalar_common. Root closes character dispatch dependency for two snapshots.',
       'scope':'No leaf/foreach rewrite, no inferred totality, no natural geometry substitution, no generic Nullable number.'},
      'component':{'path':'native_sim_cpp/static_v1/tests/thunder_count_tests.cpp',
       'sha256':F.sha((F.ROOT/'native_sim_cpp/static_v1/tests/thunder_count_tests.cpp').read_bytes()),
       'scope':'Real state/geometry/Dict and exact production helper slices;mock qualification/actor endpoints. Scalar Source reference is Float/Int/Null projection only,not fullGdVal/wholeleaf.16CSR;Root must compile/run.'},
      'runtime_cost':'Existing O(P*F+P*K) coldcount/O(K) hotlookup;fresh constructor+prepare headers. Each present product adds one volatile materialization of existing Source argument;Null receiver/present is private primitive stress,not established CABI reachability. Missing has noFP op. No new general family,range/finite guard or performance claim.'}
