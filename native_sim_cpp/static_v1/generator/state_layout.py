"""Typed numeric/object-identity layout; not battle acceptance.

Source: frozen gd_to_cpp.py:39-55,1097-1105,1450-1465,1669-1680.
init_fields calls its base, then initializes own non-const fields in declaration
order. Numeric annotations coerce initializers/assignments; unannotated absent
initializers are Null. A physical zeroed POD payload is never a Null proof.

Integration: plan_layout(program, {wire_kind: leaf}, selected_qualified_fields,
candidates=typed_pass.field_candidates(program), contract=host_contract).
Emit declarations/storage once, merge bindings(leaf, proofs=...) per specialized
method, and invoke initialization_cpp at the actual object init_fields point.
Ready caches remain fields; no read is rewritten into a live parameter getter.
Identity domains have separate typed Null sentinels, never numeric zero.
An identity cache may remain Null after ready; it is not a live getter.
The legacy Scalar* symbol names are ABI spelling.
This module neither changes the existing compiler nor runs a native tool.
"""
from __future__ import annotations
import copy
import dataclasses
import hashlib
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import fullbody_truth_policy

SCALAR_TYPES = frozenset(('bool', 'i64', 'f64'))
RING_STORED_TYPES = frozenset(('effect_array', 'effect_map'))
STORED_TYPES = SCALAR_TYPES | frozenset(T.IDENTITIES) | frozenset(T.ARRAY_FAMILIES) | frozenset(T.DICT_FAMILIES) | T.DESCRIPTOR_COLLECTION_TYPES | {T.EVOLVING_NUMERIC} | RING_STORED_TYPES | {'bewitchment_counts','type_counts_snapshot'}
STORED_TYPES=STORED_TYPES | {'wand_buff_values','strong_vampiric_fifo','chess_cells'}
NO_LAYOUT = 65535
UNKNOWN_KIND = 65534
SAFE_READY_ATOMS = frozenset(('gd_core/CoreItem.gd::_readyInit', 'gd_core_items/Item.gd::_readyInit',
                              'gd_core_items/Bag.gd::_readyInit'))


def token(prefix, key):
    return prefix + '_' + T.identifier(Path(key.split('::')[0]).stem) + '_' + hashlib.sha256(key.encode()).hexdigest()[:10]


def field_key(owner, name):
    return owner + '::' + name


def _declaration_index(program):
    return {field_key(owner, decl.name): (owner, decl)
            for owner, info in program.classes.items() for decl in info.decl.vars}


class PlanningContext:
    """One Compiler's fixed Program/contract universe, never a layout cache.

    Program declarations and normalized nested contract rows are read-only for
    this context's lifetime. Every plan still checks its own selected fields,
    candidates, type hints, Source policies and initializer/lifecycle results.
    The private input snapshot detects accidental same-object contract edits;
    another Program or equal-but-distinct contract cannot borrow this context.
    """
    def __init__(self, program, contract=None):
        self._program, self._input_contract = program, contract
        self._input_snapshot = copy.deepcopy(contract)
        self._normalized_contract = T.normalize_contract(contract or {})
        self._declarations = _declaration_index(program)
        self._source_results = {}

    def _inputs(self, program, contract):
        if program is not self._program or contract is not self._input_contract:
            raise T.Unsupported('layout', 'planning context belongs to a different Program/contract')
        if contract != self._input_snapshot:
            raise T.Unsupported('layout', 'planning context input contract changed')
        return self._declarations, self._normalized_contract


    def _source_result(self, function, program, contract, *arguments):
        # plan_layout first authenticates the original caller through _inputs.
        # Its normalized snapshot is private and read-only. Helper identity is
        # part of the key, so a module reload cannot reuse an older function.
        if program is not self._program or contract is not self._normalized_contract:
            raise T.Unsupported('layout', 'Source helper cache belongs to another planning context')
        key = (function, arguments)
        if key not in self._source_results:
            # Publish only after the real Source policy returns successfully.
            self._source_results[key] = copy.deepcopy(function(program, contract, *arguments))
        return copy.deepcopy(self._source_results[key])


def _fields_overlay(contract, fields):
    # InitializerLowerer/CppEmitter only read contract bindings. Copy the two
    # maps we change;keep all other normalized nested rows shared and read-only.
    overlay = dict(contract)
    overlay['fields'] = dict(contract.get('fields', {}))
    overlay['fields'].update(fields)
    return overlay


def proof_key(key, kind):
    return key + '#' + kind


@dataclasses.dataclass(frozen=True)
class Obligation:
    field: str
    kind: str
    reason: str

    @property
    def key(self):
        return proof_key(self.field, self.kind)


@dataclasses.dataclass
class ScalarField:
    key: str
    owner: str
    name: str
    type: str
    state: str
    member: str
    initial_kind: str
    initial_value: T.Value | None
    obligations: tuple[Obligation, ...]


@dataclasses.dataclass(frozen=True)
class LeafLayout:
    leaf: str
    tag: str
    composite: str
    fields: tuple[str, ...]
    owners: tuple[str, ...]
    kinds: tuple[int, ...]


class InitializerLowerer(T.Lowerer):
    """Constants are expressions, not mutable slots in Program.fields()."""
    def __init__(self, program, owner, contract, constants=None):
        super().__init__(program, owner, contract, phase="init_fields")
        self.constants = set() if constants is None else constants

    def expr(self, node, path):
        if type(node).__name__ == 'IdentExpr' and node.name in self.fields:
            owner, decl = self.fields[node.name]
            if decl.is_const:
                key = field_key(owner, decl.name)
                if key in self.constants or decl.init is None:
                    raise T.Unsupported(path, 'cyclic/null scalar constant:' + key)
                self.constants.add(key)
                try:
                    value = InitializerLowerer(self.program, owner, self.contract, self.constants).expr(decl.init, path)
                    annotation = T.ANNOTATIONS.get(decl.type_ann)
                    if annotation and annotation != value.type:
                        if annotation not in SCALAR_TYPES or value.type not in SCALAR_TYPES:
                            raise T.Unsupported(path, 'non-scalar constant coercion')
                        value = T.Value(annotation, 'cast', [value])
                    return value
                finally:
                    self.constants.remove(key)
        if type(node).__name__ == 'LitExpr':
            if node.kind == 'float' and not math.isfinite(node.val):
                raise T.Unsupported(path, 'nonfinite scalar initializer')
            if node.kind == 'int' and not -2**63 <= node.val < 2**63:
                raise T.Unsupported(path, 'initializer integer outside I64')
        return super().expr(node, path)


