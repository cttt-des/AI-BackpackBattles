"""Only four original449 root statements inside the frozen trace-off gate.

No strings/arrays/leaf/timer implementation. Caller keeps its ORIGINAL body
list and statement paths;this predicate never slices or renumbers the tail.
"""
import ast,copy,json
from pathlib import Path
import frontend as F
import typed_pass as T
import mr_struggles_policy as MR
from source_identifier_projection import cpp_function

POLICY='strong_demonic_dead_diagnostic'
OWNER='gd_core_items/StrongDemonicFlask.gd'
POTION='gd_core_items/Potion.gd'
ITEM='gd_core_items/Item.gd'
CORE='gd_core/CoreItem.gd'
CTX='gd_core/CoreContext.gd'
RNG='gd_core/CoreRng.gd'
METHOD='drinkStrongDemonicFlask'
PATHS=tuple('$.body['+str(i)+']'for i in range(4))
UNIVERSE='6cccf196a7abb1192a751f88e3da657d329ba30873c404d558b3aa84dc13fe0c'
CALLER='native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp'
CALLER_MARKER='gd::GdVal Gd__gd_core_items__StrongDemonicFlask::fn_drinkStrongDemonicFlask('
GATE='native_sim_cpp/versions/1.1.10/native_inline_dispatch.hpp'
GATE_MARKER='inline bool native_trace_diag_enabled(const GdVal& ctx_val) {'
FLAG_NAMES={'oracle_trace','_stacktrace'}
TABLES=('calls','literal_methods','literal_calls','static_calls','entries','helper_signatures','entry_points')

def digest(value):
    return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def fail(reason):raise T.Unsupported(POLICY,reason)

def python_function(path,name):
    text=(F.ROOT/path).read_text(encoding='utf8')
    found=[n for n in ast.parse(text).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))and n.name==name]
    if len(found)!=1:fail('one exact reused Python function required:'+name)
    return ast.get_source_segment(text,found[0])

def canonical_class(program,owner):
    info=program.classes[owner]
    decl=program.parser.Parser(program.parser.lex_gdscript(program.sources[info.source],info.source),info.source).parse_class()
    if digest(decl)!=digest(info.decl):fail('actual Program AST differs from effective Source:'+owner)

