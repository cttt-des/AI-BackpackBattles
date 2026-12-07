"""Frozen CPP trace-region alignment; no Native or full item generation."""
import copy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
import eggscalibur_diagnostic_projection as E


class EggscaliburDiagnosticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = F.load_program()
        cls.fragment = json.loads(Path(__file__).with_name('eggscalibur_diagnostic_projection_contract.json').read_bytes())

    def lowerer(self, cfg=None):
        lowerer = T.Lowerer(self.program, E.OWNER, cfg or copy.deepcopy(self.fragment))
        lowerer.current_method = E.METHOD
        lowerer.leaf = E.OWNER
        lowerer.session = SimpleNamespace()
        return lowerer

    def test_only_three_actual_source_nodes_are_skipped_and_business_nodes_remain(self):
        lowerer = self.lowerer()
        fn, nodes = E.region(self.program)
        self.assertEqual(len(E.validate(self.program, self.fragment[E.POLICY])), 3)
        for node, path in zip(nodes, E.LOWERING_PATHS):
            self.assertTrue(E.skip_statement(lowerer, node, path))
        body = fn.body[1].branches[0][1]
        for index in (0, 1, 5):
            self.assertFalse(E.skip_statement(lowerer, body[index], '$.body[1].branches[0].body[' + str(index) + ']'))
        self.assertEqual(len(lowerer.session.pruned_eggscalibur_diagnostics), 3)

    def test_actual_full_callback_emits_shuffle_then_real_iteration_without_strings(self):
        cfg = json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        cfg.update(copy.deepcopy(self.fragment))
        previous = C.Compiler.skip_source_dead_statement
        def skip(compiler, lowerer, stmt, path):
            return E.skip_statement(lowerer, stmt, path) or previous(compiler, lowerer, stmt, path)
        with mock.patch.object(C.Compiler, 'skip_source_dead_statement', skip):
            compiler = C.Compiler(self.program, cfg)
            ir = compiler.compile(E.OWNER, E.OWNER, E.METHOD, ['damage_result'], 'void')
        cpp = T.CppEmitter(compiler.contract).method(ir)
        self.assertNotIn('_ids', cpp)
        self.assertNotIn('ESHUF', cpp)
        self.assertEqual(len(compiler.pruned_eggscalibur_diagnostics), 3)
        branch = next(stmt for stmt in ir['body'] if stmt['op'] == 'if')['branches'][0][1]
        self.assertEqual([stmt['op'] for stmt in branch], ['let', 'eval', 'for_array'])
        self.assertEqual(branch[1]['value'].data['key'], 'core_rng::shuffleEngine')
        self.assertEqual(branch[2]['body'][0]['value'].data['key'], 'item::doCooldownEffect')
        for method in compiler.order:
            T.CppEmitter(compiler.contract).method(method)

    def test_default_off_unrelated_and_derived_contexts_are_not_pruned(self):
        node = E.region(self.program)[1][0]
        for change in ('off', 'absent', 'other_method', 'derived'):
            lowerer = self.lowerer()
            if change == 'off': lowerer.contract[E.POLICY]['enabled'] = False
            elif change == 'absent': lowerer.contract.pop(E.POLICY)
            elif change == 'other_method': lowerer.current_method = '_readyInit'
            else: lowerer.leaf = 'gd_core_items/Other.gd'
            with self.subTest(change=change):
                self.assertFalse(E.skip_statement(lowerer, node, E.LOWERING_PATHS[0]))

    def test_bad_recipe_cpp_source_and_region_claims_fail_closed(self):
        mutations = [lambda p: p.update(recipe_sha256='bad'), lambda p: p.update(source_universe_sha256='bad'),
                     lambda p: p['postgen_patch'].update(patch_sha256='bad'),
                     lambda p: p['frozen_cpp'][0].update(sha256='bad'),
                     lambda p: p['consumer'].update(method_ast_sha256='bad'),
                     lambda p: p['consumer'].update(statement_ast_sha256=[]),
                     lambda p: p.update(cpp_region_sha256='bad')]
        for mutate in mutations:
            cfg = copy.deepcopy(self.fragment[E.POLICY]);mutate(cfg)
            with self.subTest(mutate=mutate), self.assertRaises(T.Unsupported): E.validate(self.program, cfg)

    def test_wrong_node_path_context_and_cpp_guard_are_rejected(self):
        node = E.region(self.program)[1][0]
        for change in ('path', 'ctx_shadow'):
            lowerer = self.lowerer()
            path = E.LOWERING_PATHS[0]
            if change == 'path': path = '$.not_the_same_statement'
            else: lowerer.locals['ctx'] = 'context'
            with self.subTest(change=change), self.assertRaises(T.Unsupported): E.skip_statement(lowerer, node, path)
        self.assertFalse(E.skip_statement(self.lowerer(), copy.deepcopy(node), E.LOWERING_PATHS[0]))
        cpp = (F.ROOT / E.CALLER).read_text(encoding='utf8')
        with self.assertRaises(T.Unsupported): E.cpp_region(cpp.replace('if (gd::native_trace_diag_enabled(this->f_ctx)) {', 'if (true) {'))


if __name__ == '__main__': unittest.main()
