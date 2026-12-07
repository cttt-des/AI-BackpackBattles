"""Seal the shared fresh geometry query to two unchanged Source consumers."""
import copy
import json
import frontend as F
import typed_pass as T

POLICY = 'affected_items_nocache'
CORE = 'gd_core/CoreItem.gd'
METHOD = 'getAffectedItems_nocache'
KEY = CORE + '::' + METHOD
CALLERS = {
    'gd_core_items/Exclusive/LittleMimic.gd': 'dfa29cf67fbc86bffbc7d5805441fcd3eda65da8a15e01c639a3e368a383a492',
    'gd_core_items/Exclusive/Scale.gd': '3a5c2bc5f19b0723039735c87c3a7c1df853862a9c1698c59312edf4e68f088d',
}
CORE_HASH = '77b17580b68987b9983cef481b35083631d51ce870f8d140bf428203cffb347a'
GEOMETRY = ('getAffectedItems_nocache', 'getItemsInAffectedCells',
    'getOwnOrPlayerInventory', 'getAffectedCellsInInventory', 'getAffectedPoints',
    'getAffectedCells_tilemap', 'getAffectedCells_noRotate', 'getAffectedCellsAfterRotate',
    'getAffectedCellsAfterRotate_primary', 'getAffectedCellsAfterRotate_secondary', 'canAffect_color')
REFS = tuple('native_sim_cpp/' + path for path in (
    'static_v1/generator/affected_nocache_atoms.inc', 'static_v1/generator/typed_arrays.hpp',
    'static_v1/generator/host_methods.inc', 'static_v1/runtime/geometry_runtime.hpp',
    'static_v1/runtime/battle_state.hpp', 'static_v1/runtime/lifecycle.hpp',
    'static_v1/catalog/catalog.hpp', 'versions/1.1.10/engine_wrapper.cpp',
    'versions/1.1.10/gen/shards/shard_00.cpp', 'versions/1.1.10/gen/shards/shard_01.cpp',
    'versions/1.1.10/gen/shards/shard_02.cpp', 'versions/1.1.10/gen/shards/shard_13.cpp',
    'versions/1.1.10/gd_rt.hpp', 'versions/1.1.10/gd_rt.cpp'))
BINDINGS = [dict(args=args, result='item_array', cpp='h.rule_affected_items_nocache({self}' +
    (', {arg0})' if args else ')'), phase='after_setup', emits_signals=[],
    dispatches=['canAffect', 'canAffect_secondary', 'canAffect_tertiary', 'canAffect_lightning'])
    for args in ([], ['i64'])]


def digest(value):
    return F.sha(json.dumps(F.serialize(value), sort_keys=True, separators=(',', ':'), allow_nan=False).encode())


def selected_nodes(program):
    result = {}
    for owner, expected in CALLERS.items():
        fn = program.method(owner, 'getCounterValue')
        if fn is None or fn[0] != owner or digest(fn[1]) != expected:
            raise T.Unsupported(POLICY, 'the actual counter Source/control flow changed')
        nodes = [node for node, _, _ in F.walk(fn[1]) if type(node).__name__ == 'CallExpr' and
                 F.symbol_path(node.callee) == METHOD]
        if len(nodes) != 1:
            raise T.Unsupported(POLICY, 'one original bare fresh query per counter required')
        result[owner] = nodes[0]
    return result


