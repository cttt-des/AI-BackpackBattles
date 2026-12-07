"""Narrow Int-or-Null pick consumers;Native execution belongs to ROOT."""
import copy
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
from test_typed_array_lowering import typed_array_contract


def choice_contract():
    fragment = json.loads((Path(__file__).resolve().parent / 'array_choice_atoms_contract.json').read_bytes())
    result = typed_array_contract()
    result['nullable_i64_choice'] = copy.deepcopy(fragment['nullable_i64_choice'])
    result['calls']['builtin::choose'] = {'args': [], 'result': 'i64_choice', 'cpp': 'h.choose()', 'emits_signals': []}
    return result


class I64ChoiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser, _, _ = F.load_inputs()

    def compile(self, text, args=(), contract=None):
        program = F.Program(self.parser, {'gd_core_items/Leaf.gd': 'extends Reference\n' + text}, {})
        compiler = C.Compiler(program, choice_contract() if contract is None else contract)
        ir = compiler.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'run', list(args))
        return ir, T.CppEmitter(compiler.contract).method(ir)

    def test_exact_i64_equality_both_orders_and_not_equal(self):
        for expr in ['choose()==0', '0==choose()', 'choose()!=9223372036854775807',
                     '9007199254740993!=choose()']:
            ir, cpp = self.compile('func run():\n\treturn ' + expr + '\n')
            self.assertEqual(ir['result'], 'bool')
            self.assertIn('I64Choice', cpp)
            self.assertIn('i64_choice::equal(', cpp)
            self.assertNotIn('numeric::eq(', cpp)
            self.assertNotIn('as_float', cpp)

    def test_choice_is_local_value_and_erase_preserves_integer_overload(self):
        ir, cpp = self.compile('func run(values):\n\tvar pick=choose()\n\tvalues.erase(pick)\n\tvalues.erase(0)\n', ['i64_array'])
        self.assertEqual(ir['result'], 'void')
        self.assertIn('I64Choice v_pick', cpp)
        self.assertEqual(cpp.count('h.rule_int_array_erase_choice('), 1)
        self.assertEqual(cpp.count('h.rule_array_erase('), 1)

    def test_choice_erase_rejects_foreign_signature(self):
        contract = choice_contract()
        contract['calls']['i64_array::erase'] = {'args': ['i64_choice'], 'result': 'void', 'cpp': 'h.fake({recv},{arg0})'}
        with self.assertRaises(T.Unsupported):
            self.compile('func run(values):\n\tvalues.erase(choose())\n', ['i64_array'], contract)

    def test_no_numeric_bool_ordering_null_or_general_union_consumers(self):
        for expr in ['choose()+1', 'int(choose())', 'float(choose())', 'bool(choose())',
                     'choose()==1.0', 'choose()==true', 'choose()<1', 'choose()==null',
                     'choose()==choose()']:
            with self.subTest(expr=expr), self.assertRaises(T.Unsupported):
                self.compile('func run():\n\treturn ' + expr + '\n')
        self.assertNotIn('i64_choice', T.NUMERIC)
        self.assertNotIn('i64_choice', T.IDENTITIES)

    def test_choice_field_storage_stays_unsupported(self):
        with self.assertRaises(T.Unsupported):
            self.compile('var saved\nfunc run():\n\tsaved=choose()\n')

    def test_feature_and_header_dll_source_proofs_fail_closed(self):
        for change in ['disabled', 'scope', 'header', 'dll', 'source']:
            contract = choice_contract()
            policy = contract['nullable_i64_choice']
            if change == 'disabled': policy['enabled'] = False
            elif change == 'scope': policy['scope'] = 'general_numbers'
            elif change == 'header': policy['header']['sha256'] = '0' * 64
            elif change == 'dll': policy['reference_dll_sha256'] = '0' * 64
            else: policy['frozen_cpp'][0]['sha256'] = '0' * 64
            with self.subTest(change=change), self.assertRaises(T.Unsupported):
                self.compile('func run():\n\treturn choose()==0\n', contract=contract)


if __name__ == '__main__':
    unittest.main()