def nodes(program):
    if digest({k:F.sha(v.encode())for k,v in program.sources.items()})!=UNIVERSE:
        fail('complete effective Source universe differs')
    for owner in (OWNER,POTION,ITEM,CORE,CTX,RNG,MR.OWNER,'gd_core/CoreEventBus.gd','gd_core/CoreCombatLog.gd'):
        canonical_class(program,owner)
    if (F.sha(program.sources[OWNER].encode())!=_STATIC['source_sha256'] or
        program.lineage(OWNER)!=[OWNER,POTION,ITEM,CORE] or
        program.by_tree['gd_core_items'].get('StrongDemonicFlask')!=OWNER or
        program.by_tree['gd_core_items'].get('Potion')!=POTION or program.by_name.get('Potion')!=POTION):
        fail('actual449 Source/MRO/Potion resolution differs')
    for name,owner in (('CoreContext',CTX),('CoreRng',RNG)):
        if (program.by_name.get(name)!=owner or program.by_tree['gd_core'].get(name)!=owner or
            program.by_tree['gd_core_items'].get(name)is not None):fail('exact fresh Context/Rng class identity differs')
    for owner in (OWNER,POTION,ITEM,CORE):
        if any(v.name in ('CoreContext','CoreRng','Potion')for v in program.classes[owner].decl.inner_classes):
            fail('lexically shadowed Context/Rng/Potion')
    if any(o!=OWNER and OWNER in program.lineage(o)for o in program.classes):fail('derived449 has no diagnostic authorization')
    decl=program.classes[OWNER].decl
    if {v.name for v in decl.vars}!=set(_STATIC['own_fields'])or {f.name for f in decl.funcs}!=set(_STATIC['own_methods']):
        fail('owned fields/methods differ')
    target=program.method(OWNER,METHOD)
    if target is None or target[0]!=OWNER or [p.name for p in target[1].params]!=['event']:
        fail('original single Event formal method required')
    fn=target[1]
    if len(fn.body)!=9 or [type(s).__name__ for s in fn.body[:4]]!=['VarStmt','VarStmt','ForStmt','ExprStmt']:
        fail('complete four diagnostic roots and original five tail roots required')
    first,names,loop,trace=fn.body[:4]
    if (first.name!='_aff'or first.type_ann is not None or type(first.init).__name__!='CallExpr'or
        F.symbol_path(first.init.callee)!='getAffectedItems'or first.init.args or
        names.name!='_aff_names'or names.type_ann is not None or type(names.init).__name__!='LitExpr'or
        names.init.kind!='str'or names.init.val!=''or loop.var!='_a'or F.symbol_path(loop.seq)!='_aff'or
        len(loop.body)!=1 or type(loop.body[0]).__name__!='AssignStmt'or
        F.symbol_path(loop.body[0].target)!='_aff_names'or loop.body[0].op!='+=' or
        type(trace.expr).__name__!='CallExpr'or F.symbol_path(trace.expr.callee)!='ctx.rng.trace_diag'or
        len(trace.expr.args)!=4 or type(trace.expr.args[0]).__name__!='LitExpr'or trace.expr.args[0].kind!='str'or
        trace.expr.args[0].val!='AFFL'or F.symbol_path(trace.expr.args[3])!='_aff_names'):
        fail('actual complete AFFL prefix shape required')
    # Complete canonical class bytes/AST bind the exact nested String operands,
    # foreach concatenation and trace argument evaluation;none become a new API.
    prefix_nodes={id(n)for stmt in fn.body[:4]for n,_,_ in F.walk(stmt)}
    for node,_,_ in F.walk(fn):
        if type(node).__name__=='IdentExpr'and node.name in ('_aff','_aff_names','_a')and id(node)not in prefix_nodes:
            fail('a removed diagnostic local escaped into actual business')
    tail=fn.body[4:]
    if (F.symbol_path(tail[0].expr.callee)!='drink'or tail[0].expr.args or
        F.symbol_path(tail[1].expr.callee)!='triggerPotion'or [F.symbol_path(v)for v in tail[1].expr.args]!=['event']or
        type(tail[2]).__name__!='VarStmt'or tail[2].name!='affected'or
        F.symbol_path(tail[2].init.callee)!='getAffectedItems'or tail[2].init.args or
        type(tail[3]).__name__!='IfStmt'or F.symbol_path(tail[4].expr.callee)!='activate'or tail[4].expr.args):
        fail('original drink/trigger/current affected/activate tail differs')
    return fn,tuple(fn.body[:4])

def guard_contract(contract):
    """Run unconditionally BEFORE any Host/default-entry lookup,even off."""
    import chess_protocol_policy as Chess
    protected=set(_STATIC['protected'])
    method_names=set(_STATIC['protected_names'])
    canonical={(s,k):v for s,k,v in _STATIC['canonical']}
    for section in TABLES:
        for key,rows in contract.get(section,{}).items():
            if section=='entry_points' and Chess.authorize_entry_extension(contract,key,rows):continue
            if (section,key)in canonical:
                if rows!=canonical[(section,key)]:fail('complete legitimate binding changed:'+key)
                continue
            for row in rows if isinstance(rows,list)else[rows]:
                if not isinstance(row,dict):continue
                method=row.get('method',key.rsplit('::',1)[-1])
                target=str(row.get('owner'))+'::'+str(method)
                implemented=any(k in row for k in ('cpp','source_method','owner'))
                if (key in protected or row.get('source_method')in protected or target in protected or
                    key.rsplit('::',1)[-1]in method_names and implemented or
                    any(x in str(row.get('cpp',''))for x in ('rule_strong_demonic_diag','skip_strong_demonic')) or
                    section=='entry_points'and method in method_names):
                    fail('actual449/Potion business cannot be Host replaced or newly entered:'+section+':'+key)
    for key,value in _STATIC['canonical_other'].items():
        if contract.get(key)!=value:fail('actual callback/timer producer contract changed:'+key)
    for section in ('fields','attributes'):
        for key,row in contract.get(section,{}).items():
            if (section,key)in canonical:
                if row!=canonical[(section,key)]:fail('complete canonical Context/parent state binding changed:'+key)
                continue
            if (key.rsplit('::',1)[-1]in set(_STATIC['own_fields'])or
                key in {o+'::'+f for o in (POTION,'item')for f in _STATIC['parent_fields']}or
                key in (CTX+'::rng','context::rng',CORE+'::ctx','item::ctx')or
                key.rsplit('::',1)[-1]in FLAG_NAMES or isinstance(row,dict)and row.get('owner')==OWNER):
                fail('owned state/fresh Context/Rng/trace flags cannot be injected:'+key)
    for section in ('typed_arrays','typed_dicts','numeric_evolution','private_value_fields'):
        values=contract.get(section,{})
        fields=values.get('fields',{})if section!='private_value_fields'else values
        if any(OWNER+'::'+v in fields for v in _STATIC['own_fields']):fail('foreign family hint on original449 field')
    for(s,k),row in canonical.items():
        if contract.get(s,{}).get(k)!=row:fail('required legitimate binding removed:'+k)

