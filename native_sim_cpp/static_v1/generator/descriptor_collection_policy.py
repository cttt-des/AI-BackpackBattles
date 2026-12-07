"""Two Source-bound descriptor caches, not another generic container family."""
import json

import frontend as F
import typed_pass as T

POLICY = 'descriptor_collection_policy'
DOMAIN = 'source_locked_king_array_bagtacular_true_key_set'
FIELDS = {
    'gd_core_items/Exclusive/KingoftheBling.gd::relatedItems': 'descriptor_array',
    'gd_core_items/Exclusive/Bagtacular.gd::affectedBagDescriptors': 'descriptor_set'}
NAMES = {
    'descriptor_array': ['Magic Ring', 'Amulet Unidentified', 'Blood Amulet'],
    'descriptor_set': ['Fanny Pack', 'Stamina Sack', 'Potion Belt', 'Protective Purse']}
TYPES = {'descriptor_array': 'descriptor_collections::DescriptorArray',
         'descriptor_set': 'descriptor_collections::DescriptorSet'}
READERS = {'descriptor_array': 'getRelatedItems', 'descriptor_set': 'canAffect_global'}
PRIMITIVES = ('native_sim_cpp/static_v1/generator/descriptor_collections.hpp',
              'native_sim_cpp/static_v1/generator/descriptor_ref.hpp',
              'native_sim_cpp/static_v1/generator/typed_arrays.hpp')
CPP = tuple('native_sim_cpp/versions/1.1.10/' + name for name in (
    'gd_rt.hpp', 'gd_rt.cpp', 'native_scalar_equal.hpp', 'engine_wrapper.cpp',
    'gen/shards/shard_01.cpp', 'gen/shards/shard_09.cpp', 'gen/shards/shard_12.cpp'))


def descriptor_getter_cpp():
    raw = (F.ROOT / 'native_sim_cpp/static_v1/generator/host_methods.inc').read_text(encoding='utf8')
    marker = 'DescriptorRef rule_item_descriptor(EntityId self) const {'
    if raw.count(marker) != 1:
        raise T.Unsupported(POLICY, 'actual readonly descriptor cell getter is ambiguous')
    return marker + raw.split(marker, 1)[1].split('\n}', 1)[0] + '\n}'


def digest(value):
    return F.sha(json.dumps(F.serialize(value), sort_keys=True, separators=(',', ':'), allow_nan=False).encode())


def enabled(contract):
    return contract.get(POLICY, {}).get('enabled') is True


def literal_elements(node, family):
    if family == 'descriptor_array' and type(node).__name__ == 'ArrayExpr':
        return list(node.elems)
    if family == 'descriptor_set' and type(node).__name__ == 'DictExpr':
        if any(type(value).__name__ != 'LitExpr' or value.kind != 'bool' or value.val is not True
               for _, value in node.pairs):
            raise T.Unsupported(POLICY, 'descriptor Set values must be actual literal Booltrue')
        return [key for key, _ in node.pairs]
    raise T.Unsupported(POLICY, 'descriptor collection literal/family differs')


def field_facts(program, key, family):
    owner, name = key.rsplit('::', 1)
    field = next(v for v in program.classes[owner].decl.vars if v.name == name)
    if field.is_const or field.type_ann is not None or field.init is not None:
        raise T.Unsupported(key, 'descriptor cache must keep its actual unannotated SourceNull declaration')
    uses, writers = {}, {}
    write_nodes = []
    for candidate, ci in program.classes.items():
        bound = program.fields(candidate).get(name)
        if bound is None or bound[0] != owner:
            continue
        for fn in ci.decl.funcs:
            shadows = {p.name for p in fn.params} | {n.name for n, _, _ in F.walk(fn.body)
                                                        if type(n).__name__ == 'VarStmt'}
            accesses, writes = [], []
            for node, _, _ in F.walk(fn.body):
                direct = type(node).__name__ == 'IdentExpr' and node.name == name and name not in shadows
                explicit = type(node).__name__ == 'AttrExpr' and node.attr == name and F.symbol_path(node.recv) == 'self'
                if direct or explicit:
                    accesses.append(digest(node))
                if type(node).__name__ == 'AssignStmt':
                    target = node.target
                    target = target.recv if type(target).__name__ == 'IndexExpr' else target
                    target_name = target.name if type(target).__name__ == 'IdentExpr' and name not in shadows else (
                        target.attr if type(target).__name__ == 'AttrExpr' and F.symbol_path(target.recv) == 'self' else None)
                    if target_name == name:
                        writes.append(digest(node)); write_nodes.append((candidate, fn, node))
            if accesses:
                uses[candidate + '::' + fn.name] = {'method_ast_sha256': digest(fn), 'accesses': accesses}
            if writes:
                writers[candidate + '::' + fn.name] = {'method_ast_sha256': digest(fn), 'writes': writes}
    if set(uses) != {owner + '::_readyInit', owner + '::' + READERS[family]} or len(write_nodes) != 1:
        raise T.Unsupported(key, 'descriptor cache has unknown reader/writer/alias exposure')
    actual_owner, fn, write = write_nodes[0]
    if (actual_owner != owner or fn.name != '_readyInit' or write.op != '=' or write not in fn.body
            or fn.body.index(write) != 1 or type(write.target).__name__ != 'IdentExpr'):
        raise T.Unsupported(key, 'descriptor cache requires its actual unconditional ready assignment after super')
    names = []
    for element in literal_elements(write.val, family):
        if (type(element).__name__ != 'CallExpr' or F.symbol_path(element.callee) != 'ctx.item_book.getDescriptor'
                or len(element.args) != 1 or type(element.args[0]).__name__ != 'LitExpr'
                or element.args[0].kind != 'str'):
            raise T.Unsupported(key, 'descriptor cache admits known literal Book results only')
        names.append(element.args[0].val)
    if names != NAMES[family]:
        raise T.Unsupported(key, 'literal descriptor cache order/identity differs')
    reader = program.method(owner, READERS[family])[1]
    memberships = [node for node, _, _ in F.walk(reader.body)
                   if type(node).__name__ == 'BinExpr' and node.op == 'in']
    if family == 'descriptor_set' and (len(memberships) != 1 or
            F.symbol_path(memberships[0].left) != 'item.descriptor' or
            F.symbol_path(memberships[0].right) != name):
        raise T.Unsupported(key, 'only the actual descriptor in cached Set reader is supported')
    return field, write, uses, writers, memberships


