"""Exact Bow Int-sequence lowering; pure Python/CPP text, not Native tests."""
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
import source_integer_iteration as P


class SourceIntegerIterationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = F.load_program()
        cls.main = json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        cls.fragment = json.loads(Path(__file__).with_name('source_integer_iteration_contract.json').read_bytes())

    def contract(self):
        cfg = copy.deepcopy(self.main)
        cfg[P.POLICY] = copy.deepcopy(self.fragment[P.POLICY])
        return cfg

    def test_three_actual_callbacks_capture_i64_count_and_keep_roll_once(self):
        c = C.Compiler(self.program, self.contract())
        for owner in P.OWNERS:
            ir = c.compile(owner, owner, P.METHOD, ['damage_result'], 'void')
            # Branches contain (condition,body) tuples in typed IR.
            def find(value):
                if isinstance(value, dict):
                    if value.get('op') == 'for_view': yield value
                    for child in value.values(): yield from find(child)
                elif isinstance(value, (list, tuple)):
                    for child in value: yield from find(child)
            loops = list(find(ir['body']))
            cpp = T.CppEmitter(c.contract).method(ir)
            with self.subTest(owner=owner):
                self.assertEqual(len(loops), 1)
                self.assertEqual(loops[0]['sequence'].type, 'i64')
                self.assertTrue(loops[0]['view']['source_i64_sequence'])
                self.assertIn('for (I64 ', cpp)
                self.assertRegex(cpp, r'const I64 t\d+ = v_attackEffectCount;')
                self.assertEqual(cpp.count('h.rule_roll_double_attack_effect('), 1)
                self.assertNotIn('rule_array_capture(v_attackEffectCount)', cpp)

    def test_signed_snapshot_emitter_keeps_reuse_break_continue_and_one_evaluation(self):
        # Exercise the same emitted IR shape,not admission of another Source
        # callback. This signed comparison is empty at n<=0;all current Bow
        # proofs further constrain n to1/2. No materialized fake Array.
        sequence = T.Value('i64', 'call', [], {'key': 'fixture::count', 'receiver': False,
            'binding': {'args': [], 'result': 'i64', 'cpp': 'h.count_once()'}})
        loop = {'op': 'for_view', 'sequence': sequence, 'name': 'i', 'reuse_local': True,
            'view': {'element': 'i64', 'source_i64_sequence': True},
            'body': [{'op': 'assign', 'target': T.Value('i64', 'local', data='count'),
                      'value': T.Value('i64', 'literal', data=-1)},
                     {'op': 'loop_control', 'kind': 'continue'}, {'op': 'loop_control', 'kind': 'break'}]}
        cpp = '\n'.join(T.CppEmitter({}).statements([loop]))
        self.assertEqual(cpp.count('h.count_once()'), 1)
        self.assertIn('for (I64 ', cpp)
        self.assertNotIn('std::size_t', cpp)
        self.assertIn('v_i = ', cpp)
        self.assertNotIn('I64 v_i = ', cpp)
        self.assertIn('continue;', cpp); self.assertIn('break;', cpp)
        self.assertIn('I64{-1}', cpp)
        self.assertIn('v_count = ', cpp)
        self.assertLess(cpp.index('const I64 '), cpp.index('v_count ='))
        bound = re.search(r'const I64 (t\d+) = (t\d+);', cpp).group(1)
        self.assertRegex(cpp, r'< ' + re.escape(bound) + r';')

    def test_default_off_and_unrelated_integer_nodes_are_not_opened(self):
        cfg = self.contract(); cfg.pop(P.POLICY)
        c = C.Compiler(self.program, cfg)
        with self.assertRaisesRegex(T.Unsupported, 'Source-bound integer-loop opt-in'):
            c.compile(P.OWNERS[0], P.OWNERS[0], P.METHOD, ['damage_result'], 'void')
        owner = 'gd_core_items/Unproved.gd'
        p = F.Program(self.program.parser, {owner: 'extends Reference\nfunc run(n:int):\n\tfor i in n:\n\t\tpass\n'}, {})
        cfg = {'entries': {owner + '::run': {'args': ['i64'], 'result': 'void'}},
               'views': {'i64': {'iteration': 'snapshot_length', 'immutable_elements': True, 'element': 'i64'}}}
        with self.assertRaises(T.Unsupported): T.Lowerer(p, owner, cfg).lower('run')

    def test_missing_duplicate_refs_changed_ast_and_producer_are_rejected(self):
        policy = self.contract()[P.POLICY]
        changes = (
            lambda p: p['frozen_cpp'].pop(),
            lambda p: p['frozen_cpp'].append(copy.deepcopy(p['frozen_cpp'][0])),
            lambda p: p.update(reference_dll_sha256='bad'),
            lambda p: p['loops'][next(iter(p['loops']))].update(loop_ast_sha256='bad'),
            lambda p: p['count_producer'].update(range=[0, 100]),
            lambda p: p['loops'].pop(next(iter(p['loops']))))
        for change in changes:
            cfg = copy.deepcopy(policy); change(cfg)
            with self.subTest(change=change), self.assertRaises(T.Unsupported): P.validate(self.program, cfg)

    def test_clone_wrong_owner_leaf_method_and_non_i64_fail_closed(self):
        c = C.Compiler(self.program, self.contract()); owner = P.OWNERS[0]
        _, node, _, _ = P.source_loop(self.program, owner)
        lowerer = C.SessionLowerer(c, owner, owner); lowerer.current_method = P.METHOD
        sequence = T.Value('i64', 'local', data='attackEffectCount')
        self.assertTrue(P.integer_view(lowerer, node, '$.actual', sequence)['source_i64_sequence'])
        with self.assertRaises(T.Unsupported): P.integer_view(lowerer, copy.deepcopy(node), '$.clone', sequence)
        for typ in ('bool', 'f64', 'item'):
            with self.subTest(typ=typ), self.assertRaises(T.Unsupported):
                P.integer_view(lowerer, node, '$.wrong_tag', T.Value(typ, 'local', data='attackEffectCount'))
        lowerer.leaf = 'gd_core_items/FutureChild.gd'
        with self.assertRaises(T.Unsupported): P.integer_view(lowerer, node, '$.derived', sequence)
        lowerer.leaf = owner; lowerer.current_method = 'other'
        with self.assertRaises(T.Unsupported): P.integer_view(lowerer, node, '$.wrong_method', sequence)

    def test_only_three_actual_bow_targets_are_built(self):
        runtime = json.loads(F.RUNTIME.read_bytes())
        ids = [kind for kind, row in enumerate(runtime['items'].values())
               if row['script'].removeprefix('res://') in P.OWNERS]
        self.assertEqual(len(ids), 3)
        cfg = self.contract(); cfg['target_item_ids'] = ids
        report, cpp = C.build(self.program, cfg)
        self.assertEqual(set(report['body_closed_item_ids']), set(ids),
                         [(row['item_id'], row['blocked']) for row in report['items']])
        self.assertEqual(len(report['items']), 3)
        self.assertEqual(report[P.POLICY], cfg[P.POLICY])
        self.assertFalse(report['native_passed'])
        self.assertIn('for (I64 ', cpp)
        print(json.dumps({'scope': 'three actual Bow Source targets only',
                          'body_closed_item_ids': ids, 'native_passed': False}))


if __name__ == '__main__':
    unittest.main()
