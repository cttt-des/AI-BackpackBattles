"""Source/CABI closure for one readonly constant and Context particle method.

No AST replacement,leaf body or generic dynamic Array/particle API is supplied.
Compiler integration must validate this policy once before admitting the atom.
"""
import json
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

SECTION='particle_draws_policy'
CONTEXT='gd_core/CoreContext.gd'
OWNER='gd_core_items/Exclusive/MegaClover.gd'
NAME='MEGA_CLOVER_PARTICLE_DRAWS'
SCHEDULE=[20,10,10,10,10,10,0,10,10]
METHODS=('scheduleParticleDraws','changeParticleDraws','stepParticleDraws',
         'resetCriticalShake','beginCriticalShakeFrame','stepCriticalShake',
         'restoreEngineRng','setReplayInitial')
CALL_BINDING={'args':['i64_array'],'result':'void','cpp':'h.rule_schedule_particle_draws({recv}, {arg0})',
              'phase':'after_setup','emits_signals':[]}
ATTRIBUTE_BINDING={'type':'i64_array','cpp':'h.rule_context_mega_particle_schedule({recv})',
                   'readonly':True,'phase':'after_setup','ready_effect':'readonly_no_dispatch','emits_signals':[]}
REFS=('native_sim_cpp/versions/1.1.10/engine_wrapper.cpp',
      'native_sim_cpp/static_v1/runtime/frame_runtime.hpp',
      'native_sim_cpp/static_v1/runtime/startup_runtime.hpp',
      'native_sim_cpp/static_v1/runtime/visual_runtime.hpp',
      'native_sim_cpp/static_v1/generator/typed_arrays.hpp',
      'native_sim_cpp/static_v1/runtime/particle_draws_runtime.hpp',
      'native_sim_cpp/static_v1/generator/particle_draws_atoms.inc',
      'native_sim_cpp/static_v1/runtime/core_frame.inc')
MARKERS=(
 ('native_sim_cpp/versions/1.1.10/gen/shards/shard_07.cpp','gd::GdVal Gd__gd_core__CoreContext::fn_scheduleParticleDraws('),
 ('native_sim_cpp/versions/1.1.10/gen/shards/shard_07.cpp','gd::GdVal Gd__gd_core__CoreContext::fn_changeParticleDraws('),
 ('native_sim_cpp/versions/1.1.10/gen/shards/shard_07.cpp','gd::GdVal Gd__gd_core__CoreContext::fn_stepParticleDraws('),
 ('native_sim_cpp/versions/1.1.10/gen/shards/shard_07.cpp','gd::GdVal Gd__gd_core__CoreContext::fn_beginCriticalShakeFrame('),
 ('native_sim_cpp/versions/1.1.10/gen/shards/shard_07.cpp','gd::GdVal Gd__gd_core__CoreContext::fn_stepCriticalShake('),
 ('native_sim_cpp/versions/1.1.10/gen/shards/shard_02.cpp','gd::GdVal Gd__gd_core_items__Exclusive__MegaClover::fn_onLuckyChanged('))

