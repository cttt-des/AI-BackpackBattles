"""Readonly literal paths for the charge fragment;no Native/full-kind scan."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C


def cell_literal_contract():
    """Explicit fragment for ROOT;does not merge/enable the main contract."""
    recipe = json.loads((F.RECIPE / 'recipe.json').read_bytes())
    paths = ['native_sim_cpp/versions/1.1.10/gd_rt.cpp', 'native_sim_cpp/versions/1.1.10/gd_rt.hpp']
    return {'readonly_cell_literals': {'enabled': True,
        'coordinates': 'finite_exact_numeric_literals', 'storage': 'const_readonly_value_only',
        'table_index': 'i64_source_array_get_idx', 'iteration': 'literal_table_size_int_range'},
        'views': {'cell_view': {'cpp': 'static_v1::CellView'},
                  'cell_table': {'cpp': 'static_v1::CellTableView'}},
        'readonly_cell_literal_source': {'reference_dll_sha256': recipe['target_dll_sha256'],
            'parser_effective_sha256': recipe['generator']['after_sha256'],
            'scope': 'const_vector2_literal_paths_and_table_size_int_iteration',
            'source': ['gd_to_cpp.py:1309-1312 Vector2 builtin constructor/as_float',
                       'gd_rt.cpp:806-810 Int iteration', 'gd_rt.cpp:963-967 Array negative/OOB',
                       'gd_rt.cpp:1606-1607 key.as_int'],
            'frozen_cpp': [{'path': path, 'sha256': F.sha((F.ROOT / path).read_bytes())} for path in paths]}}


class CellLiteralTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser, cls.sources, cls.identities = F.load_inputs()

    def program(self, text):
        return F.Program(self.parser, {'gd_core_items/Leaf.gd': 'extends Reference\n' + text}, {})

    def contract(self):
        result = cell_literal_contract()
        result['views']['charge'] = {'cpp': 'static_v1::ChargeRef'}
        result['attributes'] = {
            'charge::curChargedItem': {'type': 'item', 'readonly': True, 'cpp': 'h.rule_charge_current({recv})',
                                      'ready_effect': 'readonly_no_dispatch'},
            'charge::lastChargedItem': {'type': 'item', 'readonly': True, 'cpp': 'h.rule_charge_last({recv})',
                                       'ready_effect': 'readonly_no_dispatch'}}
        result['calls'] = {'builtin::send': {'args': ['cell_view'], 'result': 'void', 'cpp': 'h.send({arg0})'}}
        return result

    def lower(self, text, args=None, contract=None):
        compiler = C.Compiler(self.program(text), contract or self.contract())
        ir = compiler.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'run', args or [])
        return ir, T.CppEmitter(compiler.contract).method(ir)

    def test_flat_constant_exact_negative_and_signed_zero_coordinates(self):
        ir, cpp = self.lower('const path = [Vector2(-1,-0),Vector2(-0.0,+2.5)]\nfunc run():\n\tsend(path)\n')
        value = ir['body'][0]['value'].children[0]
        self.assertEqual((value.type, value.op), ('cell_view', 'cell_literal'))
        self.assertEqual(value.data[0], (-1.0, 0.0))
        self.assertEqual(repr(value.data[1][0]), '-0.0')
        self.assertIn('static constexpr static_v1::CellF64', cpp)
        self.assertIn('F64{-0.0}', cpp)
        self.assertNotIn('rule_array_', cpp)

    def test_table_size_loop_captures_bound_and_uses_checked_i64_index(self):
        ir, cpp = self.lower('const paths = [[Vector2(0,0),Vector2(-1,0)],[Vector2(0,0),Vector2(0,1)]]\n'
            'func run():\n\tfor i in paths.size():\n\t\tsend(paths[i])\n')
        loop = ir['body'][0]
        self.assertEqual((loop['op'], loop['sequence'].op, loop['view']['element']),
                         ('for_view', 'cell_literal_table', 'i64'))
        self.assertEqual(cpp.count('h.rule_cell_table_size('), 1)
        self.assertIn('static_cast<I64>', cpp)
        self.assertIn('h.rule_cell_table_index(', cpp)
        self.assertIn('static constexpr static_v1::CellView', cpp)
        self.assertNotIn('arrays::', cpp)

    def test_negative_table_index_retains_source_i64(self):
        ir, cpp = self.lower('const paths=[[Vector2(0,0)],[Vector2(1,0)]]\nfunc run():\n\tsend(paths[-1])\n')
        index = ir['body'][0]['value'].children[0]
        self.assertEqual(index.children[1].type, 'i64')
        self.assertEqual(index.data['operand_order_proof'], 'constant_table')
        self.assertIn('numeric::neg(', cpp)
        self.assertIn('h.rule_cell_table_index(', cpp) # Negative wrapping/OOB are Host semantics.

    def test_charge_attributes_reuse_typed_readonly_host_contract(self):
        for name, helper in [('curChargedItem', 'rule_charge_current'), ('lastChargedItem', 'rule_charge_last')]:
            with self.subTest(name=name):
                ir, cpp = self.lower('func run(charge):\n\treturn charge.' + name + '\n', ['charge'])
                self.assertEqual(ir['result'], 'item')
                self.assertIn('static_v1::ChargeRef', cpp)
                self.assertIn('h.' + helper, cpp)
        with self.assertRaises(T.Unsupported):
            self.lower('func run(charge):\n\tcharge.curChargedItem=self\n', ['charge'])

    def test_dynamic_computed_heterogeneous_and_mutable_paths_reject(self):
        for declaration in ['const path=[Vector2(1+1,0)]', 'const path=[Vector2(true,0)]',
                            'const path=[Vector2(9007199254740993,0)]',
                            'const path=[Vector2(1e309,0)]', 'const path=[Vector2(0,0),[Vector2(1,0)]]',
                            'const path=[[[Vector2(0,0)]]]', 'const path=[]',
                            'var path=[Vector2(0,0)]']:
            with self.subTest(declaration=declaration), self.assertRaises(T.Unsupported):
                self.lower(declaration + '\nfunc run():\n\tsend(path)\n')
        with self.assertRaises(T.Unsupported):
            self.lower('func run():\n\tsend([Vector2(0,0)])\n')
        with self.assertRaises(T.Unsupported):
            self.lower('const path=[Vector2(0,0)]\nfunc run():\n\tpath.append(Vector2(1,0))\n')

    def test_non_i64_key_and_generic_int_iteration_stay_blocked(self):
        for key in ('true', '1.0', 'null'):
            with self.subTest(key=key), self.assertRaises(T.Unsupported):
                self.lower('const paths=[[Vector2(0,0)]]\nfunc run():\n\tsend(paths[' + key + '])\n')
        with self.assertRaises(T.Unsupported):
            self.lower('func run():\n\tfor i in 4:\n\t\tpass\n')
        with self.assertRaises(T.Unsupported):
            self.lower('const paths=[[Vector2(0,0)]]\nfunc run():\n\tvar n=paths.size()\n\tfor i in n:\n\t\tpass\n')

    def test_optin_and_frozen_source_proof_are_required(self):
        text = 'const path=[Vector2(0,0)]\nfunc run():\n\tsend(path)\n'
        for change in ('off', 'scope', 'cpp', 'proof'):
            contract = self.contract()
            if change == 'off': contract['readonly_cell_literals']['enabled'] = False
            if change == 'scope': contract['readonly_cell_literals']['table_index'] = 'unchecked'
            if change == 'cpp': contract['views']['cell_table']['cpp'] = 'GeneralArray'
            if change == 'proof': contract['readonly_cell_literal_source']['frozen_cpp'][0]['sha256'] = '0' * 64
            with self.subTest(change=change), self.assertRaises(T.Unsupported): self.lower(text, contract=contract)

    def test_actual_charge_senders_close_only_method_probes(self):
        p = F.Program(self.parser, self.sources, self.identities)
        c = json.loads((Path(__file__).resolve().parent / 'host_contract.json').read_text(encoding='utf8'))
        charge = json.loads((Path(__file__).resolve().parent / 'charge_atoms_contract.json').read_text(encoding='utf8'))
        for fragment in (charge, cell_literal_contract()):
            for key in ('calls', 'views', 'attributes', 'entry_points', 'source_bindings', 'attribute_source_bindings'):
                c.setdefault(key, {}).update(copy.deepcopy(fragment.get(key, {})))
            for key in ('readonly_cell_literals', 'readonly_cell_literal_source'):
                if key in fragment: c[key] = fragment[key]
        compiler = C.Compiler(p, c)
        for leaf, name, args in [('Battery', 'emitCharge', []), ('ManaCrystal', 'emitCharge', []),
                                 ('ManaCrystal', 'onChargeEnteredCell', ['charge', 'i64'])]:
            owner = 'gd_core_items/Exclusive/' + leaf + '.gd'
            with self.subTest(method=leaf + '.' + name):
                ir = compiler.compile(owner, owner, name, args)
                cpp = T.CppEmitter(compiler.contract).method(ir)
                self.assertEqual(ir['result'], 'void')
                self.assertIn('rule_send_charge' if name == 'emitCharge' else 'rule_charge_current', cpp)


if __name__ == '__main__': unittest.main()