def make_policy(program, contract):
    raw = (F.RECIPE / 'recipe.json').read_bytes(); recipe = json.loads(raw)
    fields = {}
    for key, family in FIELDS.items():
        owner = key.rsplit('::', 1)[0]
        field, write, uses, writers, memberships = field_facts(program, key, family)
        fields[key] = {'family': family, 'effective_source_sha256': F.sha(program.sources[owner].encode()),
            'field_ast_sha256': digest(field), 'uses': uses, 'writers': writers,
            'literal_ast_sha256': digest(write.val), 'names': NAMES[family],
            'membership_ast_sha256': [digest(node) for node in memberships]}
    mapping = contract.get('literal_calls', {}).get('ctx.item_book.getDescriptor', {})
    return {'enabled': True, 'domain': DOMAIN, 'fields': fields,
        'reference_dll_sha256': recipe['target_dll_sha256'], 'recipe_sha256': F.sha(raw),
        'parser_effective_sha256': recipe['generator']['after_sha256'],
        'source_universe_sha256': digest(program.identities.get('sources')),
        'literal_keys_sha256': digest(mapping.get('keys')), 'literal_ids_sha256': digest(mapping.get('literal_ids')),
        'descriptor_attribute': contract.get('attributes', {}).get('item::descriptor'),
        'descriptor_getter_cpp_sha256': F.sha(descriptor_getter_cpp().encode()),
        'refs': [{'path': path, 'sha256': F.sha((F.ROOT / path).read_bytes())} for path in PRIMITIVES + CPP],
        'scope': 'Null until real ready assignment;fresh headers;exact descriptor identity/order;no numeric backing exposure/collection escape'}


def require_schema(contract):
    if not enabled(contract):
        raise T.Unsupported(POLICY, 'descriptor collection type needs explicit Source opt-in')
    policy = contract[POLICY]
    if policy.get('domain') != DOMAIN or {key: row.get('family') for key, row in policy.get('fields', {}).items()} != FIELDS:
        raise T.Unsupported(POLICY, 'exact two descriptor cache fields/families required')
    # Source collections cannot be smuggled through arbitrary Host signatures
    # or immutable-view iteration. Their constructors/membership are intrinsic.
    for section in ('calls', 'entry_points', 'entries', 'helper_signatures'):
        for value in contract.get(section, {}).values():
            for row in value if isinstance(value, list) else [value]:
                if row.get('result') in TYPES or set(row.get('args', [])) & TYPES.keys():
                    raise T.Unsupported(POLICY, 'descriptor collection Host/API argument/result escape is unsupported')
    for key, row in contract.get('fields', {}).items():
        if row.get('type') in TYPES and FIELDS.get(key) != row['type']:
            raise T.Unsupported(POLICY, 'descriptor collection field is outside the two Source caches')
    if any(row.get('type') in TYPES for row in contract.get('attributes', {}).values()):
        raise T.Unsupported(POLICY, 'descriptor collection foreign attribute escape is unsupported')
    if set(contract.get('views', {})) & TYPES.keys():
        raise T.Unsupported(POLICY, 'descriptor collection generic views are unsupported')
    return policy


