"""Four default Item-key dictionaries plus optional exact VampiricCollar."""
import json

import frontend as F
import typed_pass as T
import thunder_count_policy as thunder

POLICY = 'source_item_dict_policy'
DOMAIN = 'source_item_index_and_literal_bool_dicts'
INDEX = 'item_index_dict'
BOOL = 'item_bool_dict'
FIELDS = {
    'gd_core_items/Exclusive/BurningSpikes.gd::affectedItemsDict': (INDEX, 'onSpikesChanged'),
    'gd_core_items/Exclusive/Toad.gd::affectedItemsDict': (INDEX, 'onBuffsChanged'),
    'gd_core_items/Exclusive/InvestmentOpportunity.gd::affectedItemsDict': (BOOL, 'onBuffChanged'),
    'gd_core_items/Exclusive/PoisonFrog.gd::affectedItemsDict': (BOOL, 'onBuffsChanged')}
TARGETS = {72: 'gd_core_items/Exclusive/BurningSpikes.gd',
           191: 'gd_core_items/Exclusive/FrogPrince.gd',
           238: 'gd_core_items/Exclusive/InvestmentOpportunity.gd',
           327: 'gd_core_items/Exclusive/PoisonFrog.gd',
           475: 'gd_core_items/Exclusive/Toad.gd'}
VAMP = 'gd_core_items/Exclusive/VampiricCollar.gd'
VAMP_FIELD = VAMP + '::affectedItems_dict'
VAMP_EXTENSION = {'enabled': True, 'domain': 'exact_vampiric_damage_source_origin_dict_488'}
VAMP_ORIGIN_BINDING = {'type': 'origin', 'cpp': 'h.rule_source_origin_ref({recv})',
    'readonly': True, 'phase': 'after_setup', 'ready_effect': 'readonly_no_dispatch', 'emits_signals': []}
VAMP_PRIMITIVES = tuple('native_sim_cpp/static_v1/generator/' + name for name in
                        ('damage_source_atoms.inc', 'source_origin_atoms.inc'))
PRODUCER = 'core_util::arrayAsIndexDict'
PRODUCER_ROW = {'args': ['item_array'], 'result': INDEX,
    'cpp': 'h.rule_array_as_index_dict({recv}, {arg0})', 'phase': 'after_setup', 'emits_signals': []}
PRIMITIVES = tuple('native_sim_cpp/static_v1/generator/' + name for name in (
    'typed_dicts.hpp', 'dict_atoms.inc', 'typed_arrays.hpp', 'origin_ref.hpp', 'origin_atoms.inc'))
CPP = tuple('native_sim_cpp/versions/1.1.10/' + name for name in (
    'gd_rt.hpp', 'gd_rt.cpp', 'native_scalar_equal.hpp', 'engine_wrapper.cpp',
    'gen/shards/shard_00.cpp', 'gen/shards/shard_01.cpp', 'gen/shards/shard_02.cpp',
    'gen/shards/shard_07.cpp', 'gen/shards/shard_11.cpp', 'gen/shards/shard_12.cpp'))


def digest(value):
    return F.sha(json.dumps(F.serialize(value), sort_keys=True, separators=(',', ':'), allow_nan=False).encode())


def enabled(contract):
    return contract.get(POLICY, {}).get('enabled') is True


def vampiric_enabled(contract):
    extensions = contract.get(POLICY, {}).get('extensions', {})
    if not extensions:
        return False
    if (extensions != {'vampiric_collar': VAMP_EXTENSION} or
            extensions.get('vampiric_collar', {}).get('enabled') is not True):
        raise T.Unsupported(POLICY, 'only the exact optional VampiricCollar extension is admitted')
    return True


def active_fields(contract):
    fields = dict(FIELDS, **({VAMP_FIELD: (INDEX, 'onOpponentAttacked')} if vampiric_enabled(contract) else {}))
    if contract.get(thunder.POLICY, {}).get('enabled') is True:
        fields[thunder.FIELD] = (INDEX, None)
    return fields


