"""Exact AcornAce projection: pure generator tests,no Native/whole scan."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
import acorn_ace_policy as A


ORIGINAL_STATEMENTS = C.SessionLowerer.statements


def memory_hook(lowerer, body, path, *, nested=False):
    result = A.lower_statements(lowerer, body, path)
    return result if result is not None else ORIGINAL_STATEMENTS(lowerer, body, path, nested=nested)


class AcornAceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = F.load_program()
        cls.main = json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        cls.fragment = json.loads(Path(__file__).with_name('acorn_ace_contract.json').read_bytes())

    def config(self):
        cfg = copy.deepcopy(self.main)
        cfg[A.POLICY] = copy.deepcopy(self.fragment[A.POLICY])
        return cfg

    def test_actual_ready_retains_five_ordered_book_calls_and_business(self):
        cfg = self.config()
        with patch.object(C.SessionLowerer, 'statements', memory_hook):
            compiler = C.Compiler(self.program, cfg)
            ready = compiler.entry(A.OWNER, '_readyInit')
            prepare = compiler.entry(A.OWNER, 'onPrepare')
            compiler.entry(A.OWNER, 'onAddToInventory')
            compiler.finalize_scalars(A.OWNER)
        body = ready['body']
        self.assertEqual([row['op'] for row in body], ['eval'] * 5 + ['assign', 'assign'])
        lookup_values = [body[i]['value'] for i in (1, 2, 3, 4)] + [body[5]['value']]
        keys = cfg['literal_calls']['ctx.item_book.getDescriptor']['keys']
        for value, name in zip(lookup_values, (*A.READY_NAMES, 'Critwood Staff')):
            self.assertIn('<' + str(keys[name]) + ',', value.data['binding']['cpp'])
        cpp = '\n'.join(T.CppEmitter(compiler.contract).method(ir) for ir in compiler.order)
        self.assertIn('rule_more_change_stamina_factor', cpp)
        self.assertIn('critwoodStaffDescriptor', json.dumps(F.serialize(ready)))
        self.assertFalse(any(any(field in key for field in A.COLD_FIELDS) for key in compiler.scalar_fields[A.OWNER]))
        self.assertFalse(compiler.scalar_plans[A.OWNER].unresolved(A.OWNER, compiler.scalar_proofs[A.OWNER]))
        self.assertEqual(set(compiler.acorn_ace_projection_audit), {'_readyInit', 'onAddToInventory'})

    def test_empty_queue_target_and_no_presence_reader_are_actual_source(self):
        ready, added = A.validate(self.program, self.config())
        target = A.owned(self.program, A.OWNER, 'onAddToInventory_deferred')
        self.assertEqual([type(row).__name__ for row in target.body], ['PassStmt'])
        self.assertEqual(sum(text.count('hasDeferred') for text in self.program.sources.values()), 1)
        with patch.object(C.SessionLowerer, 'statements', memory_hook):
            compiler = C.Compiler(self.program, self.config())
            ir = compiler.entry(A.OWNER, 'onAddToInventory')
        self.assertEqual(ir['body'], [])

    def test_default_off_derived_method_and_copied_body_do_not_project(self):
        compiler = C.Compiler(self.program, self.config())
        lowerer = C.SessionLowerer(compiler, A.OWNER, A.OWNER)
        lowerer.current_method = '_readyInit'
        body = A.owned(self.program, A.OWNER, '_readyInit').body
        self.assertIsNone(A.lower_statements(lowerer, copy.deepcopy(body), '$.body'))
        self.assertIsNone(A.lower_statements(lowerer, body, '$.other'))
        lowerer.leaf = 'gd_core_items/Other.gd'
        self.assertIsNone(A.lower_statements(lowerer, body, '$.body'))
        lowerer.leaf = A.OWNER
        lowerer.contract[A.POLICY]['enabled'] = False
        self.assertIsNone(A.lower_statements(lowerer, body, '$.body'))

    def test_unknown_observers_and_source_runtime_proof_drift_are_rejected(self):
        for change in ('public_cold', 'queue_observer', 'field_reflection', 'runtime_ref', 'source_method'):
            cfg = self.config()
            if change == 'public_cold': cfg['entry_points']['onItemRolled'] = {'args': ['descriptor'], 'result': 'void'}
            elif change == 'queue_observer': cfg['calls']['context::hasDeferred'] = {'args': [], 'result': 'bool'}
            elif change == 'field_reflection': cfg['attributes']['item::affectedDescriptors'] = {'type': 'i64'}
            elif change == 'runtime_ref': cfg[A.POLICY]['refs'][0]['sha256'] = '0' * 64
            else: cfg[A.POLICY]['methods'][A.OWNER + '::onAddToInventory_deferred'] = '0' * 64
            with self.subTest(change=change), self.assertRaises(T.Unsupported): A.validate(self.program, cfg)

    def test_shadow_and_unsupported_cold_reader_do_not_gain_support(self):
        compiler = C.Compiler(self.program, self.config())
        lowerer = C.SessionLowerer(compiler, A.OWNER, A.OWNER)
        lowerer.current_method = '_readyInit'
        lowerer.locals['ctx'] = 'context'
        body = A.owned(self.program, A.OWNER, '_readyInit').body
        with self.assertRaises(T.Unsupported): A.lower_statements(lowerer, body, '$.body')
        with patch.object(C.SessionLowerer, 'statements', memory_hook), self.assertRaises(T.Unsupported):
            C.Compiler(self.program, self.config()).compile(A.OWNER, A.OWNER, 'canAffect_global', ['item'], 'bool')

    def test_only_target_one_is_body_closed_native_remains_unclaimed(self):
        cfg = self.config(); cfg['target_item_ids'] = [1]
        with patch.object(C.SessionLowerer, 'statements', memory_hook): report, cpp = C.build(self.program, cfg)
        self.assertEqual(report['body_closed_item_ids'], [1], report['items'])
        self.assertEqual(len(report['items']), 1)
        self.assertFalse(report['native_passed'])
        self.assertNotIn('collarDescriptors', cpp)
        print(json.dumps({'scope': 'only actual AcornAce1 body/ready closure',
                          'body_closed_item_ids': [1], 'native_passed': False}))


if __name__ == '__main__':
    unittest.main()
