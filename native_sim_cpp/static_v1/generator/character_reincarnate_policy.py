"""Three exact self-origin reincarnations with a proved dead Int Heal counter.

This is not a general Reincarnate or metric-elision policy. A later Float heal
writer could observe an Int counter through MXCSR even without a value reader.
"""
import json
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

POLICY='character_reincarnate_consumers'
DOMAIN='exact_three_self_origins_with_unobserved_int_heal_metric'
KEY='character::reincarnate'
PHOENIX='gd_core_items/Exclusive/Phoenix.gd'
PHOENIX2='gd_core_items/Exclusive/Phoenix2.gd'
DARK='gd_core_items/Exclusive/DarkLantern.gd'
CORE='gd_core/CoreItem.gd'
CHAR='gd_core/CoreCharacter.gd'
HOOKS='gd_core/CoreHooks.gd'
LEAVES={123:DARK,314:PHOENIX,315:PHOENIX2}
OWNERS={PHOENIX:('i64',(PHOENIX,PHOENIX2)),DARK:('f64',(DARK,))}
ATOM='native_sim_cpp/static_v1/generator/character_reincarnate_atoms.inc'
REFS=('native_sim_cpp/versions/1.1.10/engine_wrapper.cpp',
      'native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp',
      'native_sim_cpp/versions/1.1.10/gen/shards/shard_02.cpp',
      'native_sim_cpp/versions/1.1.10/gen/shards/shard_14.cpp',
      'native_sim_cpp/static_v1/kernel_api.cpp',
      'native_sim_cpp/static_v1/runtime/abi.hpp',
      'native_sim_cpp/static_v1/runtime/kernel_result.hpp',
      'native_sim_cpp/static_v1/runtime/assembly_schema.hpp',
      'native_sim_cpp/static_v1/runtime/assembly_observation.hpp',
      'native_sim_cpp/static_v1/runtime/assembly_oracle.hpp',
      'native_sim_cpp/static_v1/runtime/observation.hpp',ATOM)

def digest(value):return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def owned(program,owner,name):
    found=program.method(owner,name)
    if found is None or found[0]!=owner:raise T.Unsupported(POLICY,'exact Source-owned method required:'+name)
    return found[1]

def closed_metric_interface(contract):
    for section in ('entry_points','entries','calls','attributes','fields','helper_signatures'):
        for key,rows in contract.get(section,{}).items():
            name=key.rsplit('::',1)[-1]
            if name in ('getMetric','itemMetrics','getCounterValue'):
                raise T.Unsupported(POLICY,'metric/Counter observer cannot inherit reincarnate omission')
            for row in rows if isinstance(rows,list)else[rows]:
                if isinstance(row,dict)and row.get('method')in('getMetric','getCounterValue'):
                    raise T.Unsupported(POLICY,'renamed metric observer cannot inherit reincarnate omission')

def metric_closure(program):
    accesses={};targeted=[];ordinary=[]
    for source,ci in program.classes.items():
        for fn in ci.decl.funcs:
            hits=[]
            for node,path,_ in F.walk(fn.body):
                if ((type(node).__name__=='IdentExpr'and node.name=='itemMetrics')or
                    (type(node).__name__=='AttrExpr'and node.attr=='itemMetrics')):hits.append(path)
                if type(node).__name__=='CallExpr':
                    if ((type(node.callee).__name__=='IdentExpr'and node.callee.name=='getMetric')or
                        (type(node.callee).__name__=='AttrExpr'and node.callee.attr=='getMetric')):
                        raise T.Unsupported(POLICY,'a real metric value reader is newly reachable')
                    if type(node.callee).__name__=='AttrExpr'and node.callee.attr in('heal','stealLife'):
                        # The sole actual targeted call is Character.heal in
                        # CoreItem.heal,whose origin is that same Item self.
                        valid=(source==CORE and fn.name=='heal'and node.callee.attr=='heal'and
                            type(node.callee.recv).__name__=='CallExpr'and
                            F.symbol_path(node.callee.recv.callee)=='character'and len(node.args)==3 and
                            F.symbol_path(node.args[1])=='self')
                        if not valid:raise T.Unsupported(POLICY,'foreign Item/Character ordinary-heal target escape')
                        targeted.append([source,fn.name,digest(node)])
                    if type(node.callee).__name__=='IdentExpr'and node.callee.name in('heal','stealLife'):
                        ordinary.append([source,fn.name,node.callee.name,digest(node)])
                if type(node).__name__=='LitExpr'and node.kind=='str'and node.val in('itemMetrics','getMetric'):
                    raise T.Unsupported(POLICY,'metric state gains a reflective key')
            if hits:accesses[source+'::'+fn.name]={'paths':hits,'method_ast_sha256':digest(fn)}
    expected={CORE+'::'+n for n in('setup','resetCombatState','addMetric','getMetric')}|{
        'gd_core/Item.gd::shopEntered','gd_core_items/Item.gd::shopEntered'}
    if set(accesses)!=expected or len(targeted)!=1:
        raise T.Unsupported(POLICY,'complete metric initialization/RMW/cold-reader set changed')
    for leaf in LEAVES.values():
        lineage=set(program.lineage(leaf))
        risk=[row for row in ordinary if row[0]in lineage and
              (row[0],row[1])not in((CORE,'stealLife'),(CHAR,'onTick'),(CHAR,'applyVampirism'))]
        if risk:raise T.Unsupported(POLICY,'reincarnate origin can later promote its counter through ordinary healing')
    for method in('snapshotItemMetric','onHealthChangedUI'):
        body=owned(program,HOOKS,method).body
        if len(body)!=1 or type(body[0]).__name__!='PassStmt':
            raise T.Unsupported(POLICY,'empty metric/UI hook has acquired behavior')
    return {'accesses':accesses,'targeted_ordinary_heal':targeted,'ordinary_heal_and_stealLife_calls':ordinary}