def active_targets(contract):
    targets = TARGETS | ({488: VAMP} if vampiric_enabled(contract) else {})
    if contract.get(thunder.POLICY, {}).get('enabled') is True:
        targets[470] = thunder.OWNER
    return targets


def own_name(node):
    if type(node).__name__ == 'IdentExpr': return node.name
    if type(node).__name__ == 'AttrExpr' and F.symbol_path(node.recv) == 'self': return node.attr
    return None


def origin_call_binding(contract):
    raw = contract.get('calls', {}).get('event::getOrigin', {})
    options = raw if isinstance(raw, list) else [raw]
    matches = [row for row in options if row.get('args') == []]
    if len(matches) != 1:
        raise T.Unsupported(POLICY, 'one exact Event getOrigin overload required')
    result = dict(matches[0])
    # The existing normalizer annotates this source-bound const getter. The
    # primitive file/hash below proves it,not arbitrary metadata inference.
    result.setdefault('ready_effect', 'readonly_no_dispatch')
    return result


def facts(program, key):
    owner, name = key.rsplit('::', 1)
    family, callback = (INDEX, 'onOpponentAttacked') if key == VAMP_FIELD else FIELDS[key]
    decl = next(var for var in program.classes[owner].decl.vars if var.name == name)
    if decl.is_const or decl.type_ann != 'Dictionary' or decl.init is not None:
        raise T.Unsupported(key, 'Item-key Dict needs its actual annotated fresh-empty declaration')
    uses, writers, assigns, clears, memberships = {}, {}, [], [], []
    for candidate, ci in program.classes.items():
        if program.fields(candidate).get(name, (None,))[0] != owner: continue
        for fn in ci.decl.funcs:
            shadows = {p.name for p in fn.params} | {n.name for n, _, _ in F.walk(fn.body) if type(n).__name__ == 'VarStmt'}
            accesses, mutations = [], []
            for node, _, _ in F.walk(fn.body):
                if own_name(node) == name and not (type(node).__name__ == 'IdentExpr' and name in shadows):
                    accesses.append(digest(node))
                if type(node).__name__ == 'AssignStmt':
                    target = node.target.recv if type(node.target).__name__ == 'IndexExpr' else node.target
                    if own_name(target) == name and name not in shadows:
                        mutations.append(digest(node)); assigns.append((candidate, fn, node))
                if type(node).__name__ == 'CallExpr' and type(node.callee).__name__ == 'AttrExpr' and own_name(node.callee.recv) == name:
                    if node.callee.attr != 'clear' or node.args:
                        raise T.Unsupported(key, 'unknown Item-key Dict method/mutation')
                    mutations.append(digest(node)); clears.append((candidate, fn, node))
                if type(node).__name__ == 'BinExpr' and node.op == 'in' and own_name(node.right) == name:
                    memberships.append((candidate, fn, node))
            if accesses: uses[candidate + '::' + fn.name] = {'method_ast_sha256': digest(fn), 'accesses': accesses}
            if mutations: writers[candidate + '::' + fn.name] = {'method_ast_sha256': digest(fn), 'writes': mutations}
    if set(uses) != {owner + '::onPrepare', owner + '::' + callback} or len(assigns) != 1 or len(memberships) != 1:
        raise T.Unsupported(key, 'Item-key Dict reader/writer/alias closure differs')
    candidate, fn, assign = assigns[0]
    if candidate != owner or fn.name != 'onPrepare' or assign.op != '=':
        raise T.Unsupported(key, 'Dict writes must retain their actual Source prepare body')
    producer = None
    if family == INDEX:
        producer = assign.val
        vampiric_argument = (key == VAMP_FIELD and type(producer).__name__ == 'CallExpr' and
            len(producer.args) == 1 and type(producer.args[0]).__name__ == 'IdentExpr' and
            producer.args[0].name == 'affectedItems' and
            program.fields(owner).get('affectedItems', (None,))[0] == 'gd_core_items/RangerCollar.gd')
        ordinary_argument = (key != VAMP_FIELD and type(producer).__name__ == 'CallExpr' and
            len(producer.args) == 1 and type(producer.args[0]).__name__ == 'CallExpr' and
            F.symbol_path(producer.args[0].callee) == 'getAffectedItems' and not producer.args[0].args)
        if (clears or type(assign.target).__name__ != 'IdentExpr' or
                type(producer).__name__ != 'CallExpr' or F.symbol_path(producer.callee) != 'ctx.util.arrayAsIndexDict'
                or not (vampiric_argument or ordinary_argument)):
            raise T.Unsupported(key, 'index Dict must whole-assign its original fresh arrayAsIndexDict call')
    elif (len(clears) != 1 or clears[0][0] != owner or clears[0][1].name != 'onPrepare'
            or type(assign.target).__name__ != 'IndexExpr' or F.symbol_path(assign.target.key) != 'item'
            or type(assign.val).__name__ != 'LitExpr' or assign.val.kind != 'bool' or assign.val.val is not True):
        raise T.Unsupported(key, 'Bool Dict must keep clear then exact Item/literaltrue writes')
    candidate, fn, member = memberships[0]
    left = member.left
    ordinary_origin = (key != VAMP_FIELD and (
            F.symbol_path(left) == 'event.origin' or type(left).__name__ == 'CallExpr' and
            F.symbol_path(left.callee) == 'event.getOrigin' and not left.args))
    vampiric_origin = (key == VAMP_FIELD and F.symbol_path(left) == 'damageRes.damageSource.origin' and
        len(fn.params) == 1 and fn.params[0].name == 'damageRes' and fn.params[0].type_ann == 'CoreDamageResult')
    if candidate != owner or fn.name != callback or not (ordinary_origin or vampiric_origin):
        raise T.Unsupported(key, 'only actual Origin membership is authenticated')
    return decl, uses, writers, assign, clears, producer, member