def validate(program, contract):
    policy = require_schema(contract)
    raw = (F.RECIPE / 'recipe.json').read_bytes(); recipe = json.loads(raw)
    if (F.sha(raw) != json.loads((F.RECIPE / 'recipe.lock.json').read_bytes())['recipe_sha256']
            or policy.get('recipe_sha256') != F.sha(raw)
            or policy.get('reference_dll_sha256') != recipe['target_dll_sha256']
            or program.identities.get('target_dll_sha256') != policy.get('reference_dll_sha256')
            or policy.get('parser_effective_sha256') != recipe['generator']['after_sha256']
            or program.identities.get('parser_effective_sha256') != policy.get('parser_effective_sha256')
            or digest(program.identities.get('sources')) != policy.get('source_universe_sha256')):
        raise T.Unsupported(POLICY, 'collection recipe/DLL/parser/Source universe differs')
    refs = policy.get('refs', []); paths = {row['path']: row['sha256'] for row in refs}
    if len(refs) != len(paths) or set(paths) != set(PRIMITIVES + CPP) or any(
            F.sha((F.ROOT / path).read_bytes()) != sha for path, sha in paths.items()):
        raise T.Unsupported(POLICY, 'all unique collection primitive/Source CPP references required')
    expected = make_policy(program, contract)
    if any(policy.get(key) != expected[key] for key in ('fields', 'literal_keys_sha256', 'literal_ids_sha256',
            'descriptor_attribute', 'descriptor_getter_cpp_sha256')):
        raise T.Unsupported(POLICY, 'collection field/writer/reader/literal identities changed')
    nodes = {'literals': {}, 'writers': {}, 'memberships': {}}
    for key, family in FIELDS.items():
        _, write, _, _, memberships = field_facts(program, key, family)
        nodes['literals'][id(write.val)] = (key, family)
        nodes['writers'][id(write)] = key
        for node in memberships: nodes['memberships'][id(node)] = key
    return nodes


def field_policy(program, contract, owner_scope=None):
    if not enabled(contract): return {}
    owners = set(program.classes) if owner_scope is None else set(owner_scope)
    if not owners & {key.rsplit('::', 1)[0] for key in FIELDS}: return {}
    validate(program, contract)
    return {key: row for key, row in contract[POLICY]['fields'].items() if key.rsplit('::', 1)[0] in owners}


def nodes(lowerer):
    session = getattr(lowerer, 'session', lowerer)
    found = getattr(session, '_descriptor_collection_nodes', None)
    if found is None:
        found = validate(lowerer.program, lowerer.contract)
        session._descriptor_collection_nodes = found
    return found


def literal(lowerer, node, path):
    if not enabled(lowerer.contract) or type(node).__name__ not in ('ArrayExpr', 'DictExpr'): return None
    if lowerer.owner not in {key.rsplit('::', 1)[0] for key in FIELDS}: return None
    row = nodes(lowerer)['literals'].get(id(node))
    if row is None: return None
    key, family = row
    if (lowerer.owner != key.rsplit('::', 1)[0] or getattr(lowerer, 'leaf', lowerer.owner) != lowerer.owner
            or getattr(lowerer, 'current_method', None) not in (None, '_readyInit')):
        raise T.Unsupported(path, 'descriptor literal is outside its exact ready method')
    values = [lowerer.expr(element, path + '.descriptor[' + str(i) + ']')
              for i, element in enumerate(literal_elements(node, family))]
    if any(value.type != 'descriptor' for value in values):
        raise T.Unsupported(path, 'descriptor collection cannot change element identity domain')
    return T.Value(family, 'descriptor_collection_literal', values)


def require_writer(lowerer, stmt, key, path):
    if (nodes(lowerer)['writers'].get(id(stmt)) != key or stmt.op != '='
            or lowerer.owner != key.rsplit('::', 1)[0]
            or getattr(lowerer, 'leaf', lowerer.owner) != lowerer.owner
            or lowerer.current_method != '_readyInit'):
        raise T.Unsupported(path, 'descriptor cache write is outside its exact owned ready assignment')


def membership(lowerer, node, left, right, path):
    if id(node) not in nodes(lowerer)['memberships']:
        raise T.Unsupported(path, 'descriptor membership is outside the certified Source reader')
    key = nodes(lowerer)['memberships'][id(node)]
    readonly_descriptor = (left is not None and left.op == 'call' and left.data.get('key') == 'item::descriptor'
        and left.data.get('binding') == lowerer.contract[POLICY].get('descriptor_attribute')
        and left.data['binding'].get('readonly') is True
        and left.data['binding'].get('cpp') == 'h.rule_item_descriptor({recv})'
        and len(left.children) == 1 and left.children[0].type == 'item' and left.children[0].op == 'local')
    if (left is None or left.type != 'descriptor' or right.type != 'descriptor_set'
            or lowerer.owner != key.rsplit('::', 1)[0] or lowerer.current_method != 'canAffect_global'
            or getattr(lowerer, 'leaf', lowerer.owner) != lowerer.owner
            or not readonly_descriptor or right.op != 'field' or right.data != key
            or not lowerer.index_operand_pure(right)):
        raise T.Unsupported(path, 'descriptor membership requires its readonly identity operands/Source owner')
    binding = {'args': ['descriptor'], 'result': 'bool',
        'cpp': 'h.rule_descriptor_set_membership({arg0}, {recv})', 'phase': 'after_setup',
        'ready_effect': 'readonly_no_dispatch', 'emits_signals': []}
    lowerer.require_phase(binding, path)
    return T.Value('bool', 'call', [right, left], {'key': 'descriptor_set::in', 'receiver': True,
        'binding': binding, 'args_before_receiver': True, 'operand_order_proof': 'readonly_descriptor_and_header'})