def make_policy(program,contract):
    closed_metric_interface(contract);closure=metric_closure(program)
    runtime=json.loads(F.RUNTIME.read_bytes())
    for kind,leaf in LEAVES.items():
        if list(runtime['items'].values())[kind]['script'].removeprefix('res://')!=leaf:
            raise T.Unsupported(POLICY,'actual registered reincarnation origin identity differs')
    callers={}
    for owner,(amount,leaves)in OWNERS.items():
        fn=owned(program,owner,'onDamaged')
        calls=[n for n,_,_ in F.walk(fn.body)if type(n).__name__=='CallExpr'and
            type(n.callee).__name__=='AttrExpr'and n.callee.attr=='reincarnate']
        if len(calls)!=1:raise T.Unsupported(POLICY,'one actual reincarnation expression per owner required')
        node=calls[0]
        if (len(node.args)!=4 or type(node.args[1]).__name__!='LitExpr' or
            node.args[1].kind!='bool' or node.args[1].val is not False or
            type(node.args[2]).__name__!='IdentExpr' or node.args[2].name!='self'):
            raise T.Unsupported(POLICY,'actual false isHeal/explicit self/four arguments required')
        callers[owner]={'method':'onDamaged','leaves':list(leaves),'amount':amount,
            'source_sha256':F.sha(program.sources[owner].encode()),'method_ast_sha256':digest(fn),
            'expression_ast_sha256':digest(node)}
    methods={CORE:('setup','resetCombatState','addMetric','getMetric','heal','stealLife','getStackMetricIndex','getMultiMetricIndex'),
        CHAR:('heal','reincarnate','onTick','applyVampirism'),HOOKS:('snapshotItemMetric','onHealthChangedUI')}
    return {'enabled':True,'domain':DOMAIN,'allowed_leaves':{str(k):v for k,v in LEAVES.items()},
        'actual_sources_sha256':digest({name:F.sha(text.encode())for name,text in program.sources.items()}),
        'source_universe_sha256':digest(program.identities.get('sources')),
        'runtime_raw_sha256':F.sha(F.RUNTIME.read_bytes()),
        'reference_dll_sha256':program.identities.get('target_dll_sha256'),
        'callers':callers,'binding':contract.get('calls',{}).get(KEY),'metric_closure':closure,
        'methods':{src+'::'+name:digest(owned(program,src,name))for src,names in methods.items()for name in names},
        'runtime_functions':[{'path':'native_sim_cpp/static_v1/runtime/core_runtime.hpp','marker':marker,
            'sha256':F.sha(cpp_function('native_sim_cpp/static_v1/runtime/core_runtime.hpp',marker).encode())}for marker in(
            '    void item_metric(EntityId id, damage::Metric metric, double amount)',
            '    void heal_metric(std::uint8_t, damage::Origin origin, damage::Metric metric, double amount)')],
        'refs':[{'path':path,'sha256':F.sha((F.ROOT/path).read_bytes())}for path in REFS],
        'proof':'Only actual self origins DarkLantern123/Phoenix314/Phoenix2_315 omit the Int Heal1 counter RMW. All metric readers and ordinary-heal origin routes are frozen. These three Item lineages never heal/stealLife;no foreign Item-targeted heal exists. Regen/Vampirism origins are stack enums and Gem heal origin is the distinct Gem self. Their counter therefore stays Int and is never consumed/promoted by a Float RMW. getMetric has no Source caller/reflection or public binding;metric/UI hooks are Pass. record_per_item exports Activations4 only;assembly/frame schemas contain no metric. Generic origin elision is forbidden because later Float promotion could affect MXCSR. Health casts/FP/event arguments and ordering remain actual Source;no shadow Float counter,MXCSR masking or generic DCE.'}

def authorize(lowerer,node,path,result):
    if result.op!='call' or result.data.get('key')!=KEY:return
    policy=lowerer.contract.get(POLICY,{})
    if (policy.get('enabled')is not True or lowerer.owner not in OWNERS or
        lowerer.leaf not in OWNERS[lowerer.owner][1] or lowerer.current_method!='onDamaged' or
        policy!=make_policy(lowerer.program,lowerer.contract)):
        raise T.Unsupported(path,'reincarnate requires exact three self origins and closed Int Heal metric proof')
    row=policy['callers'][lowerer.owner]
    if digest(node)!=row['expression_ast_sha256']:
        raise T.Unsupported(path,'reincarnate expression changed')
    values=result.children
    if (len(values)!=5 or values[0].type!='character' or values[1].type!=row['amount'] or
        values[2].type!='bool' or values[2].op!='literal' or values[2].data is not False or
        values[3].type!='item' or values[3].op!='self' or values[4].type!='event' or
        result.data.get('binding')not in policy['binding']):
        raise T.Unsupported(path,'reincarnate retains actual amount/false/self/Event tags without reordering')
