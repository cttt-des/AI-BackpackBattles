"""Explicit immutable ItemView indexing; no native or general array support."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C


def item_view_index_contract():
    """Small fragment for Root's explicit merge; no implicit feature default."""
    recipe = json.loads((F.RECIPE / 'recipe.json').read_bytes())
    path = 'native_sim_cpp/versions/1.1.10/gd_rt.cpp'
    return {'views': {'item_view': {'element': 'item', 'immutable_elements': True,
        'indexed': {'cpp': 'h.rule_item_view_index({recv}, {arg0})', 'result': 'item',
            'key_types': ['i64', 'f64', 'bool'], 'null_cpp': 'no_entity',
            'semantics': 'source_array_get_idx', 'ready_effect': 'readonly_no_dispatch'}}},
        'view_index_source': {'reference_dll_sha256': recipe['target_dll_sha256'],
            'parser_effective_sha256': recipe['generator']['after_sha256'],
            'operand_order': 'unspecified_function_arguments',
            'source': ['gd_rt.cpp:963-967', 'gd_rt.cpp:1606-1607', 'gd_to_cpp.py:1241-1244'],
            'frozen_cpp': [{'path': path, 'sha256': F.sha((F.ROOT / path).read_bytes())}]}}


class ItemViewIndexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser, _, cls.identities = F.load_inputs()

    def program(self, text, extra=None):
        sources = {'gd_core_items/Leaf.gd': 'extends Reference\n' + text}
        sources.update(extra or {})
        return F.Program(self.parser, sources, {})

    def contract(self):
        result = item_view_index_contract()
        result['views']['item_view'].update({'cpp': 'typename Host::RuleItemView', 'iteration': 'snapshot_length'})
        result['calls'] = {'builtin::items': {'args': [], 'result': 'item_view', 'cpp': 'h.items()',
                                            'ready_effect': 'readonly_no_dispatch'},
            'builtin::changingItems': {'args': [], 'result': 'item_view', 'cpp': 'h.changing_items()'},
            'builtin::index': {'args': [], 'result': 'i64', 'cpp': 'h.index()', 'ready_effect': 'readonly_no_dispatch'},
            'builtin::changingIndex': {'args': [], 'result': 'i64', 'cpp': 'h.changing_index()'}}
        return result

    def lower(self, text, args=None, contract=None):
        contract = contract or self.contract()
        c = C.Compiler(self.program(text), contract)
        ir = c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'pick', args or [])
        return c, ir, T.CppEmitter(c.contract).method(ir)

    def test_literal_zero_negative_float_and_bool_keys_preserve_tags(self):
        for key, typ, value in [('0', 'i64', 0), ('-1', 'i64', None), ('1.9', 'f64', 1.9), ('true', 'bool', True)]:
            with self.subTest(key=key):
                _, ir, cpp = self.lower('func pick() -> CoreItem:\n\treturn items()[' + key + ']\n')
                selected = ir['body'][0]['value']
                self.assertEqual((selected.type, selected.data['key']), ('item', 'item_view::indexed'))
                self.assertEqual(selected.children[1].type, typ)
                self.assertEqual(selected.data['operand_order_proof'], 'literal_key')
                self.assertIn('h.rule_item_view_index(', cpp)
                self.assertNotIn('numeric::as_int', cpp) # Host converts after both values exist.
                self.assertNotIn('][', cpp)
                if value is not None:
                    self.assertEqual(selected.children[1].data, value)

    def test_literal_key_allows_effectful_receiver_once(self):
        _, ir, cpp = self.lower('func pick() -> CoreItem:\n\treturn changingItems()[-1]\n')
        self.assertEqual(ir['body'][0]['value'].data['operand_order_proof'], 'literal_key')
        self.assertEqual(cpp.count('h.changing_items()'), 1)
        self.assertEqual(cpp.count('h.rule_item_view_index('), 1)

    def test_nonliteral_key_requires_both_readonly_operands(self):
        for source, args in [('func pick(key: int) -> CoreItem:\n\treturn items()[key]\n', ['i64']),
                             ('func pick() -> CoreItem:\n\treturn items()[index() + 1]\n', [])]:
            _, ir, cpp = self.lower(source, args)
            self.assertEqual(ir['body'][-1]['value'].data['operand_order_proof'], 'readonly_operands')
            self.assertEqual(cpp.count('h.items()'), 1)
        for text in ['func pick(key: int) -> CoreItem:\n\treturn changingItems()[key]\n',
                     'func pick() -> CoreItem:\n\tvar list = items()\n\treturn list[changingIndex()]\n',
                     'func pick() -> CoreItem:\n\treturn changingItems()[changingIndex()]\n']:
            args = ['i64'] if 'key: int' in text else []
            with self.subTest(text=text), self.assertRaisesRegex(T.Unsupported, 'unsequenced index'):
                self.lower(text, args)

    def test_timer_registration_rng_or_unknown_helper_is_not_readonly_purity(self):
        for metadata in [{'timer_operation': 'start'}, {'registers_callback': 0},
                         {'lvalue_effects': 'none'}, {'emits_signals': []}]:
            contract = self.contract()
            contract['calls']['builtin::changingIndex'].update(metadata)
            with self.subTest(metadata=metadata), self.assertRaisesRegex(T.Unsupported, 'unsequenced index'):
                self.lower('func pick() -> CoreItem:\n\treturn items()[changingIndex()]\n', contract=contract)
        with self.assertRaisesRegex(T.Unsupported, 'unsequenced index'):
            self.lower('func helper() -> int:\n\treturn 0\n'
                       'func pick() -> CoreItem:\n\treturn items()[helper()]\n')

    def test_missing_or_weakened_schema_and_wrong_view_stay_rejected(self):
        cases = []
        original = self.contract()
        missing = copy.deepcopy(original); del missing['views']['item_view']['indexed']; cases.append(missing)
        for key, value in [('immutable_elements', False), ('element', 'event')]:
            changed = copy.deepcopy(original); changed['views']['item_view'][key] = value; cases.append(changed)
        for key, value in [('null_cpp', '0'), ('result', 'event'), ('cpp', '{recv}[{arg0}]'), ('key_types', ['i64'])]:
            changed = copy.deepcopy(original); changed['views']['item_view']['indexed'][key] = value; cases.append(changed)
        other = copy.deepcopy(original); other['views']['other_view'] = other['views'].pop('item_view')
        other['calls']['builtin::items']['result'] = 'other_view'; cases.append(other)
        for contract in cases:
            with self.subTest(contract=contract), self.assertRaises(T.Unsupported):
                self.lower('func pick() -> CoreItem:\n\treturn items()[0]\n', contract=contract)
        with self.assertRaisesRegex(T.Unsupported, 'closed numeric'):
            self.lower('func pick(key: CoreItem) -> CoreItem:\n\treturn items()[key]\n', ['item'])

    def test_index_write_and_generic_array_are_not_admitted(self):
        for text in ['func pick():\n\tvar list = items()\n\tlist[0] = self\n',
                     'func pick():\n\treturn [self][0]\n']:
            with self.subTest(text=text), self.assertRaises(T.Unsupported):
                self.lower(text)

    def test_source_identity_cannot_be_removed_or_changed(self):
        for key, value in [('operand_order', 'left_to_right'), ('frozen_cpp', [])]:
            contract = self.contract(); contract['view_index_source'][key] = value
            with self.assertRaises(T.Unsupported):
                C.Compiler(self.program(''), contract)
        p = self.program('')
        p.identities = self.identities
        for key in ('reference_dll_sha256', 'parser_effective_sha256'):
            contract = self.contract(); contract['view_index_source'][key] = '0' * 64
            with self.subTest(key=key), self.assertRaisesRegex(T.Unsupported, 'identity differs'):
                C.Compiler(p, contract)
        C.Compiler(p, self.contract())

    def test_indexed_item_can_populate_single_nullable_identity_cache(self):
        contract = self.contract()
        contract['entry_points'] = {'_readyInit': {'args': [], 'result': 'void'}}
        p = self.program('var selected = null\nfunc _readyInit():\n\tselected = items()[0]\n'
                         'func pick() -> CoreItem:\n\treturn selected\n')
        c = C.Compiler(p, contract)
        c.entry('gd_core_items/Leaf.gd', '_readyInit')
        ir = c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'pick', [])
        c.finalize_scalars('gd_core_items/Leaf.gd')
        field = c.scalar_plans['gd_core_items/Leaf.gd'].fields['gd_core_items/Leaf.gd::selected']
        self.assertEqual((field.type, field.initial_kind, field.initial_value.data), ('item', 'Null', 'no_entity'))
        self.assertEqual(ir['body'][0]['value'].op, 'field')


class ActualItemViewIndexTests(unittest.TestCase):
    def test_actual_djinn_literal_index_uncloses_only_the_item_cache_domain(self):
        program = F.load_program()
        contract = json.loads((Path(__file__).parent / 'host_contract.json').read_bytes())
        fragment = item_view_index_contract()
        contract['views']['item_view']['indexed'] = fragment['views']['item_view']['indexed']
        contract['view_index_source'] = fragment['view_index_source']
        rows = T.field_candidates(program, contract=contract)
        field = next(row for row in rows if row['owner'] == 'gd_core_items/DjinnLamp.gd' and row['field'] == 'affectedWeapon')
        self.assertEqual((field['annotation'], field['inferred_type'], field['types']), (None, 'item', ['item']))
        self.assertEqual(field['initial_ast']['kind'], 'null')
        self.assertFalse(field['conflicting_scalar_types'])
        # No whole-kind/native acceptance claim: other Host predicates can
        # still block the caller. The field remains an actual cached value.
        owner, fn = program.method('gd_core_items/DjinnLamp.gd', 'onPrepare')
        self.assertTrue(any(type(node).__name__ == 'IndexExpr' for node, _, _ in F.walk(fn.body)))


if __name__ == '__main__':
    unittest.main()
