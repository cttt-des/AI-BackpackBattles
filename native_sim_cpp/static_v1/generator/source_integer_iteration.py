"""Only the three frozen Bow attack-effect Int sequence loops.

The actual gd_iter_seq(Int) captures n, then yields Int0..n-1; n<=0
is empty. No Float/Bool coercion, general range or synthesized Array domain.
"""
import json

import frontend as F
import typed_pass as T

POLICY = 'source_integer_iteration'
DOMAIN = 'sealed_bow_i64_sequence_nodes'
METHOD = 'onWeaponAttacked'
OWNERS = ('gd_core_items/BowandArrow.gd', 'gd_core_items/PoisonBow.gd', 'gd_core_items/ThornBow.gd')
CPP_PATHS = tuple('native_sim_cpp/versions/1.1.10/' + path for path in (
    'gd_rt.hpp', 'gd_rt.cpp', 'gen/shards/shard_00.cpp', 'gen/shards/shard_03.cpp',
    'gen/shards/shard_04.cpp', 'gen/shards/shard_06.cpp', 'gen/shards/shard_10.cpp'))


def digest(value):
    return F.sha(json.dumps(F.serialize(value), sort_keys=True, separators=(',', ':'), allow_nan=False).encode())


def source_loop(program, owner):
    target = program.method(owner, METHOD)
    if target is None or target[0] != owner:
        raise T.Unsupported(POLICY, 'integer loop must be the owned Bow callback')
    fn = target[1]
    found = [(node, path) for node, path, _ in F.walk(fn.body) if type(node).__name__ == 'ForStmt']
    counts = [node for node, _, _ in F.walk(fn.body)
              if type(node).__name__ == 'VarStmt' and node.name == 'attackEffectCount']
    if len(found) != 1 or len(counts) != 1:
        raise T.Unsupported(POLICY, 'one actual count and loop required')
    loop, path = found[0]
    init = counts[0].init
    if (type(loop.seq).__name__ != 'IdentExpr' or loop.seq.name != 'attackEffectCount' or loop.var != 'i'
            or counts[0].type_ann is not None or type(init).__name__ != 'BinExpr' or init.op != '+'
            or type(init.left).__name__ != 'LitExpr' or init.left.kind != 'int' or init.left.val != 1
            or type(init.right).__name__ != 'CallExpr' or type(init.right.callee).__name__ != 'IdentExpr'
            or init.right.callee.name != 'rollDoubleAttackEffect' or init.right.args):
        raise T.Unsupported(POLICY, 'only Int1 plus actual rollDoubleAttackEffect snapshot is certified')
    return fn, loop, path, counts[0]


def make_policy(program):
    raw = (F.RECIPE / 'recipe.json').read_bytes(); recipe = json.loads(raw)
    loops = {}
    for owner in OWNERS:
        fn, loop, path, count = source_loop(program, owner)
        loops[owner + '::' + METHOD] = {'effective_source_sha256': F.sha(program.sources[owner].encode()),
            'method_ast_sha256': digest(fn), 'loop_ast_sha256': digest(loop), 'source_node_path': path,
            'count_ast_sha256': digest(count)}
    return {'enabled': True, 'domain': DOMAIN, 'reference_dll_sha256': recipe['target_dll_sha256'],
        'recipe_sha256': F.sha(raw), 'parser_effective_sha256': recipe['generator']['after_sha256'],
        'source_universe_sha256': digest(program.identities.get('sources')), 'loops': loops,
        'count_producer': {'source': 'gd_core/CoreItem.gd',
            'effective_source_sha256': F.sha(program.sources['gd_core/CoreItem.gd'].encode()),
            'method_ast_sha256': digest(program.method('gd_core/CoreItem.gd', 'rollDoubleAttackEffect')[1]),
            'range': [1, 2], 'reason': 'original Int1 + gd_coerce_int(CoreRng.flip Bool) once before loop'},
        'frozen_cpp': [{'path': path, 'sha256': F.sha((F.ROOT / path).read_bytes())} for path in CPP_PATHS],
        'semantics': 'capture I64 bound once;nonpositive empty;I64 indices0..n-1;body cannot alter bound;existing break/continue/reused-local semantics',
        'scope': 'three exact owned callbacks only;no general I64/Bool/Float iteration or fabricated fixed Array'}


def validate(program, policy):
    if policy.get('enabled') is not True or policy.get('domain') != DOMAIN:
        raise T.Unsupported(POLICY, 'explicit exact Bow integer-loop domain required')
    raw = (F.RECIPE / 'recipe.json').read_bytes(); recipe = json.loads(raw)
    lock = json.loads((F.RECIPE / 'recipe.lock.json').read_bytes())
    if (F.sha(raw) != lock['recipe_sha256'] or policy.get('recipe_sha256') != F.sha(raw)
            or policy.get('reference_dll_sha256') != recipe['target_dll_sha256']
            or program.identities.get('target_dll_sha256') != policy.get('reference_dll_sha256')
            or policy.get('parser_effective_sha256') != recipe['generator']['after_sha256']
            or program.identities.get('parser_effective_sha256') != policy.get('parser_effective_sha256')
            or digest(program.identities.get('sources')) != policy.get('source_universe_sha256')):
        raise T.Unsupported(POLICY, 'integer-loop recipe/DLL/parser/Source identity differs')
    refs = policy.get('frozen_cpp', []); paths = {row['path']: row['sha256'] for row in refs}
    if (len(paths) != len(refs) or set(paths) != set(CPP_PATHS)
            or any(F.sha((F.ROOT / path).read_bytes()) != sha for path, sha in paths.items())):
        raise T.Unsupported(POLICY, 'all unique integer iterator/Bow/count-producer CPP references required')
    expected = make_policy(program)
    if policy.get('loops') != expected['loops'] or policy.get('count_producer') != expected['count_producer']:
        raise T.Unsupported(POLICY, 'complete callback/count/loop Source evidence differs')
    declarations = [owner for owner, ci in program.classes.items()
                    for fn in ci.decl.funcs if fn.name == 'rollDoubleAttackEffect']
    if declarations != ['gd_core/CoreItem.gd']:
        raise T.Unsupported(POLICY, 'count producer virtual closure differs')
    return {id(source_loop(program, owner)[1]): owner for owner in OWNERS}


def integer_view(lowerer, stmt, path, sequence):
    policy = lowerer.contract.get(POLICY, {})
    if policy.get('enabled') is not True:
        raise T.Unsupported(path, 'I64 foreach requires an exact Source-bound integer-loop opt-in')
    session = getattr(lowerer, 'session', lowerer)
    nodes = getattr(session, '_source_integer_iteration_nodes', None)
    if nodes is None:
        nodes = validate(lowerer.program, policy)
        session._source_integer_iteration_nodes = nodes
    owner = nodes.get(id(stmt))
    proof = policy.get('loops', {}).get(str(owner) + '::' + METHOD, {})
    if (owner != lowerer.owner or getattr(lowerer, 'leaf', owner) != owner
            or lowerer.current_method != METHOD or digest(stmt) != proof.get('loop_ast_sha256')
            or sequence.type != 'i64' or sequence.op != 'local' or sequence.data != 'attackEffectCount'):
        raise T.Unsupported(path, 'integer foreach is outside the three exact owned Source loop nodes')
    return {'element': 'i64', 'source_i64_sequence': True, 'source_owner': owner,
            'source_loop_ast_sha256': proof['loop_ast_sha256'], 'bound_range': [1, 2]}
