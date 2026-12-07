"""Whole-entry typed closure and leaf-specialized rule tables.

Normal self calls resolve against the actual script;super calls retain lexical
base resolution. Explicit Host atoms are the only unexpanded boundaries. The
report separates body closure from Host implementation/correctness acceptance.
"""
from __future__ import annotations
import argparse
import collections
import copy
import dataclasses
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import state_layout as S
import current_affected_projection as current_affected
import late_prepare_policy
import context_bool_policy
import source_identifier_projection
import eggscalibur_diagnostic_projection
import stack_truth_projection
import exact_preparation_projection
import ranger_extension_policy
import acorn_ace_policy
import rat_source_factory_policy
import dark_lantern_damage_policy
import character_reincarnate_policy
import character_stun_policy
import particle_draws_policy
import recombobulator_policy
import speak_animals_policy
import ring_bridge_policy
import ring_param_policy
import ring_projection_policy
import affected_nocache_policy
import steal_stack_policy
import bag_null_truth_policy
import chainsaw_fraction_policy
import priority_steal_policy
import water_event_truth_policy
import character_tail_policy
import rope_ledger_policy
import blinding_idle_policy
import combat_tail_policy
import mr_struggles_policy
import stamina_capability_policy
import spike_inventory_policy
import perpetuum_policy
import late_scalar_tail_policy
import consume_dispatch_policy
import thunder_count_policy
import thunder_charge_policy
import dual_stamina_policy
import fullbody_truth_policy
import cold_connection_policy
import random_stacks_policy
import pumpkin_descriptor_policy
import cold_shop_ready_policy
import bomb_stack_policy
import ice_lethal_policy
import ukulele_loop_policy
import eat_current_policy
import thor_source_policy
import inventory_iteration_policy
import artifact_fatigue_policy
import bewitchment_policy
import strong_demonic_diag_policy
import serpent_mana_stack_policy
import chain_whip_connection_policy
import pestilence_diag_policy
import laboratory_policy
import evil_hat_source_policy
import prismatic_source_policy
import cupcake_source_policy
import rainbow_source_policy
import ultima_source_policy
import tesla_source_policy
import wand_source_policy
import card_chain_policy
import card_chain_tables
import card_counts_policy
import lovers_source_policy
import chess_source_policy
import chess_protocol_policy
import chess_tables
import strong_vampiric_source_policy

PAYLOAD_SLOTS = {(): [], ('event',): ['event'], ('damage_result',): ['damage'],
    ('i64', 'event'): ['integer', 'event'], ('f64', 'event'): ['amount', 'event'],
    ('item',): ['origin'], ('item', 'item'): ['origin', 'secondary'],
    ('f64',): ['amount'], ('i64',): ['integer'], ('bool',): ['boolean']}
NATIVE_TRUTH_ENTRIES = frozenset(('canAffect', 'canAffect_secondary', 'canAffect_tertiary', 'canAffect_lightning', 'canApplyEffect'))
DYNAMIC_RUNTIME_SIGNATURES = {
    'getTypes': ([], 'i64_array'),
    'reactToItemTypeChange': (['item'], 'bool'),
    'onItemTypeChanged': (['item'], 'void'),
    'canAffect': (['item'], 'bool'),
    'canAffect_secondary': (['item'], 'bool'),
    'canAffect_tertiary': (['item'], 'bool'),
    'canAffect_lightning': (['item'], 'bool'),
    'getAffectedItems': (['i64'], 'item_array'),
    'onAffectedItemAdded': (['item', 'i64'], 'void'),
    'onAffectedItemRemoved': (['item', 'i64'], 'void'),
}
DYNAMIC_NOTIFICATION_ENTRIES = ['reactToItemTypeChange', 'canAffect', 'canAffect_secondary',
    'canAffect_tertiary', 'canAffect_lightning', 'getAffectedItems', 'onAffectedItemAdded', 'onAffectedItemRemoved']
DYNAMIC_RUNTIME_ATOMS = {
    **{owner + '::' + method: ('gd_core/CoreItem.gd::' + method, ['onItemTypeChanged'], ['i64', 'item'])
       for owner in ('gd_core/CoreItem.gd', 'item') for method in ('addDynamicType', 'removeDynamicType')},
    'gd_core/CoreItem.gd::onItemTypeChanged':
        ('gd_core/CoreItem.gd::onItemTypeChanged', DYNAMIC_NOTIFICATION_ENTRIES, ['item']),
}


def empty_environment_if_shape(stmt, environment_literal):
    """Only the frozen literal empty-String comparison;no OS expression folding."""
    if type(stmt).__name__ != 'IfStmt' or len(stmt.branches) != 1 or stmt.else_body:
        return False
    condition = stmt.branches[0][0]
    if type(condition).__name__ != 'BinExpr' or condition.op != '!=':
        return False
    call, empty = condition.left, condition.right
    if (type(call).__name__ != 'CallExpr' or type(call.callee).__name__ != 'AttrExpr' or
            type(call.callee.recv).__name__ != 'IdentExpr' or call.callee.recv.name != 'OS' or
            call.callee.attr != 'get_environment' or len(call.args) != 1 or
            type(empty).__name__ != 'LitExpr' or empty.kind != 'str' or empty.val != ''):
        return False
    argument = call.args[0]
    return type(argument).__name__ == 'LitExpr' and argument.kind == 'str' and argument.val == environment_literal


def stat_display_prefix_shape(fn):
    """Recognize one cached Source read,not a general nullable-Array lowering."""
    if len(fn.body) < 2:
        raise T.Unsupported('stat_display_override_prefix', 'missing adjacent cached read/guard-return')
    local, guard = fn.body[:2]
    if (type(local).__name__ != 'VarStmt' or local.type_ann is not None or local.is_const or
            type(local.init).__name__ != 'IndexExpr' or
            type(local.init.recv).__name__ != 'IdentExpr' or local.init.recv.name != 'statDisplayOverrides'):
        raise T.Unsupported('stat_display_override_prefix', 'requires the unannotated base Array slot read')
    if (type(guard).__name__ != 'IfStmt' or len(guard.branches) != 1 or guard.else_body):
        raise T.Unsupported('stat_display_override_prefix', 'requires one truth branch without else')
    condition, branch = guard.branches[0]
    if (type(condition).__name__ != 'IdentExpr' or condition.name != local.name or
            len(branch) != 1 or type(branch[0]).__name__ != 'ReturnStmt' or
            type(branch[0].expr).__name__ != 'IdentExpr' or branch[0].expr.name != local.name):
        raise T.Unsupported('stat_display_override_prefix', 'guard and return must use the same cached local')
    if any(type(node).__name__ == 'IdentExpr' and node.name == local.name for node, _, _ in F.walk(fn.body[2:])):
        raise T.Unsupported('stat_display_override_prefix', 'cached local escapes into the remaining body')
    return local.name, F.serialize(local.init.key)


def native_truth_value(value, path):
    if value is None or value.op == 'null_selector':
        return T.Value('bool', 'literal', data=False)
    if value.type not in T.NUMERIC:
        raise T.Unsupported(path, 'Native predicate projection admits scalar numeric or literal/bare/implicit Null only')
    return value if value.type == 'bool' else T.Value('bool', 'cast', [value])


def contains_float_ir(value):
    if isinstance(value, T.Value):
        return value.type == 'f64' or any(contains_float_ir(child) for child in value.children)
    if isinstance(value, dict):
        return any(contains_float_ir(child) for child in value.values())
    if isinstance(value, (list, tuple)):
        return any(contains_float_ir(child) for child in value)
    return False


def project_native_returns(statements, path):
    for stmt in statements:
        if stmt['op'] == 'return':
            stmt['value'] = native_truth_value(stmt['value'], path + '.return')
        elif stmt['op'] == 'if':
            for _, branch in stmt['branches']:
                project_native_returns(branch, path)
            project_native_returns(stmt['else'], path)
        elif stmt['op'] in ('for_view', 'for_array', 'while'):
            project_native_returns(stmt['body'], path)
        elif stmt['op'] == 'match':
            for _, branch in stmt['arms']:
                project_native_returns(branch, path)


def callback_dispatch_header(callbacks):
    header = 'template<class Host> inline bool dispatch_callback(Host& h,EntityId receiver,MethodId method,const EventArgs& args) {\n'
    header += '    switch(method) {\n'
    for row in callbacks:
        slots = PAYLOAD_SLOTS[tuple(row['payload'])][:len(row['provided'])]
        call = row['cpp_name'] + '(h, receiver' + ''.join(', args.' + slot for slot in slots) + ')'
        header += f"        case {row['method_id']}: {call}; return true;\n"
    return header + '        default:return false;\n    }\n}\n'


class SessionLowerer(T.Lowerer):
    def __init__(self, session, leaf, owner, *, source_fp_context=False):
        super().__init__(session.program, owner, session.contract)
        self.session, self.leaf = session, leaf
        self.source_fp_context = source_fp_context
        self.current_method = None

    def skip_source_dead_statement(self, stmt, path):
        return self.session.skip_source_dead_statement(self, stmt, path)

    def project_source_statement(self, stmt, path):
        chess=chess_protocol_policy.lower_statement(self,stmt,path)
        if chess is not None:return chess
        card_counts=card_counts_policy.lower_statement(self,stmt,path)
        if card_counts is not None:return card_counts
        fifo_nodes=getattr(self.session,'_strong_vampiric_nodes',{})
        if self.owner==strong_vampiric_source_policy.OWNER or any(stmt is n for n in fifo_nodes.values()):
            strong=strong_vampiric_source_policy.lower_statement(self,stmt,path)
            if strong is not None:return strong
        projected=serpent_mana_stack_policy.lower_statement(self,stmt,path)
        if projected is not None:return projected
        return bewitchment_policy.lower_statement(self,stmt,path)

    def statements(self, body, path, *, nested=False):
        projected=mr_struggles_policy.lower_statements(self,body,path)
        if projected is not None:
            return projected
        projected=ring_projection_policy.lower_statements(self,body,path)
        if projected is not None:
            return projected
        projected=recombobulator_policy.lower_statements(self,body,path)
        if projected is not None:
            return projected
        projected=speak_animals_policy.lower_statements(self,body,path)
        if projected is not None:
            return projected
        projected=acorn_ace_policy.lower_statements(self,body,path)
        if projected is not None:
            return projected
        projected=ranger_extension_policy.lower_statements(self,body,path)
        if projected is not None:
            return projected
        return super().statements(body,path,nested=nested)

    def call_mutations(self, value):
        if value.data.get('callee_cpp'):
            return self.session.method_mutations(value.data['callee_cpp'])
        return super().call_mutations(value)

    def property_assignment(self, target, value_node, operator, path):
        ring_bridge_policy.authorize_property(self, target, value_node, operator, path)
        context_bool_policy.check_assignment(self, target, value_node, operator, path)
        return super().property_assignment(target, value_node, operator, path)

    def field(self, name, path):
        owner, decl = self.fields[name]
        if decl.is_const:
            return self.literal_constant(decl, path)
        key = owner + '::' + name
        binding = self.session.contract.get('fields', {}).get(key)
        if self.session.automatic_scalar_state and (binding is None or (binding.get('storage') == 'rule' and binding.get('type') in S.STORED_TYPES)):
            binding = self.session.scalar_binding(self.leaf, key)
        else:
            if binding is None:
                raise T.Unsupported(path, 'field requires explicit static storage/type contract:' + key)
            binding = dict(binding)
        annotation = T.ANNOTATIONS.get(decl.type_ann)
        if binding['type'] in T.ARRAY_FAMILIES and not T.arrays_enabled(self.contract):
            raise T.Unsupported(path, 'typed Array field needs explicit opt-in')
        if annotation in T.NUMERIC:
            binding['annotation_scalar'] = annotation
        self.require_phase(binding, path)
        self.used_fields[key] = binding
        return T.Value(binding['type'], 'field', data=key)

    def _expr(self, node, path):
        chess=chess_protocol_policy.lower(self,node,path)
        if chess is not None:return chess
        chess_scalar=chess_source_policy.lower(self,node,path)
        if chess_scalar is not None:return chess_scalar
        lovers=lovers_source_policy.lower(self,node,path)
        if lovers is not None:return lovers
        card_counts=card_counts_policy.lower(self,node,path)
        if card_counts is not None:return card_counts
        card=card_chain_policy.lower(self,node,path)
        if card is not None:return card
        if self.owner==strong_vampiric_source_policy.OWNER:
            strong=strong_vampiric_source_policy.lower(self,node,path)
            if strong is not None:return strong
        wand=wand_source_policy.lower(self,node,path)
        if wand is not None:return wand
        tesla=tesla_source_policy.lower(self,node,path)
        if tesla is not None:return tesla
        ultima=ultima_source_policy.lower(self,node,path)
        if ultima is not None:return ultima
        rainbow=rainbow_source_policy.lower(self,node,path)
        if rainbow is not None:return rainbow
        cupcake=cupcake_source_policy.lower(self,node,path)
        if cupcake is not None:return cupcake
        prism=prismatic_source_policy.lower(self,node,path)
        if prism is not None:return prism
        evil=evil_hat_source_policy.lower(self,node,path)
        if evil is not None:return evil
        lab=laboratory_policy.lower(self,node,path)
        if lab is not None:return lab
        serpent=serpent_mana_stack_policy.lower(self,node,path)
        if serpent is not None:return serpent
        bew=bewitchment_policy.lower(self,node,path)
        if bew is not None:return bew
        artifact=artifact_fatigue_policy.lower(self,node,path)
        if artifact is not None:return artifact
        inventory=inventory_iteration_policy.lower(self,node,path)
        if inventory is not None:return inventory
        thor=thor_source_policy.lower(self,node,path)
        if thor is not None:return thor
        eat=eat_current_policy.lower(self,node,path)
        if eat is not None:return eat
        ice=ice_lethal_policy.lower(self,node,path)
        if ice is not None:return ice
        bomb=bomb_stack_policy.lower(self,node,path)
        if bomb is not None:return bomb
        for policy in (thunder_count_policy,thunder_charge_policy,dual_stamina_policy):
            projected=policy.lower(self,node,path)
            if projected is not None:return projected
        spike=spike_inventory_policy.lower(self,node,path)
        if spike is not None:
            return spike
        perpetuum=perpetuum_policy.lower(self,node,path)
        if perpetuum is not None:
            return perpetuum
        stamina_capability=stamina_capability_policy.lower(self,node,path)
        if stamina_capability is not None:
            return stamina_capability
        mr_struggles=mr_struggles_policy.lower(self,node,path)
        if mr_struggles is not None:
            return mr_struggles
        combat_tail=combat_tail_policy.lower(self,node,path)
        if combat_tail is not None:
            return combat_tail
        blinding=blinding_idle_policy.lower(self,node,path)
        if blinding is not None:
            return blinding
        water=water_event_truth_policy.lower(self,node,path)
        if water is not None:
            return water
        random_stacks=random_stacks_policy.lower(self,node,path)
        if random_stacks is not None:return random_stacks
        character_tail=character_tail_policy.lower(self,node,path)
        if character_tail is not None:
            return character_tail
        rope=rope_ledger_policy.lower(self,node,path)
        if rope is not None:
            return rope
        fraction=chainsaw_fraction_policy.lower(self,node,path)
        if fraction is not None:
            return fraction
        priority=priority_steal_policy.lower(self,node,path)
        if priority is not None:
            return priority
        bag_truth=bag_null_truth_policy.lower(self,node,path)
        if bag_truth is not None:
            return bag_truth
        fresh=affected_nocache_policy.lower(self,node,path)
        if fresh is not None:
            return fresh
        stolen=steal_stack_policy.lower(self,node,path)
        if stolen is not None:
            return stolen
        ring=ring_param_policy.lower(self,node,path)
        if ring is not None:
            return ring
        ring=ring_bridge_policy.lower(self,node,path)
        if ring is not None:
            return ring
        dark=dark_lantern_damage_policy.lower(self,node,path)
        if dark is not None:
            return dark
        ranger=ranger_extension_policy.lower(self,node,path)
        if ranger is not None:
            return ranger
        stack_truth = stack_truth_projection.lower(self, node, path)
        if stack_truth is not None:
            return stack_truth
        identifier = source_identifier_projection.lower(self, node, path)
        if identifier is not None:
            return identifier
        projected = current_affected.lower(self, node, path)
        if projected is not None:
            return projected
        kind = type(node).__name__
        target, static_name = None, None
        projected = self.session.lower_light_origin_condition(self, node, path)
        if projected is not None:
            return projected
        if (kind == 'CallExpr' and type(node.callee).__name__ == 'AttrExpr' and
                node.callee.attr == 'emitSignal' and self.contract.get('literal_signal_emits')):
            return self.session.lower_literal_signal_emit(self, node, path)
        if (kind == 'CallExpr' and type(node.callee).__name__ == 'AttrExpr' and
                node.callee.attr == 'connectEvent' and self.contract.get('literal_bus_connections')):
            return self.session.lower_literal_bus_connection(self,node,path)
        if kind == "CallExpr" and type(node.callee).__name__ == "IdentExpr":
            target = self.program.method(self.leaf, node.callee.name)
        elif kind == "SuperCallExpr":
            target = self.program.method(self.owner, node.method, start_at_base=True)
        elif kind == "CallExpr" and type(node.callee).__name__ == "AttrExpr":
            name = F.symbol_path(node.callee)
            if F.symbol_path(node.callee.recv) == 'self' and (node.callee.attr == 'connectForCombat' or any(
                    key.endswith('::' + node.callee.attr) for key in self.contract.get('timer_factories', {})) or any(
                    key.endswith('::' + node.callee.attr) for key in self.contract.get('literal_callback_fanouts', {}))):
                target = self.program.method(self.leaf, node.callee.attr)
            if name in self.contract.get("static_calls", {}):
                static_name = name
        if static_name is not None:
            binding = self.contract["static_calls"][static_name]
            self.require_static_receiver(node.callee, static_name, binding, path)
            values = [self.expr(arg, f"{path}.args[{i}]") for i, arg in enumerate(node.args)]
            self.require_phase(binding, path)
            if binding["args"] != [value.type for value in values]:
                raise T.Unsupported(path, "static factory signature mismatch:" + static_name)
            self.session.host_calls.add("static::" + static_name)
            return T.Value(binding["result"], "call", values,
                           {"key": "static::" + static_name, "receiver": False, "binding": binding})
        if target is not None:
            owner, fn = target
            key = owner + "::" + fn.name
            if key==chain_whip_connection_policy.KEY:
                if self.owner==evil_hat_source_policy.OWNER:
                    evil_hat_source_policy.authorize_fanout(self,key,node.args,path,node)
                else:
                    chain_whip_connection_policy.authorize_fanout(self,key,node.args,path,node)
            if key in self.contract.get('literal_callback_fanouts', {}):
                if kind == 'CallExpr' and type(node.callee).__name__ == 'IdentExpr' and node.callee.name in self.locals:
                    raise T.Unsupported(path, 'literal callback fanout is shadowed by a local/parameter')
                return self.session.lower_literal_callback_fanout(self, key, node.args, path)
            literal = self.contract.get('literal_methods', {}).get('item::' + fn.name)
            if literal and literal.get('source_method') == key:
                if kind == 'CallExpr' and type(node.callee).__name__ == 'IdentExpr' and node.callee.name in self.locals:
                    raise T.Unsupported(path, 'literal self method is shadowed by a local/parameter')
                result = self.literal_binding(literal, node.args, path, 'item::' + fn.name, T.Value('item', 'self'))
                self.session.host_calls.add('item::' + fn.name)
                return result
            if key in self.contract.get('timer_factories', {}):
                if kind == 'CallExpr' and type(node.callee).__name__ == 'IdentExpr' and node.callee.name in self.locals:
                    raise T.Unsupported(path, 'timer factory is shadowed by a local/parameter')
                return self.session.lower_timer_factory(self, key, node.args, path)
            if key == self.contract.get('callback_connect', {}).get('source_method'):
                if kind == 'CallExpr' and type(node.callee).__name__ == 'IdentExpr' and node.callee.name in self.locals:
                    raise T.Unsupported(path, 'connectForCombat is shadowed by a local/parameter')
                return self.session.lower_connection(self, node.args, path)
            # Parameter primitives are lowered by the existing pass,never
            # recursively expanded into descriptor dictionary implementation.
            parameter = owner == "gd_core/CoreItem.gd" and (fn.name.startswith("getP") and fn.name in
                        {"getP", "getP_m", "getP_check", *["getP" + str(i) for i in range(1, 11)]})
            if not parameter and key not in self.contract.get("calls", {}):
                values = self.session.helper_arguments(self, target[1], key, node.args, path)
                ir = self.session.compile(self.leaf, owner, fn.name, [v.type for v in values], source_fp_context=self.source_fp_context)
                arguments = ", ".join("{arg" + str(i) + "}" for i in range(len(values)))
                binding = {"args": [v.type for v in values], "result": ir["result"],
                    "cpp": ir["cpp_name"] + "(h, {self}" + (", " + arguments if arguments else "") + ")"}
                lowered = T.Value(ir["result"], "call", values, {"key": key, "receiver": False, "binding": binding,
                    "callee_cpp": ir['cpp_name'], 'preserve_argument_indices':
                        [i for i, value in enumerate(values) if self.session.is_unused_null_formal(key, i) and value.type != T.UNUSED_FORMAL_NULL]})
                ring_param_policy.authorize(self,node,path,lowered)
                return lowered
            if key in self.contract.get("calls", {}):
                values, binding = self.session.bound_arguments(self, key, node.args, path)
                self.session.require_host_dependencies(self.leaf, key, binding)
                self.require_phase(binding, path)
                return T.Value(binding["result"], "call", values, {"key": key, "receiver": False, "binding": binding})
        result = super()._expr(node, path)
        character_stun_policy.authorize(self,node,path,result)
        character_reincarnate_policy.authorize(self,node,path,result)
        ring_param_policy.authorize(self,node,path,result)
        producer_key=result.data.get('key') if isinstance(result.data,dict) else None
        if producer_key in ('context::scheduleParticleDraws','context::MEGA_CLOVER_PARTICLE_DRAWS'):
            if not getattr(self.session,'_particle_producer_validated',False):
                particle_draws_policy.validate(self.program,self.contract)
                self.session._particle_producer_validated=True
        if producer_key in ('item::canStartNewRecipe','item::bondedBaseItem'):
            if not getattr(self.session,'_recomb_producer_validated',False):
                recombobulator_policy.validate(self.program,self.contract)
                self.session._recomb_producer_validated=True
        if result.op in ('param_named', 'param_modified') and 'param_keys' in self.contract and str(result.data) not in self.contract['param_keys']:
            raise T.Unsupported(path, 'unknown literal parameter key:' + str(result.data))
        if result.op == "param_modified" and not self.contract.get("mutable_param_layout_authenticated", False):
            raise T.Unsupported(path, "mutable ParamGroup layout is not authenticated")
        if result.op == "call":
            key = result.data["key"]
            if key in ('item::addDynamicType', 'item::removeDynamicType'):
                # External dynamic receivers still call real actual-kind
                # Runtime tables. This is not generic external_entry_required
                # metadata, nor permission to recursively expand ordinary AST.
                self.session.require_host_dependencies(self.leaf, key, result.data['binding'])
            else:
                self.session.host_calls.add(key)
        return result

    def require_static_receiver(self, callee, name, binding, path):
        # The one old constructor retains its separately source-audited owned
        # factory restriction. New static atoms require explicit class proof.
        if (name == 'CoreDamageSource.new' and binding.get('restriction') == 'single_self_damage_source_assignment' and
                'receiver_class' not in binding and 'receiver_symbol' not in binding):
            return
        symbol, source = binding.get('receiver_symbol'), binding.get('receiver_class')
        visible, pending = set(), [self.owner]
        while pending:
            owner = pending.pop()
            if owner in visible:
                continue
            visible.add(owner)
            info = self.program.classes[owner]
            if (any(enum.name == symbol for enum in info.decl.enums) or
                    any(var.is_const and var.name == symbol for var in info.decl.vars)):
                raise T.Unsupported(path, 'static class receiver is shadowed by a source-visible enum/constant:' + name)
            pending.extend(key for key in (info.base, info.outer) if key is not None)
        if (type(callee).__name__ != 'AttrExpr' or type(callee.recv).__name__ != 'IdentExpr' or
                not symbol or callee.recv.name != symbol or symbol in self.locals or symbol in self.fields):
            raise T.Unsupported(path, 'static class receiver is shadowed or lacks explicit class identity proof:' + name)
        matches = [key for key, info in self.program.classes.items() if info.decl.name == symbol]
        resolved = self.program.by_tree[self.owner.split('/')[0]].get(symbol) or self.program.by_name.get(symbol)
        if matches != [source] or resolved != source:
            raise T.Unsupported(path, 'static receiver must resolve its unique actual class_name:' + name)
        target = self.program.method(source, callee.attr)
        if target is None or target[0] != source or not target[1].is_static:
            raise T.Unsupported(path, 'static receiver method is not owned/static in the certified class:' + name)


