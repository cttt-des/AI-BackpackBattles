"""Pure target414 Source/projection checks;no Native or whole-class scan."""
import copy
import dataclasses
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
import speak_animals_policy as A

ORIGINAL_STATEMENTS = C.SessionLowerer.statements


def memory_hook(lowerer, body, path, *, nested=False):
    result = A.lower_statements(lowerer, body, path)
    return result if result is not None else ORIGINAL_STATEMENTS(lowerer, body, path, nested=nested)


class SpeakAnimalsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = F.load_program()
        cls.main = json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        cls.fragment = json.loads(Path(__file__).with_name('speak_animals_contract.json').read_bytes())

    def config(self):
        cfg = copy.deepcopy(self.main)
        cfg[A.POLICY] = copy.deepcopy(self.fragment[A.POLICY])
        return cfg

    def test_all49_original_book_evaluations_keep_order_after_sales_chance(self):
        with patch.object(C.SessionLowerer, 'statements', memory_hook):
            compiler = C.Compiler(self.program, self.config())
            ready = compiler.entry(A.OWNER, '_readyInit')
            compiler.entry(A.OWNER, 'canAffect')
            effect = compiler.entry(A.OWNER, 'doCooldownEffect')
            compiler.finalize_scalars(A.OWNER)
        self.assertEqual([row['op'] for row in ready['body']], ['eval', 'assign'] + ['eval'] * 49)
        sale = ready['body'][1]
        self.assertEqual(sale['target'].data, A.OWNER + '::salesChance')
        calls = [row['value'] for row in ready['body'][2:]]
        for call, mapping in zip(calls, self.fragment[A.POLICY]['ordered_mappings']):
            self.assertEqual(call.type, 'descriptor')
            self.assertIn('<' + str(mapping['kind']) + ', ' + str(mapping['literal_id']) + '>', call.data['binding']['cpp'])
        cpp = '\n'.join(T.CppEmitter(compiler.contract).method(ir) for ir in compiler.order)
        self.assertEqual(cpp.count('h.template rule_book_descriptor<'), 49)
        self.assertIn('rule_give_double_activation_chance', cpp)
        self.assertIn('rule_activate', cpp)
        self.assertNotIn('petDescriptors', cpp)
        self.assertEqual(compiler.speak_animals_projection_audit['ordered_book_call_count'], 49)
        self.assertFalse(compiler.scalar_plans[A.OWNER].unresolved(A.OWNER, compiler.scalar_proofs[A.OWNER]))
        self.assertIn(A.OWNER + '::petDescriptors', compiler.audit_initializers(A.OWNER))

    def test_registered_and_placeholder_rarity_domains_are_source_bound(self):
        A.validate(self.program, self.config())
        rows = self.fragment[A.POLICY]['ordered_mappings']
        self.assertEqual(len(rows), 49)
        self.assertEqual(len({row['name'] for row in rows}), 49)
        self.assertEqual({row['rarity'] for row in rows}, set(range(5)))
        self.assertEqual({row['release_state'] for row in rows}, {1})
        rarity = self.program.fields(A.DATA)['rarity'][1]
        self.assertEqual((rarity.type_ann, rarity.init.kind, rarity.init.val), ('int', 'int', 0))
        self.assertIn('Book lazy placeholder creation is not assumed inert', self.fragment[A.POLICY]['proof'])

    def test_default_off_foreign_derived_path_and_copy_do_not_project(self):
        compiler = C.Compiler(self.program, self.config())
        lowerer = C.SessionLowerer(compiler, A.OWNER, A.OWNER)
        lowerer.current_method = '_readyInit'
        body = A.owned(self.program, A.OWNER, '_readyInit').body
        self.assertIsNone(A.lower_statements(lowerer, copy.deepcopy(body), '$.body'))
        self.assertIsNone(A.lower_statements(lowerer, body, '$.other'))
        lowerer.current_method = 'doCooldownEffect'
        self.assertIsNone(A.lower_statements(lowerer, body, '$.body'))
        lowerer.current_method = '_readyInit'; lowerer.leaf = 'gd_core_items/Other.gd'
        self.assertIsNone(A.lower_statements(lowerer, body, '$.body'))
        lowerer.leaf = A.OWNER; lowerer.contract.pop(A.POLICY)
        self.assertIsNone(A.lower_statements(lowerer, body, '$.body'))

    def test_cold_observers_binding_mapping_and_source_drift_rejected(self):
        for change in ('public_getter', 'private_call', 'field_reflection', 'mapping', 'frozen', 'book'):
            cfg = self.config()
            if change == 'public_getter': cfg['entry_points']['getRelatedItems'] = {'args': [], 'result': 'descriptor_array'}
            elif change == 'private_call': cfg['calls'][A.OWNER + '::getRelatedItems'] = {'args': [], 'result': 'descriptor_array'}
            elif change == 'field_reflection': cfg['attributes']['item::petDescriptors'] = {'type': 'i64'}
            elif change == 'mapping': cfg[A.POLICY]['ordered_mappings'][0]['kind'] = 0
            elif change == 'frozen': cfg[A.POLICY]['refs'][0]['sha256'] = '0' * 64
            else: cfg['literal_calls']['ctx.item_book.getDescriptor']['keys']['Rat'] = 0
            with self.subTest(change=change), self.assertRaises(T.Unsupported): A.validate(self.program, cfg)

    def test_release_side_effect_shadow_and_cold_getter_remain_closed(self):
        original = A.owned
        bad = dataclasses.replace(original(self.program, A.DATA, 'isReleased'),
                                  body=[original(self.program, A.OWNER, '_readyInit').body[0]])
        def altered(program, owner, name):
            return bad if (owner, name) == (A.DATA, 'isReleased') else original(program, owner, name)
        with patch.object(A, 'owned', altered), self.assertRaises(T.Unsupported): A.shape(self.program)
        compiler = C.Compiler(self.program, self.config())
        lowerer = C.SessionLowerer(compiler, A.OWNER, A.OWNER); lowerer.current_method = '_readyInit'
        lowerer.locals['ctx'] = 'context'
        with self.assertRaises(T.Unsupported):
            A.lower_statements(lowerer, original(self.program, A.OWNER, '_readyInit').body, '$.body')
        with patch.object(C.SessionLowerer, 'statements', memory_hook), self.assertRaises(T.Unsupported):
            C.Compiler(self.program, self.config()).compile(A.OWNER, A.OWNER, 'getRelatedItems', [], 'descriptor_array')

    def test_actual_target414_only_closes_without_native_claim(self):
        cfg = self.config(); cfg['target_item_ids'] = [414]
        with patch.object(C.SessionLowerer, 'statements', memory_hook): report, cpp = C.build(self.program, cfg)
        self.assertEqual(report['body_closed_item_ids'], [414], report['items'])
        self.assertEqual(len(report['items']), 1)
        self.assertFalse(report['native_passed'])
        print(json.dumps({'scope': 'only actual SpeakwithAnimals414 Source closure',
                          'body_closed_item_ids': [414], 'ordered_book_calls': 49, 'native_passed': False}))


if __name__ == '__main__':
    unittest.main()
