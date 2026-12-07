"""Two actual146 raw-stamina Bool comparisons;no public scalar getter."""
import copy
import json
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

POLICY='dual_stamina_truth'
OWNER='gd_core_items/Exclusive/DualWielding.gd'
CORE='gd_core/CoreItem.gd'
DATA='gd_core/CoreItemData.gd'
CONST='gd_core/CoreConst.gd'
METHOD='getBaseStaminaCost'
KEY='projection::dual_raw_stamina_positive'
BINDING={'args':['item'],'result':'bool','cpp':'h.rule_stamina_base_capable({arg0})',
 'phase':'after_setup','ready_effect':'readonly_no_dispatch','emits_signals':[]}
SOURCES={OWNER:'c44c841c18ea507eedb2d1f210e5085d242b0c61d062dbd7dfa8bfe954b77b06',
 CORE:'c7bd691b0e9236455b3567ce7287765d85e00f66b9bdcb20787759ead8f2277e',
 DATA:'1e166d913af3ba6b58f5b33a40d8f85e66b0ead03f02c682b18fd91fb046c4c6',
 CONST:'a63c014e399b875d9b947477326d04badf69c570936b34918346aade2ec1d606'}
DECL_SHA='9754a40c86629cb54316c2fba228c83bf8d4d4c11d3e35968f4784b8be4862ae'
DECLS={CORE:'4707dc95d98f6a6a9045cfbcd87acc872f2d85ee57e11275af57dad9fb0f2b23',
 DATA:'6e766210e580b3543e1f7d5e9d7cd38256d729d4609ff20e5e745e5d753f9899',
 CONST:'dfd5ae7bfcccdd77cdc4de8013902d3aab81bc40608ca8d641ddd9a21cf77bc2'}
UNIVERSE='6cccf196a7abb1192a751f88e3da657d329ba30873c404d558b3aa84dc13fe0c'
CALLS={'item::isWeapon':'5c8fcf7f182769b9ea9de52ead7de96f24f8c4865adffbb5f7bd2f2bdec5f51a',
 'item::hasType':'569f7d34e91aaac6724d8cf25af18875df0be7b5ee62d472eb51421ee71d89a4',
 'inventory::getItems':'0cfae5649795e2f14149559162dc63605d17a8521f5e7fbbcce78e208c0766e4',
 'item::addSpeed':'d7290be13cc47785a54a01c907baf54c9be69cbe539d3e83d3f4aa10d3204842',
 'item::changeStaminaFactor':'4075fdc98a64fa95572f9ddd635777803d98e48fad047d61c2668991945bc141'}
FIELDS={CORE+'::inventory':'90e768f7c7a4599b321a6b2957e712b45510e228812408ebf98532aca8ab27ca',
 CORE+'::descriptor':'4352a78f1543469e7cd8bb6ad9eafd12d0fd532321660dff1af6578150b39487'}
ATTRS={'item::descriptor':'e535e1499142899e39ea58b504fd80d9a9d4648b4028842b8ca960ffc2d36d55',
 'descriptor::staminaCost':'ccc2e4c2ff83f30cf74ac8da97a294b535cdc446ec39492860a5dec061a8c7af'}
FILES=tuple('native_sim_cpp/'+p for p in (
 'static_v1/generator/stamina_capability_atoms.inc','static_v1/generator/descriptor_atoms.inc',
 'static_v1/generator/descriptor_ref.hpp','static_v1/generator/item_trait_atoms.inc',
 'static_v1/generator/inventory_atoms.inc','static_v1/generator/item_modifier_more_atoms.inc',
 'static_v1/runtime/numeric.hpp','static_v1/catalog/catalog.hpp',
 'versions/1.1.10/native_inline_dispatch.hpp','versions/1.1.10/engine_wrapper.cpp',
 'versions/1.1.10/gen/shards/shard_00.cpp','versions/1.1.10/gen/shards/shard_02.cpp'))

