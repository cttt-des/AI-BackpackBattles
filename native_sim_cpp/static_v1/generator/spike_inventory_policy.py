"""Two exact Source consumers;no leaf rewrite or general inventory operation."""
import copy
import json
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

POLICY='spike_inventory_consumers'
CORE='gd_core/CoreItem.gd'
ITEM='gd_core_items/Item.gd'
CHAR='gd_core/CoreCharacter.gd'
GRID='gd_core/CoreGrid.gd'
SOURCE='gd_core/CoreDamageSource.gd'
CONST='gd_core/CoreConst.gd'
THORN='gd_core_items/Exclusive/ThornElemental.gd'
SOLAR='gd_core_items/Exclusive/Solaris.gd'
SOURCES={THORN:'f364ee9c1244c2e747b0c1d92317b47104c08c0fbf3885559f469a686256cf92',
 SOLAR:'a29f8d2166454a4675cbf883cab14f53dc6340b601386703622968850d01fd2b',
 CONST:'a63c014e399b875d9b947477326d04badf69c570936b34918346aade2ec1d606',
 CORE:'c7bd691b0e9236455b3567ce7287765d85e00f66b9bdcb20787759ead8f2277e',
 ITEM:'4aeeab99c134462ba5abc80157ee7b676a17c644f1993d86dcd6c14f6300217e',
 CHAR:'f057357214d169af1ce66114c42286801e69a321e7f1123cfab8f45419d42f15',
 GRID:'7a5b537c596f871fbc9bae325ba3f649c741b23608ee9289344624b798b8b8e3',
 SOURCE:'2c7f0258e0abeacccbe33887c3f3e06c1d3693cbb301e54b5bcb14188812f8d0'}
METHODS={'changeSpikesCritChancePercent','changeBuffAmplification_allItems'}
BINDINGS={
 'character::changeSpikesCritChancePercent':{'args':['f64'],'result':'void',
  'cpp':'h.rule_thorn_spike_crit({recv}, {arg0})','phase':'after_setup','emits_signals':[]},
 'inventory::changeBuffAmplification_allItems':{'args':['i64','f64'],'result':'void',
  'cpp':'h.rule_solaris_inventory_amp({recv}, {arg0}, {arg1})','phase':'after_setup','emits_signals':[]}}
INVENTORY={'common_lifecycle_owned':True,'cpp':'h.rule_item_inventory(self)',
 'do_not_reinitialize_in_ready':True,'field_id':'core_inventory','phase':'after_setup',
 'readonly':True,'ready_effect':'readonly_no_dispatch','storage':'base','type':'inventory'}
PRODUCERS={CORE+'::character':{'args':[],'cpp':'h.rule_base_character({self})','result':'character'},
 CORE+'::getChance':{'args':[],'cpp':'h.rule_base_get_chance({self})','result':'f64'},
 CORE+'::getChance2':{'args':[],'cpp':'h.rule_base_get_chance({self}, 2)','result':'f64'},
 CORE+'::getNumAffectedItems':[{'args':[],'cpp':'h.rule_num_affected_items({self})','dispatches':['getAffectedItems'],'result':'i64'},
  {'args':['i64'],'cpp':'h.rule_num_affected_items({self}, {arg0})','dispatches':['getAffectedItems'],'result':'i64'}],
 'inventory::getItemsAndGems':{'args':[],'cpp':'h.rule_inventory_items_and_gems({recv})','emits_signals':[],
  'ready_effect':'readonly_no_dispatch','result':'item_view'},
 'item::changeAmplificiationChancePercent':{'args':['i64','f64'],'result':'void',
  'cpp':'h.rule_item_single_amplification({recv}, {arg0}, {arg1})','phase':'after_setup','emits_signals':[]}}
DECLARATIONS={'changeSpikesCritChancePercent':[CHAR], 'changeBuffAmplification_allItems':[GRID],
 'getItemsAndGems':[GRID],'getGemsNoNull':[CORE],
 'changeAmplificiationChancePercent':[CORE],'addCritChancePercent':sorted([CORE,SOURCE])}