class Compiler:
    def __init__(self, program, contract, *, automatic_scalar_state=True):
        self.program, self.contract = program, T.normalize_contract(contract)
        self.automatic_scalar_state = automatic_scalar_state
        self.methods, self.active, self.order, self.host_calls = {}, set(), [], set()
        self.scalar_fields, self.scalar_plans, self.scalar_proofs = {}, {}, {}
        self.scalar_plan_fields = {}
        self.late_prepare_audits = {}
        self.scalar_fresh_ready_audits = {}
        self.scalar_candidates = None
        self.scalar_candidates_by_leaf = {}
        self.placement_audits, self.placement_tails = {}, {}
        self.callbacks, self.callback_order = {}, []
        self.signal_schema = None
        self.timer_names = {}
        self.mutation_cache, self.mutation_active = {}, set()
        self.parameter_domains = {}
        self.required_entries = {}
        self.diagnostic_entries, self.pruned_diagnostics = {}, {}
        self.empty_environment_ifs, self.pruned_empty_environment_ifs = {}, {}
        self.light_origin_condition, self.lowered_light_origin_conditions = None, {}
        self.engineer_fixed_guards, self.pruned_engineer_guards = {}, {}
        self.pending_runtime_entries, self.resolved_runtime_entries = set(), {}
        self.mandatory_runtime_entries = set()
        self.fanout_getters = {}
        self.unused_null_formals = set()
        self.stat_display_prefixes, self.lowered_stat_display_prefixes = {}, {}
        self.stack_truth_consumers = {}
        self.stack_truth_nodes = stack_truth_projection.validate(self.program, self.contract)
        if self.contract.get(stack_truth_projection.POLICY, {}).get('enabled') is True:
            self.mandatory_runtime_entries.add(stack_truth_projection.ENTRY)
        self.validate_source_bindings()
        self.layout_planning_context = S.PlanningContext(self.program, self.contract)

    def method_mutations(self, name):
        if name in self.mutation_cache:
            return self.mutation_cache[name]
        if name in self.mutation_active:
            return {'fields': set(), 'properties': set(), 'unknown': True}
        ir = next((row for row in self.order if row['cpp_name'] == name), None)
        if ir is None:
            return {'fields': set(), 'properties': set(), 'unknown': True}
        lowerer = SessionLowerer(self, ir['leaf'], ir['owner'])
        result = {'fields': set(), 'properties': set(), 'unknown': False}
        def merge(effect):
            result['fields'].update(effect['fields'])
            result['properties'].update(effect['properties'])
            result['unknown'] |= effect['unknown']
        def statements(body):
            for stmt in body:
                op = stmt['op']
                if op in ('assign','compound_assign'):
                    if stmt['target'].op == 'field':
                        result['fields'].add(stmt['target'].data)
                    merge(lowerer.mutation_effects(stmt['value']))
                elif op == 'property_assign':
                    result['properties'].add(stmt['property'])
                    merge(lowerer.mutation_effects(stmt['receiver']))
                    merge(lowerer.mutation_effects(stmt['value']))
                elif op in ('let','eval','return'):
                    if stmt['value'] is not None:
                        merge(lowerer.mutation_effects(stmt['value']))
                elif op == 'if':
                    for condition, branch in stmt['branches']:
                        merge(lowerer.mutation_effects(condition));statements(branch)
                    statements(stmt['else'])
                elif op in ('for_view', 'for_array'):
                    merge(lowerer.mutation_effects(stmt['sequence']));statements(stmt['body'])
                elif op == 'while':
                    merge(lowerer.mutation_effects(stmt['condition']));statements(stmt['body'])
                elif op == 'match':
                    merge(lowerer.mutation_effects(stmt['selected']))
                    for patterns, branch in stmt['arms']:
                        for pattern in patterns:
                            merge(lowerer.mutation_effects(pattern))
                        statements(branch)
                else:
                    result['unknown'] = True
        self.mutation_active.add(name)
        try:
            statements(ir['body'])
        finally:
            self.mutation_active.remove(name)
        self.mutation_cache[name] = result
        return result

    def audit_trigger_entry(self, leaf):
        target = self.program.method(leaf, 'trigger')
        if target is not None and target[0] != 'gd_core/CoreItem.gd' and 'trigger' not in self.contract.get('entry_points', {}):
            raise T.Unsupported(target[0] + '::trigger', 'leaf trigger override requires generated trigger entry/common-frame dispatch')

    def signals(self):
        if self.signal_schema is None:
            path = Path(__file__).resolve().parents[1] / 'catalog' / 'signals.py'
            module = F.module('static_v1_callback_signals', path)
            schema = module.load_schema()
            if schema['runtime_raw_sha256'] != F.sha(F.RUNTIME.read_bytes()):
                raise T.Unsupported('signal_schema', 'runtime identity differs')
            if self.program.identities and schema['recipe_sha256'] != self.program.identities['recipe_sha256']:
                raise T.Unsupported('signal_schema', 'recipe identity differs')
            if self.program.identities and (schema['parser_effective_sha256'] != self.program.identities['parser_effective_sha256'] or
                    schema['source_dll_sha256'] != self.program.identities['target_dll_sha256']):
                raise T.Unsupported('signal_schema', 'parser/producer DLL identity differs')
            for name, expected in schema['cpp_sources'].items():
                if F.sha((F.NATIVE / 'versions/1.1.10' / name).read_bytes()) != expected:
                    raise T.Unsupported('signal_schema', 'frozen producer C++ identity differs:' + name)
            self.signal_schema = schema
        return self.signal_schema

    def emitter(self, lowerer, node, path):
        if type(node).__name__ == 'LitExpr' and node.kind == 'null':
            return T.Value('emitter', 'constant', data='h.rule_entity_emitter(no_entity)'), 'null'
        name = F.symbol_path(node)
        if name in ('ctx', 'ctx.combat'):
            proof = self.contract['callback_connect'].get('receiver_field')
            lowerer.require_literal_receiver({'receiver_field': proof}, name, path)
            return T.Value('emitter', 'constant', data='h.rule_' + ('context' if name == 'ctx' else 'combat') + '_emitter()'), name
        value = lowerer.expr(node, path)
        if value.type not in ('item', 'character'):
            raise T.Unsupported(path, 'signal emitter needs item/character,Context,Combat or typed null')
        return T.Value('emitter', 'call', [value], {'key': 'emitter::entity', 'receiver': False,
            'binding': {'cpp': 'h.rule_entity_emitter({arg0})', 'ready_effect': 'readonly_no_dispatch'}}), value.type

    def callback(self, leaf, name, payload, path):
        if tuple(payload) not in PAYLOAD_SLOTS:
            raise T.Unsupported(path, 'signal payload has no typed EventArgs transport:' + str(payload))
        target = self.program.method(leaf, name)
        if target is None:
            raise T.Unsupported(path, 'literal callback method missing on actual receiver leaf:' + name)
        owner, fn = target
        token = (leaf, owner, name, tuple(payload))
        if token in self.callbacks:
            record = self.callbacks[token]
            if record.get('error'):
                error = record['error']
                raise T.Unsupported(error['path'], error['reason'])
            return record
        if len(self.callback_order) >= 65535:
            raise T.Unsupported(path, 'callback MethodId capacity')
        record = {'method_id': len(self.callback_order), 'leaf': leaf, 'owner': owner, 'name': name,
                  'payload': list(payload), 'provided': list(payload[:len(fn.params)]), 'cpp_name': None}
        # Reserve before compilation: registering oneself is deferred, not a
        # recursive call. The complete body is still compiled before admission.
        self.callbacks[token] = record
        self.callback_order.append(record)
        try:
            ir = self.compile(leaf, owner, name, record['provided'], 'void', discard_return=True)
        except T.Unsupported as error:
            # A script can have multiple registered aliases. A failed deferred
            # closure must remain failed on the next alias/entry, not turn its
            # reserved MethodId into an apparently valid callback.
            record['error'] = {'path': error.path, 'reason': error.reason}
            raise
        record['cpp_name'] = ir['cpp_name']
        return record

    def lower_connection(self, lowerer, args, path):
        binding = self.contract['callback_connect']
        lowerer.require_phase(binding, path)
        if not 3 <= len(args) <= 4:
            raise T.Unsupported(path, 'connectForCombat requires 3 or 4 source arguments')
        if any(type(arg).__name__ != 'LitExpr' or arg.kind != 'str' for arg in args[1:3]):
            raise T.Unsupported(path, 'signal and callback names must be static string literals')
        signal, method = args[1].val, args[2].val
        row = self.signals()['by_name'].get(signal)
        if row is None:
            raise T.Unsupported(path, 'unknown/non-Bus literal signal:' + signal)
        emitter, domain = self.emitter(lowerer, args[0], path + '.args[0]')
        effects = lowerer.discarded_effects(args[3], path + '.args[3]') if len(args) == 4 else []
        callback = self.callback(lowerer.leaf, method, row['payload'], path + '.args[2]')
        lowered = dict(binding)
        lowered['cpp'] = binding['cpp'].replace('{signal_key}', str(row['key'])).replace('{callback_id}', str(callback['method_id']))
        lowered['registers_callback'] = callback['method_id']
        lowered['registered_signal'] = signal
        lowered['emitter_domain'] = domain
        self.host_calls.add(binding['source_method'])
        return T.Value('void', 'call', [emitter] + effects,
                       {'key': binding['source_method'], 'receiver': False, 'binding': lowered})

    def lower_literal_signal_emit(self, lowerer, node, path):
        key = 'core_bus::emitSignal'
        binding = self.contract.get('literal_signal_emits', {}).get(key)
        if binding is None or F.symbol_path(node.callee.recv) != 'ctx.bus':
            raise T.Unsupported(path, 'literal signal emit requires its exact certified ctx.bus receiver')
        lowerer.require_literal_receiver(binding, 'ctx.bus', path)
        lowerer.require_phase(binding, path)
        args = node.args
        typed_signals = binding.get('typed_payload_signals', {})
        allowed = {binding['signal'], *binding.get('additional_signals', []), *typed_signals}
        if (len(args) != 3 or type(args[0]).__name__ != 'IdentExpr' or args[0].name != 'self' or
                type(args[1]).__name__ != 'LitExpr' or args[1].kind != 'str' or args[1].val not in allowed or
                type(args[2]).__name__ != 'ArrayExpr' or len(args[2].elems) != 1):
            raise T.Unsupported(path, 'literal signal emit requires self,allowed literal signal,and one typed payload')
        typed = typed_signals.get(args[1].val)
        if typed is None and (type(args[2].elems[0]).__name__ != 'IdentExpr' or args[2].elems[0].name != 'self'):
            raise T.Unsupported(path, 'literal item signal requires exact [self] payload')
        payload_types = typed['payload'] if typed else ['item']
        row = self.signals()['by_name'].get(args[1].val)
        if row is None or row['payload'] != payload_types:
            raise T.Unsupported(path, 'literal signal payload differs from its authenticated schema')
        # The Source AttrCall evaluates emitter then Array elements before its
        # ctx.bus receiver. No String/Array value is transported to the Host.
        emitter = lowerer.expr(args[0], path + '.args[0]')
        payload = lowerer.expr(args[2].elems[0], path + '.args[2].elements[0]')
        receiver = lowerer.expr(node.callee.recv, path + '.callee.recv')
        if receiver.type != 'core_bus' or emitter.type != 'item' or payload.type != payload_types[0]:
            raise T.Unsupported(path, 'literal emit receiver/payload has no fixed typed domain')
        bound = dict(binding, payload=payload_types, emits_signals=[row['name']])
        bound['cpp'] = (typed['cpp'] if typed else binding['cpp']).replace('{signal_key}', str(row['key']))
        self.host_calls.add(key)
        return T.Value('void', 'call', [receiver, emitter, payload], {'key': key, 'receiver': True,
            'binding': bound, 'args_before_receiver': True, 'literal_signal': row['name']})

    def lower_literal_bus_connection(self,lowerer,node,path):
        key='core_bus::connectEvent'
        binding=self.contract['literal_bus_connections'][key]
        if F.symbol_path(node.callee.recv)!='ctx.bus':
            raise T.Unsupported(path,'literal Bus connection requires exact certified ctx.bus')
        lowerer.require_literal_receiver(binding,'ctx.bus',path)
        if self.program.fields(lowerer.leaf).get('ctx',(None,))[0]!='gd_core/CoreItem.gd':
            raise T.Unsupported(path,'literal Bus actual leaf shadows its certified CoreItem context')
        lowerer.require_phase(binding,path)
        args=node.args
        if (len(args)!=4 or type(args[1]).__name__!='LitExpr' or args[1].kind!='str' or
                args[1].val not in binding['signals'] or type(args[2]).__name__!='IdentExpr' or
                args[2].name!='self' or type(args[3]).__name__!='LitExpr' or args[3].kind!='str'):
            raise T.Unsupported(path,'literal Bus connection needs item,literal charge signal,self,literal method')
        row=self.signals()['by_name'].get(args[1].val)
        if row is None or row['payload']!=binding['payload']:
            raise T.Unsupported(path,'literal Bus connection payload differs from Source schema')
        # Frozen AttrCall initializes all four arguments BEFORE ctx.bus. The
        # literal names carry no effects;the receiver object argument is self.
        emitter=(T.Value('item','constant',data='no_entity') if type(args[0]).__name__=='LitExpr' and
                 args[0].kind=='null' else lowerer.expr(args[0],path+'.args[0]'))
        receiver=lowerer.expr(args[2],path+'.args[2]')
        bus=lowerer.expr(node.callee.recv,path+'.callee.recv')
        if emitter.type!='item' or receiver.type!='item' or bus.type!='core_bus':
            raise T.Unsupported(path,'literal Bus connection requires its fixed Item/self/Bus domains')
        callback=self.callback(lowerer.leaf,args[3].val,row['payload'],path+'.args[3]')
        bound=dict(binding,registers_callback=callback['method_id'],registered_signal=row['name'],
                   emitter_domain='null' if emitter.op=='constant' and emitter.data=='no_entity' else 'item')
        bound['cpp']=binding['cpp'].replace('{signal_key}',str(row['key'])).replace('{callback_id}',str(callback['method_id']))
        self.host_calls.add(key)
        return T.Value('void','call',[bus,emitter,receiver],{'key':key,'receiver':True,
            'binding':bound,'args_before_receiver':True})

    def lower_literal_callback_fanout(self, lowerer, key, args, path):
        binding = self.contract['literal_callback_fanouts'][key]
        lowerer.require_phase(binding, path)
        if lowerer.current_method == '_readyInit':
            raise T.Unsupported(path, 'Prepare-only callback fanout cannot run from ready')
        if len(args) != 1 or type(args[0]).__name__ != 'LitExpr' or args[0].kind != 'str':
            raise T.Unsupported(path, 'fixed callback fanout requires one literal method name')
        if self.program.fields(lowerer.leaf).get('ctx', (None,))[0] != 'gd_core/CoreItem.gd':
            raise T.Unsupported(path, 'fanout actual leaf context field is not the certified CoreItem context')
        rows = [self.signals()['by_name'].get(name) for name in binding['ordered_signals']]
        if any(row is None or row['payload'] != ['i64', 'event'] for row in rows):
            raise T.Unsupported(path, 'fixed callback fanout payload differs from the actual signal schema')
        callback = self.callback(lowerer.leaf, args[0].val, ['i64', 'event'], path + '.args[0]')
        source_owner = key.rsplit('::', 1)[0]
        # Helper locals belong to CoreItem's frame,not to its caller. Each
        # getter still resolves virtual self against the actual receiver leaf.
        getters = SessionLowerer(self, lowerer.leaf, source_owner, source_fp_context=lowerer.source_fp_context)
        calls = []
        for row in rows:
            first, second = [getters.expr(node, path + '.fanout.' + row['name'] + f'.getter[{i}]')
                             for i, node in enumerate(self.fanout_getters[key])]
            if first.type != 'character' or second.type != 'character':
                raise T.Unsupported(path, 'fanout getters need their exact nullable Character domain')
            bound = dict(binding, registers_callback=callback['method_id'], registered_signal=row['name'],
                         emitter_domain='character', forbidden_during_ready=True, emits_signals=[])
            bound['cpp'] = binding['cpp'].replace('{signal_key}', str(row['key'])).replace('{callback_id}', str(callback['method_id']))
            calls.append(T.Value('void', 'call', [first, second], {'key': key, 'receiver': False, 'binding': bound}))
        lowerer.used_fields.update(getters.used_fields)
        self.host_calls.add(key)
        return T.Value('void', 'void_sequence', calls, {'source_method': key})

    def lower_timer_factory(self, lowerer, key, args, path):
        binding = self.contract['timer_factories'][key]
        lowerer.require_phase(binding, path)
        operation = binding['operation']
        arities = (2, 3) if operation == 'create' else (1,) if operation == 'lookup' else ()
        if len(args) not in arities:
            raise T.Unsupported(path, 'unsupported source timer factory arity:' + key)
        if type(args[0]).__name__ != 'LitExpr' or args[0].kind != 'str':
            raise T.Unsupported(path, 'timer name must be a static string literal')
        name = args[0].val
        if name not in self.timer_names:
            if len(self.timer_names) >= 65535:
                raise T.Unsupported(path, 'literal Timer NameKey capacity')
            self.timer_names[name] = len(self.timer_names)
        bound = dict(binding)
        bound['cpp'] = binding['cpp'].replace('{name_key}', str(self.timer_names[name]))
        values = []
        if operation == 'create':
            if type(args[1]).__name__ != 'LitExpr' or args[1].kind != 'str':
                raise T.Unsupported(path, 'timer callback must be a static string literal')
            if len(args) == 2:
                multi = T.Value('bool', 'literal', data=False)
            elif type(args[2]).__name__ == 'LitExpr' and args[2].kind == 'null':
                multi = T.Value('bool', 'literal', data=False)
            else:
                multi = lowerer.expr(args[2], path + '.args[2]')
                if multi.type not in T.NUMERIC:
                    raise T.Unsupported(path, 'isMulti bool annotation requires a closed scalar/null source value')
                if multi.type != 'bool':
                    multi = T.Value('bool', 'cast', [multi])
            callback = self.callback(lowerer.leaf, args[1].val, [], path + '.args[1]') if args[1].val else None
            callback_id = callback['method_id'] if callback else 65535
            bound['cpp'] = bound['cpp'].replace('{callback_id}', str(callback_id))
            bound['timer_registers_callback'] = callback_id
            values.append(multi)
        # No synchronous callback: even a started timer runs only from the
        # explicit frame timer pass. Old script aliases remain actual TimerIds.
        bound['timer_operation'] = operation
        self.host_calls.add(key)
        return T.Value('timer', 'call', values, {'key': key, 'receiver': False, 'binding': bound,
                       'timer_name': name, 'timer_name_key': self.timer_names[name]})

    def placement_tail(self, leaf):
        """Split only the source-proven base-placement + derived-tail shape.

        Common placement already performs CoreItem.addToInventory, including
        its onAddToInventory callback. An override's suffix runs afterwards;
        each inherited suffix is a separate function so a base return does not
        accidentally return from the child's suffix as well.
        """
        if leaf in self.placement_audits:
            return self.placement_tails.get(leaf)
        audit, parts = [], []
        target = self.program.method(leaf, 'addToInventory')
        chain = []
        while target is not None:
            owner, fn = target
            if owner == 'gd_core/CoreItem.gd':
                audit.append({'owner': owner, 'method': fn.name, 'common_placement': True,
                              'source_ast_sha256': F.sha(json.dumps(F.serialize(fn), sort_keys=True,
                                  separators=(',', ':'), allow_nan=False).encode())})
                break
            key = owner + '::addToInventory'
            names = [param.name for param in fn.params]
            first = fn.body[0] if fn.body else None
            call = first.expr if type(first).__name__ == 'ExprStmt' else None
            if (len(names) != 3 or type(call).__name__ != 'SuperCallExpr' or
                    call.method != 'addToInventory' or len(call.args) != 3 or
                    any(type(arg).__name__ != 'IdentExpr' or arg.name != name
                        for arg, name in zip(call.args, names))):
                raise T.Unsupported(key + '.body[0]', 'placement override requires unconditional first super with original arguments')
            tail = fn.body[1:]
            if any(type(node).__name__ == 'IdentExpr' and node.name in names for node, _, _ in F.walk(tail)):
                raise T.Unsupported(key + '.body[1:]', 'placement tail still uses external placement parameters')
            chain.append((owner, fn, tail))
            target = self.program.method(owner, 'addToInventory', start_at_base=True)
        if chain and (not audit or not audit[0].get('common_placement')):
            raise T.Unsupported(leaf, 'placement override has no audited CoreItem placement base')
        for owner, fn, tail in reversed(chain):
            key = owner + '::addToInventory'
            lowerer = SessionLowerer(self, leaf, owner)
            body = lowerer.statements(tail, '$.body[1:]')
            def check_void(statements):
                for stmt in statements:
                    if stmt['op'] == 'return' and stmt['value'] is not None:
                        raise T.Unsupported(key, 'placement tail returns a value')
                    if stmt['op'] == 'if':
                        for _, branch in stmt['branches']:
                            check_void(branch)
                        check_void(stmt['else'])
                    elif stmt['op'] in ('for_view', 'for_array', 'while'):
                        check_void(stmt['body'])
                    elif stmt['op'] == 'match':
                        for _, branch in stmt['arms']:
                            check_void(branch)
            check_void(body)
            ir = {'owner': owner, 'name': fn.name, 'leaf': leaf, 'params': [], 'result': 'void',
                  'body': body, 'fields': lowerer.used_fields, 'param_reads': lowerer.param_reads,
                  'cpp_name': T.cpp_name(owner + '@' + leaf, 'placement_tail'),
                  'source_node_path': '$.body[1:]', 'placement_tail': True}
            parts.append(ir)
            self.order.append(ir)
            audit.append({'owner': owner, 'method': fn.name, 'source_node_path': '$.body[1:]',
                'source_ast_sha256': F.sha(json.dumps(F.serialize(fn), sort_keys=True,
                    separators=(',', ':'), allow_nan=False).encode()),
                'tail_ast_sha256': F.sha(json.dumps(F.serialize(tail), sort_keys=True,
                    separators=(',', ':'), allow_nan=False).encode()), 'cpp_name': ir['cpp_name']})
        result = None
        if parts:
            if len(parts) == 1:
                result = parts[0]['cpp_name']
            else:
                result = T.cpp_name(leaf, 'combined_placement_tail')
                wrapper = {'owner': parts[-1]['owner'], 'name': 'addToInventory', 'leaf': leaf,
                    'params': [], 'result': 'void', 'fields': {}, 'param_reads': [], 'cpp_name': result,
                    'placement_tail': True, 'source_node_path': 'composed inherited suffixes',
                    'body': [{'op': 'eval', 'value': T.Value('void', 'call', [], {
                        'key': part['owner'] + '::placement_tail', 'receiver': False,
                        'binding': {'cpp': part['cpp_name'] + '(h, {self})'},
                        'callee_cpp': part['cpp_name']})} for part in parts]}
                self.order.append(wrapper)
        self.placement_audits[leaf], self.placement_tails[leaf] = audit, result
        return result

    def scalar_binding(self, leaf, key):
        owner, _ = key.rsplit('::', 1)
        if not owner.startswith('gd_core_items/'):
            raise T.Unsupported(key, 'base/identity field requires an explicit Host storage binding')
        if leaf not in self.scalar_candidates_by_leaf:
            self.scalar_candidates_by_leaf[leaf] = T.field_candidates(self.program,
                contract=self.contract, owner_scope=self.program.lineage(leaf))
        selected = self.scalar_fields.setdefault(leaf, set())
        def add(target):
            if target in selected:
                return
            declared_owner, name = target.rsplit('::', 1)
            found = next((v for v in self.program.classes[declared_owner].decl.vars if v.name == name), None)
            if found is None or found.is_const:
                raise T.Unsupported(target, 'scalar field declaration missing or constant')
            selected.add(target)
            for node, _, _ in F.walk(found.init):
                if type(node).__name__ == 'IdentExpr' and node.name in self.program.fields(declared_owner):
                    dependency_owner, dependency = self.program.fields(declared_owner)[node.name]
                    if not dependency.is_const:
                        add(dependency_owner + '::' + dependency.name)
        add(key)
        selected_snapshot = frozenset(selected)
        # A Compiler owns one source/contract/candidate universe. Repeated reads
        # of the same leaf fields need the same layout, not another full plan.
        # Failed additions leave selected enlarged, so they cannot hit an older
        # successful plan. Only publish the snapshot after all checks succeed.
        if self.scalar_plan_fields.get(leaf) == selected_snapshot:
            return self.scalar_plans[leaf]._bindings(leaf)[key]
        plan = S.plan_layout(self.program, {0: leaf}, selected,
                             candidates=self.scalar_candidates_by_leaf[leaf], contract=self.contract,
                             context=self.layout_planning_context)
        if any(row.kind == 'initializer_phase' for row in plan.obligations(leaf)):
            raise T.Unsupported(key, 'declaration initializer requires an unavailable pre-setup phase adapter')
        self.scalar_plans[leaf] = plan
        self.scalar_plan_fields[leaf] = selected_snapshot
        return plan._bindings(leaf)[key]

    def finalize_scalars(self, leaf):
        if leaf not in self.scalar_plans:
            return
        ready = self.entry(leaf, '_readyInit') if '_readyInit' in self.contract['entry_points'] else None
        plan = self.scalar_plans[leaf]
        callbacks = {row['method_id']: row for row in self.callback_order if row['leaf'] == leaf}
        if late_scalar_tail_policy.authenticate(self.program,self.contract,leaf) is not None:
            prepare=self.entry(leaf,'onPrepare')
            inputs=late_scalar_tail_policy.proof_inputs(self.program,self.contract,leaf,
                ready,self.order,lambda name:self.entry(leaf,name),prepare=prepare,callbacks=callbacks)
            proofs=S.prove_ready(plan,leaf,inputs.ready,inputs.methods,inputs.resolve_entry,
                callbacks=inputs.callbacks,prepare=inputs.prepare,deferred_fields=inputs.deferred_fields)
            self.late_prepare_audits[leaf]=inputs.audit
        elif late_prepare_policy.authenticate(self.program, self.contract, leaf) is not None:
            prepare = self.entry(leaf, 'onPrepare')
            inputs = late_prepare_policy.proof_inputs(self.program, self.contract, leaf,
                ready, self.order, lambda name: self.entry(leaf, name), prepare=prepare, callbacks=callbacks)
            proofs = S.prove_ready(plan, leaf, inputs.ready, inputs.methods, inputs.resolve_entry,
                callbacks=inputs.callbacks, prepare=inputs.prepare, deferred_fields=inputs.deferred_fields)
            self.late_prepare_audits[leaf] = inputs.audit
        else:
            view = source_identifier_projection.ready_proof_inputs(self.program, self.contract, leaf,
                ready, self.order, lambda name: self.entry(leaf, name), phase='fresh_ready')
            proofs = S.prove_ready(plan, leaf, view['ready'], view['methods'], view['resolve_entry'],
                                   callbacks=callbacks)
            if view['audit'] is not None:
                self.scalar_fresh_ready_audits[leaf] = view['audit']
        plan.bindings(leaf, proofs=proofs)
        self.scalar_proofs[leaf] = proofs

    def audit_initializers(self, leaf):
        """Do not silently drop effects of fields outside the selected slots."""
        common = {'gd_core/CoreItem.gd', 'gd_core_items/Item.gd', 'gd_core_items/Bag.gd', 'gd_core_items/Weapon.gd'}
        selected = self.scalar_fields.get(leaf, set())
        ring_ignored = ring_projection_policy.ignored_fields(self.program, self.contract, leaf)
        inert = []
        def literal(node, owner, active=None):
            kind = type(node).__name__
            if kind == 'LitExpr':
                return True
            if kind in ('ArrayExpr', 'DictExpr'):
                children = node.elems if kind == 'ArrayExpr' else [x for pair in node.pairs for x in pair]
                return all(literal(child, owner, active) for child in children)
            if kind == 'UnaryExpr' and node.op in ('-', '+') and type(node.expr).__name__ == 'LitExpr':
                return True
            if kind == 'AttrExpr':
                return T.Lowerer(self.program, owner, self.contract).enum(F.symbol_path(node)) is not None
            if kind == 'IdentExpr' and node.name in self.program.fields(owner):
                declaring, var = self.program.fields(owner)[node.name]
                key = declaring + '::' + var.name
                active = set() if active is None else set(active)
                if var.is_const and key not in active:
                    active.add(key)
                    return literal(var.init, declaring, active)
            return False
        for owner in reversed(self.program.lineage(leaf)):
            if owner in common:
                continue # separately source-audited common lifecycle/State fields
            for var in self.program.classes[owner].decl.vars:
                key = owner + '::' + var.name
                if key in ring_ignored:
                    continue
                if var.is_const or var.init is None or key in selected:
                    continue
                if not literal(var.init, owner):
                    raise T.Unsupported(key, 'unmodeled effect/FP initializer outside scalar state')
                inert.append(key)
        return inert

    def validate_source_bindings(self):
        """Explicit Host/null domains are bound to real frozen source bodies.

        The key can be an external item call,but its documented base method
        must exist verbatim. Actual leaf overrides remain generated entries.
        """
        # Authenticate enabled sealed leaves even if a foreign Host binding
        # would otherwise bypass every pre-lower hook. Contract/program stay
        # immutable for this Compiler;node scope/shadow checks still run.
        chess_source_policy.guard_contract(self.contract)
        if self.contract.get(chess_source_policy.POLICY,{}).get('enabled') is True:
            self._chess_nodes=chess_source_policy.validate(self.program,self.contract)
        chess_protocol_policy.guard_contract(self.contract)
        if self.contract.get(chess_protocol_policy.POLICY,{}).get('enabled') is True:
            self._chess_protocol_nodes=chess_protocol_policy.validate(self.program,self.contract)
        lovers_source_policy.guard_contract(self.contract)
        if self.contract.get(lovers_source_policy.POLICY,{}).get('enabled') is True:
            self._lovers_source_nodes=lovers_source_policy.validate(self.program,self.contract)
        card_counts_policy.guard_contract(self.contract)
        if self.contract.get(card_counts_policy.POLICY,{}).get('enabled') is True:
            self._card_counts_nodes=card_counts_policy.validate(self.program,self.contract)
        card_chain_policy.guard_contract(self.contract)
        if self.contract.get(card_chain_policy.POLICY,{}).get('enabled') is True:
            self._card_chain_nodes=card_chain_policy.validate(self.program,self.contract)
        wand_source_policy.guard_contract(self.contract)
        strong_vampiric_source_policy.guard_contract(self.contract)
        if self.contract.get(wand_source_policy.POLICY,{}).get('enabled') is True:
            self._wand_nodes=wand_source_policy.validate(self.program,self.contract)
        if self.contract.get(strong_vampiric_source_policy.POLICY,{}).get('enabled') is True:
            self._strong_vampiric_nodes=strong_vampiric_source_policy.validate(self.program,self.contract)
        tesla_source_policy.guard_contract(self.contract)
        if self.contract.get(tesla_source_policy.POLICY,{}).get('enabled') is True:
            self._tesla_nodes=tesla_source_policy.validate(self.program,self.contract)
        ultima_source_policy.guard_contract(self.contract)
        if self.contract.get(ultima_source_policy.POLICY,{}).get('enabled') is True:
            self._ultima_nodes=ultima_source_policy.validate(self.program,self.contract)
            self._ultima_authenticated=True
        rainbow_source_policy.guard_contract(self.contract)
        if self.contract.get(rainbow_source_policy.POLICY,{}).get('enabled') is True:
            self._rainbow_nodes=rainbow_source_policy.validate(self.program,self.contract)
        cupcake_source_policy.guard_contract(self.contract)
        if self.contract.get(cupcake_source_policy.POLICY,{}).get('enabled') is True:
            self._cupcake_source_nodes=cupcake_source_policy.validate(self.program,self.contract)
        prismatic_source_policy.guard_contract(self.contract)
        if self.contract.get(prismatic_source_policy.POLICY,{}).get('enabled') is True:
            self._prismatic_source_nodes=prismatic_source_policy.validate(self.program,self.contract)
            self._prismatic_source_authenticated=True
        evil_hat_source_policy.guard_contract(self.contract)
        if self.contract.get(evil_hat_source_policy.POLICY,{}).get('enabled') is True:
            self._evil_hat_source_nodes=evil_hat_source_policy.validate(self.program,self.contract)
        laboratory_policy.guard_contract(self.contract)
        if self.contract.get(laboratory_policy.POLICY,{}).get('enabled') is True:
            self._laboratory_nodes=laboratory_policy.validate(self.program,self.contract)
        pestilence_diag_policy.guard_contract(self.contract)
        if self.contract.get(pestilence_diag_policy.POLICY,{}).get('enabled') is True:
            pestilence_diag_policy.validate(self.program,self.contract)
        chain_whip_connection_policy.guard_contract(self.contract)
        if self.contract.get(chain_whip_connection_policy.POLICY,{}).get('enabled') is True:
            chain_whip_connection_policy.validate(self.program,self.contract)
        serpent_mana_stack_policy.guard_contract(self.contract)
        if self.contract.get(serpent_mana_stack_policy.POLICY,{}).get('enabled') is True:
            serpent_mana_stack_policy.validate(self.program,self.contract)
            self._serpent_mana_authenticated=True
        strong_demonic_diag_policy.guard_contract(self.contract)
        if self.contract.get(strong_demonic_diag_policy.POLICY,{}).get('enabled') is True:
            strong_demonic_diag_policy.validate(self.program,self.contract)
            self._strong_demonic_diag_authenticated=True
        bewitchment_policy.guard_contract(self.contract)
        if self.contract.get(bewitchment_policy.POLICY,{}).get('enabled') is True:
            bewitchment_policy.validate(self.program,self.contract)
            self._bewitchment_authenticated=True
        artifact_fatigue_policy.guard_contract(self.contract)
        if self.contract.get(artifact_fatigue_policy.POLICY,{}).get('enabled') is True:
            artifact_fatigue_policy.validate(self.program,self.contract)
            self._artifact_fatigue_authenticated=True
        inventory_iteration_policy.guard_contract(self.contract)
        if self.contract.get(inventory_iteration_policy.POLICY,{}).get('enabled') is True:
            inventory_iteration_policy.validate(self.program,self.contract)
            self._inventory_iteration_authenticated=True
        thor_source_policy.guard_contract(self.contract)
        if self.contract.get(thor_source_policy.POLICY,{}).get('enabled') is True:
            thor_source_policy.validate(self.program,self.contract)
            self._thor_source_authenticated=True
        eat_current_policy.guard_contract(self.program,self.contract)
        if self.contract.get(eat_current_policy.POLICY,{}).get('enabled') is True:
            eat_current_policy.validate(self.program,self.contract)
            self._eat_current_authenticated=True
        ukulele_loop_policy.guard_contract(self.contract)
        if self.contract.get(ukulele_loop_policy.POLICY,{}).get('enabled') is True:
            ukulele_loop_policy.validate(self.program,self.contract)
            self._ukulele_loop_authenticated=True
        ice_lethal_policy.guard_contract(self.contract)
        if self.contract.get(ice_lethal_policy.POLICY,{}).get('enabled') is True:
            ice_lethal_policy.validate(self.program,self.contract)
            self._ice_lethal_authenticated=True
        bomb_stack_policy.guard_contract(self.contract)
        if self.contract.get(bomb_stack_policy.POLICY,{}).get('enabled') is True:
            bomb_stack_policy.validate(self.program,self.contract)
            self._bomb_stack_authenticated=True
        cold_shop_ready_policy.guard_contract(self.contract)
        if self.contract.get(cold_shop_ready_policy.POLICY,{}).get('enabled') is True:
            self._cold_shop_ready_node=cold_shop_ready_policy.validate(self.program,self.contract)
        pumpkin_descriptor_policy.guard_contract(self.contract)
        if self.contract.get(pumpkin_descriptor_policy.POLICY,{}).get('enabled') is True:
            self._pumpkin_descriptor_node=pumpkin_descriptor_policy.validate(self.program,self.contract)
        cold_connection_policy.guard_contract(self.contract)
        if self.contract.get(cold_connection_policy.POLICY,{}).get('enabled') is True:
            self._cold_connection_nodes=cold_connection_policy.validate(self.program,self.contract)
        for policy,flag in ((random_stacks_policy,'_random_stacks_authenticated'),
                            (fullbody_truth_policy,'_fullbody_truth_authenticated'),
                            (dual_stamina_policy,'_dual_stamina_authenticated'),
                            (thunder_count_policy,'_thunder_count_authenticated'),
                            (thunder_charge_policy,'_thunder_charge_authenticated')):
            if self.contract.get(policy.POLICY,{}).get('enabled') is True:
                policy.validate(self.program,self.contract)
                setattr(self,flag,True)
        if self.contract.get(consume_dispatch_policy.POLICY,{}).get('enabled') is True:
            consume_dispatch_policy.validate(self.program,self.contract)
            self._consume_dispatch_authenticated=True
        if self.contract.get(spike_inventory_policy.POLICY,{}).get('enabled') is True:
            spike_inventory_policy.validate(self.program,self.contract)
            self._spike_inventory_authenticated=True
        if self.contract.get(perpetuum_policy.POLICY,{}).get('enabled') is True:
            perpetuum_policy.validate(self.program,self.contract)
            self._perpetuum_authenticated=True
        if self.contract.get(late_scalar_tail_policy.SECTION,{}).get('enabled') is True:
            # Authentication checks the complete two-leaf policy,even if
            # a Host replacement would bypass all scalar finalization.
            late_scalar_tail_policy.authenticate(self.program,self.contract,late_scalar_tail_policy.EVER)
        if self.contract.get(stamina_capability_policy.POLICY,{}).get('enabled') is True:
            stamina_capability_policy.validate(self.program,self.contract)
        if self.contract.get(combat_tail_policy.POLICY,{}).get('enabled') is True:
            combat_tail_policy.validate(self.program,self.contract)
            self._combat_tail_authenticated=True
        if self.contract.get(mr_struggles_policy.POLICY,{}).get('enabled') is True:
            mr_struggles_policy.validate(self.program,self.contract)
            self._mr295_authenticated=True
        cpp_hashes = {}
        for key, binding in self.contract.get('literal_methods', {}).items():
            if 'tail_overloads' not in binding:
                continue
            source_method = binding.get('source_method', '')
            if '::' not in source_method or binding.get('tail_evaluation') != 'source_arguments_before_receiver':
                raise T.Unsupported(key, 'literal tail requires its exact source method and operand-order contract')
            owner, method = source_method.rsplit('::', 1)
            target = self.program.method(owner, method) if owner in self.program.classes else None
            if target is None or target[0] != owner or not target[1].params or target[1].params[0].type_ann != 'String':
                raise T.Unsupported(key, 'literal tail source must own its first String key parameter')
            options = binding['tail_overloads']
            if not isinstance(options, list) or not options:
                raise T.Unsupported(key, 'literal tail needs fixed overload rows;no generic value arguments')
            supported = (set(T.CPP_TYPES) | set(self.contract.get('views', {}))) - {'void'}
            for row in options:
                if row.get('result') not in supported | {'void'} or not isinstance(row.get('cpp'), str):
                    raise T.Unsupported(key, 'literal tail needs one fixed typed result and C++ binding')
                if len(row.get('args', [])) != len(target[1].params) - 1 or any(typ not in supported | {'null'} for typ in row.get('args', [])):
                    raise T.Unsupported(key, 'literal tail has an unknown type or unproven/default arity')
                for i, typ in enumerate(row['args']):
                    if typ == 'null' and (target[1].params[i + 1].type_ann != 'float' or
                            row.get('null_tail', {}).get(str(i)) != 'float_zero_after_nonnull_receiver'):
                        raise T.Unsupported(key, 'literal Null selector requires this exact source Float parameter')
            if self.program.identities:
                proof = self.contract.get('source_bindings', {}).get(key)
                if not proof or proof.get('source') != owner or proof.get('method') != method:
                    raise T.Unsupported(key, 'literal tail requires an authenticated source method/hash binding')
        if T.arrays_enabled(self.contract):
            policy, source = self.contract['typed_arrays'], self.contract.get('typed_arrays_source', {})
            families = policy.get('families', {})
            expected = {'item_array': {'element': 'item', 'cpp': 'arrays::ItemArray', 'empty_cpp': 'h.rule_item_array_empty()'},
                        'i64_array': {'element': 'i64', 'cpp': 'arrays::IntArray', 'empty_cpp': 'h.rule_int_array_empty()'}}
            refs = {row['path']: row['sha256'] for row in source.get('frozen_cpp', [])}
            required = {'native_sim_cpp/versions/1.1.10/gd_rt.hpp', 'native_sim_cpp/versions/1.1.10/gd_rt.cpp',
                        'native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp', 'native_sim_cpp/versions/1.1.10/gen/shards/shard_14.cpp'}
            if (families != expected or not required.issubset(refs) or
                    source.get('scope') != 'flat_item_i64_arrays_only' or
                    policy.get('fresh_enum_producers') != ['static::CoreConst.getBuffs', 'static::CoreConst.getDebuffs', 'static::CoreConst.getStacks']):
                raise T.Unsupported('typed_arrays', 'Array schema needs exact two families/fresh-producer/source scope')
            if self.program.identities and (
                    source.get('reference_dll_sha256') != self.program.identities['target_dll_sha256'] or
                    source.get('parser_effective_sha256') != self.program.identities['parser_effective_sha256']):
                raise T.Unsupported('typed_arrays_source', 'Array DLL/emitter identity differs')
            header = source.get('header', {})
            if (header.get('path') != 'native_sim_cpp/static_v1/generator/typed_arrays.hpp' or
                    F.sha((F.ROOT / header['path']).read_bytes()) != header.get('sha256')):
                raise T.Unsupported('typed_arrays_source', 'typed Array header identity differs')
            for name, expected_hash in refs.items():
                if F.sha((F.ROOT / name).read_bytes()) != expected_hash:
                    raise T.Unsupported('typed_arrays_source', 'frozen Array implementation differs:' + name)
        projected = {name for name, signature in self.contract.get('entry_points', {}).items() if 'native_truth_projection' in signature}
        for name in projected:
            signature = self.contract['entry_points'][name]
            if (name not in NATIVE_TRUTH_ENTRIES or signature['native_truth_projection'] != 'numeric_or_null' or
                    signature.get('method', name) != name or signature.get('args') != ['item'] or signature.get('result') != 'bool'):
                raise T.Unsupported(name, 'truth projection is limited to the five exact Native item predicate entries')
        if projected:
            source = self.contract.get('native_truth_projection_source', {})
            refs = {row['path']: row['sha256'] for row in source.get('frozen_cpp', [])}
            required = {'native_sim_cpp/versions/1.1.10/gd_rt.hpp', 'native_sim_cpp/versions/1.1.10/gd_rt.cpp',
                        'native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp', 'native_sim_cpp/versions/1.1.10/gen/shards/shard_08.cpp'}
            if (not required.issubset(refs) or set(source.get('entries', [])) != NATIVE_TRUTH_ENTRIES or
                    source.get('scope') != 'native_entry_truth_consumers_only'):
                raise T.Unsupported('native_truth_projection_source', 'Native projection needs its exact five-entry consumer/source proof')
            if self.program.identities and (
                    source.get('reference_dll_sha256') != self.program.identities['target_dll_sha256'] or
                    source.get('parser_effective_sha256') != self.program.identities['parser_effective_sha256']):
                raise T.Unsupported('native_truth_projection_source', 'Native predicate DLL/emitter identity differs')
            for name, expected in refs.items():
                if F.sha((F.ROOT / name).read_bytes()) != expected:
                    raise T.Unsupported('native_truth_projection_source', 'Native predicate source identity differs:' + name)
        for name, binding in self.contract.get('static_calls', {}).items():
            if ('receiver_class' in binding or 'receiver_symbol' in binding) and self.program.identities:
                proof = self.contract.get('source_bindings', {}).get('static::' + name)
                if not proof or proof.get('source') != binding.get('receiver_class') or proof.get('method') != name.rsplit('.', 1)[1]:
                    raise T.Unsupported(name, 'static class atom needs its exact source method/hash binding')
        for name, signature in self.contract.get('entry_points', {}).items():
            if signature.get('dependency_only') is True and not (
                    name in ('onStateChanged_bool', 'onStateChanged_i64', 'onStateChanged_f64') and
                    signature.get('method') == 'onStateChanged' and
                    signature.get('args') == [name.rsplit('_', 1)[1]] and signature.get('result') == 'void' or
                    chess_protocol_policy.dependency_entry(self.contract,name,signature)):
                raise T.Unsupported(name, 'dependency-only roots require the explicit typed onStateChanged alias contract')
        for key, attr in self.contract.get('attributes', {}).items():
            if attr.get('write') and key not in self.contract.get('attribute_source_bindings', {}):
                raise T.Unsupported(key, 'mutable attribute needs an authenticated source-field binding')
        for key, binding in self.contract.get("source_bindings", {}).items():
            source, method = binding["source"], binding["method"]
            target = self.program.method(source, method)
            if target is None or target[0] != source:
                raise T.Unsupported(key, "source-bound method missing")
            path = self.program.classes[source].source
            actual = F.sha(self.program.sources[path].encode("utf8"))
            ast_hash = F.sha(json.dumps(F.serialize(target[1]), sort_keys=True, separators=(",", ":"), allow_nan=False).encode())
            if actual != binding["effective_source_sha256"] or ast_hash != binding["method_ast_sha256"]:
                raise T.Unsupported(key, "Host source binding changed")
            for ref in binding.get("frozen_cpp", []):
                name = ref["path"]
                if name not in cpp_hashes:
                    cpp_hashes[name] = F.sha((F.ROOT / name).read_bytes())
                if cpp_hashes[name] != ref["sha256"]:
                    raise T.Unsupported(key, "frozen C++ Host reference changed")
        for key, binding in self.contract.get('attribute_source_bindings', {}).items():
            source, field = binding['source'], binding['field']
            info = self.program.classes.get(source)
            decl = next((row for row in info.decl.vars if row.name == field), None) if info else None
            if decl is None:
                raise T.Unsupported(key, 'source-bound attribute field missing')
            actual = F.sha(self.program.sources[info.source].encode('utf8'))
            ast_hash = F.sha(json.dumps(F.serialize(decl),sort_keys=True,separators=(',',':'),allow_nan=False).encode())
            if actual != binding['effective_source_sha256'] or ast_hash != binding['field_ast_sha256']:
                raise T.Unsupported(key, 'attribute source-field binding changed')
            attr = self.contract['attributes'][key]
            if attr.get('write') and T.ANNOTATIONS.get(decl.type_ann) != attr['write']['coerce']:
                if key == context_bool_policy.ATTRIBUTE:
                    self._context_bool_writer_nodes = context_bool_policy.validate(self.program, self.contract)
                else:
                    raise T.Unsupported(key, 'attribute setter coercion differs from source annotation')
            for ref in binding.get('frozen_cpp', []):
                name = ref['path']
                if name not in cpp_hashes:
                    cpp_hashes[name] = F.sha((F.ROOT/name).read_bytes())
                if cpp_hashes[name] != ref['sha256']:
                    raise T.Unsupported(key, 'frozen C++ attribute setter reference changed')
        truths = self.contract.get('identity_truth', {})
        if truths:
            for typ, binding in truths.items():
                T.validate_identity_truth_binding(typ,binding,'identity_truth.' + typ)
            source = self.contract.get('identity_truth_source', {})
            required = {'native_sim_cpp/versions/1.1.10/gd_rt.hpp', 'native_sim_cpp/versions/1.1.10/gd_rt.cpp'}
            refs = {row['path']: row['sha256'] for row in source.get('frozen_cpp', [])}
            if not required.issubset(refs) or source.get('representation') != 'object_or_null':
                raise T.Unsupported('identity_truth_source','object/Null truth needs frozen runtime header/implementation proof')
            if (self.program.identities and source.get('reference_dll_sha256') != self.program.identities['target_dll_sha256']):
                raise T.Unsupported('identity_truth_source','reference DLL identity differs')
            for name, expected in refs.items():
                if name not in cpp_hashes:
                    cpp_hashes[name] = F.sha((F.ROOT/name).read_bytes())
                if cpp_hashes[name] != expected:
                    raise T.Unsupported('identity_truth_source','frozen truth implementation changed:' + name)
        indexed = {typ: view for typ, view in self.contract.get('views', {}).items() if 'indexed' in view}
        if indexed:
            for typ, view in indexed.items():
                T.validate_view_index_binding(typ, view, 'views.' + typ + '.indexed')
            source = self.contract.get('view_index_source', {})
            refs = {row['path']: row['sha256'] for row in source.get('frozen_cpp', [])}
            required = 'native_sim_cpp/versions/1.1.10/gd_rt.cpp'
            if required not in refs or source.get('operand_order') != 'unspecified_function_arguments':
                raise T.Unsupported('view_index_source', 'index needs frozen bounds/conversion and unsequenced-operand proof')
            if self.program.identities and (
                    source.get('reference_dll_sha256') != self.program.identities['target_dll_sha256'] or
                    source.get('parser_effective_sha256') != self.program.identities['parser_effective_sha256']):
                raise T.Unsupported('view_index_source', 'index reference DLL/emitter identity differs')
            for name, expected in refs.items():
                if name not in cpp_hashes:
                    cpp_hashes[name] = F.sha((F.ROOT / name).read_bytes())
                if cpp_hashes[name] != expected:
                    raise T.Unsupported('view_index_source', 'frozen index implementation changed:' + name)
        if self.contract.get('local_numeric_phases', {}).get('enabled') is True:
            source = self.contract.get('local_numeric_phase_source', {})
            refs = {row['path']: row['sha256'] for row in source.get('frozen_cpp', [])}
            required = {'native_sim_cpp/versions/1.1.10/gd_rt.hpp', 'native_sim_cpp/versions/1.1.10/gd_rt.cpp'}
            if not required.issubset(refs) or source.get('scope') != 'straight_line_unannotated_i64_f64_locals':
                raise T.Unsupported('local_numeric_phase_source', 'local phase lowering needs explicit frozen numeric/source scope')
            if self.program.identities and (
                    source.get('reference_dll_sha256') != self.program.identities['target_dll_sha256'] or
                    source.get('parser_effective_sha256') != self.program.identities['parser_effective_sha256']):
                raise T.Unsupported('local_numeric_phase_source', 'local phase reference DLL/emitter identity differs')
            for name, expected in refs.items():
                if name not in cpp_hashes:
                    cpp_hashes[name] = F.sha((F.ROOT / name).read_bytes())
                if cpp_hashes[name] != expected:
                    raise T.Unsupported('local_numeric_phase_source', 'frozen local numeric implementation changed:' + name)
        if T.cell_literals_enabled(self.contract):
            T.validate_cell_literal_binding(self.contract, 'readonly_cell_literals')
            source = self.contract.get('readonly_cell_literal_source', {})
            refs = {row['path']: row['sha256'] for row in source.get('frozen_cpp', [])}
            required = 'native_sim_cpp/versions/1.1.10/gd_rt.cpp'
            if required not in refs or source.get('scope') != 'const_vector2_literal_paths_and_table_size_int_iteration':
                raise T.Unsupported('readonly_cell_literal_source', 'cell literal lowering needs frozen constructor/index/Int iteration proof')
            if self.program.identities and (
                    source.get('reference_dll_sha256') != self.program.identities['target_dll_sha256'] or
                    source.get('parser_effective_sha256') != self.program.identities['parser_effective_sha256']):
                raise T.Unsupported('readonly_cell_literal_source', 'cell reference DLL/emitter identity differs')
            for name, expected in refs.items():
                if name not in cpp_hashes:
                    cpp_hashes[name] = F.sha((F.ROOT / name).read_bytes())
                if cpp_hashes[name] != expected:
                    raise T.Unsupported('readonly_cell_literal_source', 'frozen cell implementation changed:' + name)
        self.validate_source_dead_diagnostics(cpp_hashes)
        self.validate_empty_environment_ifs(cpp_hashes)
        self.validate_light_origin_condition(cpp_hashes)
        self.validate_charge_closure_bindings(cpp_hashes)
        self.validate_literal_callback_fanouts(cpp_hashes)
        self.validate_origin_item_guards(cpp_hashes)
        self.validate_unused_null_formals()
        self.validate_stat_display_prefix(cpp_hashes)
        self.validate_engineer_box_bindings(cpp_hashes)

    def validate_engineer_box_bindings(self,cpp_hashes):
        cfg=self.contract.get('engineer_box_closure',{})
        connections=self.contract.get('literal_bus_connections',{})
        if cfg.get('enabled') is not True:
            if connections:raise T.Unsupported('literal_bus_connections','Engineer connection needs its explicit Source closure gate')
            return
        owner='gd_core_items/Exclusive/EngineerBox.gd'
        if cfg.get('owner')!=owner or cfg.get('execution_domain')!='fresh_public_cabi_eb_relay_false':
            raise T.Unsupported('engineer_box_closure','only the exact fresh public-CABI Engineer relay domain is certified')
        if self.program.identities and (cfg.get('reference_dll_sha256')!=self.program.identities['target_dll_sha256'] or
                cfg.get('parser_effective_sha256')!=self.program.identities['parser_effective_sha256']):
            raise T.Unsupported('engineer_box_closure','Engineer DLL/parser identity differs')
        if cfg.get('runtime_sha256')!=F.sha(F.RUNTIME.read_bytes()):
            raise T.Unsupported('engineer_box_closure','Engineer registered runtime identity differs')
        expected={'source_method':'gd_core/CoreEventBus.gd::connectEvent','receiver_field':'gd_core/CoreItem.gd::ctx',
            'receiver_path':'ctx.bus','signals':['charge_emitted'],'payload':['item'],
            'source_shape':'nullable_item_literal_self_literal','phase':'after_setup','emits_signals':[],
            'cpp':'h.rule_engineer_bus_connect({recv}, {arg0}, {arg1}, {signal_key}, {callback_id})'}
        if connections!={'core_bus::connectEvent':expected}:
            raise T.Unsupported('literal_bus_connections','only exact charge_emitted Item/self/literal Bus connection is certified')
        seed=owner+'::onItemInsideEmittedCharge'
        if (cfg.get('callback_seed')!={'method':'onItemInsideEmittedCharge','signal':'charge_emitted','signal_key':114,'payload':['item']} or
                self.contract.get('helper_signatures',{}).get(seed)!={'args':['item'],'result':'void'}):
            raise T.Unsupported(seed,'Engineer candidate signature needs its exact Item signal payload seed')
        row=self.signals()['by_name'].get('charge_emitted')
        if row is None or row['key']!=114 or row['payload']!=['item']:
            raise T.Unsupported(seed,'Engineer payload differs from authenticated signal schema')
        presence=cfg.get('presence',{})
        runtime=json.loads(F.RUNTIME.read_bytes())
        actual=[];declaring=set();witnesses=[]
        for kind,item in enumerate(runtime['items'].values()):
            leaf=item['script'].removeprefix('res://')
            found=self.program.method(leaf,'emitCharge')
            if found:
                actual.append(kind);declaring.add(found[0])
                witnesses.append({'wire_id':kind,'script':leaf,'declaring_owner':found[0]})
        seven={'gd_core_items/Exclusive/'+name+'.gd' for name in
               ('Battery','ChargeSplitter','CogBadge','ConTrapTron','Generator','LightningStaff','ManaCrystal')}
        if (declaring!=seven or presence.get('method')!='emitCharge' or presence.get('registered_ids')!=actual or
                presence.get('declaring_owners')!=sorted(declaring) or presence.get('witnesses')!=witnesses):
            raise T.Unsupported('engineer_box_closure','emitCharge presence must match all frozen registered inheritance,not IR success')
        calls=self.contract.get('calls',{})
        if (calls.get('item::emitCharge')!={'args':['f64'],'result':'void',
                'cpp':'h.rule_engineer_emit_charge({recv}, {arg0})','phase':'after_setup','external_entry_required':['emitCharge']} or
                self.contract.get('entry_points',{}).get('emitCharge')!={'args':['f64'],'result':'void','optional':True}):
            raise T.Unsupported('item::emitCharge','Engineer external call needs exact optional receiver-kind F64 table')
        literal=self.contract.get('literal_methods',{}).get('item::has_method',{})
        if literal!={'keys':{'emitCharge':0},'result':'bool','cpp':'h.rule_engineer_has_emit_charge({recv})',
                     'phase':'after_setup','ready_effect':'readonly_no_dispatch','emits_signals':[]}:
            raise T.Unsupported('item::has_method','only literal emitCharge Source presence is certified')
        proofs=self.contract.get('source_bindings',{})
        required_proofs={'item::has_method':(owner,'canApplyEffect'),
            'core_bus::connectEvent':('gd_core/CoreEventBus.gd','connectEvent'),
            'engineer_box::callback_seed':(owner,'onItemInsideEmittedCharge'),
            'engineer_box::fixed_false_if':(owner,'onPrepare'),
            'item::emitCharge':('gd_core_items/Exclusive/Battery.gd','emitCharge')}
        for key,(source,method) in required_proofs.items():
            proof=proofs.get(key,{})
            if proof.get('source')!=source or proof.get('method')!=method:
                raise T.Unsupported(key,'Engineer interface lacks its exact Source method proof')
        cpp_texts={}
        for leaf in sorted(declaring):
            proof=proofs.get('engineer_box::emitCharge::'+leaf,{})
            if proof.get('source')!=leaf or proof.get('method')!='emitCharge':
                raise T.Unsupported(leaf,'missing actual sender declaration Source proof')
            symbol='Gd__'+leaf.removesuffix('.gd').replace('/','__')
            found=False
            for ref in proof.get('frozen_cpp',[]):
                if ref['path'] not in cpp_texts:cpp_texts[ref['path']]=(F.ROOT/ref['path']).read_text(encoding='utf8')
                text=cpp_texts[ref['path']];marker='bool '+symbol+'::has_own_method'
                if marker in text and 'case SYM_GEN_emitCharge_' in text.split(marker,1)[1].split('\n}',1)[0]:found=True
            if not found:
                raise T.Unsupported(leaf,'emitCharge presence lacks its actual C++ has_own_method case')
        guard=cfg.get('fixed_false_if',{})
        target=self.program.method(owner,'onPrepare')
        if (not target or target[0]!=owner or guard.get('owner')!=owner or guard.get('method')!='onPrepare' or
                guard.get('node_path')!='$.body[0]' or guard.get('receiver_field')!='gd_core/CoreItem.gd::ctx' or
                not isinstance(guard.get('reason'),str) or not guard['reason'].strip()):
            raise T.Unsupported('engineer_box_closure','exact Engineer owner/method/complete If proof required')
        fn=target[1];stmt=fn.body[0] if fn.body else None
        source=F.sha(self.program.sources[self.program.classes[owner].source].encode())
        ast=F.sha(json.dumps(F.serialize(stmt),sort_keys=True,separators=(',',':'),allow_nan=False).encode())
        if source!=guard.get('effective_source_sha256') or ast!=guard.get('if_ast_sha256'):
            raise T.Unsupported(owner,'Engineer complete If/source identity changed')
        condition=stmt.branches[0][0] if type(stmt).__name__=='IfStmt' and len(stmt.branches)==1 else None
        left=condition.left if type(condition).__name__=='BinExpr' else None
        if (type(condition).__name__!='BinExpr' or condition.op!='and' or type(left).__name__!='BinExpr' or
                left.op!='!=' or F.symbol_path(left.left)!='ctx' or type(left.right).__name__!='LitExpr' or
                left.right.kind!='null' or F.symbol_path(condition.right)!='ctx.eb_relay_mirrored' or stmt.else_body or
                len(stmt.branches[0][1])!=1 or type(stmt.branches[0][1][0]).__name__!='ReturnStmt' or
                stmt.branches[0][1][0].expr is not None or self.program.fields(owner).get('ctx',(None,))[0]!='gd_core/CoreItem.gd' or
                any(param.name=='ctx' for param in fn.params) or any(type(node).__name__=='VarStmt' and node.name=='ctx' for node,_,_ in F.walk(fn))):
            raise T.Unsupported(owner,'Engineer false guard is not its exact unshadowed Context read/return')
        required={'native_sim_cpp/versions/1.1.10/'+name for name in ('engine_wrapper.cpp','gd_rt.cpp','native_inline_dispatch.hpp',
            'gen/shards/shard_00.cpp','gen/shards/shard_07.cpp','gen/shards/shard_12.cpp','gen/shards/shard_15.cpp')}
        refs={ref['path']:ref['sha256'] for ref in cfg.get('frozen_cpp',[])}
        runtime_refs={ref['path']:ref['sha256'] for ref in cfg.get('runtime_cpp',[])}
        if not required<=refs.keys() or set(runtime_refs)!={'native_sim_cpp/static_v1/generator/engineer_box_atoms.inc'}:
            raise T.Unsupported(owner,'Engineer domain needs frozen defaults/public-wrapper/bus/bridge proof')
        for filename,expected_hash in (refs|runtime_refs).items():
            if filename not in cpp_hashes:cpp_hashes[filename]=F.sha((F.ROOT/filename).read_bytes())
            if cpp_hashes[filename]!=expected_hash:raise T.Unsupported(filename,'Engineer frozen Source/bridge changed')
        self.engineer_fixed_guards[(owner,'onPrepare','$.body[0]')]=dict(guard,execution_domain=cfg['execution_domain'])

    def validate_stat_display_prefix(self, cpp_hashes):
        policy = self.contract.get('stat_display_override_prefix', {})
        if not policy.get('enabled'):
            return
        key = 'gd_core_items/Greatsword.gd::getStaminaCost'
        field = 'gd_core/CoreItem.gd::statDisplayOverrides'
        if (policy.get('execution_domain') != 'fresh_public_cabi_null_display_overrides' or
                policy.get('field') != field or policy.get('slot') != 2 or
                policy.get('actual_mask') != 'all_null_no_writer_transport' or
                set(policy.get('methods', {})) != {key} or
                policy.get('truth_cpp') != 'h.template rule_stat_display_truth<2>({self})' or
                policy.get('value_cpp') != 'h.template rule_stat_display_f64_assume_truth<2>({self})'):
            raise T.Unsupported('stat_display_override_prefix', 'only the exact fresh-CABI slot2 prefix is certified')
        source = self.contract.get('stat_display_override_prefix_source', {})
        if self.program.identities and any(source.get(name) != self.program.identities.get(name) for name in
                ('parser_effective_sha256', 'recipe_sha256')):
            raise T.Unsupported('stat_display_override_prefix', 'prefix parser/recipe identity differs')
        if self.program.identities and source.get('reference_dll_sha256') != self.program.identities.get('target_dll_sha256'):
            raise T.Unsupported('stat_display_override_prefix', 'prefix reference DLL identity differs')
        declaring, name = field.split('::')
        info = self.program.classes.get(declaring)
        declaration = next((row for row in info.decl.vars if row.name == name), None) if info else None
        digest = lambda value: F.sha(json.dumps(F.serialize(value), sort_keys=True, separators=(',', ':'), allow_nan=False).encode())
        if (declaration is None or declaration.type_ann != 'Array' or
                source.get('field_ast_sha256') != digest(declaration) or
                source.get('field_effective_source_sha256') != F.sha(self.program.sources[info.source].encode('utf8'))):
            raise T.Unsupported('stat_display_override_prefix', 'prefix base-field declaration/initialization changed')
        # Opening a Source writer/Array alias is a separate domain change. The
        # raw Source setter is deliberately NOT a Host atom here.
        for group in ('calls', 'static_calls', 'literal_tail_calls'):
            if any(key.rsplit('::', 1)[-1].rsplit('.', 1)[-1] in ('setStat', 'set', 'set_index')
                   for key in self.contract.get(group, {})):
                raise T.Unsupported('stat_display_override_prefix', 'display writer or reflective setter capability is not certified')
        if field in self.contract.get('fields', {}) or any(
                key.rsplit('::', 1)[-1].rsplit('.', 1)[-1] == name for key in self.contract.get('attributes', {})):
            raise T.Unsupported('stat_display_override_prefix', 'general display Array/alias access is not certified')
        if key in self.contract.get('calls', {}):
            raise T.Unsupported(key, 'prefix opt-in must retain the actual getter body,not a whole-method Host atom')
        required = {'native_sim_cpp/versions/1.1.10/engine_wrapper.cpp',
            'native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp',
            'native_sim_cpp/versions/1.1.10/gen/shards/shard_01.cpp',
            'native_sim_cpp/versions/1.1.10/gd_rt.hpp', 'native_sim_cpp/versions/1.1.10/gd_rt.cpp',
            'native_sim_cpp/static_v1/kernel_api.cpp', 'native_sim_cpp/static_v1/runtime/battle_state.hpp',
            'native_sim_cpp/static_v1/generator/stat_display_prefix_atoms.inc'}
        refs = {row['path']: row['sha256'] for row in source.get('implementation', [])}
        if set(refs) != required:
            raise T.Unsupported('stat_display_override_prefix', 'prefix needs its complete input/writer/initialization/Host boundary')
        for path, expected in refs.items():
            if path not in cpp_hashes:
                cpp_hashes[path] = F.sha((F.ROOT / path).read_bytes())
            if cpp_hashes[path] != expected:
                raise T.Unsupported('stat_display_override_prefix', 'prefix implementation/writer boundary changed:' + path)
        owner, method = key.split('::')
        target = self.program.method(owner, method)
        binding = self.contract.get('source_bindings', {}).get(key)
        if not target or target[0] != owner or not binding or binding.get('source') != owner or binding.get('method') != method:
            raise T.Unsupported(key, 'prefix needs its exact source-bound method')
        row = policy['methods'][key]
        local, index_ast = stat_display_prefix_shape(target[1])
        if (row.get('local') != local or row.get('index_ast') != index_ast or
                row.get('prefix_ast_sha256') != digest(target[1].body[:2])):
            raise T.Unsupported(key, 'cached-read/guard-return Source prefix changed')
        # The source enum expression is not replaced with an arbitrary runtime
        # index. Frozen Greatsword C++ independently binds this expression to2.
        if F.symbol_path(target[1].body[0].init.key) != 'CoreConst.ItemStat.StaminaCost':
            raise T.Unsupported(key, 'only the frozen StaminaCost enum expression is supported')
        self.stat_display_prefixes[key] = row

    def lower_stat_display_prefix(self, lowerer, fn, key):
        row = self.stat_display_prefixes.get(key)
        if row is None:
            return [], fn.body
        field = self.contract['stat_display_override_prefix']['field']
        owner, _ = self.program.fields(lowerer.leaf).get('statDisplayOverrides', (None, None))
        if owner is None or owner + '::statDisplayOverrides' != field:
            raise T.Unsupported(key, 'statDisplayOverrides is shadowed instead of the authenticated CoreItem field')
        local, index_ast = stat_display_prefix_shape(fn)
        digest = F.sha(json.dumps(F.serialize(fn.body[:2]), sort_keys=True, separators=(',', ':'), allow_nan=False).encode())
        if (local != row['local'] or index_ast != row['index_ast'] or digest != row['prefix_ast_sha256']):
            raise T.Unsupported(key, 'prefix changed after validation')
        def read(typ, cpp):
            return T.Value(typ, 'call', [], {'key': key + '#display_prefix', 'receiver': False,
                'binding': {'args': [], 'result': typ, 'cpp': cpp, 'emits_signals': [],
                            'ready_effect': 'readonly_no_dispatch'}})
        policy = self.contract['stat_display_override_prefix']
        value = None if lowerer.discard_returns else read('f64', policy['value_cpp'])
        prefix = [{'op': 'if', 'branches': [(read('bool', policy['truth_cpp']),
                   [{'op': 'return', 'value': value}])], 'else': []}]
        self.lowered_stat_display_prefixes[lowerer.leaf] = {'source_method': key, 'slot': 2,
            'source_reads': 1, 'prefix_ast_sha256': digest, 'domain': policy['execution_domain']}
        return prefix, fn.body[2:]

    def is_unused_null_formal(self, key, index):
        return (key, index) in self.unused_null_formals

    def validate_unused_null_formals(self):
        policies = self.contract.get('unused_literal_null_formals', {})
        if not policies:
            return
        key = 'gd_core_items/Potion.gd::activate'
        if set(policies) != {key}:
            raise T.Unsupported('unused_literal_null_formals', 'only the explicit Potion.activate unused animationOverride slot is certified')
        row = policies[key]
        if row.get('source_method') != key or row.get('formals') != [{'index': 3, 'name': 'animationOverride'}] or row.get('cpp_type') != 'std::nullptr_t':
            raise T.Unsupported(key, 'unused Null formal requires its exact Source index/name and dedicated type')
        target = self.program.method('gd_core_items/Potion.gd', 'activate')
        if target is None or target[0] != 'gd_core_items/Potion.gd' or len(target[1].params) <= 3:
            raise T.Unsupported(key, 'unused Null formal declaration changed')
        fn, index = target[1], 3
        param = fn.params[index]
        if (param.name != 'animationOverride' or param.type_ann is not None or
                type(param.default).__name__ != 'LitExpr' or param.default.kind != 'null'):
            raise T.Unsupported(key, 'unused formal must be unannotated with a literal Null default')
        nodes = list(F.walk(fn.body)) + [entry for later in fn.params[index+1:] for entry in F.walk(later.default)]
        if any((type(node).__name__ == 'IdentExpr' and node.name == param.name) or
               (type(node).__name__ == 'VarStmt' and node.name == param.name) or
               (type(node).__name__ == 'ForStmt' and node.var == param.name) for node, _, _ in nodes):
            raise T.Unsupported(key, 'unused Null formal is read/written/forwarded by body or a later default')
        signature = self.contract.get('helper_signatures', {}).get(key)
        if signature and (len(signature.get('args', [])) != len(fn.params) or signature['args'][index] is not None):
            raise T.Unsupported(key, 'unused Null formal cannot acquire a fabricated identity/numeric contract')
        proof = self.contract.get('source_bindings', {}).get(key, {})
        if proof.get('source') != target[0] or proof.get('method') != fn.name:
            raise T.Unsupported(key, 'unused Null formal needs its full Source AST/hash binding')
        if 'native_sim_cpp/versions/1.1.10/gen/shards/shard_11.cpp' not in {row['path'] for row in proof.get('frozen_cpp', [])}:
            raise T.Unsupported(key, 'unused Null formal lacks its actual frozen Potion callee proof')
        self.unused_null_formals.add((key, index))

    def validate_origin_item_guards(self, cpp_hashes):
        if not T.origin_guards_enabled(self.contract):
            return
        policy = self.contract['origin_item_guards']
        expected = {'class_symbol': 'Item', 'class_source': 'gd_core_items/Item.gd',
            'class_cpp_meta': 'META_Gd__gd_core_items__Item', 'narrow_methods': ['character'],
            'is_cpp': 'h.rule_origin_is({arg0}, static_v1::OriginClass::item)',
            'narrow_cpp': 'h.rule_origin_as_item_assume_guard({arg0})'}
        if any(policy.get(key) != value for key, value in expected.items()):
            raise T.Unsupported('origin_item_guards', 'only positive frozen Item/Origin.character guards are supported')
        proof = self.contract.get('origin_item_guard_source', {})
        if proof.get('scope') != 'positive_item_same_origin_value_or_readonly_event_local':
            raise T.Unsupported('origin_item_guard_source', 'Origin guard requires its exact stable-value/read-only-event scope')
        if self.program.identities and (
                proof.get('reference_dll_sha256') != self.program.identities['target_dll_sha256'] or
                proof.get('parser_effective_sha256') != self.program.identities['parser_effective_sha256']):
            raise T.Unsupported('origin_item_guard_source', 'Origin guard DLL/emitter identity differs')
        source = expected['class_source']
        if (source not in self.program.classes or self.program.classes[source].decl.name != 'Item' or
                F.sha(self.program.sources[source].encode()) != proof.get('class_effective_source_sha256')):
            raise T.Unsupported('origin_item_guard_source', 'frozen Item source class proof differs')
        attr = self.contract.get('attributes', {}).get('event::origin', {})
        calls = self.contract.get('calls', {}).get('event::getOrigin', [])
        calls = calls if isinstance(calls, list) else [calls]
        if (attr.get('type') != 'origin' or attr.get('readonly') is not True or attr.get('write') or
                attr.get('cpp') != 'h.rule_event_origin({recv})' or len(calls) != 1 or
                calls[0].get('args') != [] or calls[0].get('result') != 'origin' or
                calls[0].get('cpp') != 'h.rule_event_origin({recv})' or
                self.contract.get('views', {}).get('origin', {}).get('cpp') != 'static_v1::OriginRef'):
            raise T.Unsupported('origin_item_guard_source', 'Origin guard requires the exact immutable CoreEvent origin reads')
        getter = self.contract.get('source_bindings', {}).get('event::getOrigin', {})
        field = self.contract.get('attribute_source_bindings', {}).get('event::origin', {})
        if self.program.identities and (getter.get('source') != 'gd_core/CoreEvent.gd' or getter.get('method') != 'getOrigin' or
                field.get('source') != 'gd_core/CoreEvent.gd' or field.get('field') != 'origin'):
            raise T.Unsupported('origin_item_guard_source', 'Origin reads lack their actual CoreEvent source/hash bindings')
        refs = {ref['path']: ref['sha256'] for ref in proof.get('frozen_cpp', []) + proof.get('runtime_cpp', [])}
        required = {'native_sim_cpp/versions/1.1.10/gd_rt.cpp',
            'native_sim_cpp/versions/1.1.10/native_inline_dispatch.hpp',
            'native_sim_cpp/versions/1.1.10/gen/shards/shard_01.cpp',
            'native_sim_cpp/versions/1.1.10/gen/hdrs/Gd__gd_core_items__Item.hpp',
            'native_sim_cpp/static_v1/generator/origin_ref.hpp', 'native_sim_cpp/static_v1/generator/origin_atoms.inc'}
        if not required.issubset(refs):
            raise T.Unsupported('origin_item_guard_source', 'Origin guard lacks frozen class/getter/runtime implementation evidence')
        for filename, expected_hash in refs.items():
            if filename not in cpp_hashes:
                cpp_hashes[filename] = F.sha((F.ROOT / filename).read_bytes())
            if cpp_hashes[filename] != expected_hash:
                raise T.Unsupported(filename, 'Origin guard implementation changed')
        # shard_01's actual ManaPotion IsExpr names this exact metadata. This
        # proves class selection independently of Python's name-map overwrite.
        raw = (F.NATIVE / 'versions/1.1.10/gen/shards/shard_01.cpp').read_text(encoding='utf8')
        start = raw.find('Gd__gd_core_items__ManaPotion::fn_onManaChanged(')
        end = raw.find('\n}\n', start) if start >= 0 else -1
        if start < 0 or end < 0 or '&' + expected['class_cpp_meta'] not in raw[start:end]:
            raise T.Unsupported('origin_item_guard_source', 'frozen Source IsExpr metadata is not the certified Item class')

    def validate_literal_callback_fanouts(self, cpp_hashes):
        policies = self.contract.get('literal_callback_fanouts', {})
        if not policies:
            return
        opponent_key = 'gd_core/CoreItem.gd::connectToOpponentDebuffs'
        character_key = 'gd_core/CoreItem.gd::connectToCharacterBuffs'
        character_debuff_key = 'gd_core/CoreItem.gd::connectToCharacterDebuffs'
        opponent_buff_key = chain_whip_connection_policy.KEY
        supported = {opponent_key: {'source_method': opponent_key, 'ordered_types': [108, 109, 110],
            'ordered_signals': ['character_poison_changed', 'character_blind_changed', 'character_cold_changed'],
            'payload': ['i64', 'event'], 'getter_entry': 'opponent', 'execution_domain': 'prepare_nonnull_signal_owner',
            'phase': 'after_setup', 'forbidden_during_ready': True,
            'cpp': 'h.rule_connect_opponent_debuff({self}, {arg0}, {arg1}, {signal_key}, {callback_id})'},
            character_key: {'source_method': character_key, 'ordered_types': list(range(101, 108)),
                'ordered_signals': ['character_' + name + '_changed' for name in
                    ('lucky', 'regeneration', 'vampirism', 'spikes', 'mana', 'empower', 'heat')],
                'payload': ['i64', 'event'], 'getter_entry': 'character', 'execution_domain': 'prepare_nonnull_signal_owner',
                'phase': 'after_setup', 'forbidden_during_ready': True,
                'cpp': 'h.rule_connect_character_buff({self}, {arg0}, {arg1}, {signal_key}, {callback_id})'},
            character_debuff_key: {'source_method': character_debuff_key, 'ordered_types': [108, 109, 110],
                'ordered_signals': ['character_poison_changed', 'character_blind_changed', 'character_cold_changed'],
                'payload': ['i64', 'event'], 'getter_entry': 'character', 'execution_domain': 'prepare_nonnull_signal_owner',
                'phase': 'after_setup', 'forbidden_during_ready': True,
                'cpp': 'h.rule_connect_character_buff({self}, {arg0}, {arg1}, {signal_key}, {callback_id})'}}
        supported[opponent_buff_key]={k:v for k,v in chain_whip_connection_policy.fanout().items()
                                      if k not in ('frozen_cpp','runtime_cpp')}
        if not set(policies).issubset(supported):
            raise T.Unsupported('literal_callback_fanouts', 'only exact Source opponent-debuff,character-buff and character-debuff helpers are certified')
        required = {'native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp',
                    'native_sim_cpp/versions/1.1.10/gen/shards/shard_02.cpp',
                    'native_sim_cpp/versions/1.1.10/gen/shards/shard_06.cpp'}
        for key, binding in policies.items():
            if any(binding.get(name) != value for name, value in supported[key].items()):
                raise T.Unsupported(key, 'fanout Source helper/order/payload/Prepare domain differs')
            getter = binding['getter_entry']
            method = key.rsplit('::', 1)[1]
            target = self.program.method('gd_core/CoreItem.gd', method)
            if target is None or target[0] != 'gd_core/CoreItem.gd' or len(target[1].params) != 1:
                raise T.Unsupported(key, 'fanout helper declaration changed')
            fn = target[1]
            loop = fn.body[0] if len(fn.body) == 1 else None
            statement = loop.body[0] if type(loop).__name__ == 'ForStmt' and len(loop.body) == 1 else None
            call = statement.expr if type(statement).__name__ == 'ExprStmt' else None
            getter_nodes = [node for node, _, _ in F.walk(call) if type(node).__name__ == 'CallExpr' and F.symbol_path(node.callee) == getter]
            sequence = 'CoreConst.getBuffs()' if key in (character_key,opponent_buff_key) else 'CoreConst.getDebuffs()'
            if (type(loop).__name__ != 'ForStmt' or F.symbol_path(loop.seq) != sequence or
                    type(call).__name__ != 'CallExpr' or F.symbol_path(call.callee) != 'connectForCombat' or len(call.args) != 3 or
                    len(getter_nodes) != 2 or any(node.args for node in getter_nodes) or call.args[0] is not getter_nodes[0] or
                    F.symbol_path(call.args[1]) != getter + '().buffs[].signalName' or
                    type(call.args[1].recv.key).__name__ != 'IdentExpr' or call.args[1].recv.key.name != loop.var or
                    type(call.args[2]).__name__ != 'IdentExpr' or call.args[2].name != fn.params[0].name):
                raise T.Unsupported(key, 'fanout helper is not the exact two-getter Source loop')
            proof = self.contract.get('source_bindings', {}).get(key)
            if not proof or proof.get('source') != 'gd_core/CoreItem.gd' or proof.get('method') != method:
                raise T.Unsupported(key, 'fanout helper requires its complete source/hash binding')
            refs = {ref['path']: ref['sha256'] for ref in binding.get('frozen_cpp', [])}
            if not required.issubset(refs):
                raise T.Unsupported(key, 'fanout lacks helper/Character signals/CoreConst order Source proof')
            if key in (character_key, character_debuff_key, opponent_buff_key):
                runtime = binding.get('runtime_cpp', [])
                runtime_refs = {row['path']: row['sha256'] for row in runtime}
                if len(runtime_refs) != len(runtime) or set(runtime_refs) != {
                        'native_sim_cpp/static_v1/generator/character_buff_fanout_atoms.inc'}:
                    raise T.Unsupported(key, 'character-buff fanout requires its Prepare/Null-domain bridge proof')
                refs.update(runtime_refs)
            for filename, expected_hash in refs.items():
                if filename not in cpp_hashes:
                    cpp_hashes[filename] = F.sha((F.ROOT / filename).read_bytes())
                if cpp_hashes[filename] != expected_hash:
                    raise T.Unsupported(filename, 'fanout frozen Source implementation changed')
            self.fanout_getters[key] = getter_nodes

    def validate_charge_closure_bindings(self, cpp_hashes):
        emits = self.contract.get('literal_signal_emits', {})
        expected = {'source_method': 'gd_core/CoreEventBus.gd::emitSignal',
            'receiver_field': 'gd_core/CoreItem.gd::ctx', 'receiver_path': 'ctx.bus',
            'signal': 'charge_emitted', 'payload': ['item'], 'source_shape': 'self_literal_signal_array_self',
            'phase': 'after_setup',
            'cpp': 'h.rule_bus_emit_item({recv}, {arg0}, {signal_key}, {arg1})'}
        if emits:
            if (set(emits) != {'core_bus::emitSignal'} or
                    any(emits['core_bus::emitSignal'].get(k) != v for k, v in expected.items()) or
                    emits['core_bus::emitSignal'].get('ready_effect') == 'readonly_no_dispatch'):
                raise T.Unsupported('literal_signal_emits', 'only the certified charge_emitted self/item payload is supported')
            extra = emits['core_bus::emitSignal'].get('additional_signals', [])
            if (not isinstance(extra, list) or any(name not in ('potion_triggered', 'potion_emptied') for name in extra) or
                    len(set(extra)) != len(extra)):
                raise T.Unsupported('literal_signal_emits', 'additional item signals are limited to the two certified Potion names')
            typed = emits['core_bus::emitSignal'].get('typed_payload_signals', {})
            typed_allowed = {
                'blocked': {'payload': ['damage_result'],
                    'cpp': 'h.rule_bus_emit_damage({recv}, {arg0}, {signal_key}, {arg1})'},
                'used_heat': {'payload': ['event'],
                    'cpp': 'h.rule_bus_emit_event({recv}, {arg0}, {signal_key}, {arg1})'},
            }
            if not isinstance(typed, dict) or any(name not in typed_allowed or row != typed_allowed[name]
                                                   for name, row in typed.items()):
                raise T.Unsupported('literal_signal_emits', 'typed payload requires exact blocked DamageResult or used_heat Event schema')
            proof = self.contract.get('source_bindings', {}).get('core_bus::emitSignal')
            if self.program.identities and (not proof or proof.get('source') != 'gd_core/CoreEventBus.gd' or proof.get('method') != 'emitSignal'):
                raise T.Unsupported('literal_signal_emits', 'literal emit requires its exact source/hash binding')
        policies = self.contract.get('runtime_table_dependencies', {})
        if not policies:
            return
        charge = 'gd_core/CoreItem.gd::sendCharge'
        if not isinstance(policies, dict) or set(policies) - {charge, *DYNAMIC_RUNTIME_ATOMS}:
            raise T.Unsupported('runtime_table_dependencies', 'only exact source-owned charge/dynamic Runtime table atoms are certified')
        if set(policies) & DYNAMIC_RUNTIME_ATOMS.keys():
            self.mandatory_runtime_entries.update(DYNAMIC_RUNTIME_SIGNATURES)
            for name, (args, result) in DYNAMIC_RUNTIME_SIGNATURES.items():
                row = self.contract.get('entry_points', {}).get(name, {})
                if (row.get('args') != args or row.get('result') != result or row.get('method', name) != name or
                        row.get('optional') is True or row.get('dependency_only') is True):
                    raise T.Unsupported(name, 'dynamic Runtime table requires its exact mandatory entry signature')
        for key, policy in policies.items():
            dynamic = key in DYNAMIC_RUNTIME_ATOMS
            if dynamic:
                source_method, entries, arguments = DYNAMIC_RUNTIME_ATOMS[key]
            else:
                source_method = charge
                entries = ['onChargeEnteredCell', 'onChargeReceived', 'onChargeLeft']
                arguments = None
            if (policy.get('source_method') != source_method or
                    policy.get('dispatch_mode') != 'source_owned_synchronous_runtime_tables' or policy.get('entries') != entries):
                raise T.Unsupported(key, 'Runtime dependency policy must enumerate its exact Source-owned table closure')
            options = self.contract.get('calls', {}).get(key, [])
            options = options if isinstance(options, list) else [options]
            if not options or any(row.get('dispatches') != entries or
                    (dynamic and (row.get('args') != arguments or row.get('result') != 'void')) for row in options):
                raise T.Unsupported(key, 'Runtime dependency policy differs from the actual Host dispatch closure/signature')
            if not dynamic:
                for name, args in zip(entries, (['charge', 'i64'], ['charge'], ['charge'])):
                    row = self.contract.get('entry_points', {}).get(name, {})
                    if row.get('args') != args or row.get('result') != 'void' or row.get('method', name) != name:
                        raise T.Unsupported(key, 'charge Runtime dependency entry signature changed:' + name)
            proof = self.contract.get('source_bindings', {}).get(key)
            owner, method = source_method.rsplit('::', 1)
            if (dynamic or self.program.identities) and (not proof or proof.get('source') != owner or proof.get('method') != method):
                raise T.Unsupported(key, 'Runtime dependency needs its exact Source method binding')
            refs = {ref['path']: ref['sha256'] for ref in policy.get('frozen_cpp', []) + policy.get('runtime_cpp', [])}
            required = {'native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp',
                        'native_sim_cpp/static_v1/generator/' + ('dynamic_type_atoms.inc' if dynamic else 'charge_atoms.inc')}
            if dynamic:
                required.add('native_sim_cpp/versions/1.1.10/gen/shards/shard_13.cpp')
            if not required.issubset(refs):
                raise T.Unsupported(key, 'Runtime dependency lacks actual Source/table implementation proof')
            for filename, expected_hash in refs.items():
                if filename not in cpp_hashes:
                    cpp_hashes[filename] = F.sha((F.ROOT / filename).read_bytes())
                if cpp_hashes[filename] != expected_hash:
                    raise T.Unsupported(filename, 'Runtime table dependency implementation changed')

    def validate_source_dead_diagnostics(self, cpp_hashes):
        """One explicitly certified diagnostic block,not general dead-code folding."""
        config = self.contract.get('source_dead_diagnostics', {})
        if config.get('enabled') is not True:
            return
        domain = 'fresh_public_cabi_diagnostics_disabled'
        if config.get('execution_domain') != domain or not isinstance(config.get('entries'), list) or not config['entries']:
            raise T.Unsupported('source_dead_diagnostics', 'exact fresh public-CABI diagnostic domain and entries required')
        if self.program.identities and (
                config.get('reference_dll_sha256') != self.program.identities['target_dll_sha256'] or
                config.get('parser_effective_sha256') != self.program.identities['parser_effective_sha256']):
            raise T.Unsupported('source_dead_diagnostics', 'diagnostic reference DLL/emitter identity differs')
        required = {'native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp',
                    'native_sim_cpp/versions/1.1.10/gen/shards/shard_03.cpp',
                    'native_sim_cpp/versions/1.1.10/native_inline_dispatch.hpp',
                    'native_sim_cpp/versions/1.1.10/engine_wrapper.cpp'}
        for row in config['entries']:
            owner, name, path = row.get('owner'), row.get('method'), row.get('node_path')
            if (owner != 'gd_core_items/ManaOrb.gd' or name != 'onPrepare' or path != '$.body[0]' or
                    row.get('receiver_field') != 'gd_core/CoreItem.gd::ctx' or
                    not isinstance(row.get('reason'), str) or not row['reason'].strip()):
                raise T.Unsupported('source_dead_diagnostics', 'only the exact source-bound ManaOrb diagnostic If is supported')
            target = self.program.method(owner, name)
            if target is None or target[0] != owner:
                raise T.Unsupported(owner + '::' + name, 'diagnostic owner/method is not its actual declaration')
            fn = target[1]
            nodes = [node for node, node_path, _ in F.walk(fn) if node_path == path]
            actual_source = F.sha(self.program.sources[self.program.classes[owner].source].encode('utf8'))
            if len(nodes) != 1 or actual_source != row.get('effective_source_sha256'):
                raise T.Unsupported(owner + '::' + name, 'diagnostic effective source/node changed')
            stmt = nodes[0]
            actual_ast = F.sha(json.dumps(F.serialize(stmt), sort_keys=True, separators=(',', ':'), allow_nan=False).encode())
            if actual_ast != row.get('if_ast_sha256') or type(stmt).__name__ != 'IfStmt':
                raise T.Unsupported(owner + '::' + name + path, 'complete diagnostic If AST proof differs')
            condition = stmt.branches[0][0] if len(stmt.branches) == 1 else None
            if (stmt.else_body or type(condition).__name__ != 'BinExpr' or condition.op != 'and' or
                    F.symbol_path(condition.left) != 'ctx.rng.oracle_trace' or
                    F.symbol_path(condition.right) != 'ctx.rng._stacktrace' or
                    self.program.fields(owner).get('ctx', (None,))[0] != 'gd_core/CoreItem.gd' or
                    any(param.name == 'ctx' for param in fn.params) or
                    any(type(node).__name__ == 'VarStmt' and node.name == 'ctx' for node, _, _ in F.walk(fn))):
                raise T.Unsupported(owner + '::' + name, 'diagnostic condition/receiver is not the certified exact source read')
            refs = {ref['path']: ref['sha256'] for ref in row.get('required_frozen_cpp', [])}
            if not required.issubset(refs):
                raise T.Unsupported(owner + '::' + name, 'diagnostic proof lacks frozen defaults/dispatch/public ABI sources')
            for filename, expected in refs.items():
                if filename not in cpp_hashes:
                    cpp_hashes[filename] = F.sha((F.ROOT / filename).read_bytes())
                if cpp_hashes[filename] != expected:
                    raise T.Unsupported(filename, 'frozen diagnostic proof changed')
            token = owner, name, path
            if token in self.diagnostic_entries:
                raise T.Unsupported(owner + '::' + name, 'duplicate diagnostic If proof')
            self.diagnostic_entries[token] = dict(row, execution_domain=domain)

    def validate_light_origin_condition(self, cpp_hashes):
        """One complete Boolean consumer,not a general Origin.hasType method."""
        key = 'light_origin_condition'
        policy = self.contract.get(key, {})
        if policy.get('enabled') is not True:
            return
        owner = 'gd_core_items/Exclusive/AmuletofLight.gd'
        expected = {'owner': owner, 'method': 'onItemActivated',
            'condition_ast_path': '$.body[0].branches[0][0]',
            'lowering_path': '$.body[0].branches[0].condition',
            'parameter': 'event', 'argument_symbol': 'CoreConst.Type.Holy', 'argument_i64': 22,
            'projection': 'source_call_result_truth', 'origin_domain': 'none_entity_stack',
            'nonitem_result': False, 'item_dispatch': 'hasType'}
        if policy.get('consumer') != expected or policy.get('execution_domain') != 'sealed_public_cabi_light_origin_condition':
            raise T.Unsupported(key, 'only the exact Light Holy condition Boolean consumer is supported')
        identities = self.program.identities
        recipe_bytes = (F.RECIPE / 'recipe.json').read_bytes()
        recipe = json.loads(recipe_bytes)
        if (policy.get('recipe_sha256') != F.sha(recipe_bytes) or
                policy.get('reference_dll_sha256') != recipe['target_dll_sha256'] or
                policy.get('parser_effective_sha256') != recipe['generator']['after_sha256'] or
                (identities and (any(identities.get(name) != policy.get(name) for name in ('recipe_sha256', 'parser_effective_sha256')) or
                    identities.get('target_dll_sha256') != policy.get('reference_dll_sha256')))):
            raise T.Unsupported(key, 'Light condition DLL/recipe/effective emitter identity differs')
        proofs = policy.get('source_methods', {})
        required = {owner + '::onItemActivated', 'gd_core/CoreItem.gd::hasType',
            'gd_core_items/Exclusive/MagicRing.gd::hasType', 'gd_core/CoreEvent.gd::getOrigin',
            'gd_core/CoreEvent.gd::_init', 'gd_core/CoreItem.gd::activate',
            'gd_core/CoreCombatLog.gd::createEvent', 'gd_core/CoreCombatLog.gd::createEvent_Activation',
            'gd_core_items/Exclusive/SlimeTime.gd::canAffect_global',
            'gd_core_items/Exclusive/SlimeTime.gd::doCooldownEffect'}
        if set(proofs) != required:
            raise T.Unsupported(key, 'Light condition needs exact consumer/dispatch/origin/activation/direct-call Source proofs')
        for method_key, proof in proofs.items():
            source, name = method_key.rsplit('::', 1)
            target = self.program.method(source, name)
            actual_source = F.sha(self.program.sources[self.program.classes[source].source].encode())
            ast = F.sha(json.dumps(F.serialize(target[1]), sort_keys=True, separators=(',', ':'), allow_nan=False).encode()) if target else None
            if (target is None or target[0] != source or actual_source != proof.get('effective_source_sha256') or
                    ast != proof.get('method_ast_sha256')):
                raise T.Unsupported(method_key, 'Light condition complete Source/method proof differs')
        fn = self.program.method(owner, 'onItemActivated')[1]
        nodes = [node for node, path, _ in F.walk(fn) if path == expected['condition_ast_path']]
        if len(nodes) != 1:
            raise T.Unsupported(key, 'Light condition path differs')
        condition = nodes[0]
        ast = F.sha(json.dumps(F.serialize(condition), sort_keys=True, separators=(',', ':'), allow_nan=False).encode())
        if (ast != policy.get('condition_ast_sha256') or type(condition).__name__ != 'CallExpr' or
                type(condition.callee).__name__ != 'AttrExpr' or condition.callee.attr != 'hasType' or
                F.symbol_path(condition.callee.recv) != 'event.origin' or len(condition.args) != 1 or
                F.symbol_path(condition.args[0]) != expected['argument_symbol'] or
                len(fn.params) != 1 or fn.params[0].name != 'event' or fn.params[0].type_ann is not None):
            raise T.Unsupported(key, 'complete Light condition is not the exact unannotated Event.origin Holy call')
        enum = policy.get('enum_source', {})
        source = 'gd_core/CoreConst.gd'
        decl = next((row for row in self.program.classes[source].decl.enums if row.name == 'Type'), None)
        if (enum.get('source') != source or self.program.classes[source].decl.name != 'CoreConst' or decl is None or
                F.sha(self.program.sources[source].encode()) != enum.get('effective_source_sha256') or
                F.sha(json.dumps(F.serialize(decl), sort_keys=True, separators=(',', ':'), allow_nan=False).encode()) != enum.get('enum_ast_sha256') or
                dict(decl.members).get('Holy') != 22):
            raise T.Unsupported(key, 'actual CoreConst.Type.Holy identity/value proof differs')
        character = policy.get('character_missing_method', {})
        source = 'gd_core/CoreCharacter.gd'
        if (character.get('source') != source or character.get('method') != 'hasType' or
                self.program.method(source, 'hasType') is not None or
                F.sha(self.program.sources[source].encode()) != character.get('effective_source_sha256')):
            raise T.Unsupported(key, 'Source Character must have no hasType method')
        origin = self.contract.get('attributes', {}).get('event::origin', {})
        if (self.contract.get('views', {}).get('origin', {}).get('cpp') != 'static_v1::OriginRef' or
                origin.get('type') != 'origin' or origin.get('readonly') is not True or origin.get('write') or
                origin.get('cpp') != 'h.rule_event_origin({recv})' or origin.get('phase') != 'after_setup' or
                self.contract.get('entry_points', {}).get('hasType') != {'args': ['i64'], 'result': 'bool'}):
            raise T.Unsupported(key, 'Light condition needs the readonly Origin family and live typed hasType table')
        required_cpp = {'native_sim_cpp/versions/1.1.10/' + name for name in ('gd_rt.hpp', 'gd_rt.cpp',
            'native_inline_dispatch.hpp', 'gen/shards/shard_00.cpp', 'gen/shards/shard_02.cpp',
            'gen/shards/shard_05.cpp', 'gen/shards/shard_07.cpp', 'gen/shards/shard_10.cpp',
            'gen/shards/shard_11.cpp', 'gen/hdrs/Gd__gd_core__CoreCharacter.hpp')}
        required_runtime = {'native_sim_cpp/static_v1/generator/' + name for name in
            ('origin_ref.hpp', 'origin_atoms.inc', 'light_origin_condition_atoms.inc')}
        cpp_refs = policy.get('frozen_cpp', [])
        runtime_refs = policy.get('runtime_cpp', [])
        refs = {row['path']: row['sha256'] for row in cpp_refs + runtime_refs}
        if (set(row['path'] for row in cpp_refs) != required_cpp or
                set(row['path'] for row in runtime_refs) != required_runtime or len(refs) != len(cpp_refs) + len(runtime_refs)):
            raise T.Unsupported(key, 'Light condition needs frozen consumer/dispatch/Null truth and Origin/adapter implementations')
        for filename, expected_hash in refs.items():
            if filename not in cpp_hashes:
                cpp_hashes[filename] = F.sha((F.ROOT / filename).read_bytes())
            if cpp_hashes[filename] != expected_hash:
                raise T.Unsupported(filename, 'Light condition implementation identity changed')
        self.light_origin_condition = policy

    def lower_light_origin_condition(self, lowerer, node, path):
        proof = self.light_origin_condition
        if proof is None:
            return None
        consumer = proof['consumer']
        if (lowerer.leaf != consumer['owner'] or lowerer.owner != consumer['owner'] or
                lowerer.current_method != consumer['method'] or path != consumer['lowering_path']):
            return None
        ast = F.sha(json.dumps(F.serialize(node), sort_keys=True, separators=(',', ':'), allow_nan=False).encode())
        if ast != proof['condition_ast_sha256'] or lowerer.locals.get('event') != 'event':
            raise T.Unsupported(path, 'authenticated Light condition/typed Event parameter changed')
        # Frozen _ca evaluates Holy BEFORE event.origin. It is a pure I64
        # enum constant,so it needs no runtime instruction,but still prove its
        # receiver identity/value instead of folding a shadowed class name.
        symbol, source = 'CoreConst', 'gd_core/CoreConst.gd'
        visible = self.program.lineage(lowerer.owner)
        if (symbol in lowerer.locals or symbol in lowerer.fields or
                any(any(row.name == symbol for row in self.program.classes[owner].decl.enums) or
                    any(row.name == symbol for row in self.program.classes[owner].decl.inner_classes) for owner in visible) or
                [key for key, info in self.program.classes.items() if info.decl.name == symbol] != [source] or
                (self.program.by_tree[lowerer.owner.split('/')[0]].get(symbol) or self.program.by_name.get(symbol)) != source):
            raise T.Unsupported(path, 'Light Holy class receiver is shadowed or ambiguous')
        argument = lowerer.expr(node.args[0], path + '.args[0]')
        if (argument.type, argument.op, argument.data) != ('i64', 'literal', 22):
            raise T.Unsupported(path, 'Light Holy argument must remain the pure Source I64 literal22')
        origin = lowerer.expr(node.callee.recv, path + '.receiver')
        if origin.type != 'origin':
            raise T.Unsupported(path, 'Light condition requires its typed readonly Origin value')
        binding = {'args': ['origin'], 'result': 'bool', 'phase': 'after_setup',
            'cpp': 'h.rule_light_origin_has_holy({arg0})', 'dispatches': ['hasType'], 'emits_signals': []}
        lowerer.require_phase(binding, path)
        call_key = 'source_condition::Light.origin.hasTypeHoly'
        self.require_host_dependencies(lowerer.leaf, call_key, binding)
        self.lowered_light_origin_conditions[(lowerer.leaf, lowerer.owner, lowerer.current_method, path)] = {
            'leaf': lowerer.leaf, **consumer, 'condition_ast_sha256': ast,
            'method_ast_sha256': proof['source_methods'][consumer['owner'] + '::' + consumer['method']]['method_ast_sha256'],
            'external_null_semantics': 'false condition;original else executes', 'raw_origin_method_bound': False}
        return T.Value('bool', 'call', [origin], {'key': call_key, 'receiver': False, 'binding': binding})

    def validate_empty_environment_ifs(self, cpp_hashes):
        """Authenticate four whole Ifs against the effective emitter and actual CPP.

        This is independent of process environment or diagnostic body spelling.
        Even another OS.get_environment call remains outside this mechanism.
        """
        key = 'source_empty_environment_ifs'
        config = self.contract.get(key, {})
        if config.get('enabled') is not True:
            return
        domain = 'frozen_emitter_literal_empty_environment_string'
        if config.get('execution_domain') != domain or not isinstance(config.get('entries'), list) or not config['entries']:
            raise T.Unsupported(key, 'exact frozen empty-environment domain and complete If entries required')
        recipe_bytes = (F.RECIPE / 'recipe.json').read_bytes()
        recipe = json.loads(recipe_bytes)
        lock = json.loads((F.RECIPE / 'recipe.lock.json').read_bytes())
        identities = self.program.identities
        if (F.sha(recipe_bytes) != lock['recipe_sha256'] or
                config.get('recipe_sha256') != F.sha(recipe_bytes) or
                config.get('reference_dll_sha256') != recipe['target_dll_sha256'] or
                config.get('parser_effective_sha256') != recipe['generator']['after_sha256'] or
                any(identities.get(name) != config.get(name) for name in
                    ('recipe_sha256', 'parser_effective_sha256')) or
                identities.get('target_dll_sha256') != config.get('reference_dll_sha256')):
            raise T.Unsupported(key, 'empty-environment reference DLL/recipe/effective emitter identity differs')
        generator = recipe['generator']
        expected_emitter = {'repository_path': generator['repository_path'],
            'repository_sha256': generator['before_sha256'],
            'patch_path': (F.RECIPE / generator['patch']).relative_to(F.ROOT).as_posix(),
            'patch_sha256': generator['patch_sha256'], 'effective_sha256': generator['after_sha256']}
        if config.get('emitter_binding') != expected_emitter:
            raise T.Unsupported(key, 'empty-environment emitter preimage/patch proof differs')
        replay = F.module('static_v1_empty_environment_patch_reader', F.NATIVE / 'tools/rebuild_native_1110.py')
        effective = replay.apply_bound_patch((F.ROOT / generator['repository_path']).read_bytes(),
            (F.RECIPE / generator['patch']).read_bytes(), generator)
        branch = 'if rn == "OS" and m == "get_environment":\n                    return "gd::GdVal::from_cstr(gd_ctx.arena, \\\"\\\")"'
        if F.sha(effective) != generator['after_sha256'] or effective.decode('utf8').count(branch) != 1:
            raise T.Unsupported(key, 'effective OS.get_environment emitter is not the certified empty String')
        fortune = 'gd_core_items/Exclusive/AmuletofFortune.gd'
        darkness = 'gd_core_items/Exclusive/AmuletofDarkness.gd'
        # (literal,actual shard,empty literal index,condition ordinal within fn).
        allowed = {(fortune, 'onPrepare', '$.body[1]'): ('GD_FORTPROBE', 'shard_05.cpp', 25, 0),
            (darkness, 'onPrepare', '$.body[2].body[0]'): ('GD_AODPROBE', 'shard_03.cpp', 17, 0),
            (darkness, 'onItemActivated', '$.body[0]'): ('GD_AODPROBE', 'shard_03.cpp', 17, 0),
            (darkness, 'onItemActivated', '$.body[1]'): ('GD_CHUPROBE', 'shard_03.cpp', 17, 1)}
        common = {'native_sim_cpp/versions/1.1.10/' + name for name in
                  ('gd_rt.hpp', 'gd_rt.cpp', 'native_scalar_equal.hpp')}
        adaptations = {row['path']: row for row in recipe['gd_adaptations']}
        cpp_texts = {}
        for row in config['entries']:
            token = row.get('owner'), row.get('method'), row.get('node_path')
            if token not in allowed or not isinstance(row.get('reason'), str) or not row['reason'].strip():
                raise T.Unsupported(key, 'only four exact Fortune/Darkness whole If proofs are supported')
            owner, name, path = token
            literal, shard, literal_index, ordinal = allowed[token]
            target = self.program.method(owner, name)
            if target is None or target[0] != owner:
                raise T.Unsupported(owner + '::' + name, 'empty-environment method is not its lexical declaration')
            fn = target[1]
            nodes = [node for node, node_path, _ in F.walk(fn) if node_path == path]
            source_hash = F.sha(self.program.sources[self.program.classes[owner].source].encode('utf8'))
            frozen_hash = adaptations[owner]['after_sha256'] if owner in adaptations else recipe['repository_gd_sha256'][owner]
            if source_hash != row.get('effective_source_sha256') or source_hash != frozen_hash or len(nodes) != 1:
                raise T.Unsupported(owner + '::' + name, 'empty-environment effective Source/node differs from frozen recipe')
            stmt = nodes[0]
            actual_ast = F.sha(json.dumps(F.serialize(stmt), sort_keys=True, separators=(',', ':'), allow_nan=False).encode())
            if (actual_ast != row.get('if_ast_sha256') or row.get('environment_literal') != literal or
                    not empty_environment_if_shape(stmt, literal)):
                raise T.Unsupported(owner + '::' + name + path, 'complete empty-environment If/condition proof differs')
            cpp_path = 'native_sim_cpp/versions/1.1.10/gen/shards/' + shard
            symbol = 'Gd__' + owner.removesuffix('.gd').replace('/', '__') + '::fn_' + name
            expected_witness = {'path': cpp_path, 'function': symbol,
                'empty_literal_index': literal_index, 'condition_ordinal': ordinal}
            if row.get('cpp_witness') != expected_witness:
                raise T.Unsupported(key, 'empty-environment actual CPP caller/literal witness differs')
            refs_list = row.get('required_frozen_cpp', [])
            refs = {ref['path']: ref['sha256'] for ref in refs_list}
            if len(refs) != len(refs_list) or set(refs) != common | {cpp_path}:
                raise T.Unsupported(key, 'empty-environment proof needs actual caller and frozen String equality implementation')
            for filename, expected_hash in refs.items():
                if filename not in cpp_hashes:
                    cpp_hashes[filename] = F.sha((F.ROOT / filename).read_bytes())
                if cpp_hashes[filename] != expected_hash:
                    raise T.Unsupported(filename, 'frozen empty-environment CPP proof changed')
            if cpp_path not in cpp_texts:
                cpp_texts[cpp_path] = (F.ROOT / cpp_path).read_text(encoding='utf8')
            cpp = cpp_texts[cpp_path]
            literals = cpp.split('constexpr gd::GdStr battle_string_literals[] = {\n', 1)[1].split('\n};', 1)[0].splitlines()
            marker = 'gd::GdVal ' + symbol + '('
            if cpp.count(marker) != 1 or literals[literal_index].strip() != '{"", 0u, 2166136261u},':
                raise T.Unsupported(key, 'actual CPP function or empty String literal changed')
            function = cpp.split(marker, 1)[1].split('\n}\n', 1)[0]
            condition = ('if (gd::native_scalar_truth(gd::GdVal::from_bool(gd::native_scalar_ne('
                'gd::GdVal::from_cstr(gd_ctx.arena, ""), gd::GdVal::from_str(&battle_string_literals[' +
                str(literal_index) + ']))))) {')
            actual_conditions = [line.strip() for line in function.splitlines() if line.lstrip().startswith('if (')]
            if ordinal >= len(actual_conditions) or actual_conditions[ordinal] != condition:
                raise T.Unsupported(key, 'actual CPP comparison is not the certified empty String inequality')
            if token in self.empty_environment_ifs:
                raise T.Unsupported(key, 'duplicate empty-environment whole If proof')
            self.empty_environment_ifs[token] = dict(row, execution_domain=domain,
                reference_dll_sha256=config['reference_dll_sha256'], parser_effective_sha256=config['parser_effective_sha256'])

    def skip_source_dead_statement(self, lowerer, stmt, path):
        if chess_protocol_policy.skip_statement(lowerer,stmt,path):return True
        if card_chain_policy.skip_statement(lowerer,stmt,path):return True
        if pestilence_diag_policy.skip_statement(lowerer,stmt,path):return True
        if strong_demonic_diag_policy.skip_statement(lowerer,stmt,path):return True
        if cold_shop_ready_policy.skip_statement(lowerer,stmt,path):return True
        if pumpkin_descriptor_policy.skip_statement(lowerer,stmt,path):return True
        if cold_connection_policy.skip_statement(lowerer,stmt,path):return True
        if thunder_charge_policy.skip_statement(lowerer,stmt,path):return True
        if exact_preparation_projection.skip_statement(lowerer, stmt, path):
            return True
        if eggscalibur_diagnostic_projection.skip_statement(lowerer, stmt, path):
            return True
        token = lowerer.owner, lowerer.current_method, path
        empty = self.empty_environment_ifs.get(token)
        if empty is not None and lowerer.leaf == lowerer.owner:
            actual = F.sha(json.dumps(F.serialize(stmt), sort_keys=True, separators=(',', ':'), allow_nan=False).encode())
            if actual != empty['if_ast_sha256'] or not empty_environment_if_shape(stmt, empty['environment_literal']):
                raise T.Unsupported(path, 'authenticated empty-environment whole If changed before lowering')
            self.pruned_empty_environment_ifs[(lowerer.leaf,) + token] = dict(empty, leaf=lowerer.leaf)
            return True
        engineer=self.engineer_fixed_guards.get(token)
        if engineer is not None and lowerer.leaf==lowerer.owner:
            actual=F.sha(json.dumps(F.serialize(stmt),sort_keys=True,separators=(',',':'),allow_nan=False).encode())
            if (actual!=engineer['if_ast_sha256'] or 'ctx' in lowerer.locals or
                    lowerer.fields.get('ctx',(None,))[0]!='gd_core/CoreItem.gd'):
                raise T.Unsupported(path,'Engineer authenticated If/context changed before lowering')
            self.pruned_engineer_guards[(lowerer.leaf,)+token]=dict(engineer,leaf=lowerer.leaf)
            return True
        proof = self.diagnostic_entries.get(token)
        if proof is None or lowerer.leaf != lowerer.owner:
            return False # This first mechanism does not certify derived leaf contexts.
        actual = F.sha(json.dumps(F.serialize(stmt), sort_keys=True, separators=(',', ':'), allow_nan=False).encode())
        if actual != proof['if_ast_sha256']:
            raise T.Unsupported(path, 'diagnostic AST changed after source authentication')
        if 'ctx' in lowerer.locals or lowerer.fields.get('ctx', (None,))[0] != 'gd_core/CoreItem.gd':
            raise T.Unsupported(path, 'diagnostic context receiver is shadowed')
        self.pruned_diagnostics[(lowerer.leaf,) + token] = dict(proof, leaf=lowerer.leaf)
        return True

    def select_binding(self, key, types):
        values = self.contract["calls"][key]
        values = values if isinstance(values, list) else [values]
        matches = [value for value in values if value["args"] == types]
        if len(matches) != 1:
            joined = None if matches else T.join_numeric_bindings(self.contract, values, types, key)
            if joined is None:
                raise T.Unsupported(key, "ambiguous/missing Host overload")
            matches = [joined]
        return matches[0]

    @staticmethod
    def null_value(typ, path):
        sentinel = T.IDENTITIES.get(typ)
        if sentinel is None:
            raise T.Unsupported(path, "null requires an explicit typed identity slot")
        return T.Value(typ, "constant", data=sentinel)

    def bound_arguments(self, lowerer, key, args, path):
        options = self.contract["calls"][key]
        options = options if isinstance(options, list) else [options]
        values = T.bound_value_arguments(lowerer, options, args, path)
        matches = [b for b in options if len(b["args"]) == len(values) and
                   all(value is None or value.type == typ for value, typ in zip(values, b["args"]))]
        if matches:
            # Explicit null selectors mean this Source API's default branch;
            # they are not a nullable numeric sentinel or a runtime Variant.
            scores = [sum(value is None and typ == "null" for value, typ in zip(values, b["args"])) for b in matches]
            matches = [b for b, score in zip(matches, scores) if score == max(scores)]
        if len(matches) != 1:
            joined = None if matches else T.join_numeric_bindings(
                self.contract, options, [value.type if value is not None else None for value in values], path)
            if joined is None:
                raise T.Unsupported(path, "ambiguous/missing typed Host overload:" + key)
            matches = [joined]
        binding = matches[0]
        if binding.get("requires_mutable_param_layout") and not self.contract.get("mutable_param_layout_authenticated", False):
            raise T.Unsupported(path, "default amount requires authenticated mutable ParamGroup layout")
        for i, typ in enumerate(binding["args"]):
            if typ == "null" and ("{arg" + str(i) + "}") in binding["cpp"]:
                raise T.Unsupported(path, "compile-time null selector cannot be transported")
        return [value if value is not None else T.Value("null", "null_selector") if typ == "null" else self.null_value(typ, path)
                for value, typ in zip(values, binding["args"])], binding

    def parameter_identity_domain(self, leaf, key, index, active=None):
        """Unify only source parameter forwarding to explicit identity slots.

        Null/truth tests alone identify no object domain. Unknown callees,
        numeric overloads and different identity slots never supply a guess.
        This is a compile-time constraint; actual calls are lowered normally.
        """
        token = leaf, key, index
        if token in self.parameter_domains:
            return self.parameter_domains[token]
        active = set() if active is None else set(active)
        if token in active:
            return None
        active.add(token)
        owner, name = key.rsplit('::', 1)
        found = self.program.method(owner, name)
        if not found or index >= len(found[1].params):
            return None
        fn, evidence = found[1], set()
        annotation = T.ANNOTATIONS.get(fn.params[index].type_ann)
        signature = self.contract.get('helper_signatures', {}).get(key)
        if annotation or signature:
            value = annotation or signature['args'][index]
            return value if value in T.IDENTITIES else None
        parameter = fn.params[index].name
        shadowed = {p.name for p in fn.params}
        shadowed.update(node.name for node, _, _ in F.walk(fn.body) if type(node).__name__ == 'VarStmt')
        shadowed.update(node.var for node, _, _ in F.walk(fn.body) if type(node).__name__ == 'ForStmt')
        # A local declaration/assignment of this name changes the data flow.
        if any((type(node).__name__ == 'VarStmt' and node.name == parameter) or
               (type(node).__name__ == 'AssignStmt' and type(node.target).__name__ == 'IdentExpr' and
                node.target.name == parameter) or
               (type(node).__name__ == 'ForStmt' and node.var == parameter)
               for node, _, _ in F.walk(fn.body)):
            return None
        for node, _, _ in F.walk(fn.body):
            kind = type(node).__name__
            if kind not in ('CallExpr', 'SuperCallExpr'):
                continue
            target = None
            if kind == 'SuperCallExpr':
                target = self.program.method(owner, node.method, start_at_base=True)
            elif type(node.callee).__name__ == 'IdentExpr':
                if node.callee.name not in shadowed:
                    target = self.program.method(leaf, node.callee.name)
            elif type(node.callee).__name__ == 'AttrExpr' and F.symbol_path(node.callee.recv) == 'self':
                target = self.program.method(leaf, node.callee.attr)
            if not target:
                continue
            target_key = target[0] + '::' + target[1].name
            for position, arg in enumerate(node.args):
                if type(arg).__name__ != 'IdentExpr' or arg.name != parameter:
                    continue
                options = self.contract.get('calls', {}).get(target_key)
                if options:
                    options = options if isinstance(options, list) else [options]
                    domains = {row['args'][position] for row in options if len(row['args']) == len(node.args)}
                    evidence.update(domains - {'null'})
                else:
                    domain = self.parameter_identity_domain(leaf, target_key, position, active)
                    if domain:
                        evidence.add(domain)
        value = next(iter(evidence)) if len(evidence) == 1 else None
        value = value if value in T.IDENTITIES else None
        self.parameter_domains[token] = value
        return value

    def infer_nullable_locals(self, lowerer, fn):
        """A method-local Null cell needs one certified object domain.

        Preanalysis never executes an expression. Unsupported/contradictory
        assignments still fail in normal lowering; no unknown-call result is
        manufactured. Branches/loops do not make a value non-Null.
        """
        declared = {node.name: node for node, _, _ in F.walk(fn.body)
                    if type(node).__name__ == 'VarStmt' and (node.init is None or
                        (type(node.init).__name__ == 'LitExpr' and node.init.kind == 'null'))}
        if not declared:
            return
        hints = {name: T.ANNOTATIONS.get(node.type_ann) for name, node in declared.items()
                 if T.ANNOTATIONS.get(node.type_ann) in T.IDENTITIES}
        previous = dict(lowerer.locals)
        for _ in range(len(declared) + 1):
            choices = {name: set([typ]) for name, typ in hints.items()}
            def body(statements):
                for node in statements:
                    kind = type(node).__name__
                    try:
                        if kind == 'VarStmt':
                            chess_path=chess_protocol_policy.preanalysis_expression_path(lowerer,node)
                            chess_type=chess_protocol_policy.local_projection(lowerer,node,chess_path) if chess_path is not None else None
                            if chess_type is not None:
                                if chess_type!='ignored_dead_value':lowerer.locals[node.name]=chess_type
                            else:
                                if node.name in hints:
                                    lowerer.locals[node.name] = hints[node.name]
                                elif node.init is not None:
                                    init_path=chess_protocol_policy.preanalysis_expression_path(lowerer,node.init) or lovers_source_policy.preanalysis_expression_path(lowerer,node.init) or card_counts_policy.preanalysis_expression_path(lowerer,node.init) or card_chain_policy.preanalysis_expression_path(lowerer,node.init) or wand_source_policy.preanalysis_expression_path(lowerer,node.init) or '$nullable.local'
                                    lowerer.locals[node.name] = lowerer.expr(node.init, init_path).type
                        elif kind == 'AssignStmt' and node.op == '=' and type(node.target).__name__ == 'IdentExpr' and node.target.name in declared:
                            typ = lowerer.expr(node.val, '$nullable.write').type
                            choices.setdefault(node.target.name, set()).add(typ)
                    except T.Unsupported:
                        pass
                    scope = dict(lowerer.locals)
                    if kind == 'IfStmt':
                        for _, branch in node.branches:
                            lowerer.locals = dict(scope); body(branch)
                        lowerer.locals = dict(scope); body(node.else_body)
                    elif kind == 'ForStmt':
                        chess_path=chess_protocol_policy.preanalysis_expression_path(lowerer,node)
                        chess_element=chess_protocol_policy.preanalysis_iteration_element(lowerer,node,chess_path) if chess_path is not None else None
                        if chess_element is not None:
                            lowerer.locals[node.var]=chess_element;body(node.body)
                        else:
                            try:
                                sequence_path = (chess_protocol_policy.preanalysis_expression_path(lowerer,node.seq) or
                                                 lovers_source_policy.preanalysis_expression_path(lowerer,node.seq) or
                                                 card_counts_policy.preanalysis_expression_path(lowerer,node.seq) or
                                                 card_chain_policy.preanalysis_expression_path(lowerer,node.seq) or
                                                 tesla_source_policy.preanalysis_sequence_path(lowerer,node.seq) or
                                                 rainbow_source_policy.preanalysis_sequence_path(lowerer,node.seq) or
                                                 inventory_iteration_policy.preanalysis_sequence_path(lowerer,node.seq) or '$nullable.sequence')
                                sequence = lowerer.expr(node.seq, sequence_path)
                                view = self.contract.get('views', {}).get(sequence.type, {})
                                if sequence.type in T.ARRAY_FAMILIES and T.arrays_enabled(self.contract):
                                    lowerer.locals[node.var] = T.ARRAY_FAMILIES[sequence.type]; body(node.body)
                                elif view.get('immutable_elements') is True and view.get('iteration') == 'snapshot_length':
                                    lowerer.locals[node.var] = view['element']; body(node.body)
                            except T.Unsupported:
                                pass
                    elif kind == 'MatchStmt':
                        for _, branch in node.arms:
                            lowerer.locals = dict(scope); body(branch)
                    lowerer.locals = scope
            lowerer.locals = dict(previous)
            body(fn.body)
            updated = {name: next(iter(types)) for name, types in choices.items()
                       if len(types) == 1 and next(iter(types)) in T.IDENTITIES}
            if updated == hints:
                break
            hints = updated
        lowerer.locals = previous
        lowerer.nullable_locals = hints

    def infer_array_locals(self, lowerer, fn):
        if not T.arrays_enabled(self.contract):
            return
        declared = {node.name for node, _, _ in F.walk(fn.body) if type(node).__name__ == 'VarStmt' and
                    (node.type_ann == 'Array' or node.init is None or
                     (type(node.init).__name__ == 'LitExpr' and node.init.kind == 'null') or
                     (type(node.init).__name__ == 'ArrayExpr' and not node.init.elems) or
                     (type(node.init).__name__ == 'CallExpr' and 'static::' + F.symbol_path(node.init.callee) in
                      self.contract['typed_arrays'].get('fresh_enum_producers', [])))}
        if not declared:
            return
        hints, previous = {}, dict(lowerer.locals)
        for _ in range(len(declared) + 1):
            choices, aliases = {}, []
            def body(statements):
                for node in statements:
                    kind = type(node).__name__
                    try:
                        if kind == 'VarStmt':
                            chess_path=chess_protocol_policy.preanalysis_expression_path(lowerer,node)
                            chess_type=chess_protocol_policy.local_projection(lowerer,node,chess_path) if chess_path is not None else None
                            if chess_type is not None:
                                if chess_type!='ignored_dead_value':lowerer.locals[node.name]=chess_type
                            else:
                                if type(node.init).__name__ == 'IdentExpr':
                                    aliases.append((node.name, node.init.name))
                                if node.name in hints:
                                    lowerer.locals[node.name] = hints[node.name]
                                elif node.init is not None:
                                    init_path=chess_protocol_policy.preanalysis_expression_path(lowerer,node.init) or lovers_source_policy.preanalysis_expression_path(lowerer,node.init) or card_counts_policy.preanalysis_expression_path(lowerer,node.init) or card_chain_policy.preanalysis_expression_path(lowerer,node.init) or wand_source_policy.preanalysis_expression_path(lowerer,node.init) or '$array.local'
                                    value = lowerer.expr(node.init, init_path)
                                    typ = 'i64_array' if node.type_ann == 'Array' and value.type == 'i64_enum_view' else value.type
                                    lowerer.locals[node.name] = typ
                                    if node.name in declared and typ in T.ARRAY_FAMILIES:
                                        choices.setdefault(node.name, set()).add(typ)
                        elif kind == 'ExprStmt' and type(node.expr).__name__ == 'CallExpr':
                            call = node.expr
                            if (type(call.callee).__name__ == 'AttrExpr' and call.callee.attr in ('append', 'push_back', 'erase', 'clear') and
                                    type(call.callee.recv).__name__ == 'IdentExpr'):
                                name = call.callee.recv.name
                                receiver_type = lowerer.locals.get(name)
                                family = receiver_type if receiver_type in T.ARRAY_FAMILIES else 'i64_array' if receiver_type == 'i64_enum_view' else None
                                if family is None and len(call.args) == 1:
                                    element_path=chess_protocol_policy.preanalysis_expression_path(lowerer,call.args[0]) or card_counts_policy.preanalysis_expression_path(lowerer,call.args[0]) or '$array.element'
                                    element = lowerer.expr(call.args[0], element_path).type
                                    family = next((family for family, typ in T.ARRAY_FAMILIES.items() if element == typ), None)
                                if family:
                                    choices.setdefault(name, set()).add(family)
                    except T.Unsupported:
                        pass
                    scope = dict(lowerer.locals)
                    if kind == 'IfStmt':
                        for _, branch in node.branches:
                            lowerer.locals = dict(scope); body(branch)
                        lowerer.locals = dict(scope); body(node.else_body)
                    elif kind == 'ForStmt':
                        chess_path=chess_protocol_policy.preanalysis_expression_path(lowerer,node)
                        chess_element=chess_protocol_policy.preanalysis_iteration_element(lowerer,node,chess_path) if chess_path is not None else None
                        if chess_element is not None:
                            lowerer.locals[node.var]=chess_element;body(node.body)
                        else:
                            try:
                                sequence_path = (chess_protocol_policy.preanalysis_expression_path(lowerer,node.seq) or
                                                 lovers_source_policy.preanalysis_expression_path(lowerer,node.seq) or
                                                 card_counts_policy.preanalysis_expression_path(lowerer,node.seq) or
                                                 card_chain_policy.preanalysis_expression_path(lowerer,node.seq) or
                                                 tesla_source_policy.preanalysis_sequence_path(lowerer,node.seq) or
                                                 rainbow_source_policy.preanalysis_sequence_path(lowerer,node.seq) or '$array.sequence')
                                sequence = lowerer.expr(node.seq, sequence_path)
                                view = self.contract.get('views', {}).get(sequence.type, {})
                                element = T.ARRAY_FAMILIES.get(sequence.type) or (view.get('element') if view.get('immutable_elements') is True else None)
                                if sequence.type=='i64':
                                    loop_path=card_counts_policy.preanalysis_expression_path(lowerer,node)
                                    if loop_path is not None and card_counts_policy.integer_iteration(lowerer,node,loop_path,sequence) is not None:
                                        element='i64'
                                if element:
                                    lowerer.locals[node.var] = element; body(node.body)
                            except T.Unsupported:
                                pass
                    elif kind == 'MatchStmt':
                        for _, branch in node.arms:
                            lowerer.locals = dict(scope); body(branch)
                    lowerer.locals = scope
            lowerer.locals = dict(previous)
            body(fn.body)
            for _ in range(len(aliases) + 1):
                changed = False
                for left, right in aliases:
                    joined = choices.get(left, set()) | choices.get(right, set()) | ({hints[left]} if left in hints else set()) | ({hints[right]} if right in hints else set())
                    for name in (left, right):
                        if joined - choices.get(name, set()):
                            choices.setdefault(name, set()).update(joined); changed = True
                if not changed: break
            updated = {name: next(iter(types)) for name, types in choices.items() if name in declared and len(types) == 1}
            if updated == hints: break
            hints = updated
        lowerer.locals = previous
        lowerer.array_local_hints = hints

    def helper_arguments(self, lowerer, fn, key, args, path):
        """Lower provided arguments ONLY. Defaults belong to the callee.

        gd_to_cpp.py:1803-1811 initializes parameters in declaration order,
        after all call arguments have been evaluated. Appending a default at
        the call site would use the wrong locals/owner and coercion order.
        """
        signature = self.contract.get("helper_signatures", {}).get(key)
        if signature and len(signature["args"]) != len(fn.params):
            raise T.Unsupported(key, "helper signature parameter count changed")
        if len(args) > len(fn.params):
            raise T.Unsupported(key, "too many typed helper arguments")
        values = []
        for i, arg in enumerate(args):
            if type(arg).__name__ == "LitExpr" and arg.kind == "null":
                if self.is_unused_null_formal(key, i):
                    values.append(T.Value(T.UNUSED_FORMAL_NULL, 'unused_literal_null'))
                    continue
                expected = signature["args"][i] if signature else T.ANNOTATIONS.get(fn.params[i].type_ann) or self.parameter_identity_domain(lowerer.leaf, key, i)
                values.append(T.Value('bool','literal',data=False) if fn.params[i].type_ann == 'bool'
                              else self.null_value(expected, path))
            else:
                preserve_unused = self.is_unused_null_formal(key, i)
                previous_fp = getattr(lowerer, 'source_fp_context', False)
                if preserve_unused: lowerer.source_fp_context = True
                try:
                    values.append(lowerer.expr(arg, f"{path}.args[{i}]"))
                finally:
                    if preserve_unused: lowerer.source_fp_context = previous_fp
        return values

    def parameter_prologue(self, lowerer, fn, key, argument_types):
        signature = self.contract.get("helper_signatures", {}).get(key)
        if signature and len(signature["args"]) != len(fn.params):
            raise T.Unsupported(key, "helper signature parameter count changed")
        params, prologue, defaults = [], [], []
        occupied = {param.name for param in fn.params}
        occupied.update(node.name for node, _, _ in F.walk(fn.body) if type(node).__name__ == "VarStmt")
        occupied.update(node.var for node, _, _ in F.walk(fn.body) if type(node).__name__ == "ForStmt")
        lowerer.locals = {}
        lowerer.local_ir_names.update(occupied)
        for i, param in enumerate(fn.params):
            annotation = T.ANNOTATIONS.get(param.type_ann)
            expected = annotation or (signature["args"][i] if signature else None)
            if i < len(argument_types):
                if argument_types[i] == T.UNUSED_FORMAL_NULL and not self.is_unused_null_formal(key, i):
                    raise T.Unsupported(key, 'unused Null placeholder cannot enter an ordinary parameter')
                raw = "__argument_" + str(i)
                while raw in occupied:
                    raw += "_"
                occupied.add(raw)
                params.append({"name": raw, "type": argument_types[i]})
                value = T.Value(argument_types[i], "local", data=raw)
            else:
                if param.default is None:
                    # Frozen generic dispatch manufactures null for this case;
                    # typed entry intentionally rejects a missing required arg.
                    raise T.Unsupported(key, "missing required typed helper argument")
                at = key + f".params[{i}].default"
                unavailable = {later.name for later in fn.params[i:]}
                if any(type(node).__name__ == "IdentExpr" and node.name in unavailable
                       for node, _, _ in F.walk(param.default)):
                    # The frozen emitter already shadows these names with
                    # locals. Never reinterpret an uninitialized parameter
                    # read as a same-named field or a caller local.
                    raise T.Unsupported(at, "default refers to an uninitialized parameter")
                if type(param.default).__name__ == "LitExpr" and param.default.kind == "null":
                    if self.is_unused_null_formal(key, i):
                        value = T.Value(T.UNUSED_FORMAL_NULL, 'unused_literal_null')
                    else:
                        expected = expected or self.parameter_identity_domain(lowerer.leaf, key, i)
                        value = T.Value('bool','literal',data=False) if annotation == 'bool' else self.null_value(expected, at)
                else:
                    value = lowerer.expr(param.default, at)
                defaults.append({"parameter": param.name, "index": i, "raw_type": value.type})
            # Frozen emitter coerces scalar annotations immediately,BEFORE
            # evaluating the next parameter's default. Unannotated parameters
            # retain the provided/default tag. A contract cannot silently cast.
            if annotation and annotation != value.type:
                if annotation == 'bool':
                    value = lowerer.truth_value(value, key + f'.params[{i}].coerce')
                elif annotation not in T.NUMERIC or value.type not in T.NUMERIC:
                    raise T.Unsupported(key, "parameter annotation needs unsupported identity coercion")
                else:
                    value = T.Value(annotation, "cast", [value])
            if expected and expected != value.type:
                raise T.Unsupported(key, "helper parameter disagrees with explicit type contract")
            if value.type == T.UNUSED_FORMAL_NULL:
                # Its Source name is deliberately absent from locals. The
                # authenticated body/defaults never read it;it is not a Null
                # local/field/return value or a numeric/identity sentinel.
                continue
            lowerer.locals[param.name] = value.type
            if annotation in T.NUMERIC:
                lowerer.local_annotations[param.name] = annotation
            prologue.append({"op": "let", "name": param.name, "value": value})
        return params, prologue, defaults

    def require_host_dependencies(self, leaf, key, binding):
        self.host_calls.add(key)
        for name in binding.get("dispatches", []):
            if name not in self.contract["entry_points"]:
                raise T.Unsupported(key, "Host dispatch needs typed entry signature:" + name)
            if (key in self.contract.get('runtime_table_dependencies', {}) or
                    tesla_source_policy.authorize_runtime_forward(self,leaf,key,binding)):
                signature = self.contract['entry_points'][name]
                target = self.program.method(leaf, signature.get('method', name))
                projected = signature.get('native_truth_projection') == 'numeric_or_null'
                token = (leaf, target[0], target[1].name, tuple(signature['args']), False, projected, projected) if target else None
                if token in self.active:
                    # This Source atom calls the Runtime table,not recursively
                    # expanded AST. Keep a forward obligation until real IR
                    # and its entry slot exist;never manufacture an optional None.
                    self.pending_runtime_entries.add((leaf, name))
                    continue
            self.entry(leaf, name)

    def finalize_runtime_dependencies(self, leaf):
        while True:
            pending = sorted(pair for pair in self.pending_runtime_entries if pair[0] == leaf and pair not in self.resolved_runtime_entries)
            if not pending:
                return
            target_leaf, name = pending[0]
            ir = self.entry(leaf, name)
            if ir is None:
                raise T.Unsupported(leaf, 'forward Runtime table dependency did not resolve:' + name)
            self.resolved_runtime_entries[(leaf, name)] = ir['cpp_name']

    def entry(self, leaf, name):
        signature = self.contract["entry_points"][name]
        if chess_protocol_policy.authorize_entry_extension(self.contract,name,signature) and leaf not in chess_source_policy.PIECE_LEAVES:
            self.required_entries.setdefault(leaf,{})[name]=None
            return None
        target = self.program.method(leaf, signature.get("method", name))
        if target is None:
            if name in self.mandatory_runtime_entries:
                raise T.Unsupported(leaf, 'mandatory dynamic Runtime entry is missing:' + name)
            self.required_entries.setdefault(leaf, {})[name] = None
            return None  # declared optional hook absent in the source hierarchy
        result = self.compile(leaf, target[0], target[1].name, signature["args"], signature["result"],
                              truth_projection=(signature.get('native_truth_projection') == 'numeric_or_null' or
                                                signature.get('stack_truth_projection') == 'numeric_or_null'))
        self.required_entries.setdefault(leaf, {})[name] = result['cpp_name']
        return result

    def check_factory_ownership(self, fn, key, leaf=None, args=()):
        """The initial Host uses an embedded per-item source,not an object pool.

        Admit only the actual new().setItem(self) -> damageSource assignment.
        Any second source,escaping factory value or different receiver needs a
        distinct typed ownership lowering and is rejected before C++ emission.
        """
        restricted = {name for name, binding in self.contract.get("static_calls", {}).items()
                      if binding.get("restriction") == "single_self_damage_source_assignment"}
        if not restricted:
            return
        nodes = list(F.walk(fn))
        parents = {id(node): parent for node, _, parent in nodes}
        count = 0
        for node, path, parent in nodes:
            if type(node).__name__ != "CallExpr" or F.symbol_path(node.callee) not in restricted:
                continue
            if thor_source_policy.authorize_factory(self,leaf,fn,key,args,node):
                continue
            count += 1
            outer = parents.get(id(parent))
            assignment = parents.get(id(outer))
            valid = (not node.args and type(parent).__name__ == "AttrExpr" and parent.attr == "setItem" and
                     type(outer).__name__ == "CallExpr" and len(outer.args) == 1 and
                     type(outer.args[0]).__name__ == "IdentExpr" and outer.args[0].name == "self" and
                     type(assignment).__name__ == "AssignStmt" and assignment.op == "=" and
                     type(assignment.target).__name__ == "IdentExpr" and assignment.target.name == "damageSource")
            if not valid or count > 1 or not (fn.name == "_readyInit" or
                    rat_source_factory_policy.authorize(self, leaf, fn, key, args)):
                raise T.Unsupported(key + path, "factory requires one ready-owned self damageSource assignment")

    def compile(self, leaf, owner, name, args, result=None, *, discard_return=False, truth_projection=False, source_fp_context=False):
        original_native_truth = (name in NATIVE_TRUTH_ENTRIES and args == ['item'] and result == 'bool'
            and not discard_return and self.contract.get('entry_points', {}).get(name, {}).get('native_truth_projection') == 'numeric_or_null')
        if truth_projection and not (original_native_truth or
                stack_truth_projection.entry_request(self.contract, name, args, result, discard_return)):
            raise T.Unsupported(name, 'Native truth compilation requires its opted-in exact predicate entry context')
        source_fp_context |= truth_projection
        token = leaf, owner, name, tuple(args), discard_return, truth_projection, source_fp_context
        if token in self.methods:
            ir = self.methods[token]
            if result is not None and result != ir["result"]:
                raise T.Unsupported(owner + "::" + name, "inconsistent typed return contexts")
            return ir
        if token in self.active:
            raise T.Unsupported(owner + "::" + name, "recursive rule requires dedicated synchronous lowering")
        selected = self.program.method(owner, name)
        if selected is None or selected[0] != owner:
            raise T.Unsupported(owner + "::" + name, "missing lexical method")
        fn = selected[1]
        self.check_factory_ownership(fn, owner + "::" + name, leaf, args)
        if len(args) > len(fn.params):
            raise T.Unsupported(owner + "::" + name, "too many typed helper arguments")
        self.active.add(token)
        try:
            key = owner + "::" + name
            random_stacks_policy.guard_core_compile(owner,name)
            if key == consume_dispatch_policy.KEY:
                # Reserve this original Source body before Host lookup,
                # even when the feature proof is absent or disabled.
                if key in self.contract.get("calls", {}):
                    raise T.Unsupported(key,"consume must retain real Source virtual dispatch")
                consume_dispatch_policy.core_method_allowed(self,leaf,owner,name,args,fn)
            if key in self.contract.get("calls", {}):
                if len(args) != len(fn.params):
                    raise T.Unsupported(key, "Host entry defaults require an explicit fixed overload")
                binding = self.select_binding(key, args)
                # Core prepare atoms call onPrepare themselves;record and
                # close these callbacks without recursive re-entering prepare.
                self.require_host_dependencies(leaf, key, binding)
                if not discard_return and not truth_projection and result is not None and result != binding["result"]:
                    raise T.Unsupported(key, "Host atom return mismatch")
                params = [{"name": p.name, "type": t} for p, t in zip(fn.params, args)]
                value = T.Value(binding["result"], "call", [T.Value(p["type"], "local", data=p["name"]) for p in params],
                                {"key": key, "receiver": False, "binding": binding})
                preserve_fp = source_fp_context and contains_float_ir(value)
                if truth_projection:
                    value = native_truth_value(value, key)
                body = [{"op": "eval" if discard_return or binding["result"] == "void" else "return", "value": value}]
                ir = {"owner": owner, "name": name, "leaf": leaf, "params": params, "result": 'bool' if truth_projection else 'void' if discard_return else binding["result"],
                      "body": body, "fields": {}, "param_reads": []}
            else:
                if owner.startswith("gd_core/") and any(type(node).__name__ not in ("PassStmt", "ReturnStmt") or
                    (type(node).__name__ == "ReturnStmt" and node.expr is not None) for node in fn.body) and not (ring_bridge_policy.core_method_allowed(self,leaf,owner,name,args,fn) or
                    consume_dispatch_policy.core_method_allowed(self,leaf,owner,name,args,fn) or
                    chess_protocol_policy.core_method_allowed(self,leaf,owner,name,args,fn)):
                    raise T.Unsupported(key, "nontrivial core method needs explicit typed Host atom")
                lowerer = SessionLowerer(self, leaf, owner, source_fp_context=source_fp_context)
                lowerer.current_method = name
                lowerer.native_truth_entry = truth_projection
                lowerer.discard_returns = discard_return
                lowerer.allow_null_returns = not discard_return
                params, prologue, defaults = self.parameter_prologue(lowerer, fn, key, args)
                self.infer_array_locals(lowerer, fn)
                self.infer_nullable_locals(lowerer, fn)
                prefix, remaining = self.lower_stat_display_prefix(lowerer, fn, key)
                body = prologue + prefix + lowerer.statements(remaining, "$.body" if not prefix else "$.body.after_display_prefix")
                preserve_fp = source_fp_context and contains_float_ir(body)
                if truth_projection:
                    project_native_returns(body, key)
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
                helper_result = self.contract.get("helper_signatures", {}).get(key, {}).get("result")
                source_result = T.ANNOTATIONS.get(fn.ret_type)
                if not discard_return and not truth_projection and helper_result and source_result and helper_result != source_result:
                    raise T.Unsupported(key, "helper return contract disagrees with source annotation")
                concrete = set(returns) - {'null', 'void'}
                joined = next(iter(concrete)) if len(concrete) == 1 else None
                inferred = 'bool' if truth_projection else 'void' if discard_return else result or source_result or helper_result or joined or (returns[0] if returns else "void")
                if inferred in T.DICT_FAMILIES:
                    raise T.Unsupported(key, 'raw Dict helper returns are outside this sealed consumer scope')
                if any(value != inferred and not (inferred in T.IDENTITIES and value in ('null', 'void')) for value in returns):
                    raise T.Unsupported(key, "helper has mixed dynamic return types")
                if inferred == 'null':
                    raise T.Unsupported(key, 'Null return needs a unique explicit identity domain')
                def identity_returns(statements):
                    for stmt in statements:
                        if stmt['op'] == 'return' and (stmt['value'] is None or stmt['value'].type == 'null'):
                            stmt['value'] = self.null_value(inferred, key + '.return')
                        elif stmt['op'] == 'if':
                            for _, branch in stmt['branches']:
                                identity_returns(branch)
                            identity_returns(stmt['else'])
                        elif stmt['op'] in ('for_view', 'for_array', 'while'):
                            identity_returns(stmt['body'])
                        elif stmt['op'] == 'match':
                            for _, branch in stmt['arms']:
                                identity_returns(branch)
                if inferred in T.IDENTITIES:
                    identity_returns(body)
                def terminal(statements):
                    if not statements:
                        return False
                    tail = statements[-1]
                    return (tail["op"] == "return" or (tail["op"] == "if" and terminal(tail["else"]) and
                        all(terminal(branch) for _, branch in tail["branches"])) or
                        (tail["op"] == "match" and tail["arms"] and not tail["arms"][-1][0] and
                         all(terminal(branch) for _, branch in tail["arms"])))
                if inferred != "void" and not terminal(body):
                    if truth_projection:
                        body.append({'op': 'return', 'value': native_truth_value(None, key + '.implicit_return')})
                    elif inferred not in T.IDENTITIES:
                        raise T.Unsupported(key, "helper has implicit-null return path")
                    else:
                        body.append({'op': 'return', 'value': self.null_value(inferred, key + '.implicit_return')})
                ir = {"owner": owner, "name": name, "leaf": leaf,
                    "params": params, "result": inferred,
                    "body": body, "fields": lowerer.used_fields, "param_reads": lowerer.param_reads,
                    "provided_argument_count": len(args), "defaults": defaults,
                    "nullable_locals": dict(lowerer.nullable_locals)}
            ir['discard_return'] = discard_return
            ir['native_truth_projection'], ir['preserve_source_fp'] = truth_projection, preserve_fp
            ir['source_fp_context'] = source_fp_context
            suffix = ('_callback' if discard_return else '') + ('_native_truth' if truth_projection else '_native_fp' if source_fp_context else '')
            ir["cpp_name"] = T.cpp_name(owner + "@" + leaf + ":" + ",".join(args), name + suffix)
            self.methods[token] = ir
            self.order.append(ir)
            return ir
        finally:
            self.active.remove(token)


