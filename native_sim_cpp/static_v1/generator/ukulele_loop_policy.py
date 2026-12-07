"""Exact482 terminal while/break authorization; no rewritten Source business."""
import copy
import json
from contextlib import contextmanager
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

POLICY='ukulele_terminal_loop'
OWNER='gd_core_items/Exclusive/Ukulele.gd'
ITEM='gd_core_items/Item.gd'
CORE='gd_core/CoreItem.gd'
CONST='gd_core/CoreConst.gd'
METHOD='onItemActivated'
KEY=OWNER+'::'+METHOD
PATH='$.body[0]'
BREAK_PATH='$.body[0].body[2].branches[0].body[2]'
MARKER='exact_ukulele_break_scope'
UNIVERSE='6cccf196a7abb1192a751f88e3da657d329ba30873c404d558b3aa84dc13fe0c'
SOURCE_SHA='f25e54228d52fe793f0cbf21f8385d683006291f4fa63cb86084d2007cab1b4a'
FIELDS={'nonMusicalItems','activateIndex','options','speedPerItem','cdAdvance','healAmp','buffs','cold'}
CALL_SHA={
 'item::isCooldownActive':'54cdb56063e8293e807b37f8392e4cf45d6c06910fcc3469ff4f505794f6bc54',
 'item::advanceCooldownPercent':'8d1b5218e4f0ba0c0a4d890dfa588bc9966f60fd94e59007e4b550acfbeacf31',
 'item_array::empty':'39a5d4a71ebb44913eb91eb3d674a33b12ac759a5f888c77fb8a2a5cee4d9463',
 'item_array::size':'6824e24ca4f1227e820512ed3a3cce7d6cc1f2903593a3f1e1839c513273ff4b',
 'item_array::erase':'b7d5642f8d671abed9db4aabbc1939ba459a3b5f694bce61bd25cd7ab01fc6de',
 'item_array::clear':'63f82aceb526170a45981179106bafea68961092fafe9560ccfb3a63f339ec2c',
 'item_array::push_back':'e322aacb343592197b62d237d629a34d7a55891f9acdecf4047a24c2ca45d5ec',
 'core_rng::shuffleEngine':'49e0d3576d143b84f3ed672580d6d460855c211735529503d84d8a037b3e9d41'}
OLD_LOOPS={
 'gd_core_items/Exclusive/BismuthCube.gd::onBuffsChanged':{
  'effective_source_sha256':'b89f92363c5547e2e8b1d618a98eed00c0b03089813d91ac5c43476b54e63a84',
  'method_ast_sha256':'ef0ccd5dc5cccba85f405f7463e8b4161304e41535b798e343e07628ad580736',
  'loop_ast_sha256':'a5b523b0270141113128d8e2e4bc79030f361fdd91813c8e189dcdf648cbe764'},
 'gd_core_items/Exclusive/SpellScrollNature.gd::onItemUsedStamina':{
  'effective_source_sha256':'e7f33b332c5e1ace53eb8316603d5d301d3c01149241f49ec96c42a1ae9985ad',
  'method_ast_sha256':'4d0b34d2abaf68800535ce97ae6087c817e1bf1ad9d0674fd33add64a93ab4ea',
  'loop_ast_sha256':'c6d0d31b5e35235577bc9caf65c75d8f61b4b83070cb64102ee3876e97622c9b'}}
COOLDOWN={'args':[],'cpp':'h.rule_item_cooldown_effect({recv})',
 'external_entry_required':['doCooldownEffect'],'result':'void'}
ACTIVATED_ENTRY={'method':METHOD,'args':['event'],'result':'void','optional':True}
ACTIVATED_CALL=[{'args':['event'],'cpp':'h.rule_external_on_item_activated({recv}, {arg0})',
 'result':'void','phase':'after_setup','external_entry_required':['onItemActivated_external']},
 {'args':['null'],'cpp':'h.rule_external_on_item_activated({recv}, no_event)',
 'result':'void','phase':'after_setup','external_entry_required':['onItemActivated_external']}]
FUNCTIONS=(
 ('native_sim_cpp/static_v1/generator/cooldown_more_atoms.inc','void rule_cooldown_more_advance(',
  '48007ccef93028d6be15f14c59ceb7c662df2586311bf7c307ae60c2f6d11621'),
 ('native_sim_cpp/static_v1/runtime/core_frame.inc','void trigger(',
  '5482c322df89c0bdf4db7e1e5555547177d5eeb95a4b9ca2f1ac436a62f16e0f'),
 ('native_sim_cpp/static_v1/generator/array_atoms.inc','void rule_array_erase(',
  'f08b101f43cd55f31fe2e5caf0ae943fc4fdd2be81cb37c821cdb9a56dec3c01'))
