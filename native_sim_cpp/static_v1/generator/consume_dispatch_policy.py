"""One real Core.consume body,its virtual activate and canonical tail write."""
import copy
import json
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

POLICY='consume_dispatch_source'
CORE='gd_core/CoreItem.gd'
POTION='gd_core_items/Potion.gd'
LEGACY='gd_core/Potion.gd'
KEY=CORE+'::consume'
AFTER=CORE+'::onAfterEffectFinished'
ENTRY={'args':['damage_result','bool'],'result':'void'}
SPECIALIZATIONS=((),('damage_result',),('null',),('damage_result','bool'),('null','bool'))
SOURCES={CORE:'c7bd691b0e9236455b3567ce7287765d85e00f66b9bdcb20787759ead8f2277e',
 POTION:'6acd15b7cbac6678e5d135aa7bad624b672ec2fc885a63cf756f7d9275eb5c64',
 LEGACY:'6acd15b7cbac6678e5d135aa7bad624b672ec2fc885a63cf756f7d9275eb5c64'}
ACTIVATE_DIGEST='5ca50ffd0485fcb2941301269b1d03e71784f8f74850cf55c433eed970f80b0d'
LIVE_BINDINGS={('fields',CORE+'::ctx'):'89b173fdaf46a26b6027c1bf009c1a2f53b2a4150f8faa5670325b58552de9c4',
 ('attributes','context::bus'):'74f12785f5629f4f8c8f64d9078396403085c9013406775624d68cddfae52ebd',
 ('literal_signal_emits','core_bus::emitSignal'):'76b7b07cf172055396f2237330040b6b8a4440802fa9677a5d385160f5ecea03'}
AFTER_ROWS=[{'args':[],'cpp':'h.rule_after_effect_finished({self})','result':'void','dispatches':['consume']},
 {'args':['bool'],'cpp':'h.rule_after_effect_finished({self}, {arg0})','result':'void','dispatches':['consume']}]
CONSUMED={'common_lifecycle_owned':True,'cpp':'h.state().item(self).consumed',
 'do_not_reinitialize_in_ready':True,'field_id':'core_consumed',
 'proposal_sha256':'c9d2c23ef3647a2f514194ea03969c6f2cfb85d4205f68785539e4ca041c604b',
 'source_annotation':None,'source_initializer_ast':{'kind':'bool','node':'LitExpr','val':False},
 'storage':'base','type':'bool'}
FILES=tuple('native_sim_cpp/'+p for p in (
 'static_v1/generator/consume_dispatch_atoms.inc','static_v1/runtime/battle_state.hpp',
 'static_v1/runtime/types.hpp','static_v1/runtime/event_bus.hpp','static_v1/runtime/event_runtime.hpp',
 'static_v1/generator/services_atoms.inc','static_v1/catalog/signals.hpp',
 'versions/1.1.10/native_inline_dispatch.hpp','versions/1.1.10/gd_rt.hpp',
 'versions/1.1.10/gen/shards/shard_00.cpp','versions/1.1.10/gen/shards/shard_06.cpp'))

def digest(value):
    return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def shape(program):
    for owner,expected in SOURCES.items():
        if owner not in program.classes or program.classes[owner].source!=owner or F.sha(program.sources[owner].encode())!=expected:
            raise T.Unsupported(POLICY,'complete actual consume/activate Source differs:'+owner)
    if program.by_name.get('CoreItem')!=CORE or program.by_name.get('Potion')!=POTION:
        raise T.Unsupported(POLICY,'actual class receiver identity differs')
    declarations={m:sorted(o for o,i in program.classes.items()if any(f.name==m for f in i.decl.funcs))for m in ('consume','activate')}
    if declarations!={'consume':[CORE],'activate':sorted([CORE,POTION,LEGACY])}:
        raise T.Unsupported(POLICY,'complete consume/activate override set differs')
    fields=[o for o,i in program.classes.items()if any(v.name=='consumed'for v in i.decl.vars)]
    if fields!=[CORE]:raise T.Unsupported(POLICY,'actual declaring consumed field required')
    fn=program.method(CORE,'consume')[1]
    if ([p.name for p in fn.params]!=['damageRes','playCombatAni']or len(fn.body)!=2 or
        type(fn.body[0]).__name__!='ExprStmt'or type(fn.body[1]).__name__!='AssignStmt'):
        raise T.Unsupported(POLICY,'whole original consume required')
    call=fn.body[0].expr;write=fn.body[1]
    if (type(call).__name__!='CallExpr'or F.symbol_path(call.callee)!='activate'or len(call.args)!=3 or
        [F.symbol_path(x)for x in call.args[:2]]!=['damageRes','playCombatAni']or
        type(call.args[2]).__name__!='LitExpr'or call.args[2].kind!='bool'or call.args[2].val is not True or
        F.symbol_path(write.target)!='consumed'or write.op!='='or
        type(write.val).__name__!='LitExpr'or write.val.kind!='bool'or write.val.val is not True):
        raise T.Unsupported(POLICY,'actual virtual call BEFORE consumed=true required')
    return fn,declarations

