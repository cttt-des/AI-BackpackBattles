"""Three Source statements absent from the sealed CABI's frozen CPP path.

The effective GD has no enclosing If. The actual 3539 caller/postgen recipe
does: native_trace_diag_enabled guards the complete diagnostic region. This
module neither deletes an arbitrary trace call nor suppresses its arguments.
"""
import json

import frontend as F
import typed_pass as T

POLICY = 'eggscalibur_diagnostic_projection'
OWNER = 'gd_core_items/Eggscalibur.gd'
METHOD = 'onDealtDamage'
DOMAIN = 'frozen_cpp_trace_disabled_statement_region'
CALLER = 'native_sim_cpp/versions/1.1.10/gen/shards/shard_12.cpp'
HEADER = 'native_sim_cpp/versions/1.1.10/native_inline_dispatch.hpp'
RNG_CPP = 'native_sim_cpp/versions/1.1.10/gen/shards/shard_03.cpp'
WRAPPER = 'native_sim_cpp/versions/1.1.10/engine_wrapper.cpp'
SOURCE_PATHS = ['$.body[1].branches[0][1][' + str(i) + ']' for i in (2, 3, 4)]
LOWERING_PATHS = ['$.body[1].branches[0].body[' + str(i) + ']' for i in (2, 3, 4)]


def digest(value):
    return F.sha(json.dumps(F.serialize(value), sort_keys=True, separators=(',', ':'), allow_nan=False).encode())


def region(program):
    selected = program.method(OWNER, METHOD) if OWNER in program.classes else None
    if selected is None or selected[0] != OWNER:
        raise T.Unsupported(POLICY, 'diagnostic caller must be the actual owned Source method')
    fn = selected[1]
    if len(fn.body) != 2 or type(fn.body[1]).__name__ != 'IfStmt' or len(fn.body[1].branches) != 1 or fn.body[1].else_body:
        raise T.Unsupported(POLICY, 'complete Eggscalibur event branch shape differs')
    condition, body = fn.body[1].branches[0]
    if (F.symbol_path(condition) != 'event' or len(body) != 6 or
            [type(stmt).__name__ for stmt in body[2:5]] != ['VarStmt', 'ForStmt', 'ExprStmt'] or
            type(body[1]).__name__ != 'ExprStmt' or F.symbol_path(body[1].expr.callee) != 'ctx.rng.shuffleEngine' or
            type(body[5]).__name__ != 'ForStmt' or len(body[5].body) != 1 or
            type(body[5].body[0]).__name__ != 'ExprStmt' or
            F.symbol_path(body[5].body[0].expr.callee) != 'food.doCooldownEffect'):
        raise T.Unsupported(POLICY, 'only the exact three-statement region between shuffle and business iteration is supported')
    return fn, body[2:5]


def cpp_region(cpp):
    marker = 'gd::GdVal Gd__gd_core_items__Eggscalibur::fn_onDealtDamage('
    if cpp.count(marker) != 1:
        raise T.Unsupported(POLICY, 'frozen CPP caller is missing or ambiguous')
    function = cpp.split(marker, 1)[1].split('\n}\n', 1)[0]
    guard = 'if (gd::native_trace_diag_enabled(this->f_ctx)) {'
    if function.count(guard) != 1:
        raise T.Unsupported(POLICY, 'frozen CPP diagnostic region has no unique trace gate')
    begin = function.index(guard)
    start = begin + len(guard)
    depth = 1
    for stop in range(start, len(function)):
        depth += (function[stop] == '{') - (function[stop] == '}')
        if depth == 0:
            break
    else:
        raise T.Unsupported(POLICY, 'unterminated frozen CPP trace region')
    before, body, after = function[:begin], function[start:stop], function[stop + 1:]
    if ('SYM_GEN_shuffleEngine_1747' not in before or 'SYM_GEN_doCooldownEffect_144' in body or
            'lv__ids' not in body or 'SYM_GEN_trace_diag_1741' not in body or
            'SYM_GEN_doCooldownEffect_144' not in after):
        raise T.Unsupported(POLICY, 'CPP gate no longer separates diagnostic arguments from the business calls')
    return function, body


