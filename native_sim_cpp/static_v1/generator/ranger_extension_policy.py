"""Exact Ranger group8 presence and adjacent Primary assignment/cache nodes.

Surrounding control flow,descriptor counting,query/array identity,stamina calls
and the LAST super prepare remain generated from the unmodified Source AST.
"""
import json
import re

import frontend as F
import typed_pass as T

POLICY='ranger_extension_projection'
DOMAIN='source_locked_ranger_primary_group8_prepare_pair'
OWNER='gd_core_items/RangerCollar.gd'
FIELD='gd_core/CoreItem.gd::affectedTileCells'
LEAVES={2:'gd_core_items/AcornCollar.gd',229:'gd_core_items/Exclusive/HolyCollar.gd',
        271:'gd_core_items/Exclusive/MagicCollar.gd',488:'gd_core_items/Exclusive/VampiricCollar.gd'}
DEPENDENCIES=[(OWNER,'prepare'),('gd_core/CoreItem.gd','cacheAffectedCells'),
    ('gd_core/CoreItem.gd','getAffectedItems'),('gd_core/CoreItem.gd','prepare'),
    ('gd_core/CoreItem.gd','getAffectedPoints'),('gd_core/CoreItem.gd','getAffectedCellsInInventory'),
    ('gd_core/CoreItem.gd','getAffectedCells_tilemap'),('gd_core/CoreItem.gd','getAffectedCells_noRotate'),
    ('gd_core/CoreItem.gd','getAffectedCellsAfterRotate'),('gd_core/CoreItem.gd','getOwnOrPlayerInventory'),
    ('gd_core/CoreGrid.gd','getCellsForGlobalPositions')]
PRIMITIVES=['native_sim_cpp/static_v1/runtime/ranger_extension_geometry.hpp',
    'native_sim_cpp/static_v1/runtime/geometry_runtime.hpp','native_sim_cpp/static_v1/generator/ranger_extension_atoms.inc',
    'native_sim_cpp/static_v1/runtime/input_view.hpp','native_sim_cpp/static_v1/runtime/lifecycle.hpp',
    'native_sim_cpp/static_v1/runtime/affected_array_cache.hpp','native_sim_cpp/static_v1/catalog/catalog.hpp']
FROZEN_CPP=['native_sim_cpp/versions/1.1.10/'+name for name in
    ('engine_wrapper.cpp','gd_rt.cpp','gd_rt.hpp','gen/shards/shard_00.cpp','gen/shards/shard_04.cpp','gen/shards/shard_13.cpp')]

def digest(value):return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def nodes(program):
    found=program.method(OWNER,'prepare')
    if found is None or found[0]!=OWNER:raise T.Unsupported(POLICY,'Ranger must own the actual prepare')
    fn=found[1]
    if fn.params or len(fn.body)!=5:raise T.Unsupported(POLICY,'complete Ranger prepare shape changed')
    count,guard,query,stamina,base=fn.body
    if (type(count).__name__!='VarStmt' or count.name!='numAces' or
        type(count.init).__name__!='CallExpr' or F.symbol_path(count.init.callee)!='countAllInInventoryOfType' or
        len(count.init.args)!=1 or F.symbol_path(count.init.args[0])!='acornAceDescriptor' or
        type(guard).__name__!='IfStmt' or len(guard.branches)!=1 or guard.else_body):
        raise T.Unsupported(POLICY,'exact count/one guarded extension required')
    condition,body=guard.branches[0]
    if (type(condition).__name__!='BinExpr' or condition.op!='and' or
        type(condition.left).__name__!='BinExpr' or condition.left.op!='>' or
        F.symbol_path(condition.left.left)!='numAces' or
        type(condition.left.right).__name__!='LitExpr' or condition.left.right.kind!='int' or condition.left.right.val!=0 or
        type(condition.right).__name__!='CallExpr' or F.symbol_path(condition.right.callee)!='affectedTileCells.has' or
        len(condition.right.args)!=1 or type(condition.right.args[0]).__name__!='LitExpr' or
        condition.right.args[0].kind!='int' or condition.right.args[0].val!=8 or len(body)!=2):
        raise T.Unsupported(POLICY,'Source positive-count and exact group8 presence guard changed')
    assignment,cache=body
    if (type(assignment).__name__!='AssignStmt' or assignment.op!='=' or
        type(assignment.target).__name__!='IndexExpr' or F.symbol_path(assignment.target.recv)!='affectedTileCells' or
        F.symbol_path(assignment.target.key)!='CoreConst.Affected.Primary' or
        type(assignment.val).__name__!='IndexExpr' or F.symbol_path(assignment.val.recv)!='affectedTileCells' or
        type(assignment.val.key).__name__!='LitExpr' or assignment.val.key.kind!='int' or assignment.val.key.val!=8 or
        type(cache).__name__!='ExprStmt' or type(cache.expr).__name__!='CallExpr' or
        F.symbol_path(cache.expr.callee)!='cacheAffectedCells' or cache.expr.args or
        type(query).__name__!='AssignStmt' or F.symbol_path(query.target)!='affectedItems' or
        type(query.val).__name__!='CallExpr' or F.symbol_path(query.val.callee)!='getAffectedItems' or query.val.args or
        type(stamina).__name__!='IfStmt' or type(base).__name__!='ExprStmt' or
        type(base.expr).__name__!='SuperCallExpr' or base.expr.method!='prepare' or base.expr.args):
        raise T.Unsupported(POLICY,'adjacent Primary assignment/cache followed by query/stamina/super changed')
    return fn,condition.right,body