FILES=tuple('native_sim_cpp/'+p for p in (
 'static_v1/generator/array_atoms.inc','static_v1/generator/typed_arrays.hpp',
 'static_v1/generator/cooldown_more_atoms.inc',
 'static_v1/runtime/numeric.hpp','static_v1/runtime/core_frame.inc',
 'static_v1/runtime/event_runtime.hpp','static_v1/runtime/event_bus.hpp',
 'versions/1.1.10/gd_rt.cpp','versions/1.1.10/gen/shards/shard_00.cpp',
 'versions/1.1.10/gen/shards/shard_10.cpp'))

def digest(value):
    return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def fail(reason):raise T.Unsupported(POLICY,reason)

def canonical_class(program,owner):
    """Reparse ONE pinned Source with the existing parser, never a Program."""
    info=program.classes[owner]
    text=program.sources[info.source]
    original=program.parser.Parser(program.parser.lex_gdscript(text,info.source),info.source).parse_class()
    for inner in owner.split('::')[1:]:
        original=next((v for v in original.inner_classes if v.name==inner),None)
        if original is None:fail('inner writer/observer class differs from actual Source')
    if digest(info.decl)!=digest(original):fail('Program AST differs from its actual Source:'+owner)
    return digest(info.decl)

def nodes(program):
    if (digest({s:F.sha(t.encode())for s,t in program.sources.items()})!=UNIVERSE or
        F.sha(program.sources[OWNER].encode())!=SOURCE_SHA):fail('complete Source universe/Ukulele bytes differ')
    for owner in (OWNER,ITEM,CORE,CONST,'gd_core/CoreEventBus.gd','gd_core/CoreRng.gd'):
        canonical_class(program,owner)
    if (program.lineage(OWNER)!=[OWNER,ITEM,CORE] or program.by_name.get('Ukulele')!=OWNER or
        program.by_tree['gd_core_items'].get('Ukulele')!=OWNER or program.by_name.get('CoreConst')!=CONST or
        program.by_tree['gd_core_items'].get('CoreConst')is not None):fail('actual registry class/MRO/resolution differs')
    fn=program.method(OWNER,METHOD)
    if fn is None or fn[0]!=OWNER or len(fn[1].body)!=1:fail('actual terminal callback body required')
    loop=fn[1].body[0]
    if type(loop).__name__!='WhileStmt' or type(loop.cond).__name__!='LitExpr' or loop.cond.kind!='bool' or loop.cond.val is not True:
        fail('original literal-true while required')
    controls=[n for n,_,_ in F.walk(loop.body)if type(n).__name__ in ('BreakStmt','ContinueStmt')]
    if len(controls)!=1 or type(controls[0]).__name__!='BreakStmt':fail('exactly one original break,no continue required')
    branch=loop.body[2]
    if (type(branch).__name__!='IfStmt' or branch.branches[0][1][-1]is not controls[0] or
        F.symbol_path(branch.branches[0][0].callee)!='item.isCooldownActive' or
        F.symbol_path(branch.branches[0][1][0].expr.callee)!='item.advanceCooldownPercent' or
        F.symbol_path(branch.else_body[0].expr.callee)!='nonMusicalItems.erase'):
        fail('original active-advance/index/break and inactive erase branches required')
    # Distinct existing Core loop: observe/pin it,never authorize a Core while.
    core_fn=program.method(CORE,'advanceCooldownPercent')
    core_loops=[n for n,_,_ in F.walk(core_fn[1].body)if type(n).__name__=='WhileStmt']
    if core_fn[0]!=CORE or len(core_loops)!=1:fail('actual synchronous advance trigger loop differs')
    for method in ('isCooldownActive','advanceCooldownPercent'):
        declarations=sorted(o for o,i in program.classes.items()if any(f.name==method for f in i.decl.funcs))
        if declarations!=[CORE]:fail('existing external cooldown primitive acquired an override:'+method)
    if {v.name for v in program.classes[OWNER].decl.vars}!=FIELDS:fail('actual owned field set differs')
    if program.fields(OWNER)['activateIndex'][1].type_ann!='int':fail('original annotated Int index required')
    return fn[1],loop,controls[0],core_fn[1],core_loops[0]

def loop_manifest(program):
    fn,loop,_,_,_=nodes(program)
    return {'effective_source_sha256':SOURCE_SHA,'method_ast_sha256':digest(fn),'loop_ast_sha256':digest(loop)}