DEPENDENCIES={CHAR:('changeSpikesCritChancePercent','_init','cleanse','applySpikes'),
 GRID:('changeBuffAmplification_allItems','getItemsAndGems'),
 SOURCE:('addCritChancePercent','getCritChancePercent','setDamage'),
 CORE:('changeAmplificiationChancePercent','getGemsNoNull','setup','character','getChance','getChance2','getNumAffectedItems')}
FILES=tuple('native_sim_cpp/'+p for p in (
 'static_v1/generator/spike_inventory_atoms.inc','static_v1/generator/inventory_atoms.inc',
 'static_v1/generator/item_modifier_more_atoms.inc','static_v1/generator/services_ref.hpp',
 'static_v1/runtime/numeric.hpp','static_v1/runtime/battle_state.hpp','static_v1/runtime/lifecycle.hpp',
 'static_v1/runtime/damage_runtime.hpp','static_v1/runtime/core_runtime.hpp','static_v1/catalog/catalog.hpp',
 'versions/1.1.10/gen/shards/shard_00.cpp','versions/1.1.10/gen/shards/shard_02.cpp',
 'versions/1.1.10/gen/shards/shard_10.cpp','versions/1.1.10/gen/shards/shard_12.cpp',
 'versions/1.1.10/gen/shards/shard_13.cpp'))
FUNCTIONS=(('native_sim_cpp/static_v1/generator/host_methods.inc','struct RuleItemView {'),
 ('native_sim_cpp/static_v1/generator/host_methods.inc','template<class Function> void rule_gems('),
 ('native_sim_cpp/static_v1/generator/host_methods.inc','EntityId rule_base_character('))

def digest(value):
    return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def nodes(program):
    for owner,expected in SOURCES.items():
        if (owner not in program.classes or program.classes[owner].source!=owner or
            F.sha(program.sources[owner].encode())!=expected):
            raise T.Unsupported(POLICY,'complete actual Source differs:'+owner)
    for name,owner in [('CoreItem',CORE),('Item',ITEM),('CoreCharacter',CHAR),('CoreGrid',GRID),('CoreDamageSource',SOURCE),('CoreConst',CONST)]:
        if program.by_name.get(name)!=owner:raise T.Unsupported(POLICY,'actual class identity differs:'+name)
    for leaf in (THORN,SOLAR):
        if program.lineage(leaf)!=[leaf,ITEM,CORE]:raise T.Unsupported(POLICY,'actual leaf MRO differs')
    declarations={m:sorted(o for o,c in program.classes.items()if any(f.name==m for f in c.decl.funcs))for m in DECLARATIONS}
    if declarations!=DECLARATIONS:raise T.Unsupported(POLICY,'complete virtual declaration inventory differs')
    found={}
    for leaf,name in [(THORN,'changeSpikesCritChancePercent'),(SOLAR,'changeBuffAmplification_allItems')]:
        owner,fn=program.method(leaf,'onPrepare')
        calls=[n for n,_,_ in F.walk(fn.body)if type(n).__name__=='CallExpr' and
               type(n.callee).__name__=='AttrExpr' and n.callee.attr==name]
        if owner!=leaf or len(calls)!=1:raise T.Unsupported(POLICY,'one actual prepare call required')
        node=calls[0]
        if leaf==THORN:
            if (type(node.callee.recv).__name__!='CallExpr' or
                F.symbol_path(node.callee.recv.callee)!='character' or node.callee.recv.args or
                len(node.args)!=1 or type(node.args[0]).__name__!='BinExpr' or node.args[0].op!='*'):
                raise T.Unsupported(POLICY,'original Float chance times Int count required')
            for expr,name in ((node.args[0].left,'getChance'),(node.args[0].right,'getNumAffectedItems')):
                if type(expr).__name__!='CallExpr' or F.symbol_path(expr.callee)!=name or expr.args:
                    raise T.Unsupported(POLICY,'original chance/count producer required')
        elif (F.symbol_path(node.callee.recv)!='inventory' or len(node.args)!=2 or
              F.symbol_path(node.args[0])!='CoreConst.EventType.Heat' or
              type(node.args[1]).__name__!='CallExpr' or
              F.symbol_path(node.args[1].callee)!='getChance2' or node.args[1].args):
            raise T.Unsupported(POLICY,'original inventory/Int Heat call required')
        found[leaf]=node
    return found

