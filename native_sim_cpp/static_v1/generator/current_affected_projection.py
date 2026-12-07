"""Two Source-bound projections of the existing live affected-item sets.

These are not Dictionary values: only the membership/erase nodes in the two
certified reactToItemTypeChange bodies are admitted. Their surrounding Source
control flow, virtual calls and synchronous notifications remain ordinary IR.
"""
import json

import frontend as F
import typed_pass as T


POLICY = 'current_affected_projection'
FIELD = 'gd_core/CoreItem.gd::currentAffectedItems'
METHODS = {
    'gd_core_items/Exclusive/SunArmor.gd::reactToItemTypeChange',
    'gd_core_items/CorruptedArmor.gd::reactToItemTypeChange',
}
RUNTIME = 'native_sim_cpp/static_v1/generator/dynamic_type_atoms.inc'


def digest(node):
    return F.sha(json.dumps(F.serialize(node), sort_keys=True, separators=(',', ':')).encode())


def primary_index(node):
    return (type(node).__name__ == 'IndexExpr' and
            type(node.recv).__name__ == 'IdentExpr' and node.recv.name == 'currentAffectedItems' and
            F.symbol_path(node.key) == 'CoreConst.Affected.Primary')


def operation(node):
    if (type(node).__name__ == 'BinExpr' and node.op == 'in' and primary_index(node.right) and
            type(node.left).__name__ == 'IdentExpr' and node.left.name == 'item'):
        return 'contains', node.left
    if (type(node).__name__ == 'CallExpr' and type(node.callee).__name__ == 'AttrExpr' and
            node.callee.attr == 'erase' and primary_index(node.callee.recv) and len(node.args) == 1 and
            type(node.args[0]).__name__ == 'IdentExpr' and node.args[0].name == 'item'):
        return 'erase', node.args[0]
    return None


def validate(program, policy):
    if (policy.get('enabled') is not True or policy.get('domain') != 'source_locked_primary_current_affected_nodes' or
            policy.get('field') != FIELD or policy.get('primary') != 0 or
            set(policy.get('methods', {})) != METHODS):
        raise T.Unsupported(POLICY, 'exact two Source methods and Primary current-set domain required')
    field_owner, field_name = FIELD.split('::')
    field = next((row for row in program.classes[field_owner].decl.vars if row.name == field_name), None)
    if (field is None or F.sha(program.sources[field_owner].encode()) != policy.get('field_source_sha256') or
            digest(field) != policy.get('field_ast_sha256')):
        raise T.Unsupported(POLICY, 'actual CoreItem current-set field identity differs')
    runtime = policy.get('runtime_cpp', [])
    if (len(runtime) != 1 or runtime[0].get('path') != RUNTIME or
            F.sha((F.ROOT / RUNTIME).read_bytes()) != runtime[0].get('sha256')):
        raise T.Unsupported(POLICY, 'live-set runtime implementation differs')
    nodes = {}
    for key, proof in policy['methods'].items():
        owner, name = key.split('::')
        target = program.method(owner, name)
        if target is None or target[0] != owner:
            raise T.Unsupported(key, 'projection requires actual owned Source method')
        fn = target[1]
        if (len(fn.params) != 1 or fn.params[0].name != 'item' or
                F.sha(program.sources[owner].encode()) != proof.get('effective_source_sha256') or
                digest(fn) != proof.get('method_ast_sha256')):
            raise T.Unsupported(key, 'projection complete Source/method identity differs')
        found = [(node, operation(node)) for node, _, _ in F.walk(fn.body) if operation(node)]
        expected = [{'operation': op[0], 'node_ast_sha256': digest(node)} for node, op in found]
        if sorted(row['operation'] for row in expected) != ['contains', 'erase'] or proof.get('nodes') != expected:
            raise T.Unsupported(key, 'projection must enumerate the exact membership and erase nodes')
        nodes[key] = {id(node): op for node, op in found}
    return nodes


def lower(lowerer, node, path):
    policy = lowerer.contract.get(POLICY)
    if not policy:
        return None
    key = lowerer.owner + '::' + (lowerer.current_method or '')
    if key not in METHODS:
        return None
    cache = getattr(lowerer.session, '_current_affected_projection_nodes', None)
    if cache is None:
        cache = validate(lowerer.program, policy)
        lowerer.session._current_affected_projection_nodes = cache
    match = cache[key].get(id(node))
    if match is None:
        return None
    declaration = lowerer.fields.get('currentAffectedItems')
    if (declaration is None or declaration[0] + '::' + declaration[1].name != FIELD or
            'currentAffectedItems' in lowerer.locals):
        raise T.Unsupported(path, 'current affected-set field is shadowed or has another owner')
    op, argument = match
    indexed = node.right if op == 'contains' else node.callee.recv
    primary = lowerer.enum(F.symbol_path(indexed.key))
    if ('CoreConst' in lowerer.locals or 'CoreConst' in lowerer.fields or
            primary is None or primary.type != 'i64' or primary.data != 0):
        raise T.Unsupported(path, 'Primary must resolve the actual unshadowed Source Int zero')
    item = lowerer.expr(argument, path + '.item')
    if item.type != 'item':
        raise T.Unsupported(path, 'current affected-set key must retain the Item/Null identity family')
    host_key = 'projection::current_affected_' + op
    binding = {'args': ['item', 'i64'], 'result': 'bool',
               'cpp': 'h.rule_dynamic_current_affected_' + op + '({self}, {arg0}, {arg1})',
               'phase': 'after_setup', 'emits_signals': []}
    if op == 'contains':
        binding['ready_effect'] = 'readonly_no_dispatch'
    lowerer.require_phase(binding, path)
    lowerer.session.host_calls.add(host_key)
    return T.Value('bool', 'call', [item, T.Value('i64', 'literal', data=0)],
                   {'key': host_key, 'receiver': False, 'binding': binding})
