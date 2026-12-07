"""Three exact sealed-CABI preparation projections;not a UI/dead-code pass.

Shaman's private String list is unobserved by admitted battle entries. Its
initializer remains Source and is accepted by the existing inert-literal audit;
only its exact ready tail is skipped. Echo/Pest reuse the frozen disabled-trace
proof and separately bind their actual callers. Executable business AST stays.
"""
import json

import frontend as F
import typed_pass as T
import eggscalibur_diagnostic_projection as egg
from source_identifier_projection import cpp_function

POLICY = 'exact_preparation_projection'
DOMAIN = 'sealed_cabi_exact_preparation_nodes'
SHAMAN = 'gd_core_items/Exclusive/ShamanMask.gd'
ECHO = 'gd_core_items/Exclusive/EchoingBattlecry.gd'
PEST = 'gd_core_items/PestilenceFlask.gd'
ROWS = {
    (SHAMAN, '_readyInit'): ((2,), 'shard_09.cpp'),
    (ECHO, 'onPrepare'): ((1, 2, 3, 5), 'shard_05.cpp'),
    (PEST, 'onOpponentHeal'): ((1, 2, 3, 4), 'shard_14.cpp'),
}
TRACE_CONTRACT = 'native_sim_cpp/static_v1/generator/eggscalibur_diagnostic_projection_contract.json'


def digest(value):
    return F.sha(json.dumps(F.serialize(value), sort_keys=True, separators=(',', ':'), allow_nan=False).encode())


def owned(program, owner, method):
    found = program.method(owner, method) if owner in program.classes else None
    if found is None or found[0] != owner:
        raise T.Unsupported(POLICY, 'projection method must be the actual Source declaration')
    return found[1]


def shape(owner, fn):
    body = fn.body
    if owner == SHAMAN:
        if len(body) != 3 or type(body[2]).__name__ != 'IfStmt' or len(body[2].branches) != 1 or body[2].else_body:
            return False
        condition, branch = body[2].branches[0]
        return (type(condition).__name__ == 'UnaryExpr' and condition.op == 'not' and
                F.symbol_path(condition.expr) == 'pooled' and len(branch) == 1 and
                type(branch[0]).__name__ == 'ExprStmt' and F.symbol_path(branch[0].expr.callee) == 'runes.push_back' and
                len(branch[0].expr.args) == 1 and type(branch[0].expr.args[0]).__name__ == 'LitExpr' and
                branch[0].expr.args[0].kind == 'str' and branch[0].expr.args[0].val == 'Tiger Rune')
    if owner == ECHO:
        if (len(body) != 7 or [type(body[i]).__name__ for i in (1, 2, 3, 5)] != ['VarStmt', 'VarStmt', 'IfStmt', 'IfStmt'] or
                [body[i].name for i in (1, 2)] != ['_b', '_aft'] or
                F.symbol_path(body[4].expr.callee) != 'ctx.rng.shuffleEngine' or F.symbol_path(body[6].expr.callee) != 'addSpeed'):
            return False
        return all(len(body[i].branches) == 1 and not body[i].else_body and
                   type(body[i].branches[0][0]).__name__ == 'BinExpr' and body[i].branches[0][0].op == 'and' and
                   F.symbol_path(body[i].branches[0][0].left) == 'ctx.rng.oracle_trace' and
                   F.symbol_path(body[i].branches[0][0].right) == 'ctx.rng._stacktrace' for i in (3, 5))
    return (len(body) == 10 and [type(body[i]).__name__ for i in (1, 2, 3, 4)] == ['VarStmt', 'VarStmt', 'ForStmt', 'ExprStmt'] and
            [body[i].name for i in (1, 2)] == ['_aff', '_aff_names'] and
            F.symbol_path(body[1].init.callee) == 'getAffectedItems' and
            F.symbol_path(body[4].expr.callee) == 'ctx.rng.trace_diag' and
            F.symbol_path(body[5].expr.callee) == 'drink' and F.symbol_path(body[6].expr.callee) == 'triggerPotion' and
            type(body[7]).__name__ == 'VarStmt' and body[7].name == 'affected' and
            F.symbol_path(body[9].expr.callee) == 'activate')


