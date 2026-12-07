"""Small Source-only stack truth checks; no Native or whole-registry scan."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
import stack_truth_projection as P


def merged_contract(main, fragment):
    result = copy.deepcopy(main)
    result['entry_points'].pop('gainsStack', None)
    result['calls'].pop('item::gainsStack', None)
    result['entry_points'][P.ENTRY] = copy.deepcopy(P.SIGNATURE)
    result[P.POLICY] = copy.deepcopy(fragment[P.POLICY])
    return result


class StackTruthProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = F.load_program()
        cls.main = json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        cls.fragment = json.loads(Path(__file__).with_name('stack_truth_projection_contract.json').read_bytes())
        # Main may already contain this packet. Test the prior Source contract
        # explicitly instead of depending on Root's integration chronology.
        prior = json.loads(Path(__file__).with_name('scalar_common_atoms_contract.json').read_bytes())
        cls.raw_foreign = copy.deepcopy(prior['calls']['item::gainsStack'])

    def legacy_contract(self):
        result = copy.deepcopy(self.main)
        result.pop(P.POLICY, None)
        result['entry_points'].pop(P.ENTRY, None)
        result['entry_points']['gainsStack'] = {'args': ['i64'], 'result': 'i64'}
        result['calls']['item::gainsStack'] = copy.deepcopy(self.raw_foreign)
        return result

    def contract(self):
        return merged_contract(self.main, self.fragment)

    def compiler(self):
        return C.Compiler(self.program, self.contract())

    def test_actual_spin_core_and_magic_preserve_raw_tags_and_separate_cache(self):
        for first in ('raw', 'truth'):
            c = self.compiler()
            for owner, raw_tag in zip(P.DEFINITIONS, ('i64', 'i64', 'bool')):
                if first == 'raw':
                    raw = c.compile(owner, owner, 'gainsStack', ['i64'], raw_tag)
                projected = c.entry(owner, P.ENTRY)
                raw = c.compile(owner, owner, 'gainsStack', ['i64'], raw_tag)
                with self.subTest(first=first, owner=owner):
                    self.assertEqual((raw['result'], projected['result']), (raw_tag, 'bool'))
                    self.assertNotEqual(raw['cpp_name'], projected['cpp_name'])
                    self.assertFalse(raw['native_truth_projection'])
                    self.assertTrue(projected['native_truth_projection'])
                    self.assertIn('_native_truth', projected['cpp_name'])
                    if raw_tag == 'i64':
                        self.assertIn('numeric::truth', T.CppEmitter(c.contract).method(projected))

    def test_all_nine_source_nodes_lower_and_real_raw_mask_consumer_is_bool(self):
        c = self.compiler()
        self.assertEqual(len(c.stack_truth_nodes), 9)
        for owner, method in P.CONSUMERS:
            fn = P.declaration(self.program, owner, method)
            call = next(node for node, _, _ in F.walk(fn.body) if P.is_call(node))
            lowerer = C.SessionLowerer(c, owner, owner)
            lowerer.current_method = method
            lowerer.native_truth_entry = True
            lowerer.locals[fn.params[0].name] = 'item'
            value = P.lower(lowerer, call, '$.certified_call')
            with self.subTest(owner=owner):
                self.assertEqual((value.type, value.children[0].type, value.children[1].type), ('bool', 'item', 'i64'))
                self.assertEqual(T.evaluation_indices(value), [1, 0])
        owner = 'gd_core_items/DeathScythe.gd'
        ir = c.entry(owner, 'canAffect')
        cpp = T.CppEmitter(c.contract).method(ir)
        self.assertEqual(ir['result'], 'bool')
        self.assertIn('h.rule_stack_truth(', cpp)
        self.assertNotIn('rule_scalar_gains_stack', cpp)
        self.assertEqual(len(c.stack_truth_consumers), 10) # nine isolated paths + actual complete consumer path

    def test_raw_foreign_escape_rejects_without_retagging_own_raw_helper(self):
        c = self.compiler()
        owner = 'gd_core_items/DeathScythe.gd'
        with self.assertRaisesRegex(T.Unsupported, 'raw gainsStack result escapes'):
            c.compile(owner, owner, 'canAffect', ['item'])
        base = 'gd_core/CoreItem.gd'
        self.assertEqual(c.compile(base, base, 'gainsStack', ['i64'])['result'], 'i64')
        spin = P.DEFINITIONS[-1]
        self.assertEqual(c.compile(spin, spin, 'gainsStack', ['i64'])['result'], 'bool')

    def test_default_off_preserves_old_contract_and_does_not_admit_spin(self):
        c = C.Compiler(self.program, self.legacy_contract())
        self.assertEqual(c.stack_truth_nodes, {})
        self.assertEqual(c.entry('gd_core/CoreItem.gd', 'gainsStack')['result'], 'i64')
        with self.assertRaisesRegex(T.Unsupported, 'mixed dynamic return'):
            c.entry(P.DEFINITIONS[-1], 'gainsStack')
        cfg = self.contract(); cfg[P.POLICY]['enabled'] = False
        with self.assertRaises(T.Unsupported):
            C.Compiler(self.program, cfg).entry(P.DEFINITIONS[-1], P.ENTRY)

    def test_missing_identity_changed_source_or_optional_table_is_rejected(self):
        changes = (
            lambda cfg: cfg[P.POLICY]['consumers'].pop(next(iter(cfg[P.POLICY]['consumers']))),
            lambda cfg: cfg[P.POLICY]['definitions'].update({'foreign::gainsStack': 'bad'}),
            lambda cfg: cfg[P.POLICY]['frozen_cpp'].pop(),
            lambda cfg: cfg[P.POLICY]['frozen_cpp'].append(copy.deepcopy(cfg[P.POLICY]['frozen_cpp'][0])),
            lambda cfg: cfg[P.POLICY].update(reference_dll_sha256='bad'),
            lambda cfg: cfg['entry_points'][P.ENTRY].update(optional=True),
            lambda cfg: cfg['entry_points'].update(gainsStack={'args': ['i64'], 'result': 'i64'}),
            lambda cfg: cfg['calls'].update({'item::gainsStack': self.raw_foreign}))
        for change in changes:
            cfg = self.contract(); change(cfg)
            with self.subTest(change=change), self.assertRaises(T.Unsupported):
                P.validate(self.program, cfg)

    def test_cloned_node_non_native_context_and_wrong_receiver_remain_closed(self):
        c = self.compiler(); owner, method = P.CONSUMERS[0]
        fn = P.declaration(self.program, owner, method)
        call = next(node for node, _, _ in F.walk(fn.body) if P.is_call(node))
        lowerer = C.SessionLowerer(c, owner, owner)
        lowerer.current_method = method
        lowerer.locals[fn.params[0].name] = 'item'
        with self.assertRaises(T.Unsupported): P.lower(lowerer, call, '$.raw')
        lowerer.native_truth_entry = True
        with self.assertRaises(T.Unsupported): P.lower(lowerer, copy.deepcopy(call), '$.clone')
        lowerer.locals[fn.params[0].name] = 'i64'
        with self.assertRaises(T.Unsupported): P.lower(lowerer, call, '$.wrong_receiver')

    def test_mandatory_present_failure_cannot_become_optional_none(self):
        c = self.compiler(); spin = P.DEFINITIONS[-1]
        self.assertIn(P.ENTRY, c.mandatory_runtime_entries)
        with mock.patch.object(c, 'compile', side_effect=T.Unsupported('actual body', 'unsupported')):
            with self.assertRaises(T.Unsupported): c.entry(spin, P.ENTRY)
        with mock.patch.object(c.program, 'method', return_value=None):
            with self.assertRaisesRegex(T.Unsupported, 'mandatory'):
                c.entry(spin, P.ENTRY)
        self.assertNotIn(P.ENTRY, c.required_entries.get(spin, {}))

    def test_original_five_entry_gate_and_numeric_only_projection_remain_exact(self):
        cfg = self.contract(); cfg['entry_points']['canAffect']['args'] = ['i64']
        with self.assertRaises(T.Unsupported): C.Compiler(self.program, cfg)
        for typ in ('item', 'item_array', 'descriptor', 'void'):
            with self.subTest(typ=typ), self.assertRaises(T.Unsupported):
                C.native_truth_value(T.Value(typ, 'local', data='value'), 'return')


if __name__ == '__main__':
    unittest.main()
