"""Mechanical Card field getters for the normal Compiler's accepted layouts.

Append ``emit(...)[0]`` inside static_v1::generated, after scalar declarations.
No Source method, layout, initializer or policy factory is run here. The
Compiler must have authenticated the enabled policy before calling this seam.
Ordinary non-Card items need no Card tables; their entries remain nullptr.
"""
import copy
import hashlib
import json

import frontend as F
import typed_pass as T
import card_chain_policy as P


def _fail(message):
    raise T.Unsupported('card_chain_tables', message)


def _allowed(contract, extensions, authorize_common_leaf, program):
    allowed = {name: set(row['allowed_leaves'])
               for name, row in P.FIELD_TABLES.items()}
    if not extensions:
        return allowed, []
    if not callable(authorize_common_leaf):
        _fail('field-table extensions require an explicit Source authorizer')
    authorized = set()
    for name, leaves in extensions.items():
        if name not in ('cardFieldDeck', 'cardFieldPosition'):
            _fail('only the two common Card tables may be extended:' + str(name))
        if not isinstance(leaves, (list, tuple)) or any(type(x) is not str for x in leaves):
            _fail('extension leaves must be explicit Source class names')
        if len(set(leaves)) != len(leaves):
            _fail('duplicate extension leaf:' + name)
        for leaf in leaves:
            if leaf not in program.classes or P.CARD not in program.lineage(leaf):
                _fail('extension is not an actual Card Source leaf:' + leaf)
            if leaf not in authorized:
                # No import of a future policy. Root supplies its exact guard.
                if authorize_common_leaf(program, contract, leaf) is not True:
                    _fail('extension Source authorization did not return True:' + leaf)
                authorized.add(leaf)
            allowed[name].add(leaf)
    if allowed['cardFieldDeck'] != allowed['cardFieldPosition']:
        _fail('an authorized Card needs both common field tables')
    return allowed, sorted(authorized)


def _binding(program, compiler, scalar_plan, leaf, key, result):
    owner, name = key.rsplit('::', 1)
    declaration = program.fields(leaf).get(name)
    if declaration is None or declaration[0] != owner or declaration[1].name != name:
        _fail('field does not resolve to the original declaring owner:' + leaf + ':' + key)
    choices = []
    leaf_plan = compiler.scalar_plans.get(leaf)
    for label, plan in (('compiler.scalar_plans', leaf_plan), ('final_scalar_plan', scalar_plan)):
        if plan is None or leaf not in plan.leaves:
            continue
        bindings = plan._bindings(leaf)
        if key not in bindings:
            continue
        field = plan.fields.get(key)
        if field is None or field.owner != owner or field.name != name or field.type != result:
            _fail('layout field disagrees with the actual Source declaration:' + leaf + ':' + key)
        binding = bindings[key]
        if binding.get('type') != result or binding.get('storage') != 'rule':
            _fail('getter requires the canonical generated scalar binding:' + leaf + ':' + key)
        if binding.get('state') != field.state or binding.get('member') != field.member:
            _fail('getter storage disagrees with its accepted layout:' + leaf + ':' + key)
        if binding.get('leaf_tag') != plan.leaves[leaf].tag or not binding.get('cpp'):
            _fail('getter lacks the actual most-derived scalar leaf binding:' + leaf + ':' + key)
        choices.append((label, binding))
    if not choices:
        _fail('closed family leaf has no accepted field binding:' + leaf + ':' + key)
    first = choices[0][1]
    if any(binding != first for _, binding in choices[1:]):
        _fail('leaf and final scalar plans disagree:' + leaf + ':' + key)
    return copy.deepcopy(first), [label for label, _ in choices]