def make_policy(program, contract):
    raw = (F.RECIPE / 'recipe.json').read_bytes(); recipe = json.loads(raw)
    fields = {}
    targets = active_targets(contract)
    for key, (family, _) in active_fields(contract).items():
        owner = key.rsplit('::', 1)[0]
        if key == thunder.FIELD:
            fields[key] = thunder.field_manifest(program)
            continue
        decl, uses, writers, assign, clears, producer, member = facts(program, key)
        leaves = [leaf for leaf in targets.values() if owner in program.lineage(leaf)]
        fields[key] = {'family': family, 'allowed_leaves': leaves,
            'effective_source_sha256': F.sha(program.sources[owner].encode()), 'field_ast_sha256': digest(decl),
            'uses': uses, 'writers': writers, 'assignment_ast_sha256': digest(assign),
            'clear_ast_sha256': [digest(call) for _, _, call in clears],
            'producer_ast_sha256': None if producer is None else digest(producer), 'membership_ast_sha256': digest(member)}
    result = {'enabled': True, 'domain': DOMAIN, 'fields': fields,
        'targets': {str(key): value for key, value in targets.items()},
        'reference_dll_sha256': recipe['target_dll_sha256'], 'recipe_sha256': F.sha(raw),
        'parser_effective_sha256': recipe['generator']['after_sha256'],
        'runtime_raw_sha256': F.sha(F.RUNTIME.read_bytes()),
        'source_universe_sha256': digest(program.identities.get('sources')),
        'target_sources': {leaf: F.sha(program.sources[leaf].encode()) for leaf in targets.values()},
        'util_method_ast_sha256': digest(program.method('gd_core/CoreUtil.gd', 'arrayAsIndexDict')[1]),
        'event_origin_method_ast_sha256': digest(program.method('gd_core/CoreEvent.gd', 'getOrigin')[1]),
        'frog_methods': {fn.name: digest(fn) for fn in program.classes[TARGETS[191]].decl.funcs},
        'origin_call_binding': origin_call_binding(contract),
        'origin_attribute_binding': contract.get('attributes', {}).get('event::origin'),
        'refs': [{'path': path, 'sha256': F.sha((F.ROOT / path).read_bytes())} for path in PRIMITIVES + CPP]}
    if vampiric_enabled(contract):
        ranger = 'gd_core_items/RangerCollar.gd'
        result.update(extensions={'vampiric_collar': dict(VAMP_EXTENSION)},
            damage_origin_attribute_binding=contract.get('attributes', {}).get('damage_source::origin'),
            result_source_attribute_binding=contract.get('attributes', {}).get('damage_result::damageSource'),
            inherited_array={'source': ranger, 'effective_source_sha256': F.sha(program.sources[ranger].encode()),
                'field_ast_sha256': digest(program.fields(VAMP)['affectedItems'][1]),
                'prepare_ast_sha256': digest(program.method(ranger, 'prepare')[1])},
            vampiric_primitive_refs=[{'path': path, 'sha256': F.sha((F.ROOT / path).read_bytes())}
                                    for path in VAMP_PRIMITIVES])
    return result


