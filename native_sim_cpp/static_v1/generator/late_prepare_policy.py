"""Exact Wolpertinger/ShinyMantle/PoisonSpear ready->prepare proofs.

This module changes only proof IR copies. It never initializes a Source Null,
changes generated code, or declares a general virtual getter readonly.
"""
from __future__ import annotations

import copy
import dataclasses
import json
from pathlib import Path

import frontend as F
import typed_pass as T

LEAF = 'gd_core_items/Wolpertinger.gd'
FIELD = LEAF + '::staminaRegenPerBuff'
SHINY = 'gd_core_items/Exclusive/ShinyMantle.gd'
SHINY_FIELD = SHINY + '::manaNeeded'
POISON = 'gd_core_items/Exclusive/PoisonSpear.gd'
POISON_FIELD = POISON + '::blockRemoval'
POISON_PATCH_KEYS = ('gd_core/CoreItem.gd::getAffectedItems',)
POISON_FUNCTION_MARKERS = {
    'void rule_base_prepare(EntityId self)',
    'I64 rule_num_affected_items(EntityId self,I64 color=0)',
    'arrays::ItemArray rule_base_affected_items(EntityId self,I64 color=0)',
    'I64 rule_query_empty_affected(EntityId self,I64 color=0)',
    'template<class Host> Status prepare_items(Host& h)',
    'template<class Host> Status activate_begin(Host& h)',
    'arrays::ItemArray rule_affected_items(EntityId self,I64 color=0)',
    'arrays::Result<arrays::ItemArray> rule_fresh_affected_items(EntityId self,unsigned color)',
    'void rule_behavior_damage(EntityId self,damage::Behavior behavior,DamageId result)',
    'template<class Host> Status prepare_common_item(Host& h, EntityId id)',
    'gd::GdVal Gd__gd_core_items__Exclusive__PoisonSpear::fn_onPrepare(',
    'gd::GdVal Gd__gd_core_items__Exclusive__PoisonSpear::fn_onPreDealDamage_late(',
}
SECTION = 'late_prepare_initialization'
PATCH_KEYS = tuple('gd_core/CoreItem.gd::' + n for n in
                   ('character', 'addSpeed', 'getNumAffectedItems', 'getAffectedItems'))


def digest(value):
    return F.sha(json.dumps(value, sort_keys=True, separators=(',', ':')).encode())


def fail(message):
    raise T.Unsupported(LEAF, 'late prepare Source policy: ' + message)


def _check(condition, message):
    if not condition:
        fail(message)


def implementation_fragment(root, row):
    text = (root / row['path']).read_bytes().decode('utf8')
    begin, end = row['begin'], row['end']
    _check(text.count(begin) == 1, 'implementation begin is not unique:' + begin)
    first = text.index(begin)
    if end == '\n':
        last = text.index('\n', first) + 1
    else:
        _check(text.count(end) == 1, 'implementation end is not unique:' + end)
        last = text.index(end, first)
    return text[first:last]