def state_layout(program, contract, runtime):
    """Legacy declaring-state bitmaps, retained for the old Host include only.

    Executable field access/storage now comes from automatic leaf composites.
    Overlapping declaring pieces are represented there instead of rejected.
    """
    states = {}
    for key, field in contract.get("fields", {}).items():
        if field.get("storage") == "rule":
            states.setdefault(field["state"], set()).add(key.split("::")[0])
    result, occupied, overlaps = {}, {}, set()
    for state, owners in states.items():
        kinds = [i for i, row in enumerate(runtime["items"].values())
                 if owners.intersection(program.lineage(row["script"].removeprefix("res://")))]
        for kind in kinds:
            if kind in occupied:
                overlaps.add(kind)
            occupied[kind] = state
        result[state] = {"kind_ids": kinds, "source_owners": sorted(owners), "allocation": "actual_matching_kind_count"}
    return {"states": result, "entity_index_slots": 1, "overlap_rejected": False,
            "overlapping_kind_ids": sorted(overlaps), "runtime_storage": "automatic_most_derived_composite",
            "maximum_pool_reset": False, "base_source_handle_slots": "actual_entity_count"}


def scalar_host_include(plan):
    """Included inside Runtime; Root wires reset and per-object init hooks."""
    return '''// Generated scalar storage; do not hand-maintain one pool per item.
generated::ScalarStorage scalar_storage;
std::vector<std::uint16_t> scalar_actual_kinds;
template<class Declaring,class Leaf> Declaring& scalar_rule(EntityId self) {
    return scalar_storage.template get<Declaring,Leaf>(self-2);
}
void reset_generated_scalar_rules() {
    scalar_actual_kinds.clear();
    for(const auto& side:s.sides)for(const auto& item:side.input.items) {
        if(item.storage)continue;
        scalar_actual_kinds.push_back(static_cast<std::uint16_t>(item.item_id));
        for(std::int32_t slot=0;slot<item.n_gems;++slot)if(item.gems[slot]>=0)
            scalar_actual_kinds.push_back(static_cast<std::uint16_t>(item.gems[slot]));
    }
    if(!scalar_storage.reset(scalar_actual_kinds))stop(Domain::capacity,207);
}
void initialize_generated_scalar_rules(EntityId self) {
    const auto kind=std::size_t(s.item(self).item_id);
    if(kind>=generated::scalar_initializers<Runtime>.size()||!generated::scalar_initializers<Runtime>[kind]) {
        stop(Domain::unsupported,208,self);return;
    }
    generated::scalar_initializers<Runtime>[kind](*this,self);
}
'''


