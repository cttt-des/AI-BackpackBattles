"""One sealed-CABI AcornAce cold-state/empty-deferred projection.

The four Book calls keep their original order and ordinary descriptor lowering.
No descriptor container or general Context.defer operation is introduced.
"""
import dataclasses
import json

import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function

POLICY = 'acorn_ace_projection'
DOMAIN = 'exact_acorn_ace_cold_state_and_empty_placement_defer'
OWNER = 'gd_core_items/Exclusive/AcornAce.gd'
COLD_FIELDS = ('collarDescriptors', 'affectedDescriptors', 'acornCollarDescriptor')
COLD_READERS = ('canAffect_global', 'onItemRolled')
READY_NAMES = ('Acorn Collar', 'Magic Collar', 'Holy Collar', 'Vampiric Collar')
REFS = ('native_sim_cpp/versions/1.1.10/engine_wrapper.cpp',
        'native_sim_cpp/versions/1.1.10/gd_rt.cpp',
        'native_sim_cpp/versions/1.1.10/gd_rt.hpp',
        'native_sim_cpp/versions/1.1.10/gen/shards/shard_14.cpp',
        'native_sim_cpp/versions/1.1.10/gen/shards/shard_07.cpp',
        'native_sim_cpp/static_v1/kernel_api.cpp',
        'native_sim_cpp/static_v1/runtime/input_view.hpp',
        'native_sim_cpp/static_v1/runtime/observation.hpp',
        'native_sim_cpp/static_v1/runtime/core_frame.inc')


def digest(value):
    return F.sha(json.dumps(F.serialize(value), sort_keys=True, separators=(',', ':'), allow_nan=False).encode())


def owned(program, owner, name):
    result = program.method(owner, name)
    if result is None or result[0] != owner:
        raise T.Unsupported(POLICY, 'exact Source-owned method required:' + name)
    return result[1]


def shapes(program):
    for name in COLD_FIELDS:
        field = next(row for row in program.classes[OWNER].decl.vars if row.name == name)
        if field.type_ann is not None or field.init is not None or field.is_const:
            raise T.Unsupported(POLICY, 'omitted Acorn state must keep its SourceNull declaration')
    ready = owned(program, OWNER, '_readyInit')
    body = ready.body
    if ready.params or len(body) != 7:
        raise T.Unsupported(POLICY, 'complete seven-node Acorn ready required')
    first = body[0]
    if (type(first).__name__ != 'ExprStmt' or type(first.expr).__name__ != 'SuperCallExpr' or
            first.expr.method != '_readyInit' or first.expr.args or
            any(type(body[i]).__name__ != 'AssignStmt' or body[i].op != '=' for i in range(1, 7)) or
            [F.symbol_path(body[i].target) for i in range(1, 6)] !=
            ['collarDescriptors', 'acornCollarDescriptor', 'critwoodStaffDescriptor', 'staminaReduction', 'affectedDescriptors']):
        raise T.Unsupported(POLICY, 'actual ready assignments/super changed')
    array = body[1].val
    if type(array).__name__ != 'ArrayExpr' or len(array.elems) != 4:
        raise T.Unsupported(POLICY, 'four original Book expressions required')
    for call, name in zip(array.elems, READY_NAMES):
        if (type(call).__name__ != 'CallExpr' or F.symbol_path(call.callee) != 'ctx.item_book.getDescriptor' or
                len(call.args) != 1 or type(call.args[0]).__name__ != 'LitExpr' or
                call.args[0].kind != 'str' or call.args[0].val != name):
            raise T.Unsupported(POLICY, 'original ordered Book calls changed')
    deferred = owned(program, OWNER, 'onAddToInventory_deferred')
    if deferred.params or len(deferred.body) != 1 or type(deferred.body[0]).__name__ != 'PassStmt':
        raise T.Unsupported(POLICY, 'placement deferred target must be actual Pass')
    added = owned(program, OWNER, 'onAddToInventory')
    call = added.body[0].expr if len(added.body) == 1 and type(added.body[0]).__name__ == 'ExprStmt' else None
    if (added.params or type(call).__name__ != 'CallExpr' or F.symbol_path(call.callee) != 'ctx.defer' or
            len(call.args) != 3 or F.symbol_path(call.args[0]) != 'self' or
            type(call.args[1]).__name__ != 'LitExpr' or call.args[1].kind != 'str' or
            call.args[1].val != 'onAddToInventory_deferred' or
            type(call.args[2]).__name__ != 'ArrayExpr' or call.args[2].elems):
        raise T.Unsupported(POLICY, 'exact empty-argument self placement queue node required')
    # hasDeferred has no call site in the entire actual effective Source set.
    if sum(text.count('hasDeferred') for text in program.sources.values()) != 1:
        raise T.Unsupported(POLICY, 'deferred queue has a new observable presence reader')
    return ready, added


