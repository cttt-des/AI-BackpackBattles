"""Exact Ring String-name projection to14 finite keys,with no arithmetic leaf."""
import copy
import json
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

POLICY='ring_param_keys'
DOMAIN='exact_magic_ring_fourteen_raw_parameter_identities'
OWNER='gd_core_items/Exclusive/MagicRing.gd'
INNER=OWNER+'::RingEffect'
TYPE='ring_param_key'
HELPER=OWNER+'::getScaledParam'
SIGNATURE={'args':[TYPE,'f64'],'result':'f64'}
STACKS=((101,'Lucky','lucky'),(102,'Regeneration','regeneration'),(103,'Vampirism','vampirism'),
        (104,'Spikes','spikes'),(105,'Mana','mana'),(106,'Empower','empower'),(107,'Heat','heat'),
        (108,'Poison','poison'),(109,'Blind','blind'),(110,'Cold','cold'))
REFS=('native_sim_cpp/static_v1/generator/ring_param_key.hpp',
      'native_sim_cpp/static_v1/generator/ring_param_atoms.inc',
      'native_sim_cpp/static_v1/catalog/catalog.hpp',
      'native_sim_cpp/versions/1.1.10/gen/shards/shard_10.cpp',
      'native_sim_cpp/versions/1.1.10/gen/shards/shard_07.cpp',
      'native_sim_cpp/versions/1.1.10/gen/shards/shard_02.cpp',
      'native_sim_cpp/versions/1.1.10/engine_wrapper.cpp')

def digest(value):return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def nodes(program):
    give=program.method(OWNER,'giveStacksFromEffect');scaled=program.method(OWNER,'getScaledParam')
    if give is None or scaled is None or give[0]!=OWNER or scaled[0]!=OWNER:
        raise T.Unsupported(POLICY,'actual Ring-owned methods required')
    fn=give[1];helper=scaled[1]
    if (len(fn.body)!=6 or len(helper.body)!=1 or len(helper.params)!=2 or
        [(p.name,p.type_ann)for p in helper.params]!=[('stackName','String'),('paramScale','float')]):
        raise T.Unsupported(POLICY,'complete Ring helper/give method shape differs')
    stack=fn.body[2].init;scale_get=fn.body[3].init
    if (type(fn.body[2]).__name__!='VarStmt' or fn.body[2].name!='stackName' or
        type(stack).__name__!='CallExpr' or type(stack.callee).__name__!='AttrExpr' or
        stack.callee.attr!='to_lower' or stack.args or type(stack.callee.recv).__name__!='IndexExpr' or
        F.symbol_path(stack.callee.recv.recv)!='ctx.event_type_keys' or
        F.symbol_path(stack.callee.recv.key)!='effect.stackType' or
        type(scale_get).__name__!='CallExpr' or F.symbol_path(scale_get.callee)!='getP' or len(scale_get.args)!=1):
        raise T.Unsupported(POLICY,'actual event-key lowercase and scale getP required')
    scale=scale_get.args[0]
    if (type(scale).__name__!='CallExpr' or F.symbol_path(scale.callee)!='str' or len(scale.args)!=2 or
        type(scale.args[0]).__name__!='LitExpr' or scale.args[0].kind!='str' or scale.args[0].val!='scale' or
        type(scale.args[1]).__name__!='BinExpr' or scale.args[1].op!='+' or
        F.symbol_path(scale.args[1].left)!='effect.triggerType' or
        type(scale.args[1].right).__name__!='LitExpr' or scale.args[1].right.kind!='int' or scale.args[1].right.val!=1):
        raise T.Unsupported(POLICY,'scale must retain Source triggerType+Int1')
    expr=helper.body[0].expr
    if (type(expr).__name__!='CallExpr' or F.symbol_path(expr.callee)!='round' or len(expr.args)!=1 or
        type(expr.args[0]).__name__!='BinExpr' or expr.args[0].op!='*' or
        F.symbol_path(expr.args[0].right)!='paramScale' or type(expr.args[0].left).__name__!='CallExpr' or
        F.symbol_path(expr.args[0].left.callee)!='getP' or len(expr.args[0].left.args)!=1 or
        F.symbol_path(expr.args[0].left.args[0])!='stackName'):
        raise T.Unsupported(POLICY,'getScaledParam remains actual getP/multiply/round AST')
    consumer=fn.body[4].expr.args[2]
    if (type(consumer).__name__!='CallExpr' or F.symbol_path(consumer.callee)!='getScaledParam' or
        [F.symbol_path(x)for x in consumer.args]!=['stackName','paramScale']):
        raise T.Unsupported(POLICY,'opaque key must enter its actual getScaledParam helper only')
    return {'stack':stack,'scale':scale,'scale_get':scale_get,'helper_get':expr.args[0].left,
            'consumer':consumer,'stack_local':consumer.args[0],'helper_local':expr.args[0].left.args[0]}