def digest(value):
    return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def nodes(program):
    for owner,expected in SOURCES.items():
        if owner not in program.classes or program.classes[owner].source!=owner or F.sha(program.sources[owner].encode())!=expected:
            raise T.Unsupported(POLICY,'complete actual Source differs:'+owner)
    if digest(program.classes[OWNER].decl)!=DECL_SHA or digest({k:F.sha(v.encode())for k,v in program.sources.items()})!=UNIVERSE:
        raise T.Unsupported(POLICY,'canonical actual146 AST/Source universe differs')
    if any(digest(program.classes[o].decl)!=h for o,h in DECLS.items()):
        raise T.Unsupported(POLICY,'canonical Core getter/type/descriptor AST differs')
    for name,owner in [('DualWielding',OWNER),('CoreItem',CORE),('CoreItemData',DATA),('CoreConst',CONST),('Item','gd_core_items/Item.gd')]:
        if program.by_name.get(name)!=owner or program.by_tree[owner.split('/')[0]].get(name)!=owner:
            raise T.Unsupported(POLICY,'actual class resolution differs:'+name)
    if program.lineage(OWNER)!=[OWNER,'gd_core_items/Item.gd',CORE]:
        raise T.Unsupported(POLICY,'actual146 MRO differs')
    declarations=sorted(o for o,i in program.classes.items()if any(f.name==METHOD for f in i.decl.funcs))
    if declarations!=[CORE]:raise T.Unsupported(POLICY,'raw getter must retain its sole Core declaration')
    global_fn=program.method(OWNER,'canAffect_global')[1]
    prepare=program.method(OWNER,'onPrepare')[1]
    global_and=global_fn.body[0].expr
    prepare_and=prepare.body[0].branches[0][1][0].body[0].branches[0][0]
    result={}
    for method,condition,antecedent in [('canAffect_global',global_and,'item.isWeapon'),('onPrepare',prepare_and,'item.hasType')]:
        comparison=condition.right
        if (type(condition).__name__!='BinExpr' or condition.op!='and' or
            type(condition.left).__name__!='CallExpr' or F.symbol_path(condition.left.callee)!=antecedent or
            type(comparison).__name__!='BinExpr' or comparison.op!='>' or
            type(comparison.left).__name__!='CallExpr' or F.symbol_path(comparison.left.callee)!='item.'+METHOD or comparison.left.args or
            type(comparison.right).__name__!='LitExpr' or comparison.right.kind!='int' or comparison.right.val!=0):
            raise T.Unsupported(POLICY,'whole original lazy weapon and raw Float>Int0 required')
        if (method=='canAffect_global'and condition.left.args or method=='onPrepare'and
            (len(condition.left.args)!=1 or F.symbol_path(condition.left.args[0])!='CoreConst.Type.Weapon')):
            raise T.Unsupported(POLICY,'actual distinct weapon antecedents required')
        result[method]=(condition,comparison)
    return result