def make_policy(program,contract):
    fn,declarations=shape(program)
    if KEY in contract.get('calls',{}):raise T.Unsupported(POLICY,'old Host consume binding must be removed')
    if contract.get('entry_points',{}).get('consume')!=ENTRY:
        raise T.Unsupported(POLICY,'exact generated consume entry required')
    if contract.get('calls',{}).get(AFTER)!=AFTER_ROWS:
        raise T.Unsupported(POLICY,'original afterEffect with explicit consume dependency required')
    if digest(contract.get('calls',{}).get(CORE+'::activate'))!=ACTIVATE_DIGEST:
        raise T.Unsupported(POLICY,'complete actual Core.activate overloads must remain unchanged')
    if contract.get('fields',{}).get(CORE+'::consumed')!=CONSUMED:
        raise T.Unsupported(POLICY,'canonical live consumed field required')
    for (section,key),expected in LIVE_BINDINGS.items():
        if digest(contract.get(section,{}).get(key))!=expected:
            raise T.Unsupported(POLICY,'actual setup Context/Bus/literal item payload binding required:'+key)
    protected={KEY,CORE+'::activate',POTION+'::activate',LEGACY+'::activate'}
    generic={'item::consume','item::activate'}
    for section in ('calls','literal_methods','literal_calls','helper_signatures','entries','static_calls'):
        for key,rows in contract.get(section,{}).items():
            if section=='calls'and key==CORE+'::activate':continue # exact digest above
            for row in rows if isinstance(rows,list)else[rows]:
                target=str(row.get('owner'))+'::'+str(row.get('method',key.rsplit('::',1)[-1]))if isinstance(row,dict)else''
                if key in protected|generic or isinstance(row,dict)and(row.get('source_method')in protected or target in protected):
                    raise T.Unsupported(POLICY,'Source consume/derived activate cannot be Host replaced')
    for key,row in contract.get('entry_points',{}).items():
        target=str(row.get('owner'))+'::'+str(row.get('method',''))
        if (key=='consume'and row!=ENTRY or key!='consume'and
            (row.get('method')=='consume'or row.get('source_method')in protected or target in protected)):
            raise T.Unsupported(POLICY,'new consume entry/method remap forbidden')
    runtime=json.loads(F.RUNTIME.read_bytes())['items'];resolution=[]
    for kind,(_,row)in enumerate(runtime.items()):
        leaf=row['script'].removeprefix('res://');consume=program.method(leaf,'consume');activate=program.method(leaf,'activate')
        if consume is None or consume[0]!=CORE or activate is None or activate[0]not in (CORE,POTION,LEGACY):
            raise T.Unsupported(POLICY,'registered Item virtual closure differs')
        resolution.append([kind,leaf,consume[0],activate[0],program.lineage(leaf)])
    if len(resolution)!=519:raise T.Unsupported(POLICY,'complete registered519 closure required')
    writers=[]
    for owner,info in program.classes.items():
        if program.fields(owner).get('consumed',(None,))[0]!=CORE:continue
        for method in info.decl.funcs:
            shadows={p.name for p in method.params}|{n.name for n,_,_ in F.walk(method.body)if type(n).__name__=='VarStmt'}
            for n,path,_ in F.walk(method.body):
                if type(n).__name__=='AssignStmt'and(F.symbol_path(n.target)=='self.consumed'or F.symbol_path(n.target)=='consumed'and'consumed'not in shadows):
                    writers.append([owner,method.name,path,digest(n)])
    return {'enabled':True,'domain':'actual_Core_consume_virtual_activate_then_tail_store',
      'sources':copy.deepcopy(SOURCES),'source_universe_sha256':digest({k:F.sha(v.encode())for k,v in program.sources.items()}),
      'declarations':declarations,'consume_ast_sha256':digest(fn),
      'activate_asts':{o:digest(program.method(o,'activate')[1])for o in (CORE,POTION,LEGACY)},
      'specializations':[list(v)for v in SPECIALIZATIONS],'runtime_resolution':resolution,
      'consumed_field':copy.deepcopy(CONSUMED),'consumed_writers':writers,
      'after_effect_binding':copy.deepcopy(AFTER_ROWS),'core_activate_binding_sha256':ACTIVATE_DIGEST,
      'live_bindings':[[s,k,h]for(s,k),h in LIVE_BINDINGS.items()],
      'files':[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in FILES],
      'base_activate_cpp_sha256':F.sha(cpp_function('native_sim_cpp/static_v1/generator/host_methods.inc','EventId rule_activate(').encode())}