def make_policy(program,contract):
    selected=nodes(program)
    for key,row in {**BINDINGS,**PRODUCERS}.items():
        if contract.get('calls',{}).get(key)!=row:raise T.Unsupported(POLICY,'exact producer/binding differs:'+key)
    if contract.get('fields',{}).get(CORE+'::inventory')!=INVENTORY:
        raise T.Unsupported(POLICY,'canonical lifecycle inventory field required')
    for key in (CHAR+'::spikeDamageSource',SOURCE+'::critChancePercent',CORE+'::buffAmplificationChances'):
        if key in contract.get('fields',{}):raise T.Unsupported(POLICY,'private live storage cannot be Host aliased:'+key)
    private_access=[]
    for owner,info in program.classes.items():
        for fn in info.decl.funcs:
            for n,path,_ in F.walk(fn.body):
                if type(n).__name__!='AttrExpr':continue
                allowed={'spikeDamageSource':{CHAR},'buffAmplificationChances':{CORE}}
                if n.attr in allowed:
                    if owner not in allowed[n.attr]:raise T.Unsupported(POLICY,'new foreign private state observer/writer')
                    private_access.append([owner,fn.name,path,digest(n)])
    declared={o:{f.name for f in program.classes[o].decl.funcs}for o in (THORN,SOLAR)}
    owned={o+'::'+m for o,ms in declared.items()for m in ms}
    protected=owned|set(PRODUCERS)|{GRID+'::getItemsAndGems',CORE+'::changeAmplificiationChancePercent'}
    for o in declared:
        for v in program.classes[o].decl.vars:
            if o+'::'+v.name in contract.get('fields',{}):raise T.Unsupported(POLICY,'leaf state must stay canonical')
    for section in ('calls','literal_methods','entries','entry_points','helper_signatures'):
        for key,rows in contract.get(section,{}).items():
            for row in rows if isinstance(rows,list)else[rows]:
                if key in owned or isinstance(row,dict)and(row.get('source_method')in protected or
                    str(row.get('owner'))+'::'+str(row.get('method',key.rsplit('::',1)[-1]))in protected or
                    row.get('owner')in declared and row.get('method',key.rsplit('::',1)[-1])in declared[row['owner']]):
                    raise T.Unsupported(POLICY,'Host replacement of actual Source consumer forbidden')
    runtime=json.loads(F.RUNTIME.read_bytes())['items']
    for leaf,expected in [(THORN,[464]),(SOLAR,[413])]:
        if [i for i,r in enumerate(runtime.values())if r['script'].removeprefix('res://')==leaf]!=expected:
            raise T.Unsupported(POLICY,'actual registry identity differs')
    return {'enabled':True,'domain':'exact464413_spike_float_and_inventory_heat_float',
      'sources':copy.deepcopy(SOURCES),'source_universe_sha256':digest({k:F.sha(v.encode())for k,v in program.sources.items()}),
      'nodes':{o:digest(n)for o,n in selected.items()},'declarations':copy.deepcopy(DECLARATIONS),
      'private_access':private_access,
      'definitions':{o+'::'+m:digest(program.method(o,m)[1])for o,ms in DEPENDENCIES.items()for m in ms},
      'bindings':copy.deepcopy(BINDINGS),'producers':copy.deepcopy(PRODUCERS),'inventory_field':copy.deepcopy(INVENTORY),
      'files':[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in FILES],
      'functions':[{'path':p,'marker':s,'sha256':F.sha(cpp_function(p,s).encode())}for p,s in FUNCTIONS]}

