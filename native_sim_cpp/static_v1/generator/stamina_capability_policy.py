"""Spell421 capability truth+one original while;no generic nullable Bool API."""
import copy
import json
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

POLICY='stamina_capability_consumers'
CORE='gd_core/CoreItem.gd'
DATA='gd_core/CoreItemData.gd'
SPELL='gd_core_items/Exclusive/SpellScrollNature.gd'
HOGUS='gd_core_items/Exclusive/HogusBogus.gd'
METHOD='canUseStamina'
LOOP=SPELL+'::onItemUsedStamina'
KEY=CORE+'::'+METHOD
ENTRY={'args':[],'result':'bool'}
BASE={'args':[],'result':'bool','phase':'after_setup','emits_signals':[],
    'ready_effect':'readonly_no_dispatch','cpp':'h.rule_stamina_base_capable({self})'}
TRUTH={'args':['item'],'result':'bool','phase':'after_setup','emits_signals':[],
    'ready_effect':'readonly_no_dispatch','cpp':'h.rule_spell_stamina_truth({arg0})'}
DESCRIPTOR_ATTRIBUTE={'cpp':'h.template rule_descriptor_scalar<&catalog::ItemMetadata::stamina_cost>({recv}, F64{{0.0}})',
    'emits_signals':[],'phase':'after_setup','readonly':True,
    'ready_effect':'readonly_no_dispatch','type':'f64'}
HASHES={SPELL:'e7f33b332c5e1ace53eb8316603d5d301d3c01149241f49ec96c42a1ae9985ad',
    HOGUS:'f2f022b696e1c64902dd50be8eaea5dd121a144368db10bff09fdd0c3deb1bb5',
    CORE:'c7bd691b0e9236455b3567ce7287765d85e00f66b9bdcb20787759ead8f2277e',
    DATA:'1e166d913af3ba6b58f5b33a40d8f85e66b0ead03f02c682b18fd91fb046c4c6'}
# Fixed original primitive contracts,not merely recognizable helper substrings.
PRODUCERS={
 'character::getMana':'9607be5443c4a8fa82de12c43bb7a5d81411338369c28e163f27572ea1227d78',
 CORE+'::character':'6c2acf0fcc8f7696cf3e02119c7ff935a61a90fa7e0a6015cc5ffc7f114b92de',
 CORE+'::useMana':'ea104bdb6e0621b0d203d129baddb12e4a4f7779dc588723d9dbf16547098c68',
 CORE+'::giveStamina':'95e435ff5af0d768bc2a183c76c644840f88fd42b64e469e43497f5e7fef0a64',
 CORE+'::activate':'5ca50ffd0485fcb2941301269b1d03e71784f8f74850cf55c433eed970f80b0d'}
FILES=tuple('native_sim_cpp/'+p for p in (
 'static_v1/generator/stamina_capability_atoms.inc','static_v1/generator/descriptor_atoms.inc',
 'static_v1/generator/descriptor_ref.hpp','static_v1/runtime/numeric.hpp',
 'static_v1/runtime/battle_state.hpp','static_v1/catalog/catalog.hpp',
 'static_v1/catalog/signal_schema.json','versions/1.1.10/engine_wrapper.cpp',
 'versions/1.1.10/gen/shards/shard_00.cpp','versions/1.1.10/gen/shards/shard_02.cpp',
 'versions/1.1.10/gen/shards/shard_08.cpp'))