def validate(program,contract):
    if contract.get(POLICY,{}).get('enabled')is not True or contract[POLICY]!=make_policy(program,contract):
        raise T.Unsupported(POLICY,'exact consume virtual Source proof missing/off/drifted')

def core_method_allowed(session,leaf,owner,name,args,fn):
    if (owner,name)!=(CORE,'consume'):return False
    if tuple(args)not in SPECIALIZATIONS:raise T.Unsupported(KEY,'unsupported consume argument specialization')
    if not getattr(session,'_consume_dispatch_authenticated',False):
        validate(session.program,session.contract);session._consume_dispatch_authenticated=True
    if session.program.method(CORE,'consume')[1]is not fn or session.program.method(leaf,'consume')[0]!=CORE:
        raise T.Unsupported(KEY,'only actual Core.consume body/MRO may bypass core gate')
    return True

def make_fragment(program,main):
    cfg=copy.deepcopy(main);cfg.setdefault('calls',{}).pop(KEY,None)
    cfg['calls'][AFTER]=copy.deepcopy(AFTER_ROWS);cfg['entry_points']['consume']=copy.deepcopy(ENTRY)
    proof=make_policy(program,cfg)
    refs=[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in FILES]
    def source(o,m):
        actual,fn=program.method(o,m)
        return {'source':actual,'method':m,'effective_source_sha256':F.sha(program.sources[actual].encode()),
                'method_ast_sha256':digest(fn),'frozen_cpp':copy.deepcopy(refs)}
    return {'schema_version':1,'fragment_only':True,'native_passed':False,
      'remove_calls':[KEY],'entry_points':{'consume':copy.deepcopy(ENTRY)},'calls':{AFTER:copy.deepcopy(AFTER_ROWS)},
      POLICY:proof,'source_bindings':{AFTER:source(CORE,'onAfterEffectFinished')},
      'dependency_source_bindings':{POLICY+'::'+o+'::'+m:source(o,m)for o,m in [(CORE,'consume'),(CORE,'activate'),(POTION,'activate'),(LEGACY,'activate')]},
      'cpp_member_includes':['consume_dispatch_atoms.inc'],
      'integration':{'Compiler':'globalvalidate+core_method_allowed for actualCore.consume;normal parameter_prologue/virtual resolution,not a private leaf rewrite',
        'Main':'remove oldconsume calls binding;merge entry/calls/proof/source_refs;old consume source_binding may remain dependency proof',
        'Host':'remove old rule_consume andafter_effect definitions;include new atoms at same location after generated table exists',
        'scope':'entry fixedDamageId,bool;5 standard Source specializations admitted;no extraScalar/animation argument domain. Generated tail write occurs after all synchronous listeners.'}}