def trace_writer_inventory(program):
    writers=[]
    for owner,info in program.classes.items():
        for fn in info.decl.funcs:
            references=[]
            for n,path,_ in F.walk(fn):
                kind=type(n).__name__
                if kind=='AssignStmt':
                    target=n.target
                    if type(target).__name__=='AttrExpr'and target.attr in FLAG_NAMES:
                        fail('external trace flag writer')
                    if type(target).__name__=='IdentExpr'and target.name in FLAG_NAMES:
                        if owner!=RNG:fail('unproved trace flag owner/writer')
                        references.append([path,digest(n)])
                if kind=='CallExpr'and type(n.callee).__name__=='AttrExpr'and n.callee.attr in ('set','set_deferred','set_indexed'):
                    if any(type(a).__name__=='LitExpr'and a.kind=='str'and a.val in FLAG_NAMES for a in n.args):
                        fail('reflective trace flag writer')
            if references:
                canonical_class(program,owner)
                writers.append([owner,fn.name,digest(fn),references])
    return writers

def frozen_gate():
    """Function and whole-file fingerprints have DISTINCT evidence roles."""
    for path,expected in _STATIC['fixed_inputs'].items():
        if F.sha((F.ROOT/path).read_bytes())!=expected:fail('fixed callback/input schema changed:'+path)
    for path,expected in _STATIC['frozen_cpp'].items():
        if F.sha((F.ROOT/path).read_bytes())!=expected:fail('complete frozen CPP file changed:'+path)
    for path,name,expected in _STATIC['python_functions']:
        if F.sha(python_function(path,name).encode())!=expected:fail('reused trace proof function changed:'+name)
    if MR.DEAD_PROOF_SHA!=_STATIC['dead_proof_sha256']:fail('reused canonical diagnostics document identity changed')
    caller=cpp_function(CALLER,CALLER_MARKER)
    if F.sha(caller.encode())!=_STATIC['caller_function_sha256']:fail('actual full449 caller function changed')
    guard='if (gd::native_trace_diag_enabled(this->f_ctx)) {'
    if caller.count(guard)!=1:fail('one exact caller trace gate required')
    start=caller.index(guard)+len(guard);depth=1;end=start
    while depth and end<len(caller):
        depth+=(caller[end]=='{')-(caller[end]=='}');end+=1
    if depth:fail('unterminated fixed caller gate')
    region,tail=caller[start:end-1],caller[end:]
    if (F.sha(region.encode())!=_STATIC['gate_region_sha256']or
        any(name in region for name in ('fn_drink(', 'fn_triggerPotion(', 'fn_activate('))or
        not all(name in tail for name in ('fn_drink(', 'fn_triggerPotion(', 'fn_getAffectedItems(', 'fn_activate('))):
        fail('only original four-root diagnostic prefix can lie inside gate')
    gate=cpp_function(GATE,GATE_MARKER)
    if F.sha(gate.encode())!=_STATIC['gate_function_sha256']:fail('complete native trace class/AND gate changed')
    raw=(F.RECIPE/'recipe.json').read_bytes();recipe=json.loads(raw)
    row=next(r for r in recipe['postgen_patches']if r['path']=='gen/shards/shard_00.cpp')
    if (F.sha(raw)!=json.loads((F.RECIPE/'recipe.lock.json').read_bytes())['recipe_sha256']or
        F.sha((F.RECIPE/row['patch']).read_bytes())!=row['patch_sha256']or
        F.sha((F.ROOT/CALLER).read_bytes())!=row['after_sha256']):fail('actual caller postgen gate recipe changed')
    return {'path':CALLER,'marker':CALLER_MARKER,'function_sha256':F.sha(caller.encode()),
      'gate_region_sha256':F.sha(region.encode()),'gate_function':{'path':GATE,'marker':GATE_MARKER,'sha256':F.sha(gate.encode())},
      'postgen_patch':row,'frozen_cpp_files':copy.deepcopy(_STATIC['frozen_cpp'])}

