"""Source-bound Descriptor inventory query signatures/phases;pure Python only.

The C++ iteration/owner semantics still require Root-managed component/native
verification. These tests do not simulate a battle or claim runtime equality.
"""
import copy
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C

HERE = Path(__file__).resolve().parent


def merge_inventory(contract, fragment):
    result = copy.deepcopy(contract)
    for key in ('views', 'attributes', 'attribute_source_bindings', 'calls', 'source_bindings'):
        result.setdefault(key, {}).update(copy.deepcopy(fragment[key]))
    return result


class DescriptorInventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source_program = F.load_program()
        cls.fragment = json.loads((HERE / 'descriptor_inventory_atoms_contract.json').read_bytes())
        cls.contract = merge_inventory(json.loads((HERE / 'host_contract.json').read_bytes()), cls.fragment)

    def program(self, text):
        sources = dict(self.source_program.sources)
        leaf = 'gd_core_items/DescriptorInventoryProbe.gd'
        sources[leaf] = 'extends Item\n' + text
        return F.Program(self.source_program.parser, sources, {}), leaf

    def synthetic_contract(self):
        # The extra unregistered probe class is not part of the frozen Source
        # inventory. It tests only query signatures;it must not borrow or relax
        # the unrelated production empty-environment If identity certificate.
        result = copy.deepcopy(self.contract)
        result.pop('source_empty_environment_ifs', None)
        return result

    def test_exact_source_bindings_and_nonmutable_singleton_type(self):
        compiler = C.Compiler(self.source_program, self.contract)
        self.assertEqual(compiler.contract['views']['item_book']['cpp'], 'static_v1::ItemBookRef')
        self.assertTrue(compiler.contract['attributes']['context::item_book']['readonly'])
        self.assertEqual(compiler.contract['attributes']['context::item_book']['phase'], 'after_setup')
        self.assertNotIn('item_book', T.IDENTITIES)
        self.assertFalse(any(key.startswith('item::') for key in self.fragment['calls']))

    def test_all_five_book_operations_emit_typed_queries(self):
        program, leaf = self.program('func run(context,descr):\n'
            '\tvar book=context.item_book\n'
            '\tvar own=book.getItemsInInventoryOfType(descr)\n'
            '\tvar opposite=book.getItemsInInventoryOfType_opponent(descr)\n'
            '\tvar count=book.countItemsInInventoryOfType(descr)\n'
            '\tvar countOpp=book.countItemsInInventoryOfType_opponent(descr)\n'
            '\tvar placed=book.countPlacedItemsInInventoryOfType(descr)\n'
            '\treturn count+countOpp+placed\n')
        compiler = C.Compiler(program, self.synthetic_contract())
        ir = compiler.compile(leaf, leaf, 'run', ['context', 'descriptor'], 'i64')
        cpp = T.CppEmitter(compiler.contract).method(ir)
        for name in ('rule_context_item_book', 'rule_book_descriptor_items', 'rule_book_descriptor_count', 'rule_book_placed_descriptor_count'):
            self.assertIn(name, cpp)
        self.assertIn('static_v1::ItemBookRef', cpp)
        self.assertNotIn('GdVal', cpp)

    def test_core_helpers_keep_actual_is_owned_by_opponent_entry(self):
        compiler = C.Compiler(self.source_program, self.contract)
        for leaf in ('gd_core_items/Goobert.gd', 'gd_core_items/Gems/Sapphire.gd'):
            for name, result in [('getAllInInventoryOfType', 'item_array'), ('countAllInInventoryOfType', 'i64'), ('countAllPlacedOfType', 'i64')]:
                owner, _ = self.source_program.method(leaf, name)
                with self.subTest(leaf=leaf, name=name):
                    ir = compiler.compile(leaf, owner, name, ['descriptor'], result)
                    self.assertEqual(ir['result'], result)
                    self.assertIn('isOwnedByOpponent', compiler.required_entries[leaf])

    def test_early_phase_and_nondescriptor_values_remain_rejected(self):
        program, leaf = self.program('func run(context,descr):\n\treturn context.item_book.countItemsInInventoryOfType(descr)\n')
        lowerer = C.SessionLowerer(C.Compiler(program, self.synthetic_contract()), leaf, leaf)
        lowerer.phase = 'init_fields'
        lowerer.locals.update({'context': 'context', 'descr': 'descriptor'})
        fn = program.method(leaf, 'run')[1]
        with self.assertRaises(T.Unsupported): lowerer.statements(fn.body, '$.body')
        for typ in ('i64', 'f64', 'bool'):
            with self.subTest(typ=typ), self.assertRaises(T.Unsupported):
                C.Compiler(program, self.synthetic_contract()).compile(leaf, leaf, 'run', ['context', typ], 'i64')

    def test_book_ref_does_not_open_reflection_or_null_numeric_defaults(self):
        for call in ('book.getDescriptor(name)', 'book.set(name,descr)', 'book.clear()'):
            program, leaf = self.program('func run(book,name,descr):\n\t' + call + '\n')
            with self.subTest(call=call), self.assertRaises(T.Unsupported):
                C.Compiler(program, self.synthetic_contract()).compile(leaf, leaf, 'run', ['item_book', 'i64', 'descriptor'])
        program, leaf = self.program('func run(book):\n\treturn book.countItemsInInventoryOfType(null)\n')
        compiler = C.Compiler(program, self.synthetic_contract())
        ir = compiler.compile(leaf, leaf, 'run', ['item_book'], 'i64')
        cpp = T.CppEmitter(compiler.contract).method(ir)
        self.assertIn('no_descriptor', cpp)

    def test_actual_chess_master_complete_entries_and_ready(self):
        contract = copy.deepcopy(self.contract); contract['target_item_ids'] = [88]
        report, header, *_ = C.build(self.source_program, contract)
        self.assertEqual(report['body_closed_item_ids'], [88], report['items'][0].get('blocked'))
        self.assertTrue(report['items'][0]['entries']['_readyInit'])
        self.assertIn('rule_item_all_descriptor_items', header)
        self.assertFalse(report['host_effects_closed'])


if __name__ == '__main__':
    unittest.main()