def authenticate(program, contract, leaf):
    """Return the enabled exact policy; absence is the original ready behavior."""
    policy = contract.get(SECTION)
    if policy and policy.get('enabled') and leaf == SHINY:
        return authenticate_shiny(program, contract, policy.get('leaves', {}).get(SHINY))
    if policy and policy.get('enabled') and leaf == POISON:
        return authenticate_poison(program, contract, policy.get('leaves', {}).get(POISON))
    if not policy or not policy.get('enabled') or leaf != LEAF:
        return None
    _check(policy.get('leaf') == LEAF and policy.get('deferred_fields') == [FIELD],
           'only the one Wolpertinger field is admitted')
    _check(policy.get('schema_version') == 1, 'unknown schema')
    _check({k: program.identities.get(k) for k in policy['input_identity']} ==
           policy['input_identity'], 'recipe/parser/reference identity changed')
    _check(program.lineage(leaf) == policy['lineage'], 'leaf lineage changed')
    for source, expected in policy['sources'].items():
        _check(F.sha(program.sources[source].encode()) == expected,
               'effective Source changed:' + source)
    for key, expected in policy['source_methods'].items():
        owner, name = key.rsplit('::', 1)
        target = program.method(owner, name)
        _check(target is not None and target[0] == owner and
               digest(F.serialize(target[1])) == expected, 'method AST changed:' + key)
    field_owner, field = program.fields(leaf)['staminaRegenPerBuff']
    _check(field_owner == leaf and digest(F.serialize(field)) == policy['field_ast_sha256'],
           'Source Null declaration changed')
    _check(digest([F.serialize(fn) for fn in program.classes[leaf].decl.funcs]) ==
           policy['complete_leaf_methods_sha256'], 'provider/reader/entry inventory changed')
    # Qualified Host bindings are authenticated, including the absence of a
    # virtual character dispatch. A changed implementation cannot inherit proof.
    for table, rows in policy['contract_bindings'].items():
        for key, expected in rows.items():
            _check(digest(contract.get(table, {}).get(key)) == expected,
                   'Host binding changed:' + key)
    for row in policy['frozen_cpp']:
        _check(F.sha((F.ROOT / row['path']).read_bytes()) == row['sha256'],
               'frozen CPP changed:' + row['path'])
    for row in policy['implementation_fragments']:
        _check(F.sha(implementation_fragment(F.ROOT, row).encode()) == row['sha256'],
               'proof implementation changed:' + row['begin'])
    # All real Item.hasType implementations are fixed pure membership readers.
    actual = sorted(owner + '::hasType' for owner, info in program.classes.items()
                    if 'gd_core/CoreItem.gd' in program.lineage(owner) and
                    any(fn.name == 'hasType' for fn in info.decl.funcs))
    _check(actual == policy['item_has_type_owners'], 'new virtual hasType override')
    for table in ('calls', 'attributes', 'literal_calls', 'literal_methods'):
        for key, binding in contract.get(table, {}).items():
            # No opaque Host atom is allowed to stand for the sole reader.
            _check(not key.endswith('::onBuffChanged') and
                   'staminaRegenPerBuff' not in json.dumps(binding),
                   'external Host access to the deferred field/reader')
    return policy


