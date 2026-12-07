"""Whole DragonEgg name comparison projected to immutable descriptor identity.

No getName/String value escapes. Full descriptor keys and placeholder name
tokens remain distinct;the Item's descriptor cell,not its wire/script kind,
supplies the identity at the certified after_setup read point.
"""
import copy
import json

import frontend as F
import typed_pass as T

POLICY = 'source_identifier_projection'
OWNER, METHOD = 'gd_core_items/DragonEgg.gd', 'isNextToNest'
LITERAL = 'Dragon Nest'
DOMAIN = 'source_locked_dragon_nest_identifier_equality'
ATOMS = 'native_sim_cpp/static_v1/generator/source_identifier_atoms.inc'
DESCRIPTOR_REF = 'native_sim_cpp/static_v1/generator/descriptor_ref.hpp'
CATALOG = 'native_sim_cpp/static_v1/catalog/catalog.hpp'
LITERAL_CALL = 'ctx.item_book.getDescriptor'
GETTER_FILE = 'native_sim_cpp/static_v1/generator/host_methods.inc'
REGISTRY_FILE = 'native_sim_cpp/static_v1/kernel_api.cpp'
RUBY = 'gd_core_items/RubyEgg.gd'
PLACED = 'gd_core/CoreItem.gd::placed'
READY_METHODS = (
    'gd_core/CoreItem.gd::setup', 'gd_core/CoreItem.gd::_readyInit',
    'gd_core_items/Item.gd::_readyInit', OWNER + '::_readyInit', RUBY + '::_readyInit',
    OWNER + '::updateEgg', OWNER + '::canHatch', OWNER + '::isNextToNest',
)
READY_CPP_SEGMENTS = (
    ('native_sim_cpp/versions/1.1.10/engine_wrapper.cpp', 'static gd::GdVal build_single_item_obj('),
    ('native_sim_cpp/versions/1.1.10/engine_wrapper.cpp', 'static void build_side_items('),
    ('native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp', 'void Gd__gd_core__CoreItem::init_fields('),
    ('native_sim_cpp/versions/1.1.10/gen/shards/shard_06.cpp', 'gd::GdVal Gd__gd_core_items__RubyEgg::fn__readyInit('),
    ('native_sim_cpp/versions/1.1.10/gen/shards/shard_11.cpp', 'gd::GdVal Gd__gd_core_items__DragonEgg::fn__readyInit('),
    ('native_sim_cpp/static_v1/runtime/battle_state.hpp', 'struct ItemState {'),
    ('native_sim_cpp/static_v1/runtime/battle_state.hpp', 'bool reset(std::size_t actual_items)'),
    ('native_sim_cpp/static_v1/runtime/active_storage.hpp', 'template<class T> class OwnedActiveStorage {'),
    ('native_sim_cpp/static_v1/runtime/growing_list.hpp', 'template<class T> struct GrowingList {'),
    ('native_sim_cpp/static_v1/runtime/lifecycle.hpp', 'inline Result begin('),
    ('native_sim_cpp/static_v1/runtime/lifecycle.hpp', 'template<class Hooks> Result create_item('),
    ('native_sim_cpp/static_v1/runtime/lifecycle.hpp', 'template<class Hooks> Result place_item('),
    ('native_sim_cpp/static_v1/runtime/lifecycle.hpp', 'template<class Hooks> Result assemble('),
    ('native_sim_cpp/static_v1/runtime/core_runtime.hpp', 'battle::Result ready(battle::BattleState& state,EntityId id)'),
    (GETTER_FILE, 'void rule_base_ready(EntityId self)'),
    (GETTER_FILE, 'void rule_ready(EntityId self)'),
)
CPP_FILES = {
    'native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp',
    'native_sim_cpp/versions/1.1.10/gen/shards/shard_02.cpp',
    'native_sim_cpp/versions/1.1.10/gen/shards/shard_11.cpp',
    'native_sim_cpp/versions/1.1.10/engine_wrapper.cpp',
    'native_sim_cpp/versions/1.1.10/native_scalar_equal.hpp',
}


def digest(value):
    return F.sha(json.dumps(F.serialize(value), sort_keys=True, separators=(',', ':'), allow_nan=False).encode())


def comparison(node):
    return (type(node).__name__ == 'BinExpr' and node.op == '==' and
            type(node.left).__name__ == 'CallExpr' and type(node.left.callee).__name__ == 'AttrExpr' and
            F.symbol_path(node.left.callee.recv) == 'item' and node.left.callee.attr == 'getName' and not node.left.args and
            type(node.right).__name__ == 'LitExpr' and node.right.kind == 'str' and node.right.val == LITERAL)


def descriptor_getter_cpp():
    text = (F.ROOT / GETTER_FILE).read_text(encoding='utf8')
    marker = 'DescriptorRef rule_item_descriptor(EntityId self) const {'
    if text.count(marker) != 1:
        raise T.Unsupported(POLICY, 'descriptor cell getter is ambiguous')
    return marker + text.split(marker, 1)[1].split('\n}', 1)[0] + '\n}'


