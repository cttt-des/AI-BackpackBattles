"""Conservative structured lowering from frozen GD AST to typed rule IR/C++.

The Host contract is explicit input. Unknown types/calls/containers stop that
method;there is no runtime dynamic-value or reflective fallback. This first pass
does not certify complete item/lifecycle closure or supply a combat runtime.
"""
from __future__ import annotations
import argparse
import copy
import dataclasses
import hashlib
import itertools
import json
import math
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F

NUMERIC = {"i64", "f64", "bool"}
EVOLVING_NUMERIC = 'int_float'


def numeric_fields_enabled(contract):
    return contract.get('numeric_evolution', {}).get('enabled') is True


def numeric_types(contract):
    return NUMERIC | ({EVOLVING_NUMERIC} if numeric_fields_enabled(contract) else set())


def numeric_result(left, right):
    if EVOLVING_NUMERIC in (left, right):
        if 'bool' in (left, right):
            raise Unsupported('numeric', 'two-tag numeric operations do not admit Bool operands')
        return 'f64' if 'f64' in (left, right) else EVOLVING_NUMERIC
    return 'i64' if left == right == 'i64' else 'f64'


def wrap_numeric(value, path):
    if value.type == EVOLVING_NUMERIC:
        return value
    if value.type not in ('i64', 'f64'):
        raise Unsupported(path, 'two-tag numeric slot admits Int/Float only;not Bool/Null')
    return Value(EVOLVING_NUMERIC, 'number_wrap', [value])


def join_numeric_bindings(contract, options, types, path):
    """Visit saved operands only after ALL source arguments have evaluated.

    No join of differing effects, dispatch dependencies, result types, Null
    selectors, or CPP bodies. This helper is also the leaf Compiler seam.
    """
    policy = contract.get('numeric_evolution', {})
    if (not numeric_fields_enabled(contract) or policy.get('same_cpp_host_joins') is not True or
            EVOLVING_NUMERIC not in types):
        return None
    if None in types or 'null' in types:
        raise Unsupported(path, 'numeric Host join cannot infer a Null/optional argument domain')
    options = options if isinstance(options, list) else [options]
    positions = [i for i, typ in enumerate(types) if typ == EVOLVING_NUMERIC]
    joined = []
    for choices in itertools.product(('i64', 'f64'), repeat=len(positions)):
        actual = list(types)
        for position, typ in zip(positions, choices):
            actual[position] = typ
        matches = [row for row in options if row.get('args') == actual]
        if len(matches) != 1:
            raise Unsupported(path, 'numeric Host join needs complete unique Int/Float overload coverage')
        joined.append(matches[0])
    common = {key: value for key, value in joined[0].items() if key != 'args'}
    if any({key: value for key, value in row.items() if key != 'args'} != common for row in joined[1:]):
        raise Unsupported(path, 'numeric Host join requires identical CPP/result/effect/dispatch contracts')
    cpp = common['cpp']
    for position in positions:
        cpp = cpp.replace('{arg' + str(position) + '}', '__numeric_join_arg_' + str(position))
    for position in reversed(positions):
        cpp = ('numeric_value::visit({arg' + str(position) + '}, [&](auto __numeric_join_arg_' + str(position) +
               ') {{ return ' + cpp + '; }})')
    return dict(common, args=list(types), cpp=cpp, numeric_join=positions)


def numeric_field_policy(program, contract, owner_scope=None):
    """Authenticate explicit Source fields; NOT a reachable-write/lifecycle proof.

    Full methods containing each syntactic self-write are bound. Actual methods
    still lower every RHS, so an unknown/non-numeric writer cannot be silently
    ignored by candidate inference. Foreign reflective writers remain blocked
    by normal admission, not modelled as a second mutation transport here.
    """
    if not numeric_fields_enabled(contract):
        return {}
    policy = contract['numeric_evolution']
    if policy.get('domain') != 'source_unannotated_int_float_fields':
        raise Unsupported('numeric_evolution', 'missing narrow two-tag field domain')
    result = {}
    owners = set(program.classes) if owner_scope is None else set(owner_scope)
    for key, proof in policy.get('fields', {}).items():
        owner, name = key.rsplit('::', 1)
        if owner not in owners:
            continue
        if owner not in program.classes:
            raise Unsupported(key, 'numeric field owner missing')
        declarations = [v for v in program.classes[owner].decl.vars if v.name == name]
        if len(declarations) != 1:
            raise Unsupported(key, 'numeric field declaration missing/ambiguous')
        decl = declarations[0]
        initial = decl.init
        null_until_ready = proof.get('initialization') == 'source_null_until_ready'
        if proof.get('initialization') not in (None, 'source_null_until_ready'):
            raise Unsupported(key, 'unknown numeric field initialization contract')
        if (decl.is_const or decl.type_ann or (initial is not None if null_until_ready else
                type(initial).__name__ != 'LitExpr' or initial.kind not in ('int', 'float'))):
            raise Unsupported(key, 'numeric field needs an unannotated explicit Int/Float initial value')
        digest = lambda value: F.sha(json.dumps(F.serialize(value), sort_keys=True, separators=(',', ':')).encode())
        if (F.sha(program.sources[owner].encode()) != proof.get('effective_source_sha256') or
                digest(decl) != proof.get('field_ast_sha256')):
            raise Unsupported(key, 'numeric field Source/declaration identity differs')
        writers = {}
        for candidate, info in program.classes.items():
            fields = program.fields(candidate)
            if name not in fields or fields[name][0] != owner:
                continue
            for fn in info.decl.funcs:
                matches = []
                for node, _, _ in F.walk(fn.body):
                    if type(node).__name__ != 'AssignStmt':
                        continue
                    target = node.target
                    target_name = target.name if type(target).__name__ == 'IdentExpr' else (
                        target.attr if type(target).__name__ == 'AttrExpr' and F.symbol_path(target.recv) == 'self' else None)
                    # A local/parameter shadow is not a write of the field.
                    shadows = {p.name for p in fn.params} | {n.name for n, _, _ in F.walk(fn.body) if type(n).__name__ == 'VarStmt'}
                    if target_name == name and not (type(target).__name__ == 'IdentExpr' and name in shadows):
                        matches.append(digest(node))
                if matches:
                    writers[candidate + '::' + fn.name] = {'method_ast_sha256': digest(fn), 'writes': matches}
        if writers != proof.get('writers'):
            raise Unsupported(key, 'numeric field writer set/AST differs')
        if null_until_ready:
            # This is still a two-tag slot,not a Null-bearing Value. Layout
            # leaves initial_value=None and prove_ready must discharge the
            # ordinary initialized_before_read obligation for EVERY leaf.
            # Pin the actual unconditional Int cast in the declaring ready;
            # a policy cannot invent an Int0 initializer or a Float first tag.
            ready = program.method(owner, '_readyInit')
            first = proof.get('ready_assignment', {})
            assignments = [] if ready is None or ready[0] != owner else [
                node for node in ready[1].body if type(node).__name__ == 'AssignStmt' and
                node.op == '=' and type(node.target).__name__ == 'IdentExpr' and node.target.name == name]
            matching = [node for node in assignments if digest(node) == first.get('write_ast_sha256')]
            if (set(first) != {'method', 'write_ast_sha256', 'result'} or first.get('method') != '_readyInit' or
                    first.get('result') != 'i64' or len(matching) != 1 or
                    type(matching[0].val).__name__ != 'CallExpr' or
                    type(matching[0].val.callee).__name__ != 'IdentExpr' or
                    matching[0].val.callee.name != 'int' or len(matching[0].val.args) != 1):
                raise Unsupported(key, 'Source-Null numeric field needs its bound unconditional ready Int assignment')
        result[key] = proof
    return result


def numeric_local_policy(program, contract, owner, method):
    """Explicit Source-local join only; no inferred/general branch phi."""
    if not numeric_fields_enabled(contract) or method is None:
        return {}
    result = {}
    digest = lambda node: F.sha(json.dumps(F.serialize(node), sort_keys=True, separators=(',', ':')).encode())
    prefix = owner + '::' + method + '::'
    for key, proof in contract['numeric_evolution'].get('locals', {}).items():
        if not key.startswith(prefix):
            continue
        name = key[len(prefix):]
        target = program.method(owner, method)
        if target is None or target[0] != owner or not name or '::' in name:
            raise Unsupported(key, 'numeric local needs its exact lexical Source method')
        fn = target[1]
        declarations = [n for n, _, _ in F.walk(fn.body) if type(n).__name__ == 'VarStmt' and n.name == name]
        if (len(declarations) != 1 or declarations[0].type_ann or declarations[0].init is None or
                name in {param.name for param in fn.params} or proof.get('initial_type') not in ('i64', 'f64')):
            raise Unsupported(key, 'numeric local needs one unannotated initialized declaration and a fixed initial tag')
        writers = [digest(n) for n, _, _ in F.walk(fn.body) if type(n).__name__ == 'AssignStmt' and
                   type(n.target).__name__ == 'IdentExpr' and n.target.name == name]
        if (F.sha(program.sources[owner].encode()) != proof.get('effective_source_sha256') or
                digest(fn) != proof.get('method_ast_sha256') or
                digest(declarations[0]) != proof.get('declaration_ast_sha256') or writers != proof.get('writers')):
            raise Unsupported(key, 'numeric local Source/declaration/writer identity differs')
        result[name] = proof
    return result
ARRAY_FAMILIES = {'item_array': 'item', 'i64_array': 'i64'}
BASE_DICT_FAMILIES = {'item_dict': ('item', 'item'), 'float_dict': ('i64', 'f64')}
SOURCE_ITEM_DICT_FAMILIES = {'item_index_dict': ('item', 'i64'), 'item_bool_dict': ('item', 'bool')}
DICT_FAMILIES = {**BASE_DICT_FAMILIES, **SOURCE_ITEM_DICT_FAMILIES}
DICT_FACTORIES = {'item_dict': 'rule_item_dict_empty', 'float_dict': 'rule_float_dict_empty',
                  'item_index_dict': 'rule_item_index_dict_empty', 'item_bool_dict': 'rule_item_bool_dict_empty'}
DESCRIPTOR_COLLECTION_TYPES = frozenset(('descriptor_array', 'descriptor_set'))


def descriptor_collection_fields(program, contract, owner_scope=None):
    import descriptor_collection_policy
    return descriptor_collection_policy.field_policy(program, contract, owner_scope)


def dicts_enabled(contract):
    return contract.get('typed_dicts', {}).get('enabled') is True


def dict_family_enabled(contract, family):
    if family in SOURCE_ITEM_DICT_FAMILIES:
        return contract.get('source_item_dict_policy', {}).get('enabled') is True
    return family in BASE_DICT_FAMILIES and dicts_enabled(contract)


def dict_field_policy(program, contract, owner_scope=None):
    """Only explicitly source-bound fields get an ordered Dict family.

    Source method identities include indexed writers, not just rebinding the
    Ref. Normal method/ready/callback closure must still lower their contents.
    """
    import source_item_dict_policy
    additions = source_item_dict_policy.field_policy(program, contract, owner_scope)
    if not dicts_enabled(contract):
        return additions
    policy = contract['typed_dicts']
    if policy.get('domain') != 'source_item_item_and_i64_f64':
        raise Unsupported('typed_dicts', 'missing sealed dictionary family domain')
    owners = set(program.classes) if owner_scope is None else set(owner_scope)
    result = {}
    digest = lambda node: F.sha(json.dumps(F.serialize(node), sort_keys=True, separators=(',', ':')).encode())
    for key, proof in policy.get('fields', {}).items():
        owner, name = key.rsplit('::', 1)
        if owner not in owners:
            continue
        declarations = [v for v in program.classes[owner].decl.vars if v.name == name]
        if (len(declarations) != 1 or declarations[0].is_const or declarations[0].type_ann != 'Dictionary' or
                declarations[0].init is not None or proof.get('family') not in BASE_DICT_FAMILIES):
            raise Unsupported(key, 'Dict field needs its exact annotated fresh-empty declaration/family')
        if (F.sha(program.sources[owner].encode()) != proof.get('effective_source_sha256') or
                digest(declarations[0]) != proof.get('field_ast_sha256')):
            raise Unsupported(key, 'Dict field Source/declaration identity differs')
        writers = {}
        for candidate, info in program.classes.items():
            fields = program.fields(candidate)
            if name not in fields or fields[name][0] != owner:
                continue
            for fn in info.decl.funcs:
                matches = []
                shadows = {p.name for p in fn.params} | {n.name for n, _, _ in F.walk(fn.body) if type(n).__name__ == 'VarStmt'}
                for node, _, _ in F.walk(fn.body):
                    if type(node).__name__ != 'AssignStmt':
                        continue
                    target = node.target.recv if type(node.target).__name__ == 'IndexExpr' else node.target
                    target_name = target.name if type(target).__name__ == 'IdentExpr' else (
                        target.attr if type(target).__name__ == 'AttrExpr' and F.symbol_path(target.recv) == 'self' else None)
                    if target_name == name and not (type(target).__name__ == 'IdentExpr' and name in shadows):
                        matches.append(digest(node))
                if matches:
                    writers[candidate + '::' + fn.name] = {'method_ast_sha256': digest(fn), 'writes': matches}
        if writers != proof.get('writers'):
            raise Unsupported(key, 'Dict field writer set/AST differs')
        result[key] = proof
    return {**result, **additions}


def bound_value_arguments(lowerer, options, args, path):
    """Only a unique explicit family expectation can type an empty {}."""
    options = options if isinstance(options, list) else [options]
    values = []
    for i, arg in enumerate(args):
        if type(arg).__name__ == 'DictExpr' and dicts_enabled(lowerer.contract):
            expected = {row['args'][i] for row in options if len(row['args']) == len(args)}
            if len(expected) != 1 or not expected <= DICT_FAMILIES.keys():
                raise Unsupported(path, 'empty Dict argument needs one explicit family expectation')
            values.append(lowerer.dict_value(arg, next(iter(expected)), f'{path}.args[{i}]'))
        else:
            values.append(None if type(arg).__name__ == 'LitExpr' and arg.kind == 'null' else
                          lowerer.expr(arg, f'{path}.args[{i}]'))
    return values


def dict_calls(family):
    key, value = DICT_FAMILIES[family]
    readonly = {'phase': 'after_setup', 'emits_signals': [], 'ready_effect': 'readonly_no_dispatch'}
    def call(args, result, cpp, read=True):
        return dict(readonly if read else {'phase': 'after_setup', 'emits_signals': []}, args=args, result=result, cpp=cpp)
    if family in SOURCE_ITEM_DICT_FAMILIES:
        # Actual Source reads values only through Origin key membership. Do
        # not invent fixed I64/Bool results for missing/Null dictionary reads.
        return {'clear': call([], 'void', 'h.rule_dict_clear({recv})', False)} if family == 'item_bool_dict' else {}
    array = 'item_array' if key == 'item' else 'i64_array'
    return {
        'get': [call([key], value, 'h.rule_dict_lookup({recv}, {arg0})'),
                call([key, value], value, 'h.rule_dict_get_or({recv}, {arg0}, {arg1})')],
        'has': call([key], 'bool', 'h.rule_dict_contains({recv}, {arg0})'),
        'size': call([], 'i64', 'h.rule_dict_size({recv})'),
        'empty': call([], 'bool', 'h.rule_dict_empty({recv})'),
        'keys': call([], array, 'h.rule_dict_keys({recv})'),
        'erase': call([key], 'bool', 'h.rule_dict_erase({recv}, {arg0})', False),
        'clear': call([], 'void', 'h.rule_dict_clear({recv})', False)}


def validate_dict_context(program, contract):
    proof = contract.get('typed_dicts', {}).get('context', {})
    owner, name = 'gd_core/CoreContext.gd', 'cube_advanced'
    declarations = [v for v in program.classes[owner].decl.vars if v.name == name] if owner in program.classes else []
    if (not dicts_enabled(contract) or len(declarations) != 1 or proof.get('source_field') != owner + '::' + name):
        raise Unsupported('context::cube_advanced', 'shared Dict needs its exact Source context field')
    decl = declarations[0]
    if (type(decl.init).__name__ != 'DictExpr' or decl.init.pairs or
            F.sha(program.sources[owner].encode()) != proof.get('effective_source_sha256') or
            F.sha(json.dumps(F.serialize(decl), sort_keys=True, separators=(',', ':')).encode()) != proof.get('field_ast_sha256')):
        raise Unsupported('context::cube_advanced', 'shared Dict context Source/declaration identity differs')
# Exact frozen Array builtin,authenticated by the existing typed_arrays_source
# gate (gd_rt.cpp:882-889). Numeric Array.pop_front can return Null and has no
# fixed I64 result;it is deliberately absent rather than retagged as zero.
ARRAY_BUILTIN_CALLS = {
    'item_array::pop_front': {'args': [], 'result': 'item',
        'cpp': 'h.rule_item_array_pop_front({recv})', 'phase': 'after_setup',
        'emits_signals': []},
}
I64_CHOICE_ERASE = {'args': ['i64_choice'], 'result': 'void',
    'cpp': 'h.rule_int_array_erase_choice({recv}, {arg0})',
    'phase': 'after_setup', 'emits_signals': []}
ITEM_ARRAY_MORE_CALLS = {
    'item_view::duplicate': [
        {'args': [], 'result': 'item_array', 'cpp': 'h.rule_item_view_duplicate_more({recv})', 'phase': 'after_setup', 'emits_signals': []},
        {'args': ['bool'], 'result': 'item_array', 'cpp': 'h.rule_item_view_duplicate_more({recv}, {arg0})', 'phase': 'after_setup', 'emits_signals': []}],
    'item_array::duplicate': [
        {'args': ['bool'], 'result': 'item_array', 'cpp': 'h.rule_item_array_duplicate_more({recv}, {arg0})', 'phase': 'after_setup', 'emits_signals': []}],
    'item_array::append_array': [
        {'args': ['item_array'], 'result': 'void', 'cpp': 'h.rule_item_array_append_more({recv}, {arg0})', 'phase': 'after_setup', 'emits_signals': []},
        {'args': ['item_view'], 'result': 'void', 'cpp': 'h.rule_item_array_append_view_more({recv}, {arg0})', 'phase': 'after_setup', 'emits_signals': []},
        {'args': ['null'], 'result': 'void', 'cpp': 'h.rule_item_array_append_null_more({recv})', 'phase': 'after_setup', 'emits_signals': []}],
    'item_array::shuffle': [
        {'args': [], 'result': 'void', 'cpp': 'h.rule_item_array_math_shuffle_more({recv})', 'phase': 'after_setup', 'emits_signals': []}],
    'core_rng::shuffleEngine': [
        {'args': ['item_array'], 'result': 'void', 'cpp': 'h.rule_core_shuffle_engine_item_more({recv}, {arg0})', 'phase': 'after_setup', 'emits_signals': []}],
}
UNUSED_FORMAL_NULL = 'unused_formal_null'


def arrays_enabled(contract):
    return contract.get('typed_arrays', {}).get('enabled') is True


def i64_choice_enabled(contract):
    return arrays_enabled(contract) and contract.get('nullable_i64_choice', {}).get('enabled') is True


def validate_i64_choice_contract(contract):
    policy = contract.get('nullable_i64_choice', {})
    if not policy:
        return
    if (not i64_choice_enabled(contract) or
            policy.get('scope') != 'int_array_pick_i64_equality_erase_only'):
        raise Unsupported('nullable_i64_choice', 'choice needs its exact narrow typed-Array scope')
    header = policy.get('header', {})
    if (header.get('path') != 'native_sim_cpp/static_v1/generator/nullable_i64.hpp' or
            F.sha((F.ROOT / header['path']).read_bytes()) != header.get('sha256')):
        raise Unsupported('nullable_i64_choice', 'choice header identity differs')
    recipe = json.loads((F.RECIPE / 'recipe.json').read_bytes())
    if (policy.get('reference_dll_sha256') != recipe['target_dll_sha256'] or
            policy.get('parser_effective_sha256') != recipe['generator']['after_sha256']):
        raise Unsupported('nullable_i64_choice', 'choice needs the frozen DLL/emitter identity')
    refs = {row['path']: row['sha256'] for row in policy.get('frozen_cpp', [])}
    required = {'native_sim_cpp/versions/1.1.10/gd_rt.hpp',
                'native_sim_cpp/versions/1.1.10/gd_rt.cpp',
                'native_sim_cpp/versions/1.1.10/gen/shards/shard_03.cpp',
                'native_sim_cpp/versions/1.1.10/gen/shards/shard_07.cpp'}
    if set(refs) != required or any(F.sha((F.ROOT / name).read_bytes()) != expected for name, expected in refs.items()):
        raise Unsupported('nullable_i64_choice', 'choice pick/coercion/equality/erase source identity differs')