def authenticate_poison(program, contract, policy):
    """Only the actual PoisonSpear provider and late-damage reader are admitted."""
    if policy is None:
        return None
    def check(condition, message):
        if not condition:
            raise T.Unsupported(POISON, 'late prepare Source policy: ' + message)
    check(policy.get('schema_version') == 1 and policy.get('leaf') == POISON and
          policy.get('deferred_fields') == [POISON_FIELD], 'only PoisonSpear blockRemoval is admitted')
    check(digest(program.identities.get('sources')) == policy.get('source_universe_sha256'),
          'frozen Source universe changed')
    check({key: program.identities.get(key) for key in policy['input_identity']} == policy['input_identity'],
          'recipe/parser/reference identity changed')
    check(program.lineage(POISON) == policy['lineage'], 'leaf lineage changed')
    check(F.sha(program.sources[POISON].encode()) == policy['effective_source_sha256'], 'effective Source changed')
    check(digest([F.serialize(fn) for fn in program.classes[POISON].decl.funcs]) ==
          policy['complete_leaf_methods_sha256'], 'provider/reader/entry inventory changed')
    owner, field = program.fields(POISON)['blockRemoval']
    check(owner == POISON and field.init is None and digest(F.serialize(field)) == policy['field_ast_sha256'],
          'Source Null declaration changed')
    check(program.method(POISON, 'getAffectedItems')[0] == 'gd_core/CoreItem.gd',
          'affected getter override changed')
    actual_has_type = sorted(owner + '::hasType' for owner, info in program.classes.items()
        if 'gd_core/CoreItem.gd' in program.lineage(owner) and any(fn.name == 'hasType' for fn in info.decl.funcs))
    check(actual_has_type == policy['item_has_type_owners'], 'virtual hasType inventory changed')
    for key, expected in policy['source_methods'].items():
        owner, name = key.rsplit('::', 1)
        target = program.method(owner, name)
        check(target is not None and target[0] == owner and digest(F.serialize(target[1])) == expected,
              'method AST changed:' + key)
    for table, rows in policy['contract_bindings'].items():
        for key, expected in rows.items():
            check(digest(contract.get(table, {}).get(key)) == expected, 'Host binding changed:' + key)
    check(set(policy['contract_bindings'].get('calls', {})) == {
        'gd_core/CoreItem.gd::getAffectedItems', 'gd_core/CoreItem.gd::getNumAffectedItems',
        'gd_core/CoreItem.gd::getNumEmptyAffectedCells'}, 'actual query binding inventory changed')
    for row in policy['frozen_cpp']:
        check(F.sha((F.ROOT / row['path']).read_bytes()) == row['sha256'], 'frozen CPP changed:' + row['path'])
    for row in policy['implementation_fragments']:
        check(F.sha(implementation_fragment(F.ROOT, row).encode()) == row['sha256'],
              'proof implementation changed:' + row['begin'])
    from source_identifier_projection import cpp_function
    check(len(policy['implementation_functions']) == len(POISON_FUNCTION_MARKERS) and
          {row['begin'] for row in policy['implementation_functions']} == POISON_FUNCTION_MARKERS,
          'actual preparation/getter/damage boundary inventory changed')
    for row in policy['implementation_functions']:
        check(F.sha(cpp_function(row['path'], row['begin']).encode()) == row['function_sha256'],
              'proof function changed:' + row['begin'])
    for table in ('calls', 'attributes', 'literal_calls', 'literal_methods'):
        for key, binding in contract.get(table, {}).items():
            check(not key.endswith('::onPreDealDamage_late') and 'blockRemoval' not in json.dumps(binding),
                  'external Host access to deferred field/reader')
    return policy


def authenticate_shiny(program, contract, policy):
    """One exact Null provider; only the qualified character getter is patched."""
    if policy is None:
        return None
    def check(condition, message):
        if not condition:
            raise T.Unsupported(SHINY, 'late prepare Source policy: ' + message)
    check(policy.get('schema_version') == 1 and policy.get('leaf') == SHINY and
          policy.get('deferred_fields') == [SHINY_FIELD], 'only ShinyMantle manaNeeded is admitted')
    check(digest(program.identities.get('sources')) == policy.get('source_universe_sha256'),
          'frozen Source universe changed')
    check({key: program.identities.get(key) for key in policy['input_identity']} == policy['input_identity'],
          'recipe/parser/reference identity changed')
    check(program.lineage(SHINY) == policy['lineage'], 'leaf lineage changed')
    check(F.sha(program.sources[SHINY].encode()) == policy['effective_source_sha256'], 'effective Source changed')
    check(digest([F.serialize(fn) for fn in program.classes[SHINY].decl.funcs]) ==
          policy['complete_leaf_methods_sha256'], 'provider/reader/entry inventory changed')
    owner, field = program.fields(SHINY)['manaNeeded']
    check(owner == SHINY and field.init is None and digest(F.serialize(field)) == policy['field_ast_sha256'],
          'Source Null declaration changed')
    for key, expected in policy['source_methods'].items():
        owner, name = key.rsplit('::', 1)
        target = program.method(owner, name)
        check(target is not None and target[0] == owner and digest(F.serialize(target[1])) == expected,
              'method AST changed:' + key)
    for row in policy['frozen_cpp']:
        check(F.sha((F.ROOT / row['path']).read_bytes()) == row['sha256'], 'frozen CPP changed:' + row['path'])
    check(program.method(SHINY, 'character')[0] == 'gd_core/CoreItem.gd', 'character override changed')
    check(digest(contract['calls'].get('gd_core/CoreItem.gd::character')) == policy['character_binding_sha256'],
          'Host character binding changed')
    for row in policy['implementation_fragments']:
        check(F.sha(implementation_fragment(F.ROOT, row).encode()) == row['sha256'],
              'proof implementation changed:' + row['begin'])
    for table in ('calls', 'attributes', 'literal_calls', 'literal_methods'):
        for key, binding in contract.get(table, {}).items():
            check(not key.endswith('::onInvuStarted') and 'manaNeeded' not in json.dumps(binding),
                  'external Host access to deferred field/reader')
    return policy