def registration_cpp():
    text = (F.ROOT / REGISTRY_FILE).read_text(encoding='utf8')
    marker = 'STATIC_API std::int32_t gd_sim_register_item('
    if text.count(marker) != 1:
        raise T.Unsupported(POLICY, 'cold immutable-registry entry is ambiguous')
    return marker + text.split(marker, 1)[1].split('\n}\n', 1)[0] + '\n}'


def cpp_function(path, marker):
    """Hash just a fixed function,not unrelated changes in a large Host file."""
    text = (F.ROOT / path).read_text(encoding='utf8')
    if text.count(marker) != 1:
        raise T.Unsupported(POLICY, 'ready proof C++ function is missing or ambiguous:' + marker)
    start = text.index(marker)
    begin = text.index('{', start)
    depth, state, escaped, index = 0, 'code', False, begin
    while index < len(text):
        char, following = text[index], text[index:index + 2]
        if state in ('string', 'char'):
            if escaped: escaped = False
            elif char == '\\': escaped = True
            elif char == ('"' if state == 'string' else "'"): state = 'code'
        elif state == 'line_comment':
            if char == '\n': state = 'code'
        elif state == 'block_comment':
            if following == '*/': state = 'code';index += 1
        elif following in ('//', '/*'):
            state = 'line_comment' if following == '//' else 'block_comment';index += 1
        elif char in ('"', "'"): state = 'string' if char == '"' else 'char'
        elif char == '{': depth += 1
        elif char == '}':
            depth -= 1
            if depth == 0: return text[start:index + 1]
        index += 1
    raise T.Unsupported(POLICY, 'ready proof C++ function is unterminated:' + marker)


def ready_proof_inputs(program, contract, leaf, ready, methods, resolve_entry, *, phase='fresh_ready'):
    """Optional Ruby-only proof view;never replace the executable method IR.

    Fresh CABI objects execute ready before addItem. Source placed is Boolfalse,
    not a missing numeric value. Later setData/placement can observe true and
    retain the original full isNextToNest body in generated runtime code.
    """
    unchanged = {'ready': ready, 'methods': methods, 'resolve_entry': resolve_entry, 'audit': None}
    policy = contract.get(POLICY, {})
    proof = policy.get('ruby_ready_placement', {})
    if leaf != RUBY or proof.get('enabled') is not True:
        return unchanged
    if phase != 'fresh_ready' or proof.get('domain') != 'sealed_fresh_cabi_ready_before_placement':
        raise T.Unsupported(POLICY, 'Ruby placement proof is limited to fresh CABI ready')
    validate(program, policy, contract)
    field = next(row for row in program.classes['gd_core/CoreItem.gd'].decl.vars if row.name == 'placed')
    if (proof.get('field') != PLACED or digest(field) != proof.get('field_ast_sha256') or
            type(field.init).__name__ != 'LitExpr' or field.init.kind != 'bool' or field.init.val is not False):
        raise T.Unsupported(POLICY, 'Source placed must retain its actual Boolfalse initializer')
    method_hashes = {key: digest(program.method(*key.split('::'))[1]) for key in READY_METHODS}
    if method_hashes != proof.get('method_ast_sha256'):
        raise T.Unsupported(POLICY, 'complete Ruby/Core/Dragon ready call closure differs')
    expected = [{'path': path, 'marker': marker, 'sha256': F.sha(cpp_function(path, marker).encode())}
                for path, marker in READY_CPP_SEGMENTS]
    if proof.get('cpp_segments') != expected:
        raise T.Unsupported(POLICY, 'Source/candidate fresh construction or ready-before-placement order differs')
    if not ready or ready.get('leaf') != RUBY or ready.get('owner') != RUBY or ready.get('name') != '_readyInit':
        raise T.Unsupported(POLICY, 'Ruby proof needs the actual leaf ready IR')
    # Clone only this leaf. Never deepcopy the Compiler's global order or
    # mutate Runtime IR/other leaves/callback dictionaries/entry resolution.
    copies = [copy.deepcopy(ir) for ir in methods if ir.get('leaf') == RUBY]
    changed = []
    for ir in copies:
        if ir.get('owner') != OWNER or ir.get('name') != METHOD:
            continue
        body = ir['body']
        if (len(body) != 2 or body[0]['op'] != 'if' or len(body[0]['branches']) != 1 or body[0]['else'] or
                body[0]['branches'][0][0].op != 'field' or body[0]['branches'][0][0].data != PLACED or
                body[0]['branches'][0][0].type != 'bool' or body[1]['op'] != 'return' or
                body[1]['value'].op != 'literal' or body[1]['value'].type != 'bool' or body[1]['value'].data is not False):
            raise T.Unsupported(POLICY, 'proof view requires exactly if placed plus its original Boolfalse tail')
        ir['body'] = body[1:]
        changed.append(ir['cpp_name'])
    if not changed:
        raise T.Unsupported(POLICY, 'actual DragonEgg query IR is absent from the Ruby leaf closure')
    cloned_ready = next((ir for ir in copies if ir['cpp_name'] == ready['cpp_name']), None)
    if cloned_ready is None:
        raise T.Unsupported(POLICY, 'Ruby ready is missing from its own proof method set')
    return {'ready': cloned_ready, 'methods': copies, 'resolve_entry': resolve_entry,
            'audit': {'leaf': RUBY, 'phase': phase, 'field': PLACED, 'source_value': 'Boolfalse',
                      'proof_only': True, 'runtime_ir_changed': False, 'cpp_names': changed,
                      'field_ast_sha256': proof['field_ast_sha256'], 'cpp_segments': expected}}