def schema(contract):
    if (contract.get('views',{}).get(TYPE)!={'cpp':'static_v1::ring_params::Key'} or
        contract.get('helper_signatures',{}).get(HELPER)!=SIGNATURE):
        raise T.Unsupported(POLICY,'exact private finite-key helper signature required')
    for section in ('calls','attributes','fields','entry_points','entries','helper_signatures'):
        for key,rows in contract.get(section,{}).items():
            if section=='helper_signatures'and key==HELPER:continue
            for row in rows if isinstance(rows,list)else[rows]:
                if isinstance(row,dict)and(TYPE in row.get('args',[])or row.get('result')==TYPE or row.get('type')==TYPE):
                    raise T.Unsupported(POLICY,'finite Ring key cannot escape through another API/state field')
    if HELPER in contract.get('calls',{}):raise T.Unsupported(POLICY,'getScaledParam cannot be a handwritten Host leaf')

def make_policy(program,contract):
    schema(contract);selected=nodes(program)
    if (program.by_name.get('MagicRing')!=OWNER or program.by_name.get('CoreConst')!='gd_core/CoreConst.gd' or
        program.by_name.get('RingEffect')is not None or program.classes[INNER].outer!=OWNER or
        program.method(OWNER,'getP')[0]!='gd_core/CoreItem.gd' or
        program.lineage(OWNER)!=[OWNER,'gd_core_items/Item.gd','gd_core/CoreItem.gd']):
        raise T.Unsupported(POLICY,'Ring/enum/inner class/by_name/parameter MRO was shadowed')
    lower=T.Lowerer(program,OWNER,contract)
    for value,name,key in STACKS:
        enum=lower.enum('CoreConst.EventType.'+name)
        if enum is None or enum.type!='i64'or enum.data!=value:raise T.Unsupported(POLICY,'actual Source stack enum differs')
    fields={name:program.fields(INNER)[name][1]for name in('stackType','triggerType')}
    if any(v.type_ann!='int'for v in fields.values()):raise T.Unsupported(POLICY,'effect fields must retain Int annotations')
    methods={OWNER:('giveStacksFromEffect','getScaledParam','randEffects','setCraftedEffects'),
             'gd_core/CoreItem.gd':('getP',),'gd_core/CoreItemData.gd':('getP',),
             'gd_core/CoreContext.gd':('_init',),'gd_core/CoreUtil.gd':('invertDictionary',)}
    return {'enabled':True,'domain':DOMAIN,
        'actual_sources_sha256':digest({path:F.sha(text.encode())for path,text in program.sources.items()}),
        'source_universe_sha256':digest(program.identities.get('sources')),
        'nodes':{name:digest(node)for name,node in selected.items()},
        'methods':{src+'::'+name:digest(program.method(src,name)[1])for src,names in methods.items()for name in names},
        'inner_fields':{name:digest(field)for name,field in fields.items()},
        'stack_mappings':[[i,name,key]for i,name,key in STACKS],'scale_suffixes':[1,2,3,4],
        'helper_signature':copy.deepcopy(SIGNATURE),
        'effect_attributes':{name:copy.deepcopy(contract.get('attributes',{}).get('effect_ref::'+name))for name in fields},
        'refs':[{'path':path,'sha256':F.sha((F.ROOT/path).read_bytes())}for path in REFS],
        'proof':'Only MagicRing kinds273/459 actual Source. Ten ASCII enum names101..110 map to their lowercase raw getP names;Block100 and all unknown values reject. Source triggerType+Int1 remains generated before the finite scale1..4 identity. Opaque keys pass only the exact String-annotated getScaledParam helper;its getP,Float multiply and round remain Source IR. No generic String,mutable params,Null key,numeric/identity coercion,container or handwritten leaf.'}

