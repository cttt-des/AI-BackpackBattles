"""Single object-identity plus Null closure; no native execution or full scan."""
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
from test_identity_truth import truth_contract


class NullableIdentityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser, _, _ = F.load_inputs()

    def program(self, text, extra=None):
        sources = {'gd_core/CoreItem.gd': 'extends Reference\nvar ctx\n',
                   'gd_core_items/Leaf.gd': 'extends CoreItem\n' + text}
        sources.update(extra or {})
        return F.Program(self.parser, sources, {})

    def contract(self):
        result = truth_contract()
        result.update({'entry_points': {'_readyInit': {'args': [], 'result': 'void'},
            'onPrepare': {'args': [], 'result': 'void'}}, 'calls': {},
            'identity_equal': {typ: {'cpp': '({arg0} == {arg1})', 'ready_effect': 'readonly_no_dispatch'}
                               for typ in T.IDENTITIES}})
        return result

    def cpp(self, compiler):
        return '\n'.join(T.CppEmitter(compiler.contract).method(ir) for ir in compiler.order)

    def test_each_annotated_identity_has_source_null_storage_not_numeric_zero(self):
        for ann, typ in T.ANNOTATIONS.items():
            if typ not in T.IDENTITIES:
                continue
            with self.subTest(typ=typ):
                p = self.program('var cache: ' + ann + '\n')
                key = 'gd_core_items/Leaf.gd::cache'
                plan = S.plan_layout(p, {0: 'gd_core_items/Leaf.gd'}, [key], contract=self.contract())
                row = plan.fields[key]
                self.assertEqual((row.type, row.initial_kind, row.initial_value.data),
                                 (typ, 'Null', T.IDENTITIES[typ]))
                self.assertNotIn('initialized_before_read', [x.kind for x in row.obligations])
                self.assertIn(T.cpp_type(self.contract(), typ) + ' cache;', plan.declarations_cpp())
                self.assertIn(T.IDENTITIES[typ], plan.initialization_cpp('gd_core_items/Leaf.gd'))
                self.assertEqual(plan.allocate_actual([0, 0])['initialized_objects'], 2)

    def test_identity_cache_stays_null_until_real_callback_assignment(self):
        p = self.program('var cache = null\nfunc onPrepare():\n\tcache = null\n'
                         'func changed(value: CoreDamageResult):\n\tcache = value\n'
                         'func check() -> bool:\n\treturn bool(cache)\n')
        c = C.Compiler(p, self.contract())
        c.entry('gd_core_items/Leaf.gd', 'onPrepare')
        c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'changed', ['damage_result'])
        c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'check', [])
        c.finalize_scalars('gd_core_items/Leaf.gd')
        row = c.scalar_plans['gd_core_items/Leaf.gd'].fields['gd_core_items/Leaf.gd::cache']
        self.assertEqual((row.type, row.initial_kind), ('damage_result', 'Null'))
        self.assertIn('no_damage', self.cpp(c))
        self.assertNotIn('numeric::truth(', self.cpp(c))

    def test_descriptor_book_ready_cache_not_live_getter_and_constructor_phase_closed(self):
        contract = self.contract()
        contract['literal_calls'] = {'ctx.book.getDescriptor': {'result': 'descriptor',
            'keys': {'Known': 1}, 'cpp': 'h.template book<{key}>()', 'phase': 'after_setup',
            'ready_effect': 'readonly_no_dispatch', 'receiver_field': 'gd_core/CoreItem.gd::ctx'}}
        # The schema uses receiver_field proof, not a variable merely named ctx.
        p = self.program('var cached\nfunc _readyInit():\n\tcached = ctx.book.getDescriptor("Known")\n'
                         'func read() -> CoreItemData:\n\treturn cached\n')
        c = C.Compiler(p, contract)
        c.entry('gd_core_items/Leaf.gd', '_readyInit')
        read = c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'read', [])
        self.assertEqual(read['body'][0]['value'].op, 'field')
        self.assertEqual(c.scalar_plans['gd_core_items/Leaf.gd'].fields['gd_core_items/Leaf.gd::cached'].initial_kind, 'Null')
        p = self.program('var cached = ctx.book.getDescriptor("Known")\nfunc read() -> CoreItemData:\n\treturn cached\n')
        with self.assertRaisesRegex(T.Unsupported, 'initializer|closed'):
            C.Compiler(p, contract).compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'read', [])

    def test_null_local_inferred_from_actual_identity_assignment_and_alias(self):
        p = self.program('func pick(value: CoreItem) -> CoreItem:\n\tvar chosen = null\n'
                         '\tif value:\n\t\tchosen = value\n\tvar alias = chosen\n\tchosen = null\n\treturn alias\n')
        c = C.Compiler(p, self.contract())
        ir = c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'pick', ['item'])
        first = ir['body'][1]
        self.assertEqual((first['op'], first['value'].type, first['value'].data), ('let', 'item', 'no_entity'))
        self.assertIn('EntityId v_chosen', self.cpp(c))
        self.assertNotIn('I64 v_chosen', self.cpp(c))

    def test_local_inference_accepts_current_immutable_view_elements_only(self):
        p = self.program('func pick():\n\tvar chosen = null\n\tfor item in getItems():\n'
                         '\t\tchosen = item\n\treturn chosen\n', {
                         'gd_core/CoreItem.gd': 'extends Reference\nfunc getItems():\n\tpass\n'})
        contract = self.contract()
        contract['calls']['gd_core/CoreItem.gd::getItems'] = {'args': [], 'result': 'item_view',
            'cpp': 'h.items()', 'ready_effect': 'readonly_no_dispatch'}
        contract['views'] = {'item_view': {'cpp': 'typename Host::RuleItemView', 'element': 'item',
            'iteration': 'snapshot_length', 'immutable_elements': True, 'size': '{view}.size()',
            'at': '{view}[{index}]'}}
        c = C.Compiler(p, contract)
        ir = c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'pick', [])
        self.assertEqual(ir['result'], 'item')
        self.assertEqual(ir['body'][0]['value'].data, 'no_entity')
        self.assertNotIn('IndexExpr', self.cpp(c))

    def test_mixed_identity_numeric_unknown_and_untyped_all_null_stay_rejected(self):
        cases = [
            ('func f(a: CoreItem, b: CoreEvent):\n\tvar x = null\n\tx = a\n\tx = b\n\treturn x\n', ['item', 'event']),
            ('func f(a: CoreItem):\n\tvar x = null\n\tx = a\n\tx = 0\n\treturn x\n', ['item']),
            ('func f():\n\tvar x = null\n\tx = foreign()\n\treturn x\n', []),
            ('func f():\n\tvar x = null\n\treturn x\n', [])]
        for text, args in cases:
            with self.subTest(text=text), self.assertRaises(T.Unsupported):
                C.Compiler(self.program(text), self.contract()).compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'f', args)

    def test_field_conflicts_are_not_resolved_by_dropping_a_domain(self):
        for rhs in ['0', 'other']:
            p = self.program('var cache = null\nfunc write(value: CoreItem, other: CoreEvent):\n'
                             '\tcache = value\n\tcache = ' + rhs + '\n')
            rows = T.field_candidates(p, contract=self.contract())
            row = next(x for x in rows if x['field'] == 'cache')
            self.assertTrue(row['conflicting_scalar_types'])
            with self.assertRaises(T.Unsupported):
                C.Compiler(p, self.contract()).compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'write', ['item', 'event'])

    def test_unique_identity_return_joins_explicit_bare_and_implicit_null(self):
        for suffix in ['\treturn null\n', '\treturn\n', '']:
            p = self.program('func pick(value: CoreEvent):\n\tif value:\n\t\treturn value\n' + suffix)
            c = C.Compiler(p, self.contract())
            ir = c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'pick', ['event'])
            self.assertEqual(ir['result'], 'event')
            self.assertEqual(ir['body'][-1]['value'].data, 'no_event')
            self.assertNotIn('null_selector', self.cpp(c))
        for text in ['func f():\n\treturn null\n',
                     'func f(a: int):\n\tif a:\n\t\treturn a\n\treturn null\n',
                     'func f(a: CoreItem, b: CoreEvent):\n\tif a:\n\t\treturn a\n\treturn b\n']:
            p = self.program(text)
            fn = p.method('gd_core_items/Leaf.gd', 'f')[1]
            with self.assertRaises(T.Unsupported):
                C.Compiler(p, self.contract()).compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'f', [T.ANNOTATIONS[x.type_ann] for x in fn.params])

    def test_null_parameter_domain_comes_from_real_forwarding_not_name_or_truth(self):
        extra = {'gd_core/CoreItem.gd': 'extends Reference\nfunc use(value):\n\tpass\n'}
        contract = self.contract()
        contract['calls']['gd_core/CoreItem.gd::use'] = {'args': ['event'], 'result': 'void', 'cpp': 'h.use({arg0})', 'emits_signals': []}
        p = self.program('func first(event = null):\n\tsecond(event)\n'
                         'func second(value = null):\n\tuse(value)\n', extra)
        c = C.Compiler(p, contract)
        c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'first', [])
        self.assertIn('no_event', self.cpp(c))
        self.assertEqual(c.parameter_identity_domain('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd::first', 0), 'event')
        p = self.program('func first(event = null):\n\tif event:\n\t\tpass\n')
        with self.assertRaisesRegex(T.Unsupported, 'explicit typed identity'):
            C.Compiler(p, contract).compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'first', [])
        ambiguous = copy.deepcopy(contract)
        ambiguous['calls']['gd_core/CoreItem.gd::use'] = [contract['calls']['gd_core/CoreItem.gd::use'],
            {'args': ['item'], 'result': 'void', 'cpp': 'h.use({arg0})'}]
        with self.assertRaises(T.Unsupported):
            C.Compiler(self.program('func first(value=null):\n\tuse(value)\n', extra), ambiguous).compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'first', [])


class ActualNullableSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = F.load_program()
        cls.contract = json.loads((Path(__file__).parent / 'host_contract.json').read_bytes())

    def test_actual_descriptor_and_result_candidates_keep_their_null_kind(self):
        candidates = T.field_candidates(self.program, contract=self.contract)
        rows = {row['owner'] + '::' + row['field']: row for row in candidates}
        fields = {'gd_core_items/RangerCollar.gd::acornAceDescriptor': 'descriptor',
                  'gd_core_items/Piggybank.gd::piggyPinataDescriptor': 'descriptor',
                  'gd_core_items/Exclusive/EngineerBag2.gd::cogDescriptor': 'descriptor',
                  'gd_core_items/Shield.gd::blockedDamageRes': 'damage_result'}
        for key, typ in fields.items():
            with self.subTest(field=key):
                self.assertEqual(rows[key]['inferred_type'], typ)
                self.assertTrue(rows[key]['requires_lifecycle_initialization_proof'])
                leaf = key.rsplit('::', 1)[0]
                plan = S.plan_layout(self.program, {0: leaf}, [key], candidates=candidates, contract=self.contract)
                self.assertEqual(plan.fields[key].initial_kind, 'Null')
                self.assertEqual(plan.fields[key].initial_value.data, T.IDENTITIES[typ])

    def test_actual_broom_and_potion_default_parent_constraints_are_event(self):
        c = C.Compiler(self.program, self.contract)
        self.assertEqual(c.parameter_identity_domain('gd_core_items/Broom.gd', 'gd_core_items/Broom.gd::attack', 0), 'event')
        self.assertEqual(c.parameter_identity_domain('gd_core_items/StoneSkinPotion.gd', 'gd_core_items/Potion.gd::consumePotion', 0), 'event')
        # A Source identifier name by itself was never used as a type proof.
        self.assertIsNone(self.program.method('gd_core_items/Broom.gd', 'attack')[1].params[0].type_ann)

    def test_actual_engineer_bag2_single_target_body_closure_is_not_native_acceptance(self):
        contract = copy.deepcopy(self.contract)
        contract['target_item_ids'] = [157]
        report, *_ = C.build(self.program, contract)
        self.assertEqual(report['body_closed_item_ids'], [157])
        field = report['automatic_scalar_layout']['fields']['gd_core_items/Exclusive/EngineerBag2.gd::cogDescriptor']
        self.assertEqual((field['type'], field['initial_kind']), ('descriptor', 'Null'))
        self.assertEqual(report['scope'], 'typed rule-body/call linkage;not native acceptance')


if __name__ == '__main__':
    unittest.main()
