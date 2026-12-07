"""Source-locked stack predicates at Native truth consumers, never raw GD.

Core/MagicRing return an Int mask; SpinToWin returns Bool.  The separate
mandatory table transports only their truth.  Foreign raw calls have no
single result tag and stay unsupported; self/qualified helpers keep their tag.
"""
import json

import frontend as F
import typed_pass as T

POLICY = 'stack_truth_projection'
DOMAIN = 'source_locked_native_stack_truth_consumers'
ENTRY = 'gainsStack_truth'
SIGNATURE = {'method': 'gainsStack', 'args': ['i64'], 'result': 'bool',
             'stack_truth_projection': 'numeric_or_null'}
DEFINITIONS = ('gd_core/CoreItem.gd', 'gd_core_items/Exclusive/MagicRing.gd',
               'gd_core_items/Exclusive/SpintoWin.gd')
CONSUMERS = tuple((owner, method) for owner, method in (
    ('gd_core_items/DeathScythe.gd', 'canAffect'),
    ('gd_core_items/VampiricScythe.gd', 'canAffect'),
    ('gd_core_items/Exclusive/BurningSpikes.gd', 'canAffect'),
    ('gd_core_items/Exclusive/CapofBrilliance.gd', 'canAffect'),
    ('gd_core_items/Exclusive/MagicBadge.gd', 'canAffect'),
    ('gd_core_items/Exclusive/ScholarBag.gd', 'canApplyEffect'),
    ('gd_core_items/Exclusive/WarScythe.gd', 'canAffect'),
    ('gd_core_items/Exclusive/Automanaton.gd', 'canAffect'),
    ('gd_core_items/Exclusive/HeartShield.gd', 'canAffect')))
CPP_PATHS = tuple('native_sim_cpp/versions/1.1.10/' + path for path in (
    'gd_rt.hpp', 'gd_rt.cpp', 'native_scalar_equal.hpp', 'engine_wrapper.cpp',
    'gen/shards/shard_00.cpp', 'gen/shards/shard_02.cpp',
    'gen/shards/shard_03.cpp', 'gen/shards/shard_06.cpp',
    'gen/shards/shard_07.cpp', 'gen/shards/shard_08.cpp',
    'gen/shards/shard_09.cpp', 'gen/shards/shard_10.cpp',
    'gen/shards/shard_11.cpp'))


def digest(value):
    return F.sha(json.dumps(F.serialize(value), sort_keys=True, separators=(',', ':'), allow_nan=False).encode())


def is_call(node):
    return (type(node).__name__ == 'CallExpr' and type(node.callee).__name__ == 'AttrExpr'
            and node.callee.attr == 'gainsStack' and F.symbol_path(node.callee.recv) != 'self')


def declaration(program, owner, method):
    found = program.method(owner, method)
    if found is None or found[0] != owner:
        raise T.Unsupported(POLICY, 'missing owned Source method:' + owner + '::' + method)
    return found[1]


def make_policy(program):
    """Small explicit Root merge factory; does not compile or admit any kind."""
    recipe_raw = (F.RECIPE / 'recipe.json').read_bytes()
    recipe = json.loads(recipe_raw)
    consumers = {}
    for owner, method in CONSUMERS:
        fn = declaration(program, owner, method)
        nodes = [node for node, _, _ in F.walk(fn.body) if is_call(node)]
        if len(nodes) != 1:
            raise T.Unsupported(POLICY, 'expected one stack read in actual consumer')
        consumers[owner + '::' + method] = {
            'effective_source_sha256': F.sha(program.sources[owner].encode()),
            'method_ast_sha256': digest(fn), 'call_ast_sha256': digest(nodes[0])}
    owners = set(DEFINITIONS) | {owner for owner, _ in CONSUMERS} | {
        'gd_core/CoreItemData.gd', 'gd_core/CoreConst.gd'}
    return {'enabled': True, 'domain': DOMAIN,
        'reference_dll_sha256': recipe['target_dll_sha256'],
        'recipe_sha256': F.sha(recipe_raw), 'parser_effective_sha256': recipe['generator']['after_sha256'],
        'source_universe_sha256': digest(program.identities.get('sources')),
        'sources': {owner: F.sha(program.sources[owner].encode()) for owner in sorted(owners)},
        'definitions': {owner + '::gainsStack': digest(declaration(program, owner, 'gainsStack')) for owner in DEFINITIONS},
        'consumers': consumers,
        'frozen_cpp': [{'path': path, 'sha256': F.sha((F.ROOT / path).read_bytes())} for path in CPP_PATHS],
        'transport': 'mandatory Bool table only;Core/MagicRing Int and Spin Bool raw helpers remain distinct',
        'host_integration': 'rule_stack_truth(Item,I64): Null false;otherwise actual dispatch_gainsStack_truth;no RNG/log/FP arithmetic'}