def reference_methods(program):
    result={}
    for source,method in DEPENDENCIES:
        owner,fn=program.method(source,method)
        if owner!=source:raise T.Unsupported(POLICY,'dependency must be Source-owned')
        result[source+'::'+method]={'source_sha256':F.sha(program.sources[source].encode()),'method_ast_sha256':digest(fn)}
    return result

def no_rotate_recipes():
    text=(F.ROOT/'native_sim_cpp/static_v1/catalog/catalog.hpp').read_text(encoding='utf8')
    found=re.search(r'kNoRotateRecipes\{\{(.*?)\}\};',text,re.S)
    recipes=re.findall(r'NoRotateRecipe::(\w+)',found.group(1)) if found else []
    if len(recipes)!=519:raise T.Unsupported(POLICY,'NoRotate recipe table identity/shape changed')
    result={str(kind):recipes[kind] for kind in LEAVES}
    if set(result.values())!={'None'}:raise T.Unsupported(POLICY,'Ranger override supports only exact None recipes')
    return result

def make_policy(program):
    fn,presence,pair=nodes(program)
    field=next(row for row in program.classes['gd_core/CoreItem.gd'].decl.vars if row.name=='affectedTileCells')
    return {'enabled':True,'domain':DOMAIN,'field':FIELD,'field_ast_sha256':digest(field),
        'source_universe_sha256':digest(program.identities.get('sources')),
        'methods':reference_methods(program),'presence_ast_sha256':digest(presence),
        'adjacent_pair_ast_sha256':digest(pair),'leaves':{str(k):v for k,v in LEAVES.items()},
        'no_rotate_recipes':no_rotate_recipes(),
        'refs':[{'path':path,'sha256':F.sha((F.ROOT/path).read_bytes())}for path in PRIMITIVES+FROZEN_CPP]}

def validate(program,policy):
    expected=make_policy(program)
    if policy!=expected:raise T.Unsupported(POLICY,'exact Source/field/leaf/geometry contract differs')
    runtime=json.loads(F.RUNTIME.read_bytes())
    actual={str(i):row['script'].removeprefix('res://') for i,(_,row) in enumerate(runtime['items'].items())
            if OWNER in program.lineage(row['script'].removeprefix('res://'))}
    if actual!=policy['leaves']:raise T.Unsupported(POLICY,'actual registered Ranger inheritance inventory differs')
    for leaf in actual.values():
        if program.method(leaf,'prepare')[0]!=OWNER:raise T.Unsupported(POLICY,'leaf prepare override must not be replaced')
    _,presence,pair=nodes(program)
    return {'presence':id(presence),'pair':tuple(id(node)for node in pair)}

def context(lowerer):
    policy=lowerer.contract.get(POLICY,{})
    if not policy or policy.get('enabled') is not True:return None
    if lowerer.owner!=OWNER or lowerer.current_method!='prepare':return None
    if lowerer.leaf not in LEAVES.values():raise T.Unsupported(POLICY,'Ranger projection needs an actual registered leaf')
    cached=getattr(lowerer.session,'_ranger_extension_nodes',None)
    if cached is None:
        cached=validate(lowerer.program,policy);lowerer.session._ranger_extension_nodes=cached
    field=lowerer.fields.get('affectedTileCells')
    if field is None or field[0]+'::'+field[1].name!=FIELD or 'affectedTileCells' in lowerer.locals:
        raise T.Unsupported(POLICY,'affectedTileCells Source field is shadowed or has another declaration')
    return cached

def lower(lowerer,node,path):
    cached=context(lowerer)
    if cached is None or id(node)!=cached['presence']:return None
    binding={'args':[],'result':'bool','cpp':'h.rule_ranger_has_group8({self})',
             'phase':'after_setup','ready_effect':'readonly_no_dispatch','emits_signals':[]}
    lowerer.session.host_calls.add('projection::ranger_has_group8')
    return T.Value('bool','call',[],{'key':'projection::ranger_has_group8','receiver':False,'binding':binding})

def lower_statements(lowerer,body,path):
    cached=context(lowerer)
    if cached is None or tuple(id(node)for node in body)!=cached['pair']:return None
    primary=lowerer.enum('CoreConst.Affected.Primary')
    if 'CoreConst' in lowerer.locals or 'CoreConst' in lowerer.fields or primary is None or primary.type!='i64' or primary.data!=0:
        raise T.Unsupported(POLICY,'Primary must remain actual unshadowed Source Int0')
    binding={'args':[],'result':'void','cpp':'h.rule_ranger_apply_group8_and_cache({self})',
             'phase':'after_setup','emits_signals':[]}
    lowerer.session.host_calls.add('projection::ranger_apply_group8_and_cache')
    lowerer.origin_guards.clear()
    return [{'op':'eval','value':T.Value('void','call',[],
             {'key':'projection::ranger_apply_group8_and_cache','receiver':False,'binding':binding})}]