def context(lowerer):
    if lowerer.contract.get(POLICY,{}).get('enabled')is not True:return None
    if lowerer.owner!=OWNER or lowerer.leaf!=OWNER or lowerer.current_method not in('giveStacksFromEffect','getScaledParam'):return None
    cached=getattr(lowerer.session,'_ring_param_nodes',None)
    if cached is None:
        expected=make_policy(lowerer.program,lowerer.contract)
        if lowerer.contract[POLICY]!=expected:raise T.Unsupported(POLICY,'complete finite Ring Source/Runtime/key proof differs')
        cached=lowerer.session._ring_param_nodes=nodes(lowerer.program)
    for name in('getP','getScaledParam','str','round','CoreConst'):
        if name in lowerer.locals or name in lowerer.fields:raise T.Unsupported(POLICY,'Ring parameter name/MRO shadow')
    if lowerer.fields.get('ctx',(None,))[0]!='gd_core/CoreItem.gd'or'ctx'in lowerer.locals:
        raise T.Unsupported(POLICY,'Ring Context receiver shadow')
    return cached

def lower(lowerer,node,path):
    selected=context(lowerer)
    if selected is None:return None
    role=next((key for key in('stack','scale','scale_get','helper_get')if selected[key]is node),None)
    if role is None:return None
    if role in('stack','scale'):
        if lowerer.current_method!='giveStacksFromEffect'or lowerer.locals.get('effect')!='effect_ref':
            raise T.Unsupported(path,'finite key producer requires its actual effect_ref local')
        field=node.callee.recv.key if role=='stack'else node.args[1]
        value=lowerer.expr(field,path+'.source_operand')
        if value.type!='i64':raise T.Unsupported(path,'finite key source must retain Int tag')
        cpp='h.rule_ring_stack_key({arg0})'if role=='stack'else'h.rule_ring_scale_key({arg0})'
        result=TYPE
    else:
        if lowerer.program.method(lowerer.leaf,'getP')[0]!='gd_core/CoreItem.gd':
            raise T.Unsupported(path,'finite raw getP cannot bypass an override')
        value=lowerer.expr(node.args[0],path+'.key')
        if value.type!=TYPE:raise T.Unsupported(path,'exact raw getP requires its finite key')
        cpp='h.rule_ring_param_get({self}, {arg0})';result='f64'
    binding={'args':[value.type],'result':result,'cpp':cpp,'phase':'after_setup',
             'ready_effect':'readonly_no_dispatch','emits_signals':[]}
    lowerer.require_phase(binding,path);lowerer.session.host_calls.add('ring_param::'+role)
    lowerer.session.ring_param_audit={'domain':DOMAIN,'roles':sorted(set(getattr(lowerer.session,'ring_param_audit',{}).get('roles',[]))|{role}),
                                   'source_arithmetic_retained':True,'native_passed':False}
    return T.Value(result,'call',[value],{'key':'ring_param::'+role,'receiver':False,'binding':binding})

def authorize(lowerer,node,path,result):
    has_key=result.type==TYPE or any(child.type==TYPE for child in result.children)
    if not has_key:return
    selected=context(lowerer)
    if selected is None:raise T.Unsupported(path,'finite Ring key cannot enter another caller/leaf')
    if result.type==TYPE and result.op=='local'and any(node is actual for actual in(selected['stack_local'],selected['helper_local'])):return
    if (node is selected['consumer']and result.type=='f64'and result.op=='call'and
        result.data.get('key')==HELPER and result.children[0].type==TYPE):return
    raise T.Unsupported(path,'finite Ring key cannot escape its exact producer/getP/helper path')