def make_policy(program,contract):
    selected=nodes(program)
    methods={fn.name for fn in program.classes[OWNER].decl.funcs}
    protected={OWNER+'::'+m for m in methods}|{CORE+'::'+METHOD}
    generic={METHOD,'item::'+METHOD}|methods|{'item::'+m for m in methods}
    for field in program.classes[OWNER].decl.vars:
        if OWNER+'::'+field.name in contract.get('fields',{}):
            raise T.Unsupported(POLICY,'all actual own state must remain canonical')
    if DATA+'::staminaCost'in contract.get('fields',{}):
        raise T.Unsupported(POLICY,'descriptor raw Float is an attribute,not an injected state cell')
    for section in ('calls','literal_methods','literal_calls','static_calls','entries','helper_signatures','entry_points'):
        for key,rows in contract.get(section,{}).items():
            for row in rows if isinstance(rows,list)else[rows]:
                target=str(row.get('owner'))+'::'+str(row.get('method',key.rsplit('::',1)[-1]))if isinstance(row,dict)else''
                if key in protected or isinstance(row,dict)and(row.get('source_method')in protected or target in protected or
                    key in generic and any(k in row for k in ('cpp','source_method','owner')) or
                    section=='entry_points'and row.get('method')in methods|{METHOD}):
                    raise T.Unsupported(POLICY,'actual146 business/raw getter cannot be Host aliased or remapped')
    for section,expected in [('calls',CALLS),('fields',FIELDS),('attributes',ATTRS)]:
        for key,sha in expected.items():
            if digest(contract.get(section,{}).get(key))!=sha:
                raise T.Unsupported(POLICY,'complete live primitive binding differs:'+key)
    if digest(contract.get('attribute_source_bindings',{}).get('descriptor::staminaCost'))!='97cb2a6e8fb39de6c661927a59f34922f1f0c6be335de5e8afb337df1685b935':
        raise T.Unsupported(POLICY,'raw descriptor Float declaration/producer binding differs')
    if F.sha((F.ROOT/FILES[0]).read_bytes())!='9c5727e7bb5f8d832465897ebe478b42c46b1a289db73425096daf5f657d9e28':
        raise T.Unsupported(POLICY,'existing674-tested raw base predicate changed')
    descriptor_getter=F.sha(cpp_function('native_sim_cpp/static_v1/generator/host_methods.inc',
        'DescriptorRef rule_item_descriptor(EntityId self) const {').encode())
    if descriptor_getter!='39e4da87fc9848e1df169d6b83d1cfd75ac6ed58ea7a60f1c2dd0b6d1634a094':
        raise T.Unsupported(POLICY,'actual live descriptor helper changed')
    runtime=list(json.loads(F.RUNTIME.read_bytes())['items'].values())
    if runtime[146]['script'].removeprefix('res://')!=OWNER:
        raise T.Unsupported(POLICY,'actual registry146 identity differs')
    return {'enabled':True,'domain':'actual146_two_lazy_weapon_raw_stamina_whole_Bool_comparisons',
      'sources':copy.deepcopy(SOURCES),'source_universe_sha256':UNIVERSE,'class_ast_sha256':DECL_SHA,
      'methods':{fn.name:digest(fn)for fn in program.classes[OWNER].decl.funcs},
      'comparisons':{m:{'and_ast_sha256':digest(a),'comparison_ast_sha256':digest(b)}for m,(a,b)in selected.items()},
      'raw_getter_ast_sha256':digest(program.method(CORE,METHOD)[1]),
      'field_declarations':{v.name:digest(v)for v in program.classes[OWNER].decl.vars},
      'binding':copy.deepcopy(BINDING),'primitive_bindings':{s:{k:copy.deepcopy(contract[s][k])for k in e}for s,e in [('calls',CALLS),('fields',FIELDS),('attributes',ATTRS)]},
      'descriptor_getter_cpp_sha256':descriptor_getter,
      'files':[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in FILES],
      'boundary':'Only two original > comparisons,inside untouched lazyand. A true Source isWeapon/hasType antecedent excludes Nullitem;rawgetter Float annotation maps DescriptorNull toFloat0 and>Int0false,matching existingbase_capable. Finite rawdescriptor Float copy/comparison,noActor/RNG/FP arithmetic added. No virtualcanUseStamina/Hogus/no modifiedcost/publicnullableScalar. OriginalactiveBool/checkItems Intcount/equality2 andall speed/stamina/getter/loop/order remain Source. Existing674 component reused only forsamepredicate/descriptor exterior,not whole146 or lifecycle.'}

def validate(program,contract):
    if contract.get(POLICY,{}).get('enabled')is not True or contract[POLICY]!=make_policy(program,contract):
        raise T.Unsupported(POLICY,'complete actual146 comparison proof missing/off/drifted')