SOURCE_ITEM_CLASSES = {
    'ChessPiece': 'gd_core_items/Exclusive/Chess/ChessPiece.gd',
    'Card': 'gd_core_items/Card.gd',
    'DragonEgg': 'gd_core_items/DragonEgg.gd',
    'Dagger': 'gd_core_items/Dagger.gd',
    'Goobert': 'gd_core_items/Goobert.gd',
}


def source_item_class_data(program):
    """Generate registered-kind masks;independently verify frozen CPP parents.

    This scans only registry/Source inheritance/metadata,never rule bodies.
    The immutable Program is shared by all methods in one compiler session.
    """
    cached = getattr(program, '_source_item_class_data', None)
    if cached is not None:
        return cached
    raw = F.RUNTIME.read_bytes(); runtime = json.loads(raw)
    if len(runtime['items']) != 519:
        raise Unsupported('source_item_classes', 'registered kind inventory changed')
    parents, scripts, cpp_hashes = {}, {}, {}
    pattern = re.compile(r'^const gd::GdClassMeta (META_\w+) = \{[^,\n]+, "[^"]*", "([^"]+)", (?:&(META_\w+)|(nullptr)),', re.M)
    for filename in sorted((F.NATIVE / 'versions/1.1.10/gen/shards').glob('shard_*.cpp')):
        contents = filename.read_bytes()
        cpp_hashes[filename.relative_to(F.ROOT).as_posix()] = F.sha(contents)
        for found in pattern.finditer(contents.decode('utf-8')):
            meta, script, parent, _ = found.groups()
            if meta in parents:
                raise Unsupported('source_item_classes', 'duplicate CPP metadata')
            parents[meta], scripts[meta] = parent, script.removeprefix('res://')
    by_script = {}
    for meta, script in scripts.items():
        if script in by_script:
            raise Unsupported('source_item_classes', 'ambiguous CPP script metadata:' + script)
        by_script[script] = meta
    resolved_path = F.NATIVE / 'versions/1.1.10/native_resolved_dispatch.hpp'
    resolved = resolved_path.read_bytes()
    native_masks = {name: int(mask) for name, mask in re.findall(
        r'^\s*\{&(META_\w+),&native_property_rows\[\d+\],&native_secondary_rows\[\d+\],(\d+)ULL,',
        resolved.decode('utf-8'), re.M)}
    cpp_hashes[resolved_path.relative_to(F.ROOT).as_posix()] = F.sha(resolved)
    fast_bits = {'ChessPiece': 3, 'Card': 4, 'Dagger': 5, 'Goobert': 6}
    masks, rows = [], []
    for kind, (name, item) in enumerate(runtime['items'].items()):
        leaf = item['script'].removeprefix('res://')
        source_lineage = program.lineage(leaf)
        meta = by_script.get(leaf)
        if meta is None:
            raise Unsupported('source_item_classes', 'missing registered CPP script metadata:' + leaf)
        own_meta = meta
        cpp_lineage, seen = [], set()
        while meta is not None:
            if meta not in parents or meta in seen:
                raise Unsupported('source_item_classes', 'missing/cyclic CPP metadata:' + leaf)
            seen.add(meta); cpp_lineage.append(scripts[meta]); meta = parents[meta]
        if source_lineage != cpp_lineage:
            raise Unsupported('source_item_classes', 'Source/CPP lineage differs:' + leaf)
        mask = sum(1 << bit for bit, source in enumerate(SOURCE_ITEM_CLASSES.values()) if source in source_lineage)
        if own_meta not in native_masks or any(
                bool(native_masks[own_meta] & (1 << native_bit)) !=
                (SOURCE_ITEM_CLASSES[symbol] in source_lineage)
                for symbol, native_bit in fast_bits.items()):
            raise Unsupported('source_item_classes', 'CPP fast class mask differs:' + leaf)
        masks.append(mask); rows.append({'kind': kind, 'name': name, 'script': leaf, 'mask': mask})
    result = {'masks': masks, 'rows': rows, 'runtime_sha256': F.sha(raw),
              'mask_sha256': F.sha(bytes(masks)), 'cpp_sha256': cpp_hashes}
    program._source_item_class_data = result
    return result


def source_item_classes_header(program):
    data = source_item_class_data(program)
    lines = ['#pragma once', '#include <cstddef>', '#include <cstdint>',
             '// Generated from authenticated runtime registration + Source lineage.',
             '// Every registered lineage is checked against frozen CPP metadata.',
             'namespace static_v1::source_item_classes {',
             'enum class Class : std::uint8_t { ' + ', '.join(SOURCE_ITEM_CLASSES) + ' };',
             'inline constexpr std::uint8_t kMasks[] = {']
    for begin in range(0, len(data['masks']), 16):
        lines.append('    ' + ', '.join(str(value) for value in data['masks'][begin:begin + 16]) + ',')
    lines += ['};', 'static_assert(sizeof(kMasks)==519);',
              'constexpr bool matches(std::uint16_t kind,Class which) noexcept {',
              '    return (kMasks[kind] & (std::uint8_t{1} << static_cast<unsigned>(which))) != 0;',
              '}', '} // namespace static_v1::source_item_classes', '']
    return '\n'.join(lines)


def validate_source_item_classes_contract(contract):
    policy = contract.get('source_item_classes', {})
    if not policy:
        return
    if policy.get('enabled') is not True or policy.get('scope') != 'registered_item_is_five_source_classes':
        raise Unsupported('source_item_classes', 'class predicate requires its exact opt-in scope')
    if policy.get('classes') != SOURCE_ITEM_CLASSES:
        raise Unsupported('source_item_classes', 'unknown or changed Source class set')
    header = policy.get('header', {})
    if (header.get('path') != 'native_sim_cpp/static_v1/generator/source_item_classes.hpp' or
            F.sha((F.ROOT / header['path']).read_bytes()) != header.get('sha256') or
            F.sha(F.RUNTIME.read_bytes()) != policy.get('runtime_sha256')):
        raise Unsupported('source_item_classes', 'class table/runtime identity differs')
    recipe = json.loads((F.RECIPE / 'recipe.json').read_bytes())
    if (policy.get('reference_dll_sha256') != recipe['target_dll_sha256'] or
            policy.get('parser_effective_sha256') != recipe['generator']['after_sha256']):
        raise Unsupported('source_item_classes', 'class predicate DLL/emitter identity differs')
    refs = policy.get('cpp_sha256', {})
    required = {path.relative_to(F.ROOT).as_posix() for path in (F.NATIVE / 'versions/1.1.10/gen/shards').glob('shard_*.cpp')}
    required |= {'native_sim_cpp/versions/1.1.10/gd_rt.hpp', 'native_sim_cpp/versions/1.1.10/gd_rt.cpp',
                 'native_sim_cpp/versions/1.1.10/native_inline_dispatch.hpp',
                 'native_sim_cpp/versions/1.1.10/native_resolved_dispatch.hpp'}
    if set(refs) != required or any(F.sha((F.ROOT / name).read_bytes()) != expected for name, expected in refs.items()):
        raise Unsupported('source_item_classes', 'class metadata/is implementation identity differs')


def item_array_more_enabled(contract):
    return arrays_enabled(contract) and contract.get('item_array_more', {}).get('enabled') is True


def validate_item_array_more_contract(contract):
    policy = contract.get('item_array_more', {})
    if not policy:
        return
    if (not item_array_more_enabled(contract) or policy.get('scope') != 'flat_item_copy_append_math_shuffle' or
            policy.get('execution_domain') != 'fresh_public_cabi_rng_trace_off' or
            policy.get('source_method') != 'gd_core/CoreRng.gd::shuffleEngine'):
        raise Unsupported('item_array_more', 'Array family needs its exact Source/trace-off domain')
    recipe = json.loads((F.RECIPE / 'recipe.json').read_bytes())
    if (policy.get('reference_dll_sha256') != recipe['target_dll_sha256'] or
            policy.get('parser_effective_sha256') != recipe['generator']['after_sha256']):
        raise Unsupported('item_array_more', 'Array family DLL/emitter identity differs')
    refs = {row['path']: row['sha256'] for row in policy.get('frozen_cpp', [])}
    required = {'native_sim_cpp/versions/1.1.10/gd_rt.hpp', 'native_sim_cpp/versions/1.1.10/gd_rt.cpp',
                'native_sim_cpp/versions/1.1.10/engine_wrapper.cpp',
                'native_sim_cpp/versions/1.1.10/gen/shards/shard_03.cpp',
                'native_sim_cpp/versions/1.1.10/gen/shards/shard_07.cpp'}
    if set(refs) != required or any(F.sha((F.ROOT / name).read_bytes()) != expected for name, expected in refs.items()):
        raise Unsupported('item_array_more', 'Array/RNG/default/public-CABI Source identity differs')
    fragment = policy.get('member_fragment', {})
    if (fragment.get('path') != 'native_sim_cpp/static_v1/generator/item_array_more_atoms.inc' or
            F.sha((F.ROOT / fragment['path']).read_bytes()) != fragment.get('sha256')):
        raise Unsupported('item_array_more', 'Array family Runtime fragment identity differs')


def cell_literals_enabled(contract):
    return contract.get('readonly_cell_literals', {}).get('enabled') is True


def origin_guards_enabled(contract):
    return contract.get('origin_item_guards', {}).get('enabled') is True


def validate_cell_literal_binding(contract, path):
    scope = contract.get('readonly_cell_literals', {})
    if (scope.get('coordinates') != 'finite_exact_numeric_literals' or
            scope.get('storage') != 'const_readonly_value_only' or
            scope.get('table_index') != 'i64_source_array_get_idx' or
            scope.get('iteration') != 'literal_table_size_int_range' or
            contract.get('views', {}).get('cell_view', {}).get('cpp') != 'static_v1::CellView' or
            contract.get('views', {}).get('cell_table', {}).get('cpp') != 'static_v1::CellTableView'):
        raise Unsupported(path, 'cell literals need exact readonly literal/table/index/iteration scope')


ANNOTATIONS = {"int": "i64", "float": "f64", "bool": "bool", "void": "void",
               "CoreItem": "item", "CoreCharacter": "character", "CoreEvent": "event", "CoreDamageResult": "damage_result",
               "CoreDamageSource": "damage_source", "CoreItemData": "descriptor", "CoreTimer": "timer"}
IDENTITIES = {"event": "no_event", "damage_result": "no_damage", "damage_source": "no_damage",
              "item": "no_entity", "character": "no_entity", "descriptor": "no_descriptor",
              "timer": "rule_timers::no_timer"}
IDENTITIES['thor_effect_source']='thor_sources::null'
IDENTITY_TRUTH_CPP = {typ: ('(!{arg0}.is_null())' if typ == 'descriptor' else '({arg0} != ' + sentinel + ')')
                      for typ, sentinel in IDENTITIES.items()}


def validate_identity_truth_binding(typ, binding, path):
    if (typ not in IDENTITIES or binding.get('source_kind') != 'object_or_null' or
            binding.get('null_cpp') != IDENTITIES[typ] or binding.get('cpp') != IDENTITY_TRUTH_CPP[typ] or
            binding.get('ready_effect') != 'readonly_no_dispatch'):
        raise Unsupported(path, 'identity truth must preserve its typed Null sentinel and ID0:' + typ)


def validate_view_index_binding(typ, view, path):
    binding = view.get('indexed', {})
    if (typ != 'item_view' or view.get('element') != 'item' or
            view.get('immutable_elements') is not True or
            binding.get('cpp') != 'h.rule_item_view_index({recv}, {arg0})' or
            binding.get('result') != 'item' or set(binding.get('key_types', [])) != NUMERIC or
            binding.get('null_cpp') != 'no_entity' or binding.get('semantics') != 'source_array_get_idx' or
            binding.get('ready_effect') != 'readonly_no_dispatch'):
        raise Unsupported(path, 'index needs explicit immutable ItemView/typed Null/numeric-key contract')


HOOKS = {"canAffect": (["item"], "bool"), "canApplyEffect": (["item"], "bool"),
    **{name: ([], "void") for name in ("_readyInit", "onPrepare", "onPreCombatStart", "onCombatStart", "onPostCombatStart", "doCooldownEffect", "combatEnd")}}


class Unsupported(ValueError):
    def __init__(self, path, reason):
        self.path, self.reason = path, reason
        super().__init__(path + ":" + reason)


@dataclasses.dataclass
class Value:
    type: str
    op: str
    children: list = dataclasses.field(default_factory=list)
    data: object = None


def evaluation_indices(value):
    # Frozen emit_call wraps nonempty AttrCall arguments in _ca[] before
    # evaluating its receiver (gd_to_cpp.py:1304-1308). This matters when an
    # argument replaces the field/alias subsequently used as receiver.
    if value.op == 'call' and value.data.get('args_before_receiver'):
        return list(range(1, len(value.children))) + [0]
    return list(range(len(value.children)))


def identifier(name):
    return re.sub(r"[^A-Za-z_0-9]", "_", name)


def cpp_name(owner, method):
    suffix = hashlib.sha256(owner.encode("utf8")).hexdigest()[:10]
    return "rule_" + identifier(Path(owner.split("::")[0]).stem) + "_" + suffix + "__" + identifier(method)


