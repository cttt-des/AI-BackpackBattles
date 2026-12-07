"""Flat item/I64 Array compiler components; ROOT owns native acceptance."""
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


def typed_array_contract():
    recipe = json.loads((F.RECIPE / 'recipe.json').read_bytes())
    paths = ['native_sim_cpp/versions/1.1.10/gd_rt.hpp', 'native_sim_cpp/versions/1.1.10/gd_rt.cpp',
             'native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp', 'native_sim_cpp/versions/1.1.10/gen/shards/shard_14.cpp']
    header = 'native_sim_cpp/static_v1/generator/typed_arrays.hpp'
    result = {'typed_arrays': {'enabled': True, 'families': {
        'item_array': {'element': 'item', 'cpp': 'arrays::ItemArray', 'empty_cpp': 'h.rule_item_array_empty()'},
        'i64_array': {'element': 'i64', 'cpp': 'arrays::IntArray', 'empty_cpp': 'h.rule_int_array_empty()'}},
        'fresh_enum_producers': ['static::CoreConst.getBuffs', 'static::CoreConst.getDebuffs', 'static::CoreConst.getStacks']},
        'typed_arrays_source': {'scope': 'flat_item_i64_arrays_only',
            'reference_dll_sha256': recipe['target_dll_sha256'], 'parser_effective_sha256': recipe['generator']['after_sha256'],
            'header': {'path': header, 'sha256': F.sha((F.ROOT / header).read_bytes())},
            'source': ['gd_rt.cpp Array methods/get_idx/foreach live slots', 'PotionBelt shard14:4129-4133', 'ManaOrb shard00:10600-10604'],
            'frozen_cpp': [{'path': path, 'sha256': F.sha((F.ROOT / path).read_bytes())} for path in paths]},
        'cpp_includes': ['typed_arrays.hpp'], 'cpp_member_includes': ['array_atoms.inc'], 'calls': {}}
    for family, element in T.ARRAY_FAMILIES.items():
        for method in ('append', 'push_back'):
            result['calls'][family + '::' + method] = {'args': [element], 'result': 'void',
                'cpp': 'h.rule_array_append({recv}, {arg0})', 'emits_signals': []}
        for method in ('erase',):
            result['calls'][family + '::' + method] = {'args': [element], 'result': 'void',
                'cpp': 'h.rule_array_erase({recv}, {arg0})', 'emits_signals': []}
        result['calls'][family + '::clear'] = {'args': [], 'result': 'void', 'cpp': 'h.rule_array_clear({recv})', 'emits_signals': []}
        result['calls'][family + '::duplicate'] = {'args': [], 'result': family, 'cpp': 'h.rule_array_duplicate({recv})', 'emits_signals': []}
        for method, typ, cpp in [('size', 'i64', 'h.rule_array_size({recv})'), ('empty', 'bool', 'h.rule_array_empty({recv})')]:
            result['calls'][family + '::' + method] = {'args': [], 'result': typ, 'cpp': cpp, 'ready_effect': 'readonly_no_dispatch'}
        result['calls'][family + '::has'] = {'args': [element], 'result': 'bool', 'cpp': 'h.rule_array_contains({recv}, {arg0})',
                                           'ready_effect': 'readonly_no_dispatch'}
    return result


class TypedArrayLoweringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser, _, cls.identities = F.load_inputs()

    def program(self, text, extra=None):
        sources = {'gd_core_items/Leaf.gd': 'extends Reference\n' + text}; sources.update(extra or {})
        return F.Program(self.parser, sources, {})

    def compile(self, text, args=None, contract=None, extra=None, name='run'):
        contract = typed_array_contract() if contract is None else contract
        c = C.Compiler(self.program(text, extra), contract)
        ir = c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', name, args or [])
        return c, ir, T.CppEmitter(c.contract).method(ir)

    def test_annotated_array_field_empty_factory_once_and_alias_does_not_duplicate(self):
        c, ir, cpp = self.compile('var items:Array\nfunc run(item:CoreItem):\n\titems.append(item)\n\tvar alias=items\n\talias.erase(item)\n', ['item'])
        plan = c.scalar_plans['gd_core_items/Leaf.gd']; field = plan.fields['gd_core_items/Leaf.gd::items']
        self.assertEqual((field.type, field.initial_kind, field.initial_value.op), ('item_array', 'Array', 'array_literal'))
        initialization = plan.initialization_cpp('gd_core_items/Leaf.gd')
        self.assertEqual(initialization.count('h.rule_item_array_empty()'), 1)
        self.assertNotIn('h.rule_array_duplicate', cpp)
        self.assertNotIn('h.rule_item_array_empty()', cpp)
        self.assertIn('arrays::ItemArray v_alias', cpp)
        self.assertEqual(plan.allocate_actual([0, 0])['initialized_objects'], 2)

    def test_unannotated_array_field_initial_null_and_literal_production_is_fresh(self):
        c, ir, cpp = self.compile('var values\nfunc run():\n\tvalues=[1,2,3]\n\tvalues.erase(2)\n')
        row = c.scalar_plans['gd_core_items/Leaf.gd'].fields['gd_core_items/Leaf.gd::values']
        self.assertEqual((row.type, row.initial_kind, row.initial_value.op), ('i64_array', 'Null', 'array_null'))
        self.assertEqual(cpp.count('h.rule_int_array_empty()'), 1)
        self.assertEqual(cpp.count('h.rule_array_append('), 3)
        self.assertLess(cpp.index('I64{3}'), cpp.index('h.rule_int_array_empty()'))

    def test_local_default_empty_family_from_append_and_alias_backpropagation(self):
        _, ir, cpp = self.compile('func run(item:CoreItem):\n\tvar items:Array\n\tvar alias=items\n\talias.push_back(item)\n\treturn items.size()\n', ['item'])
        self.assertEqual(ir['result'], 'i64')
        self.assertEqual(cpp.count('h.rule_item_array_empty()'), 1)
        self.assertNotIn('h.rule_array_duplicate(', cpp)

    def test_literal_element_order_and_item_null_tag_are_preserved(self):
        contract = typed_array_contract()
        contract['calls'].update({'builtin::first': {'args': [], 'result': 'item', 'cpp': 'h.first()'},
                                  'builtin::second': {'args': [], 'result': 'item', 'cpp': 'h.second()'}})
        _, _, cpp = self.compile('func run():\n\tvar items=[first(),null,second()]\n\treturn items.size()\n', contract=contract)
        self.assertLess(cpp.index('h.first()'), cpp.index('h.second()'))
        self.assertLess(cpp.index('h.second()'), cpp.index('h.rule_item_array_empty()'))
        self.assertIn('no_entity', cpp)
        self.assertEqual(cpp.count('h.rule_array_append('), 3)

    def test_foreach_captures_length_once_reads_live_slot_copy_and_allows_mutation(self):
        _, ir, cpp = self.compile('func run():\n\tvar values=[1,2]\n\tvar total=0\n\tfor value in values:\n\t\ttotal+=value\n\t\tvalues.erase(value)\n\t\tvalues.append(3)\n\treturn total\n')
        self.assertTrue(any(row['op'] == 'for_array' for row in ir['body']))
        self.assertEqual(cpp.count('h.rule_array_capture('), 1)
        self.assertIn('arrays::captured_at_assume_in_range(', cpp)
        self.assertNotIn('h.rule_array_at(', cpp)
        self.assertIn('I64 v_value = arrays::captured_at_assume_in_range', cpp)
        self.assertIn('.length', cpp)

    def test_index_uses_checked_runtime_and_not_captured_or_bare_index(self):
        _, ir, cpp = self.compile('func run():\n\tvar values=[1,2]\n\treturn values[-1]\n')
        self.assertEqual(ir['result'], 'i64')
        self.assertIn('h.rule_array_at(', cpp)
        self.assertNotIn('captured_at_assume_in_range', cpp)

    def test_array_method_arguments_finish_before_receiver_read(self):
        contract = typed_array_contract()
        contract['calls']['builtin::replacement'] = {'args': [], 'result': 'item', 'cpp': 'h.replacement()'}
        c, ir, cpp = self.compile('var items:Array\nfunc run():\n\titems.append(replacement())\n', contract=contract)
        receiver = ir['body'][0]['value'].children[0]
        self.assertLess(cpp.index('h.replacement()'), cpp.index(c.scalar_plans['gd_core_items/Leaf.gd']._bindings('gd_core_items/Leaf.gd')[receiver.data]['cpp']))

    def test_explicit_null_array_is_not_annotated_default_empty(self):
        _, ir, cpp = self.compile('func run(item:CoreItem):\n\tvar values:Array=null\n\tvalues.append(item)\n', ['item'])
        self.assertEqual(ir['body'][1]['value'].op, 'array_null')
        self.assertNotIn('h.rule_item_array_empty()', cpp)
        self.assertIn('h.rule_array_append(', cpp)

    def test_family_mixing_numeric_null_float_dict_and_array_identity_stay_rejected(self):
        for text in ['func run(item:CoreItem):\n\tvar values=[item,1]\n',
                     'func run(item:CoreItem):\n\tvar values=[1]\n\tvalues.append(item)\n',
                     'func run(item:CoreItem):\n\tvar values=[1,null]\n',
                     'func run(item:CoreItem):\n\tvar values=[1.0]\n',
                     'func run(item:CoreItem):\n\tvar values={}\n',
                     'func run(item:CoreItem):\n\tvar values=[1]\n\treturn values==values\n',
                     'func run(item:CoreItem):\n\tvar values=[1]\n\treturn bool(values)\n',
                     'func run(item:CoreItem):\n\tvar values=[1]\n\tvalues[0]=2\n']:
            with self.subTest(text=text), self.assertRaises(T.Unsupported):
                self.compile(text, ['item'])

    def test_disabled_or_tampered_contract_does_not_open_arrays(self):
        with self.assertRaises(T.Unsupported):
            self.compile('func run():\n\tvar values=[1]\n', contract={})
        for field in ('typed_arrays_source',):
            contract = typed_array_contract(); del contract[field]
            with self.assertRaises(T.Unsupported): C.Compiler(self.program(''), contract)
        contract = typed_array_contract(); contract['typed_arrays']['families']['i64_array']['element']='f64'
        with self.assertRaises(T.Unsupported): C.Compiler(self.program(''), contract)

    def test_core_const_view_field_write_copies_fresh_but_ref_alias_does_not(self):
        contract = typed_array_contract()
        contract['static_calls'] = {'CoreConst.getBuffs': {'args': [], 'result': 'i64_enum_view', 'cpp': 'h.buffs()',
            'receiver_symbol': 'CoreConst', 'receiver_class': 'gd_core/CoreConst.gd', 'ready_effect': 'readonly_no_dispatch'}}
        contract['views'] = {'i64_enum_view': {'cpp': 'I64EnumView', 'element': 'i64', 'immutable_elements': True, 'iteration': 'snapshot_length'}}
        extra = {'gd_core/CoreConst.gd': 'extends Reference\nclass_name CoreConst\nstatic func getBuffs():\n\treturn [1,2]\n'}
        c, ir, cpp = self.compile('var values:Array\nfunc run():\n\tvalues=CoreConst.getBuffs()\n\tvar alias=values\n\talias.erase(1)\n', contract=contract, extra=extra)
        self.assertEqual(cpp.count('h.rule_array_copy_int_view('), 1)
        self.assertNotIn('h.rule_array_duplicate(', cpp)
        self.assertEqual(c.scalar_plans['gd_core_items/Leaf.gd'].fields['gd_core_items/Leaf.gd::values'].type, 'i64_array')


    def test_constructor_null_ref_alias_preserves_null_and_is_not_live_getter(self):
        c, ir, cpp = self.compile('var first\nvar copied=first\nfunc run():\n\tfirst=[1]\n\tcopied.clear()\n')
        fields = c.scalar_plans['gd_core_items/Leaf.gd'].fields
        first, copied = fields['gd_core_items/Leaf.gd::first'], fields['gd_core_items/Leaf.gd::copied']
        self.assertEqual((first.type, first.initial_kind), ('i64_array', 'Null'))
        self.assertEqual((copied.type, copied.initial_kind), ('i64_array', 'Null'))
        self.assertEqual(copied.initial_value.op, 'field')
        self.assertEqual(copied.initial_value.data, first.key)
        self.assertNotIn('h.rule_array_duplicate', cpp)

    def test_fresh_enum_local_alias_materializes_at_producer_before_mutation(self):
        contract = typed_array_contract()
        contract['static_calls'] = {'CoreConst.getBuffs': {'args': [], 'result': 'i64_enum_view', 'cpp': 'h.buffs()',
            'receiver_symbol': 'CoreConst', 'receiver_class': 'gd_core/CoreConst.gd', 'ready_effect': 'readonly_no_dispatch'}}
        contract['views'] = {'i64_enum_view': {'cpp': 'I64EnumView', 'element': 'i64', 'immutable_elements': True, 'iteration': 'snapshot_length'}}
        extra = {'gd_core/CoreConst.gd': 'extends Reference\nclass_name CoreConst\nstatic func getBuffs():\n\treturn [1,2]\n'}
        _, ir, cpp = self.compile('func run():\n\tvar values=CoreConst.getBuffs()\n\tvar alias=values\n\talias.erase(1)\n\treturn values.size()\n', contract=contract, extra=extra)
        self.assertEqual(ir['body'][0]['value'].op, 'array_copy_view')
        self.assertEqual(cpp.count('h.rule_array_copy_int_view('), 1)
        self.assertLess(cpp.index('h.rule_array_copy_int_view('), cpp.index('h.rule_array_erase('))
        self.assertIn('arrays::IntArray v_alias', cpp)

    def test_array_loop_return_is_collected_and_not_silently_dropped(self):
        _, ir, cpp = self.compile('func run():\n\tvar values=[1,2]\n\tfor value in values:\n\t\treturn value\n\treturn 0\n')
        self.assertEqual(ir['result'], 'i64')
        self.assertEqual(ir['body'][1]['op'], 'for_array')
        self.assertIn('captured_at_assume_in_range', cpp)
        self.assertIn('return', cpp)

    def test_item_pop_front_is_fixed_nullable_item_builtin(self):
        _, ir, cpp = self.compile('func run(values):\n\treturn values.pop_front()\n', ['item_array'])
        self.assertEqual(ir['result'], 'item')
        self.assertIn('h.rule_item_array_pop_front(', cpp)
        self.assertEqual(T.ARRAY_BUILTIN_CALLS['item_array::pop_front']['args'], [])
        self.assertEqual(T.ARRAY_BUILTIN_CALLS['item_array::pop_front']['emits_signals'], [])

    def test_item_pop_front_rejects_numeric_arity_and_signature_override(self):
        for text, args in [('func run(values):\n\treturn values.pop_front()\n', ['i64_array']),
                           ('func run(values):\n\treturn values.pop_front(1)\n', ['item_array'])]:
            with self.assertRaises(T.Unsupported):
                self.compile(text, args)
        contract = typed_array_contract()
        contract['calls']['item_array::pop_front'] = {'args': [], 'result': 'i64', 'cpp': 'h.fake({recv})'}
        with self.assertRaises(T.Unsupported):
            self.compile('func run(values):\n\treturn values.pop_front()\n', ['item_array'], contract=contract)

    def test_item_pop_front_loop_keeps_capture_and_null_field_identity(self):
        _, ir, cpp = self.compile('func run(item:CoreItem):\n\tvar values=[item,null,item]\n\tvar alias=values\n\tfor value in values:\n\t\talias.pop_front()\n\treturn values.pop_front()\n', ['item'])
        self.assertEqual(ir['result'], 'item')
        self.assertEqual(cpp.count('h.rule_array_capture('), 1)
        self.assertEqual(cpp.count('h.rule_item_array_pop_front('), 2)
        self.assertIn('captured_at_assume_in_range', cpp)


if __name__ == '__main__':
    unittest.main()
