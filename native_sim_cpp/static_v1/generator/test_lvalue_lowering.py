"""Source-bound scalar property writes; pure Python, never native execution."""
import copy
import json
from pathlib import Path
import sys
import types
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C


class LValueLoweringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser, _, _ = F.load_inputs()

    def program(self, body):
        return F.Program(self.parser, {
            'gd_core/CoreItem.gd': 'extends Reference\nvar ctx\n',
            'gd_core/CoreDamageResult.gd': 'extends Reference\nvar damage: int\n',
            'gd_core_items/Leaf.gd': 'extends CoreItem\n' + body}, {})

    def contract(self, program):
        source = 'gd_core/CoreDamageResult.gd'
        decl = program.classes[source].decl.vars[0]
        fields = {f'gd_core_items/Leaf.gd::{name}': {'type': 'damage_result', 'storage': 'base',
            'field_id': name, 'cpp': 'h.' + name} for name in ('current','other')}
        return {'fields': fields, 'param_pos': 'h.template param_index<{index}>({self})',
            'attributes': {'damage_result::damage': {'type': 'i64', 'readonly': False,
                'cpp': 'h.rule_damage_result_damage({recv})', 'ready_effect': 'readonly_no_dispatch',
                'write': {'cpp': 'h.rule_set_damage_value({recv}, {value})', 'coerce': 'i64', 'emits_signals': []}}},
            'attribute_source_bindings': {'damage_result::damage': {'source': source, 'field': 'damage',
                'effective_source_sha256': F.sha(program.sources[source].encode('utf8')),
                'field_ast_sha256': F.sha(json.dumps(F.serialize(decl),sort_keys=True,separators=(',',':'),allow_nan=False).encode()),
                'frozen_cpp': []}}}

    def compile(self, body, *, contract_update=None):
        p = self.program(body)
        contract = self.contract(p)
        if contract_update:
            contract_update(contract)
        compiler = C.Compiler(p, contract)
        ir = compiler.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'write', ['damage_result'], 'void')
        return compiler, ir, T.CppEmitter(contract).method(ir)

    def test_simple_assignment_does_not_convert_rhs_before_the_setter(self):
        _, ir, cpp = self.compile('func write(d: CoreDamageResult):\n\td.damage = 3.75\n')
        self.assertEqual(ir['body'][1]['op'], 'property_assign')
        self.assertEqual(ir['body'][1]['value'].type, 'f64')
        self.assertIn('h.rule_set_damage_value(', cpp)
        self.assertNotIn('numeric::as_int', cpp)  # source setter owns this conversion
        self.assertNotIn('rule_damage_result_damage(', cpp)  # no old-value read for '='

    def test_mixed_compound_keeps_float_operation_then_i64_setter_coercion(self):
        _, ir, cpp = self.compile('func write(d: CoreDamageResult):\n\td.damage *= 0.5\n')
        stmt = ir['body'][1]
        self.assertEqual((stmt['type'], stmt['value'].type, stmt['operator']), ('i64','f64','*'))
        self.assertIn('const I64', cpp)
        self.assertIn('const F64', cpp)
        self.assertLess(cpp.index('rule_damage_result_damage'), cpp.index('numeric::mul'))
        self.assertLess(cpp.index('numeric::mul'), cpp.index('rule_set_damage_value'))
        self.assertNotIn('auto&', cpp)

    def test_int_division_remains_int_before_setter(self):
        _, _, cpp = self.compile('func write(d: CoreDamageResult):\n\td.damage /= 2\n')
        self.assertIn('numeric::div', cpp)
        self.assertNotIn('const F64', cpp)

    def test_rhs_unknown_effect_allowed_for_stable_local_simple_write(self):
        def update(c):
            c['calls'] = {'builtin::grow_pool': {'args': [], 'result': 'f64', 'cpp': 'h.grow_pool()'}}
        _, _, cpp = self.compile('func write(d: CoreDamageResult):\n\td.damage = grow_pool()\n', contract_update=update)
        self.assertLess(cpp.index('h.grow_pool()'), cpp.index('h.rule_set_damage_value('))
        self.assertNotIn('auto&', cpp)  # nested append cannot invalidate a held member reference

    def test_compound_unknown_or_same_property_rhs_mutation_is_rejected(self):
        def update(c):
            c['calls'] = {'builtin::unknown_effect': {'args': [], 'result': 'i64', 'cpp': 'h.unknown_effect()'}}
        with self.assertRaisesRegex(T.Unsupported, 'old value may be changed'):
            self.compile('func write(d: CoreDamageResult):\n\td.damage += unknown_effect()\n', contract_update=update)
        with self.assertRaisesRegex(T.Unsupported, 'old value may be changed'):
            self.compile('func mutate(d: CoreDamageResult) -> int:\n\td.damage = 1\n\treturn 2\n'
                         'func write(d: CoreDamageResult):\n\td.damage += mutate(d)\n')

    def test_ident_field_rebind_is_rejected_but_source_explicit_temp_preserves_original(self):
        prefix = 'var current: CoreDamageResult\nvar other: CoreDamageResult\n'
        helper = 'func replace() -> float:\n\tcurrent = other\n\treturn 4.5\n'
        with self.assertRaisesRegex(T.Unsupported, 'receiver field may be rebound'):
            self.compile(prefix + helper + 'func write(d: CoreDamageResult):\n\tcurrent.damage = replace()\n')
        compiler, ir, cpp = self.compile(prefix + helper + 'func write(d: CoreDamageResult):\n\tself.current.damage = replace()\n')
        replacement = next(row['cpp_name'] for row in compiler.order if row['name'] == 'replace')
        self.assertEqual(ir['body'][1]['receiver_capture'], 'source_explicit_temp')
        self.assertLess(cpp.index('= h.current;'), cpp.index(replacement + '(h, self)'))
        self.assertEqual(cpp.count('= h.current;'), 1)
        self.assertNotIn('auto&', cpp)

    def test_nonident_receiver_call_is_evaluated_once_before_nested_rhs(self):
        prefix = 'var current: CoreDamageResult\nvar other: CoreDamageResult\n'
        helper = 'func selected() -> CoreDamageResult:\n\treturn current\n'
        rhs = 'func replace() -> float:\n\tcurrent = other\n\treturn 4.5\n'
        compiler, _, cpp = self.compile(prefix + helper + rhs + 'func write(d: CoreDamageResult):\n\tselected().damage = replace()\n')
        selected = next(row['cpp_name'] for row in compiler.order if row['name'] == 'selected')
        replace = next(row['cpp_name'] for row in compiler.order if row['name'] == 'replace')
        self.assertEqual(cpp.count(selected + '(h, self)'), 1)
        self.assertLess(cpp.index(selected + '(h, self)'), cpp.index(replace + '(h, self)'))

    def test_receiver_constructor_arguments_finish_before_capture_and_rhs(self):
        prefix = 'var current: CoreDamageResult\nvar other: CoreDamageResult\n'
        functions = ('func argument() -> float:\n\tcurrent = other\n\treturn 0.5\n'
            'func selected(value: float) -> CoreDamageResult:\n\treturn current\n'
            'func rhs() -> float:\n\tcurrent = other\n\treturn 1.25\n')
        compiler, _, cpp = self.compile(prefix + functions +
            'func write(d: CoreDamageResult):\n\tselected(argument()).damage = rhs()\n')
        names = {row['name']: row['cpp_name'] for row in compiler.order}
        positions = [cpp.index(names[name] + '(h, self') for name in ('argument','selected','rhs')]
        self.assertEqual(positions, sorted(positions))
        self.assertLess(positions[-1], cpp.index('rule_set_damage_value'))

    def test_commuting_helper_writes_unrelated_field_without_rebinding_receiver(self):
        prefix = 'var current: CoreDamageResult\nvar other: CoreDamageResult\n'
        helper = 'func harmless() -> float:\n\tother = current\n\treturn 0.5\n'
        _, _, cpp = self.compile(prefix + helper + 'func write(d: CoreDamageResult):\n\tcurrent.damage *= harmless()\n')
        self.assertIn('numeric::mul', cpp)

    def test_frozen_emitter_witness_has_ident_no_temp_and_complex_explicit_temp(self):
        p = self.program('var current: CoreDamageResult\n'
            'func write(d: CoreDamageResult):\n\tcurrent.damage = replace()\n\tself.current.damage = replace()\n')
        module = p.parser
        emitter = module.CppEmitter([], {}, module.SymCollector({}))
        ci = types.SimpleNamespace(all_var_names={'current'},var_types={'current':None},all_static_funcs=set(),
            own_enums={},all_enum_names=set(),all_const_names=set(),own_inners={},outer=None,base=None,
            own_vars={},cpp_name='Synthetic',rel='synthetic')
        fn = p.method('gd_core_items/Leaf.gd','write')[1]
        rows = []
        for stmt in fn.body:
            emitter.emit_assign(stmt.target,stmt.op,stmt.val,ci,{'d':'CoreDamageResult'},False,rows,'')
        self.assertTrue(rows[0].startswith('gd::set_prop(gd_ctx, this->f_current,'))
        self.assertTrue(rows[1].startswith('{ gd::GdVal _t'))
        self.assertIn('; gd::set_prop(gd_ctx, _t', rows[1])

    def test_source_field_binding_and_coercion_are_required_not_cpp_guesswork(self):
        p = self.program('func write(d: CoreDamageResult):\n\td.damage = 1\n')
        contract = self.contract(p)
        wrong = copy.deepcopy(contract); wrong['attribute_source_bindings'] = {}
        with self.assertRaisesRegex(T.Unsupported, 'authenticated source-field'):
            C.Compiler(p, wrong)
        wrong = copy.deepcopy(contract); wrong['attribute_source_bindings']['damage_result::damage']['field_ast_sha256'] = '0' * 64
        with self.assertRaisesRegex(T.Unsupported, 'source-field binding changed'):
            C.Compiler(p, wrong)
        wrong = copy.deepcopy(contract); wrong['attributes']['damage_result::damage']['write']['coerce'] = 'f64'
        with self.assertRaisesRegex(T.Unsupported, 'coercion differs'):
            C.Compiler(p, wrong)

    def test_readonly_and_unmodeled_property_or_nonscalar_rhs_stay_rejected(self):
        with self.assertRaises(T.Unsupported):
            self.compile('func write(d: CoreDamageResult):\n\td.event = 1\n')
        with self.assertRaises(T.Unsupported):
            self.compile('func write(d: CoreDamageResult):\n\td.damage = "oops"\n')
        with self.assertRaises(T.Unsupported):
            self.compile('func write(d: CoreDamageResult):\n\td.damage &= 1\n')


if __name__ == '__main__':
    unittest.main()