def require_schema(contract):
    p = contract.get(POLICY, {})
    admitted_fields = active_fields(contract)
    if (not enabled(contract) or p.get('domain') != DOMAIN
            or {key: row.get('family') for key, row in p.get('fields', {}).items()} != {key: row[0] for key, row in admitted_fields.items()}
            or contract.get('calls', {}).get(PRODUCER) != PRODUCER_ROW):
        raise T.Unsupported(POLICY, 'exact Source Item-key Dict fields/factory opt-in required')
    if thunder.FIELD in admitted_fields and p['fields'][thunder.FIELD] != contract[thunder.POLICY].get('field'):
        raise T.Unsupported(POLICY, 'Thunder field must match its sealed opaque-consumer proof')
    if vampiric_enabled(contract):
        source = contract.get('attributes', {}).get('damage_result::damageSource', {})
        if (contract.get('attributes', {}).get('damage_source::origin') != VAMP_ORIGIN_BINDING or
                source.get('type') != 'damage_source' or source.get('cpp') != 'h.rule_result_source_handle({recv})' or
                source.get('readonly') is not True or source.get('emits_signals') != [] or
                source.get('ready_effect') != 'readonly_no_dispatch'):
            raise T.Unsupported(POLICY, 'VampiricCollar needs exact readonly Result/Source OriginRef getters')
    families = {INDEX, BOOL}
    for key, value in contract.get('calls', {}).items():
        if key == PRODUCER: continue
        for row in value if isinstance(value, list) else [value]:
            if row.get('result') in families or set(row.get('args', [])) & families:
                raise T.Unsupported(POLICY, 'unknown Item-key Dict Host argument/result escape')
    for section in ('entry_points', 'entries', 'helper_signatures'):
        if any(row.get('result') in families or set(row.get('args', [])) & families
               for row in contract.get(section, {}).values()):
            raise T.Unsupported(POLICY, 'unknown Item-key Dict API/helper escape')
    for key, row in contract.get('fields', {}).items():
        if row.get('type') in families and admitted_fields.get(key, (None,))[0] != row['type']:
            raise T.Unsupported(POLICY, 'unknown Item-key Dict field binding')
    if any(row.get('type') in families for row in contract.get('attributes', {}).values()):
        raise T.Unsupported(POLICY, 'unknown Item-key Dict attribute binding')
    return p