def make_policy(program,contract):
    guard_contract(contract);fn,prefix=nodes(program)
    gate=frozen_gate()
    # Reuse the actual established class/install/trace-off proof. Do not trust
    # log mode,a self-reported false flag or just the AFFL function substring.
    reused=MR.trace_projection(program,contract)
    schema=json.loads((F.ROOT/'native_sim_cpp/static_v1/catalog/signal_schema.json').read_bytes())
    signal=next(r for r in schema['signals']if r['name']=='character_damaged')
    if (signal['key']!=12 or signal['payload']!=['i64','event']or
        {(r['owner'],r['method'])for r in signal['emit_sites']}!={('gd_core/CoreCharacter.gd','takeDamage'),('gd_core/CoreCharacter.gd','loseHealth')}):fail('actual callback payload/complete producer set changed')
    return {'enabled':True,'domain':'fresh_public_cabi_exact449_four_diagnostic_roots',
      'source_universe_sha256':UNIVERSE,'source_sha256':_STATIC['source_sha256'],
      'method_ast_sha256':digest(fn),'prefix':[{'path':p,'ast_sha256':digest(n)}for p,n in zip(PATHS,prefix)],
      'tail_ast_sha256':digest(fn.body[4:]),'tail_source_paths':['$.body['+str(i)+']'for i in range(4,9)],
      'gate':gate,'reused_mr_trace_projection':reused,'trace_writers':trace_writer_inventory(program),
      'callback_signal':signal,'canonical_other':copy.deepcopy(_STATIC['canonical_other']),'canonical':copy.deepcopy(_STATIC['canonical']),
      'python_function_pins':copy.deepcopy(_STATIC['python_functions']),'fixed_inputs':copy.deepcopy(_STATIC['fixed_inputs']),
      'files':[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in _STATIC['files']],
      'boundary':'Only gated diagnostic local/query/String roots vanish. Original drink,triggerPotion(event),fresh affected first receiver/mini,activate,all parent Potion callbacks/timers/state remain ordinary Source;no sliced/reindexed body,no new helper or payload domain.'}

def validate(program,contract):
    proof=contract.get(POLICY,{})
    if proof.get('enabled')is not True or proof!=make_policy(program,contract):fail('enabled exact diagnostics proof missing/off/drifted')

def skip_statement(lowerer,stmt,path):
    if lowerer.owner!=OWNER:
        if lowerer.leaf!=OWNER:return False
        # Preserve legitimate parent/foreign ordinary code;reject borrowing one
        # of our ACTUAL private roots without reparsing the whole Program.
        target=lowerer.program.method(OWNER,METHOD)
        if target and any(stmt is n for n in target[1].body[:4]):fail('actual diagnostic root borrowed by foreign owner')
        return False
    if lowerer.current_method!=METHOD:return False
    target=lowerer.program.method(OWNER,METHOD)
    is_original=target and any(stmt is n for n in target[1].body[:4])
    if path not in PATHS:
        if is_original:fail('original diagnostic root moved from exact path')
        return False # normal original business tail,with its original index.
    if lowerer.leaf!=OWNER:fail('diagnostic prefix has no derived leaf authorization')
    if {'self','ctx','CoreRng','CoreContext',*_STATIC['own_fields']}&set(lowerer.locals):fail('actual lifecycle context/state is shadowed')
    if lowerer.locals.get('event')!='event'or lowerer.fields.get('ctx',(None,))[0]!=CORE:
        fail('original typed Event formal/canonical Context declaration required')
    callbacks=getattr(lowerer.session,'callbacks',{})
    records=[callbacks.get((OWNER,OWNER,name,('i64','event')))for name in ('onPlayerDamaged','onOpponentDamaged')]
    if not any(r is not None and not r.get('error')and r.get('provided')==['i64','event']for r in records):
        fail('real character_damaged registered callback closure required')
    if not getattr(lowerer.session,'_strong_demonic_diag_authenticated',False):
        validate(lowerer.program,lowerer.contract);lowerer.session._strong_demonic_diag_authenticated=True
    if not hasattr(lowerer.session,'_strong_demonic_diag_nodes'):
        lowerer.session._strong_demonic_diag_nodes=nodes(lowerer.program)[1]
    prefix=lowerer.session._strong_demonic_diag_nodes
    if stmt is not prefix[PATHS.index(path)]:fail('exact original root identity required;not cloned/new statement')
    audit=getattr(lowerer.session,'pruned_strong_demonic_diagnostics',None)
    if audit is None:audit=lowerer.session.pruned_strong_demonic_diagnostics={}
    audit[(OWNER,METHOD,path)]={'source':OWNER,'method':METHOD,'path':path,'ast_sha256':digest(stmt),
      'gate_region_sha256':lowerer.contract[POLICY]['gate']['gate_region_sha256']}
    return True