def validate(program, policy, contract):
    expected_keys = {owner + '::' + method for owner, method in ROWS}
    if (policy.get('enabled') is not True or policy.get('domain') != DOMAIN or
            set(policy.get('entries', {})) != expected_keys or
            digest(program.identities.get('sources')) != policy.get('source_universe_sha256')):
        raise T.Unsupported(POLICY, 'exact three callers and frozen Source universe required')
    evidence = policy.get('false_trace_evidence', {})
    raw = (F.ROOT / TRACE_CONTRACT).read_bytes()
    if evidence.get('path') != TRACE_CONTRACT or evidence.get('sha256') != F.sha(raw):
        raise T.Unsupported(POLICY, 'shared frozen disabled-trace evidence differs')
    egg.validate(program, json.loads(raw)[egg.POLICY])
    # No caller is granted a shop/Raw reflection route by this projection.
    if any(row.get('method', name) in ('getGatedDescriptor', 'getRelatedItems')
           for name, row in contract.get('entry_points', {}).items()):
        raise T.Unsupported(POLICY, 'cold getters cannot become admitted battle entries while private state is omitted')
    state = policy.get('shaman_private_state', {})
    rune = next(row for row in program.classes[SHAMAN].decl.vars if row.name == 'runes')
    pooled_owner, pooled = program.fields(SHAMAN)['pooled']
    if (state.get('field') != SHAMAN + '::runes' or digest(rune) != state.get('field_ast_sha256') or
            digest(program.classes[SHAMAN].decl) != state.get('class_ast_sha256') or
            pooled_owner != 'gd_core_items/Item.gd' or digest(pooled) != state.get('pooled_ast_sha256') or
            digest(owned(program, SHAMAN, 'getGatedDescriptor')) != state.get('cold_reader_ast_sha256')):
        raise T.Unsupported(POLICY, 'private runes/pooled/only-reader Source closure differs')
    if any(key.endswith('::getGatedDescriptor') for key in contract.get('calls', {})):
        raise T.Unsupported(POLICY, 'getGatedDescriptor remains an unsupported String/RNG getter')
    result = {}
    for (owner, method), (indices, shard) in ROWS.items():
        key = owner + '::' + method
        proof = policy['entries'][key]
        fn = owned(program, owner, method)
        selected = [fn.body[i] for i in indices] if len(fn.body) > max(indices) else []
        paths = ['$.body[' + str(i) + ']' for i in indices]
        cpp_path = 'native_sim_cpp/versions/1.1.10/gen/shards/' + shard
        marker = 'gd::GdVal Gd__' + owner.removesuffix('.gd').replace('/', '__') + '::fn_' + method + '('
        cpp = cpp_function(cpp_path, marker)
        if (not shape(owner, fn) or proof.get('effective_source_sha256') != F.sha(program.sources[owner].encode()) or
                proof.get('method_ast_sha256') != digest(fn) or proof.get('paths') != paths or
                proof.get('statement_ast_sha256') != [digest(stmt) for stmt in selected] or
                proof.get('cpp') != {'path': cpp_path, 'marker': marker,
                                    'file_sha256': F.sha((F.ROOT / cpp_path).read_bytes()), 'function_sha256': F.sha(cpp.encode())}):
            raise T.Unsupported(key, 'complete Source/selected statement/actual frozen CPP caller proof differs')
        if owner == PEST and 'if (gd::native_trace_diag_enabled(this->f_ctx)) {' not in cpp:
            raise T.Unsupported(key, 'actual Pestilence CPP no longer gates the complete diagnostic region')
        result[key] = {id(stmt): {'path': path, 'statement_ast_sha256': digest(stmt)} for stmt, path in zip(selected, paths)}
    return result


def skip_statement(lowerer, stmt, path):
    policy = lowerer.contract.get(POLICY, {})
    token = lowerer.owner, lowerer.current_method
    if policy.get('enabled') is not True or token not in ROWS or lowerer.leaf != lowerer.owner:
        return False
    session = lowerer.session
    cache = getattr(session, '_exact_preparation_projection_nodes', None)
    if cache is None:
        cache = validate(lowerer.program, policy, lowerer.contract)
        session._exact_preparation_projection_nodes = cache
    match = cache['::'.join(token)].get(id(stmt))
    if match is None:
        return False
    if path != match['path'] or digest(stmt) != match['statement_ast_sha256']:
        raise T.Unsupported(path, 'certified preparation node changed after authentication')
    if token[0] == SHAMAN:
        if 'runes' in lowerer.locals or 'pooled' in lowerer.locals or lowerer.fields.get('runes', (None,))[0] != SHAMAN:
            raise T.Unsupported(path, 'Shaman private state is shadowed')
    elif 'ctx' in lowerer.locals or lowerer.fields.get('ctx', (None,))[0] != 'gd_core/CoreItem.gd':
        raise T.Unsupported(path, 'diagnostic context is shadowed')
    audit = getattr(session, 'pruned_exact_preparation_nodes', None)
    if audit is None:
        audit = session.pruned_exact_preparation_nodes = {}
    audit[(lowerer.leaf, *token, path)] = dict(match, domain=DOMAIN, runtime_business_ast_retained=True)
    return True