def _raw_call(node):
    return (type(node).__name__=='SuperCallExpr'and node.method==METHOD or type(node).__name__=='CallExpr'and
       (type(node.callee).__name__=='IdentExpr'and node.callee.name==METHOD or
        type(node.callee).__name__=='AttrExpr'and node.callee.attr==METHOD))

def _owned_receiver(lowerer,call):
    if type(call).__name__=='SuperCallExpr' or type(call.callee).__name__=='IdentExpr':return True
    recv=call.callee.recv
    return type(recv).__name__=='IdentExpr'and(lowerer.locals.get(recv.name)=='item' or recv.name=='self')

def lower(lowerer,node,path):
    comparison=type(node).__name__=='BinExpr'and node.op=='>'and _raw_call(node.left)
    call=node.left if comparison else node
    if not _raw_call(call):return None
    if lowerer.owner!=OWNER and not _owned_receiver(lowerer,call):return None
    if not comparison:
        raise T.Unsupported(path,'raw stamina scalar remains closed;only exact146 wholecomparison allowed')
    if lowerer.owner!=OWNER or lowerer.leaf!=OWNER or lowerer.current_method not in ('canAffect_global','onPrepare'):
        raise T.Unsupported(path,'raw stamina comparison only at actual146 lazyweapon guard')
    if {'self','CoreConst','inventory',METHOD,'active','weaponSpeed','weaponStamina'}&set(lowerer.locals) or lowerer.locals.get('item')!='item':
        raise T.Unsupported(path,'actual unshadowed Item parameter/loop variable required')
    if not getattr(lowerer.session,'_dual_stamina_authenticated',False):
        validate(lowerer.program,lowerer.contract);lowerer.session._dual_stamina_authenticated=True
    if nodes(lowerer.program)[lowerer.current_method][1]is not node:
        raise T.Unsupported(path,'original comparison node required;not a cloned expression')
    value=lowerer.expr(node.left.callee.recv,path+'.item')
    if value.type!='item' or value.op!='local' or value.data!='item':
        raise T.Unsupported(path,'actual nullableItem local transport required')
    lowerer.require_phase(BINDING,path);lowerer.session.host_calls.add(KEY)
    return T.Value('bool','call',[value],{'key':KEY,'receiver':False,'binding':BINDING})

def make_fragment(program,main):
    refs=[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in FILES]
    def source(owner,method):
        actual,fn=program.method(owner,method)
        return {'source':actual,'method':method,'effective_source_sha256':F.sha(program.sources[actual].encode()),
          'method_ast_sha256':digest(fn),'frozen_cpp':copy.deepcopy(refs)}
    return {'schema_version':1,'fragment_only':True,'native_passed':False,POLICY:make_policy(program,main),
      'dependency_source_bindings':{POLICY+'::'+o+'::'+m:source(o,m)for o,m in [(CORE,METHOD),(CORE,'isWeapon'),(CORE,'hasType'),(DATA,'isWeapon')]},
      'integration':{'prehook':'SessionLowerer._expr:dual_stamina_policy.lower beforegeneric numeric/call path;keepoff/missing/rawcalls failclosed',
        'Main':'mergepolicy anddependency_source_bindings into source_bindings. No calls/entry/field/view/Runtime/CPP include additions.',
        'scope':'No target/whole146/Native byauthor. Existing674 primitive witness reused;Rootgenuine146 target afterhook. OrdinaryrawgetBase getter remainsblocked.',
        'reuse674':'Same pinned stamina_capability_atoms.inc/base_capable,live descriptor getter andrawreadonlyFloat member,Int0 comparison. Old674/16CSR component covers predicate descriptorNull/placeholder/rawcost-vsmodifiedcost/noRNG;doesnot prove Dual active/count/lazy guards/business/lifecycle. Newpure tests cover exact Source/IR;no newatoms/CPP component orRuntime cost beyond generatedpredicate call.'}}