def digest(value):
    return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def make_policy(program):
    constant=next(row for row in program.classes[CONTEXT].decl.vars if row.name==NAME)
    if (not constant.is_const or type(constant.init).__name__!='ArrayExpr' or
        [getattr(n,'val',None) for n in constant.init.elems]!=SCHEDULE or
        any(type(n).__name__!='LitExpr' or n.kind!='int' for n in constant.init.elems)):
        raise T.Unsupported(SECTION,'actual nine Int constant changed')
    restart=next(row for row in program.classes[CONTEXT].decl.vars if row.name=='LOVERS_PARTICLE_RESTART_DRAWS')
    if type(restart.init).__name__!='ArrayExpr' or len(restart.init.elems)!=15:
        raise T.Unsupported(SECTION,'actual Source ring length changed')
    references=[]
    for owner,ci in program.classes.items():
        for declaration in ci.decl.vars:
            if any((type(n).__name__=='AttrExpr' and n.attr==NAME) or
                   (type(n).__name__=='LitExpr' and n.kind=='str' and n.val==NAME)
                   for n,_,_ in F.walk(declaration)):
                raise T.Unsupported(SECTION,'particle constant escaped through an initializer/reflection')
        for fn in ci.decl.funcs:
            for node,path,_ in F.walk(fn):
                if type(node).__name__=='AttrExpr' and node.attr==NAME:
                    references.append((owner,fn.name,path,digest(node)))
                if type(node).__name__=='LitExpr' and node.kind=='str' and node.val in (NAME,'scheduleParticleDraws'):
                    raise T.Unsupported(SECTION,'particle constant acquired reflection')
    if len(references)!=1 or references[0][:2]!=(OWNER,'onLuckyChanged'):
        raise T.Unsupported(SECTION,'readonly constant alias escaped its exact consumer')
    fn=program.method(OWNER,'onLuckyChanged')[1]
    calls=[node for node,_,_ in F.walk(fn) if type(node).__name__=='CallExpr' and
           F.symbol_path(node.callee)=='ctx.scheduleParticleDraws']
    if (len(calls)!=1 or len(calls[0].args)!=1 or
        F.symbol_path(calls[0].args[0])!='ctx.'+NAME or
        program.fields(OWNER)['ctx'][0]!='gd_core/CoreItem.gd' or
        any(p.name=='ctx' for p in fn.params) or any(type(n).__name__=='VarStmt' and n.name=='ctx' for n,_,_ in F.walk(fn))):
        raise T.Unsupported(SECTION,'exact Context schedule receiver/call changed')
    callers=[]
    for owner,ci in program.classes.items():
        for fn0 in ci.decl.funcs:
            for n,path,_ in F.walk(fn0):
                if ((type(n).__name__=='AttrExpr' and n.attr=='scheduleParticleDraws') or
                    (type(n).__name__=='IdentExpr' and n.name=='scheduleParticleDraws')):
                    callers.append((owner,fn0.name,path))
    if len(callers)!=1 or callers[0][:2]!=(OWNER,'onLuckyChanged'):
        raise T.Unsupported(SECTION,'particle method has another Source caller')
    methods={}
    for name in METHODS:
        found=program.method(CONTEXT,name)
        if found is None or found[0]!=CONTEXT:raise T.Unsupported(SECTION,'required actual Context method missing:'+name)
        methods[CONTEXT+'::'+name]=digest(found[1])
    for name in ('onPrepare','onLuckyChanged','_readyInit'):
        methods[OWNER+'::'+name]=digest(program.method(OWNER,name)[1])
    return {'enabled':True,'kind':285,'owner':OWNER,'source_universe_sha256':
        digest({src:F.sha(text.encode()) for src,text in program.sources.items()}),
        'methods':methods,'constant_AST_sha256':digest(constant),'constant_uses':references,
        'ring_size':15,'schedule':SCHEDULE,'recipe_sha256':program.identities.get('recipe_sha256'),
        'reference_dll_sha256':program.identities.get('target_dll_sha256'),
        'cpp_functions':[{'path':path,'marker':marker,'sha256':F.sha(cpp_function(path,marker).encode())} for path,marker in MARKERS],
        'refs':[{'path':path,'sha256':F.sha((F.ROOT/path).read_bytes())} for path in REFS],
        'domain':'nonnull nonnegative IntArray length0..15;entry/aggregate absolute counts<=1000000;other inputs explicitly rejected only when native_frame_rng=true',
        'literal_alias_proof':'Actual constant has one readonly argument use and never escapes schedule. One ordinary IntArray per battle,shared between its reads,is observationally equivalent;no general const Array mutation/identity API is admitted.',
        'integration':['validate once in Compiler before admitting binding','reset alongside resetCriticalShake before any only-consumer callback','begin before critical_after_idle=false','step before critical_after_idle=true and critical draws','Math RNG randi is existing visual.math_draws;no TimedCalls or leaf replacement'],
        'frame_integer_boundary':'State frame starts0 and only step increments;checked at I64max before mutation. Ring indexing uses modulo before adding i to avoid overflow. Count operations bounded by15-ring/cold schedule limits;no FP work.'}

def validate(program,contract):
    # Serialization normalizes tuple/list proof rows after JSON round-trip.
    actual=json.loads(json.dumps(make_policy(program)))
    if contract.get(SECTION)!=actual:
        raise T.Unsupported(SECTION,'complete particle Source/CPP/caller proof differs')
    if (contract.get('calls',{}).get('context::scheduleParticleDraws')!=CALL_BINDING or
        contract.get('attributes',{}).get('context::'+NAME)!=ATTRIBUTE_BINDING):
        raise T.Unsupported(SECTION,'exact ordinary IntArray context/constant binding changed')
    forbidden={'changeParticleDraws','stepParticleDraws','restartLoversParticleDraws',NAME}
    for section in ('entry_points','entries','helper_signatures'):
        if any(name.rsplit('::',1)[-1] in forbidden|{'scheduleParticleDraws'} or row.get('method',name) in forbidden|{'scheduleParticleDraws'} for name,row in contract.get(section,{}).items()):
            raise T.Unsupported(SECTION,'private scheduler/reflection cannot become public')
    for section in ('calls','literal_methods','static_calls'):
        if any(key.rsplit('::',1)[-1] in forbidden for key in contract.get(section,{})):
            raise T.Unsupported(SECTION,'Lovers/private particle API not implemented')
    return True
