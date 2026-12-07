"""Truth of nullable .empty only in RangerBag's original not/if node."""
import copy
import json
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

POLICY='bag_null_truth_projection'
DOMAIN='exact_ranger_bag_second_getter_empty_truth'
OWNER='gd_core_items/RangerBag.gd'
BAG='gd_core_items/Bag.gd'
FIELD=OWNER+'::itemsInside'
METHOD='onPrepare'
METHOD_HASH='84e7ab2ef6f30665e5e5807982945a14d4b5f795cf4890d17e1c71ca632b16c5'
GETTER=BAG+'::getItemsInside'
PRIMITIVES=('native_sim_cpp/static_v1/generator/bag_null_truth_atoms.inc',
    'native_sim_cpp/static_v1/generator/typed_arrays.hpp',
    'native_sim_cpp/static_v1/runtime/item_array_cache.hpp',
    'native_sim_cpp/versions/1.1.10/gen/shards/shard_04.cpp',
    'native_sim_cpp/versions/1.1.10/gen/shards/shard_08.cpp',
    'native_sim_cpp/versions/1.1.10/gd_rt.hpp',
    'native_sim_cpp/versions/1.1.10/gd_rt.cpp')
FUNCTIONS=(('native_sim_cpp/static_v1/generator/host_methods.inc',
    'arrays::ItemArray rule_bag_get_items_inside(EntityId self) {'),)
BINDING={'args':['item_array'],'result':'bool','cpp':'h.rule_bag_null_empty_truth({arg0})',
    'phase':'after_setup','ready_effect':'readonly_no_dispatch','emits_signals':[]}

def digest(value):
    return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def nodes(program):
    target=program.method(OWNER,METHOD)
    if (target is None or target[0]!=OWNER or digest(target[1])!=METHOD_HASH or
            program.lineage(OWNER)!=[OWNER,BAG,'gd_core_items/Item.gd','gd_core/CoreItem.gd']):
        raise T.Unsupported(POLICY,'complete actual RangerBag onPrepare/MRO changed')
    fn=target[1];assignment,guard,loop=fn.body
    condition=guard.branches[0][0]
    if (fn.params or type(assignment).__name__!='AssignStmt' or assignment.op!='=' or
        F.symbol_path(assignment.target)!='itemsInside' or
        type(assignment.val).__name__!='CallExpr' or F.symbol_path(assignment.val.callee)!='getItemsInside' or assignment.val.args or
        type(guard).__name__!='IfStmt' or len(guard.branches)!=1 or guard.else_body or
        type(condition).__name__!='UnaryExpr' or condition.op!='not' or
        type(condition.expr).__name__!='CallExpr' or condition.expr.args or
        type(condition.expr.callee).__name__!='AttrExpr' or condition.expr.callee.attr!='empty' or
        type(condition.expr.callee.recv).__name__!='CallExpr' or
        F.symbol_path(condition.expr.callee.recv.callee)!='getItemsInside' or condition.expr.callee.recv.args or
        type(loop).__name__!='ForStmt' or F.symbol_path(loop.seq)!='itemsInside'):
        raise T.Unsupported(POLICY,'original separate getter/write,second getter not/if and foreach required')
    decls=[v for v in program.classes[OWNER].decl.vars if v.name=='itemsInside']
    if (len(decls)!=1 or decls[0].is_const or decls[0].type_ann is not None or decls[0].init is not None or
            program.fields(OWNER)['itemsInside'][0]!=OWNER):
        raise T.Unsupported(POLICY,'actual owned unannotated itemsInside declaration required')
    if program.method(OWNER,'getItemsInside')[0]!=BAG:
        raise T.Unsupported(POLICY,'actual canonical Bag getter must remain inherited')
    shadows={p.name for p in fn.params}|{n.name for n,_,_ in F.walk(fn.body)if type(n).__name__=='VarStmt'}
    if shadows&{'itemsInside','self','getItemsInside'} or 'getItemsInside' in program.fields(OWNER):
        raise T.Unsupported(POLICY,'Ranger state/getter cannot be shadowed')
    return fn,assignment,condition,condition.expr.callee.recv,decls[0]