def digest(value):
    return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def nodes(program):
    for owner,expected in HASHES.items():
        if (owner not in program.classes or program.classes[owner].source!=owner or
            F.sha(program.sources[owner].encode())!=expected):
            raise T.Unsupported(POLICY,'complete actual Source differs:'+owner)
    for name,owner in (('CoreItem',CORE),('CoreItemData',DATA),('Item','gd_core_items/Item.gd')):
        if program.by_name.get(name)!=owner:
            raise T.Unsupported(POLICY,'actual class receiver identity differs:'+name)
    for owner in (SPELL,HOGUS):
        if program.lineage(owner)!=[owner,'gd_core_items/Item.gd',CORE]:
            raise T.Unsupported(POLICY,'actual Item lineage required')
    declarations={name:sorted(owner for owner,info in program.classes.items()
        if any(fn.name==name for fn in info.decl.funcs))for name in (METHOD,'getBaseStaminaCost')}
    if declarations!={METHOD:sorted([CORE,HOGUS]),'getBaseStaminaCost':[CORE]}:
        raise T.Unsupported(POLICY,'complete capability/raw-cost override set differs')
    base=program.method(CORE,METHOD)[1];override=program.method(HOGUS,METHOD)[1]
    if (base.params or override.params or len(override.body)!=1 or
        type(override.body[0]).__name__!='ReturnStmt' or
        type(override.body[0].expr).__name__!='LitExpr' or
        override.body[0].expr.kind!='bool' or override.body[0].expr.val is not True):
        raise T.Unsupported(POLICY,'actual Hogus literal true Source override required')
    owner,fn=program.method(SPELL,'canAffect')
    call=fn.body[0].expr
    if (owner!=SPELL or len(fn.body)!=1 or len(fn.params)!=1 or fn.params[0].name!='item' or
        type(fn.body[0]).__name__!='ReturnStmt' or type(call).__name__!='CallExpr' or
        type(call.callee).__name__!='AttrExpr' or call.callee.attr!=METHOD or call.args or
        type(call.callee.recv).__name__!='IdentExpr' or call.callee.recv.name!='item'):
        raise T.Unsupported(POLICY,'whole original capability return expression required')
    _,callback=program.method(SPELL,'onItemUsedStamina')
    loops=[n for n,_,_ in F.walk(callback.body)if type(n).__name__=='WhileStmt']
    if len(loops)!=1 or any(type(n).__name__ in ('BreakStmt','ContinueStmt')for n,_,_ in F.walk(loops[0])):
        raise T.Unsupported(POLICY,'one complete original while with no cap/break required')
    return call,callback,loops[0],declarations

def loop_manifest(program):
    _,fn,loop,_=nodes(program)
    return {'effective_source_sha256':HASHES[SPELL],'method_ast_sha256':digest(fn),'loop_ast_sha256':digest(loop)}