def make_policy(program, contract):
    ready, added = shapes(program)
    context = 'gd_core/CoreContext.gd'
    dependencies = {OWNER: ('_readyInit', 'onAddToInventory', 'onAddToInventory_deferred', *COLD_READERS),
                    context: ('defer', 'hasDeferred', 'flushDeferred'),
                    'gd_core/CoreItem.gd': ('canAffect_color',),
                    'gd_core/CoreItemBook.gd': ('getDescriptor', 'register')}
    return {'enabled': True, 'domain': DOMAIN, 'kind': 1, 'owner': OWNER,
            'recipe_sha256': program.identities.get('recipe_sha256'),
            'reference_dll_sha256': program.identities.get('target_dll_sha256'),
            'parser_effective_sha256': program.identities.get('parser_effective_sha256'),
            'runtime_raw_sha256': F.sha(F.RUNTIME.read_bytes()),
            'source_universe_sha256': digest(program.identities.get('sources')),
            'class_ast_sha256': digest(program.classes[OWNER].decl),
            'methods': {owner + '::' + name: digest(owned(program, owner, name))
                        for owner, names in dependencies.items() for name in names},
            'ready_projected_paths': ['$.body[' + str(i) + ']' for i in (1, 2, 5, 6)],
            'retained_ordered_book_calls': [digest(call) for call in ready.body[1].val.elems],
            'placement_queue_node_sha256': digest(added.body[0]),
            'book_binding': contract.get('literal_calls', {}).get('ctx.item_book.getDescriptor'),
            'book_cpp_sha256': F.sha(cpp_function('native_sim_cpp/static_v1/generator/host_methods.inc',
                    'template<std::uint16_t Kind,std::uint16_t LiteralToken> DescriptorRef rule_book_descriptor() const {').encode()),
            'refs': [{'path': path, 'sha256': F.sha((F.ROOT / path).read_bytes())} for path in REFS],
            'proof': 'Only AcornAce battle entries are admitted. Its omitted unannotated fields are SourceNull and only read by cold canAffect_global/onItemRolled;four Book expressions and the subsequent Critwood lookup retain their order. CoreItem.canAffect_color never dispatches global. The one removed placement queue call targets actual Pass,with no Source hasDeferred caller or public queue/field reflection. flushDeferred may batch/drain real callbacks;inserting/removing this empty callback neither enqueues work nor changes their order,batches,RNG,signals or observation. No generic defer support or shop behavior is granted.'}


def validate(program, contract):
    if contract.get(POLICY) != make_policy(program, contract):
        raise T.Unsupported(POLICY, 'complete Acorn Source/CABI/Runtime projection proof differs')
    forbidden = set(COLD_READERS) | {'onItemInstantiated', 'getData', 'setData', 'onRemoveFromInventory',
                                    'hasDeferred', '_deferred', *COLD_FIELDS}
    for section in ('entry_points', 'entries', 'helper_signatures'):
        if any(name in forbidden or row.get('method', name) in forbidden for name, row in contract.get(section, {}).items()):
            raise T.Unsupported(POLICY, 'cold Acorn/queue observer cannot become a public entry')
    for section in ('calls', 'attributes', 'fields'):
        for key, rows in contract.get(section, {}).items():
            prefix, _, name = key.rpartition('::')
            if ((prefix in (OWNER, 'item') and name in forbidden) or
                    prefix in ('context', 'gd_core/CoreContext.gd') and name in ('hasDeferred', '_deferred')):
                raise T.Unsupported(POLICY, 'cold Acorn/queue reflection binding is outside this projection')
    runtime = json.loads(F.RUNTIME.read_bytes())
    if list(runtime['items'].values())[1]['script'].removeprefix('res://') != OWNER:
        raise T.Unsupported(POLICY, 'registered kind1 is not AcornAce')
    return shapes(program)


def lower_statements(lowerer, body, path):
    token = lowerer.owner, lowerer.current_method
    if (lowerer.contract.get(POLICY, {}).get('enabled') is not True or
            token not in ((OWNER, '_readyInit'), (OWNER, 'onAddToInventory')) or lowerer.leaf != OWNER):
        return None
    session = lowerer.session
    cache = getattr(session, '_acorn_ace_projection_nodes', None)
    if cache is None:
        cache = session._acorn_ace_projection_nodes = validate(lowerer.program, lowerer.contract)
    fn = cache[0 if token[1] == '_readyInit' else 1]
    if path != '$.body' or len(body) != len(fn.body) or any(a is not b for a, b in zip(body, fn.body)):
        return None
    if ('ctx' in lowerer.locals or lowerer.fields.get('ctx', (None,))[0] != 'gd_core/CoreItem.gd' or
            any(name in lowerer.locals or lowerer.fields.get(name, (None,))[0] != OWNER for name in COLD_FIELDS)):
        raise T.Unsupported(path, 'Acorn projected context/private fields are shadowed')
    audit = getattr(session, 'acorn_ace_projection_audit', None)
    if audit is None:
        audit = session.acorn_ace_projection_audit = {}
    audit[token[1]] = {'domain': DOMAIN, 'method_ast_sha256': digest(fn),
                      'ordered_book_calls_retained': token[1] == '_readyInit', 'native_passed': False}
    if token[1] == 'onAddToInventory':
        return []
    # Call ordinary lowering for retained expressions. New ExprStmt wrappers do
    # not mutate the authenticated Source AST or retain a container alias.
    rewritten = [body[0], *(dataclasses.replace(body[0], expr=call) for call in body[1].val.elems), body[3], body[4]]
    return T.Lowerer.statements(lowerer, rewritten, path)