def values(value):
    yield value
    for child in value.children:
        yield from values(child)


def prove_ready(plan, leaf, ready, methods, resolve_entry, *, callbacks=None, prepare=None, deferred_fields=()):
    """Leaf-local assignment and possible live-listener data flow.

    Registration itself does not invoke a callback. Later synchronous emissions
    inspect only already-registered callbacks, with the CURRENT assigned set.
    Branches intersect assignments and union possible registrations; loops use
    a registration fixed point, including a possible second iteration. Unknown
    nonreadonly Host effects remain closed before source Null caches are ready.

    The optional ready->prepare chain is NOT an admission policy. Its caller
    must authenticate the exact deferred fields/provider/reader reachability
    against Source. No Source Null is assigned a numeric default here.
    """
    fields = set(plan.leaves[leaf].fields)
    initialized = {key for key in fields if plan.fields[key].initial_value is not None}
    deferred = set(deferred_fields)
    if prepare is None and deferred:
        raise T.Unsupported(leaf, 'deferred scalar fields need an explicit prepare IR proof')
    if prepare is not None and not deferred:
        raise T.Unsupported(leaf, 'prepare scalar proof needs explicit Source-certified deferred fields')
    if deferred - fields or any(plan.fields[key].initial_value is not None for key in deferred):
        raise T.Unsupported(leaf, 'deferred fields must be selected Source-Null scalar slots')
    if any(row.kind == 'initializer_phase' for row in plan.obligations(leaf)):
        raise T.Unsupported(leaf, 'automatic scalar initializer phase is unsupported')
    index = {ir['cpp_name']: ir for ir in methods if ir['leaf'] == leaf}
    callbacks, active = callbacks or {}, set()
    phase = 'ready'

    def expression(value, assigned, listeners):
        if value is None:
            return
        if phase == 'ready' and value.op == 'call' and value.data['binding'].get('forbidden_during_ready') is True:
            raise T.Unsupported(value.data['key'], 'Prepare-only callback fanout is outside the ready proof domain')
        if value.op == 'binary' and value.data in ('and', 'or'):
            expression(value.children[0], assigned, listeners)
            possible = set(listeners)
            expression(value.children[1], set(assigned), possible)
            listeners.update(possible)
            return
        if value.op == 'ternary':
            expression(value.children[0], assigned, listeners)
            yes_assigned,no_assigned=set(assigned),set(assigned)
            yes_listeners,no_listeners=set(listeners),set(listeners)
            expression(value.children[1], yes_assigned, yes_listeners)
            expression(value.children[2], no_assigned, no_listeners)
            assigned.clear()
            assigned.update(yes_assigned & no_assigned)
            listeners.update(yes_listeners | no_listeners)
            return
        for position in T.evaluation_indices(value):
            expression(value.children[position], assigned, listeners)
        if value.op == 'field' and value.data in fields and value.data not in assigned:
            raise T.Unsupported(value.data, phase + ' path reads source Null before assignment:' + leaf)
        if value.op != 'call':
            return
        callee = value.data.get('callee_cpp')
        if callee:
            written, registered = method(index[callee], assigned, listeners)
            assigned.update(written)
            listeners.update(registered)
            return
        key, binding = value.data['key'], value.data['binding']
        if 'registers_callback' in binding:
            if binding.get('emitter_domain') != 'null':
                listeners.add((binding['registers_callback'], binding['registered_signal']))
            return
        dispatches = binding.get('dispatches', [])
        for entry in dispatches:
            target = resolve_entry(entry)
            if target is not None:
                _, registered = method(target, set(assigned), set(listeners))
                listeners.update(registered)  # possible callback, not guaranteed writes
        if fields - assigned:
            readonly = binding.get('ready_effect') == 'readonly_no_dispatch'
            emitted = binding.get('emits_signals')
            possible_emission = not readonly and key not in SAFE_READY_ATOMS
            if possible_emission and emitted != []:
                checked = set()
                while listeners - checked:
                    current = next(iter(listeners - checked))
                    checked.add(current)
                    callback, signal = current
                    if emitted is not None and signal not in emitted:
                        continue
                    record = callbacks.get(callback)
                    if not record or record['cpp_name'] not in index:
                        raise T.Unsupported(key, phase + ' callback body is not closed')
                    _, registered = method(index[record['cpp_name']], set(assigned), set(listeners))
                    listeners.update(registered)
            if key not in SAFE_READY_ATOMS and not dispatches and not readonly and emitted is None:
                raise T.Unsupported(key, 'opaque ' + phase + ' effect before scalar initialization:' + leaf)

    def flow(body, assigned, listeners):
        assigned, listeners, exits = set(assigned), set(listeners), []
        for stmt in body:
            op = stmt['op']
            if op in ('assign', 'compound_assign'):
                target = stmt['target']
                if op == 'compound_assign':
                    expression(target, assigned, listeners)
                expression(stmt['value'], assigned, listeners)
                if target.op == 'field' and target.data in fields:
                    assigned.add(target.data)
            elif op == 'property_assign':
                # Source-explicit temporary or proven commuting Ident handle.
                # Setter is the certified no-dispatch source field write.
                expression(stmt['receiver'], assigned, listeners)
                expression(stmt['value'], assigned, listeners)
            elif op in ('let', 'eval', 'return'):
                expression(stmt['value'], assigned, listeners)
                if op == 'return':
                    return None, exits + [(assigned, listeners)]
            elif op in ('if', 'match'):
                if op == 'if':
                    branches = [body for _, body in stmt['branches']] + [stmt['else']]
                    for condition, _ in stmt['branches']:
                        possible = set(listeners)
                        expression(condition, set(assigned), possible)
                        listeners.update(possible)
                else:
                    expression(stmt['selected'], assigned, listeners)
                    branches = [body for _, body in stmt['arms']]
                    for patterns, _ in stmt['arms']:
                        for pattern in patterns:
                            possible = set(listeners)
                            expression(pattern, set(assigned), possible)
                            listeners.update(possible)
                    if not stmt['arms'] or stmt['arms'][-1][0]:
                        branches.append([])
                fallthrough = []
                for branch in branches:
                    tail, returned = flow(branch, assigned, listeners)
                    exits.extend(returned)
                    if tail is not None:
                        fallthrough.append(tail)
                if not fallthrough:
                    return None, exits
                assigned = set.intersection(*(tail[0] for tail in fallthrough))
                listeners = set.union(*(tail[1] for tail in fallthrough))
            elif op in ('for_view', 'for_array'):
                expression(stmt['sequence'], assigned, listeners)
                while True:
                    tail, returned = flow(stmt['body'], assigned, listeners)
                    exits.extend(returned)
                    possible = listeners | (tail[1] if tail is not None else set())
                    if possible == listeners:
                        break
                    listeners = possible
                # Zero iterations: body writes are not definite assignments.
            elif op == 'while':
                # The condition executes before every body,including the zero
                # iteration exit. Registrations from a previous iteration can
                # be observed by its NEXT condition/body. Never promote body
                # writes to definitely assigned after the loop.
                while True:
                    condition_listeners = set(listeners)
                    expression(stmt['condition'], set(assigned), condition_listeners)
                    tail, returned = flow(stmt['body'], assigned, condition_listeners)
                    exits.extend(returned)
                    possible = listeners | condition_listeners | (tail[1] if tail is not None else set())
                    if possible == listeners:
                        break
                    listeners = possible
            else:
                raise T.Unsupported(leaf, 'unmodeled scalar ready statement:' + op)
        return (assigned, listeners), exits

    def method(ir, assigned, listeners):
        name = ir['cpp_name']
        if name in active:
            raise T.Unsupported(leaf, 'recursive scalar ready proof')
        active.add(name)
        try:
            tail, exits = flow(ir['body'], assigned, listeners)
            if tail is not None:
                exits.append(tail)
            if not exits:
                return set(assigned), set(listeners)
            return (set.intersection(*(row[0] for row in exits)),
                    set.union(*(row[1] for row in exits)))
        finally:
            active.remove(name)

    final, listeners = method(ready, initialized, set()) if ready is not None else (initialized, set())
    missing = fields - final
    if missing - deferred:
        raise T.Unsupported(leaf, 'ready does not definitely initialize scalar fields:' + ','.join(sorted(missing)))
    phase_evidence = ''
    if prepare is not None:
        if prepare.get('leaf') != leaf or prepare.get('cpp_name') not in index:
            raise T.Unsupported(leaf, 'prepare IR must belong to the same closed leaf method set')
        phase = 'prepare'
        final, listeners = method(prepare, final, listeners)
        if fields - final:
            raise T.Unsupported(leaf, 'prepare does not definitely initialize scalar fields:' + ','.join(sorted(fields - final)))
        # Re-prepare can encounter already-live listeners BEFORE its provider
        # assignment. Their reads observe the previous initialized Float, not
        # a fresh Source Null. Carry both sets;do not restart with empty state.
        phase = 'prepare_repeat'
        repeated, _ = method(prepare, final, listeners)
        if fields - repeated:
            raise T.Unsupported(leaf, 'repeated prepare loses scalar initialization:' + ','.join(sorted(fields - repeated)))
        phase_evidence = ';prepare=' + prepare['cpp_name'] + ';repeat_prepare/live listeners verified;deferred=' + ','.join(sorted(deferred))
    return {row.key: 'leaf=' + leaf + ';typed reachable writes retain exact scalar tags;ready=' +
            (ready['cpp_name'] if ready else 'source initializer') + ';definite assignment/live registration verified' + phase_evidence
            for row in plan.obligations(leaf)}