class Lowerer:
    def __init__(self, program, owner, contract=None, *, phase="after_setup"):
        self.program, self.owner, self.contract = program, owner, contract or {}
        self.phase = phase
        self.fields = program.fields(owner)
        self.locals, self.used_fields = {}, {}
        self.param_reads = []
        self.discard_returns = False
        self.nullable_locals = {}
        self.allow_null_returns = False
        self.local_cpp_names, self.local_annotations = {}, {}
        self.local_ir_names = set()
        self.numeric_phase_serial, self.control_depth = 0, 0
        self.array_local_hints = {}
        self.origin_guards = set()
        self.numeric_policy_owners = set()
        self.numeric_local_proofs = None
        self.numeric_local_proof_method = None
        self.dict_policy_owners = set()
        self.dict_context_checked = False

    def local_scope(self):
        return dict(self.locals), dict(self.local_cpp_names), dict(self.local_annotations), set(self.origin_guards)

    def restore_scope(self, scope):
        self.locals, self.local_cpp_names, self.local_annotations = (dict(part) for part in scope[:3])
        self.origin_guards = set(scope[3])

    def origin_key(self, value):
        if value.type == 'origin' and value.op == 'local':
            return ('origin_local', value.data)
        if (value.type == 'origin' and value.op == 'call' and value.data['key'] in ('event::getOrigin', 'event::origin') and
                len(value.children) == 1 and value.children[0].type == 'event' and value.children[0].op == 'local'):
            return ('event_origin', value.children[0].data)
        return None

    def origin_true_guards(self, value):
        if value.op == 'call' and value.data.get('origin_positive_guard'):
            return {tuple(value.data['origin_positive_guard'])}
        if value.op == 'binary' and value.data == 'and':
            first, second = value.children
            effects = self.mutation_effects(second)
            earlier = set() if effects['unknown'] or effects['fields'] or effects['properties'] else self.origin_true_guards(first)
            return earlier | self.origin_true_guards(second)
        return set() # No facts from or/not/false branches or general Bool aliases.

    def require_origin_item_class(self, name, path):
        policy = self.contract.get('origin_item_guards', {})
        source = policy.get('class_source')
        if (not origin_guards_enabled(self.contract) or name != 'Item' or source != 'gd_core_items/Item.gd' or
                source not in self.program.classes or self.program.classes[source].decl.name != 'Item' or
                self.program.by_name.get('Item') != source or name in self.locals or name in self.fields):
            raise Unsupported(path, 'Origin is requires its exact frozen Item class identity without shadowing')
        # The frozen CPP class proof authenticates which of the two source
        # Item classes is meant;by_name consistency alone is not that proof.
        pending, seen = [self.owner], set()
        while pending:
            owner = pending.pop()
            if owner in seen: continue
            seen.add(owner); info = self.program.classes[owner]
            if (any(row.name == name for row in info.decl.inner_classes) or
                    any(row.name == name for row in info.decl.enums)):
                raise Unsupported(path, 'Origin Item class is shadowed by a visible inner class/enum')
            pending.extend(key for key in (info.base, info.outer) if key is not None)

    def require_source_item_class(self, name, path):
        policy = self.contract.get('source_item_classes', {})
        source = SOURCE_ITEM_CLASSES.get(name)
        leaf = getattr(self, 'leaf', self.owner)
        if (policy.get('enabled') is not True or source is None or not self.program.identities or name in self.locals or
                name in self.fields or name in self.program.fields(leaf) or
                source not in self.program.classes or self.program.classes[source].decl.name != name or
                self.program.by_name.get(name) != source or
                self.program.by_tree[self.program.classes[self.owner].source.split('/')[0]].get(name) != source):
            raise Unsupported(path, 'Item is needs the exact Source class without lexical/leaf shadowing')
        method = getattr(self, 'current_method', None)
        if method:
            selected = self.program.method(self.owner, method)
            if selected and any((type(node).__name__ == 'VarStmt' and node.name == name) or
                                (type(node).__name__ == 'ForStmt' and node.var == name)
                                for node, _, _ in F.walk(selected[1])):
                raise Unsupported(path, 'Item is class is shadowed by a function local')
        pending, seen = [self.owner, leaf], set()
        while pending:
            owner = pending.pop()
            if owner in seen: continue
            seen.add(owner); info = self.program.classes[owner]
            if (any(row.name == name for row in info.decl.vars) or
                    any(row.name == name for row in info.decl.inner_classes) or
                    any(row.name == name or (row.name is None and any(member == name for member, _ in row.members))
                        for row in info.decl.enums)):
                raise Unsupported(path, 'Item is class is shadowed by a visible field/const/inner/enum')
            pending.extend(key for key in (info.base, info.outer) if key is not None)
        data = source_item_class_data(self.program)
        declaration = F.sha(json.dumps(F.serialize(self.program.classes[source].decl), sort_keys=True, separators=(',', ':')).encode())
        if (data['mask_sha256'] != policy.get('mask_sha256') or
                declaration != policy.get('class_ast_sha256', {}).get(name) or
                self.program.identities['sources'][source]['effective_sha256'] != policy.get('class_source_sha256', {}).get(name) or
                (F.ROOT / policy['header']['path']).read_text(encoding='utf-8') != source_item_classes_header(self.program)):
            raise Unsupported(path, 'Item is generated table/Source class proof differs')

    def require_item_array_shuffle_source(self, path):
        policy = self.contract.get('item_array_more', {})
        source = 'gd_core/CoreRng.gd'
        target = self.program.method(source, 'shuffleEngine') if source in self.program.classes else None
        if not item_array_more_enabled(self.contract) or not self.program.identities or target is None or target[0] != source:
            raise Unsupported(path, 'shuffleEngine needs its exact authenticated Source method')
        ast = F.sha(json.dumps(F.serialize(target[1]), sort_keys=True, separators=(',', ':')).encode())
        if (F.sha(self.program.sources[source].encode()) != policy.get('effective_source_sha256') or
                ast != policy.get('method_ast_sha256')):
            raise Unsupported(path, 'shuffleEngine Source/AST identity differs')

    def event_used_param(self, recv, args, path):
        policy = self.contract.get('event_used_param', {})
        if (len(args) != 2 or type(args[0]).__name__ != 'LitExpr' or args[0].kind != 'str' or
                args[0].val != 'used' or type(args[1]).__name__ != 'LitExpr' or args[1].kind != 'bool' or
                args[1].val is not False):
            raise Unsupported(path, 'event used query needs exactly the pure literals ("used",false)')
        source, method = 'gd_core/CoreEvent.gd', 'getParam'
        target = self.program.method(source, method) if source in self.program.classes else None
        if (policy.get('enabled') is not True or policy.get('source') != source or policy.get('method') != method or
                policy.get('cpp') != 'h.rule_event_used_param({recv})' or target is None or target[0] != source or
                F.sha(self.program.sources[source].encode()) != policy.get('effective_source_sha256') or
                F.sha(json.dumps(F.serialize(target[1]), sort_keys=True, separators=(',', ':')).encode()) != policy.get('method_ast_sha256')):
            raise Unsupported(path, 'event used query needs its exact Source/CPP literal policy')
        # Both removed operands are literal values with no FP/side effect.
        # Host rejects Null Event rather than inventing a successful Bool.
        return Value('bool', 'call', [recv], {'key': 'event::getParam_used_false', 'receiver': True,
            'binding': {'cpp': policy['cpp'], 'result': 'bool', 'args': [], 'phase': 'after_setup',
                        'ready_effect': 'readonly_no_dispatch', 'emits_signals': []},
            'source_literal_arguments': ['used', False]})

    def require_source_while(self, stmt, path):
        import card_chain_policy
        card=card_chain_policy.authorize_while(self,stmt,path)
        if card is not None:return card
        import tesla_source_policy
        tesla=tesla_source_policy.authorize_while(self,stmt,path)
        if tesla is not None:return tesla
        import ukulele_loop_policy
        exact=ukulele_loop_policy.authorize_while(self,stmt,path)
        if exact is not None:return exact
        policy = self.contract.get('source_while_loops', {})
        method = getattr(self, 'current_method', None)
        key = self.owner + '::' + str(method)
        proof = policy.get('loops', {}).get(key)
        if policy.get('enabled') is not True or not proof:
            raise Unsupported(path, 'statement not admitted:WhileStmt (needs exact Source loop opt-in)')
        target = self.program.method(self.owner, method)
        if target is None or target[0] != self.owner or policy.get('domain') != 'source_bound_scalar_while':
            raise Unsupported(path, 'WhileStmt needs its exact lexical Source owner/method')
        digest = lambda node: F.sha(json.dumps(F.serialize(node), sort_keys=True, separators=(',', ':')).encode())
        loops = [node for node, _, _ in F.walk(target[1].body) if type(node).__name__ == 'WhileStmt']
        if (len(loops) != 1 or F.sha(self.program.sources[self.owner].encode()) != proof.get('effective_source_sha256') or
                digest(target[1]) != proof.get('method_ast_sha256') or digest(stmt) != proof.get('loop_ast_sha256') or
                digest(loops[0]) != proof.get('loop_ast_sha256')):
            raise Unsupported(path, 'WhileStmt Source/method/loop identity differs')
        if any(type(node).__name__ in ('BreakStmt', 'ContinueStmt') for node, _, _ in F.walk(stmt.body)):
            raise Unsupported(path, 'break/continue are outside the admitted scalar WhileStmt shape')
        return proof

    def expr(self, node, path):
        value = self._expr(node, path)
        if self.origin_guards:
            effects = self.mutation_effects(value)
            if effects['unknown'] or effects['fields'] or effects['properties']:
                self.origin_guards.clear()
        return value

    def phase_local(self, source_name, value, path):
        if (self.contract.get('local_numeric_phases', {}).get('enabled') is not True or
                self.control_depth or {self.locals[source_name], value.type} != {'i64', 'f64'} or
                source_name in self.local_annotations):
            raise Unsupported(path, 'numeric local phase change requires opt-in straight-line unannotated Int/Float')
        while True:
            self.numeric_phase_serial += 1
            name = '__numeric_phase_' + str(self.numeric_phase_serial) + '_' + source_name
            if name not in self.local_ir_names and name not in self.locals:
                break
        self.local_ir_names.add(name)
        self.local_cpp_names[source_name], self.locals[source_name] = name, value.type
        return {'op': 'let', 'name': name, 'value': value, 'source_local': source_name, 'numeric_phase_change': True}

    def truth_value(self, value, path):
        if value.type == EVOLVING_NUMERIC and numeric_fields_enabled(self.contract):
            return Value('bool', 'cast', [value])
        if value.type in NUMERIC:
            return value if value.type == 'bool' else Value('bool', 'cast', [value])
        binding = self.contract.get('identity_truth', {}).get(value.type)
        if value.type not in IDENTITIES or not binding:
            raise Unsupported(path, 'truth requires explicit object-or-null identity contract:' + value.type)
        validate_identity_truth_binding(value.type, binding, path)
        self.require_phase(binding, path)
        return Value('bool', 'call', [value], {'key': value.type + '::identity_truth',
                      'receiver': False, 'binding': binding})

    def truth_expr(self, node, path):
        # This exception exists ONLY in a statically known truth context. It
        # introduces Bool false, never numeric Null=0 or a general Null value.
        if type(node).__name__ == 'LitExpr' and node.kind == 'null':
            return Value('bool', 'literal', data=False)
        return self.truth_value(self.expr(node, path), path)

    def call_mutations(self, value):
        binding = value.data['binding']
        safe = (binding.get('ready_effect') == 'readonly_no_dispatch' or
                'registers_callback' in binding or 'timer_operation' in binding or
                binding.get('lvalue_effects') == 'none')
        return {'fields': set(), 'properties': set(), 'unknown': not safe}

    def mutation_effects(self, value):
        result = {'fields': set(), 'properties': set(), 'unknown': False}
        if value.op == 'dict_write':
            result['unknown'] = True # May change aliased map content, not merely a scalar field.
        for child in value.children:
            effect = self.mutation_effects(child)
            result['fields'].update(effect['fields'])
            result['properties'].update(effect['properties'])
            result['unknown'] |= effect['unknown']
        if value.op == 'call':
            effect = self.call_mutations(value)
            result['fields'].update(effect['fields'])
            result['properties'].update(effect['properties'])
            result['unknown'] |= effect['unknown']
        return result

    def property_assignment(self, target, value_node, operator, path):
        receiver = self.expr(target.recv, path + '.receiver')
        key = receiver.type + '::' + target.attr
        binding = self.contract.get('attributes', {}).get(key)
        write = binding.get('write') if binding else None
        if not binding or binding.get('readonly') is not False or not write:
            raise Unsupported(path, 'property requires an explicit mutable source-field contract:' + key)
        if write.get('same_source_bool_literal') is True and (operator != '=' or
                type(value_node).__name__ != 'LitExpr' or value_node.kind != 'bool'):
            raise Unsupported(path, 'unannotated Bool setter only accepts its Source literal Bool assignment')
        self.require_phase(binding, path)
        if (binding['type'] not in NUMERIC or write.get('coerce') != binding['type'] or
                write.get('emits_signals') != []):
            raise Unsupported(path, 'property setter needs exact scalar coercion/no-dispatch contract:' + key)
        value = self.expr(value_node, path + '.value')
        if value.type not in NUMERIC:
            raise Unsupported(path, 'property scalar setter requires a closed numeric source tag')
        op = None if operator == '=' else operator[:-1]
        if op is not None and op not in ('+', '-', '*', '/', '%'):
            raise Unsupported(path, 'property compound operator not admitted')
        effects = self.mutation_effects(value)
        direct = type(target.recv).__name__ == 'IdentExpr' and (
            target.recv.name in self.locals or target.recv.name in self.fields)
        # The frozen emitter does not capture an Ident receiver. If an RHS can
        # rebind that source field, its set_prop argument order is unspecified.
        # Local handles cannot be rebound by another GD function's local slots.
        if direct and receiver.op == 'field' and (effects['unknown'] or receiver.data in effects['fields']):
            raise Unsupported(path, 'unsequenced property receiver field may be rebound by RHS')
        # get_prop(old) and RHS are function operands without a source-defined
        # order. Read the old scalar early only when these operations commute.
        if op is not None and (effects['unknown'] or key in effects['properties']):
            raise Unsupported(path, 'unsequenced compound property old value may be changed by RHS')
        return {'op': 'property_assign', 'receiver': receiver, 'value': value,
                'property': key, 'type': binding['type'], 'binding': binding, 'operator': op,
                'receiver_capture': 'commuting_ident' if direct else 'source_explicit_temp'}

    def index_operand_pure(self, value):
        # Mutation summaries intentionally call timer/registration safe for
        # other purposes. Those effects do NOT commute as index operands.
        if value.op == 'call' and (value.data.get('callee_cpp') or
                value.data['binding'].get('ready_effect') != 'readonly_no_dispatch'):
            return False
        return all(self.index_operand_pure(child) for child in value.children)

    @staticmethod
    def index_literal(value):
        return value.op == 'literal' or (value.op == 'unary' and value.data in ('-', '+') and
            len(value.children) == 1 and Lowerer.index_literal(value.children[0]))

    def discarded_effects(self, node, path):
        """Evaluate an unused source value without inventing a dynamic value.

        Only literal container construction is erased; all its element/key/value
        expressions retain source order. Scalar arithmetic/calls are lowered as
        whole expressions, even when their final result is ignored.
        """
        kind = type(node).__name__
        if kind == 'LitExpr' and node.kind in ('str', 'null'):
            return []
        if kind == 'ArrayExpr':
            return [value for i, child in enumerate(node.elems)
                    for value in self.discarded_effects(child, f'{path}.elems[{i}]')]
        if kind == 'DictExpr':
            return [value for i, pair in enumerate(node.pairs) for j, child in enumerate(pair)
                    for value in self.discarded_effects(child, f'{path}.pairs[{i}][{j}]')]
        return [self.expr(node, path)]

    def require_phase(self, binding, path):
        # init_fields runs before setup installs descriptor/owner/side/RNG.
        # A later typed Host view must never leak catalog values into that phase.
        required = binding.get("phase") or binding.get("initialized_phase")
        if self.phase == "init_fields" and required in ("after_setup", "setup"):
            raise Unsupported(path, "after-setup binding in pre-setup initializer")

    def literal_binding(self, binding, args, path, key, recv=None):
        extended = 'tail_overloads' in binding
        if (not args or type(args[0]).__name__ != 'LitExpr' or args[0].kind != 'str' or
                (not extended and len(args) != 1)):
            raise Unsupported(path, 'typed literal call requires one static string key:' + key)
        keys = binding.get('keys')
        if keys is None:
            keys = self.contract.get(binding.get('key_domain', ''), {})
        literal = args[0].val
        if literal not in keys:
            raise Unsupported(path, 'unknown typed literal key:' + key + ':' + literal)
        self.require_phase(binding, path)
        values = []
        bound = dict(binding)
        if extended:
            if recv is None:
                raise Unsupported(path, 'literal typed tails require a certified method receiver')
            if binding.get('tail_evaluation') != 'source_arguments_before_receiver':
                raise Unsupported(path, 'literal tail needs an explicit source argument/receiver evaluation contract')
            if binding.get('requires_mutable_param_layout') and not self.contract.get('mutable_param_layout_authenticated', False):
                raise Unsupported(path, 'literal writer requires authenticated mutable ParamGroup layout')
            old_fp_context = getattr(self, 'source_fp_context', False)
            if hasattr(self, 'source_fp_context'):
                self.source_fp_context = True
            try:
                values = [None if type(arg).__name__ == 'LitExpr' and arg.kind == 'null' else
                          self.expr(arg, f'{path}.tail[{i}]') for i, arg in enumerate(args[1:])]
            finally:
                if hasattr(self, 'source_fp_context'):
                    self.source_fp_context = old_fp_context
            options = binding['tail_overloads']
            matches = [row for row in options if len(row['args']) == len(values) and all(
                (wanted in IDENTITIES or wanted == 'null') if value is None else wanted == value.type
                for wanted, value in zip(row['args'], values))]
            if len(matches) != 1:
                raise Unsupported(path, 'literal tail needs one exact fixed typed overload:' + key)
            selected = matches[0]
            bound.update(selected)
            self.require_phase(bound, path)
            for i, (value, wanted) in enumerate(zip(values, selected['args'])):
                if value is not None:
                    continue
                if wanted == 'null':
                    if (selected.get('null_tail', {}).get(str(i)) != 'float_zero_after_nonnull_receiver' or
                            '{arg' + str(i) + '}' in bound['cpp']):
                        raise Unsupported(path, 'literal numeric Null needs its explicit callee Float-zero selector')
                    values[i] = Value('null', 'null_selector')
                else:
                    values[i] = Value(wanted, 'constant', data=IDENTITIES[wanted])
        # The key is compile-time only. Tail values retain source tags;Float
        # annotations belong to the nonnull callee,not the caller's ANF.
        bound['cpp'] = bound['cpp'].replace('{key}', str(keys[literal]))
        literal_id = None
        if '{literal_id}' in bound['cpp']:
            literal_id = binding.get('literal_ids', {}).get(literal)
            if type(literal_id) is not int or not 0 <= literal_id < 65535:
                raise Unsupported(path, 'missing/invalid cold literal identity token:' + key + ':' + literal)
            bound['cpp'] = bound['cpp'].replace('{literal_id}', str(literal_id))
        return Value(bound['result'], 'call', ([recv] if recv is not None else []) + values,
                     {'key': key, 'receiver': recv is not None, 'binding': bound,
                      'args_before_receiver': extended and recv is not None,
                      'preserve_tail_arguments': extended,
                      'literal_key': literal, 'literal_value': keys[literal], 'literal_id': literal_id})

    def require_literal_receiver(self, binding, name, path):
        # A dotted spelling is not a global intrinsic: a parameter/local or a
        # derived field can shadow CoreItem.ctx. Only the actual source field
        # certified by this binding denotes the installed Context/ItemBook.
        root = name.split('.', 1)[0]
        proof = binding.get('receiver_field')
        declared = self.fields.get(root)
        if (root in self.locals or not proof or declared is None or
                declared[0] + '::' + declared[1].name != proof):
            raise Unsupported(path, 'static literal receiver is shadowed or lacks source-field proof:' + name)

    def enum(self, name):
        parts = name.split(".")
        owners = self.program.lineage(self.owner)
        if len(parts) == 3:
            key = self.program.by_tree[self.owner.split("/")[0]].get(parts[0]) or self.program.by_name.get(parts[0])
            owners = self.program.lineage(key) if key else []
            parts = parts[1:]
        if len(parts) != 2:
            return None
        for owner in owners:
            for enum in self.program.classes[owner].decl.enums:
                if enum.name == parts[0]:
                    for member, value in enum.members:
                        if member == parts[1]:
                            return Value("i64", "literal", data=value)
        return None

    def type_count_snapshot_index(self, node, receiver, path):
        """Only RainbowOrb's certified local/fixed CoreConst.Type reads.

        This is a projection of countTypes' initialized enum keys, not a
        Dictionary or a new general view/index/nullable-numeric mechanism.
        """
        policy = self.contract.get('type_count_snapshot', {})
        owner, method = 'gd_core_items/Exclusive/RainbowOrb.gd', 'onCombatStart'
        source, enum_name = 'gd_core/CoreConst.gd', 'Type'
        digest = lambda value: F.sha(json.dumps(F.serialize(value), sort_keys=True, separators=(',', ':')).encode())
        key = owner + '::' + method
        proof = policy.get('methods', {}).get(key)
        fn = self.program.method(owner, method) if owner in self.program.classes else None
        enum_proof = policy.get('enum', {})
        enum_info = self.program.classes.get(source)
        source_enum = next((row for row in enum_info.decl.enums if row.name == enum_name), None) if enum_info else None
        if (policy.get('enabled') is not True or policy.get('domain') != 'source_locked_local_type_count_enum_reads' or
                set(policy.get('methods', {})) != {key} or self.owner != owner or
                getattr(self, 'current_method', None) != method or fn is None or fn[0] != owner or not proof or
                F.sha(self.program.sources[owner].encode()) != proof.get('effective_source_sha256') or
                digest(fn[1]) != proof.get('method_ast_sha256') or
                enum_proof.get('source') != source or enum_proof.get('name') != enum_name or source_enum is None or
                F.sha(self.program.sources[source].encode()) != enum_proof.get('effective_source_sha256') or
                digest(source_enum) != enum_proof.get('enum_ast_sha256') or
                [value for _, value in source_enum.members] != list(range(30))):
            raise Unsupported(path, 'type count snapshot requires its exact Source consumer/method/enum policy')
        indexed = [part for part, _, _ in F.walk(fn[1].body) if type(part).__name__ == 'IndexExpr' and
                   F.symbol_path(part.recv) == 'typesDict']
        if (proof.get('index_ast_sha256') != [digest(part) for part in indexed] or
                not any(part is node for part in indexed) or receiver.op != 'local' or
                type(node.recv).__name__ != 'IdentExpr' or node.recv.name != 'typesDict'):
            raise Unsupported(path, 'type count snapshot index is not the certified Source local node')
        spelling = F.symbol_path(node.key)
        if not re.fullmatch(r'CoreConst\.Type\.[A-Za-z_][A-Za-z_0-9]*', spelling):
            raise Unsupported(path, 'type count snapshot key must be a literal Source CoreConst.Type member')
        leaf = getattr(self, 'leaf', self.owner)
        resolved = self.program.by_tree[self.owner.split('/')[0]].get('CoreConst') or self.program.by_name.get('CoreConst')
        if resolved != source or 'CoreConst' in self.locals or 'CoreConst' in self.fields or 'CoreConst' in self.program.fields(leaf):
            raise Unsupported(path, 'type count snapshot requires an unshadowed Source CoreConst enum')
        pending, seen = [self.owner, leaf], set()
        while pending:
            current = pending.pop()
            if current in seen:
                continue
            seen.add(current)
            info = self.program.classes[current]
            if (any(row.name == 'CoreConst' for row in info.decl.inner_classes) or
                    any(row.name == 'CoreConst' or (row.name is None and any(name == 'CoreConst' for name, _ in row.members))
                        for row in info.decl.enums)):
                raise Unsupported(path, 'type count snapshot CoreConst class is lexically shadowed')
            pending.extend(parent for parent in (info.base, info.outer) if parent is not None)
        value = self.enum(spelling)
        if (value is None or value.type != 'i64' or value.op != 'literal' or type(value.data) is not int or
                not 0 <= value.data < 30 or value.data != dict(source_enum.members).get(spelling.rsplit('.', 1)[1])):
            raise Unsupported(path, 'type count snapshot key must resolve to a Source Int enum slot 0..29')
        binding = {'cpp': 'h.template rule_type_count_snapshot_at<' + str(value.data) + '>({recv})',
                   'result': 'i64', 'phase': 'after_setup', 'ready_effect': 'readonly_no_dispatch', 'emits_signals': []}
        self.require_phase(binding, path)
        return Value('i64', 'call', [receiver], {'key': 'type_counts_snapshot::indexed', 'receiver': True,
                     'binding': binding, 'operand_order_proof': 'source_locked_local_and_inert_enum',
                     'literal_type_key': value.data})

    def field(self, name, path):
        owner, decl = self.fields[name]
        if decl.is_const:
            return self.literal_constant(decl, path)
        key = owner + "::" + name
        binding = self.contract.get("fields", {}).get(key)
        if not binding:
            raise Unsupported(path, "field requires explicit static storage/type contract:" + key)
        if binding['type'] in ARRAY_FAMILIES and not arrays_enabled(self.contract):
            raise Unsupported(path, 'typed Array field needs explicit opt-in')
        if binding['type'] in DESCRIPTOR_COLLECTION_TYPES:
            proof = descriptor_collection_fields(self.program, self.contract, {owner}).get(key)
            if not proof or proof['family'] != binding['type']:
                raise Unsupported(path, 'descriptor field needs its exact Source cache policy')
        if binding['type'] == EVOLVING_NUMERIC and (
                not numeric_fields_enabled(self.contract) or key not in self.contract['numeric_evolution'].get('fields', {})):
            raise Unsupported(path, 'two-tag field requires its explicit Source policy')
        if binding['type'] == EVOLVING_NUMERIC and owner not in self.numeric_policy_owners:
            numeric_field_policy(self.program, self.contract, {owner})
            self.numeric_policy_owners.add(owner)
        if binding['type'] in DICT_FAMILIES:
            section = 'source_item_dict_policy' if binding['type'] in SOURCE_ITEM_DICT_FAMILIES else 'typed_dicts'
            if not dict_family_enabled(self.contract, binding['type']) or key not in self.contract[section].get('fields', {}):
                raise Unsupported(path, 'typed Dict field needs its explicit Source family policy')
            if owner not in self.dict_policy_owners:
                dict_field_policy(self.program, self.contract, {owner})
                self.dict_policy_owners.add(owner)
        self.require_phase(binding, path)
        self.used_fields[key] = binding
        return Value(binding["type"], "field", data=key)

    def literal_constant(self, declaration, path):
        # init_static evaluated other expressions exactly once. Only literal
        # loads/sign changes can be repeated without rerunning source FP work.
        node = declaration.init
        if type(node).__name__ == 'ArrayExpr' and cell_literals_enabled(self.contract):
            if declaration.type_ann not in (None, 'Array'):
                raise Unsupported(path, 'readonly cell constant cannot change its Source Array annotation')
            return self.cell_literal(node, path)
        negative = type(node).__name__ == 'UnaryExpr' and node.op in ('-', '+')
        literal = node.expr if negative else node
        if (type(literal).__name__ != 'LitExpr' or literal.kind not in ('int', 'float', 'bool') or
                (negative and literal.kind == 'bool')):
            raise Unsupported(path, 'const inline requires a pure numeric/bool literal;not a repeated initializer')
        if ((literal.kind == 'int' and not -2**63 <= literal.val < 2**63) or
                (literal.kind == 'float' and not math.isfinite(literal.val))):
            raise Unsupported(path, 'const literal outside the supported scalar domain')
        value = Value({'int': 'i64', 'float': 'f64', 'bool': 'bool'}[literal.kind], 'literal', data=literal.val)
        if negative:
            value = Value(value.type, 'unary', [value], node.op)
        annotation = ANNOTATIONS.get(declaration.type_ann)
        if declaration.type_ann and annotation != value.type:
            raise Unsupported(path, 'const annotation conversion belongs to init_static;not repeated reads')
        return value

    def cell_literal(self, node, path):
        """Only const Vector2 literal paths; never a general Vector/Array value.

        Literal numeric conversion is exact and has no per-read FP work. Other
        initializers must remain blocked rather than rerun init_static effects.
        Source constructor handling gives the builtin Vector2 spelling priority
        (frozen emitter emit_call), independently of ordinary method lookup.
        """
        validate_cell_literal_binding(self.contract, path)
        if not node.elems:
            raise Unsupported(path, 'empty cell literal has no proven path/table family')

        def coordinate(value, where):
            negative = type(value).__name__ == 'UnaryExpr' and value.op in ('-', '+')
            scalar = value.expr if negative else value
            if type(scalar).__name__ != 'LitExpr' or scalar.kind not in ('int', 'float'):
                raise Unsupported(where, 'cell coordinate must be an exact finite numeric literal')
            if scalar.kind == 'int' and not -2**53 <= scalar.val <= 2**53:
                raise Unsupported(where, 'cell integer conversion is not certified exact')
            result = float(scalar.val)
            if not math.isfinite(result):
                raise Unsupported(where, 'cell coordinate must be finite')
            if negative and value.op == '-':
                # Int -0 remains Int0 before as_float;Float -0 retains its sign.
                result = float(-scalar.val) if scalar.kind == 'int' else -result
            return result

        def row(array, where):
            if not array.elems:
                raise Unsupported(where, 'empty nested cell path is not in the literal family')
            result = []
            for index, cell in enumerate(array.elems):
                location = f'{where}.elements[{index}]'
                if (type(cell).__name__ != 'CallExpr' or type(cell.callee).__name__ != 'IdentExpr' or
                        cell.callee.name != 'Vector2' or len(cell.args) != 2):
                    raise Unsupported(location, 'cell path accepts only exact two-coordinate Vector2 literals')
                result.append(tuple(coordinate(arg, location + f'.args[{i}]') for i, arg in enumerate(cell.args)))
            return result

        nested = [type(child).__name__ == 'ArrayExpr' for child in node.elems]
        if all(nested):
            return Value('cell_table', 'cell_literal_table', data=[row(child, f'{path}.elements[{i}]')
                         for i, child in enumerate(node.elems)])
        if any(nested):
            raise Unsupported(path, 'cell path/table nesting must be homogeneous and exactly one level')
        return Value('cell_view', 'cell_literal', data=row(node, path))

    def array_value(self, node, family, path):
        if not arrays_enabled(self.contract) or family not in ARRAY_FAMILIES:
            raise Unsupported(path, 'typed Array requires explicit single-family contract')
        if node is None or (type(node).__name__ == 'LitExpr' and node.kind == 'null'):
            return Value(family, 'array_null')
        if type(node).__name__ == 'ArrayExpr':
            return self.array_literal(node, path, family)
        value = self.expr(node, path)
        if value.type == family:
            return value # Source Ref assignment aliases;never duplicate here.
        producers = self.contract['typed_arrays'].get('fresh_enum_producers', [])
        if (family == 'i64_array' and value.type == 'i64_enum_view' and value.op == 'call' and
                value.data['key'] in producers):
            return Value(family, 'array_copy_view', [value])
        raise Unsupported(path, 'typed Array assignment cannot copy/alias another element family or an uncertified view')

    def dict_value(self, node, family, path):
        if family not in DICT_FAMILIES or not dict_family_enabled(self.contract, family):
            raise Unsupported(path, 'typed Dict requires explicit sealed-family opt-in')
        if node is None or (type(node).__name__ == 'LitExpr' and node.kind == 'null'):
            return Value(family, 'dict_null')
        if type(node).__name__ == 'DictExpr':
            if node.pairs:
                raise Unsupported(path, 'only an empty Dict literal with expected family is admitted')
            return Value(family, 'dict_empty')
        value = self.expr(node, path)
        if value.type != family:
            raise Unsupported(path, 'Dict assignment cannot change key/value family')
        return value # Shared Source Ref assignment, never a duplicate.

    def dict_key(self, node, family, path):
        key_type = DICT_FAMILIES[family][0]
        if type(node).__name__ == 'LitExpr' and node.kind == 'null' and key_type == 'item':
            return Value('item', 'constant', data=IDENTITIES['item'])
        value = self.expr(node, path)
        if value.type != key_type:
            raise Unsupported(path, 'Dict key needs its exact sealed source tag:' + key_type)
        return value

    def dict_index_assignment(self, target, rhs, operator, path):
        receiver = self.expr(target.recv, path + '.receiver')
        if receiver.type not in DICT_FAMILIES or not dict_family_enabled(self.contract, receiver.type):
            raise Unsupported(path, 'index writes require an admitted Dict family;Array writes remain closed')
        if receiver.type in SOURCE_ITEM_DICT_FAMILIES:
            import source_item_dict_policy
            source_item_dict_policy.require_index_write(self, target, rhs, operator, path)
        key = self.dict_key(target.key, receiver.type, path + '.key')
        value_type = DICT_FAMILIES[receiver.type][1]
        value = (Value('item', 'constant', data=IDENTITIES['item'])
                 if value_type == 'item' and type(rhs).__name__ == 'LitExpr' and rhs.kind == 'null' else
                 self.expr(rhs, path + '.value'))
        operation = None if operator == '=' else operator[:-1]
        if operation is None:
            if value.type != value_type:
                raise Unsupported(path, 'Dict value needs its exact source tag;no numeric coercion')
        elif (receiver.type != 'float_dict' or operation not in ('+', '-') or value.type not in ('i64', 'f64')):
            raise Unsupported(path, 'Dict compound writes open only Float values with Int/Float +/- RHS')
        if operation is not None:
            def pure_scalar(part):
                if part.type not in numeric_types(self.contract):
                    return False
                if part.op in ('literal', 'local'):
                    return True
                if part.op == 'field':
                    binding = self.used_fields.get(part.data, self.contract.get('fields', {}).get(part.data, {}))
                    return binding.get('storage') in ('base', 'rule')
                return (part.op in ('unary', 'binary', 'cast', 'number_wrap') and
                        all(pure_scalar(child) for child in part.children))
            # gd_add/sub(get_index(savedDict,savedKey),rhs) has no specified
            # old-value/RHS operand order. The actual Agility RHSs are scalar
            # math only. Do not extend that commutation proof to any call,
            # dispatch, RNG, parameter getter, or aliased map mutation.
            if not pure_scalar(value):
                raise Unsupported(path, 'Dict compound RHS needs pure numeric/local/direct scalar fields;calls are not admitted')
        return Value('void', 'dict_write', [receiver, key, value], {'operator': operation})

    def array_literal(self, node, path, family=None):
        if not arrays_enabled(self.contract):
            raise Unsupported(path, 'Array literal needs the explicit typed Array mechanism')
        values = [None if type(child).__name__ == 'LitExpr' and child.kind == 'null' else
                  self.expr(child, f'{path}.elements[{i}]') for i, child in enumerate(node.elems)]
        types = {value.type for value in values if value is not None}
        if family is None:
            family = next((key for key, element in ARRAY_FAMILIES.items() if types == {element}), None)
        if family not in ARRAY_FAMILIES:
            raise Unsupported(path, 'Array element family is unknown/empty/mixed;no heterogeneous container')
        element = ARRAY_FAMILIES[family]
        if any(value is not None and value.type != element for value in values) or (None in values and element != 'item'):
            raise Unsupported(path, 'Array elements must keep their exact item/I64 tags;numeric Null is unsupported')
        return Value(family, 'array_literal', [value if value is not None else Value('item', 'constant', data='no_entity') for value in values])

    def _expr(self, node, path):
        import ring_bridge_policy
        ring = ring_bridge_policy.lower(self, node, path)
        if ring is not None:
            return ring
        kind = type(node).__name__
        if kind == 'TernaryExpr':
            condition = self.truth_expr(node.cond_e, path + '.condition')
            # Condition effects happen first. Neither branch lends facts or
            # writes to the other;do not infer a new Origin guard from it.
            previous = set(self.origin_guards)
            yes = self.expr(node.then_e, path + '.then')
            yes_guards = set(self.origin_guards)
            self.origin_guards = set(previous)
            no = self.expr(node.else_e, path + '.else')
            self.origin_guards.intersection_update(previous & yes_guards)
            # InventoryRef is a copy-only side handle to the sole CoreGrid of
            # a character. Carry its exact typed value (including side=-1)
            # without admitting it to identity truth/equality or Null joins.
            inventory_transport = (yes.type == 'inventory' and
                self.contract.get('views', {}).get('inventory', {}).get('cpp') == 'static_v1::InventoryRef')
            if yes.type != no.type or (yes.type not in NUMERIC | set(IDENTITIES) and not inventory_transport):
                raise Unsupported(path, 'ternary branches require one identical numeric/explicit identity or InventoryRef copy tag;no promotion,Null or container join')
            return Value(yes.type, 'ternary', [condition, yes, no])
        if (kind == 'CallExpr' and type(node.callee).__name__ == 'AttrExpr'
                and node.callee.attr == 'arrayAsIndexDict'):
            import source_item_dict_policy
            source_item_dict_policy.require_producer(self, node, path)
        if kind in ('ArrayExpr', 'DictExpr'):
            import descriptor_collection_policy
            collection = descriptor_collection_policy.literal(self, node, path)
            if collection is not None:
                return collection
        if kind == 'IsExpr':
            if (self.contract.get('source_item_classes', {}).get('enabled') is True and
                    node.type_name in SOURCE_ITEM_CLASSES):
                value = self.expr(node.expr, path + '.expr')
                if value.type == 'item':
                    self.require_source_item_class(node.type_name, path)
                    binding = {'cpp': 'h.template rule_source_item_is<source_item_classes::Class::' + node.type_name + '>({arg0})',
                               'result': 'bool', 'ready_effect': 'readonly_no_dispatch', 'emits_signals': []}
                    return Value('bool', 'call', [value], {'key': 'item::is_' + node.type_name,
                                 'receiver': False, 'binding': binding})
            if not origin_guards_enabled(self.contract):
                raise Unsupported(path, 'node not admitted:IsExpr')
            self.require_origin_item_class(node.type_name, path)
            value = self.expr(node.expr, path + '.expr')
            if value.type != 'origin':
                raise Unsupported(path, 'this class check admits only the closed OriginRef domain')
            binding = {'cpp': self.contract['origin_item_guards']['is_cpp'], 'result': 'bool',
                       'ready_effect': 'readonly_no_dispatch', 'emits_signals': []}
            return Value('bool', 'call', [value], {'key': 'origin::is_Item', 'receiver': False, 'binding': binding,
                'origin_positive_guard': self.origin_key(value)})
        if kind == 'ArrayExpr':
            return self.array_literal(node, path)
        if kind == "LitExpr":
            if node.kind not in ("int", "float", "bool"):
                raise Unsupported(path, "non-scalar literal outside static parameter key")
            return Value({"int": "i64", "float": "f64", "bool": "bool"}[node.kind], "literal", data=node.val)
        if kind == "IdentExpr":
            if node.name == "self":
                return Value("item", "self")
            if node.name in self.locals:
                return Value(self.locals[node.name], "local", data=self.local_cpp_names.get(node.name, node.name))
            if node.name in self.fields:
                return self.field(node.name, path)
            constant = self.contract.get("constants", {}).get(node.name)
            if constant:
                return Value(constant["type"], "constant", data=constant["cpp"])
            raise Unsupported(path, "unresolved identifier:" + node.name)
        if kind == 'IndexExpr':
            receiver = self.expr(node.recv, path + '.recv')
            if receiver.type == 'type_counts_snapshot':
                return self.type_count_snapshot_index(node, receiver, path)
            if receiver.type in DICT_FAMILIES and dict_family_enabled(self.contract, receiver.type):
                if receiver.type in SOURCE_ITEM_DICT_FAMILIES:
                    raise Unsupported(path, 'Item-key Dict fixed scalar reads are outside its Source membership scope')
                key = self.dict_key(node.key, receiver.type, path + '.key')
                if not (self.index_operand_pure(receiver) and self.index_operand_pure(key)):
                    raise Unsupported(path, 'unsequenced Dict read operands need readonly commutation proof')
                binding = dict_calls(receiver.type)['get'][0]
                return Value(binding['result'], 'call', [receiver, key], {'key': receiver.type + '::indexed',
                    'receiver': True, 'binding': binding, 'operand_order_proof': 'readonly_operands'})
            view = self.contract.get('views', {}).get(receiver.type, {})
            if receiver.type == 'cell_table' and cell_literals_enabled(self.contract):
                validate_cell_literal_binding(self.contract, path)
                if receiver.op != 'cell_literal_table':
                    raise Unsupported(path, 'cell table indexing requires a certified constant table')
                key = self.expr(node.key, path + '.key')
                if key.type != 'i64':
                    raise Unsupported(path, 'cell table index has only the Source I64 key family')
                return Value('cell_view', 'call', [receiver, key], {'key': 'cell_table::indexed', 'receiver': True,
                    'binding': {'cpp': 'h.rule_cell_table_index({recv}, {arg0})', 'result': 'cell_view',
                                'ready_effect': 'readonly_no_dispatch', 'emits_signals': []},
                    'operand_order_proof': 'constant_table'})
            elif receiver.type in ARRAY_FAMILIES and arrays_enabled(self.contract):
                binding = {'cpp': 'h.rule_array_at({recv}, {arg0})', 'result': ARRAY_FAMILIES[receiver.type],
                           'ready_effect': 'readonly_no_dispatch'}
            else:
                validate_view_index_binding(receiver.type, view, path)
                binding = view['indexed']
            self.require_phase(binding, path)
            key = self.expr(node.key, path + '.key')
            if key.type not in NUMERIC:
                raise Unsupported(path, 'ItemView key must have a closed numeric source tag')
            # Frozen emit_expr emits get_index(ctx,recv,key), with no explicit
            # operand sequencing. We may choose ANF order only if it commutes.
            literal = self.index_literal(key)
            if not literal and not (self.index_operand_pure(receiver) and self.index_operand_pure(key)):
                raise Unsupported(path, 'unsequenced index operands need a literal key or readonly commutation proof')
            return Value(binding['result'], 'call', [receiver, key], {'key': receiver.type + '::indexed', 'receiver': True,
                'binding': dict(binding), 'operand_order_proof': 'literal_key' if literal else 'readonly_operands'})
        if kind == "AttrExpr":
            name = F.symbol_path(node)
            enum = self.enum(name)
            if enum is not None:
                return enum
            constant = self.contract.get("constants", {}).get(name)
            if constant:
                return Value(constant["type"], "constant", data=constant["cpp"])
            if F.symbol_path(node.recv) == "self" and node.attr in self.fields:
                return self.field(node.attr, path)
            recv = self.expr(node.recv, path + ".recv")
            key = recv.type + "::" + node.attr
            binding = self.contract.get("attributes", {}).get(key)
            if binding:
                if binding.get('type') in DICT_FAMILIES:
                    if key != 'context::cube_advanced':
                        raise Unsupported(path, 'Dict attribute requires its exact admitted context field')
                    if not self.dict_context_checked:
                        validate_dict_context(self.program, self.contract)
                        self.dict_context_checked = True
                self.require_phase(binding, path)
                if binding.get("readonly") is not True and not binding.get('write'):
                    raise Unsupported(path, "attribute requires explicit readonly contract:" + key)
                return Value(binding["type"], "call", [recv],
                             {"key": key, "receiver": True, "binding": binding})
            raise Unsupported(path, "attribute needs typed receiver contract:" + name)
        if kind == "UnaryExpr":
            if node.op == 'not':
                return Value('bool', 'unary', [self.truth_expr(node.expr, path + '.expr')], 'not')
            value = self.expr(node.expr, path + ".expr")
            if value.type not in numeric_types(self.contract) or node.op not in ("-", "+", "not", "~"):
                raise Unsupported(path, "unsupported unary domain")
            if node.op == "~" and value.type != "i64":
                raise Unsupported(path, "bitwise operand must be i64")
            result = "bool" if node.op == "not" else ("i64" if node.op == "-" and value.type == "bool" else value.type)
            return Value(result, "unary", [value], node.op)
        if kind == "BinExpr":
            op = node.op
            if op in ('and', 'or'):
                left = self.truth_expr(node.left, path + '.left')
                previous = set(self.origin_guards)
                if op == 'and': self.origin_guards.update(self.origin_true_guards(left))
                right = self.truth_expr(node.right, path + '.right')
                self.origin_guards.intersection_update(previous)
                return Value('bool', 'binary', [left, right], op)
            left_null = type(node.left).__name__ == "LitExpr" and node.left.kind == "null"
            right_null = type(node.right).__name__ == "LitExpr" and node.right.kind == "null"
            left = None if left_null else self.expr(node.left, path + ".left")
            right = None if right_null else self.expr(node.right, path + ".right")
            if op == '+' and left is not None and right is not None and left.type == right.type == 'item_view':
                policy = self.contract.get('item_view_concat', {})
                proof = policy.get('sources', {}).get(self.owner, {})
                fragment = policy.get('member_fragment', {})
                view = self.contract.get('views', {}).get('item_view', {})
                digest = F.sha(json.dumps(F.serialize(node), sort_keys=True, separators=(',', ':')).encode())
                if (not arrays_enabled(self.contract) or policy.get('enabled') is not True or
                        policy.get('domain') != 'source_bound_item_view_concat_fresh_item_array' or
                        view.get('element') != 'item' or view.get('immutable_elements') is not True or
                        view.get('cpp') != 'typename Host::RuleItemView' or
                        proof.get('effective_source_sha256') != F.sha(self.program.sources[self.owner].encode()) or
                        digest not in proof.get('expression_ast_sha256', []) or
                        fragment.get('path') != 'native_sim_cpp/static_v1/generator/item_view_concat_atoms.inc' or
                        fragment.get('sha256') != F.sha((F.ROOT / fragment['path']).read_bytes())):
                    raise Unsupported(path, 'ItemView concat requires its exact Source/Runtime fresh-ItemArray contract')
                if not (self.index_operand_pure(left) and self.index_operand_pure(right)):
                    raise Unsupported(path, 'unsequenced ItemView concat operands require readonly commutation proof')
                binding = {'cpp': 'h.rule_item_view_concat({arg0}, {arg1})', 'result': 'item_array',
                           'phase': 'after_setup', 'emits_signals': []}
                self.require_phase(binding, path)
                return Value('item_array', 'call', [left, right],
                             {'key': 'item_view::concat', 'receiver': False, 'binding': binding})
            if op == 'in' and right is not None and right.type == 'descriptor_set':
                import descriptor_collection_policy
                return descriptor_collection_policy.membership(self, node, left, right, path)
            if op == 'in' and right is not None and right.type == 'item_array':
                if left is not None and left.type == 'origin' and self.contract.get('source_origin_consumers',{}).get('enabled') is True:
                    import source_origin_policy
                    return source_origin_policy.membership(self,node,left,right,path)
                policy = self.contract.get('item_array_membership', {})
                if (not arrays_enabled(self.contract) or policy.get('enabled') is not True or
                        policy.get('domain') != 'typed_item_array_identity_membership'):
                    raise Unsupported(path, 'ItemArray membership requires its explicit identity-family policy')
                left = left or Value('item', 'constant', data=IDENTITIES['item'])
                if left.type != 'item':
                    raise Unsupported(path, 'ItemArray membership key must retain Item/Null identity;not numeric/Character')
                stable_key = left.op in ('self', 'local', 'constant')
                if not stable_key and not (self.index_operand_pure(left) and self.index_operand_pure(right)):
                    raise Unsupported(path, 'unsequenced ItemArray membership needs an immutable caller key or both readonly operands')
                binding = {'args': ['item'], 'result': 'bool',
                           'cpp': 'h.rule_item_array_membership({recv}, {arg0})', 'phase': 'after_setup',
                           'ready_effect': 'readonly_no_dispatch', 'emits_signals': []}
                self.require_phase(binding, path)
                # gd_in(needle,haystack) has no prescribed C++ argument order.
                # Self/caller-local/typed constant values cannot be rebound by
                # the callee;otherwise both reads must commute. Capture key
                # before evaluating the array exactly once,then read live len.
                return Value('bool', 'call', [right, left], {'key': 'item_array::in', 'receiver': True,
                    'binding': binding, 'args_before_receiver': True,
                    'operand_order_proof': 'immutable_caller_key' if stable_key else 'readonly_operands'})
            if op == 'in' and right is not None and right.type in SOURCE_ITEM_DICT_FAMILIES:
                import source_item_dict_policy
                return source_item_dict_policy.membership(self, node, left, right, path)
            if op == 'in' and right is not None and right.type in DICT_FAMILIES and dict_family_enabled(self.contract, right.type):
                key_type = DICT_FAMILIES[right.type][0]
                left = left or (Value('item', 'constant', data=IDENTITIES['item']) if key_type == 'item' else None)
                if left is None or left.type != key_type:
                    raise Unsupported(path, 'Dict membership needs the exact key family')
                if not (self.index_operand_pure(left) and self.index_operand_pure(right)):
                    raise Unsupported(path, 'unsequenced membership operands need readonly commutation proof')
                return Value('bool', 'call', [right, left], {'key': right.type + '::has',
                    'receiver': True, 'binding': dict_calls(right.type)['has']})
            if (op in ('==', '!=') and left is not None and right is not None and
                    {left.type, right.type} == {'i64_choice', 'i64'}):
                if not i64_choice_enabled(self.contract):
                    raise Unsupported(path, 'choice equality needs its authenticated narrow contract')
                equal = Value('bool', 'call', [left, right],
                    {'key': 'i64_choice::equal_i64', 'receiver': False,
                     'binding': {'cpp': 'i64_choice::equal({arg0}, {arg1})', 'result': 'bool',
                                 'ready_effect': 'readonly_no_dispatch', 'emits_signals': []}})
                return Value('bool', 'unary', [equal], 'not') if op == '!=' else equal
            if op in ("==", "!=") and (left is None or right is None or
                                        left.type not in numeric_types(self.contract) or right.type not in numeric_types(self.contract)):
                typ = left.type if left is not None else right.type if right is not None else None
                binding = self.contract.get("identity_equal", {}).get(typ)
                if typ not in IDENTITIES or not binding or any(v is not None and v.type != typ for v in (left, right)):
                    raise Unsupported(path, "identity equality requires an explicit matching domain contract")
                self.require_phase(binding, path)
                left = left or Value(typ, "constant", data=IDENTITIES[typ])
                right = right or Value(typ, "constant", data=IDENTITIES[typ])
                equal = Value("bool", "call", [left, right],
                              {"key": typ + "::identity_equal", "receiver": False, "binding": binding})
                return Value("bool", "unary", [equal], "not") if op == "!=" else equal
            if left is None or right is None:
                raise Unsupported(path, "null outside explicit identity equality")
            if left.type not in numeric_types(self.contract) or right.type not in numeric_types(self.contract):
                raise Unsupported(path, "non-numeric operator needs explicit semantic lowering")
            if EVOLVING_NUMERIC in (left.type, right.type) and 'bool' in (left.type, right.type):
                raise Unsupported(path, 'two-tag numeric operations do not admit Bool operands')
            if op in ("<", "<=", ">", ">=", "==", "!=", "and", "or"):
                return Value("bool", "binary", [left, right], op)
            if op not in ("+", "-", "*", "/", "%", "&", "|", "^", "<<", ">>"):
                raise Unsupported(path, "operator not admitted:" + op)
            if op in ("&", "|", "^", "<<", ">>") and (left.type != "i64" or right.type != "i64"):
                raise Unsupported(path, "bitwise operands must both be i64")
            return Value(numeric_result(left.type, right.type), "binary", [left, right], op)
        if kind in ("CallExpr", "SuperCallExpr"):
            if kind == "CallExpr":
                literal_key = F.symbol_path(node.callee)
                literal = self.contract.get("literal_calls", {}).get(literal_key)
                if literal:
                    self.require_literal_receiver(literal, literal_key, path)
                    return self.literal_binding(literal, node.args, path, literal_key)
            if kind == "SuperCallExpr":
                target = self.program.method(self.owner, node.method, start_at_base=True)
                name, args, recv = node.method, node.args, None
            else:
                name, args, recv = F.symbol_path(node.callee), node.args, None
                target = self.program.method(self.owner, name) if type(node.callee).__name__ == "IdentExpr" else None
            if kind == "CallExpr" and type(node.callee).__name__ == "IdentExpr":
                if re.fullmatch(r"getP(?:[1-9]|10)", name) and not args:
                    index = int(name[4:]) - 1
                    self.param_reads.append({"kind": "positional", "index": index})
                    return Value("f64", "param_pos", data=index)
                if name in ("getP", "getP_m", "getP_check") and len(args) == 1 and type(args[0]).__name__ == "LitExpr":
                    key = args[0]
                    if key.kind == "str" and name != "getP_check":
                        self.param_reads.append({"kind": "modified" if name == "getP_m" else "named", "key": key.val})
                        return Value("f64", "param_modified" if name == "getP_m" else "param_named", data=key.val)
                    if key.kind == "int" and name != "getP_m" and 0 <= key.val < 10:
                        self.param_reads.append({"kind": "positional", "index": key.val})
                        return Value("f64", "param_pos", data=key.val)
                if name == 'bool' and len(args) <= 1:
                    return self.truth_expr(args[0], path + '.args[0]') if args else Value('bool', 'literal', data=False)
                if name in ("int", "float") and len(args) == 1:
                    value = self.expr(args[0], path + ".args[0]")
                    if value.type not in numeric_types(self.contract):
                        raise Unsupported(path, "non-numeric scalar coercion")
                    return Value(ANNOTATIONS[name], "cast", [value])
            if kind == "CallExpr" and type(node.callee).__name__ == "AttrExpr":
                recv = self.expr(node.callee.recv, path + ".callee.recv")
                if (recv.type == 'origin' and node.callee.attr == 'removeBlock' and
                        self.contract.get('source_origin_consumers',{}).get('enabled') is True):
                    import source_origin_policy
                    return source_origin_policy.remove_block(self,node,recv,args,path)
                if recv.type == 'origin' and origin_guards_enabled(self.contract):
                    if (node.callee.attr != 'character' or args or
                            self.origin_key(recv) not in self.origin_guards):
                        raise Unsupported(path, 'Origin.character needs a dominating positive Item test of the same stable value')
                    recv = Value('item', 'call', [recv], {'key': 'origin::guarded_item', 'receiver': False,
                        'binding': {'cpp': self.contract['origin_item_guards']['narrow_cpp'], 'result': 'item',
                                    'ready_effect': 'readonly_no_dispatch', 'emits_signals': []}})
                key = recv.type + "::" + node.callee.attr
                if (key == 'event::getParam' and args and type(args[0]).__name__ == 'LitExpr' and
                        args[0].kind == 'str' and args[0].val == 'duration' and
                        self.contract.get('event_duration_param', {}).get('enabled') is True):
                    import event_duration_policy
                    return event_duration_policy.lower(self, node, recv, args, path)
                if key == 'event::getParam' and self.contract.get('event_used_param', {}).get('enabled') is True:
                    return self.event_used_param(recv, args, path)
                if recv.type == 'cell_table' and cell_literals_enabled(self.contract):
                    validate_cell_literal_binding(self.contract, path)
                    if node.callee.attr != 'size' or args or recv.op != 'cell_literal_table':
                        raise Unsupported(path, 'cell table exposes only certified constant size/index reads')
                    return Value('i64', 'call', [recv], {'key': 'cell_table::size', 'receiver': True,
                        'binding': {'cpp': 'h.rule_cell_table_size({recv})', 'result': 'i64',
                                    'ready_effect': 'readonly_no_dispatch', 'emits_signals': []},
                        'literal_cell_extent': True})
                if key == 'core_rng::shuffleEngine' and item_array_more_enabled(self.contract) and len(args) == 2:
                    self.require_item_array_shuffle_source(path)
                    if type(args[1]).__name__ != 'LitExpr' or args[1].kind != 'str':
                        raise Unsupported(path, 'shuffleEngine tag must be an inert String literal in the certified trace-off domain')
                    array = self.expr(args[0], path + '.args[0]')
                    if array.type != 'item_array':
                        raise Unsupported(path, 'shuffleEngine opens only actual flat ItemArray mutation')
                    binding = ITEM_ARRAY_MORE_CALLS[key][0]
                    self.require_phase(binding, path)
                    return Value('void', 'call', [recv, array],
                                 {'key': key, 'receiver': True, 'binding': binding,
                                  'args_before_receiver': True, 'literal_tag': args[1].val})
                literal = self.contract.get("literal_methods", {}).get(key)
                if literal:
                    return self.literal_binding(literal, args, path, key, recv)
            else:
                key = target[0] + "::" + name if target else "builtin::" + name
            bindings = self.contract.get("calls", {}).get(key)
            if recv is not None and recv.type in DICT_FAMILIES:
                if not dict_family_enabled(self.contract, recv.type) or node.callee.attr not in dict_calls(recv.type):
                    raise Unsupported(path, 'Dict method is outside the sealed family:' + key)
                if recv.type in SOURCE_ITEM_DICT_FAMILIES:
                    import source_item_dict_policy
                    source_item_dict_policy.require_clear(self, node, path)
                builtin = dict_calls(recv.type)[node.callee.attr]
                if bindings is not None and bindings != builtin:
                    raise Unsupported(path, 'Dict builtin cannot override its fixed signature/CPP:' + key)
                bindings = builtin
            if key in ITEM_ARRAY_MORE_CALLS and item_array_more_enabled(self.contract):
                if key == 'core_rng::shuffleEngine':
                    self.require_item_array_shuffle_source(path)
                options = bindings if isinstance(bindings, list) else [bindings] if bindings else []
                for fixed in ITEM_ARRAY_MORE_CALLS[key]:
                    same = [option for option in options if option.get('args') == fixed['args']]
                    if same and same != [fixed]:
                        raise Unsupported(path, 'Item Array builtin cannot override its fixed signature/CPP:' + key)
                    options = [option for option in options if option.get('args') != fixed['args']] + [fixed]
                bindings = options
            if key in ARRAY_BUILTIN_CALLS:
                if not arrays_enabled(self.contract):
                    raise Unsupported(path, 'typed Array builtin requires the authenticated Array feature')
                builtin = ARRAY_BUILTIN_CALLS[key]
                if bindings is not None and bindings != builtin:
                    raise Unsupported(path, 'typed Array builtin cannot override its fixed signature/CPP:' + key)
                bindings = builtin
            if key == 'i64_array::erase' and i64_choice_enabled(self.contract):
                options = bindings if isinstance(bindings, list) else [bindings] if bindings else []
                for option in options:
                    if option.get('args') == ['i64_choice'] and option != I64_CHOICE_ERASE:
                        raise Unsupported(path, 'choice erase cannot override its fixed signature/CPP')
                bindings = [option for option in options if option.get('args') != ['i64_choice']] + [I64_CHOICE_ERASE]
            factory = self.contract.get('timer_factories', {}).get(key)
            if factory:
                self.require_phase(factory, path)
                raise Unsupported(path, 'timer factory needs the leaf-specialized compiler')
            if not bindings:
                raise Unsupported(path, "unbound static call:" + key)
            options = bindings if isinstance(bindings, list) else [bindings]
            values = bound_value_arguments(self, options, args, path)
            matches = [binding for binding in options if len(binding['args']) == len(values) and all(
                (wanted in IDENTITIES or wanted == 'null') if value is None else value.type == wanted
                for value, wanted in zip(values, binding['args']))]
            if matches:
                scores = [sum(value is None and wanted == 'null' for value, wanted in zip(values, binding['args']))
                          for binding in matches]
                matches = [binding for binding, score in zip(matches, scores) if score == max(scores)]
            if len(matches) != 1:
                joined = None if matches else join_numeric_bindings(
                    self.contract, options, [v.type if v is not None else None for v in values], path)
                if joined is None:
                    raise Unsupported(path, "unresolved/ambiguous fixed typed overload:" + key)
                matches = [joined]
            binding = matches[0]
            if key == 'event::getOrigin' and origin_guards_enabled(self.contract):
                binding = dict(binding, ready_effect='readonly_no_dispatch')
            self.require_phase(binding, path)
            expected = binding["args"]
            if len(values) != len(expected):
                raise Unsupported(path, "arity mismatch:" + key)
            for i, (value, wanted) in enumerate(zip(values, expected)):
                if value is None:
                    if wanted == 'null':
                        if '{arg' + str(i) + '}' in binding['cpp']:
                            raise Unsupported(path, 'compile-time null selector cannot be transported')
                        values[i] = Value('null', 'null_selector')
                    else:
                        values[i] = Value(wanted, 'constant', data=IDENTITIES[wanted])
                    continue
                if value.type != wanted:
                    # ABI coercion must be explicit in the contract;generic GD
                    # dispatch does not itself coerce all method arguments.
                    raise Unsupported(path, f"argument{i} type {value.type}!={wanted}:" + key)
            return Value(binding["result"], "call", ([recv] if recv else []) + values,
                         {"key": key, "receiver": recv is not None, "binding": binding,
                          "args_before_receiver": recv is not None and bool(args)})
        raise Unsupported(path, "node not admitted:" + kind)

    def project_source_statement(self, stmt, path):
        return None

    def statements(self, body, path, *, nested=False):
        if nested:
            self.control_depth += 1
        result = []
        for i, stmt in enumerate(body):
            at, kind = f"{path}[{i}]", type(stmt).__name__
            import tesla_source_policy
            if tesla_source_policy.skip_statement(self,stmt,at):
                continue
            if self.skip_source_dead_statement(stmt, at):
                continue
            projected = self.project_source_statement(stmt, at)
            if projected is not None:
                result.extend(projected)
                continue
            if kind == "PassStmt":
                continue
            if kind == "ExprStmt":
                result.append({"op": "eval", "value": self.expr(stmt.expr, at + ".expr")})
            elif kind == "ReturnStmt":
                if self.discard_returns:
                    if stmt.expr is not None:
                        result.extend({'op': 'eval', 'value': value}
                                      for value in self.discarded_effects(stmt.expr, at + '.expr'))
                    result.append({'op': 'return', 'value': None})
                else:
                    is_null = type(stmt.expr).__name__ == 'LitExpr' and stmt.expr.kind == 'null'
                    value = Value('null', 'null_selector') if is_null and self.allow_null_returns else self.expr(stmt.expr, at + '.expr') if stmt.expr else None
                    if value is not None and value.type in DICT_FAMILIES:
                        raise Unsupported(at, 'raw Dict helper returns are outside this sealed consumer scope')
                    if value is not None and value.type == 'type_counts_snapshot':
                        raise Unsupported(at, 'type count snapshot is a Source-local projection, not a helper return domain')
                    if value is not None and value.type in DESCRIPTOR_COLLECTION_TYPES:
                        raise Unsupported(at, 'raw descriptor collection escape/return is outside the two cache scope')
                    result.append({"op": "return", "value": value})
            elif kind == "VarStmt":
                existing = self.local_cpp_names.get(stmt.name, stmt.name)
                self.origin_guards = {key for key in self.origin_guards if key[1] != existing}
                null = stmt.init is None or (type(stmt.init).__name__ == 'LitExpr' and stmt.init.kind == 'null')
                identity = ANNOTATIONS.get(stmt.type_ann) or self.nullable_locals.get(stmt.name)
                array_family = self.array_local_hints.get(stmt.name)
                if array_family in ARRAY_FAMILIES:
                    value = Value(array_family, 'array_literal') if stmt.init is None and stmt.type_ann == 'Array' else self.array_value(stmt.init, array_family, at + '.init')
                elif null and identity in IDENTITIES:
                    value = Value(identity, 'constant', data=IDENTITIES[identity])
                else:
                    if stmt.init is None:
                        raise Unsupported(at, "uninitialized local needs definite-assignment pass")
                    value = self.truth_expr(stmt.init, at + '.init') if stmt.type_ann == 'bool' else self.expr(stmt.init, at + ".init")
                if value.type == "void":
                    raise Unsupported(at, "void/Null effect result needs an explicit value domain")
                local_method = (self.owner, getattr(self, 'current_method', None))
                if self.numeric_local_proofs is None or self.numeric_local_proof_method != local_method:
                    self.numeric_local_proofs = numeric_local_policy(
                        self.program, self.contract, *local_method)
                    self.numeric_local_proof_method = local_method
                local_proof = self.numeric_local_proofs.get(stmt.name)
                if local_proof:
                    declaration_sha = F.sha(json.dumps(F.serialize(stmt), sort_keys=True, separators=(',', ':')).encode())
                    if declaration_sha != local_proof['declaration_ast_sha256'] or value.type != local_proof['initial_type']:
                        raise Unsupported(at, 'numeric local declaration/initial result tag differs from Source policy')
                    value = wrap_numeric(value, at + '.init')
                    wanted = EVOLVING_NUMERIC
                else:
                    wanted = ANNOTATIONS.get(stmt.type_ann, value.type)
                if wanted != value.type:
                    if wanted == 'bool':
                        value = self.truth_value(value, at + '.init')
                    elif wanted not in NUMERIC or value.type not in numeric_types(self.contract):
                        raise Unsupported(at, "local annotation requires unsupported coercion")
                    else:
                        value = Value(wanted, "cast", [value])
                self.locals[stmt.name] = wanted
                self.local_cpp_names.pop(stmt.name, None)
                self.local_annotations.pop(stmt.name, None)
                if ANNOTATIONS.get(stmt.type_ann) in NUMERIC:
                    self.local_annotations[stmt.name] = ANNOTATIONS[stmt.type_ann]
                self.local_ir_names.add(stmt.name)
                result.append({"op": "let", "name": stmt.name, "value": value})
            elif kind == "AssignStmt":
                if type(stmt.target).__name__ == 'IndexExpr':
                    result.append({'op': 'eval', 'value': self.dict_index_assignment(stmt.target, stmt.val, stmt.op, at)})
                    self.origin_guards.clear()
                    continue
                if type(stmt.target).__name__ == 'IdentExpr':
                    name = self.local_cpp_names.get(stmt.target.name, stmt.target.name)
                    self.origin_guards = {key for key in self.origin_guards if key[1] != name}
                    if self.locals.get(stmt.target.name) in ('event', 'origin') or stmt.target.name in self.fields:
                        self.origin_guards.clear()
                if type(stmt.target).__name__ == 'AttrExpr' and not (
                        F.symbol_path(stmt.target.recv) == 'self' and stmt.target.attr in self.fields):
                    result.append(self.property_assignment(stmt.target, stmt.val, stmt.op, at))
                    self.origin_guards.clear()
                    continue
                target = self.expr(stmt.target, at + ".target")
                if target.op not in ("local", "field"):
                    raise Unsupported(at, "assignment to non-static lvalue")
                if target.op == "field" and self.used_fields[target.data].get("readonly"):
                    raise Unsupported(at, "assignment to readonly typed field")
                source_local = stmt.target.name if target.op == 'local' and type(stmt.target).__name__ == 'IdentExpr' else None
                annotation = self.used_fields.get(target.data, {}).get('annotation_scalar') if target.op == 'field' else (
                    self.local_annotations.get(source_local) if self.contract.get('local_numeric_phases', {}).get('enabled') is True else None)
                if annotation == target.type == 'bool' and type(stmt.val).__name__ == 'LitExpr' and stmt.val.kind == 'null':
                    value = Value('bool', 'literal', data=False)
                elif (target.type in IDENTITIES and type(stmt.val).__name__ == 'LitExpr' and stmt.val.kind == 'null'):
                    value = Value(target.type, 'constant', data=IDENTITIES[target.type])
                elif target.type in ARRAY_FAMILIES:
                    if stmt.op != '=':
                        raise Unsupported(at, 'Array compound/container arithmetic is not admitted')
                    value = self.array_value(stmt.val, target.type, at + '.val')
                elif target.type in DESCRIPTOR_COLLECTION_TYPES:
                    import descriptor_collection_policy
                    if stmt.op != '=':
                        raise Unsupported(at, 'descriptor collection compound assignment is unsupported')
                    if target.op == 'field':
                        descriptor_collection_policy.require_writer(self, stmt, target.data, at)
                    value = self.expr(stmt.val, at + '.val')
                    if value.type != target.type:
                        raise Unsupported(at, 'descriptor collection assignment changes its exact identity family')
                elif target.type in DICT_FAMILIES:
                    if stmt.op != '=':
                        raise Unsupported(at, 'Dict compound Ref assignment is not admitted')
                    value = self.dict_value(stmt.val, target.type, at + '.val')
                else:
                    value = self.expr(stmt.val, at + ".val")
                if target.type == EVOLVING_NUMERIC:
                    if not numeric_fields_enabled(self.contract):
                        raise Unsupported(at, 'two-tag numeric assignment requires opt-in')
                    if stmt.op == '=':
                        value = wrap_numeric(value, at)
                    elif stmt.op[:-1] not in ('+', '-', '*', '/', '%') or value.type not in ('i64', 'f64', EVOLVING_NUMERIC):
                        raise Unsupported(at, 'two-tag compound assignment needs closed Int/Float operands')
                if stmt.op != "=":
                    operator = stmt.op[:-1]
                    if operator == '|':
                        import ring_bridge_policy
                        ring_bridge_policy.authorize_bitwise_compound(self,stmt,target,value,at)
                        result.append({'op': 'compound_assign', 'target': target, 'value': value,
                            'operator': operator, 'coerce': None})
                        continue
                    if target.type not in numeric_types(self.contract) or value.type not in numeric_types(self.contract) or operator not in ("+", "-", "*", "/", "%"):
                        raise Unsupported(at, "compound assignment needs fixed scalar operator")
                    result_type = numeric_result(target.type, value.type)
                    if result_type != target.type and target.type != EVOLVING_NUMERIC and annotation != target.type:
                        if source_local and self.contract.get('local_numeric_phases', {}).get('enabled') is True:
                            result.append(self.phase_local(source_local, Value(result_type, 'binary', [target, value], operator), at))
                            continue
                        raise Unsupported(at, "compound assignment would change runtime scalar type")
                    result.append({"op": "compound_assign", "target": target, "value": value, "operator": operator,
                                   "coerce": annotation if result_type != target.type else None})
                    continue
                if target.type != value.type:
                    if source_local and annotation is None and self.contract.get('local_numeric_phases', {}).get('enabled') is True:
                        result.append(self.phase_local(source_local, value, at))
                        continue
                    elif annotation == target.type == 'bool':
                        value = self.truth_value(value, at + '.val')
                    elif annotation == target.type and value.type in numeric_types(self.contract):
                        value = Value(target.type, 'cast', [value])
                    else:
                        raise Unsupported(at, "assignment type mismatch;explicit cast required")
                result.append({"op": "assign", "target": target, "value": value})
            elif kind == "IfStmt":
                branches, original_scope = [], self.local_scope()
                for index, (cond, branch) in enumerate(stmt.branches):
                    self.restore_scope(original_scope)
                    if index: self.origin_guards.clear()
                    condition = self.truth_expr(cond, f"{at}.branches[{index}].condition")
                    self.origin_guards.update(self.origin_true_guards(condition))
                    branches.append((condition, self.statements(branch, f"{at}.branches[{index}].body", nested=True)))
                self.restore_scope(original_scope)
                self.origin_guards.clear()
                otherwise = self.statements(stmt.else_body, at + ".else", nested=True)
                self.restore_scope(original_scope)
                self.origin_guards.clear()
                result.append({"op": "if", "branches": branches, "else": otherwise})
            elif kind == "ForStmt":
                self.origin_guards.clear() # A loop body may invalidate facts before the next iteration.
                sequence = self.expr(stmt.seq, at + ".seq")
                if sequence.type in DICT_FAMILIES and dict_family_enabled(self.contract, sequence.type):
                    if sequence.type in SOURCE_ITEM_DICT_FAMILIES:
                        raise Unsupported(at, 'Item-key Dict iteration/keys escape is outside its Source scope')
                    if not arrays_enabled(self.contract):
                        raise Unsupported(at, 'Dict iteration needs the existing typed Array snapshot feature')
                    binding = dict_calls(sequence.type)['keys']
                    sequence = Value(binding['result'], 'call', [sequence], {'key': sequence.type + '::keys',
                        'receiver': True, 'binding': binding})
                view = self.contract.get("views", {}).get(sequence.type)
                import chess_protocol_policy
                chess_view=chess_protocol_policy.iteration_view(self,stmt,at,sequence)
                import card_counts_policy
                card_view=card_counts_policy.iteration_view(self,stmt,at,sequence)
                if card_view is not None:view=card_view
                array_iteration = arrays_enabled(self.contract) and sequence.type in ARRAY_FAMILIES
                if chess_view is not None:
                    view=chess_view
                elif (cell_literals_enabled(self.contract) and sequence.op == 'call' and
                        sequence.data.get('literal_cell_extent') and sequence.children[0].op == 'cell_literal_table'):
                    # gd_iter_seq(Int count) materializes Int0..count-1. Only
                    # this immutable literal-table bound is certified here.
                    sequence = sequence.children[0]
                    view = {'element': 'i64', 'length_cpp': 'h.rule_cell_table_size({view})',
                            'element_cpp': 'static_cast<I64>({index})'}
                elif sequence.type == 'i64':
                    import source_integer_iteration, ring_bridge_policy, evil_hat_source_policy
                    import tesla_source_policy
                    import card_chain_policy
                    import card_counts_policy
                    projected = card_counts_policy.integer_iteration(self,stmt,at,sequence)
                    if projected is None:
                        projected = card_chain_policy.integer_iteration(self, stmt, at, sequence)
                    if projected is None:
                        projected = tesla_source_policy.integer_iteration(self, stmt, at, sequence)
                    if projected is None:
                        projected = evil_hat_source_policy.integer_iteration(self, stmt, at, sequence)
                    if projected is not None:
                        sequence, view = projected
                    else:
                        view = ring_bridge_policy.integer_view(self, stmt, at)
                        if view is None:
                            view = source_integer_iteration.integer_view(self, stmt, at, sequence)
                elif sequence.type == 'effect_array':
                    import ring_bridge_policy
                    ring_bridge_policy.authorize(self, at)
                    view = {'element': 'effect_ref', 'ring_array_capture': True}
                elif array_iteration:
                    view = {'element': ARRAY_FAMILIES[sequence.type]}
                elif not view or view.get("iteration") != "snapshot_length" or view.get("immutable_elements") is not True:
                    raise Unsupported(at, "for-loop requires explicit immutable fixed-view/snapshot-length contract")
                previous = self.local_scope()
                reuse = stmt.var in self.locals
                if reuse and self.locals[stmt.var] != view["element"]:
                    raise Unsupported(at, "loop variable would change scalar/handle type")
                self.locals[stmt.var] = view["element"]
                previous_i64_depth = getattr(self, 'source_i64_loop_depth', 0)
                self.source_i64_loop_depth = previous_i64_depth + int(view.get('source_i64_sequence') is True)
                import cupcake_source_policy
                import rainbow_source_policy
                try:
                    with cupcake_source_policy.loop_scope(self,stmt,at,sequence):
                        with rainbow_source_policy.loop_scope(self,stmt,at,sequence):
                            with card_counts_policy.loop_scope(self,stmt,at,sequence):
                                with chess_protocol_policy.loop_scope(self,stmt,at,sequence):
                                    inner = self.statements(stmt.body, at + ".body", nested=True)
                finally:
                    self.source_i64_loop_depth = previous_i64_depth
                self.restore_scope(previous)
                result.append({"op": "for_array" if array_iteration else "for_view", "sequence": sequence, "name": stmt.var, "body": inner,
                               "view": view, "reuse_local": reuse})
            elif kind in ('BreakStmt', 'ContinueStmt'):
                import rainbow_source_policy
                import chess_protocol_policy
                if not chess_protocol_policy.authorize_control(self,stmt,at) and not rainbow_source_policy.authorize_control(self,stmt,at):
                    import cupcake_source_policy
                    if not cupcake_source_policy.authorize_control(self,stmt,at):
                        import ukulele_loop_policy
                        ukulele_loop_policy.authorize_control(self,stmt,at)
                        if not getattr(self, 'source_i64_loop_depth', 0):
                            raise Unsupported(at, 'loop control requires its certified Source I64 loop')
                result.append({'op': 'loop_control', 'kind': 'break' if kind == 'BreakStmt' else 'continue'})
            elif kind == 'WhileStmt':
                proof = self.require_source_while(stmt, at)
                self.origin_guards.clear()
                previous = self.local_scope()
                condition = self.truth_expr(stmt.cond, at + '.condition')
                # Existing control_depth rules reject unproved local tag/SSA
                # changes. New body locals and narrowing never escape a loop
                # that may execute zero times or survive its back edge.
                self.origin_guards.clear()
                import ukulele_loop_policy
                with ukulele_loop_policy.loop_control_scope(self,stmt,at,proof):
                    inner = self.statements(stmt.body, at + '.body', nested=True)
                self.restore_scope(previous)
                self.origin_guards.clear()
                result.append({'op': 'while', 'condition': condition, 'body': inner,
                               'source_loop': dict(proof)})
            elif kind == "MatchStmt":
                self.origin_guards.clear()
                selected = self.expr(stmt.expr, at + ".expr")
                if selected.type not in NUMERIC | set(IDENTITIES):
                    raise Unsupported(at, "match needs a scalar or explicit identity domain")
                previous, arms = self.local_scope(), []
                for arm_index, (patterns, branch) in enumerate(stmt.arms):
                    if not patterns and arm_index != len(stmt.arms) - 1:
                        raise Unsupported(at, "match wildcard must be last")
                    self.restore_scope(previous)
                    values = []
                    for pattern_index, pattern in enumerate(patterns):
                        location = f"{at}.arms[{arm_index}].patterns[{pattern_index}]"
                        if type(pattern).__name__ == "LitExpr" and pattern.kind == "null":
                            if selected.type not in IDENTITIES:
                                raise Unsupported(location, "null match requires explicit identity domain")
                            value = Value(selected.type, "constant", data=IDENTITIES[selected.type])
                        else:
                            value = self.expr(pattern, location)
                        if not (selected.type in NUMERIC and value.type in NUMERIC) and not (
                                selected.type in IDENTITIES and value.type == selected.type):
                            raise Unsupported(location, "match pattern domain differs from scrutinee")
                        values.append(value)
                    arms.append((values, self.statements(branch, f"{at}.arms[{arm_index}].body", nested=True)))
                self.restore_scope(previous)
                result.append({"op": "match", "selected": selected, "arms": arms})
            else:
                raise Unsupported(at, "statement not admitted:" + kind)
        if nested:
            self.control_depth -= 1
        return result

    def skip_source_dead_statement(self, stmt, path):
        # Generic lowering never assumes an unknown condition is false. Only a
        # leaf compiler with a separately validated public-CABI proof may prune.
        return False

    def lower(self, name):
        selected = self.program.method(self.owner, name)
        if selected is None or selected[0] != self.owner:
            raise Unsupported("$", "requested method is not owned by class")
        fn = selected[1]
        self.current_method = name
        hook = self.contract.get("entries", {}).get(self.owner + "::" + name)
        if hook is None and name in HOOKS:
            args, result = HOOKS[name]
            hook = {"args": args, "result": result}
        if hook is None:
            args = [ANNOTATIONS.get(p.type_ann) for p in fn.params]
            if any(arg is None for arg in args) or fn.ret_type not in ANNOTATIONS:
                raise Unsupported("$", "entry signature requires explicit typed contract")
            hook = {"args": args, "result": ANNOTATIONS[fn.ret_type]}
        if len(fn.params) != len(hook["args"]):
            raise Unsupported("$", "entry parameter count mismatch")
        self.locals = {param.name: typ for param, typ in zip(fn.params, hook["args"])}
        self.local_annotations = {param.name: ANNOTATIONS[param.type_ann] for param in fn.params if ANNOTATIONS.get(param.type_ann) in NUMERIC}
        self.local_ir_names.update(param.name for param in fn.params)
        self.local_ir_names.update(node.name for node, _, _ in F.walk(fn.body) if type(node).__name__ == 'VarStmt')
        body = self.statements(fn.body, "$.body")
        returns = []
        def collect(statements):
            for stmt in statements:
                if stmt["op"] == "return":
                    returns.append("void" if stmt["value"] is None else stmt["value"].type)
                elif stmt["op"] == "if":
                    for _, branch in stmt["branches"]:
                        collect(branch)
                    collect(stmt["else"])
                elif stmt["op"] in ("for_view", "for_array", 'while'):
                    collect(stmt["body"])
                elif stmt["op"] == "match":
                    for _, branch in stmt["arms"]:
                        collect(branch)
        collect(body)
        if any(ret != hook["result"] for ret in returns):
            raise Unsupported("$", "return type does not match entry contract")
        if hook["result"] != "void" and not returns:
            raise Unsupported("$", "nonvoid method has no return")
        def terminal(statements):
            if not statements:
                return False
            tail = statements[-1]
            return (tail["op"] == "return" or (tail["op"] == "if" and terminal(tail["else"]) and
                    all(terminal(branch) for _, branch in tail["branches"])) or
                    (tail["op"] == "match" and tail["arms"] and not tail["arms"][-1][0] and
                     all(terminal(branch) for _, branch in tail["arms"])))
        if hook["result"] != "void" and not terminal(body):
            raise Unsupported("$", "nonvoid method has an implicit-null path")
        return {"owner": self.owner, "name": name, "cpp_name": cpp_name(self.owner, name),
            "params": [{"name": p.name, "type": t} for p, t in zip(fn.params, hook["args"])], "result": hook["result"],
            "body": body, "fields": self.used_fields, "param_reads": self.param_reads}