def validate(program, policy, contract):
    if policy.get('enabled') is not True or policy.get('domain') != DOMAIN or policy.get('literal') != LITERAL:
        raise T.Unsupported(POLICY, 'exact Source identifier equality domain required')
    if (program.identities.get('target_dll_sha256') != policy.get('reference_dll_sha256') or
            digest(program.identities.get('sources')) != policy.get('source_universe_sha256') or
            F.sha(F.RUNTIME.read_bytes()) != policy.get('runtime_raw_sha256')):
        raise T.Unsupported(POLICY, 'fixed Source/runtime/reference universe differs')
    fn = program.method(OWNER, METHOD)
    proof = policy.get('consumer', {})
    if (fn is None or fn[0] != OWNER or proof.get('owner') != OWNER or proof.get('method') != METHOD or
            F.sha(program.sources[OWNER].encode()) != proof.get('effective_source_sha256') or
            digest(fn[1]) != proof.get('method_ast_sha256')):
        raise T.Unsupported(POLICY, 'complete owned DragonEgg comparison consumer differs')
    nodes = [node for node, _, _ in F.walk(fn[1].body) if comparison(node)]
    if len(nodes) != 1 or digest(nodes[0]) != proof.get('comparison_ast_sha256'):
        raise T.Unsupported(POLICY, 'only the whole literal getName equality node is supported')
    declarations = {owner + '::getName': digest(method) for owner, info in program.classes.items()
                    for method in info.decl.funcs if method.name == 'getName'}
    if (set(declarations) != {'gd_core/CoreItem.gd::getName', 'gd_core/CoreItemData.gd::getName', 'gd_core/CoreCharacter.gd::getName'} or
            declarations != policy.get('get_name_declarations')):
        raise T.Unsupported(POLICY, 'Item getName override closure differs')
    refs = policy.get('cpp_refs', [])
    paths = {row['path']: row['sha256'] for row in refs}
    if (len(refs) != len(paths) or set(paths) != CPP_FILES | {ATOMS, DESCRIPTOR_REF, CATALOG} or
            any(F.sha((F.ROOT / path).read_bytes()) != sha for path, sha in paths.items()) or
            F.sha(descriptor_getter_cpp().encode()) != policy.get('descriptor_getter_cpp_sha256') or
            F.sha(registration_cpp().encode()) != policy.get('immutable_registry_cpp_sha256')):
        raise T.Unsupported(POLICY, 'Source getter/equality/descriptor-cell/constant mapping evidence differs')
    mapping = contract.get('literal_calls', {}).get(LITERAL_CALL, {})
    if (digest(mapping.get('keys')) != policy.get('literal_keys_sha256') or
            digest(mapping.get('literal_ids')) != policy.get('literal_ids_sha256') or
            mapping.get('literal_ids', {}).get(LITERAL) != 164):
        raise T.Unsupported(POLICY, 'placeholder literal-name identities differ')
    return {id(nodes[0]): digest(nodes[0])}


def lower(lowerer, node, path):
    policy = lowerer.contract.get(POLICY, {})
    if (policy.get('enabled') is not True or lowerer.owner != OWNER or lowerer.current_method != METHOD):
        return None
    session = getattr(lowerer, 'session', lowerer)
    cache = getattr(session, '_source_identifier_projection_nodes', None)
    if cache is None:
        cache = validate(lowerer.program, policy, lowerer.contract)
        session._source_identifier_projection_nodes = cache
    expected = cache.get(id(node))
    if expected is None:
        return None
    if digest(node) != expected or not comparison(node):
        raise T.Unsupported(path, 'certified whole name equality changed before lowering')
    receiver = lowerer.expr(node.left.callee.recv, path + '.item')
    if receiver.type != 'item' or receiver.op != 'local':
        raise T.Unsupported(path, 'name equality requires the certified loop-local Item/Null identity')
    binding = {'args': ['item'], 'result': 'bool', 'cpp': 'h.rule_source_identifier_dragon_nest({arg0})',
               'phase': 'after_setup', 'ready_effect': 'readonly_no_dispatch', 'emits_signals': []}
    lowerer.require_phase(binding, path)
    if hasattr(session, 'host_calls'):
        session.host_calls.add('projection::source_identifier_dragon_nest')
    return T.Value('bool', 'call', [receiver], {'key': 'projection::source_identifier_dragon_nest', 'receiver': False,
                    'binding': binding, 'operand_order_proof': 'loop_local_and_inert_String_literal'})