def build(program, contract, *, automatic_scalar_state=True):
    compiler = Compiler(program, contract, automatic_scalar_state=automatic_scalar_state)
    runtime = json.loads(F.RUNTIME.read_bytes())
    target_ids = set(contract.get("target_item_ids", range(len(runtime["items"]))))
    items, body_closed, initializer_audit = [], [], {}
    for item_id, (name, row) in enumerate(runtime["items"].items()):
        if item_id not in target_ids:
            continue
        leaf = row["script"].removeprefix("res://")
        entries, blocked = {}, []
        try:
            compiler.audit_trigger_entry(leaf)
        except T.Unsupported as error:
            blocked.append({'entry': 'trigger', 'node_path': error.path, 'reason': error.reason})
        for entry in contract["entry_points"]:
            if contract['entry_points'][entry].get('dependency_only') is True:
                entries[entry] = None
                continue
            try:
                ir = compiler.entry(leaf, entry)
                entries[entry] = ir["cpp_name"] if ir else None
            except T.Unsupported as error:
                blocked.append({"entry": entry, "node_path": error.path, "reason": error.reason})
        if not blocked:
            try:
                compiler.placement_tail(leaf)
            except T.Unsupported as error:
                blocked.append({'entry': 'placement_tail', 'node_path': error.path, 'reason': error.reason})
        if not blocked:
            try:
                initializer_audit[leaf] = compiler.audit_initializers(leaf)
                compiler.finalize_scalars(leaf)
                compiler.finalize_runtime_dependencies(leaf)
            except T.Unsupported as error:
                blocked.append({'entry': 'scalar_lifecycle', 'node_path': error.path, 'reason': error.reason})
        if not blocked:
            body_closed.append(item_id)
        items.append({"item_id": item_id, "name": name, "script": leaf, "entries": entries, "blocked": blocked})
    for item in items:
        for name, signature in contract['entry_points'].items():
            if signature.get('dependency_only') is True:
                item['entries'][name] = compiler.required_entries.get(item['script'], {}).get(name)
    used_contract = copy.deepcopy(compiler.contract)
    closed_leaves = {row['script'] for row in items if not row['blocked']}
    emitted_methods = [ir for ir in compiler.order if ir['leaf'] in closed_leaves]
    used_fields = {key for ir in emitted_methods for key in ir["fields"]}
    # The Host's Field enum/State interfaces stay stable even when an individual
    # selection does not read a declared slot. Declarations allocate no storage.
    required_fields = {key: value for ir in emitted_methods for key, value in ir['fields'].items()}
    scalar_keys = {key for leaf in closed_leaves for key in compiler.scalar_fields.get(leaf, set())}
    scalar_plan = S.plan_layout(program, {row['item_id']: row['script'] for row in items if not row['blocked']},
                                scalar_keys, candidates=S.merge_leaf_candidates(compiler.scalar_plans, closed_leaves),
                                contract=compiler.contract, context=compiler.layout_planning_context)
    layout = state_layout(program, contract, runtime)
    includes = ["../runtime/types.hpp", "../runtime/numeric.hpp", "../catalog/catalog.hpp"]
    if T.arrays_enabled(contract):
        includes.append('typed_arrays.hpp')
    includes += [path for path in contract.get("cpp_includes", []) if path not in includes]
    header = "#pragma once\n#include <array>\n#include <span>\n#include <cstddef>\n" + "".join('#include "' + path + '"\n' for path in includes)
    header += T.storage_schema(used_contract) + '\n' + scalar_plan.declarations_cpp() + "\nnamespace static_v1::generated {\n"
    for state, row in layout["states"].items():
        header += f"inline constexpr std::array<bool,{len(runtime['items'])}> uses_{state} = {{\n"
        header += ", ".join("true" if i in row["kind_ids"] else "false" for i in range(len(runtime["items"]))) + "\n};\n"
    emitter = T.CppEmitter(used_contract)
    header += "\n".join(emitter.method(ir) for ir in emitted_methods)
    scalar_init_names = {}
    for leaf in scalar_plan.leaves:
        name = S.token('initialize_scalar', leaf)
        scalar_init_names[leaf] = name
        header += '\ntemplate<class Host> inline void ' + name + '(Host& h, EntityId self) {\n'
        header += scalar_plan.initialization_cpp(leaf) + '\n}\n'
    header += 'template<class Host> using ScalarInitializer=void(*)(Host&,EntityId);\n'
    header += f'template<class Host> inline constexpr std::array<ScalarInitializer<Host>,{len(runtime["items"])}> scalar_initializers = {{\n'
    header += ', '.join('&' + scalar_init_names[row['script'].removeprefix('res://')] + '<Host>'
                        if kind in body_closed else 'nullptr' for kind, row in enumerate(runtime['items'].values())) + '\n};\n'
    for entry, signature in contract["entry_points"].items():
        params = ["Host&", "EntityId"] + [T.cpp_type(used_contract, typ) for typ in signature["args"]]
        result = T.cpp_type(used_contract, signature["result"])
        token = T.identifier(entry)
        values = ["nullptr"] * len(runtime["items"])
        for item in items:
            if not item["blocked"] and item["entries"].get(entry):
                values[item["item_id"]] = "&" + item["entries"][entry] + "<Host>"
        header += f"template<class Host> using Entry_{token} = {result}(*)({', '.join(params)});\n"
        header += f"template<class Host> inline constexpr std::array<Entry_{token}<Host>, {len(values)}> dispatch_{token} = {{\n"
        header += "\n".join("    " + ", ".join(values[i:i + 8]) + "," for i in range(0, len(values), 8)) + "\n};\n"
    card_extensions={}
    for policy in (card_counts_policy,lovers_source_policy):
        if used_contract.get(policy.POLICY,{}).get('enabled') is True:
            for table,leaves in policy.FIELD_TABLE_EXTENSIONS.items():
                card_extensions.setdefault(table,[]).extend(leaves)
    def authorize_card_extension(source,configuration,leaf):
        if leaf in card_counts_policy.LEAVES:
            return card_counts_policy.authorize_table_leaf(source,configuration,leaf)
        return lovers_source_policy.authorize_table_leaf(source,configuration,leaf)
    card_tables,card_table_evidence=card_chain_tables.emit(program,compiler,scalar_plan,items,used_contract,
        field_table_extensions=card_extensions,authorize_common_leaf=authorize_card_extension)
    header += card_tables
    chess_table_header,chess_table_evidence=chess_tables.emit(program,compiler,scalar_plan,items,used_contract)
    header += chess_table_header
    header += 'template<class Host> using PlacementTail=void(*)(Host&,EntityId);\n'
    header += f'template<class Host> inline constexpr std::array<PlacementTail<Host>,{len(runtime["items"])}> dispatch_placement_tail = {{\n'
    header += ', '.join('&' + compiler.placement_tails[row['script'].removeprefix('res://')] + '<Host>'
                        if kind in body_closed and compiler.placement_tails.get(row['script'].removeprefix('res://'))
                        else 'nullptr' for kind, row in enumerate(runtime['items'].values())) + '\n};\n'
    active_callbacks = [row for row in compiler.callback_order if row['leaf'] in closed_leaves]
    header += callback_dispatch_header(active_callbacks)
    header += "inline constexpr std::array<bool, " + str(len(runtime["items"])) + "> body_closed = {\n"
    header += ", ".join("true" if i in body_closed else "false" for i in range(len(runtime["items"]))) + "\n};\n}\n"
    host_ready = contract.get("host_effects_closed") is True
    source_methods = []
    for ir in emitted_methods:
        owner, name = ir["owner"], ir["name"]
        fn = program.method(owner, name)[1]
        identity = program.identities.get("sources", {}).get(program.classes[owner].source, {})
        source_methods.append({"owner": owner, "name": name, "leaf": ir["leaf"],
            "source": program.classes[owner].source, "source_identity": identity,
            "ast_sha256": F.sha(json.dumps(F.serialize(fn), sort_keys=True, separators=(",", ":"), allow_nan=False).encode()),
            "source_node_path": ir.get('source_node_path', '$'),
            "host_atom": owner + "::" + name in compiler.contract.get("calls", {}), "cpp_name": ir["cpp_name"]})
    report = {"schema_version": 1, "scope": "typed rule-body/call linkage;not native acceptance",
        "body_methods_closed": len(body_closed) == len(target_ids), "host_effects_closed": host_ready,
        "body_closed_item_ids": body_closed, "closed_item_ids": body_closed if host_ready else [], "items": items,
        "host_calls_required": sorted(compiler.host_calls), "field_slots_required": required_fields,
        "required_entries": compiler.required_entries,
        "host_source_bindings": compiler.contract.get("source_bindings", {}),
        "attribute_source_bindings": compiler.contract.get('attribute_source_bindings', {}),
        "identity_truth_source": compiler.contract.get('identity_truth_source'),
        "view_index_source": compiler.contract.get('view_index_source'),
        "local_numeric_phase_source": compiler.contract.get('local_numeric_phase_source'),
        "native_truth_projection_source": compiler.contract.get('native_truth_projection_source'),
        "stack_truth_projection": compiler.contract.get('stack_truth_projection'),
        "stack_truth_consumers": list(compiler.stack_truth_consumers.values()),
        "source_integer_iteration": compiler.contract.get('source_integer_iteration'),
        "descriptor_collection_policy": compiler.contract.get('descriptor_collection_policy'),
        "source_item_dict_policy": compiler.contract.get('source_item_dict_policy'),
        "exact_preparation_projection": compiler.contract.get('exact_preparation_projection'),
        "acorn_ace_projection": compiler.contract.get("acorn_ace_projection"),
        "speak_animals_projection": compiler.contract.get("speak_animals_projection"),
        "speak_animals_projection_audit": getattr(compiler,"speak_animals_projection_audit",{}),
        "rat_source_factory": compiler.contract.get("rat_source_factory"),
        "recombobulator_cache_projection": compiler.contract.get("recombobulator_cache_projection"),
        "recombobulator_cache_audit": getattr(compiler,"recombobulator_cache_audit",{}),
        "particle_draws_policy": compiler.contract.get("particle_draws_policy"),
        "character_stun_consumers": compiler.contract.get("character_stun_consumers"),
        "character_reincarnate_consumers": compiler.contract.get("character_reincarnate_consumers"),
        "dark_lantern_min_damage": compiler.contract.get("dark_lantern_min_damage"),
        "ring_typed_bridge": compiler.contract.get("ring_typed_bridge"),
        "ring_param_keys": compiler.contract.get("ring_param_keys"),
        "ring_cold_projection": compiler.contract.get("ring_cold_projection"),
        "ring_projection_audit": getattr(compiler,"ring_projection_audit",None),
        "ring_param_audit": getattr(compiler,"ring_param_audit",None),
        "affected_items_nocache": compiler.contract.get("affected_items_nocache"),
        "steal_stack_consumer": compiler.contract.get("steal_stack_consumer"),
        "puzzlebag_event_origin": compiler.contract.get("puzzlebag_event_origin"),
        "bag_null_truth_projection": compiler.contract.get("bag_null_truth_projection"),
        "chainsaw_fraction_consumers": compiler.contract.get("chainsaw_fraction_consumers"),
        "priority_steal_consumer": compiler.contract.get("priority_steal_consumer"),
        "water_event_truth_projection": compiler.contract.get("water_event_truth_projection"),
        "character_tail_consumers": compiler.contract.get("character_tail_consumers"),
        "rope_ledger_consumer": compiler.contract.get("rope_ledger_consumer"),
        "blinding_idle_consumers": compiler.contract.get("blinding_idle_consumers"),
        "combat_tail_consumers": compiler.contract.get("combat_tail_consumers"),
        "mr_struggles_consumers": compiler.contract.get("mr_struggles_consumers"),
        "stamina_capability_consumers": compiler.contract.get("stamina_capability_consumers"),
        "spike_inventory_consumers": compiler.contract.get("spike_inventory_consumers"),
        "perpetuum_consumers": compiler.contract.get("perpetuum_consumers"),
        "late_scalar_tail_initialization": compiler.contract.get("late_scalar_tail_initialization"),
        "consume_dispatch_source": compiler.contract.get("consume_dispatch_source"),
        "thunder_count_consumers": compiler.contract.get("thunder_count_consumers"),
        "thunder_charge_consumers": compiler.contract.get("thunder_charge_consumers"),
        "dual_stamina_truth": compiler.contract.get("dual_stamina_truth"),
        "fullbody_active_truth": compiler.contract.get("fullbody_active_truth"),
        "cold_connection_projection": compiler.contract.get("cold_connection_projection"),
        "random_stack_consumers": compiler.contract.get("random_stack_consumers"),
        "bomb_stack_consumer": compiler.contract.get("bomb_stack_consumer"),
        "ice_lethal_consumer": compiler.contract.get("ice_lethal_consumer"),
        "ukulele_terminal_loop": compiler.contract.get("ukulele_terminal_loop"),
        "eat_current_membership": compiler.contract.get("eat_current_membership"),
        "thor_owned_effect_source": compiler.contract.get("thor_owned_effect_source"),
        "inventory_null_iteration": compiler.contract.get("inventory_null_iteration"),
        "artifact_published_fatigue": compiler.contract.get("artifact_published_fatigue"),
        "bewitchment_source": compiler.contract.get("bewitchment_source"),
        "strong_demonic_dead_diagnostic": compiler.contract.get("strong_demonic_dead_diagnostic"),
        "serpent_mana_stack": compiler.contract.get("serpent_mana_stack"),
        "chain_whip_opponent_buffs": compiler.contract.get("chain_whip_opponent_buffs"),
        "pestilence_dead_diagnostic": compiler.contract.get("pestilence_dead_diagnostic"),
        "laboratory_source": compiler.contract.get("laboratory_source"),
        "evil_hat_source": compiler.contract.get("evil_hat_source"),
        "prismatic_source": compiler.contract.get("prismatic_source"),
        "cupcake_source": compiler.contract.get("cupcake_source"),
        "rainbow_source": compiler.contract.get("rainbow_source"),
        "ultima_source": compiler.contract.get("ultima_source"),
        "tesla_source": compiler.contract.get("tesla_source"),
        "wand_source": compiler.contract.get("wand_source"),
        "card_chain": compiler.contract.get("card_chain"),
        "card_counts": compiler.contract.get("card_counts"),
        "lovers_source": compiler.contract.get("lovers_source"),
        "chess_source": compiler.contract.get("chess_source"),
        "chess_protocol": compiler.contract.get("chess_protocol"),
        "chess_field_table_evidence": chess_table_evidence,
        "card_chain_field_table_evidence": card_table_evidence,
        "strong_vampiric_source": compiler.contract.get("strong_vampiric_source"),
        "pruned_pestilence_diagnostics": list(getattr(compiler,"pruned_pestilence_diagnostics",{}).values()),
        "pruned_strong_demonic_diagnostics": list(getattr(compiler,"pruned_strong_demonic_diagnostics",{}).values()),
        "cold_shop_ready_projection": compiler.contract.get("cold_shop_ready_projection"),
        "pruned_cold_shop_ready_if": getattr(compiler,"pruned_cold_shop_ready_if",None),
        "pumpkin_descriptor_projection": compiler.contract.get("pumpkin_descriptor_projection"),
        "pruned_cold_connection_nodes": [dict(leaf=k[0],method=k[1],path=k[2],**v)
            for k,v in sorted(getattr(compiler,"pruned_cold_connection_nodes",{}).items())],
        "acorn_ace_projection_audit": getattr(compiler,"acorn_ace_projection_audit",{}),
        "ranger_extension_projection": compiler.contract.get('ranger_extension_projection'),
        "pruned_exact_preparation_nodes": [dict(value,leaf=key[0],owner=key[1],method=key[2])
            for key,value in getattr(compiler,'pruned_exact_preparation_nodes',{}).items()],
        "typed_arrays_source": compiler.contract.get('typed_arrays_source'),
        "readonly_cell_literals": compiler.contract.get('readonly_cell_literals'),
        "readonly_cell_literal_source": compiler.contract.get('readonly_cell_literal_source'),
        "source_dead_diagnostics": compiler.contract.get('source_dead_diagnostics'),
        "stat_display_override_prefix": compiler.contract.get('stat_display_override_prefix'),
        "stat_display_override_prefix_source": compiler.contract.get('stat_display_override_prefix_source'),
        "lowered_stat_display_prefixes": compiler.lowered_stat_display_prefixes,
        "pruned_source_diagnostics": list(compiler.pruned_diagnostics.values()),
        "source_empty_environment_ifs": compiler.contract.get('source_empty_environment_ifs'),
        "pruned_empty_environment_ifs": list(compiler.pruned_empty_environment_ifs.values()),
        "light_origin_condition": compiler.contract.get('light_origin_condition'),
        "lowered_light_origin_conditions": list(compiler.lowered_light_origin_conditions.values()),
        "engineer_box_closure": compiler.contract.get('engineer_box_closure'),
        "pruned_engineer_box_guards": list(compiler.pruned_engineer_guards.values()),
        "literal_signal_emits": compiler.contract.get('literal_signal_emits'),
        "literal_callback_fanouts": compiler.contract.get('literal_callback_fanouts'),
        "origin_item_guards": compiler.contract.get('origin_item_guards'),
        "origin_item_guard_source": compiler.contract.get('origin_item_guard_source'),
        "unused_literal_null_formals": compiler.contract.get('unused_literal_null_formals'),
        "runtime_table_dependencies": compiler.contract.get('runtime_table_dependencies'),
        "runtime_table_dependency_resolutions": [{'leaf': leaf, 'entry': name,
            'cpp_name': compiler.resolved_runtime_entries.get((leaf, name)),
            'resolved': (leaf, name) in compiler.resolved_runtime_entries}
            for leaf, name in sorted(compiler.pending_runtime_entries)],
        "state_layout": layout,
        "automatic_scalar_layout": scalar_plan.report(),
        "automatic_scalar_enabled": automatic_scalar_state,
        "scalar_leaf_proofs": {leaf: compiler.scalar_proofs.get(leaf, {}) for leaf in closed_leaves},
        "late_prepare_initialization": compiler.contract.get(late_prepare_policy.SECTION),
        "late_prepare_proofs": compiler.late_prepare_audits,
        "scalar_fresh_ready_proofs": compiler.scalar_fresh_ready_audits,
        "inert_unselected_initializers": initializer_audit,
        "placement_closure": compiler.placement_audits,
        "callbacks": active_callbacks,
        "timer_names": compiler.timer_names,
        "timer_binding_scope": 'literal newItemTimer/getTimer only;TimerId is nullable identity,not numeric;callbacks dispatch only from timer phase;null getter is explicit unsupported',
        "callback_dispatch_integration": 'generated backend dispatch invokes generated::dispatch_callback(h,receiver,method,args);false is explicit unsupported',
        "signal_schema_identity": None if compiler.signal_schema is None else {
            'path': 'native_sim_cpp/static_v1/catalog/signal_schema.json',
            'sha256': F.sha((Path(__file__).resolve().parents[1] / 'catalog/signal_schema.json').read_bytes()),
            'generator_sha256': compiler.signal_schema['generator_sha256'],
            'producer_cpp': compiler.signal_schema['cpp_sources']},
        "placement_integration_required": 'After common placement/onAddToInventory, call non-null dispatch_placement_tail once; never replay CoreItem.addToInventory',
        "scalar_host_include": scalar_host_include(scalar_plan),
        "scalar_integration_required": ['include scalar_rules.inc inside Runtime',
            'reset_generated_scalar_rules after selecting generated backend and before assembly',
            'initialize_generated_scalar_rules(self) exactly once at original per-object init_fields point before setup/ready'],
        "methods": [F.serialize(ir) for ir in emitted_methods], "native_passed": 0,
        "source_methods": source_methods,
        "input_identity": {key: value for key, value in program.identities.items() if key != "sources"},
        "dynamic_runtime_fallback": False, "runtime_sha256": F.sha(F.RUNTIME.read_bytes()),
        "recipe_sha256": program.identities["recipe_sha256"]}
    report["lowering_semantics"] = {
        'typed_arrays': {'enabled': T.arrays_enabled(contract), 'families': dict(T.ARRAY_FAMILIES),
            'assignment': 'Ref alias;annotated Array default constructs one empty header;certified enum view copies fresh',
            'iteration': 'capture length once;each iteration reads current initialized physical slot by value',
            'excluded': 'Dict/heterogeneous or nested arrays,Array equality/truth,index writes,missing I64 as zero;only ItemArray foreach projects Source Null to zero iterations,not scalar size/empty or IntArray'},
        'native_truth_projection': {'entries': sorted(projected_name for projected_name in NATIVE_TRUTH_ENTRIES
                if contract['entry_points'].get(projected_name, {}).get('native_truth_projection') == 'numeric_or_null'),
            'scope': 'Native consumer wrappers only;numeric/bare or literal or implicit Null returns;objects/containers rejected',
            'raw_helpers': 'independent cache token/CPP names retain raw typed returns;FP helper clones retain those raw types'},
        'local_numeric_phases': {'enabled': contract.get('local_numeric_phases', {}).get('enabled') is True,
            'scope': 'straight-line unannotated local Int/Float versions only;no field or control-flow type join',
            'fp_evaluation': 'phase operands/results use volatile scalar materialization;initial source tag is retained'},
        'literal_constants': 'numeric/bool literal or unary sign only;same-tag annotation only;nonliteral init_static work rejected',
        'static_class_receiver': 'authenticated_static_class_receiver_v1;actual unique class_name,source method proof,and visible shadows checked',
        "identity_truth": {"source": "gd_rt.hpp:271,312;gd_rt.cpp:342",
            "scope": "explicitly bound legal object_or_null domains only;ID0 is true;only each typed Null sentinel is false",
            "control_flow": "if/not/bool/coerced bool annotations use the same bool conversion;and/or remain lazy",
            "literal_null": "Bool false only in syntactically proven truth/bool-annotation contexts;no numeric Null=0 or unknown reference fallback"},
        "property_write": {"reference": "gd_to_cpp.py:1478-1489;frozen shard_09.cpp:368-380",
            "authentication": "source VarDecl annotation/AST/effective hash plus frozen getter/setter C++ identity",
            "receiver": "non-Ident source temporary captured once;Ident handle accepted only when RHS cannot rebind it",
            "compound": "old get_prop/RHS order is not source-fixed;accept only proven commuting mutations",
            "writeback": "finish RHS and arithmetic,then source-annotated scalar setter;no pool member reference across nested RHS",
            "unsupported": "unbound/readonly fields,index writes,interfering or unknown compound effects,nullable fixed-scalar result domain"},
        "descriptor": {"type": "DescriptorRef;known key plus full/placeholder identity",
            "literals": "contract known static string keys only;receiver and lookup calls retain source ANF order",
            "initialization": "after_setup fields/attributes/atoms rejected in pre-setup init_fields",
            "unsupported": "unknown/dynamic names,numeric getP index,unbound properties,mixed identity domains"},
        "placement_tail": {"reference": "actual inherited addToInventory AST and source identity",
            "shape": "first unconditional super with original 3 parameters;tail cannot use external parameters",
            "evaluation": "CoreItem common placement/onAdd once,then separate base-to-leaf suffix functions",
            "unsupported": "unknown prefix,conditional or reordered super,external parameter use,nonvoid suffix"},
        "defaults": {"reference": "native_sim_cpp/tools/gd_to_cpp.py:1803-1811",
            "evaluation": "callee declaration order after all provided arguments;scalar annotation coercion before next default",
            "specialization": "provided argument arity/types;unneeded defaults not evaluated",
            "unknown_null_domain": "rejected;explicit identity null only"},
        "match": {"reference": "native_sim_cpp/tools/gd_to_cpp.py:1565-1580",
            "evaluation": "copied scrutinee once;ordered gd_eq-compatible tests;lazy comma patterns;first arm only",
            "numeric_equality_reference": "native_sim_cpp/versions/1.1.10/gd_rt.cpp:357-390",
            "unsupported": "container/string patterns,unknown or mixed identity domains,non-final wildcard"}}
    mechanisms = collections.defaultdict(lambda: {"entry_rejections": 0, "item_ids": set()})
    for item in items:
        for blocked in item["blocked"]:
            row = mechanisms[blocked["reason"]]
            row["entry_rejections"] += 1
            row["item_ids"].add(item["item_id"])
    report["blocked_mechanisms"] = [{"reason": reason, "entry_rejections": row["entry_rejections"],
        "item_count": len(row["item_ids"]), "item_ids": sorted(row["item_ids"])}
        for reason, row in sorted(mechanisms.items(), key=lambda pair: (-len(pair[1]["item_ids"]), pair[0]))]
    return report, header


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contract", required=True)
    parser.add_argument("--report", required=True)
    parser.add_argument("--header", required=True)
    parser.add_argument('--scalar-host', help='Companion include path; default beside header as scalar_rules.inc')
    parser.add_argument('--no-auto-scalar', action='store_true', help='Diagnostic same-contract body-closure comparison only')
    parser.add_argument("--scan-all", action="store_true", help="readonly body scan of all519;does not edit the input contract")
    parser.add_argument('--profile-out', help='Optional exclusive Python generation-cost profile;no extra generation run')
    args = parser.parse_args()
    raw = Path(args.contract).read_bytes()
    contract = json.loads(raw)
    if args.scan_all:
        contract.pop("target_item_ids", None)
    program = F.load_program()
    if args.profile_out:
        import cProfile
        import marshal
        profile = cProfile.Profile()
        # Reserve before doing work;never replace an old profile receipt.
        with Path(args.profile_out).open('xb') as stream:
            try:
                profile.enable()
                report, header = build(program, contract, automatic_scalar_state=not args.no_auto_scalar)
            finally:
                profile.disable()
                profile.create_stats()
                marshal.dump(profile.stats, stream)
    else:
        report, header = build(program, contract, automatic_scalar_state=not args.no_auto_scalar)
    report["scan_all"] = args.scan_all
    report["contract_sha256"] = F.sha(raw)
    for path, text in ((args.report, json.dumps(report, indent=2, allow_nan=False)), (args.header, header),
                       (args.scalar_host or str(Path(args.header).with_name('scalar_rules.inc')), report['scalar_host_include'])):
        with Path(path).open("x", encoding="utf8", newline="\n") as stream:
            stream.write(text + "\n")


if __name__ == "__main__":
    main()
