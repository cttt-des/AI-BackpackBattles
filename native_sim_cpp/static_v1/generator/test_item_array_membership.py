"""Sealed ItemArray membership/default-getter transport; no Native/full scan."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
import state_layout as S
import source_identifier_projection as identifiers


class ItemArrayMembershipTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = F.load_program()
        cls.fragment = json.loads(Path(__file__).with_name('item_array_membership_atoms_contract.json').read_bytes())

    def synthetic(self, expression, args=(('key', 'item'), ('array', 'item_array')), *, calls=None, fields=None):
        owner = 'gd_core_items/ArrayMembership.gd'
        text = 'extends Reference\n' + ('var target\n' if fields else '')
        text += 'func probe(' + ','.join(name for name, _ in args) + '):\n\treturn ' + expression + '\n'
        p = F.Program(self.program.parser, {owner: text}, {})
        cfg = {'typed_arrays': {'enabled': True}, 'item_array_membership': copy.deepcopy(self.fragment['item_array_membership']),
               'entries': {owner + '::probe': {'args': [typ for _, typ in args], 'result': 'bool'}},
               'calls': calls or {}, 'fields': fields or {}}
        return p, owner, cfg

    def lower(self, expression, **kwargs):
        p, owner, cfg = self.synthetic(expression, **kwargs)
        ir = T.Lowerer(p, owner, cfg).lower('probe')
        return ir['body'][0]['value'], T.CppEmitter(cfg).method(ir)

    def test_exact_item_and_null_keys_and_default_off_rejection(self):
        value, _ = self.lower('key in array')
        self.assertEqual((value.type, value.data['key'], value.data['args_before_receiver']), ('bool', 'item_array::in', True))
        value, cpp = self.lower('null in array', args=(('array', 'item_array'),))
        self.assertEqual((value.children[1].type, value.children[1].data), ('item', 'no_entity'))
        self.assertIn('no_entity', cpp)
        for args in ((('key', 'i64'), ('array', 'item_array')), (('key', 'character'), ('array', 'item_array')),
                     (('key', 'item'), ('array', 'i64_array')), (('key', 'item'), ('array', 'item_view'))):
            with self.subTest(args=args), self.assertRaises(T.Unsupported): self.lower('key in array', args=args)
        p, owner, cfg = self.synthetic('key in array');cfg.pop('item_array_membership')
        with self.assertRaisesRegex(T.Unsupported, 'explicit identity-family policy'): T.Lowerer(p, owner, cfg).lower('probe')
        with self.assertRaises(T.Unsupported): self.lower('key in null', args=(('key', 'item'),))

    def test_stable_caller_key_precedes_effectful_array_exactly_once(self):
        calls = {'builtin::effect': {'args': [], 'result': 'item_array', 'cpp': 'h.effect_array()'}}
        value, cpp = self.lower('key in effect()', args=(('key', 'item'),), calls=calls)
        self.assertEqual(T.evaluation_indices(value), [1, 0])
        self.assertEqual(cpp.count('h.effect_array()'), 1)
        self.assertLess(cpp.index('v_key'), cpp.index('h.effect_array()'))
        self.assertLess(cpp.index('h.effect_array()'), cpp.index('h.rule_item_array_membership('))
        self.lower('self in effect()', args=(), calls=calls)

    def test_mutable_field_or_effectful_key_needs_both_operands_pure(self):
        key = 'gd_core_items/ArrayMembership.gd::target'
        fields = {key: {'type': 'item', 'cpp': 'h.target', 'storage': 'base'}}
        effect = {'builtin::effect': {'args': [], 'result': 'item_array', 'cpp': 'h.effect_array()'}}
        with self.assertRaisesRegex(T.Unsupported, 'immutable caller key or both readonly'):
            self.lower('target in effect()', args=(), calls=effect, fields=fields)
        pure = copy.deepcopy(effect);pure['builtin::effect']['ready_effect'] = 'readonly_no_dispatch'
        value, _ = self.lower('target in effect()', args=(), calls=pure, fields=fields)
        self.assertEqual(value.data['operand_order_proof'], 'readonly_operands')
        calls = {'builtin::choose': {'args': [], 'result': 'item', 'cpp': 'h.choose_item()'}}
        with self.assertRaisesRegex(T.Unsupported, 'immutable caller key or both readonly'):
            self.lower('choose() in array', args=(('array', 'item_array'),), calls=calls)

    def test_all_actual_getter_declarations_default_to_primary_int_zero(self):
        actual = {owner: fn for owner, info in self.program.classes.items() for fn in info.decl.funcs if fn.name == 'getAffectedItems'}
        audit = self.fragment['default_argument_audit']
        self.assertEqual(set(actual), {'gd_core/CoreItem.gd', 'gd_core_items/StrongPestilenceFlask.gd'})
        self.assertEqual(set(actual), {row['owner'] for row in audit['all_declarations']})
        for owner, fn in actual.items():
            self.assertEqual((len(fn.params), F.symbol_path(fn.params[0].default)), (1, 'CoreConst.Affected.Primary'))
            value = T.Lowerer(self.program, owner).enum(F.symbol_path(fn.params[0].default))
            self.assertEqual((value.type, value.op, value.data), ('i64', 'literal', 0))
            self.assertEqual(F.serialize(fn.params[0].default), next(r for r in audit['all_declarations'] if r['owner'] == owner)['default_ast'])
        text = Path(__file__).with_name('item_array_membership_atoms.inc').read_text()
        self.assertIn('if(receiver==no_entity)return {}', text)
        self.assertIn('rule_affected_items(receiver,I64{0})', text)
        self.assertNotIn('rule_base_affected_items', text)

    def test_null_projection_is_distinct_from_has_and_uses_live_store(self):
        text = Path(__file__).with_name('item_array_membership_atoms.inc').read_text()
        self.assertIn('if(array.is_null())return false', text)
        self.assertIn('arrays::contains(array,needle)', text)
        for forbidden in ('duplicate(', 'make_empty(', 'sort(', 'capture('): self.assertNotIn(forbidden, text)
        # Actual Null/nonNull/live-prefix execution belongs to the real-fragment
        # C++ component supplied alongside this transport test,not this string audit.

    def test_actual_ruby_full_ready_with_source_bound_fresh_placement_proof(self):
        cfg = json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        projection = json.loads(Path(__file__).with_name('source_identifier_projection_contract.json').read_bytes())
        cfg[identifiers.POLICY] = projection[identifiers.POLICY]
        cfg['item_array_membership'] = self.fragment['item_array_membership']
        cfg['calls'].update(self.fragment['calls'])
        cfg['source_bindings'].update(self.fragment['source_bindings'])
        cfg['source_bindings'].update(self.fragment['dependency_source_bindings'])
        previous = C.SessionLowerer._expr
        def expr(lowerer, node, path):
            projected = identifiers.lower(lowerer, node, path)
            return projected if projected is not None else previous(lowerer, node, path)
        with mock.patch.object(C.SessionLowerer, '_expr', expr):
            compiler = C.Compiler(self.program, cfg)
            ready = compiler.entry('gd_core_items/RubyEgg.gd', '_readyInit')
        leaf = 'gd_core_items/RubyEgg.gd'
        resolve = lambda name: compiler.entry(leaf, name)
        overlay = identifiers.ready_proof_inputs(self.program, compiler.contract, leaf, ready, compiler.order, resolve)
        proof = S.prove_ready(compiler.scalar_plans[leaf], leaf, overlay['ready'], overlay['methods'], resolve,
            callbacks={r['method_id']: r for r in compiler.callback_order if r['leaf'] == leaf})
        cpp = '\n'.join(T.CppEmitter(compiler.contract).method(ir) for ir in compiler.order)
        self.assertIn('rule_item_affected_items_default', cpp)
        self.assertIn('rule_item_array_membership', cpp)
        self.assertTrue(ready)
        self.assertFalse(compiler.scalar_plans[leaf].unresolved(leaf, proof))


if __name__ == '__main__': unittest.main()