def make_fragment(program,main):
    proof=make_policy(program,main);bindings={}
    for owner,names in ((OWNER,_STATIC['own_methods']),(POTION,('prepare','drink','triggerPotion','activate','onStateChanged','_readyInit')),
      (CORE,('connectForCombat','newItemTimer','setup')),(CTX,('_init',)),(RNG,('_init',))):
        for name in names:
            actual,fn=program.method(owner,name)
            bindings[POLICY+'::'+owner+'::'+name]={'source':actual,'method':name,
              'effective_source_sha256':F.sha(program.sources[program.classes[actual].source].encode()),
              'method_ast_sha256':digest(fn),'frozen_cpp':[{'path':p,'sha256':h}for p,h in _STATIC['frozen_cpp'].items()]}
    return {'schema_version':1,'fragment_only':True,'native_passed':False,POLICY:proof,'source_bindings':bindings,
      'integration':{'Compiler':'unconditional guard_contract before Host/entry lookup;enabled validate/cache/report;skip_statement inside existing skip_source_dead_statement before generic lowering. Do not slice/reindex Source body.',
       'Host_Runtime_Main':'No new call/field/type/atom/entry/table. Merge only proof/source bindings;keep ordinary Potion source/generated dispatch/callback/timers.',
       'mandatory':'Existing global validate_source_dead_diagnostics remains mandatory;fresh exact CoreContext/CoreRng input domain only. Off/missing private prefix must failclosed.',
       'pending':'Text only;no Program/factory/suite/finite/Native. Root existing Program factory then tests and normal449 target required;existing primitive/triggerPotion evidence is not whole449 acceptance.'}}