def emit(program, compiler, scalar_plan, items, contract, *,
         field_table_extensions=None, authorize_common_leaf=None):
    """Return ``(header, evidence)``; never create a success stub.

    Optional extensions are exact leaf lists for the two common Card tables.
    Root's authorizer must validate the additional enabled policy and return
    the actual Bool True. This file does not depend on an unfinished extension.
    """
    if compiler.program is not program:
        _fail('Compiler and getter builder must use the same Program')
    raw = F.RUNTIME.read_bytes()
    registry = list(json.loads(raw)['items'].values())
    rows = {}
    for row in items:
        kind = row.get('item_id')
        if type(kind) is not int or not 0 <= kind < len(registry) or kind in rows:
            _fail('invalid or duplicate selected item kind')
        leaf = registry[kind]['script'].removeprefix('res://')
        if row.get('script') != leaf or leaf not in program.classes:
            _fail('selected kind/Source identity disagrees with the actual registry')
        if not isinstance(row.get('blocked'), list):
            _fail('selected item must carry its actual blocked list')
        rows[kind] = row
    enabled = contract.get(P.POLICY, {}).get('enabled') is True
    if enabled and contract[P.POLICY].get('canonical_field_tables') != P.FIELD_TABLES:
        _fail('enabled proof has a different canonical field-table schema')
    if not enabled and field_table_extensions:
        _fail('extensions cannot enable a missing/off base policy')
    allowed, authorized = _allowed(contract, field_table_extensions,
                                   authorize_common_leaf, program)
    actual_cards = {kind for kind, row in enumerate(registry)
                    if row['script'].removeprefix('res://') in program.classes and
                    P.CARD in program.lineage(row['script'].removeprefix('res://'))}
    closed_cards = sorted(kind for kind in actual_cards if kind in rows and not rows[kind]['blocked'])
    for kind in closed_cards:
        leaf = rows[kind]['script']
        if not enabled or leaf not in allowed['cardFieldDeck']:
            _fail('closed Card is outside the authenticated getter domain:' + leaf)
        entries = rows[kind].get('entries', {})
        if any(not isinstance(entries.get(name), str) or not entries[name] for name in P.ENTRIES):
            _fail('closed Card lacks an actual generated Source method table:' + leaf)
        if authorized and (not isinstance(entries.get('cardRevealEffect'), str) or not entries['cardRevealEffect']):
            _fail('closed Card lacks the actual generated reveal Source table:' + leaf)
    if authorized:
        for row in rows.values():
            if row['script'] == P.DECK and not row['blocked']:
                entry = row.get('entries', {}).get('cardCountDuplicates')
                if not isinstance(entry, str) or not entry:
                    _fail('closed Deck lacks the actual generated prefix-count Source table')
    lines, table_evidence = [], {}
    for table, schema in P.FIELD_TABLES.items():
        values = ['nullptr'] * len(registry)
        getters, emitted = [], {}
        key, result = schema['source_field'], schema['result']
        cpp_result = T.cpp_type(contract, result)
        for kind in sorted(rows):
            row, leaf = rows[kind], rows[kind]['script']
            if not enabled or row['blocked'] or leaf not in allowed[table]:
                continue
            binding, sources = _binding(program, compiler, scalar_plan, leaf, key, result)
            function = T.cpp_name(leaf, 'canonical_' + table)
            overlay = dict(contract)
            overlay['fields'] = dict(contract.get('fields', {}))
            overlay['fields'][key] = binding
            emitter = T.CppEmitter(overlay)
            body, value = emitter.expr(T.Value(result, 'field', data=key), '    ')
            if value is None:
                _fail('actual field emitter produced no return value:' + key)
            definition = '\n'.join([
                'template<class Host>',
                f'inline {cpp_result} {function}(Host& h, EntityId self) {{',
                *body, '    return ' + value + ';', '}'])
            if leaf in emitted and emitted[leaf] != definition:
                _fail('one Source leaf acquired conflicting getter bodies:' + leaf)
            if leaf not in emitted:
                lines.append(definition)
                emitted[leaf] = definition
            values[kind] = '&' + function + '<Host>'
            getters.append({'item_id': kind, 'leaf': leaf, 'source_field': key,
                            'declaring_owner': key.rsplit('::', 1)[0], 'result': result,
                            'binding': binding, 'binding_sources': sources,
                            'cpp_name': function, 'normal_field_emitter_lines': body,
                            'normal_field_emitter_result': value,
                            'function_sha256': hashlib.sha256(definition.encode()).hexdigest()})
        token = T.identifier(table)
        lines.append(f'template<class Host> using CardField_{token} = {cpp_result}(*)(Host&, EntityId);')
        lines.append(f'template<class Host> inline constexpr std::array<CardField_{token}<Host>, {len(values)}> dispatch_{token} = {{')
        lines.extend('    ' + ', '.join(values[i:i + 8]) + ',' for i in range(0, len(values), 8))
        lines.append('};')
        table_evidence[table] = {'source_field': key, 'result': result,
                                 'allowed_leaves': sorted(allowed[table]),
                                 'nonnull_kinds': [r['item_id'] for r in getters],
                                 'getters': getters, 'entries': values}
    header = '\n'.join(lines) + '\n'
    return header, {'schema_version': 1, 'enabled': enabled,
                    'scope': 'canonical accepted scalar-field getter tables;no Source method or storage mirror',
                    'registry_sha256': hashlib.sha256(raw).hexdigest(), 'table_length': len(registry),
                    'header_sha256': hashlib.sha256(header.encode()).hexdigest(),
                    'actual_card_kinds': sorted(actual_cards), 'closed_card_kinds': closed_cards,
                    'authorized_extension_leaves': authorized,
                    'cold_gate': 'Ordinary non-Card items need no Card tables. Each actual Card requires body_closed plus all three Source entries and both common getters. With the authorized B extension, every closed Card also needs its Source reveal entry and closed Deck needs the prefix-count Source entry;unclosed/nonfamily slots are nullptr,never success stubs.',
                    'tables': table_evidence, 'native_passed': False}


build = emit