def make_policy(program,contract):
    fn,assignment,condition,getter,decl=nodes(program)
    actual=[i for i,row in enumerate(json.loads(F.RUNTIME.read_bytes())['items'].values())
        if row['script'].removeprefix('res://')==OWNER]
    if actual!=[362]:raise T.Unsupported(POLICY,'only actual registered RangerBag362 is supported')
    if FIELD in contract.get('fields',{}):
        # The real declaring-state binding must be generated,not supplied by
        # a Host slot or a cpp/storage label impersonating a generated field.
        raise T.Unsupported(POLICY,'itemsInside must retain canonical generated field binding')
    getter_binding=contract.get('calls',{}).get(GETTER,{})
    if (getter_binding.get('args')!=[] or getter_binding.get('result')!='item_array' or
            getter_binding.get('cpp')!='h.rule_bag_get_items_inside({self})' or
            not T.arrays_enabled(contract)):
        raise T.Unsupported(POLICY,'original canonical ItemArray getter binding required')
    writers=[]
    for owner,info in program.classes.items():
        fields=program.fields(owner)
        if 'itemsInside' not in fields or fields['itemsInside'][0]!=OWNER:continue
        for method in info.decl.funcs:
            for node,path,_ in F.walk(method.body):
                if type(node).__name__=='AssignStmt' and F.symbol_path(node.target)in('itemsInside','self.itemsInside'):
                    if owner!=OWNER or method.name!=METHOD or node is not assignment:
                        raise T.Unsupported(POLICY,'saved itemsInside acquired another Source writer')
                    writers.append([owner,method.name,path,digest(node)])
    if len(writers)!=1:raise T.Unsupported(POLICY,'one original itemsInside writer required')
    methods={}
    for owner,names in ((OWNER,('onPrepare','onLuckyChanged','canApplyEffect','_readyInit')),
                        (BAG,('getItemsInside','prepare'))):
        for name in names:
            actual,method=program.method(owner,name)
            if actual!=owner:raise T.Unsupported(POLICY,'actual owned Source dependency required')
            methods[owner+'::'+name]={'source_sha256':F.sha(program.sources[owner].encode()),'method_ast_sha256':digest(method)}
    return {'enabled':True,'domain':DOMAIN,'owner':OWNER,'leaf_ids':[362],'method':METHOD,
        'condition_ast_sha256':digest(condition),'second_getter_ast_sha256':digest(getter),
        'field':FIELD,'field_ast_sha256':digest(decl),'writers':writers,'methods':methods,
        'source_universe_sha256':digest({s:F.sha(text.encode())for s,text in program.sources.items()}),
        'binding':copy.deepcopy(BINDING),
        'calls':copy.deepcopy({key:contract.get('calls',{}).get(key)for key in
            (GETTER,BAG+'::prepare','gd_core/CoreItem.gd::character','gd_core/CoreItem.gd::connectForCombat')}),
        'source_bindings':copy.deepcopy({key:contract.get('source_bindings',{}).get(key)for key in
            (GETTER,BAG+'::prepare','gd_core/CoreItem.gd::character','gd_core/CoreItem.gd::connectForCombat')}),
        'primitive_files':[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in PRIMITIVES],
        'runtime_functions':[{'path':p,'marker':m,'sha256':F.sha(cpp_function(p,m).encode())}for p,m in FUNCTIONS],
        'boundary':'Truth projection only. Common Bag Null/cache/foreach repair and nullable assembly observer are separate Root integration obligations;no whole362 or Native result.'}

def _empty_of_getter(node):
    if type(node).__name__!='CallExpr' or node.args or type(node.callee).__name__!='AttrExpr' or node.callee.attr!='empty':
        return False
    recv=node.callee.recv
    return ((type(recv).__name__=='CallExpr' and
        (F.symbol_path(recv.callee)=='getItemsInside' or type(recv.callee).__name__=='AttrExpr' and recv.callee.attr=='getItemsInside')) or
        type(recv).__name__=='SuperCallExpr' and recv.method=='getItemsInside')

def lower(lowerer,node,path):
    condition=type(node).__name__=='UnaryExpr' and node.op=='not' and _empty_of_getter(node.expr)
    if not condition and not _empty_of_getter(node):return None
    # A source-locked nullable Truth exception cannot silently fall through to
    # generic Bool empty when its policy is missing/off or the caller is foreign.
    if (not condition or lowerer.owner!=OWNER or lowerer.leaf!=OWNER or lowerer.current_method!=METHOD):
        raise T.Unsupported(path,'nullable Bag empty truth is limited to the actual RangerBag not/if condition')
    policy=lowerer.contract.get(POLICY,{})
    if policy.get('enabled')is not True or policy!=make_policy(lowerer.program,lowerer.contract):
        raise T.Unsupported(path,'nullable Bag empty truth requires its complete enabled Source proof')
    _,_,actual,getter,_=nodes(lowerer.program)
    if (node is not actual or {'itemsInside','self','getItemsInside'}&set(lowerer.locals) or
            lowerer.fields.get('itemsInside',(None,))[0]!=OWNER):
        raise T.Unsupported(path,'nullable Bag truth must retain the actual unshadowed Source condition node')
    session=getattr(lowerer,'session',None)
    if session is None or not session.automatic_scalar_state:
        raise T.Unsupported(path,'itemsInside requires canonical generated state')
    canonical=session.scalar_binding(OWNER,FIELD)
    if canonical.get('type')!='item_array' or lowerer.used_fields.get(FIELD)!=canonical:
        raise T.Unsupported(path,'itemsInside actual field binding differs from canonical generated state')
    value=lowerer.expr(getter,path+'.source_second_getter')
    if (value.type!='item_array' or value.op!='call' or value.data.get('key')!=GETTER or
            value.children or value.data.get('binding')!=lowerer.contract['calls'][GETTER]):
        raise T.Unsupported(path,'second original getter must be lowered once through its real binding')
    lowerer.require_phase(BINDING,path)
    session.host_calls.add('projection::ranger_bag_null_empty_truth')
    truth=T.Value('bool','call',[value],{'key':'projection::ranger_bag_null_empty_truth','receiver':False,'binding':BINDING})
    # Keep the original outer not in generated IR;the helper represents only
    # truth(Null.empty()/Array.empty()),not a nullable value or generic empty.
    return T.Value('bool','unary',[truth],'not')