def entry_request(contract, name, args, result, discard_return):
    return (contract.get(POLICY, {}).get('enabled') is True and name == 'gainsStack'
            and args == ['i64'] and result == 'bool' and not discard_return
            and contract.get('entry_points', {}).get(ENTRY) == SIGNATURE)


def validate(program, contract):
    policy = contract.get(POLICY, {})
    if policy.get('enabled') is not True:
        return {}
    if (policy.get('domain') != DOMAIN or contract.get('entry_points', {}).get(ENTRY) != SIGNATURE
            or 'gainsStack' in contract.get('entry_points', {})
            or 'item::gainsStack' in contract.get('calls', {})):
        raise T.Unsupported(POLICY, 'separate mandatory Bool entry required;old raw foreign/table contract must be removed')
    recipe_raw = (F.RECIPE / 'recipe.json').read_bytes()
    recipe = json.loads(recipe_raw)
    lock = json.loads((F.RECIPE / 'recipe.lock.json').read_bytes())
    if (F.sha(recipe_raw) != lock['recipe_sha256'] or F.sha(recipe_raw) != policy.get('recipe_sha256')
            or recipe['target_dll_sha256'] != policy.get('reference_dll_sha256')
            or program.identities.get('target_dll_sha256') != policy.get('reference_dll_sha256')
            or recipe['generator']['after_sha256'] != policy.get('parser_effective_sha256')
            or program.identities.get('parser_effective_sha256') != policy.get('parser_effective_sha256')
            or digest(program.identities.get('sources')) != policy.get('source_universe_sha256')):
        raise T.Unsupported(POLICY, 'frozen recipe/DLL/parser/Source universe differs')
    refs = policy.get('frozen_cpp', [])
    paths = {row['path']: row['sha256'] for row in refs}
    if (len(paths) != len(refs) or set(paths) != set(CPP_PATHS)
            or any(F.sha((F.ROOT / path).read_bytes()) != sha for path, sha in paths.items())):
        raise T.Unsupported(POLICY, 'complete unique stack producer/consumer CPP evidence required')
    expected = make_policy(program)
    for key in ('sources', 'definitions', 'consumers'):
        if policy.get(key) != expected[key]:
            raise T.Unsupported(POLICY, 'Source stack ' + key + ' changed')
    actual = {owner + '::gainsStack': digest(fn) for owner, info in program.classes.items()
              for fn in info.decl.funcs if fn.name == 'gainsStack'}
    if actual != expected['definitions']:
        raise T.Unsupported(POLICY, 'stack override closure differs')
    nodes = {}
    for owner, method in CONSUMERS:
        fn = declaration(program, owner, method)
        if len(fn.params) != 1 or fn.params[0].type_ann is not None:
            raise T.Unsupported(POLICY, 'Native consumer parameter shape differs')
        call = next(node for node, _, _ in F.walk(fn.body) if is_call(node))
        if (type(call.callee.recv).__name__ != 'IdentExpr' or call.callee.recv.name != fn.params[0].name
                or len(call.args) != 1):
            raise T.Unsupported(POLICY, 'stack receiver must be the actual Item consumer argument')
        nodes[id(call)] = (owner, method, digest(call))
    return nodes


def lower(lowerer, node, path):
    policy = lowerer.contract.get(POLICY, {})
    if policy.get('enabled') is not True or not is_call(node):
        return None
    session = lowerer.session
    row = session.stack_truth_nodes.get(id(node))
    if (row is None or row[:2] != (lowerer.owner, lowerer.current_method)
            or not getattr(lowerer, 'native_truth_entry', False) or digest(node) != row[2]):
        raise T.Unsupported(path, 'foreign raw gainsStack result escapes the certified Native truth consumer')
    # Source _ca arguments precede receiver evaluation. The source-locked
    # receiver is a caller-local Item;the original mask remains an I64 value.
    mask = lowerer.expr(node.args[0], path + '.args[0]')
    receiver = lowerer.expr(node.callee.recv, path + '.recv')
    if (mask.type != 'i64' or receiver.type != 'item' or receiver.op != 'local'):
        raise T.Unsupported(path, 'stack truth needs the original I64 mask and Item caller-local')
    binding = {'args': ['i64'], 'result': 'bool', 'cpp': 'h.rule_stack_truth({recv}, {arg0})',
               'phase': 'after_setup', 'ready_effect': 'readonly_no_dispatch', 'emits_signals': [],
               'external_entry_required': [ENTRY]}
    lowerer.require_phase(binding, path)
    session.host_calls.add('projection::stack_truth')
    session.stack_truth_consumers[(row[0], row[1], path)] = {'owner': row[0], 'method': row[1],
        'path': path, 'call_ast_sha256': row[2], 'table': ENTRY}
    return T.Value('bool', 'call', [receiver, mask], {'key': 'projection::stack_truth',
        'receiver': True, 'binding': binding, 'args_before_receiver': True})