def make_policy(program):
    shared = program.method(CORE, METHOD)
    if shared is None or shared[0] != CORE or digest(shared[1]) != CORE_HASH:
        raise T.Unsupported(POLICY, 'shared Core fresh-query body changed')
    nodes = selected_nodes(program)
    for owner in CALLERS:
        if program.lineage(owner) != [owner, 'gd_core_items/Item.gd', CORE]:
            raise T.Unsupported(POLICY, 'actual leaf/MRO changed')
        for name in GEOMETRY:
            target = program.method(owner, name)
            if target is None or target[0] != CORE:
                raise T.Unsupported(POLICY, 'unreviewed virtual geometry override:' + name)
        for src in program.lineage(owner):
            if any(field.name in GEOMETRY for field in program.classes[src].decl.vars):
                raise T.Unsupported(POLICY, 'geometry method shadowed by a field')
    methods = {CORE: GEOMETRY,
        'gd_core/CoreGrid.gd': ('getItemsInCells', 'getCellsForGlobalPositions', 'getItemInCell'),
        'gd_core/CoreCombat.gd': ('setup',), 'gd_core/CoreContext.gd': ('emptyGrid',),
        **{owner: ('getCounterValue', 'canAffect') for owner in CALLERS}}
    methods['gd_core_items/Exclusive/Scale.gd'] += ('getCounterValue2', 'canAffect_secondary')
    return {'enabled': True, 'domain': 'exact_little_mimic_scale_fresh_core_query',
        'source_universe_sha256': digest({src: F.sha(text.encode()) for src, text in program.sources.items()}),
        'nodes': {owner: digest(node) for owner, node in nodes.items()},
        'methods': {src+'::'+name: digest(program.method(src, name)[1])
                    for src, names in methods.items() for name in names},
        'lineages': {owner: program.lineage(owner) for owner in CALLERS},
        'bindings': copy.deepcopy(BINDINGS), 'group_domain': [0, 1, 2, 3],
        'refs': [{'path': path, 'sha256': F.sha((F.ROOT/path).read_bytes())} for path in REFS]}


def validate(program, contract):
    if contract.get(POLICY) != make_policy(program) or contract.get('calls', {}).get(KEY) != BINDINGS:
        raise T.Unsupported(POLICY, 'complete fresh-query Source/geometry/runtime proof differs')


def lower(lowerer, node, path):
    """Root calls before generic Core bound-call lowering, including failures."""
    if type(node).__name__ == 'SuperCallExpr' and node.method == METHOD:
        # Neither certified caller uses lexical-super syntax. Reject before
        # the generic compiler can reach the newly bound Core method.
        raise T.Unsupported(path, 'fresh query does not open lexical-super consumers')
    if type(node).__name__ != 'CallExpr':
        return None
    callee = node.callee
    if not (F.symbol_path(callee) == METHOD or
            (type(callee).__name__ == 'AttrExpr' and callee.attr == METHOD)):
        return None
    if (lowerer.owner not in CALLERS or lowerer.leaf != lowerer.owner or
            lowerer.current_method != 'getCounterValue' or
            type(callee).__name__ != 'IdentExpr' or METHOD in lowerer.locals):
        raise T.Unsupported(path, 'fresh query is sealed to its original bare counter callers')
    if not getattr(lowerer.session, '_affected_nocache_validated', False):
        validate(lowerer.program, lowerer.contract)
        lowerer.session._affected_nocache_validated = True
    if digest(node) != lowerer.contract[POLICY]['nodes'][lowerer.owner]:
        raise T.Unsupported(path, 'fresh query expression/default/Int argument changed')
    values = [lowerer.expr(arg, path+'.args['+str(i)+']') for i, arg in enumerate(node.args)]
    binding = next((b for b in BINDINGS if b['args'] == [v.type for v in values]), None)
    if binding is None:
        raise T.Unsupported(path, 'fresh query only admits omitted or actual Int group')
    lowerer.session.require_host_dependencies(lowerer.leaf, KEY, binding)
    lowerer.require_phase(binding, path)
    lowerer.session.host_calls.add(KEY)
    return T.Value('item_array', 'call', values, {'key': KEY, 'receiver': False, 'binding': binding})


def authorize(lowerer, node, path, result):
    if result.op != 'call' or result.data.get('key') != KEY:
        return
    if not getattr(lowerer.session, '_affected_nocache_validated', False):
        validate(lowerer.program, lowerer.contract)
        lowerer.session._affected_nocache_validated = True
    if (lowerer.owner not in CALLERS or lowerer.leaf != lowerer.owner or
            lowerer.current_method != 'getCounterValue' or METHOD in lowerer.locals or
            digest(node) != lowerer.contract[POLICY]['nodes'][lowerer.owner] or
            result.data.get('binding') not in BINDINGS or
            [child.type for child in result.children] not in ([], ['i64'])):
        raise T.Unsupported(path, 'fresh query requires its actual counter caller and default/Int group')