@dataclasses.dataclass
class LayoutPlan:
    fields: dict[str, ScalarField]
    leaves: dict[str, LeafLayout]
    items: dict[int, str]
    contract: dict

    def obligations(self, leaf=None):
        keys = self.leaves[leaf].fields if leaf is not None else self.fields
        return tuple(obligation for key in keys for obligation in self.fields[key].obligations)

    def unresolved(self, leaf=None, proofs=None):
        proofs = proofs or {}
        return tuple(row for row in self.obligations(leaf)
                     if not isinstance(proofs.get(row.key), str) or not proofs[row.key].strip())

    def bindings(self, leaf, *, proofs=None):
        pending = self.unresolved(leaf, proofs)
        if pending:
            raise T.Unsupported(leaf, 'unproved scalar layout obligations:' + ','.join(row.key for row in pending))
        return self._bindings(leaf)

    def _bindings(self, leaf):
        layout = self.leaves[leaf]
        return {key: {'type': self.fields[key].type, 'storage': 'rule',
                     'state': self.fields[key].state, 'member': self.fields[key].member,
                     'leaf_tag': layout.tag,
                     'cpp': 'h.template scalar_rule<generated::' + self.fields[key].state +
                            ', generated::' + layout.tag + '>(self).' + self.fields[key].member}
                for key in layout.fields}

    def initialization_cpp(self, leaf, *, proofs=None):
        # Before-ready Null payloads are deliberately NOT assigned numeric zero.
        # Reading any such field still requires bindings()'s lifecycle proof.
        pending = [row for row in self.unresolved(leaf, proofs) if row.kind == 'initializer_phase']
        if pending:
            raise T.Unsupported(leaf, 'initializer Host/parameter phase unproved:' + ','.join(row.key for row in pending))
        contract = _fields_overlay(self.contract, self._bindings(leaf))
        emitter, lines = T.CppEmitter(contract), []
        for key in self.leaves[leaf].fields:
            field = self.fields[key]
            if field.initial_value is None:
                continue
            code, value = emitter.expr(field.initial_value, '    ')
            lines.extend(code)
            lines.append('    ' + contract['fields'][key]['cpp'] + ' = ' + value + ';')
        return '\n'.join(lines)

    def allocate_actual(self, actual_kinds):
        """Pure model of emitted reset: one local index, only actual counts."""
        counts, slots = {}, []
        for kind in actual_kinds:
            if type(kind) is not int or kind not in self.items:
                raise T.Unsupported('allocation', 'unknown active kind:' + str(kind))
            leaf = self.items[kind]
            if not self.leaves[leaf].fields:
                slots.append(NO_LAYOUT)
                continue
            local = counts.get(leaf, 0)
            if local >= NO_LAYOUT:
                raise T.Unsupported('allocation', 'local scalar index capacity')
            slots.append(local)
            counts[leaf] = local + 1
        return {'local_slots': slots, 'actual_counts': counts, 'initialized_objects': sum(counts.values())}

    def report(self):
        return {'scope': 'scalar layout component;not lifecycle/rule/native acceptance',
                'fields': {key: {'type': row.type, 'initial_kind': row.initial_kind,
                                'initial_ir': F.serialize(row.initial_value), 'state': row.state,
                                'member': row.member} for key, row in self.fields.items()},
                'leaves': {key: dataclasses.asdict(row) for key, row in self.leaves.items()},
                'obligations': [dict(dataclasses.asdict(row), proof_key=row.key) for row in self.obligations()],
                'native_passed': 0}

    def declarations_cpp(self):
        lines = ['// Typed numeric/identity cells; caller must discharge lifecycle/write obligations.',
                 '#include <array>', '#include <span>', '#include <vector>', '#include <type_traits>',
                 '#include "../runtime/active_storage.hpp"', '#include "../runtime/numeric.hpp"']
        if any(row.type == 'chess_cells' for row in self.fields.values()):
            lines.append('#include "chess_protocol_types.hpp"')
        if any(row.type == 'timer' for row in self.fields.values()):
            lines.append('#include "../runtime/rule_timers.hpp"')
        if any(row.type == 'descriptor' for row in self.fields.values()):
            lines.append('#include "descriptor_ref.hpp"')
        if any(row.type in T.ARRAY_FAMILIES for row in self.fields.values()):
            lines.append('#include "typed_arrays.hpp"')
        if any(row.type in T.DESCRIPTOR_COLLECTION_TYPES for row in self.fields.values()):
            lines.append('#include "descriptor_collections.hpp"')
        if any(row.type == T.EVOLVING_NUMERIC for row in self.fields.values()):
            lines.append('#include "../runtime/numeric_value.hpp"')
        if any(row.type in T.DICT_FAMILIES for row in self.fields.values()):
            lines.append('#include "typed_dicts.hpp"')
        lines.append('namespace static_v1::generated {')
        owners = dict.fromkeys(row.owner for row in self.fields.values())
        for owner in owners:
            rows = [row for row in self.fields.values() if row.owner == owner]
            lines.append('struct ' + rows[0].state + ' {')
            lines.extend('    ' + T.cpp_type(self.contract, row.type) + ' ' + row.member + ';' for row in rows)
            lines.append('};')
        active = [row for row in self.leaves.values() if row.fields]
        for layout in self.leaves.values():
            lines.append('struct ' + layout.tag + ' {};')
            bases = [token('ScalarState', owner) for owner in layout.owners]
            lines.append('struct ' + layout.composite + (' : ' + ', '.join(bases) if bases else '') + ' {};')
            lines.append('static_assert(std::is_trivially_copyable_v<' + layout.composite + '>);')
        lines += ['struct ScalarStorage {', '    ActiveStorage<std::uint16_t> local_slots;']
        lines.extend('    ActiveStorage<' + row.composite + '> pool_' + str(i) + ';' for i, row in enumerate(active))
        lines += [f'    std::array<std::size_t, {len(active)}> counts{{}};',
                  '    std::vector<std::uint16_t> active_layouts;']
        groups = {row.leaf: i for i, row in enumerate(active)}
        registry_count = max(self.items, default=-1) + 1
        kinds = [str(groups.get(self.items[kind], NO_LAYOUT)) if kind in self.items else str(UNKNOWN_KIND)
                 for kind in range(registry_count)]
        lines.append(f'    inline static constexpr std::array<std::uint16_t, {registry_count}> kind_layout = {{' + ', '.join(kinds) + '};')
        lines += ['    bool reset(std::span<const std::uint16_t> actual_kinds) {',
                  '        for(auto group:active_layouts) {', '            counts[group]=0;', '            switch(group) {']
        lines.extend(f'                case {i}: pool_{i}.clear(); break;' for i in range(len(active)))
        lines += ['            }', '        }', '        active_layouts.clear();',
                  '        if(!local_slots.reset(actual_kinds.size()))return false;',
                  '        for(std::size_t i=0;i<actual_kinds.size();++i) {',
                  '            auto kind=actual_kinds[i];',
                  f'            if(kind>=kind_layout.size()||kind_layout[kind]=={UNKNOWN_KIND})return false;',
                  '            auto group=kind_layout[kind];',
                  f'            if(group=={NO_LAYOUT}){{local_slots[i]={NO_LAYOUT};continue;}}',
                  f'            if(counts[group]>={NO_LAYOUT})return false;',
                  '            if(!counts[group])active_layouts.push_back(group);',
                  '            local_slots[i]=static_cast<std::uint16_t>(counts[group]++);', '        }',
                  '        for(auto group:active_layouts)switch(group) {']
        lines.extend(f'            case {i}: if(!pool_{i}.reset(counts[group]))return false; break;' for i in range(len(active)))
        lines += ['        }', '        return true;', '    }',
                  '    template<class Declaring,class Leaf> Declaring& get(std::size_t item_index) {']
        for i, row in enumerate(active):
            lines += [('        if' if i == 0 else '        else if') + ' constexpr(std::is_same_v<Leaf,' + row.tag + '>) {',
                      '            static_assert(std::is_base_of_v<Declaring,' + row.composite + '>);',
                      f'            return static_cast<Declaring&>(pool_{i}[local_slots[item_index]]);', '        }']
        lines.append(('        else ' if active else '        ') + '{static_assert(!std::is_same_v<Leaf,Leaf>,"unbound scalar leaf");}')
        lines += ['    }', '};', '} // namespace static_v1::generated']
        return '\n'.join(lines)


