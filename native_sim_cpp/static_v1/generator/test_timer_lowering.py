"""TimerId/compiler components; no native, timing or generated file writes."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
import state_layout as S


class TimerLoweringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser, _, _ = F.load_inputs()

    def program(self, body):
        return F.Program(self.parser, {'gd_core/CoreItem.gd': 'extends Reference\nvar ctx\n'
            'func newItemTimer(timerName: String, method: String, isMulti: bool = false) -> CoreTimer:\n\tpass\n'
            'func getTimer(timerName: String):\n\treturn null\n',
            'gd_core_items/Leaf.gd': 'extends CoreItem\n' + body}, {})

    @staticmethod
    def contract():
        return {'param_pos': 'h.template param_index<{index}>({self})', 'entry_points': {
            '_readyInit': {'args': [], 'result': 'void'}, 'onPrepare': {'args': [], 'result': 'void'}},
            'timer_factories': {
                'gd_core/CoreItem.gd::newItemTimer': {'operation': 'create', 'result': 'timer',
                    'cpp': 'h.rule_new_item_timer({self}, rule_timers::NameKey{{{name_key}}}, MethodId{{{callback_id}}}, {arg0})',
                    'phase': 'after_setup', 'emits_signals': [], 'timer_dispatch': 'phase_only'},
                'gd_core/CoreItem.gd::getTimer': {'operation': 'lookup', 'result': 'timer',
                    'cpp': 'h.rule_get_timer({self}, rule_timers::NameKey{{{name_key}}})',
                    'phase': 'after_setup', 'emits_signals': []}},
            'identity_equal': {'timer': {'cpp': '({arg0} == {arg1})', 'ready_effect': 'readonly_no_dispatch'}},
            'calls': {'timer::start': [
                {'args': [], 'result': 'void', 'cpp': 'h.rule_timer_start({recv})', 'emits_signals': []},
                *[{'args': [typ], 'result': 'void', 'cpp': 'h.rule_timer_start({recv}, {arg0})', 'emits_signals': []}
                  for typ in ('f64', 'i64', 'bool')],
                {'args': ['null'], 'result': 'void', 'cpp': 'h.rule_timer_start_null({recv})', 'emits_signals': []}],
                'timer::stop': {'args': [], 'result': 'void', 'cpp': 'h.rule_timer_stop({recv})', 'emits_signals': []},
                'timer::get_time_left': {'args': [], 'result': 'f64', 'cpp': 'h.rule_timer_get_time_left({recv})',
                    'ready_effect': 'readonly_no_dispatch', 'null_receiver': 'explicit unsupported'},
                'timer::is_stopped': {'args': [], 'result': 'bool', 'cpp': 'h.rule_timer_is_stopped({recv})',
                    'ready_effect': 'readonly_no_dispatch', 'null_receiver': 'explicit unsupported'}}}

    def compiler(self, text, contract=None):
        return C.Compiler(self.program(text), contract or self.contract())

    def ready(self, compiler):
        result = compiler.entry('gd_core_items/Leaf.gd', '_readyInit')
        compiler.finalize_scalars('gd_core_items/Leaf.gd')
        return result

    def cpp(self, compiler):
        return '\n'.join(T.CppEmitter(compiler.contract).method(ir) for ir in compiler.order)

    def test_timer_field_is_independent_identity_and_initial_null(self):
        c = self.compiler('var timer\nfunc _readyInit():\n\ttimer = newItemTimer("Buff", "ended")\n'
                          'func ended():\n\tpass\n')
        self.ready(c)
        plan = c.scalar_plans['gd_core_items/Leaf.gd']
        field = plan.fields['gd_core_items/Leaf.gd::timer']
        self.assertEqual((field.type, field.initial_kind, field.initial_value.data),
                         ('timer', 'Null', 'rule_timers::no_timer'))
        text = plan.declarations_cpp()
        self.assertIn('rule_timers::TimerId timer;', text)
        self.assertNotIn('F64 timer;', text)
        self.assertNotIn('timer', T.NUMERIC)
        self.assertIn('rule_timers::no_timer', plan.initialization_cpp('gd_core_items/Leaf.gd'))
        self.assertEqual(plan.allocate_actual([0, 0])['actual_counts'], {'gd_core_items/Leaf.gd': 2})

    def test_annotated_timer_starts_null_but_numeric_initializer_cannot_coerce(self):
        p = self.program('var timer: CoreTimer\n')
        plan = S.plan_layout(p, {0: 'gd_core_items/Leaf.gd'}, ['gd_core_items/Leaf.gd::timer'], contract=self.contract())
        self.assertEqual(plan.fields['gd_core_items/Leaf.gd::timer'].initial_kind, 'Null')
        p = self.program('var timer: CoreTimer = 0\n')
        with self.assertRaisesRegex(T.Unsupported, 'identity initializer'):
            S.plan_layout(p, {0: 'gd_core_items/Leaf.gd'}, ['gd_core_items/Leaf.gd::timer'], contract=self.contract())

    def test_constructor_alias_of_earlier_null_timer_retains_null_identity(self):
        c = self.compiler('var timer: CoreTimer\nvar alias = timer\nfunc _readyInit():\n'
                          '\talias.stop()\n\ttimer = newItemTimer("A", "ended")\nfunc ended():\n\tpass\n')
        self.ready(c)
        plan = c.scalar_plans['gd_core_items/Leaf.gd']
        self.assertEqual(plan.fields['gd_core_items/Leaf.gd::alias'].type, 'timer')
        self.assertEqual(plan.fields['gd_core_items/Leaf.gd::alias'].initial_kind, 'Null')
        cpp = plan.initialization_cpp('gd_core_items/Leaf.gd')
        self.assertIn('.alias = ', cpp)
        self.assertNotIn('rule_get_timer', cpp)

    def test_optional_multi_coercion_is_source_bool_and_empty_method_has_no_callback(self):
        c = self.compiler('func _readyInit():\n'
            '\tvar first = newItemTimer("A", "ended")\n'
            '\tvar second = newItemTimer("B", "ended", 2)\n'
            '\tvar third = newItemTimer("C", "", null)\n'
            'func ended():\n\tpass\n')
        ir = self.ready(c)
        self.assertEqual([stmt['value'].children[0].type for stmt in ir['body']], ['bool', 'bool', 'bool'])
        self.assertEqual(ir['body'][0]['value'].children[0].data, False)
        self.assertEqual(ir['body'][1]['value'].children[0].op, 'cast')
        self.assertEqual(len(c.callback_order), 1)
        self.assertIn('MethodId{65535}', self.cpp(c))

    def test_default_start_and_explicit_null_are_distinct_no_forwarded_selector(self):
        c = self.compiler('var timer\nfunc _readyInit():\n'
            '\ttimer = newItemTimer("A", "ended", true)\n'
            '\ttimer.start()\n\ttimer.start(null)\n\ttimer.start(-1.0)\n'
            '\ttimer.start(2)\n\ttimer.start(false)\nfunc ended():\n\tpass\n')
        ir = self.ready(c)
        self.assertEqual(ir['body'][2]['value'].children[1].op, 'null_selector')
        cpp = self.cpp(c)
        self.assertEqual(cpp.count('h.rule_timer_start_null('), 1)
        self.assertEqual(cpp.count('h.rule_timer_start('), 4)
        self.assertNotIn('nullptr', cpp)

    def test_argument_replacing_timer_field_runs_before_receiver_capture(self):
        c = self.compiler('var timer\nfunc _readyInit():\n'
            '\ttimer = newItemTimer("A", "ended")\n\ttimer.start(replace_timer())\n'
            'func replace_timer() -> float:\n\ttimer = newItemTimer("A", "ended")\n\treturn 0.25\n'
            'func ended():\n\tpass\n')
        ir = self.ready(c)
        replacement = next(row for row in c.order if row['name'] == 'replace_timer')['cpp_name']
        cpp = T.CppEmitter(c.contract).method(ir)
        self.assertTrue(ir['body'][1]['value'].data['args_before_receiver'])
        self.assertLess(cpp.index(replacement + '(h, self)'), cpp.rindex('.timer;'))

    def test_effectful_receiver_is_evaluated_once_after_argument_array(self):
        contract = self.contract()
        contract['calls']['builtin::receiver'] = {'args': [], 'result': 'timer', 'cpp': 'h.receiver()'}
        contract['calls']['builtin::duration'] = {'args': [], 'result': 'f64', 'cpp': 'h.duration()'}
        c = self.compiler('func _readyInit():\n\treceiver().start(duration())\n', contract)
        ir = self.ready(c)
        cpp = T.CppEmitter(c.contract).method(ir)
        self.assertEqual(cpp.count('h.receiver()'), 1)
        self.assertEqual(cpp.count('h.duration()'), 1)
        self.assertLess(cpp.index('h.duration()'), cpp.index('h.receiver()'))

    def test_replaced_field_and_old_alias_remain_distinct_ids_not_live_name_getters(self):
        c = self.compiler('var current\nvar old\nfunc _readyInit():\n'
            '\tcurrent = newItemTimer("A", "ended")\n\told = current\n'
            '\tcurrent = newItemTimer("A", "ended")\n'
            'func onPrepare():\n\told.stop()\n\tcurrent.start()\n'
            'func ended():\n\tpass\n')
        self.ready(c)
        c.entry('gd_core_items/Leaf.gd', 'onPrepare')
        cpp = self.cpp(c)
        self.assertEqual(cpp.count('h.rule_new_item_timer('), 2)
        self.assertNotIn('h.rule_get_timer(', cpp)
        self.assertEqual(c.timer_names, {'A': 0})
        self.assertEqual(len(c.callback_order), 1)
        self.assertIn('.old = ', cpp)

    def test_get_timer_missing_is_nullable_id_and_same_literal_uses_same_name_key(self):
        c = self.compiler('func _readyInit():\n'
            '\tvar t = newItemTimer("A", "ended")\n\tvar found = getTimer("A")\n'
            '\tvar missing = getTimer("Missing")\n'
            '\tif missing == null:\n\t\tt.stop()\n'
            'func ended():\n\tpass\n')
        self.ready(c)
        cpp = self.cpp(c)
        self.assertEqual(c.timer_names, {'A': 0, 'Missing': 1})
        self.assertIn('h.rule_get_timer(self, rule_timers::NameKey{0})', cpp)
        self.assertIn('h.rule_get_timer(self, rule_timers::NameKey{1})', cpp)
        self.assertIn('rule_timers::no_timer', cpp)

    def test_ready_start_is_deferred_so_callback_cache_can_be_assigned_later(self):
        c = self.compiler('var timer\nvar cache\nfunc _readyInit():\n'
            '\ttimer = newItemTimer("A", "ended")\n\ttimer.start(0.1)\n\tcache = getP1()\n'
            'func ended():\n\tvar observed = cache\n')
        self.ready(c)
        self.assertEqual(c.callback_order[0]['payload'], [])
        ir = next(row for row in c.order if row['name'] == '_readyInit')
        self.assertIn('timer_registers_callback', ir['body'][0]['value'].data['binding'])
        self.assertNotIn('registers_callback', ir['body'][0]['value'].data['binding'])
        self.assertNotIn('args.event', C.callback_dispatch_header(c.callback_order))

    def test_explicit_timer_tick_cannot_bypass_timer_phase_from_ready(self):
        c = self.compiler('var timer\nfunc _readyInit():\n'
            '\ttimer = newItemTimer("A", "ended")\n\ttimer.tick(10.0)\nfunc ended():\n\tpass\n')
        with self.assertRaisesRegex(T.Unsupported, 'timer::tick'):
            self.ready(c)

    def test_unknown_dynamic_names_methods_and_non_source_aliases_fail_closed(self):
        for call in ['newItemTimer(name, "ended")', 'newItemTimer("A", method)',
                     'newItemTimer("A", "missing")', 'newTimer("A", "ended")', 'newMultiTimer("A", "ended")',
                     'getTimer(name)']:
            c = self.compiler('func _readyInit():\n\tvar timer = ' + call + '\nfunc ended():\n\tpass\n')
            with self.subTest(call=call), self.assertRaises(T.Unsupported):
                self.ready(c)

    def test_constructor_cannot_attach_timer_before_setup_context(self):
        c = self.compiler('var timer: CoreTimer = newItemTimer("A", "ended")\n'
            'func _readyInit():\n\ttimer.stop()\nfunc ended():\n\tpass\n')
        with self.assertRaises(T.Unsupported):
            self.ready(c)

    def test_timer_numeric_assignment_compound_and_null_are_not_conflated(self):
        for tail in ['\ttimer = 0\n', '\ttimer += 1\n']:
            c = self.compiler('var timer\nfunc _readyInit():\n\ttimer = newItemTimer("A", "ended")\n' + tail +
                              'func ended():\n\tpass\n')
            with self.subTest(tail=tail), self.assertRaises(T.Unsupported):
                self.ready(c)
        c = self.compiler('var timer\nfunc _readyInit():\n\ttimer = newItemTimer("A", "ended")\n'
                          '\ttimer = null\n\ttimer.stop()\nfunc ended():\n\tpass\n')
        self.ready(c)
        self.assertIn('rule_timers::no_timer', self.cpp(c))

    def test_real_contract_timer_calls_are_source_bound_and_null_getter_is_not_zero(self):
        contract = json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        self.assertEqual(set(contract['timer_factories']), {'gd_core/CoreItem.gd::newItemTimer', 'gd_core/CoreItem.gd::getTimer'})
        self.assertIn('gd_core/CoreItem.gd::newItemTimer', contract['source_bindings'])
        self.assertIn('explicit unsupported', contract['calls']['timer::get_time_left']['null_receiver'])
        # This tiny synthetic AST is not the frozen 663-source universe. The
        # real contract/source hashes are validated by the full-program build;
        # this component case checks its lowering schema without faking them.
        contract = copy.deepcopy(contract)
        contract.pop('source_bindings')
        for key in contract.pop('attribute_source_bindings', {}):
            contract.get('attributes', {}).pop(key, None)
        c = self.compiler('var timer\nfunc _readyInit():\n\ttimer = newItemTimer("A", "ended")\n'
                          '\ttimer.start(null)\nfunc ended():\n\tpass\n', contract)
        self.ready(c)
        self.assertIn('h.rule_timer_start_null(', self.cpp(c))


if __name__ == '__main__':
    unittest.main()