CPP_TYPES = {"void": "void", "i64": "I64", "f64": "F64", "bool": "bool", "item": "EntityId",
             "character": "EntityId", "event": "EventId", "damage_result": "DamageId", "damage_source": "DamageId",
             "descriptor": "DescriptorRef", "emitter": "EntityId", "timer": "rule_timers::TimerId",
             'item_array': 'arrays::ItemArray', 'i64_array': 'arrays::IntArray'}
CPP_TYPES['thor_effect_source']='thor_sources::Ref'
CPP_TYPES['bewitchment_counts']='bewitchment::Counts'
CPP_TYPES['bewitchment_picks']='bewitchment::Picks'
CPP_TYPES['wand_buff_values']='static_v1::wand_source::Buffs'
CPP_TYPES.update(chess_cell_choice='chess_cells::CellChoice',chess_cells='chess_cells::Cells',chess_loop_range='chess_protocol::LoopRange',chess_affected_tiles='chess_protocol::AffectedTiles')
CPP_TYPES['card_descriptor_counts']='card_counts::Counts'
CPP_TYPES['strong_vampiric_fifo']='static_v1::strong_vampiric::Ref'
CPP_TYPES['i64_choice'] = 'I64Choice'
CPP_TYPES[EVOLVING_NUMERIC] = 'numeric_value::Value'
CPP_TYPES.update(item_dict='dicts::ItemDict', float_dict='dicts::FloatDict')
CPP_TYPES.update(item_index_dict='dicts::ItemIndexDict', item_bool_dict='dicts::ItemBoolDict')