def merge_leaf_candidates(plans, closed_leaves):
    """Reuse only accepted leaf plans; never reintroduce sibling write tags.

    Declaring-state structs are shared by the emitted leaf composites. Two
    accepted uses of the same declaration must therefore agree exactly, rather
    than selecting a winner by compile order or promoting both to Float.
    This merge does not discharge any leaf's ready/write obligations.
    """
    merged = {}
    for leaf in sorted(closed_leaves):
        plan = plans.get(leaf)
        if plan is None:
            continue
        for key in plan.leaves[leaf].fields:
            field = plan.fields[key]
            if key in merged and merged[key]['inferred_type'] != field.type:
                raise T.Unsupported(key, 'closed leaf layouts disagree on declaring field type:' +
                    ','.join(merged[key]['accepted_leaves'] + [leaf]))
            if key not in merged:
                merged[key] = {'owner': field.owner, 'field': field.name,
                    'types': [field.type], 'inferred_type': field.type,
                    'conflicting_scalar_types': False, 'accepted_leaves': []}
            merged[key]['accepted_leaves'].append(leaf)
    return list(merged.values())


def plan_layout(program, items, selected_fields, *, candidates=None, type_hints=None, contract=None, context=None):
    """Plan only selected qualified mutable fields; candidates are not proofs.

    Proof tokens are field#write_type_closed, field#initialized_before_read and
    field#initializer_phase. Values must cite the integration's actual compiled
    closure/lifecycle evidence. The component does not manufacture that evidence.
    """
    items = dict(items)
    if any(type(kind) is not int or not 0 <= kind < UNKNOWN_KIND or leaf not in program.classes
           for kind, leaf in items.items()):
        raise T.Unsupported('layout', 'invalid registered kind/leaf')
    if len(set(items.values())) >= UNKNOWN_KIND:
        raise T.Unsupported('layout', 'too many leaf layouts')
    selected = set(selected_fields)
    if context is None:
        declarations = _declaration_index(program)
        normalized_contract = None
    else:
        declarations, normalized_contract = context._inputs(program, contract)
    missing = selected - declarations.keys()
    if missing:
        raise T.Unsupported('layout', 'unknown selected fields:' + ','.join(sorted(missing)))
    candidate_map = {field_key(row['owner'], row['field']): row for row in
                     (T.field_candidates(program, contract=contract) if candidates is None else candidates)}
    type_hints = type_hints or {}
    contract = T.normalize_contract(contract or {}) if context is None else normalized_contract
    def source_result(function, *arguments):
        if context is None:
            return function(program, contract, *arguments)
        return context._source_result(function, program, contract, *arguments)
    evolving_fields = T.numeric_field_policy(program, contract, {declarations[key][0] for key in selected})
    dict_fields = T.dict_field_policy(program, contract, {declarations[key][0] for key in selected})
    for key in selected & dict_fields.keys():
        row = dict_fields[key]
        if row['family'] in T.SOURCE_ITEM_DICT_FAMILIES:
            owner = key.rsplit('::', 1)[0]
            if any(owner in program.lineage(leaf) and leaf not in row['allowed_leaves'] for leaf in items.values()):
                raise T.Unsupported(key, 'Item-key Dict field outside its exact Source leaf domain')
    descriptor_fields = T.descriptor_collection_fields(program, contract, {declarations[key][0] for key in selected})
    import ring_bridge_policy
    ring_fields = ring_bridge_policy.field_policy(program, contract, {declarations[key][0] for key in selected})
    for key in selected & descriptor_fields.keys():
        owner = key.rsplit('::', 1)[0]
        if any(owner in program.lineage(leaf) and leaf != owner for leaf in items.values()):
            raise T.Unsupported(key, 'descriptor cache layout is limited to its actual owned Source leaf')
    types = {}
    for key in selected:
        owner, decl = declarations[key]
        if decl.is_const:
            raise T.Unsupported(key, 'constant is not mutable scalar state')
        import laboratory_policy
        lab_proof=(source_result(laboratory_policy.field_candidate,key)
                   if contract.get(laboratory_policy.POLICY,{}).get('enabled') is True else None)
        import prismatic_source_policy
        prism_proof=(source_result(prismatic_source_policy.field_candidate,key)
                     if contract.get(prismatic_source_policy.POLICY,{}).get('enabled') is True else None)
        import ultima_source_policy
        ultima_proof=(source_result(ultima_source_policy.field_candidate,key)
                      if contract.get(ultima_source_policy.POLICY,{}).get('enabled') is True else None)
        stored_snapshot_proof=(lab_proof if lab_proof is not None else
                               prism_proof if prism_proof is not None else ultima_proof)
        if (decl.type_ann and T.ANNOTATIONS.get(decl.type_ann) not in STORED_TYPES and
                not (decl.type_ann == 'Array' and T.arrays_enabled(contract or {})) and key not in dict_fields and key not in ring_fields and stored_snapshot_proof is None):
            raise T.Unsupported(key, 'non-scalar annotation:' + decl.type_ann)
        candidate = candidate_map.get(key, {})
        if candidate.get('conflicting_scalar_types'):
            raise T.Unsupported(key, 'conflicting scalar tags;no dynamic union')
        known = T.ANNOTATIONS.get(decl.type_ann) or candidate.get('inferred_type')
        if key in type_hints and known is not None and type_hints[key] != known:
            raise T.Unsupported(key, 'type hint contradicts source/candidate tag')
        proposed = T.ANNOTATIONS.get(decl.type_ann) or type_hints.get(key) or candidate.get('inferred_type')
        if proposed is not None:
            if proposed=='chess_cells':
                import chess_source_policy
                chess_proof=(source_result(chess_source_policy.field_candidate,key)
                             if contract.get(chess_source_policy.POLICY,{}).get('enabled') is True else None)
                if chess_proof is None or chess_proof['inferred_type']!=proposed:
                    raise T.Unsupported(key,'Chess Cells storage requires exact original declaring field')
            if proposed in ('wand_buff_values','strong_vampiric_fifo'):
                import wand_source_policy, strong_vampiric_source_policy
                source_policy=wand_source_policy if proposed==wand_source_policy.FAMILY else strong_vampiric_source_policy
                proof=(source_result(source_policy.field_candidate,key)
                       if contract.get(source_policy.POLICY,{}).get('enabled') is True else None)
                if proof is None or proof['inferred_type']!=proposed:
                    raise T.Unsupported(key,'private stored type requires its exact authenticated Source field')
            if proposed=='type_counts_snapshot' and (stored_snapshot_proof is None or stored_snapshot_proof['inferred_type']!=proposed):
                raise T.Unsupported(key,'stored Snapshot requires exact authenticated Source field;no foreign hint')
            if proposed=='bewitchment_counts':
                import bewitchment_policy
                proof=source_result(bewitchment_policy.field_candidate,key)
                if proof is None or proof['inferred_type']!=proposed:
                    raise T.Unsupported(key,'private count value storage requires its exact owned Source field')
            if proposed=='thor_effect_source':
                import thor_source_policy
                proof=source_result(thor_source_policy.field_candidate,key)
                if proof is None or proof['inferred_type']!=proposed:
                    raise T.Unsupported(key,'private Thor Source storage requires its exact owned field')
            if proposed in RING_STORED_TYPES and (key not in ring_fields or ring_fields[key]['family'] != proposed):
                raise T.Unsupported(key, 'Ring container needs its exact Source field policy')
            if proposed == T.EVOLVING_NUMERIC and key not in evolving_fields:
                raise T.Unsupported(key, 'two-tag field requires its authenticated Source policy')
            if proposed in T.DICT_FAMILIES and key not in dict_fields:
                raise T.Unsupported(key, 'typed Dict field requires its authenticated Source family policy')
            if proposed in T.DESCRIPTOR_COLLECTION_TYPES and (
                    key not in descriptor_fields or descriptor_fields[key]['family'] != proposed):
                raise T.Unsupported(key, 'descriptor collection field requires its exact Source cache policy')
            if proposed in T.ARRAY_FAMILIES and not T.arrays_enabled(contract):
                raise T.Unsupported(key, 'typed Array field requires explicit opt-in')
            if proposed not in STORED_TYPES:
                raise T.Unsupported(key, 'unknown/non-scalar field type:' + str(proposed))
            types[key] = proposed
    # Initializer inference is a fixpoint, not "all JSON numbers are double".
    # No Python arithmetic folds a source integer division or FP expression.
    initial = {}
    truth_projected = set()
    for _ in range(len(selected) + 1):
        progress = False
        lowering_contract = _fields_overlay(contract, {key: {'type': typ, 'cpp': 'unbound_' + T.identifier(key)}
                                                      for key, typ in types.items()})
        for key in selected - initial.keys():
            owner, decl = declarations[key]
            annotation = T.ANNOTATIONS.get(decl.type_ann)
            null = decl.init is None or (type(decl.init).__name__ == 'LitExpr' and decl.init.kind == 'null')
            import laboratory_policy
            lab_initial=(source_result(laboratory_policy.initializer,key,types.get(key))
                         if contract.get(laboratory_policy.POLICY,{}).get('enabled') is True else None)
            import prismatic_source_policy
            prism_initial=(source_result(prismatic_source_policy.initializer,key,types.get(key))
                           if contract.get(prismatic_source_policy.POLICY,{}).get('enabled') is True else None)
            import ultima_source_policy
            ultima_initial=(source_result(ultima_source_policy.initializer,key,types.get(key))
                            if contract.get(ultima_source_policy.POLICY,{}).get('enabled') is True else None)
            import wand_source_policy, strong_vampiric_source_policy
            private_initial=None
            for source_policy in (wand_source_policy,strong_vampiric_source_policy):
                if contract.get(source_policy.POLICY,{}).get('enabled') is True:
                    private_initial=source_result(source_policy.initializer,key,types.get(key))
                    if private_initial is not None:break
            import card_chain_policy
            card_initial=(source_result(card_chain_policy.initializer,key,types.get(key))
                          if contract.get(card_chain_policy.POLICY,{}).get('enabled') is True else None)
            import chess_source_policy
            chess_initial=(source_result(chess_source_policy.initializer,key,types.get(key))
                           if contract.get(chess_source_policy.POLICY,{}).get('enabled') is True else None)
            if chess_initial is not None:
                initial[key]=chess_initial
            elif card_initial is not None:
                initial[key]=card_initial
            elif private_initial is not None:
                initial[key]=private_initial
            elif ultima_initial is not None:
                initial[key]=ultima_initial
            elif prism_initial is not None:
                initial[key]=prism_initial
            elif lab_initial is not None:
                initial[key]=lab_initial
            elif null:
                projected=fullbody_truth_policy.initializer(program,contract,key,types.get(key))
                if projected is not None:
                    initial[key]=projected
                    truth_projected.add(key)
                elif types.get(key)=='bewitchment_counts':
                    import bewitchment_policy
                    if source_result(bewitchment_policy.field_candidate,key) is None:
                        raise T.Unsupported(key,'private count Null initializer requires exact Source field')
                    initial[key]=T.Value('bewitchment_counts','constant',data='bewitchment::Counts{}')
                elif types.get(key) in RING_STORED_TYPES:
                    initial[key] = T.Value(types[key], 'ring_empty')
                elif types.get(key) in T.DESCRIPTOR_COLLECTION_TYPES:
                    initial[key] = T.Value(types[key], 'descriptor_collection_null')
                elif types.get(key) in T.DICT_FAMILIES:
                    initial[key] = T.Value(types[key], 'dict_empty') # exact annotated Dictionary default, not seven zeros
                elif types.get(key) in T.ARRAY_FAMILIES:
                    initial[key] = T.Value(types[key], 'array_literal' if decl.init is None and decl.type_ann == 'Array' else 'array_null')
                elif annotation in SCALAR_TYPES:
                    initial[key] = T.Value(annotation, 'literal', data=False if annotation == 'bool' else 0.0 if annotation == 'f64' else 0)
                elif types.get(key) in T.IDENTITIES:
                    # This cell represents the source Null object identity,
                    # never numeric zero or an already-created Timer.
                    initial[key] = T.Value(types[key], 'constant', data=T.IDENTITIES[types[key]])
                elif key in types:
                    initial[key] = None
                else:
                    continue
            else:
                try:
                    import serpent_mana_stack_policy
                    value=(source_result(serpent_mana_stack_policy.initializer,key,types.get(key))
                           if contract.get(serpent_mana_stack_policy.POLICY,{}).get('enabled') is True else None)
                    if value is None:
                        lowerer = InitializerLowerer(program, owner, lowering_contract)
                        value = lowerer.array_value(decl.init, types[key], key + '.init') if types.get(key) in T.ARRAY_FAMILIES else lowerer.expr(decl.init, key + '.init')
                except T.Unsupported:
                    continue
                if value.type not in STORED_TYPES:
                    raise T.Unsupported(key, 'non-scalar initializer')
                if annotation and value.type != annotation:
                    if annotation not in SCALAR_TYPES or value.type not in SCALAR_TYPES:
                        raise T.Unsupported(key, 'identity initializer cannot coerce a numeric/object tag')
                    value = T.Value(annotation, 'cast', [value])
                if types.get(key) == T.EVOLVING_NUMERIC:
                    value = T.wrap_numeric(value, key + '.init')
                if key in types and types[key] != value.type:
                    raise T.Unsupported(key, 'initializer tag differs from inferred writes')
                types[key] = value.type
                initial[key] = value
            progress = True
        if not progress:
            break
    for key in selected:
        if key not in types or key not in initial:
            raise T.Unsupported(key, 'scalar type/initializer not closed;container or unknown call is unsupported')
    fields, leaves = {}, {}
    used = set()
    for leaf in dict.fromkeys(items.values()):
        ordered = [field_key(owner, decl.name) for owner in reversed(program.lineage(leaf))
                   for decl in program.classes[owner].decl.vars if field_key(owner, decl.name) in selected]
        initialized = set()
        for key in ordered:
            value = initial[key]
            if value is not None:
                for part in values(value):
                    if part.op == 'field' and (part.data not in initialized or initial.get(part.data) is None):
                        raise T.Unsupported(key, 'initializer reads uninitialized/Null or external field:' + part.data)
            initialized.add(key)
            if key not in fields:
                owner, decl = declarations[key]
                obligations = []
                if T.ANNOTATIONS.get(decl.type_ann) not in SCALAR_TYPES:
                    obligations.append(Obligation(key, 'write_type_closed', 'Candidate inference is not complete reachable-write closure.'))
                if value is None:
                    obligations.append(Obligation(key, 'initialized_before_read', 'Source starts Null; compiled ready must assign before every scalar read.'))
                import strong_vampiric_source_policy
                exact_fifo_initializer=(key==strong_vampiric_source_policy.FIELD and
                    contract.get(strong_vampiric_source_policy.POLICY,{}).get('enabled') is True and
                    value is not None and value.type==strong_vampiric_source_policy.FAMILY and value.op=='call' and
                    value.data.get('key')=='projection::strong_vampiric_new' and
                    value.data.get('binding')=={'args':[],'result':strong_vampiric_source_policy.FAMILY,
                        'cpp':'h.rule_strong_vampiric_fifo_new()','phase':'init_fields',
                        'ready_effect':'readonly_no_dispatch','emits_signals':[]})
                import chess_source_policy
                exact_chess_initializer=(key==chess_source_policy.PIECE+'::moveCells' and
                    contract.get(chess_source_policy.POLICY,{}).get('enabled') is True and
                    value is not None and value.type==chess_source_policy.CELLS and value.op=='call' and
                    not value.children and value.data=={'key':'projection::chess_cells_fresh','receiver':False,
                        'binding':{'args':[],'result':chess_source_policy.CELLS,'cpp':'h.rule_chess_cells_empty()'}})
                if exact_chess_initializer:
                    source_result(chess_source_policy.field_candidate,key)
                    obligations.append(Obligation(key,'chess_fresh_init_fields','Only the authenticated original annotated moveCells Array header is created at init_fields through its ready-independent Store;no generic call exemption.'))
                elif exact_fifo_initializer:
                    source_result(strong_vampiric_source_policy.field_candidate,key)
                    obligations.append(Obligation(key,'private_fresh_array_initializer','Only the authenticated FIFO fresh header is created at actual init_fields using the existing ready-independent IntStore;no general pre-setup call adapter.'))
                elif value is not None and any(part.op == 'call' or part.op.startswith('param_') for part in values(value)):
                    obligations.append(Obligation(key, 'initializer_phase', 'Evaluate once at the original pre-setup init_fields phase, not reset/ready/live getter.'))
                import serpent_mana_stack_policy
                serpent_metadata=(source_result(serpent_mana_stack_policy.initial_metadata,key)
                                  if contract.get(serpent_mana_stack_policy.POLICY,{}).get('enabled') is True else None)
                import laboratory_policy
                import prismatic_source_policy
                import ultima_source_policy
                snapshot_policy=(laboratory_policy if key==laboratory_policy.FIELD else
                                 prismatic_source_policy if key==prismatic_source_policy.FIELD else
                                 ultima_source_policy if key==ultima_source_policy.FIELD else None)
                import wand_source_policy, strong_vampiric_source_policy
                if value is not None and value.type=='chess_cells':
                    import chess_source_policy
                    source_result(chess_source_policy.field_candidate,key)
                    if value.op!='call' or value.data.get('key')!='projection::chess_cells_fresh':
                        raise T.Unsupported(key,'Chess Cells must start with original fresh Array')
                    initial_kind='Array'
                    obligations.append(Obligation(key,'chess_fresh_cells','Original annotated Array header;canonical mutable field;no position mirror.'))
                elif key==wand_source_policy.FIELD and contract.get(wand_source_policy.POLICY,{}).get('enabled') is True:
                    source_result(wand_source_policy.field_candidate,key)
                    if value is None or value.type!=wand_source_policy.FAMILY or value.op!='constant' or value.data!='wand_source::Buffs{}':
                        raise T.Unsupported(key,'private Wand backing initializer drifted')
                    initial_kind=wand_source_policy.INITIAL_KIND
                    obligations.append(Obligation(key,'private_unpublished_source_null','SourceNull until original three-Int ready publication;physical24B backing is unobservable.'))
                elif key==strong_vampiric_source_policy.FIELD and contract.get(strong_vampiric_source_policy.POLICY,{}).get('enabled') is True:
                    metadata=source_result(strong_vampiric_source_policy.initial_metadata,key)
                    if value is None or value.type!=strong_vampiric_source_policy.FAMILY or value.op!='call' or value.data.get('key')!='projection::strong_vampiric_new':
                        raise T.Unsupported(key,'private Float FIFO fresh initializer drifted')
                    initial_kind=metadata['initial_kind']
                    obligations.append(Obligation(key,'private_float_fifo_fresh_array',metadata['obligation']))
                elif snapshot_policy is not None and contract.get(snapshot_policy.POLICY,{}).get('enabled') is True:
                    source_result(snapshot_policy.field_candidate,key)
                    if value is None or value.type!=snapshot_policy.FAMILY or value.op!='constant' or value.data!='type_counts::Snapshot{}':
                        raise T.Unsupported(key,'private Source backing Snapshot initializer drifted')
                    initial_kind=snapshot_policy.INITIAL_KIND
                    if snapshot_policy is ultima_source_policy:
                        obligations.append(Obligation(key,'private_unpublished_source_null','Source starts Null;physical Snapshot unread until original whole publisher;no Source empty Dictionary or zero initialization.'))
                    else:
                        obligations.append(Obligation(key,'private_unpublished_dictionary','Fresh Source EMPTY;backing Snapshot unread until original publisher;not Source zero Dict or Null.'))
                elif serpent_metadata is not None:
                    if value is None or value.type!='i64' or value.op!='literal' or value.data!=0:
                        raise T.Unsupported(key,'private Serpent fresh Array initializer drifted')
                    initial_kind=serpent_metadata['initial_kind']
                    obligations.append(Obligation(key,'private_array_depth',serpent_metadata['obligation']))
                elif key in truth_projected:
                    # Source starts Null;this is a sealed private truth
                    # representation,not a Source Bool initializer.
                    initial_kind = fullbody_truth_policy.INITIAL_KIND
                elif value is not None and value.type=='bewitchment_counts':
                    if value.op!='constant' or value.data!='bewitchment::Counts{}':
                        raise T.Unsupported(key,'private count initializer must encode real Source Null')
                    initial_kind='Null'
                elif value is None:
                    initial_kind = 'Null'
                elif value.type in T.IDENTITIES:
                    known_null = (value.op == 'constant' and value.data == T.IDENTITIES[value.type]) or (
                        value.op == 'field' and value.data in fields and fields[value.data].initial_kind == 'Null')
                    initial_kind = 'Null' if known_null else ('TimerOrNull' if value.type == 'timer' else 'ObjectOrNull')
                elif value.type in T.ARRAY_FAMILIES:
                    copied_null = value.op == 'field' and value.data in fields and fields[value.data].initial_kind == 'Null'
                    initial_kind = 'Null' if value.op == 'array_null' or copied_null else 'Array'
                elif value.type in T.DICT_FAMILIES:
                    initial_kind = 'Dict'
                elif value.type in RING_STORED_TYPES:
                    initial_kind = 'Array' if value.type == 'effect_array' else 'Dict'
                elif value.type in T.DESCRIPTOR_COLLECTION_TYPES:
                    initial_kind = 'Null' if value.op == 'descriptor_collection_null' else (
                        'Array' if value.type == 'descriptor_array' else 'Dict')
                else:
                    initial_type = value.children[0].type if value.op == 'number_wrap' else types[key]
                    initial_kind = {'bool': 'Bool', 'i64': 'Int', 'f64': 'Float'}[initial_type]
                fields[key] = ScalarField(key, owner, decl.name, types[key], token('ScalarState', owner),
                                          T.identifier(decl.name), initial_kind, value, tuple(obligations))
            used.add(key)
        owners = tuple(dict.fromkeys(declarations[key][0] for key in ordered))
        leaves[leaf] = LeafLayout(leaf, token('ScalarLeaf', leaf), token('ScalarComposite', leaf), tuple(ordered), owners,
                                 tuple(kind for kind, script in items.items() if script == leaf))
    if selected - used:
        raise T.Unsupported('layout', 'selected field outside registered leaf lineage:' + ','.join(sorted(selected - used)))
    return LayoutPlan(fields, leaves, items, contract)