def make_policy(program,contract):
    call,callback,loop,declarations=nodes(program)
    if contract.get('calls',{}).get(KEY)!=BASE or 'item::'+METHOD in contract.get('calls',{}):
        raise T.Unsupported(POLICY,'private common base only;no generic nullable Item Bool binding')
    if contract.get('attributes',{}).get('descriptor::staminaCost')!=DESCRIPTOR_ATTRIBUTE:
        raise T.Unsupported(POLICY,'raw readonly descriptor scalar binding differs')
    if contract.get('entry_points',{}).get(METHOD)!=ENTRY or contract['entry_points'].get('canAffect')!={
        'args':['item'],'native_truth_projection':'numeric_or_null','result':'bool'}:
        raise T.Unsupported(POLICY,'actual virtual table and original Native-truth consumer required')
    for owner in (SPELL,HOGUS):
        for field in program.classes[owner].decl.vars:
            if owner+'::'+field.name in contract.get('fields',{}):
                raise T.Unsupported(POLICY,'all real own state remains canonical:'+owner+'::'+field.name)
    declared={SPELL:{fn.name for fn in program.classes[SPELL].decl.funcs},HOGUS:{METHOD}}
    owned={o+'::'+m for o,names in declared.items()for m in names}
    for section in ('calls','literal_methods','entries','entry_points','helper_signatures'):
        for key,rows in contract.get(section,{}).items():
            rows=rows if isinstance(rows,list)else[rows]
            if key in owned or any(isinstance(row,dict)and(row.get('source_method')in owned or
                row.get('owner')in declared and row.get('method',key.rsplit('::',1)[-1])in declared[row['owner']])for row in rows):
                raise T.Unsupported(POLICY,'actual consumer/override Source cannot be Host replaced')
    for key,expected in PRODUCERS.items():
        if digest(contract.get('calls',{}).get(key))!=expected:
            raise T.Unsupported(POLICY,'complete live loop primitive differs:'+key)
    while_policy=contract.get('source_while_loops',{})
    if (while_policy.get('enabled')is not True or while_policy.get('domain')!='source_bound_scalar_while' or
        while_policy.get('loops',{}).get(LOOP)!=loop_manifest(program)):
        raise T.Unsupported(POLICY,'only original callback while manifest required')
    runtime=json.loads(F.RUNTIME.read_bytes())['items']
    for owner,ids in ((SPELL,[421]),(HOGUS,[225])):
        if [i for i,r in enumerate(runtime.values())if r['script'].removeprefix('res://')==owner]!=ids:
            raise T.Unsupported(POLICY,'actual registry/MRO consumer identity differs')
    schema=json.loads((F.ROOT/'native_sim_cpp/static_v1/catalog/signal_schema.json').read_bytes())
    row=next(r for r in schema['signals']if r['name']=='used_stamina')
    if row['payload']!=['f64']:raise T.Unsupported(POLICY,'actual stamina callback Float payload required')
    writers=[]
    for owner,info in program.classes.items():
        for fn in info.decl.funcs:
            for node,path,_ in F.walk(fn.body):
                if type(node).__name__!='AssignStmt':continue
                target=node.target
                if (type(target).__name__=='AttrExpr'and target.attr=='staminaCost' or
                    program.fields(owner).get('staminaCost',(None,))[0]==DATA and
                    F.symbol_path(target)in('staminaCost','self.staminaCost')):
                    writers.append([owner,fn.name,path,digest(node)])
                    if owner!=DATA:
                        raise T.Unsupported(POLICY,'new external raw descriptor stamina writer')
    return {'enabled':True,'domain':'spell421_whole_native_truth_capability_and_exact_while',
        'source_universe_sha256':digest({k:F.sha(v.encode())for k,v in program.sources.items()}),
        'sources':copy.deepcopy(HASHES),'declarations':declarations,
        'node_sha256':digest(call),'while':loop_manifest(program),
        'definitions':{o+'::'+m:digest(program.method(o,m)[1])for o,m in
            ((CORE,METHOD),(CORE,'getBaseStaminaCost'),(HOGUS,METHOD))},
        'descriptor_stamina_writers':writers,'used_stamina_signal':row,
        'descriptor_binding':copy.deepcopy(contract.get('attributes',{}).get('descriptor::staminaCost')),
        'descriptor_source_binding':copy.deepcopy(contract.get('attribute_source_bindings',{}).get('descriptor::staminaCost')),
        'base_binding':copy.deepcopy(BASE),'truth_binding':copy.deepcopy(TRUTH),
        'producer_bindings':{k:copy.deepcopy(contract['calls'][k])for k in PRODUCERS},
        'primitive_files':[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in FILES],
        'descriptor_getter':F.sha(cpp_function('native_sim_cpp/static_v1/generator/host_methods.inc',
            'DescriptorRef rule_item_descriptor(EntityId self) const {').encode()),
        'boundary':'Projection only at original421.canAffect Native-truth return. Nullmethod resultNull becomes original truthfalse;not genericNullBool. Nonnull uses actual generated Core/Hogus dispatch and raw live DescriptorRef staminaCost>Int0,not modified cost. While is original Source;no cap/floor/batching/terminal or good() shortcut;caller ANF+live fields/Mana/listeners/parent/FP retained.'}

def validate(program,contract):
    if contract.get(POLICY,{}).get('enabled')is not True or contract[POLICY]!=make_policy(program,contract):
        raise T.Unsupported(POLICY,'complete capability/loop proof missing or changed')