def cpp_type(contract, typ):
    if typ in ('chess_cell_choice','chess_cells','chess_loop_range','chess_affected_tiles'):
        import chess_protocol_policy
        return chess_protocol_policy.cpp_schema(contract,typ)
    if typ=='card_descriptor_counts':
        import card_counts_policy
        return card_counts_policy.cpp_schema(contract)
    if typ=='wand_buff_values':
        import wand_source_policy as W
        proof=contract.get(W.POLICY,{})
        if (proof.get('enabled') is not True or proof.get('owner')!=W.OWNER or proof.get('field')!=W.FIELD or
                proof.get('family')!=W.FAMILY or proof.get('source_universe_sha256')!=W._STATIC['universe']):
            raise Unsupported('emit','private Wand C++ type requires exact enabled Source metadata')
    if typ=='strong_vampiric_fifo':
        import strong_vampiric_source_policy as V
        return V.cpp_schema(contract)
    if typ in ('bewitchment_counts','bewitchment_picks'):
        import bewitchment_policy
        # Emitters also receive internal canonical field overlays;the
        # Compiler authenticates the original user contract before those.
        proof=contract.get(bewitchment_policy.POLICY,{})
        if (proof.get('enabled') is not True or proof.get('source_universe_sha256')!=bewitchment_policy.UNIVERSE or
                proof.get('field')!=bewitchment_policy.FIELD or proof.get('families')!=[bewitchment_policy.COUNT,bewitchment_policy.PICKS]):
            raise Unsupported('emit','private Bewitchment value requires exact enabled Source policy')
        if typ==bewitchment_policy.PICKS and contract.get('views',{}).get(typ)!=bewitchment_policy.VIEW:
            raise Unsupported('emit','private picked-key value requires exact Source foreach view')
    if typ in DESCRIPTOR_COLLECTION_TYPES:
        import descriptor_collection_policy
        descriptor_collection_policy.require_schema(contract)
        return descriptor_collection_policy.TYPES[typ]
    if typ == 'type_counts_snapshot':
        policy = contract.get('type_count_snapshot', {})
        if (policy.get('enabled') is not True or policy.get('domain') != 'source_locked_local_type_count_enum_reads' or
                contract.get('views', {}).get(typ, {}).get('cpp') != 'static_v1::type_counts::Snapshot'):
            raise Unsupported('emit', 'type count snapshot C++ type requires its explicit fixed projection policy')
        return 'static_v1::type_counts::Snapshot'
    if typ in SOURCE_ITEM_DICT_FAMILIES:
        import source_item_dict_policy
        source_item_dict_policy.require_schema(contract)
    if typ in DICT_FAMILIES and not dict_family_enabled(contract, typ):
        raise Unsupported('emit', 'typed Dict C++ type requires explicit opt-in')
    if typ == EVOLVING_NUMERIC and not numeric_fields_enabled(contract):
        raise Unsupported('emit', 'two-tag numeric C++ type requires opt-in')
    if typ == 'i64_choice' and not i64_choice_enabled(contract):
        raise Unsupported('emit', 'choice C++ type needs the authenticated narrow contract')
    if typ == UNUSED_FORMAL_NULL:
        if not contract.get('unused_literal_null_formals'):
            raise Unsupported('emit', 'unused Null formal type needs its explicit Source contract')
        return 'std::nullptr_t'
    if typ in ARRAY_FAMILIES and not arrays_enabled(contract):
        raise Unsupported('emit', 'typed Array C++ type needs explicit opt-in')
    if typ in CPP_TYPES:
        return CPP_TYPES[typ]
    view = contract.get("views", {}).get(typ)
    if view and view.get("cpp"):
        return view["cpp"]
    raise Unsupported("emit", "unbound static C++ type:" + typ)


