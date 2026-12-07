"""Selected-overload dependent entry closure; no native execution."""
import copy
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import compile_rules as C


def dependent_state_entries(contract):
    """Root explicitly merges these flags; three signatures/tables remain."""
    result = copy.deepcopy(contract)
    for typ in ('bool', 'i64', 'f64'):
        row = result['entry_points']['onStateChanged_' + typ]
        assert row['method'] == 'onStateChanged' and row['args'] == [typ] and row['result'] == 'void'
        row['dependency_only'] = True
    return result


class DependentEntryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser, _, _ = F.load_inputs()

    def contract(self, enabled=True):
        contract = {'entry_points': {'onPrepare': {'args': [], 'result': 'void'}}, 'calls': {}}
        for typ in ('bool', 'i64', 'f64'):
            contract['entry_points']['onStateChanged_' + typ] = {'method': 'onStateChanged', 'args': [typ], 'result': 'void'}
            contract['calls'].setdefault('gd_core/CoreItem.gd::setState', []).append({
                'args': [typ], 'result': 'void', 'cpp': 'h.set_state({self}, {arg0})',
                'dispatches': ['onStateChanged_' + typ], 'emits_signals': []})
        return dependent_state_entries(contract) if enabled else contract

    def program(self, state='false', body='setState(false)'):
        return F.Program(self.parser, {'gd_core/CoreItem.gd': 'extends Reference\nfunc setState(value):\n\tpass\n',
            'gd_core_items/Greatsword.gd': 'extends CoreItem\nvar stored = ' + state + '\nfunc onPrepare():\n\t' + body +
                '\nfunc onStateChanged(value):\n\tstored = value\n'}, {'recipe_sha256': 'synthetic-component-only'})

    def build(self, program=None, contract=None):
        contract = self.contract() if contract is None else contract
        contract['target_item_ids'] = [208] # Runtime ID/leaf mapping only.
        return C.build(program or self.program(), contract)

    def test_only_selected_bool_overload_becomes_dependency(self):
        report, header, *_ = self.build()
        self.assertEqual(report['body_closed_item_ids'], [208])
        entries = report['items'][0]['entries']
        self.assertIsNotNone(entries['onStateChanged_bool'])
        self.assertIsNone(entries['onStateChanged_i64'])
        self.assertIsNone(entries['onStateChanged_f64'])
        required = report['required_entries']['gd_core_items/Greatsword.gd']
        self.assertIn('onStateChanged_bool', required)
        self.assertNotIn('onStateChanged_i64', required)
        for name in ('bool', 'i64', 'f64'):
            self.assertIn('dispatch_onStateChanged_' + name, header)
        self.assertEqual(header.count('&' + entries['onStateChanged_bool'] + '<Host>'), 1)

    def test_only_selected_int_overload_has_slot_for_int_state(self):
        report, *_ = self.build(self.program('0', 'setState(0)'))
        self.assertEqual(report['body_closed_item_ids'], [208])
        entries = report['items'][0]['entries']
        self.assertIsNone(entries['onStateChanged_bool'])
        self.assertIsNotNone(entries['onStateChanged_i64'])
        self.assertIsNone(entries['onStateChanged_f64'])

    def test_actual_mixed_call_domains_still_reject_instead_of_choosing_initial_tag(self):
        program = self.program('false', 'setState(false)\n\tsetState(0)')
        report, *_ = self.build(program)
        self.assertFalse(report['body_closed_item_ids'])
        self.assertTrue(any('assignment type mismatch' in row['reason'] for row in report['items'][0]['blocked']))

    def test_direct_source_call_compiles_without_creating_an_unused_table_slot(self):
        report, header, *_ = self.build(self.program('false', 'onStateChanged(false)'))
        self.assertEqual(report['body_closed_item_ids'], [208])
        self.assertTrue(all(report['items'][0]['entries'][name] is None for name in (
            'onStateChanged_bool', 'onStateChanged_i64', 'onStateChanged_f64')))
        self.assertTrue(any(row['name'] == 'onStateChanged' for row in report['source_methods']))
        self.assertIn('dispatch_onStateChanged_bool', header)

    def test_missing_metadata_preserves_original_mandatory_roots(self):
        report, *_ = self.build(contract=self.contract(enabled=False))
        self.assertFalse(report['body_closed_item_ids'])
        bad = {row['entry'] for row in report['items'][0]['blocked']}
        self.assertTrue({'onStateChanged_i64', 'onStateChanged_f64'}.issubset(bad))

    def test_dependency_only_does_not_disable_lifecycle_or_relabel_other_signatures(self):
        contract = self.contract()
        contract['entry_points']['onPrepare']['dependency_only'] = True
        with self.assertRaisesRegex(Exception, 'dependency-only roots'):
            C.Compiler(self.program(), contract)
        contract = self.contract()
        contract['entry_points']['onStateChanged_bool']['args'] = ['f64']
        with self.assertRaisesRegex(Exception, 'dependency-only roots'):
            C.Compiler(self.program(), contract)

    def test_direct_host_compile_also_uses_only_its_selected_binding(self):
        compiler = C.Compiler(self.program(), self.contract())
        compiler.compile('gd_core_items/Greatsword.gd', 'gd_core/CoreItem.gd', 'setState', ['bool'], 'void')
        self.assertEqual(set(compiler.required_entries['gd_core_items/Greatsword.gd']), {'onStateChanged_bool'})


if __name__ == '__main__':
    unittest.main()