def validate(program, contract):
    p = require_schema(contract); raw = (F.RECIPE / 'recipe.json').read_bytes(); recipe = json.loads(raw)
    if (F.sha(raw) != json.loads((F.RECIPE / 'recipe.lock.json').read_bytes())['recipe_sha256']
            or p.get('recipe_sha256') != F.sha(raw) or p.get('reference_dll_sha256') != recipe['target_dll_sha256']
            or program.identities.get('target_dll_sha256') != p.get('reference_dll_sha256')
            or p.get('parser_effective_sha256') != recipe['generator']['after_sha256']
            or program.identities.get('parser_effective_sha256') != p.get('parser_effective_sha256')
            or p.get('runtime_raw_sha256') != F.sha(F.RUNTIME.read_bytes())
            or p.get('source_universe_sha256') != digest(program.identities.get('sources'))):
        raise T.Unsupported(POLICY, 'Item-key Dict recipe/DLL/parser/runtime/Source differs')
    rows = p.get('refs', []); refs = {row['path']: row['sha256'] for row in rows}
    if len(refs) != len(rows) or set(refs) != set(PRIMITIVES + CPP) or any(F.sha((F.ROOT / path).read_bytes()) != sha for path, sha in refs.items()):
        raise T.Unsupported(POLICY, 'all unique Item-key Dict primitive/CPP refs required')
    expected = make_policy(program, contract)
    if any(p.get(key) != value for key, value in expected.items() if key != 'refs'):
        raise T.Unsupported(POLICY, 'Item-key Dict field/writer/reader/factory/Origin closure differs')
    runtime = json.loads(F.RUNTIME.read_bytes())
    targets = active_targets(contract)
    for kind, row in enumerate(runtime['items'].values()):
        if kind in targets and row['script'].removeprefix('res://') != targets[kind]:
            raise T.Unsupported(POLICY, 'actual registered Source kind identity differs')
    nodes = {'members': {}, 'producers': {}, 'index_writes': {}, 'clear': {}}
    for key, (family, _) in active_fields(contract).items():
        if key == thunder.FIELD:
            continue # Private complete calls;no ordinary Origin/index operation.
        _, _, _, assign, clears, producer, member = facts(program, key)
        nodes['members'][id(member)] = key
        if producer is not None: nodes['producers'][id(producer)] = key
        else: nodes['index_writes'][id(assign.target)] = (key, digest(assign.val))
        for _, _, call in clears: nodes['clear'][id(call)] = key
    return nodes


def field_policy(program, contract, owner_scope=None):
    if not enabled(contract): return {}
    owners = set(program.classes) if owner_scope is None else set(owner_scope)
    if not owners & {key.rsplit('::', 1)[0] for key in active_fields(contract)}: return {}
    validate(program, contract)
    return {key: row for key, row in contract[POLICY]['fields'].items() if key.rsplit('::', 1)[0] in owners}


def nodes(lowerer):
    session = getattr(lowerer, 'session', lowerer)
    result = getattr(session, '_source_item_dict_nodes', None)
    if result is None:
        result = validate(lowerer.program, lowerer.contract); session._source_item_dict_nodes = result
    return result


def require_owner(lowerer, key, method, path):
    row = lowerer.contract[POLICY]['fields'][key]
    if (lowerer.owner != key.rsplit('::', 1)[0] or getattr(lowerer, 'leaf', lowerer.owner) not in row['allowed_leaves']
            or getattr(lowerer, 'current_method', None) not in (None, method)):
        raise T.Unsupported(path, 'Item-key Dict operation is outside its exact Source leaf/method')


def require_producer(lowerer, node, path):
    key = nodes(lowerer)['producers'].get(id(node))
    if key is None: raise T.Unsupported(path, 'arrayAsIndexDict is outside its two Source producers')
    require_owner(lowerer, key, 'onPrepare', path)
    if 'ctx' in lowerer.locals or lowerer.fields.get('ctx', (None,))[0] != 'gd_core/CoreItem.gd':
        raise T.Unsupported(path, 'arrayAsIndexDict Context receiver is shadowed')
    if key == VAMP_FIELD and ('affectedItems' in lowerer.locals or
            lowerer.fields.get('affectedItems', (None,))[0] != 'gd_core_items/RangerCollar.gd'):
        raise T.Unsupported(path, 'VampiricCollar producer must read the inherited Ranger affectedItems field')