def field_inventory(program):
    result={}
    for owner,info in program.classes.items():
        inherited=OWNER in program.lineage(owner)
        for fn in info.decl.funcs:
            touches=[]
            for n,path,_ in F.walk(fn):
                kind=type(n).__name__
                if (kind=='IdentExpr'and inherited and n.name in FIELDS or
                    kind=='AttrExpr'and n.attr in ('nonMusicalItems','activateIndex') or
                    kind=='LitExpr'and n.kind=='str'and n.val in ('nonMusicalItems','activateIndex','options')):
                    touches.append([path,digest(n)])
            if touches:
                # A synthetic foreign writer/observer cannot retain old Source
                # bytes while changing only its Program AST.
                canonical_class(program,owner)
                result[owner+'::'+fn.name]={'method_ast_sha256':digest(fn),'references':touches}
    return result

def guard_contract(contract):
    own={'canAffect','canAffect_secondary','onPrepare',METHOD,'doCooldownEffect','playPickupSound','playDropSound','_readyInit'}
    protected={OWNER+'::'+m for m in own}
    for section in ('calls','literal_methods','literal_calls','static_calls','entries','helper_signatures','entry_points'):
        for key,rows in contract.get(section,{}).items():
            for row in rows if isinstance(rows,list)else[rows]:
                if not isinstance(row,dict):continue
                if section=='calls'and key=='item::doCooldownEffect'and row==COOLDOWN:continue
                if section=='calls'and key=='item::onItemActivated'and rows==ACTIVATED_CALL:continue
                if section=='entry_points'and key=='onItemActivated_external'and row==ACTIVATED_ENTRY:continue
                target=str(row.get('owner'))+'::'+str(row.get('method',key.rsplit('::',1)[-1]))
                if (key in protected or row.get('source_method')in protected or target in protected or
                    key in own|{'item::'+m for m in own}and any(k in row for k in ('cpp','source_method','owner')) or
                    section=='entry_points'and row.get('method')in own and row.get('method')!=key):
                    fail('original Ukulele business cannot be Host aliased/remapped:'+section+':'+key)
    for section in ('fields','attributes'):
        for key,row in contract.get(section,{}).items():
            if key in {o+'::'+n for o in (OWNER,'item')for n in FIELDS}or isinstance(row,dict)and row.get('owner')==OWNER:
                fail('all Ukulele fields remain canonical generated state')

def make_policy(program,contract):
    fn,loop,brk,core_fn,core_loop=nodes(program);guard_contract(contract)
    if (contract.get('calls',{}).get('item::doCooldownEffect')!=COOLDOWN or
        contract.get('calls',{}).get('item::onItemActivated')!=ACTIVATED_CALL or
        contract.get('entry_points',{}).get('onItemActivated_external')!=ACTIVATED_ENTRY):
        fail('existing virtual cooldown/activation dispatch and external callback signature required')
    whiles=contract.get('source_while_loops',{})
    if whiles.get('enabled')is not True or whiles.get('domain')!='source_bound_scalar_while':fail('existing scalar while interface required')
    for key,row in {**OLD_LOOPS,KEY:loop_manifest(program)}.items():
        if whiles.get('loops',{}).get(key)!=row:fail('exact loop row differs:'+key)
    for key,sha in CALL_SHA.items():
        if digest(contract.get('calls',{}).get(key))!=sha:fail('existing live array/cooldown/shuffle binding differs:'+key)
    for path,marker,sha in FUNCTIONS:
        if F.sha(cpp_function(path,marker).encode())!=sha:fail('actual advance/trigger/erase CPP differs:'+marker)
    runtime=list(json.loads(F.RUNTIME.read_bytes())['items'].values())
    if runtime[482]['script'].removeprefix('res://')!=OWNER:fail('registry482 differs')
    return {'enabled':True,'domain':'actual482_original_terminal_while_and_single_break',
      'source_universe_sha256':UNIVERSE,'Source':{'path':OWNER,'sha256':SOURCE_SHA},
      'class_ast_sha256':digest(program.classes[OWNER].decl),
      'owned_methods':{f.name:digest(f)for f in program.classes[OWNER].decl.funcs},
      'owned_fields':{v.name:digest(v)for v in program.classes[OWNER].decl.vars},
      'loop':loop_manifest(program),'break_ast_sha256':digest(brk),'old_loops':copy.deepcopy(OLD_LOOPS),
      'core_advance':{'method_ast_sha256':digest(core_fn),'while_ast_sha256':digest(core_loop),
        'scope':'existing percent advance may trigger/reenter;not a second Ukulele opt-in'},
      'field_writer_reader_inventory':field_inventory(program),
      'bindings':{k:copy.deepcopy(contract['calls'][k])for k in CALL_SHA},
      'existing_virtuals':{'cooldown':copy.deepcopy(COOLDOWN),'activated':copy.deepcopy(ACTIVATED_CALL),
        'activated_entry':copy.deepcopy(ACTIVATED_ENTRY)},
      'functions':[{'path':p,'marker':m,'sha256':s}for p,m,s in FUNCTIONS],
      'files':[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in FILES],
      'scope':'Only original literal-true while and unique break. No Continue,AST rewrite,iteration cap,new helper/state/family. Live post-advance index/size,all registration/EngineRNG/Float math remain Source.'}

