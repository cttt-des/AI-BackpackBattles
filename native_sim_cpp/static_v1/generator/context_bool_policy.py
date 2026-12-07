"""One Source-locked unannotated Context Bool; not general scalar coercion."""
import json

import frontend as F
import typed_pass as T

SECTION = 'source_context_bool'
ATTRIBUTE = 'context::sandbag_active'
FIELD = 'gd_core/CoreContext.gd::sandbag_active'
WRITERS = {
    'gd_core_items/Exclusive/Sandbag.gd::onPreCombatStart',
    'gd_core_items/Exclusive/Sandbag.gd::buffEnded',
    'gd_core/CoreCombat.gd::combatEndDeferred',
}


def digest(node):
    return F.sha(json.dumps(F.serialize(node), sort_keys=True, separators=(',', ':')).encode())


def fail(message):
    raise T.Unsupported(ATTRIBUTE, message)


def is_write(node):
    return (type(node).__name__ == 'AssignStmt' and
            F.symbol_path(node.target) == 'ctx.sandbag_active')


def validate(program, contract):
    policy = contract.get(SECTION, {})
    if (policy.get('enabled') is not True or policy.get('field') != FIELD or
            set(policy.get('writers', {})) != WRITERS):
        fail('exact Source Context Bool field and three literal writers required')
    owner, name = FIELD.split('::')
    field = next(row for row in program.classes[owner].decl.vars if row.name == name)
    if (field.type_ann is not None or type(field.init).__name__ != 'LitExpr' or
            field.init.kind != 'bool' or field.init.val is not False or
            digest(field) != policy.get('field_ast_sha256')):
        fail('unannotated Source Bool-false initializer changed')
    for source, expected in policy.get('sources', {}).items():
        if F.sha(program.sources[source].encode()) != expected:
            fail('Context Bool complete Source identity changed:' + source)
    if set(policy.get('sources', {})) != {owner, *(k.split('::')[0] for k in WRITERS)}:
        fail('Context Bool source inventory differs')
    nodes, found = {}, set()
    for source, info in program.classes.items():
        for fn in info.decl.funcs:
            writes = [(node, path) for node, path, _ in F.walk(fn) if is_write(node)]
            if not writes:
                continue
            key = source + '::' + fn.name
            if key not in WRITERS:
                fail('additional Context Bool writer:' + key)
            proof = policy['writers'][key]
            if digest(fn) != proof.get('method_ast_sha256'):
                fail('Context Bool writer method changed:' + key)
            actual = []
            accepted = set()
            for node, path in writes:
                if (node.op != '=' or type(node.val).__name__ != 'LitExpr' or node.val.kind != 'bool'):
                    fail('Context Bool writer is not a same-tag literal assignment')
                actual.append({'path': path, 'ast_sha256': digest(node), 'value': node.val.val})
                accepted.add((id(node.target), id(node.val), node.op))
            if proof.get('assignments') != actual:
                fail('Context Bool writer node inventory changed:' + key)
            found.add(key)
            nodes[key] = accepted
    if found != WRITERS:
        fail('Context Bool writer disappeared')
    refs = policy.get('frozen_cpp', []) + policy.get('runtime_cpp', [])
    required = {
        'native_sim_cpp/static_v1/generator/context_bool_atoms.inc',
        'native_sim_cpp/static_v1/runtime/core_runtime.hpp',
        'native_sim_cpp/static_v1/runtime/core_frame.inc',
        *('native_sim_cpp/versions/1.1.10/gen/shards/shard_' + n + '.cpp' for n in ('03', '07', '15')),
    }
    paths = [row['path'] for row in refs]
    if not required.issubset(paths) or len(set(paths)) != len(paths):
        fail('Context Bool requires all unique Source/runtime implementation references')
    for row in refs:
        if F.sha((F.ROOT / row['path']).read_bytes()) != row['sha256']:
            fail('Context Bool implementation changed:' + row['path'])
    attr = contract.get('attributes', {}).get(ATTRIBUTE, {})
    if (attr.get('type') != 'bool' or attr.get('readonly') is not False or
            attr.get('phase') != 'after_setup' or
            attr.get('cpp') != 'h.rule_context_sandbag_active({recv})' or
            attr.get('write') != {'coerce': 'bool', 'cpp': 'h.rule_set_context_sandbag_active({recv}, {value})',
                                  'emits_signals': [], 'same_source_bool_literal': True}):
        fail('Context Bool getter/setter must retain the exact live Bool interface')
    return nodes


def check_assignment(lowerer, target, value, operator, path):
    if type(target).__name__ != 'AttrExpr' or target.attr != 'sandbag_active':
        return
    if (F.symbol_path(target) != 'ctx.sandbag_active' or 'ctx' in lowerer.locals or
            lowerer.fields.get('ctx', (None,))[0] != 'gd_core/CoreItem.gd'):
        fail('Context Bool receiver is not the actual CoreItem Context field')
    nodes = getattr(lowerer.session, '_context_bool_writer_nodes', None)
    if nodes is None:
        nodes = validate(lowerer.program, lowerer.contract)
        lowerer.session._context_bool_writer_nodes = nodes
    key = lowerer.owner + '::' + (lowerer.current_method or '')
    if (type(value).__name__ != 'LitExpr' or value.kind != 'bool' or operator != '=' or
            (id(target), id(value), operator) not in nodes.get(key, set())):
        fail('only the exact Source Bool literal writer nodes are admitted')