class CppEmitter:
    """ANF temporaries preserve left-to-right reads/calls and short-circuiting."""
    def __init__(self, contract):
        self.contract, self.counter = contract, 0
        self.base_fields = dict(contract.get('fields', {}))
        self.preserve_numeric = False

    def temp(self):
        self.counter += 1
        return "t" + str(self.counter)

    def expr(self, value, indent):
        op, typ = value.op, cpp_type(self.contract, value.type)
        if op == 'ring_empty':
            import ring_bridge_policy
            if self.contract.get(ring_bridge_policy.POLICY, {}).get('enabled') is not True or value.type not in ('effect_array', 'effect_map'):
                raise Unsupported('emit', 'Ring fresh header needs its exact field policy')
            factory = 'rule_ring_effect_array_empty' if value.type == 'effect_array' else 'rule_ring_effect_map_empty'
            result = self.temp()
            return [indent + f'const {typ} {result} = h.{factory}();'], result
        if op == 'ternary':
            lines, condition = self.expr(value.children[0], indent)
            target = self.temp()
            # Typed assignment in both arms preserves the exact result tag.
            # In particular no C++ ?: arithmetic promotion or eager ANF of an
            # untaken branch is allowed,including its calls/conversions/RNG.
            lines.append(indent + f'{typ} {target};')
            lines.append(indent + f'if (numeric::truth({condition})) {{')
            code, selected = self.expr(value.children[1], indent + '    ')
            lines.extend(code); lines.append(indent + f'    {target} = {selected};')
            lines.append(indent + '} else {')
            code, selected = self.expr(value.children[2], indent + '    ')
            lines.extend(code); lines.append(indent + f'    {target} = {selected};')
            lines.append(indent + '}')
            return lines, target
        if op in ('dict_empty', 'dict_null'):
            target = self.temp()
            factory = DICT_FACTORIES[value.type]
            text = '{}' if op == 'dict_null' else 'h.' + factory + '()'
            return [indent + f'const {typ} {target} = {text};'], target
        if op == 'dict_write':
            # Match source index-set receiver/key temporaries. Evaluate RHS
            # before the LIVE lookup so a nested mutation is not overwritten
            # using an old value captured before the nested call.
            lines, args = [], []
            for child in value.children:
                code, arg = self.expr(child, indent)
                lines.extend(code);args.append(arg)
            receiver, key, rhs = args
            operation = value.data['operator']
            if operation is not None:
                current, updated = self.temp(), self.temp()
                lines.append(indent + f'const F64 {current} = h.rule_dict_lookup({receiver}, {key});')
                name = {'+': 'add', '-': 'sub'}[operation]
                lines.append(indent + f'const F64 {updated} = numeric::{name}({current}, {rhs});')
                rhs = updated
            lines.append(indent + f'h.rule_dict_set({receiver}, {key}, {rhs});')
            return lines, None
        if op == 'unused_literal_null':
            if value.type != UNUSED_FORMAL_NULL:
                raise Unsupported('emit', 'unused literal Null has no ordinary value domain')
            target = self.temp()
            return [indent + f'const std::nullptr_t {target} = nullptr;'], target
        if op == 'void_sequence':
            if value.type != 'void' or any(child.type != 'void' for child in value.children):
                raise Unsupported('emit', 'ordered fanout sequence cannot transport a dynamic value')
            lines = []
            for child in value.children:
                code, _ = self.expr(child, indent)
                lines.extend(code)
            return lines, None
        if op in ('cell_literal', 'cell_literal_table'):
            lines, rows = [], value.data if op == 'cell_literal_table' else [value.data]
            names = []
            for row in rows:
                name = self.temp()
                cells = ', '.join('{F64{' + repr(x) + '}, F64{' + repr(y) + '}}' for x, y in row)
                lines.append(indent + f'static constexpr static_v1::CellF64 {name}[] = {{{cells}}};')
                names.append((name, len(row)))
            target = self.temp()
            if op == 'cell_literal':
                name, count = names[0]
                lines.append(indent + f'const {typ} {target}{{{name}, {count}}};')
            else:
                table = self.temp()
                entries = ', '.join('{' + name + ', ' + str(count) + '}' for name, count in names)
                lines.append(indent + f'static constexpr static_v1::CellView {table}[] = {{{entries}}};')
                lines.append(indent + f'const {typ} {target}{{{table}, {len(names)}}};')
            return lines, target
        if op in ('descriptor_collection_null', 'descriptor_collection_literal'):
            if op == 'descriptor_collection_null':
                target = self.temp()
                return [indent + f'const {typ} {target}{{}};'], target
            # Actual Source braced initializer evaluates keys/elements (and
            # inert literal-true values) in order before making a fresh header.
            lines, elements = [], []
            for child in value.children:
                code, element = self.expr(child, indent)
                lines.extend(code); elements.append(element)
            target = self.temp()
            array = value.type == 'descriptor_array'
            factory = 'rule_descriptor_array_empty' if array else 'rule_descriptor_set_empty'
            append = 'rule_descriptor_array_append' if array else 'rule_descriptor_set_insert'
            lines.append(indent + f'const {typ} {target} = h.{factory}();')
            lines.extend(indent + f'h.{append}({target}, {element});' for element in elements)
            return lines, target
        if op in ('array_null', 'array_literal', 'array_copy_view'):
            if op == 'array_null':
                target = self.temp()
                return [indent + f'const {typ} {target}{{}};'], target
            # Source Array initializer-list operands finish before allocation.
            lines, elements = [], []
            for child in value.children:
                code, element = self.expr(child, indent)
                lines.extend(code); elements.append(element)
            target = self.temp()
            factory = 'rule_item_array_empty' if value.type == 'item_array' else 'rule_int_array_empty'
            construction = 'h.rule_array_copy_int_view(' + elements[0] + ')' if op == 'array_copy_view' else 'h.' + factory + '()'
            lines.append(indent + f'const {typ} {target} = {construction};')
            if op == 'array_literal':
                lines.extend(indent + 'h.rule_array_append(' + target + ', ' + element + ');' for element in elements)
            return lines, target
        if op == "literal":
            text = ("true" if value.data else "false") if value.type == "bool" else ("I64{" + str(value.data) + "}" if value.type == "i64" else "F64{" + repr(float(value.data)) + "}")
        elif op == "local":
            text = "v_" + value.data
        elif op == "self":
            text = "self"
        elif op == "field":
            text = self.contract["fields"][value.data]["cpp"]
        elif op == "constant":
            text = value.data
        elif op.startswith("param_"):
            key = value.data
            pattern = self.contract.get(op)
            if pattern is None:
                raise Unsupported("emit", "missing typed parameter binding:" + op)
            token = self.contract.get("param_keys", {}).get(str(key), identifier(str(key)))
            text = pattern.format(index=key, key=token, self="self")
        elif op in ("unary", "cast", "binary", "call", 'number_wrap'):
            lines, args = [], [None] * len(value.children)
            order = [0] if op == 'binary' and value.data in ('and', 'or') else evaluation_indices(value)
            for index in order:
                child = value.children[index]
                if child.op == "null_selector":
                    if op != "call":
                        raise Unsupported("emit", "null selector outside a source-bound call")
                    continue
                previous_preservation = self.preserve_numeric
                if op == 'call' and value.data.get('preserve_tail_arguments') and (not value.data['receiver'] or index != 0):
                    self.preserve_numeric = True
                if op == 'call' and index in value.data.get('preserve_argument_indices', []):
                    self.preserve_numeric = True
                code, arg = self.expr(child, indent)
                self.preserve_numeric = previous_preservation
                lines.extend(code)
                args[index] = arg
            if op == "binary" and value.data in ("and", "or"):
                target = self.temp()
                lines.append(indent + f"bool {target} = numeric::truth({args[0]});")
                lines.append(indent + f"if ({'' if value.data == 'and' else '!'}{target}) {{")
                code, right = self.expr(value.children[1], indent + "    ")
                lines.extend(code)
                lines.append(indent + f"    {target} = numeric::truth({right});")
                lines.append(indent + "}")
                return lines, target
            numeric_namespace = 'numeric_value' if any(child.type == EVOLVING_NUMERIC for child in value.children) else 'numeric'
            if op == 'number_wrap':
                factory = {'i64': 'from_int', 'f64': 'from_float'}[value.children[0].type]
                text = f'numeric_value::Value::{factory}({args[0]})'
            elif op == "cast":
                conversion = {"i64": "as_int", "f64": "as_float", "bool": "truth"}[value.type]
                text = f"{numeric_namespace}::{conversion}({args[0]})"
            elif op == "unary":
                text = (f"(!{numeric_namespace}::truth({args[0]}))" if value.data == "not" else
                        f"(~{args[0]})" if value.data == "~" else f"{numeric_namespace}::{'neg' if value.data == '-' else 'pos'}({args[0]})")
            elif op == "binary":
                left, right = args
                names = {"+": "add", "-": "sub", "*": "mul", "/": "div", "%": "mod", "==": "eq", "!=": "eq",
                         "<": "lt", "<=": "le", ">": "gt", ">=": "ge"}
                text = f"{numeric_namespace}::{names[value.data]}({left}, {right})" if value.data in names else f"({left} {value.data} {right})"
                if value.data == "!=":
                    text = "(!" + text + ")"
            else:
                bindings = {"self": "self"}
                start = 1 if value.data["receiver"] else 0
                if start:
                    bindings["recv"] = args[0]
                bindings.update({"arg" + str(i): arg for i, arg in enumerate(args[start:])})
                text = value.data["binding"]["cpp"].format(**bindings)
            if value.type == "void":
                return lines + [indent + text + ";"], None
            target = self.temp()
            qualifier = 'volatile' if self.preserve_numeric and value.type in NUMERIC else 'const'
            return lines + [indent + f"{qualifier} {typ} {target} = {text};"], target
        else:
            raise Unsupported("emit", "unknown IR op:" + op)
        target = self.temp()
        qualifier = 'volatile' if self.preserve_numeric and value.type in NUMERIC else 'const'
        return [indent + f"{qualifier} {typ} {target} = {text};"], target

    def statements(self, body, indent="    "):
        lines = []
        for stmt in body:
            op = stmt["op"]
            if op in ("eval", "return", "let", "assign"):
                previous_preservation = self.preserve_numeric
                self.preserve_numeric |= stmt.get('numeric_phase_change', False)
                code, value = self.expr(stmt["value"], indent) if stmt["value"] is not None else ([], None)
                self.preserve_numeric = previous_preservation
                lines.extend(code)
                if op == "return":
                    lines.append(indent + ("return;" if value is None else "return " + value + ";"))
                elif op == "let":
                    qualifier = 'volatile ' if stmt.get('numeric_phase_change') else ''
                    lines.append(indent + qualifier + cpp_type(self.contract, stmt["value"].type) + " v_" + stmt["name"] + " = " + value + ";")
                elif op == "assign":
                    target = stmt["target"]
                    lvalue = "v_" + target.data if target.op == "local" else self.contract["fields"][target.data]["cpp"]
                    lines.append(indent + lvalue + " = " + value + ";")
            elif op == "if":
                def branch(index, depth):
                    if index == len(stmt["branches"]):
                        return self.statements(stmt["else"], depth)
                    cond, body = stmt["branches"][index]
                    code, value = self.expr(cond, depth)
                    return code + [depth + f"if (numeric::truth({value})) {{"] + self.statements(body, depth + "    ") + \
                        [depth + "} else {"] + branch(index + 1, depth + "    ") + [depth + "}"]
                lines.extend(branch(0, indent))
            elif op in ("for_view", 'for_array'):
                code, sequence = self.expr(stmt["sequence"], indent)
                lines.extend(code)
                bound, index = self.temp(), self.temp()
                view = stmt["view"]
                if op == 'for_array':
                    captured = self.temp()
                    lines.append(indent + f'const auto {captured} = h.rule_array_capture({sequence});')
                    length = captured + '.length'
                    element = f'arrays::captured_at_assume_in_range({captured}, {index})'
                    index_type = 'std::uint32_t'
                elif view.get('chess_array_capture') is True:
                    captured = self.temp()
                    lines.append(indent + f'const auto {captured} = h.rule_chess_cells_capture({sequence});')
                    length = captured + '.length'
                    element = f'chess_cells::captured_at_assume_in_range({captured}, {index})'
                    index_type = 'std::uint32_t'
                elif view.get('ring_array_capture') is True:
                    captured = self.temp()
                    lines.append(indent + f'const auto {captured} = h.rule_ring_effect_array_capture({sequence});')
                    length = captured + '.length'
                    element = f'ring_effects::captured_at_assume_in_range({captured}, {index})'
                    index_type = 'std::uint32_t'
                elif view.get('source_i64_sequence') is True:
                    # Frozen gd_iter_seq(Int): capture the original signed n;
                    # i=0; i<n naturally makes every nonpositive n empty.
                    length, element, index_type = sequence, index, 'I64'
                else:
                    length = view.get("length_cpp", "{view}.size()").format(view=sequence)
                    element = view.get("element_cpp", "{view}[{index}]").format(view=sequence, index=index)
                    index_type = 'std::size_t'
                lines += [indent + f"const {index_type} {bound} = {length};",
                    indent + f"for ({index_type} {index} = 0; {index} < {bound}; ++{index}) {{"]
                declaration = "" if stmt["reuse_local"] else cpp_type(self.contract, view["element"]) + " "
                lines.append(indent + "    " + declaration + "v_" + stmt["name"] + " = " + element + ";")
                lines.extend(self.statements(stmt["body"], indent + "    "))
                lines.append(indent + "}")
            elif op == 'loop_control':
                if stmt['kind'] not in ('break', 'continue'):
                    raise Unsupported('CPP loop control', 'unknown control operation')
                lines.append(indent + stmt['kind'] + ';')
            elif op == 'while':
                # ALL condition ANF is inside,including every live field read,
                # conversion and call. Do not hoist even its first evaluation.
                lines.append(indent + 'while (true) {')
                code, condition = self.expr(stmt['condition'], indent + '    ')
                lines.extend(code)
                lines.append(indent + f'    if (!numeric::truth({condition})) break;')
                lines.extend(self.statements(stmt['body'], indent + '    '))
                lines.append(indent + '}')
            elif op == "compound_assign":
                target = stmt["target"]
                lvalue = "v_" + target.data if target.op == "local" else self.contract["fields"][target.data]["cpp"]
                reference, previous = self.temp(), self.temp()
                lines += [indent + f"auto& {reference} = {lvalue};",
                          indent + f"const {cpp_type(self.contract, target.type)} {previous} = {reference};"]
                code, right = self.expr(stmt["value"], indent)
                lines.extend(code)
                operation = {"+": "add", "-": "sub", "*": "mul", "/": "div", "%": "mod"}.get(stmt["operator"])
                numeric_namespace = 'numeric_value' if EVOLVING_NUMERIC in (target.type, stmt['value'].type) else 'numeric'
                value = f"({previous} | {right})" if stmt['operator'] == '|' else f"{numeric_namespace}::{operation}({previous}, {right})"
                if stmt.get('coerce'):
                    conversion = {'i64': 'as_int', 'f64': 'as_float', 'bool': 'truth'}[stmt['coerce']]
                    value = f'{numeric_namespace}::{conversion}({value})'
                elif target.type == EVOLVING_NUMERIC and numeric_result(target.type, stmt['value'].type) == 'f64':
                    value = f'numeric_value::Value::from_float({value})'
                lines.append(indent + f"{reference} = {value};")
            elif op == 'property_assign':
                # The saved ID has battle lifetime; do not hold a pool member
                # reference across nested RHS calls that can grow the pool.
                code, receiver = self.expr(stmt['receiver'], indent)
                lines.extend(code)
                previous = None
                if stmt['operator'] is not None:
                    previous = self.temp()
                    getter = stmt['binding']['cpp'].format(recv=receiver, self='self')
                    lines.append(indent + f"const {cpp_type(self.contract,stmt['type'])} {previous} = {getter};")
                code, right = self.expr(stmt['value'], indent)
                lines.extend(code)
                if stmt['operator'] is not None:
                    operation = {'+':'add','-':'sub','*':'mul','/':'div','%':'mod'}[stmt['operator']]
                    computed = self.temp()
                    typ = 'i64' if stmt['type'] == stmt['value'].type == 'i64' else 'f64'
                    lines.append(indent + f"const {cpp_type(self.contract,typ)} {computed} = numeric::{operation}({previous}, {right});")
                    right = computed
                setter = stmt['binding']['write']['cpp'].format(recv=receiver,value=right,self='self')
                lines.append(indent + setter + ';')
            elif op == "match":
                # Frozen CppEmitter: one copied scrutinee,ordered gd_eq tests,
                # || short-circuit within an arm,first matched arm only.
                lines.append(indent + "{")
                code, selected = self.expr(stmt["selected"], indent + "    ")
                lines.extend(code)
                def arm(index, depth):
                    if index == len(stmt["arms"]):
                        return []
                    patterns, body = stmt["arms"][index]
                    if not patterns:
                        return self.statements(body, depth)
                    matched = self.temp()
                    result = [depth + f"bool {matched} = false;"]
                    for pattern in patterns:
                        result.append(depth + f"if (!{matched}) {{")
                        code, value = self.expr(pattern, depth + "    ")
                        result.extend(code)
                        comparison = f"numeric::eq({selected}, {value})" if stmt["selected"].type in NUMERIC else f"({selected} == {value})"
                        result.extend([depth + f"    {matched} = {comparison};", depth + "}"])
                    result += [depth + f"if ({matched}) {{"] + self.statements(body, depth + "    ")
                    result += [depth + "} else {"] + arm(index + 1, depth + "    ") + [depth + "}"]
                    return result
                lines.extend(arm(0, indent + "    "))
                lines.append(indent + "}")
        return lines

    def method(self, ir):
        # Field spelling is leaf-specialized. Keep the source-qualified key in
        # IR while selecting its declaring piece + actual leaf composite here.
        self.contract = dict(self.contract, fields={**self.base_fields, **ir.get('fields', {})})
        self.preserve_numeric = ir.get('preserve_source_fp', False)
        args = ["Host& h", "EntityId self"] + \
            [cpp_type(self.contract, p["type"]) + " v_" + p["name"] for p in ir["params"]]
        lines = ["template<class Host>", f"inline {cpp_type(self.contract, ir['result'])} {ir['cpp_name']}({', '.join(args)}) {{"]
        return "\n".join(lines + self.statements(ir["body"]) + ["}", ""])


