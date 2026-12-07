"""Pure typed descriptor/Book tests; no native library, compiler or battle."""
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


class DescriptorLoweringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser, _, _ = F.load_inputs()

    def program(self, body):
        return F.Program(self.parser, {'gd_core/CoreItem.gd': 'extends Reference\nvar ctx\n',
            'gd_core_items/Leaf.gd': 'extends CoreItem\n' + body}, {})

    @staticmethod
    def contract():
        return {
            'fields': {'gd_core_items/Leaf.gd::descriptor': {
                'type': 'descriptor', 'storage': 'base', 'field_id': 'descriptor',
                'cpp': 'h.rule_item_descriptor(self)', 'phase': 'after_setup', 'readonly': True}},
            'attributes': {'item::descriptor': {'type': 'descriptor',
                'cpp': 'h.rule_item_descriptor({recv})', 'phase': 'after_setup',
                'readonly': True, 'ready_effect': 'readonly_no_dispatch'}},
            'literal_calls': {'ctx.item_book.getDescriptor': {'result': 'descriptor',
                'keys': {'Bagtacular': 31}, 'cpp': 'h.template rule_book_descriptor<{key}>()',
                'receiver_field': 'gd_core/CoreItem.gd::ctx',
                'phase': 'after_setup', 'ready_effect': 'readonly_no_dispatch'}},
            'param_keys': {'speed': 'speed'},
            'literal_methods': {'descriptor::getP': {'result': 'f64', 'key_domain': 'param_keys',
                'cpp': 'h.template rule_descriptor_param<ParamKey::{key}>({recv})',
                'phase': 'after_setup', 'ready_effect': 'readonly_no_dispatch'}},
            'identity_equal': {'descriptor': {'cpp': 'h.rule_descriptor_equal({arg0}, {arg1})',
                'ready_effect': 'readonly_no_dispatch'}},
        }

    def lower(self, body, method='calculate', contract=None):
        p = self.program(body)
        contract = self.contract() if contract is None else contract
        ir = T.Lowerer(p, 'gd_core_items/Leaf.gd', contract).lower(method)
        return ir, T.CppEmitter(contract).method(ir)

    def test_book_literal_and_named_parameter_keep_two_lookup_calls(self):
        ir, cpp = self.lower('func calculate() -> float:\n'
            '\tvar first = ctx.item_book.getDescriptor("Bagtacular")\n'
            '\treturn first.getP("speed") + ctx.item_book.getDescriptor("Bagtacular").getP("speed")\n')
        self.assertEqual(ir['body'][0]['value'].type, 'descriptor')
        self.assertEqual(cpp.count('h.template rule_book_descriptor<31>()'), 2)
        self.assertEqual(cpp.count('h.template rule_descriptor_param<ParamKey::speed>'), 2)
        self.assertIn('DescriptorRef v_first', cpp)
        self.assertNotIn('"Bagtacular"', cpp)
        self.assertNotIn('strcmp', cpp)
        self.assertNotIn('GdVal', cpp)

    def test_unregistered_aliases_have_distinct_cold_literal_identities(self):
        contract = self.contract()
        book = contract['literal_calls']['ctx.item_book.getDescriptor']
        book['keys'] = {'Arcane Intellect': 18, 'Arcane Vision': 18}
        book['literal_ids'] = {'Arcane Intellect': 100, 'Arcane Vision': 101}
        book['cpp'] = 'h.template rule_book_descriptor<{key}, {literal_id}>()'
        ir, cpp = self.lower('func calculate() -> bool:\n'
            '\treturn ctx.item_book.getDescriptor("Arcane Intellect") == '
            'ctx.item_book.getDescriptor("Arcane Vision")\n', contract=contract)
        calls = ir['body'][0]['value'].children
        self.assertEqual([call.data['literal_value'] for call in calls], [18, 18])
        self.assertEqual([call.data['literal_id'] for call in calls], [100, 101])
        self.assertIn('rule_book_descriptor<18, 100>()', cpp)
        self.assertIn('rule_book_descriptor<18, 101>()', cpp)
        # Same full kind, distinct placeholder identity: no runtime string key.
        self.assertNotIn('Arcane', cpp)
        book['literal_ids'].pop('Arcane Vision')
        with self.assertRaisesRegex(T.Unsupported, 'literal identity token'):
            self.lower('func calculate() -> CoreItemData:\n'
                '\treturn ctx.item_book.getDescriptor("Arcane Vision")\n', contract=contract)

    def test_item_attribute_and_descriptor_identity_use_explicit_domain(self):
        _, cpp = self.lower('var descriptor\nfunc calculate(other: CoreItem) -> bool:\n'
            '\treturn other.descriptor != descriptor\n')
        self.assertEqual(cpp.count('h.rule_item_descriptor('), 2)
        self.assertIn('h.rule_descriptor_equal(', cpp)
        self.assertNotIn('numeric::eq', cpp)
        self.assertLess(cpp.index('= v_other;'), cpp.index('h.rule_item_descriptor('))
        self.assertLess(cpp.index('h.rule_item_descriptor('), cpp.index('h.rule_item_descriptor(self)'))

    def test_identity_null_is_typed_sentinel_and_evaluated_in_source_order(self):
        for expr in ('descriptor == null', 'null != descriptor'):
            with self.subTest(expr=expr):
                _, cpp = self.lower('var descriptor\nfunc calculate() -> bool:\n\treturn ' + expr + '\n')
                self.assertIn('const DescriptorRef', cpp)
                self.assertIn('no_descriptor', cpp)
                self.assertIn('h.rule_descriptor_equal', cpp)
        with self.assertRaisesRegex(T.Unsupported, 'matching domain'):
            self.lower('var descriptor\nfunc calculate() -> bool:\n\treturn descriptor == 0\n')

    def test_descriptor_annotation_and_helper_null_default_are_not_numeric(self):
        p = self.program('func helper(d: CoreItemData = null) -> bool:\n\treturn d == null\n'
                         'func calculate() -> bool:\n\treturn helper()\n')
        contract = self.contract()
        compiler = C.Compiler(p, contract)
        ir = compiler.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'calculate', [], 'bool')
        cpp = '\n'.join(T.CppEmitter(contract).method(row) for row in compiler.order)
        self.assertEqual(ir['result'], 'bool')
        self.assertIn('DescriptorRef v_d', cpp)
        self.assertIn('no_descriptor', cpp)

    def test_receiver_call_is_evaluated_once_before_attribute(self):
        contract = self.contract()
        contract['calls'] = {'builtin::next_item': {'args': [], 'result': 'item', 'cpp': 'h.next_item()'}}
        _, cpp = self.lower('func calculate() -> bool:\n\treturn next_item().descriptor == null\n', contract=contract)
        self.assertEqual(cpp.count('h.next_item()'), 1)
        self.assertLess(cpp.index('h.next_item()'), cpp.index('h.rule_item_descriptor('))

    def test_unknown_dynamic_and_numeric_descriptor_keys_fail_closed(self):
        expressions = ['ctx.item_book.getDescriptor("Unknown")',
            'ctx.item_book.getDescriptor(key)',
            'ctx.item_book.getDescriptor("Bagtacular").getP("unknown")',
            'ctx.item_book.getDescriptor("Bagtacular").getP(0)']
        for expression in expressions:
            with self.subTest(expression=expression), self.assertRaises(T.Unsupported):
                self.lower('func calculate(key: int) -> float:\n\treturn ' + expression + '\n')

    def test_after_setup_field_and_book_cannot_leak_into_initializers(self):
        expressions = ['descriptor', 'self.descriptor',
            'ctx.item_book.getDescriptor("Bagtacular").getP("speed")']
        for expression in expressions:
            p = self.program('var descriptor\nvar cache = ' + expression + '\n')
            decl = next(row for row in p.classes['gd_core_items/Leaf.gd'].decl.vars if row.name == 'cache')
            with self.subTest(expression=expression), self.assertRaisesRegex(T.Unsupported, 'pre-setup'):
                S.InitializerLowerer(p, 'gd_core_items/Leaf.gd', self.contract()).expr(decl.init, 'cache.init')
        # The regular entry phase remains available; this is not a global ban.
        self.lower('var descriptor\nfunc calculate() -> CoreItemData:\n\treturn descriptor\n')

    def test_readonly_descriptor_field_and_attribute_cannot_be_assigned(self):
        for target in ('descriptor', 'self.descriptor', 'other.descriptor'):
            with self.subTest(target=target), self.assertRaises(T.Unsupported):
                self.lower('var descriptor\nfunc calculate(other: CoreItem) -> bool:\n\t' + target +
                    ' = ctx.item_book.getDescriptor("Bagtacular")\n\treturn true\n')

    def test_full_contract_schema_known_book_and_field_phase(self):
        contract = json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        book = contract['literal_calls']['ctx.item_book.getDescriptor']
        self.assertEqual(book['keys']['Bagtacular'], 31)
        self.assertIn('{literal_id}', book['cpp'])
        self.assertEqual(set(book['literal_ids']), set(book['keys']))
        self.assertEqual(len(set(book['literal_ids'].values())), len(book['keys']))
        self.assertNotEqual(book['literal_ids']['Arcane Intellect'], book['literal_ids']['Arcane Vision'])
        self.assertEqual(contract['fields']['gd_core/CoreItem.gd::descriptor']['phase'], 'after_setup')
        self.assertTrue(contract['attributes']['item::descriptor']['readonly'])
        p = self.program('func calculate() -> float:\n\treturn ctx.item_book.getDescriptor("Bagtacular").getP("speed")\n')
        ir = T.Lowerer(p, 'gd_core_items/Leaf.gd', contract).lower('calculate')
        self.assertIn('rule_descriptor_param<catalog::ParamKey::speed>', T.CppEmitter(contract).method(ir))
        # Disabling a domain cannot be papered over by an enum spelling fallback.
        missing = copy.deepcopy(contract)
        missing['literal_methods']['descriptor::getP']['keys'].pop('speed')
        with self.assertRaisesRegex(T.Unsupported, 'unknown typed literal key'):
            T.Lowerer(p, 'gd_core_items/Leaf.gd', missing).lower('calculate')

    def test_character_stack_getters_keep_I64_integer_division(self):
        contract = json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        ir, cpp = self.lower('func calculate(c: CoreCharacter) -> int:\n'
            '\treturn c.getMana() / 10 + c.getLucky()\n', contract=contract)
        self.assertEqual(ir['body'][0]['value'].type, 'i64')
        self.assertIn('numeric::div', cpp)
        self.assertIn('I64{10}', cpp)
        self.assertNotIn('const F64', cpp)

    def test_book_receiver_shadowing_is_not_a_global_intrinsic(self):
        bodies = [
            'func calculate() -> CoreItemData:\n\tvar ctx = self\n'
                '\treturn ctx.item_book.getDescriptor("Bagtacular")\n',
            'func calculate(ctx: CoreItem) -> CoreItemData:\n'
                '\treturn ctx.item_book.getDescriptor("Bagtacular")\n',
            'var ctx\nfunc calculate() -> CoreItemData:\n'
                '\treturn ctx.item_book.getDescriptor("Bagtacular")\n',
        ]
        for body in bodies:
            with self.subTest(body=body), self.assertRaisesRegex(T.Unsupported, 'receiver is shadowed'):
                self.lower(body)
        missing = self.contract()
        missing['literal_calls']['ctx.item_book.getDescriptor'].pop('receiver_field')
        with self.assertRaisesRegex(T.Unsupported, 'source-field proof'):
            self.lower('func calculate() -> CoreItemData:\n'
                '\treturn ctx.item_book.getDescriptor("Bagtacular")\n', contract=missing)

    def test_readonly_lookup_can_initialize_ready_cache_without_hidden_callback(self):
        p = self.program('var cache\nfunc _readyInit():\n'
            '\tvar descriptor_value = ctx.item_book.getDescriptor("Bagtacular").getP("speed")\n'
            '\tcache = getP1()\n')
        contract = self.contract()
        contract['entry_points'] = {'_readyInit': {'args': [], 'result': 'void'}}
        compiler = C.Compiler(p, contract)
        ir = compiler.entry('gd_core_items/Leaf.gd', '_readyInit')
        compiler.finalize_scalars('gd_core_items/Leaf.gd')
        self.assertIn('initialized_before_read', str(compiler.scalar_proofs))
        self.assertEqual(ir['body'][0]['value'].type, 'f64')
        # An atom lacking this explicit no-callback contract remains opaque.
        unknown = copy.deepcopy(contract)
        unknown['literal_calls']['ctx.item_book.getDescriptor'].pop('ready_effect')
        other = C.Compiler(p, unknown)
        other.entry('gd_core_items/Leaf.gd', '_readyInit')
        with self.assertRaisesRegex(T.Unsupported, 'opaque ready effect'):
            other.finalize_scalars('gd_core_items/Leaf.gd')

    def placement_program(self, leaf, base_tail=''):
        sources = {'gd_core/CoreItem.gd': 'extends Reference\n'
                   'func addToInventory(inv, cells: Array, placed: bool):\n\tpass\n',
            'gd_core_items/Base.gd': 'extends CoreItem\n'
                'func addToInventory(inv, cells: Array, placed: bool):\n'
                '\t.addToInventory(inv, cells, placed)\n' + (base_tail or '\tpass\n'),
            'gd_core_items/Leaf.gd': 'extends Base\n' + leaf}
        return F.Program(self.parser, sources, {})

    def test_placement_suffix_preserves_base_return_and_child_order(self):
        p = self.placement_program('func addToInventory(inv, cells: Array, placed: bool):\n'
            '\t.addToInventory(inv, cells, placed)\n\tchild_effect()\n',
            '\tbase_effect()\n\treturn\n')
        contract = {'calls': {'builtin::base_effect': {'args': [], 'result': 'void', 'cpp': 'h.base_effect()'},
            'builtin::child_effect': {'args': [], 'result': 'void', 'cpp': 'h.child_effect()'}}}
        compiler = C.Compiler(p, contract)
        tail = compiler.placement_tail('gd_core_items/Leaf.gd')
        self.assertEqual(compiler.placement_tail('gd_core_items/Leaf.gd'), tail)
        self.assertEqual(len(compiler.order), 3)  # base suffix, child suffix, composition
        wrapper = compiler.order[-1]
        self.assertEqual([stmt['value'].data['callee_cpp'] for stmt in wrapper['body']],
                         [row['cpp_name'] for row in compiler.order[:2]])
        cpp = '\n'.join(T.CppEmitter(contract).method(row) for row in compiler.order)
        self.assertIn('h.base_effect();', cpp)
        self.assertIn('h.child_effect();', cpp)
        self.assertNotIn('CoreItem', cpp)
        self.assertTrue(compiler.placement_audits['gd_core_items/Leaf.gd'][0]['common_placement'])
        self.assertEqual(compiler.order[0]['source_node_path'], '$.body[1:]')

    def test_placement_prefix_and_external_parameter_uses_are_rejected(self):
        bodies = [
            '\tif placed:\n\t\t.addToInventory(inv, cells, placed)\n',
            '\t.addToInventory(cells, inv, placed)\n',
            '\t.addToInventory(inv, cells, placed)\n\tuse(cells)\n',
            '\tbefore()\n\t.addToInventory(inv, cells, placed)\n',
            '\t.addToInventory(inv, cells, placed)\n\treturn 1\n',
        ]
        for body in bodies:
            p = self.placement_program('func addToInventory(inv, cells: Array, placed: bool):\n' + body)
            with self.subTest(body=body), self.assertRaises(T.Unsupported):
                C.Compiler(p, {}).placement_tail('gd_core_items/Leaf.gd')

    def test_real_stamina_sack_placement_tail_is_generated_from_source(self):
        p = F.load_program()
        contract = json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        compiler = C.Compiler(p, contract)
        tail = compiler.placement_tail('gd_core_items/StaminaSack.gd')
        cpp = '\n'.join(T.CppEmitter(contract).method(row) for row in compiler.order)
        self.assertIsNotNone(tail)
        self.assertIn('rule_character_change_base_max_stamina', cpp)
        audit = compiler.placement_audits['gd_core_items/StaminaSack.gd']
        self.assertEqual(audit[-1]['source_node_path'], '$.body[1:]')
        self.assertEqual(audit[-1]['owner'], 'gd_core_items/StaminaSack.gd')
        self.assertTrue(audit[-1]['tail_ast_sha256'])


if __name__ == '__main__':
    unittest.main()