def validate(program, policy):
    if policy.get('enabled') is not True or policy.get('domain') != DOMAIN:
        raise T.Unsupported(POLICY, 'explicit frozen disabled-trace domain required')
    recipe_raw = (F.RECIPE / 'recipe.json').read_bytes()
    recipe = json.loads(recipe_raw)
    lock = json.loads((F.RECIPE / 'recipe.lock.json').read_bytes())
    identities = program.identities
    if (F.sha(recipe_raw) != lock['recipe_sha256'] or policy.get('recipe_sha256') != F.sha(recipe_raw) or
            identities.get('recipe_sha256') != policy.get('recipe_sha256') or
            identities.get('target_dll_sha256') != policy.get('reference_dll_sha256') or
            recipe['target_dll_sha256'] != policy.get('reference_dll_sha256') or
            identities.get('parser_effective_sha256') != recipe['generator']['after_sha256'] or
            digest(identities.get('sources')) != policy.get('source_universe_sha256')):
        raise T.Unsupported(POLICY, 'reference DLL/recipe/parser/Source universe identity differs')
    patch = next(row for row in recipe['postgen_patches'] if row['path'] == 'gen/shards/shard_12.cpp')
    if (policy.get('postgen_patch') != patch or
            F.sha((F.RECIPE / patch['patch']).read_bytes()) != patch['patch_sha256']):
        raise T.Unsupported(POLICY, 'actual caller postgen patch identity differs')
    cpp_refs = policy.get('frozen_cpp', [])
    expected_paths = {CALLER, HEADER, RNG_CPP, WRAPPER}
    refs = {row['path']: row['sha256'] for row in cpp_refs}
    if len(refs) != len(cpp_refs) or set(refs) != expected_paths or any(
            F.sha((F.ROOT / path).read_bytes()) != sha for path, sha in refs.items()):
        raise T.Unsupported(POLICY, 'frozen caller/trace gate/RNG defaults/CABI producer evidence differs')
    if refs[CALLER] != patch['after_sha256']:
        raise T.Unsupported(POLICY, 'postgen caller is not the frozen output')
    fn, statements = region(program)
    proof = policy.get('consumer', {})
    if (proof.get('owner') != OWNER or proof.get('method') != METHOD or
            F.sha(program.sources[OWNER].encode()) != recipe['repository_gd_sha256'][OWNER] or
            F.sha(program.sources[OWNER].encode()) != proof.get('effective_source_sha256') or
            digest(fn) != proof.get('method_ast_sha256') or proof.get('source_paths') != SOURCE_PATHS or
            proof.get('lowering_paths') != LOWERING_PATHS or proof.get('statement_ast_sha256') != [digest(stmt) for stmt in statements]):
        raise T.Unsupported(POLICY, 'complete Source caller/three region nodes differ')
    function, body = cpp_region((F.ROOT / CALLER).read_text(encoding='utf8'))
    if F.sha(function.encode()) != policy.get('cpp_function_sha256') or F.sha(body.encode()) != policy.get('cpp_region_sha256'):
        raise T.Unsupported(POLICY, 'actual CPP trace region differs')
    # Hash-bound evidence above includes exact typed Context/CoreRng producers,
    # oracle_trace=false, _stacktrace=false and the empty-environment assignment.
    # Neither public replay input nor debug-event API writes those fields.
    return {id(stmt): {'path': path, 'statement_ast_sha256': digest(stmt)}
            for stmt, path in zip(statements, LOWERING_PATHS)}


def skip_statement(lowerer, stmt, path):
    policy = lowerer.contract.get(POLICY, {})
    if policy.get('enabled') is not True or lowerer.owner != OWNER or lowerer.current_method != METHOD:
        return False
    if getattr(lowerer, 'leaf', lowerer.owner) != OWNER:
        return False # no unproved inherited/derived context admission
    session = getattr(lowerer, 'session', lowerer)
    cache = getattr(session, '_eggscalibur_diagnostic_projection_nodes', None)
    if cache is None:
        cache = validate(lowerer.program, policy)
        session._eggscalibur_diagnostic_projection_nodes = cache
    match = cache.get(id(stmt))
    if match is None:
        return False
    if (path != match['path'] or digest(stmt) != match['statement_ast_sha256'] or 'ctx' in lowerer.locals or
            lowerer.fields.get('ctx', (None,))[0] != 'gd_core/CoreItem.gd'):
        raise T.Unsupported(path, 'certified diagnostic node/path/context changed or is shadowed')
    audit = getattr(session, 'pruned_eggscalibur_diagnostics', None)
    if audit is None:
        audit = session.pruned_eggscalibur_diagnostics = {}
    audit[(OWNER, METHOD, path)] = dict(match, reference_dll_sha256=policy['reference_dll_sha256'], domain=DOMAIN)
    return True