@dataclasses.dataclass
class ProofInputs:
    ready: object
    methods: list
    prepare: dict
    resolve_entry: object
    callbacks: dict
    deferred_fields: tuple
    audit: dict


def proof_inputs(program, contract, leaf, ready, methods, resolve_entry, *, prepare,
                 callbacks=None):
    """Build a leaf-local proof graph, preserving every real dispatch and effect.

    The Compiler must compile the genuine onPrepare and all its dependencies
    before calling this function. Missing entries fail rather than becoming a
    fabricated optional/null method.
    """
    policy = authenticate(program, contract, leaf)
    _check(policy is not None, 'exact policy is not enabled for this leaf')
    deferred_fields = tuple(policy['deferred_fields'])
    patch_keys = (PATCH_KEYS if leaf == LEAF else POISON_PATCH_KEYS if leaf == POISON else
                  ('gd_core/CoreItem.gd::character',))
    originals = [ir for ir in methods if ir.get('leaf') == leaf]
    index = {ir['cpp_name']: ir for ir in originals}
    _check(len(index) == len(originals), 'duplicate leaf IR identity')
    for ir, name in ((ready, '_readyInit'), (prepare, 'onPrepare')):
        _check(ir is not None and ir.get('leaf') == leaf and ir.get('name') == name and
               ir.get('owner') == leaf and ir.get('cpp_name') in index and
               index[ir['cpp_name']] is ir, 'not the compiled actual ' + name)
    cloned = copy.deepcopy(originals)
    copied = {ir['cpp_name']: ir for ir in cloned}
    patched = {}

    def visit(value):
        if isinstance(value, T.Value):
            if value.op == 'call' and value.data.get('key') in patch_keys:
                key = value.data['key']
                binding = value.data['binding']
                rows = contract['calls'][key]
                rows = rows if isinstance(rows, list) else [rows]
                _check(binding in rows, 'IR binding differs from authenticated Host:' + key)
                # This metadata means ONLY no synchronous Bus emission for the
                # exact Source-locked leaf chain. In particular retain dispatches,
                # mutation facts, argument order, FP and all original runtime work.
                value.data['binding'] = dict(binding, emits_signals=[])
                patched[key] = patched.get(key, 0) + 1
            for child in value.children:
                visit(child)
        elif isinstance(value, dict):
            for child in value.values():
                visit(child)
        elif isinstance(value, (list, tuple)):
            for child in value:
                visit(child)

    for ir in cloned:
        visit(ir['body'])

    def resolved(name):
        target = resolve_entry(name)
        _check(target is not None and target.get('leaf') == leaf and
               target.get('cpp_name') in copied, 'missing precompiled real entry:' + name)
        return copied[target['cpp_name']]

    callbacks = {key: copy.deepcopy(row) for key, row in (callbacks or {}).items()
                 if row.get('leaf', leaf) == leaf}
    audit = {'policy_sha256': digest(policy), 'leaf': leaf,
             'deferred_fields': list(deferred_fields), 'metadata_patch_counts': patched,
             'proof_only': True, 'runtime_initialization_added': False,
             'native_admission': False,
             'sequence': ['ready', 'prepare_with_ready_listeners',
                          'repeat_prepare_with_initialized_field_and_live_listeners']}
    return ProofInputs(copied[ready['cpp_name']], cloned, copied[prepare['cpp_name']],
                       resolved, callbacks, deferred_fields, audit)
