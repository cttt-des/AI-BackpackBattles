"""Source-literal callback components only; no C++/DLL/battle execution."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import compile_rules as C
import typed_pass as T


class CallbackLoweringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser, _, _ = F.load_inputs()

    def program(self, body):
        return F.Program(self.parser, {'gd_core/CoreItem.gd': 'extends Reference\nvar ctx\n'
            'func connectForCombat(emitter, signalName, methodName, binds = []):\n\tpass\n',
            'gd_core_items/Leaf.gd': 'extends CoreItem\n' + body}, {})

    @staticmethod
    def contract():
        return {'param_pos': 'h.template param_index<{index}>({self})',
            'callback_connect': {'source_method': 'gd_core/CoreItem.gd::connectForCombat',
            'receiver_field': 'gd_core/CoreItem.gd::ctx', 'phase': 'after_setup',
            'cpp': 'h.rule_connect_for_combat({self}, {arg0}, static_cast<SignalKey>({signal_key}), static_cast<MethodId>({callback_id}))',
            'emits_signals': []}}

    def compiler(self, text, contract=None):
        return C.Compiler(self.program(text), contract or self.contract())

    def cpp(self, compiler):
        return '\n'.join(T.CppEmitter(compiler.contract).method(ir) for ir in compiler.order)

    def test_literal_registration_closes_actual_receiver_callback(self):
        c = self.compiler('func prepare():\n\tconnectForCombat(self, "activated", "changed")\n'
                          'func changed(event):\n\treturn 7\n')
        c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'prepare', [], 'void')
        row = c.callback_order[0]
        self.assertEqual((row['leaf'], row['name'], row['payload']), ('gd_core_items/Leaf.gd', 'changed', ['event']))
        self.assertIn('h.rule_entity_emitter(', self.cpp(c))
        self.assertIn('h.rule_connect_for_combat(self,', self.cpp(c))
        dispatcher = C.callback_dispatch_header(c.callback_order)
        self.assertIn('args.event', dispatcher)
        self.assertIn('default:return false', dispatcher)

    def test_all_schema_payload_slots_keep_tags_and_pair_order(self):
        examples = {'activated': (['event'], ['event']), 'attacked': (['damage_result'], ['damage']),
            'character_damaged': (['i64', 'event'], ['integer', 'event']),
            'character_overhealed': (['f64', 'event'], ['amount', 'event']),
            'charge_emitted': (['item'], ['origin']), 'piece_captured': (['item', 'item'], ['origin', 'secondary']),
            'class_changed': ([], []), 'used_stamina': (['f64'], ['amount'])}
        for signal, (types, slots) in examples.items():
            params = ', '.join('arg' + str(i) for i in range(len(types)))
            c = self.compiler('func prepare():\n\tconnectForCombat(self, "' + signal + '", "callback")\n'
                              'func callback(' + params + '):\n\tpass\n')
            c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'prepare', [], 'void')
            with self.subTest(signal=signal):
                self.assertEqual(c.callback_order[0]['provided'], types)
                text = C.callback_dispatch_header(c.callback_order)
                expected = '(h, receiver' + ''.join(', args.' + slot for slot in slots) + ')'
                self.assertIn(expected, text)
                if types and types[0] == 'i64':
                    self.assertNotIn('args.amount', text)

    def test_zero_argument_callback_ignores_already_evaluated_payload(self):
        c = self.compiler('func prepare():\n\tconnectForCombat(self, "activated", "callback")\n'
                          'func callback():\n\tpass\n')
        c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'prepare', [], 'void')
        self.assertEqual(c.callback_order[0]['provided'], [])
        self.assertNotIn('args.event', C.callback_dispatch_header(c.callback_order))
        # The same zero-payload registration API is usable by a future timer.
        row = c.callback('gd_core_items/Leaf.gd', 'callback', [], 'timer.component')
        self.assertEqual(row['payload'], [])

    def test_callback_defaults_and_annotation_coercion_execute_in_callee(self):
        contract = self.contract()
        contract['calls'] = {'builtin::fallback': {'args': [], 'result': 'f64', 'cpp': 'h.fallback()'}}
        c = self.compiler('func prepare():\n\tconnectForCombat(self, "used_stamina", "callback")\n'
            'func callback(amount: int, extra = fallback()):\n\treturn amount + extra\n', contract)
        c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'prepare', [], 'void')
        callback = next(ir for ir in c.order if ir.get('discard_return'))
        text = T.CppEmitter(c.contract).method(callback)
        self.assertLess(text.index('numeric::as_int'), text.index('h.fallback()'))
        prepare = next(ir for ir in c.order if ir['name'] == 'prepare')
        self.assertNotIn('h.fallback()', T.CppEmitter(c.contract).method(prepare))
        self.assertIn('(h, receiver, args.amount)', C.callback_dispatch_header(c.callback_order))

    def test_discarded_return_keeps_effect_and_whole_numeric_expression(self):
        contract = self.contract()
        contract['calls'] = {'builtin::effect': {'args': [], 'result': 'f64', 'cpp': 'h.effect()'}}
        c = self.compiler('func prepare():\n\tconnectForCombat(self, "activated", "callback")\n'
            'func callback(event):\n\tif getP1():\n\t\treturn effect() + 2.0\n\treturn 1\n', contract)
        c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'prepare', [], 'void')
        ir = next(ir for ir in c.order if ir.get('discard_return'))
        self.assertEqual(ir['result'], 'void')
        cpp = self.cpp(c)
        self.assertIn('h.effect()', cpp)
        self.assertIn('numeric::add', cpp)
        self.assertIn('return;', cpp)
        # Ordinary helper use cannot borrow callback's ignored-return contract.
        with self.assertRaisesRegex(T.Unsupported, 'mixed dynamic return'):
            c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'callback', ['event'])

    def test_binds_are_not_forwarded_but_effects_keep_argument_order(self):
        contract = self.contract()
        contract['calls'] = {'builtin::emitter_factory': {'args': [], 'result': 'item', 'cpp': 'h.emitter_factory()'},
            'builtin::first': {'args': [], 'result': 'f64', 'cpp': 'h.first()'},
            'builtin::second': {'args': [], 'result': 'event', 'cpp': 'h.second()'}}
        c = self.compiler('func prepare():\n'
            '\tconnectForCombat(emitter_factory(), "activated", "callback", [first(), {"key": second()}])\n'
            'func callback(event):\n\tpass\n', contract)
        c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'prepare', [], 'void')
        cpp = self.cpp(c)
        positions = [cpp.index(name) for name in ['h.emitter_factory()', 'h.first()', 'h.second()', 'h.rule_connect_for_combat(']]
        self.assertEqual(positions, sorted(positions))
        self.assertEqual(c.callback_order[0]['provided'], ['event'])
        self.assertNotIn('binds', C.callback_dispatch_header(c.callback_order))

    def test_emitter_domains_context_combat_and_null_do_not_merge(self):
        c = self.compiler('func prepare():\n'
            '\tconnectForCombat(ctx, "class_changed", "callback")\n'
            '\tconnectForCombat(ctx.combat, "class_changed", "callback")\n'
            '\tconnectForCombat(null, "class_changed", "callback")\n'
            'func callback():\n\tpass\n')
        c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'prepare', [], 'void')
        cpp = self.cpp(c)
        for call in ['h.rule_context_emitter()', 'h.rule_combat_emitter()', 'h.rule_entity_emitter(no_entity)']:
            self.assertIn(call, cpp)
        self.assertEqual(cpp.count('h.rule_connect_for_combat('), 3)

    def test_dynamic_names_unknown_signal_method_and_context_shadow_fail_closed(self):
        cases = ['connectForCombat(self, signal, "callback")', 'connectForCombat(self, "activated", method)',
            'connectForCombat(self, "unknown", "callback")', 'connectForCombat(self, "activated", "missing")',
            'connectForCombat(ctx.combat, "activated", "callback")']
        for expression in cases:
            c = self.compiler('func prepare(ctx: CoreItem):\n\t' + expression + '\nfunc callback(event):\n\tpass\n')
            with self.subTest(expression=expression), self.assertRaises(T.Unsupported):
                c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'prepare', ['item'], 'void')

    def test_deferred_self_registration_is_not_a_compile_time_recursive_call(self):
        c = self.compiler('func prepare():\n\tconnectForCombat(self, "activated", "callback")\n'
            'func callback(event):\n\tconnectForCombat(self, "activated", "callback")\n')
        c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'prepare', [], 'void')
        self.assertEqual(len(c.callback_order), 1)
        self.assertEqual(self.cpp(c).count('h.rule_connect_for_combat('), 2)

    def test_failed_deferred_body_stays_failed_on_repeated_entry_or_alias(self):
        c = self.compiler('func prepare():\n\tconnectForCombat(self, "activated", "callback")\n'
            'func callback(event):\n\tunknown_call()\n')
        for _ in range(2):
            with self.assertRaisesRegex(T.Unsupported, 'unknown_call'):
                c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'prepare', [], 'void')
        self.assertIsNone(c.callback_order[0]['cpp_name'])
        self.assertTrue(c.callback_order[0]['error'])

    def test_leaf_trigger_override_cannot_hide_behind_closed_cooldown_body(self):
        c = self.compiler('func trigger():\n\tpass\nfunc doCooldownEffect():\n\tpass\n')
        with self.assertRaisesRegex(T.Unsupported, 'trigger override requires'):
            c.audit_trigger_entry('gd_core_items/Leaf.gd')
        c.contract['entry_points'] = {'trigger': {'args': [], 'result': 'void'}}
        c.audit_trigger_entry('gd_core_items/Leaf.gd')

    def ready_compiler(self, ready):
        contract = self.contract()
        contract['entry_points'] = {'_readyInit': {'args': [], 'result': 'void'}}
        contract['calls'] = {'builtin::emit_now': {'args': [], 'result': 'void', 'cpp': 'h.emit_now()',
            'emits_signals': ['activated']}, 'builtin::other_signal': {'args': [], 'result': 'void',
            'cpp': 'h.other_signal()', 'emits_signals': ['attacked']}}
        return self.compiler('var cache\nfunc callback(event):\n\tvar observed = cache\n'
            'func _readyInit():\n' + ready, contract)

    def test_ready_registration_does_not_invoke_but_emit_sees_current_cache(self):
        for ready, accepted in [
            ('\tconnectForCombat(self, "activated", "callback")\n\tcache = getP1()\n\temit_now()\n', True),
            ('\tconnectForCombat(self, "activated", "callback")\n\temit_now()\n\tcache = getP1()\n', False),
            ('\temit_now()\n\tconnectForCombat(self, "activated", "callback")\n\tcache = getP1()\n', True),
            ('\tconnectForCombat(self, "activated", "callback")\n\tother_signal()\n\tcache = getP1()\n', True),
        ]:
            c = self.ready_compiler(ready)
            c.entry('gd_core_items/Leaf.gd', '_readyInit')
            with self.subTest(ready=ready):
                if accepted:
                    c.finalize_scalars('gd_core_items/Leaf.gd')
                else:
                    with self.assertRaisesRegex(T.Unsupported, 'Null before assignment'):
                        c.finalize_scalars('gd_core_items/Leaf.gd')

    def test_ready_branch_union_and_loop_registration_fixed_point(self):
        ready = '\tif getP1():\n\t\tconnectForCombat(self, "activated", "callback")\n\temit_now()\n\tcache = getP1()\n'
        c = self.ready_compiler(ready)
        c.entry('gd_core_items/Leaf.gd', '_readyInit')
        with self.assertRaisesRegex(T.Unsupported, 'Null before assignment'):
            c.finalize_scalars('gd_core_items/Leaf.gd')
        # First iteration has no listener; a later iteration can emit it.
        ready = '\tfor item in items():\n\t\temit_now()\n\t\tconnectForCombat(self, "activated", "callback")\n\tcache = getP1()\n'
        c = self.ready_compiler(ready)
        c.contract['views'] = {'item_view': {'cpp': 'ItemView', 'element': 'item',
            'iteration': 'snapshot_length', 'immutable_elements': True}}
        c.contract['calls']['builtin::items'] = {'args': [], 'result': 'item_view', 'cpp': 'h.items()',
            'ready_effect': 'readonly_no_dispatch'}
        c.entry('gd_core_items/Leaf.gd', '_readyInit')
        with self.assertRaisesRegex(T.Unsupported, 'Null before assignment'):
            c.finalize_scalars('gd_core_items/Leaf.gd')


if __name__ == '__main__':
    unittest.main()