def lower(lowerer,node,path):
    kind=type(node).__name__;candidate=(kind=='SuperCallExpr'and node.method==METHOD or
        kind=='CallExpr'and(type(node.callee).__name__=='IdentExpr'and node.callee.name==METHOD or
        type(node.callee).__name__=='AttrExpr'and node.callee.attr==METHOD))
    if not candidate:return None
    if (lowerer.owner!=SPELL or lowerer.leaf!=SPELL or lowerer.current_method!='canAffect' or
        not getattr(lowerer,'native_truth_entry',False) or kind!='CallExpr'):
        raise T.Unsupported(path,'capability result only at original421 Native-truth return')
    if {'self','ctx','canUseStamina','staminaAcc','staminaNeeded','stamina','manaNeeded'}&set(lowerer.locals):
        raise T.Unsupported(path,'capability receiver/own state is shadowed')
    if not getattr(lowerer.session,'_stamina_capability_authenticated',False):
        validate(lowerer.program,lowerer.contract);lowerer.session._stamina_capability_authenticated=True
    if nodes(lowerer.program)[0]is not node or lowerer.locals.get('item')!='item':
        raise T.Unsupported(path,'original unshadowed actual Item parameter/node required')
    value=lowerer.expr(node.callee.recv,path+'.item')
    if value.type!='item' or value.op!='local' or value.data!='item':
        raise T.Unsupported(path,'actual nullable Item identity transport required')
    lowerer.require_phase(TRUTH,path)
    lowerer.session.host_calls.add('projection::spell_stamina_truth')
    return T.Value('bool','call',[value],{'key':'projection::spell_stamina_truth','receiver':False,'binding':TRUTH})

def make_fragment(program,main):
    cfg=copy.deepcopy(main)
    cfg.setdefault('calls',{})[KEY]=copy.deepcopy(BASE)
    cfg.setdefault('entry_points',{})[METHOD]=copy.deepcopy(ENTRY)
    cfg.setdefault('source_while_loops',{'enabled':True,'domain':'source_bound_scalar_while','loops':{}})['loops'][LOOP]=loop_manifest(program)
    refs=[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in FILES]
    def source(owner,method):
        actual,fn=program.method(owner,method)
        return {'source':actual,'method':method,'effective_source_sha256':F.sha(program.sources[program.classes[actual].source].encode()),'method_ast_sha256':digest(fn),'frozen_cpp':copy.deepcopy(refs)}
    fragment={'schema_version':1,'fragment_only':True,'native_passed':False,'calls':{KEY:copy.deepcopy(BASE)},
        'entry_points':{METHOD:copy.deepcopy(ENTRY)},
        'source_while_loops':{'enabled':True,'domain':'source_bound_scalar_while','loops':{LOOP:loop_manifest(program)}},
        'source_bindings':{KEY:source(CORE,METHOD)},
        'dependency_source_bindings':{'source_while::Spell.onItemUsedStamina':source(SPELL,'onItemUsedStamina'),
            CORE+'::getBaseStaminaCost':source(CORE,'getBaseStaminaCost'),HOGUS+'::canUseStamina':source(HOGUS,METHOD)},
        'integration':{'prehook':'P.lower before generic bound-call path','Host':'include stamina_capability_atoms.inc after descriptor helpers',
            'table':'merge entry_points.canUseStamina;actual generated table preserves Hogus Source',
            'while':'UNION one loops key into existing while policy;do not replace Bismuth',
            'scope':'No target/whole/Native run by author;Root/402 existingProgram only for proof and narrow tests.'}}
    cfg.setdefault('source_bindings',{}).update(fragment['source_bindings']);cfg['source_bindings'].update(fragment['dependency_source_bindings'])
    fragment[POLICY]=make_policy(program,cfg)
    return fragment