# Captured actual Main/frozen input text only;no Program/factory executed.
_STATIC=json.loads(r'''{"source_sha256":"9cace6fe3c1e98269e81d92ca26451fd7e87c95f38af59bd9085e47dec16a874","own_methods":["canDamage","onTriggerPotion","onPrepare","onPlayerDamaged","onOpponentDamaged","drinkStrongDemonicFlask","healingReductionTimeout","onCombatEnd","_readyInit"],"own_fields":["healingReductionTimer","healingDebuff","damPerDebuff","playerHealthThreshold","opponentHealthThreshold"],"parent_fields":["potionColor","fluidTween","isFull","connector","fluid","fluidGradientTex","fluidGradient","baseFoaminess","baseScroll","baseLevel"],"parent_methods":["prepare","canAffect","isEmpty","fill","empty","drink","consumePotion","onTriggerPotion","triggerPotion","onStateChanged","activate","shopEntered","getAffectedCellsAfterRotate_primary","addToInventory","onRemoveFromInventory","onFusingAsIngredient","onAffectedItemAdded","onAffectedItemRemoved","updateConnector","resetGradient","discard","getStarPosition","_readyInit"],"protected":["gd_core/CoreItem.gd::_readyInit","gd_core/CoreItem.gd::activate","gd_core/CoreItem.gd::consume","gd_core/CoreItem.gd::setup","gd_core_items/Item.gd::_readyInit","gd_core_items/Potion.gd::_readyInit","gd_core_items/Potion.gd::activate","gd_core_items/Potion.gd::addToInventory","gd_core_items/Potion.gd::canAffect","gd_core_items/Potion.gd::consumePotion","gd_core_items/Potion.gd::discard","gd_core_items/Potion.gd::drink","gd_core_items/Potion.gd::empty","gd_core_items/Potion.gd::fill","gd_core_items/Potion.gd::getAffectedCellsAfterRotate_primary","gd_core_items/Potion.gd::getStarPosition","gd_core_items/Potion.gd::isEmpty","gd_core_items/Potion.gd::onAffectedItemAdded","gd_core_items/Potion.gd::onAffectedItemRemoved","gd_core_items/Potion.gd::onFusingAsIngredient","gd_core_items/Potion.gd::onRemoveFromInventory","gd_core_items/Potion.gd::onStateChanged","gd_core_items/Potion.gd::onTriggerPotion","gd_core_items/Potion.gd::prepare","gd_core_items/Potion.gd::resetGradient","gd_core_items/Potion.gd::shopEntered","gd_core_items/Potion.gd::triggerPotion","gd_core_items/Potion.gd::updateConnector","gd_core_items/StrongDemonicFlask.gd::_readyInit","gd_core_items/StrongDemonicFlask.gd::canDamage","gd_core_items/StrongDemonicFlask.gd::drinkStrongDemonicFlask","gd_core_items/StrongDemonicFlask.gd::healingReductionTimeout","gd_core_items/StrongDemonicFlask.gd::onCombatEnd","gd_core_items/StrongDemonicFlask.gd::onOpponentDamaged","gd_core_items/StrongDemonicFlask.gd::onPlayerDamaged","gd_core_items/StrongDemonicFlask.gd::onPrepare","gd_core_items/StrongDemonicFlask.gd::onTriggerPotion"],"protected_names":["_readyInit","activate","addToInventory","canAffect","canDamage","consume","consumePotion","discard","drink","drinkStrongDemonicFlask","empty","fill","getAffectedCellsAfterRotate_primary","getStarPosition","healingReductionTimeout","isEmpty","onAffectedItemAdded","onAffectedItemRemoved","onCombatEnd","onFusingAsIngredient","onOpponentDamaged","onPlayerDamaged","onPrepare","onRemoveFromInventory","onStateChanged","onTriggerPotion","prepare","resetGradient","setup","shopEntered","triggerPotion","updateConnector"],"canonical":[["calls","gd_core/CoreItem.gd::_readyInit",{"args":[],"cpp":"h.rule_base_ready({self})","result":"void"}],["calls","gd_core/CoreItem.gd::activate",[{"args":[],"cpp":"h.rule_activate({self})","emits_signals":["activated"],"result":"event"},{"args":["damage_result"],"cpp":"h.rule_activate({self}, {arg0})","emits_signals":["activated"],"result":"event"},{"args":["damage_result","bool"],"cpp":"h.rule_activate({self}, {arg0}, false, {arg1})","emits_signals":["activated"],"result":"event"},{"animation_override_proof":"Int or Null override only controls empty installed NativeHooks.playActivationAnimation;provided arguments still evaluated before call.","args":["damage_result","bool","bool"],"cpp":"h.rule_activate({self}, {arg0}, {arg2}, {arg1})","emits_signals":["activated"],"result":"event"},{"animation_override_proof":"Int or Null override only controls empty installed NativeHooks.playActivationAnimation;provided arguments still evaluated before call.","args":["damage_result","bool","bool","i64"],"cpp":"h.rule_activate({self}, {arg0}, {arg2}, {arg1})","emits_signals":["activated"],"result":"event"},{"animation_override_proof":"Int or Null override only controls empty installed NativeHooks.playActivationAnimation;provided arguments still evaluated before call.","args":["damage_result","bool","bool","null"],"cpp":"h.rule_activate({self}, {arg0}, {arg2}, {arg1})","emits_signals":["activated"],"result":"event"},{"animation_override_proof":"Int or Null override only controls empty installed NativeHooks.playActivationAnimation;provided arguments still evaluated before call.","args":["null"],"cpp":"h.rule_activate({self}, no_damage, false, true)","emits_signals":["activated"],"result":"event"},{"animation_override_proof":"Int or Null override only controls empty installed NativeHooks.playActivationAnimation;provided arguments still evaluated before call.","args":["null","bool"],"cpp":"h.rule_activate({self}, no_damage, false, {arg1})","emits_signals":["activated"],"result":"event"},{"animation_override_proof":"Int or Null override only controls empty installed NativeHooks.playActivationAnimation;provided arguments still evaluated before call.","args":["null","bool","bool"],"cpp":"h.rule_activate({self}, no_damage, {arg2}, {arg1})","emits_signals":["activated"],"result":"event"},{"animation_override_proof":"Int or Null override only controls empty installed NativeHooks.playActivationAnimation;provided arguments still evaluated before call.","args":["null","bool","bool","i64"],"cpp":"h.rule_activate({self}, no_damage, {arg2}, {arg1})","emits_signals":["activated"],"result":"event"},{"animation_override_proof":"Int or Null override only controls empty installed NativeHooks.playActivationAnimation;provided arguments still evaluated before call.","args":["null","bool","bool","null"],"cpp":"h.rule_activate({self}, no_damage, {arg2}, {arg1})","emits_signals":["activated"],"result":"event"}]],["calls","gd_core/CoreItem.gd::canAffect",{"args":["item"],"cpp":"false","result":"bool"}],["calls","gd_core/CoreItem.gd::canDamage",{"args":[],"cpp":"h.rule_base_can_damage({self})","result":"bool"}],["calls","gd_core/CoreItem.gd::prepare",{"args":[],"cpp":"h.rule_base_prepare({self})","dispatches":["cacheAffectedItemsForCombat","onPrepare"],"result":"void"}],["calls","gd_core/Item.gd::_readyInit",{"args":[],"cpp":"h.rule_base_ready({self})","result":"void"}],["calls","gd_core_items/Bag.gd::_readyInit",{"args":[],"cpp":"h.rule_base_bag_ready({self})","result":"void"}],["calls","gd_core_items/Bag.gd::prepare",{"args":[],"cpp":"h.rule_bag_prepare({self})","dispatches":["canApplyEffect","onPrepare"],"result":"void"}],["calls","gd_core_items/Gems/Gem.gd::_readyInit",{"args":[],"cpp":"h.rule_gem_base_ready({self})","emits_signals":[],"phase":"after_setup","result":"void","source_reduction":"gateItem Str/Null versus Descriptor object is false;preserve parent and Book lookup;no membership consumer in admitted scope"}],["calls","gd_core_items/Item.gd::_readyInit",{"args":[],"cpp":"h.rule_base_ready({self})","result":"void"}],["calls","i64_array::empty",{"args":[],"cpp":"h.rule_array_empty({recv})","ready_effect":"readonly_no_dispatch","result":"bool"}],["calls","i64_enum_view::empty",{"args":[],"cpp":"({recv}).empty()","emits_signals":[],"ready_effect":"readonly_no_dispatch","result":"bool"}],["calls","item::canDamage",{"args":[],"cpp":"h.rule_can_damage({recv})","dispatch_entry":"canDamage","result":"bool"}],["calls","item::triggerPotion",[{"args":[],"cpp":"h.rule_external_trigger_potion({recv}, no_event)","phase":"after_setup","result":"void"},{"args":["event"],"cpp":"h.rule_external_trigger_potion({recv}, {arg0})","phase":"after_setup","result":"void"},{"args":["null"],"cpp":"h.rule_external_trigger_potion({recv}, no_event)","phase":"after_setup","result":"void"}]],["calls","item_array::empty",{"args":[],"cpp":"h.rule_array_empty({recv})","ready_effect":"readonly_no_dispatch","result":"bool"}],["calls","item_view::empty",{"args":[],"cpp":"({recv}.size() == 0)","emits_signals":[],"ready_effect":"readonly_no_dispatch","result":"bool"}],["helper_signatures","gd_core_items/Potion.gd::consumePotion",{"args":["event","bool"],"result":"void"}],["entry_points","_readyInit",{"args":[],"result":"void"}],["entry_points","canAffect",{"args":["item"],"native_truth_projection":"numeric_or_null","result":"bool"}],["entry_points","canDamage",{"args":[],"result":"bool"}],["entry_points","onAffectedItemAdded",{"args":["item","i64"],"result":"void"}],["entry_points","onAffectedItemRemoved",{"args":["item","i64"],"result":"void"}],["entry_points","onCombatEnd",{"args":[],"result":"void"}],["entry_points","onPrepare",{"args":[],"result":"void"}],["entry_points","onStateChanged_bool",{"args":["bool"],"dependency_only":true,"method":"onStateChanged","result":"void"}],["entry_points","onStateChanged_f64",{"args":["f64"],"dependency_only":true,"method":"onStateChanged","result":"void"}],["entry_points","onStateChanged_i64",{"args":["i64"],"dependency_only":true,"method":"onStateChanged","result":"void"}],["entry_points","prepare",{"args":[],"result":"void"}],["entry_points","triggerPotion",{"args":["event"],"optional":true,"result":"void"}],["entry_points","consume",{"args":["damage_result","bool"],"result":"void"}],["fields","gd_core/CoreItem.gd::ctx",{"common_lifecycle_owned":true,"cpp":"h.rule_item_context(self)","do_not_reinitialize_in_ready":true,"emits_signals":[],"field_id":"core_ctx","phase":"after_setup","readonly":true,"source_annotation":"","source_initializer_ast":null,"storage":"base","type":"context"}],["attributes","context::rng",{"cpp":"h.rule_context_rng({recv})","emits_signals":[],"phase":"after_setup","readonly":true,"ready_effect":"readonly_no_dispatch","type":"core_rng"}]],"canonical_other":{"callback_connect":{"binds":"not forwarded in frozenCPP;provided effects evaluated in source order then discarded","cpp":"h.rule_connect_for_combat({self}, {arg0}, SignalKey{{{signal_key}}}, MethodId{{{callback_id}}})","emits_signals":[],"emitters":{"combat_cpp":"h.rule_combat_emitter()","context_cpp":"h.rule_context_emitter()","entity_cpp":"h.rule_entity_emitter({entity})"},"phase":"after_setup","receiver":"self,never emitter;literal leaf method closure mandatory","receiver_field":"gd_core/CoreItem.gd::ctx","source_method":"gd_core/CoreItem.gd::connectForCombat"},"timer_factories":{"gd_core/CoreItem.gd::getTimer":{"cpp":"h.rule_get_timer({self}, rule_timers::NameKey{{{name_key}}})","emits_signals":[],"operation":"lookup","phase":"after_setup","result":"timer"},"gd_core/CoreItem.gd::newItemTimer":{"cpp":"h.rule_new_item_timer({self}, rule_timers::NameKey{{{name_key}}}, MethodId{{{callback_id}}}, {arg0})","emits_signals":[],"operation":"create","phase":"after_setup","result":"timer","timer_dispatch":"phase_only"}}},"frozen_cpp":{"native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp":"1861ed466b996863cb8bceff4b51b54002ff570adde15d750a15c1d3d4cb927b","native_sim_cpp/versions/1.1.10/native_inline_dispatch.hpp":"1df5501470b221ce4d6b0b32e11ae24bc9af869005f010919ebef42e47676f15","native_sim_cpp/versions/1.1.10/engine_wrapper.cpp":"e79389c751de59867441d19ef42c54cf67b4f00c38f34d5929f8c2bea5c0fac5","native_sim_cpp/versions/1.1.10/gen/shards/shard_04.cpp":"d30bf3bf202bf461fc8938df26d91d9c240fe480a64e09e6219650b789b6ea4c","native_sim_cpp/versions/1.1.10/gen/shards/shard_07.cpp":"e04cd30a7943699b237e4146ea0a4d457243c2888e885c5ca05947dccb3cfff2"},"caller_function_sha256":"7da9c1f0486b2e87f39f08ebe3203afad6bc25101de3f7a9fc77a75ea4e8baea","gate_region_sha256":"6fc8bff6913d57b07455a0aee38b915a5aaa0892edda318b7e9593633c868566","gate_function_sha256":"bb3d815705986d1b3e8217c6369254d2183a17c735eee48cfc43f31257ee348d","python_functions":[["native_sim_cpp/static_v1/generator/mr_struggles_policy.py","nodes","18a29cea65afec1bed3628da80a47f37f891fcd069590bb6fc3c70dc4e5ab1bd"],["native_sim_cpp/static_v1/generator/mr_struggles_policy.py","trace_projection","2a55aa6748a65a13e63ca95bee11dc2d626bb3b9f5a699ed69073295ab4aa3d4"]],"dead_proof_sha256":"4b4697fe74c693086166b13203c255a399407e0ee24c2a451b6f809ae684be86","files":["native_sim_cpp/static_v1/generator/mr_struggles_policy.py","native_sim_cpp/static_v1/generator/frontend.py","native_sim_cpp/static_v1/catalog/signal_schema.json","native_sim_cpp/generation/1.1.10/recipe.json","native_sim_cpp/generation/1.1.10/recipe.lock.json"]}''')

_STATIC['fixed_inputs']={'native_sim_cpp/static_v1/catalog/signal_schema.json': 'c2145cd1e2b22c7fb10948fa88d0605d049d806531f3383a69f4437311ad6c7a'}