def require_clear(lowerer, node, path):
    key = nodes(lowerer)['clear'].get(id(node))
    if key is None: raise T.Unsupported(path, 'ItemBool Dict clear is outside its original prepare')
    require_owner(lowerer, key, 'onPrepare', path)


def require_index_write(lowerer, target, rhs, operator, path):
    found = nodes(lowerer)['index_writes'].get(id(target))
    if found is None or operator != '=' or digest(rhs) != found[1]:
        raise T.Unsupported(path, 'ItemBool Dict write needs the exact Source Item/literaltrue assignment')
    require_owner(lowerer, found[0], 'onPrepare', path)


def membership(lowerer, node, origin, dict_value, path):
    key = nodes(lowerer)['members'].get(id(node))
    if key is None: raise T.Unsupported(path, 'Origin membership is outside the exact Source callbacks')
    require_owner(lowerer, key, active_fields(lowerer.contract)[key][1], path)
    if origin is None or origin.type != 'origin' or origin.op != 'call':
        raise T.Unsupported(path, 'Origin membership cannot coerce a numeric/object key into Origin')
    if key == VAMP_FIELD:
        return vampiric_membership(lowerer, origin, dict_value, path)
    expected = lowerer.contract[POLICY].get('origin_attribute_binding' if origin.data.get('key') == 'event::origin' else 'origin_call_binding')
    if (origin.type != 'origin' or origin.op != 'call' or origin.data.get('binding') != expected
            or expected.get('cpp') != 'h.rule_event_origin({recv})' or expected.get('emits_signals') != []
            or len(origin.children) != 1 or origin.children[0].type != 'event' or origin.children[0].op != 'local'
            or dict_value.op != 'field' or dict_value.data != key or not lowerer.index_operand_pure(dict_value)):
        raise T.Unsupported(path, 'Origin membership needs the actual readonly Event-origin and live Dict field')
    binding = {'args': ['origin', dict_value.type], 'result': 'bool',
        'cpp': 'h.rule_item_dict_origin_in({arg0}, {arg1})', 'phase': 'after_setup',
        'ready_effect': 'readonly_no_dispatch', 'emits_signals': []}
    lowerer.require_phase(binding, path)
    return T.Value('bool', 'call', [origin, dict_value], {'key': dict_value.type + '::origin_in',
        'receiver': False, 'binding': binding, 'operand_order_proof': 'source_readonly_origin_and_header'})


def vampiric_membership(lowerer, origin, dict_value, path):
    """One exact DamageResult->Source->Origin read, retaining Character/Null."""
    policy = lowerer.contract[POLICY]
    source = origin.children[0] if len(origin.children) == 1 else None
    result = source.children[0] if source is not None and len(source.children) == 1 else None
    if (origin.data.get('key') != 'damage_source::origin' or
            origin.data.get('binding') != policy.get('damage_origin_attribute_binding') or
            source is None or source.type != 'damage_source' or source.op != 'call' or
            source.data.get('key') != 'damage_result::damageSource' or
            source.data.get('binding') != policy.get('result_source_attribute_binding') or
            result is None or result.type != 'damage_result' or result.op != 'local' or
            dict_value.type != INDEX or dict_value.op != 'field' or dict_value.data != VAMP_FIELD or
            not lowerer.index_operand_pure(origin) or not lowerer.index_operand_pure(dict_value)):
        raise T.Unsupported(path, 'VampiricCollar membership needs its actual readonly damage Source OriginRef and live Dict')
    binding = {'args': ['origin', INDEX], 'result': 'bool',
        'cpp': 'h.rule_item_dict_origin_in({arg0}, {arg1})', 'phase': 'after_setup',
        'ready_effect': 'readonly_no_dispatch', 'emits_signals': []}
    lowerer.require_phase(binding, path)
    return T.Value('bool', 'call', [origin, dict_value], {'key': INDEX + '::origin_in',
        'receiver': False, 'binding': binding, 'operand_order_proof': 'exact_readonly_damage_source_origin_and_header'})
