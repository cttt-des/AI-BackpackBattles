"""Two exact descriptor cache Source proofs; primitive Native tests belong to ROOT."""
import copy
import json
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
import state_layout as S
import descriptor_collection_policy as D


class DescriptorCollectionPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = F.load_program()
        cls.main = json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        cls.fragment = json.loads(Path(__file__).with_name('descriptor_collection_policy_contract.json').read_bytes())

    def config(self):
        cfg = copy.deepcopy(self.main)
        cfg[D.POLICY] = copy.deepcopy(self.fragment[D.POLICY])
        cfg['cpp_includes'] = list(dict.fromkeys(cfg.get('cpp_includes', []) + ['descriptor_collections.hpp']))
        return cfg

    def test_two_actual_ready_bodies_null_birth_eval_order_and_actual_prefix(self):
        c = C.Compiler(self.program, self.config())
        for key, family in D.FIELDS.items():
            owner = key.rsplit('::', 1)[0]
            ir = c.entry(owner, '_readyInit')
            cpp = T.CppEmitter(c.contract).method(ir)
            field = c.scalar_plans[owner].fields[key]
            initial = c.scalar_plans[owner].initialization_cpp(owner)
            self.assertEqual((field.type, field.initial_kind, field.initial_value.op),
                             (family, 'Null', 'descriptor_collection_null'))
            self.assertNotIn('rule_descriptor_' + ('array' if family == 'descriptor_array' else 'set') + '_empty()', initial)
            factory = 'h.rule_descriptor_array_empty()' if family == 'descriptor_array' else 'h.rule_descriptor_set_empty()'
            append = 'h.rule_descriptor_array_append(' if family == 'descriptor_array' else 'h.rule_descriptor_set_insert('
            self.assertEqual(cpp.count(factory), 1)
            self.assertEqual(cpp.count(append), len(D.NAMES[family]))
            calls = [match.start() for match in re.finditer(r'h\.template rule_book_descriptor<', cpp)]
            self.assertEqual(len(calls), len(D.NAMES[family]))
            self.assertLess(max(calls), cpp.index(factory))
            self.assertIn('#include "descriptor_collections.hpp"', c.scalar_plans[owner].declarations_cpp())
            self.assertEqual(c.scalar_plans[owner].allocate_actual([0, 0])['initialized_objects'], 2)

    def test_actual_bag_reader_uses_descriptor_first_set_second_without_relookup(self):
        cfg = self.config(); c = C.Compiler(self.program, cfg)
        owner = 'gd_core_items/Exclusive/Bagtacular.gd'
        ir = c.compile(owner, owner, 'canAffect_global', ['item'], 'bool')
        cpp = T.CppEmitter(c.contract).method(ir)
        self.assertIn('h.rule_descriptor_set_membership(', cpp)
        self.assertIn('h.rule_item_descriptor(', cpp)
        self.assertNotIn('rule_book_descriptor<', cpp)
        self.assertNotIn('rule_descriptor_set_empty()', cpp)
        value = ir['body'][-1]['value']
        self.assertEqual([v.type for v in value.children], ['descriptor_set', 'descriptor'])
        self.assertEqual(T.evaluation_indices(value), [1, 0])
        self.assertEqual(value.data['binding']['cpp'], 'h.rule_descriptor_set_membership({arg0}, {recv})')

    def test_family_is_not_item_int_dict_or_generic_view_and_default_off_rejects(self):
        self.assertNotIn('descriptor_array', T.ARRAY_FAMILIES)
        self.assertNotIn('descriptor_set', T.DICT_FAMILIES)
        self.assertFalse(T.DESCRIPTOR_COLLECTION_TYPES & T.NUMERIC)
        self.assertFalse(T.DESCRIPTOR_COLLECTION_TYPES & T.IDENTITIES.keys())
        for family in D.TYPES:
            with self.assertRaises(T.Unsupported): T.cpp_type({}, family)
        cfg = self.config(); cfg.pop(D.POLICY)
        key = next(iter(D.FIELDS)); owner = key.rsplit('::', 1)[0]
        with self.assertRaises(T.Unsupported):
            S.plan_layout(self.program, {0: owner}, {key}, type_hints={key: D.FIELDS[key]}, contract=cfg)
        for mutate in (
            lambda c: c['calls'].update({'unsafe::escape': {'args': ['descriptor_array'], 'result': 'void', 'cpp': 'h.escape({arg0})'}}),
            lambda c: c['entry_points'].update(unsafe={'args': ['descriptor_set'], 'result': 'void'}),
            lambda c: c['fields'].update({'foreign::cache': {'type': 'descriptor_array', 'cpp': 'h.foreign()'}}),
            lambda c: c['views'].update(descriptor_set={'cpp': 'arrays::IntArray'})):
            cfg = self.config(); mutate(cfg)
            with self.assertRaises(T.Unsupported): D.require_schema(cfg)

    def test_refs_source_literal_mapping_and_unknown_writers_are_locked(self):
        for mutate in (
            lambda p: p['refs'].pop(),
            lambda p: p['refs'].append(copy.deepcopy(p['refs'][0])),
            lambda p: p.update(literal_ids_sha256='bad'),
            lambda p: p['fields'][next(iter(p['fields']))].update(field_ast_sha256='bad'),
            lambda p: p['fields'][next(iter(p['fields']))]['writers'].update({'foreign::write': {}})):
            cfg = self.config(); mutate(cfg[D.POLICY])
            with self.assertRaises(T.Unsupported): D.validate(self.program, cfg)
        owner = 'gd_core_items/Exclusive/Bagtacular.gd'
        fn = self.program.method(owner, '_readyInit')[1]
        original = fn.body
        try:
            fn.body = list(original) + [copy.deepcopy(original[1])]
            with self.assertRaises(T.Unsupported): D.validate(self.program, self.config())
        finally:
            fn.body = original

    def test_clone_wrong_type_and_return_escape_reject_but_ref_alias_is_plain_copy(self):
        c = C.Compiler(self.program, self.config())
        key = next(iter(D.FIELDS)); owner = key.rsplit('::', 1)[0]
        _, write, _, _, _ = D.field_facts(self.program, key, D.FIELDS[key])
        lowerer = C.SessionLowerer(c, owner, owner); lowerer.current_method = '_readyInit'
        with self.assertRaises(T.Unsupported): D.require_writer(lowerer, copy.deepcopy(write), key, '$.clone')
        with self.assertRaises(T.Unsupported): lowerer.expr(copy.deepcopy(write.val), '$.foreign_literal')
        with self.assertRaisesRegex(T.Unsupported, 'collection escape'):
            c.compile(owner, owner, 'getRelatedItems', [])
        alias = {'op': 'assign', 'target': T.Value('descriptor_array', 'local', data='alias'),
                 'value': T.Value('descriptor_array', 'local', data='original')}
        cpp = '\n'.join(T.CppEmitter(self.config()).statements([alias]))
        self.assertNotIn('empty(', cpp); self.assertNotIn('append(', cpp)
        self.assertIn('v_alias = ', cpp)

    def test_two_actual_kinds_ready_proofs_and_source_closure_only(self):
        cfg = self.config(); cfg['target_item_ids'] = [31, 246]
        report, cpp = C.build(self.program, cfg)
        self.assertEqual(set(report['body_closed_item_ids']), {31, 246},
                         [(row['item_id'], row['blocked']) for row in report['items']])
        self.assertEqual(len(report['items']), 2)
        self.assertFalse(report['native_passed'])
        self.assertIn('descriptor_collection_literal', json.dumps(F.serialize(report['methods'])))
        # canAffect_global has no Native CABI caller;the separate actual helper
        # test above proves its original Bool body without inventing a table.
        self.assertTrue('rule_descriptor_set_empty' in cpp, 'actual ready Set construction missing')
        self.assertIn('rule_descriptor_array_empty', cpp)
        for key in D.FIELDS:
            self.assertTrue(report['scalar_leaf_proofs'][key.rsplit('::', 1)[0]])
        print(json.dumps({'scope': 'two exact descriptor cache Source kinds',
                          'body_closed_item_ids': [31, 246], 'native_passed': False,
                          'private_observer_checked': False}))


if __name__ == '__main__':
    unittest.main()