def normalize_contract(contract):
    """Mechanical typed-slot spelling only;no inferred runtime field semantics."""
    contract = copy.deepcopy(contract)
    validate_i64_choice_contract(contract)
    validate_source_item_classes_contract(contract)
    validate_item_array_more_contract(contract)
    for key, field in contract.get("fields", {}).items():
        if field.get('type') in DICT_FAMILIES and (
                not dict_family_enabled(contract, field['type']) or key not in contract[
                    'source_item_dict_policy' if field['type'] in SOURCE_ITEM_DICT_FAMILIES else 'typed_dicts'].get('fields', {})):
            raise Unsupported(key, 'typed Dict field needs its explicit Source family policy')
        if field.get('type') == EVOLVING_NUMERIC and (
                not numeric_fields_enabled(contract) or key not in contract['numeric_evolution'].get('fields', {})):
            raise Unsupported(key, 'two-tag field needs its explicit Source policy')
        if "cpp" in field:
            continue
        if field.get("storage") == "base":
            token = field["field_id"]
            if not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", token):
                raise ValueError("invalid Field token:" + key)
            field["cpp"] = "h.template field<Field::" + token + ">(self)"
        elif field.get("storage") == "rule":
            state, member = field["state"], field["member"]
            if not all(re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", token) for token in (state, member)):
                raise ValueError("invalid rule-state token:" + key)
            field["cpp"] = "h.template rule<" + state + ">(self)." + member
        else:
            raise ValueError("field needs base/rule static storage:" + key)
    return contract


def storage_schema(contract):
    base, states = {}, {}
    for key, field in contract.get("fields", {}).items():
        typ = cpp_type(contract, field["type"])
        if field.get("storage") == "base":
            token = field["field_id"]
            if token in base and base[token] != typ:
                raise ValueError("conflicting Field trait:" + key)
            base[token] = typ
        elif field.get("storage") == "rule":
            state = states.setdefault(field["state"], {})
            name = field["member"]
            row = (typ, field.get("initial_cpp"))
            if name in state and state[name] != row:
                raise ValueError("conflicting rule state:" + key)
            state[name] = row
    lines = []
    if base:
        lines += ["namespace static_v1 {", "enum class Field : std::uint16_t { " + ", ".join(base) + " };",
                  "template<Field> struct FieldTraits;"]
        lines += [f"template<> struct FieldTraits<Field::{name}> {{ using type = {typ}; }};" for name, typ in base.items()]
        lines += ["}"]
    lines += ["namespace static_v1::generated {"]
    for name, fields in states.items():
        lines.append("struct " + name + " {")
        for member, (typ, initial) in fields.items():
            # No automatic whole-capacity clearing or fabricated nullable→zero
            # conversion. Contract/assembly owns every initial field write.
            lines.append("    " + typ + " " + member + (" = " + initial if initial is not None else "") + ";")
        lines.append("};")
    lines += ["}"]
    return "\n".join(lines)


def dispatch_manifest(program, methods):
    """Static method table input;unsupported entries remain cold-entry rejects."""
    compiled = {(row["owner"], row["name"]): row for row in methods}
    runtime = json.loads(F.RUNTIME.read_bytes())
    result = []
    for item_id, (name, item) in enumerate(runtime["items"].items()):
        key = item["script"].removeprefix("res://")
        hooks = {}
        for hook in HOOKS:
            target = program.method(key, hook)
            owner = target[0] if target else None
            ir = compiled.get((owner, hook))
            hooks[hook] = {"owner": owner, "cpp_name": ir["cpp_name"] if ir else None,
                           "status": "typed_method" if ir else "requires_base_or_callback_closure" if target else "absent"}
        result.append({"item_id": item_id, "name": name, "script": key, "hooks": hooks})
    return result


def dispatch_cpp(program, methods):
    """Readonly typed method pointers;no reflective dispatch or hot fallback.

    These are NOT an item admission table. Assembly must reject every kind not
    present in a separately verified closed-item set before a battle starts.
    """
    manifest = dispatch_manifest(program, methods)
    indexed = {row["cpp_name"]: row for row in methods}
    lines = ["// Method-level tables only;closed-item entry validation is mandatory."]
    for hook, (args, result) in HOOKS.items():
        entries = []
        for item in manifest:
            name = item["hooks"][hook]["cpp_name"]
            ir = indexed.get(name)
            if ir and ([p["type"] for p in ir["params"]] != args or ir["result"] != result):
                raise ValueError("hook signature changed:" + hook)
            entries.append("&" + name + "<Host>" if name else "nullptr")
        if not any(value != "nullptr" for value in entries):
            continue
        typ = "Fn_" + hook
        parameters = ["Host&", "EntityId"] + [CPP_TYPES[arg] for arg in args]
        lines += [f"template<class Host> using {typ} = {CPP_TYPES[result]}(*)({', '.join(parameters)});",
                  f"template<class Host> inline constexpr std::array<{typ}<Host>, {len(entries)}> table_{hook} = {{"]
        lines += ["    " + ", ".join(entries[i:i + 8]) + "," for i in range(0, len(entries), 8)]
        lines.append("};")
    return "\n".join(lines)


def field_candidates(program, *, contract=None, owner_scope=None):
    """Infer scalar/explicit TimerId candidates; these are not write proofs.

    This is layout input,not proof that a field can be read before ready. A
    A configured, source-bound timer factory supplies only its candidate type;
    actual argument/default/callback closure is checked by Compiler. A
    conflicting unannotated write keeps the field unlowerable rather than
    introducing a dynamic union/tag into the battle loop. An optional owner
    scope limits declarations/writers, not the Program used to resolve source
    names. Compiler supplies the actual leaf lineage; the default remains the
    all-source diagnostic inventory.
    """
    candidates = {}
    owners = set(program.classes) if owner_scope is None else set(owner_scope)
    if not owners <= program.classes.keys():
        raise Unsupported('field_candidates', 'unknown field candidate owner scope')
    evolving_fields = numeric_field_policy(program, contract or {}, owners)
    dict_fields = dict_field_policy(program, contract or {}, owners)
    descriptor_fields = descriptor_collection_fields(program, contract or {}, owners)
    import ring_bridge_policy
    ring_fields = ring_bridge_policy.field_policy(program, contract or {}, owners)
    timer_factories = (contract or {}).get('timer_factories', {})
    for owner, info in program.classes.items():
        if owner not in owners:
            continue
        for var in info.decl.vars:
            key = owner + "::" + var.name
            annotation = ANNOTATIONS.get(var.type_ann)
            initial = var.init
            literal_type = ({"int": "i64", "float": "f64", "bool": "bool"}.get(initial.kind)
                            if type(initial).__name__ == "LitExpr" else None)
            candidates[key] = {"owner": owner, "field": var.name, "annotation": annotation,
                "types": set([annotation or literal_type]) - {None}, "initial_ast": F.serialize(initial),
                "requires_lifecycle_initialization_proof": annotation is None and
                    (initial is None or (type(initial).__name__ == "LitExpr" and initial.kind == "null"))}
    for _ in range(3):
        # Only this private fields map is augmented. Bindings and the rest of
        # the source-bound contract are read-only during candidate lowering.
        inference_contract = dict(contract or {})
        inference_contract['fields'] = dict(inference_contract.get('fields', {}))
        inference_contract.setdefault('fields', {}).update({key: dict(inference_contract.get('fields', {}).get(key, {}),
            type=next(iter(row['types']))) for key, row in candidates.items() if len(row['types']) == 1})
        changed = False
        for owner, info in program.classes.items():
            if owner not in owners:
                continue
            fields = program.fields(owner)
            for fn in info.decl.funcs:
                lowerer = Lowerer(program, owner, inference_contract)
                hook_args = HOOKS.get(fn.name, ([], "void"))[0]
                lowerer.locals = {param.name: ANNOTATIONS.get(param.type_ann) or (hook_args[i] if i < len(hook_args) else None)
                                  for i, param in enumerate(fn.params)}
                lowerer.locals = {key: value for key, value in lowerer.locals.items() if value is not None}
                signature = (contract or {}).get('helper_signatures', {}).get(owner + '::' + fn.name)
                if signature:
                    lowerer.locals.update({param.name: typ for param, typ in zip(fn.params, signature['args'])})
                def body(statements):
                    nonlocal changed
                    for node in statements:
                        kind = type(node).__name__
                        try:
                            if kind == 'VarStmt' and node.init is not None:
                                value = lowerer.expr(node.init, '$candidate.local')
                                lowerer.locals[node.name] = ANNOTATIONS.get(node.type_ann) or value.type
                            elif kind == 'ExprStmt' and arrays_enabled(contract or {}) and type(node.expr).__name__ == 'CallExpr':
                                call = node.expr
                                if (type(call.callee).__name__ == 'AttrExpr' and call.callee.attr in ('append', 'push_back') and
                                        type(call.callee.recv).__name__ == 'IdentExpr' and len(call.args) == 1 and
                                        call.callee.recv.name in fields and call.callee.recv.name not in lowerer.locals):
                                    declaring, decl = fields[call.callee.recv.name]
                                    element = lowerer.expr(call.args[0], '$candidate.array_element').type
                                    family = next((family for family, typ in ARRAY_FAMILIES.items() if typ == element), None)
                                    row = candidates[declaring + '::' + decl.name]
                                    if family and row['annotation'] is None and family not in row['types']:
                                        row['types'].add(family); changed = True
                            elif kind == 'AssignStmt' and node.op == '=':
                                name = node.target.name if type(node.target).__name__ == 'IdentExpr' else (
                                    node.target.attr if type(node.target).__name__ == 'AttrExpr' and
                                    F.symbol_path(node.target.recv) == 'self' else None)
                                if name in fields and name not in lowerer.locals:
                                    target_owner, decl = fields[name]
                                    row = candidates[target_owner + '::' + decl.name]
                                    if row['annotation'] is None:
                                        factory = None
                                        if type(node.val).__name__ == 'CallExpr':
                                            callee = node.val.callee
                                            called = callee.name if type(callee).__name__ == 'IdentExpr' else (
                                                callee.attr if type(callee).__name__ == 'AttrExpr' and
                                                F.symbol_path(callee.recv) == 'self' else None)
                                            target = program.method(owner, called) if called else None
                                            factory = timer_factories.get(target[0] + '::' + target[1].name) if target else None
                                        fresh = (arrays_enabled(contract or {}) and type(node.val).__name__ == 'CallExpr' and
                                                 'static::' + F.symbol_path(node.val.callee) in (contract or {}).get('typed_arrays', {}).get('fresh_enum_producers', []))
                                        typ = 'i64_array' if fresh else factory['result'] if factory else lowerer.expr(node.val, '$candidate.write').type
                                        if typ in NUMERIC | set(IDENTITIES) | (set(ARRAY_FAMILIES) if arrays_enabled(contract or {}) else set()) and typ not in row['types']:
                                            row['types'].add(typ)
                                            changed = True
                        except Unsupported:
                            pass # Candidate only; actual reachable expressions must still lower.
                        previous = dict(lowerer.locals)
                        if kind == 'IfStmt':
                            for _, branch in node.branches:
                                lowerer.locals = dict(previous); body(branch)
                            lowerer.locals = dict(previous); body(node.else_body)
                        elif kind == 'ForStmt':
                            try:
                                sequence = lowerer.expr(node.seq, '$candidate.sequence')
                                view = (contract or {}).get('views', {}).get(sequence.type, {})
                                if sequence.type in ARRAY_FAMILIES and arrays_enabled(contract or {}):
                                    lowerer.locals[node.var] = ARRAY_FAMILIES[sequence.type]; body(node.body)
                                elif view.get('iteration') == 'snapshot_length' and view.get('immutable_elements') is True:
                                    lowerer.locals[node.var] = view['element']; body(node.body)
                            except Unsupported:
                                pass
                        elif kind == 'MatchStmt':
                            for _, branch in node.arms:
                                lowerer.locals = dict(previous); body(branch)
                        lowerer.locals = previous
                body(fn.body)
        if not changed:
            break
    result = []
    for row in candidates.values():
        row = dict(row, types=sorted(row["types"]))
        key = row['owner'] + '::' + row['field']
        import thor_source_policy
        thor=(thor_source_policy.field_candidate(program,contract,key)
              if (contract or {}).get(thor_source_policy.POLICY,{}).get('enabled') is True else None)
        import bewitchment_policy
        bew=(bewitchment_policy.field_candidate(program,contract,key)
             if (contract or {}).get(bewitchment_policy.POLICY,{}).get('enabled') is True else None)
        import serpent_mana_stack_policy
        serpent=(serpent_mana_stack_policy.field_candidate(program,contract,key)
                 if (contract or {}).get(serpent_mana_stack_policy.POLICY,{}).get('enabled') is True else None)
        import laboratory_policy
        lab=(laboratory_policy.field_candidate(program,contract,key)
             if (contract or {}).get(laboratory_policy.POLICY,{}).get('enabled') is True else None)
        import prismatic_source_policy
        prism=(prismatic_source_policy.field_candidate(program,contract,key)
               if (contract or {}).get(prismatic_source_policy.POLICY,{}).get('enabled') is True else None)
        import ultima_source_policy
        ultima=(ultima_source_policy.field_candidate(program,contract,key)
                if (contract or {}).get(ultima_source_policy.POLICY,{}).get('enabled') is True else None)
        import wand_source_policy
        import strong_vampiric_source_policy
        private=None
        for source_policy in (wand_source_policy,strong_vampiric_source_policy):
            if (contract or {}).get(source_policy.POLICY,{}).get('enabled') is True:
                private=source_policy.field_candidate(program,contract,key)
                if private is not None:break
        import card_chain_policy
        card=(card_chain_policy.field_candidate(program,contract,key)
              if (contract or {}).get(card_chain_policy.POLICY,{}).get('enabled') is True else None)
        import chess_source_policy
        chess=(chess_source_policy.field_candidate(program,contract,key)
               if (contract or {}).get(chess_source_policy.POLICY,{}).get('enabled') is True else None)
        if chess is not None:
            if set(row['types'])-{chess['inferred_type']}:
                raise Unsupported(key,'Chess field has conflicting Source writes')
            row.update(chess);row['conflicting_scalar_types']=False
        elif card is not None:
            if set(row['types'])-{card['inferred_type']}:
                raise Unsupported(key,'Card protocol field has conflicting Source writes')
            row.update(card);row['conflicting_scalar_types']=False
        elif private is not None:
            if set(row['types'])-{source_policy.FAMILY}:
                raise Unsupported(key,'private Source storage has a conflicting inferred write')
            row.update(private);row['conflicting_scalar_types']=False
        elif ultima is not None:
            if set(row['types'])-{ultima_source_policy.FAMILY}:
                raise Unsupported(key,'private Ultima Snapshot has a conflicting inferred write')
            row.update(ultima);row['conflicting_scalar_types']=False
        elif prism is not None:
            if set(row['types'])-{prismatic_source_policy.FAMILY}:
                raise Unsupported(key,'private Prismatic Snapshot has a conflicting inferred write')
            row.update(prism);row['conflicting_scalar_types']=False
        elif lab is not None:
            if set(row['types'])-{laboratory_policy.FAMILY}:
                raise Unsupported(key,'private Laboratory Snapshot has a conflicting inferred write')
            row.update(lab);row['conflicting_scalar_types']=False
        elif serpent is not None:
            if set(row['types'])-{'i64'}:
                raise Unsupported(key,'private Serpent depth has a conflicting inferred scalar write')
            row.update(serpent);row['conflicting_scalar_types']=False
        elif bew is not None:
            if set(row['types'])-{bewitchment_policy.COUNT}:
                raise Unsupported(key,'private Bewitchment count candidate has a conflicting write')
            row.update(bew);row['conflicting_scalar_types']=False
        elif thor is not None:
            if set(row['types'])-{thor_source_policy.FAMILY}:
                raise Unsupported(key,'private Thor Source candidate has a conflicting write')
            row.update(thor);row['conflicting_scalar_types']=False
        elif key in ring_fields:
            family = ring_fields[key]['family']
            if set(row['types']) - {family}:
                raise Unsupported(key, 'Ring field candidate has a conflicting Source tag')
            row['types'] = [family]
            row['inferred_type'] = family
            row['conflicting_scalar_types'] = False
            row['requires_lifecycle_initialization_proof'] = False
        elif key in descriptor_fields:
            family = descriptor_fields[key]['family']
            if set(row['types']) - {family}:
                raise Unsupported(key, 'descriptor cache candidate has an incompatible write type')
            row['types'] = [family]
            row['inferred_type'] = family
            row['conflicting_scalar_types'] = False
            row['descriptor_collection_policy'] = True
        elif key in dict_fields:
            family = dict_fields[key]['family']
            if set(row['types']) - {family}:
                raise Unsupported(key, 'Dict field candidate has a conflicting whole-field write')
            row['types'] = [family]
            row['inferred_type'] = family
            row['conflicting_scalar_types'] = False
            row['requires_lifecycle_initialization_proof'] = False
            row['typed_dict_policy'] = True
        elif key in evolving_fields:
            if set(row['types']) - {'i64', 'f64'}:
                raise Unsupported(key, 'two-tag field candidate has a non-Int/Float write')
            # This explicit Source policy selects a representation, not proof
            # that every reachable writer lowered. Layout retains that duty.
            row['observed_candidate_types'] = row['types']
            row['types'] = ['i64', 'f64']
            row['numeric_evolution'] = True
            row['inferred_type'] = EVOLVING_NUMERIC
            row['conflicting_scalar_types'] = False
        else:
            row["inferred_type"] = row["types"][0] if len(row["types"]) == 1 else None
            row["conflicting_scalar_types"] = len(row["types"]) > 1
        result.append(row)
    return result


def analyze(program, contract):
    contract = normalize_contract(contract)
    methods, blocked, emitted = [], [], []
    for owner, info in program.classes.items():
        if not owner.startswith("gd_core_items/"):
            continue
        for fn in info.decl.funcs:
            if fn.name not in HOOKS and owner + "::" + fn.name not in contract.get("entries", {}):
                continue
            try:
                ir = Lowerer(program, owner, contract).lower(fn.name)
                cpp = CppEmitter(contract).method(ir)
                methods.append(ir)
                emitted.append(cpp)
            except Unsupported as error:
                blocked.append({"owner": owner, "method": fn.name, "node_path": error.path, "reason": error.reason})
    report = {"schema_version": 1, "scope": "method-level typed pass only;not whole item or lifecycle acceptance",
              "recipe_sha256": program.identities["recipe_sha256"], "runtime_sha256": F.sha(F.RUNTIME.read_bytes()),
              "supported_methods": [F.serialize(method) for method in methods], "blocked_methods": blocked,
              "dispatch_manifest": dispatch_manifest(program, methods), "closed_item_ids": [],
              "field_candidates": field_candidates(program),
              "closure_blocker": "Host/base lifecycle,all callbacks and entry-kind closure must be verified before selecting corpus cases",
              "dynamic_runtime_fallback": False, "battle_correctness_checked": False}
    includes = contract.get("includes", ["../runtime/types.hpp", "../runtime/numeric.hpp"])
    header = "#pragma once\n#include <array>\n#include <cstddef>\n" + "".join('#include "' + path + '"\n' for path in includes) + storage_schema(contract) + \
        "\nnamespace static_v1::generated {\n" + "\n".join(emitted) + dispatch_cpp(program, methods) + "\n}\n"
    return report, header


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contract", required=True)
    parser.add_argument("--report", required=True)
    parser.add_argument("--header", required=True)
    args = parser.parse_args()
    contract = json.loads(Path(args.contract).read_bytes())
    report, header = analyze(F.load_program(), contract)
    report["contract_sha256"] = F.sha(Path(args.contract).read_bytes())
    for path, text in ((args.report, json.dumps(report, indent=2, allow_nan=False)), (args.header, header)):
        with Path(path).open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(text + "\n")


if __name__ == "__main__":
    main()