def validate(program,contract):
    proof=contract.get(POLICY,{})
    if proof.get('enabled')is not True or proof!=make_policy(program,contract):fail('complete loop authorization missing/off/drifted')

def authorize_while(lowerer,stmt,path):
    if lowerer.owner!=OWNER:return None
    if (getattr(lowerer,'leaf',None)!=OWNER or getattr(lowerer,'current_method',None)!=METHOD or path!=PATH):
        fail('Ukulele while requires its actual owner/leaf/method/path')
    if {'self','nonMusicalItems','activateIndex','options','CoreConst','inventory','character'}&set(lowerer.locals):
        fail('original field/class/actor resolution is shadowed')
    session=getattr(lowerer,'session',lowerer)
    if not getattr(session,'_ukulele_loop_authenticated',False):
        validate(lowerer.program,lowerer.contract);session._ukulele_loop_authenticated=True
    _,loop,brk,_,_=nodes(lowerer.program)
    if stmt is not loop:fail('new/cloned while is not actual Source node')
    return {**loop_manifest(lowerer.program),MARKER:POLICY,'break_ast_sha256':digest(brk)}

def _break_identity(program):
    # Identity lookup only. Full Source/AST proof is required by loop scope.
    try:return program.method(OWNER,METHOD)[1].body[0].body[2].branches[0][1][-1]
    except (KeyError,AttributeError,IndexError,TypeError):return None

def authorize_control(lowerer,stmt,path):
    """Root calls BEFORE its ordinary Break/Continue depth guard."""
    scope=getattr(lowerer,'_ukulele_active_loop',None)
    if scope is not None:
        if (lowerer.owner!=OWNER or getattr(lowerer,'leaf',None)!=OWNER or
            getattr(lowerer,'current_method',None)!=METHOD or
            type(stmt).__name__!='BreakStmt' or stmt is not scope['break'] or path!=BREAK_PATH):
            fail('loop depth cannot authorize another break/continue/path/nested loop')
        return True
    if lowerer.owner==OWNER or stmt is _break_identity(lowerer.program):
        fail('actual Ukulele break requires its active exact while body scope')
    return None

@contextmanager
def loop_control_scope(lowerer,stmt,path,proof):
    if lowerer.owner!=OWNER:
        if proof.get(MARKER)==POLICY:fail('Ukulele loop proof cannot move to foreign owner')
        yield;return
    expected=authorize_while(lowerer,stmt,path)
    if proof!=expected:fail('body scope requires same exact authenticated loop proof')
    previous=getattr(lowerer,'source_i64_loop_depth',0)
    previous_scope=getattr(lowerer,'_ukulele_active_loop',None)
    if previous_scope is not None:fail('nested loop cannot inherit Ukulele break permission')
    # Existing control IR/emitter are reused;only this whole frozen body has
    # one real Break and no Continue/nested loop. Permission cannot leak.
    lowerer.source_i64_loop_depth=previous+1
    lowerer._ukulele_active_loop={'break':nodes(lowerer.program)[2]}
    try:yield
    finally:
        lowerer.source_i64_loop_depth=previous
        lowerer._ukulele_active_loop=previous_scope

def make_fragment(program,main):
    cfg=copy.deepcopy(main);cfg.setdefault('source_while_loops',{'enabled':True,'domain':'source_bound_scalar_while','loops':{}})['loops'][KEY]=loop_manifest(program)
    return {'schema_version':1,'fragment_only':True,'native_passed':False,
      'source_while_loops':{'enabled':True,'domain':'source_bound_scalar_while','loops':{KEY:loop_manifest(program)}},
      POLICY:make_policy(program,cfg),'integration':{
        'require_source_while':'First authorize_while(self,stmt,path);return nonNone proof;otherwise existing old scalar while checks unchanged.',
        'while_body':'Only inner=self.statements(stmt.body,...) inside with loop_control_scope(self,stmt,at,proof). Old loops no-op;finally restores existing permission.',
        'loop_control':'Call authorize_control(self,stmt,at) BEFORE existing Break/Continue depth guard. Exact original break/node/path only;foreign controls inside active scope raise even with nonzero depth.',
        'Compiler':'Import/global validate+guard/report;merge only one source_while_loops row. No CppEmitter/Runtime/Host changes.',
        'scope':'No Source AST edit,handwritten callback,new loop algorithm or generic break/continue. Actual finite482/Native pending Root.'}}