def validate(program,contract):
    proof=contract.get(POLICY,{})
    if proof.get('enabled')is not True or proof!=make_policy(program,contract):
        raise T.Unsupported(POLICY,'complete exact consumer proof missing/off/drifted')

def lower(lowerer,node,path):
    kind=type(node).__name__
    name=(node.method if kind=='SuperCallExpr' else node.callee.attr if kind=='CallExpr'and type(node.callee).__name__=='AttrExpr'
          else node.callee.name if kind=='CallExpr'and type(node.callee).__name__=='IdentExpr' else None)
    if name not in METHODS:return None
    leaf=THORN if name=='changeSpikesCritChancePercent'else SOLAR
    if kind!='CallExpr' or type(node.callee).__name__!='AttrExpr' or (lowerer.owner,lowerer.leaf,lowerer.current_method)!=(leaf,leaf,'onPrepare'):
        raise T.Unsupported(path,'only original actual prepare caller is admitted')
    if set(lowerer.locals)&({'self','inventory','character','CoreConst','getChance','getChance2','getNumAffectedItems'}|METHODS):
        raise T.Unsupported(path,'actual producer is shadowed')
    if not getattr(lowerer.session,'_spike_inventory_authenticated',False):
        validate(lowerer.program,lowerer.contract);lowerer.session._spike_inventory_authenticated=True
    if nodes(lowerer.program)[leaf]is not node:raise T.Unsupported(path,'original Source node identity required')
    recv=lowerer.expr(node.callee.recv,path+'.receiver')
    args=[lowerer.expr(n,path+'.args['+str(i)+']')for i,n in enumerate(node.args)]
    expected='character'if leaf==THORN else'inventory';key=expected+'::'+name;binding=BINDINGS[key]
    if recv.type!=expected or [a.type for a in args]!=binding['args']:
        raise T.Unsupported(path,'actual receiver and original numeric tags required')
    lowerer.require_phase(binding,path);lowerer.session.host_calls.add(key)
    return T.Value('void','call',[recv,*args],{'key':key,'receiver':True,'binding':copy.deepcopy(binding),
                                             'args_before_receiver':True})

def make_fragment(program,main):
    cfg=copy.deepcopy(main);cfg.setdefault('calls',{}).update(copy.deepcopy(BINDINGS))
    refs=[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in FILES]
    def source(o,m):
        actual,fn=program.method(o,m)
        return {'source':actual,'method':m,'effective_source_sha256':F.sha(program.sources[actual].encode()),
                'method_ast_sha256':digest(fn),'frozen_cpp':copy.deepcopy(refs)}
    result={'schema_version':1,'fragment_only':True,'native_passed':False,
      'calls':copy.deepcopy(BINDINGS),'source_bindings':{
        'character::changeSpikesCritChancePercent':source(CHAR,'changeSpikesCritChancePercent'),
        'inventory::changeBuffAmplification_allItems':source(GRID,'changeBuffAmplification_allItems')},
      'dependency_source_bindings':{POLICY+'::'+o+'::'+m:source(o,m)for o,ms in DEPENDENCIES.items()for m in ms},
      'cpp_member_includes':['spike_inventory_atoms.inc'],
      'integration':{'prehook':'Call lower before generic binding,including foreign/missing/off candidates.',
        'include_order':'inventory_atoms.inc,item_modifier_more_atoms.inc,spike_inventory_atoms.inc',
        'merge':'calls+source_bindings;dependency_source_bindings into Main.source_bindings;policy exact payload',
        'scope':'No leaf/while rewrite;Float outer chance retains inner Int counter and Int Heat key. Null void skips body after caller ANF.'}}
    result[POLICY]=make_policy(program,cfg)
    return result
