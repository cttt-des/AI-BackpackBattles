"""Exact Source/CPP preparation projections; no Native or whole-rule scan."""
import copy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
import exact_preparation_projection as P


class ExactPreparationProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = F.load_program()
        cls.fragment = json.loads(Path(__file__).with_name('exact_preparation_projection_contract.json').read_bytes())
        cls.main = json.loads(Path(__file__).with_name('host_contract.json').read_bytes())

    def config(self):
        cfg = copy.deepcopy(self.main)
        cfg[P.POLICY] = copy.deepcopy(self.fragment[P.POLICY])
        return cfg

    def lowerer(self, owner, method, cfg=None):
        lowerer = T.Lowerer(self.program, owner, cfg or self.config())
        lowerer.current_method, lowerer.leaf = method, owner
        lowerer.session = SimpleNamespace()
        return lowerer

    def emit(self, owner, methods):
        compiler = C.Compiler(self.program, self.config())
        entries = {method: compiler.entry(owner, method) for method in methods}
        compiler.finalize_scalars(owner)
        cpp = '\n'.join(T.CppEmitter(compiler.contract).method(ir) for ir in compiler.order)
        return compiler, entries, cpp

    def test_only_nine_original_nodes_are_skipped_business_nodes_remain(self):
        validated = P.validate(self.program, self.fragment[P.POLICY], self.config())
        self.assertEqual(sum(map(len, validated.values())), 9)
        for (owner, method), (indices, _) in P.ROWS.items():
            lowerer = self.lowerer(owner, method)
            for index, stmt in enumerate(P.owned(self.program, owner, method).body):
                with self.subTest(owner=owner, index=index):
                    self.assertEqual(P.skip_statement(lowerer, stmt, '$.body[' + str(index) + ']'), index in indices)
            self.assertEqual(len(lowerer.session.pruned_exact_preparation_nodes), len(indices))

    def test_shaman_real_ready_and_combat_keep_scalar_coercion_and_method_presence(self):
        compiler, entries, cpp = self.emit(P.SHAMAN, ('_readyInit', 'onCombatStart', 'doCooldownEffect'))
        self.assertEqual(len(compiler.pruned_exact_preparation_nodes), 1)
        self.assertIn(P.SHAMAN + '::runes', compiler.audit_initializers(P.SHAMAN))
        self.assertNotIn(P.SHAMAN + '::runes', compiler.scalar_fields.get(P.SHAMAN, set()))
        self.assertIsNotNone(self.program.method(P.SHAMAN, 'getGatedDescriptor'))
        self.assertIn('rule_give_random_buffs', cpp)
        self.assertIn('luckNeeded', cpp)
        self.assertNotIn('Tiger Rune', cpp)
        self.assertFalse(compiler.scalar_plans[P.SHAMAN].unresolved(P.SHAMAN, compiler.scalar_proofs[P.SHAMAN]))
        with self.assertRaises(T.Unsupported):
            C.Compiler(self.program, self.config()).compile(P.SHAMAN, P.SHAMAN, 'getGatedDescriptor', ['i64'], 'descriptor')

    def test_echo_keeps_real_array_alias_math_shuffle_speed_and_pop_business(self):
        compiler, entries, cpp = self.emit(P.ECHO, ('onPrepare', '_readyInit', 'doCooldownEffect'))
        self.assertEqual(len(compiler.pruned_exact_preparation_nodes), 4)
        body = entries['onPrepare']['body']
        self.assertEqual([s['op'] for s in body], ['assign', 'eval', 'eval'])
        self.assertEqual(body[1]['value'].data['key'], 'core_rng::shuffleEngine')
        self.assertNotIn('v__aft', cpp)
        self.assertNotIn('trace_diag', cpp)
        self.assertIn('rule_item_array_pop_back', cpp)
        self.assertIn('rule_trait_repeat_combat_start', cpp)
        self.assertIn('h.add_speed(', cpp)

    def test_pest_keeps_later_getter_and_two_live_index_reads_after_sync_callbacks(self):
        compiler = C.Compiler(self.program, self.config())
        ir = compiler.compile(P.PEST, P.PEST, 'onOpponentHeal', ['f64', 'event'], 'void')
        compiler.entry(P.PEST, 'onPrepare')
        compiler.entry(P.PEST, '_readyInit')
        compiler.finalize_scalars(P.PEST)
        cpp = '\n'.join(T.CppEmitter(compiler.contract).method(row) for row in compiler.order)
        self.assertEqual(len(compiler.pruned_exact_preparation_nodes), 4)
        self.assertEqual([s['op'] for s in ir['body']], ['let', 'let', 'if', 'eval', 'eval', 'let', 'if', 'eval'])
        branch = ir['body'][6]['branches'][0][1]
        self.assertEqual(len(branch), 2)
        self.assertEqual(branch[0]['value'].children[0].data['key'], 'item_array::indexed')
        self.assertEqual(branch[1]['value'].children[0].data['key'], 'item_array::indexed')
        self.assertNotIn('_aff_names', cpp)
        self.assertNotIn('trace_diag', cpp)
        self.assertIn('rule_external_trigger_potion', cpp)

    def test_default_off_foreign_node_shadow_and_path_do_not_open_projection(self):
        owner, method = P.ECHO, 'onPrepare'
        node = P.owned(self.program, owner, method).body[1]
        for change in ('off', 'absent', 'other_method', 'derived', 'foreign_node'):
            lowerer = self.lowerer(owner, method)
            actual = node
            if change == 'off': lowerer.contract[P.POLICY]['enabled'] = False
            elif change == 'absent': lowerer.contract.pop(P.POLICY)
            elif change == 'other_method': lowerer.current_method = '_readyInit'
            elif change == 'derived': lowerer.leaf = 'gd_core_items/Other.gd'
            else: actual = copy.deepcopy(node)
            with self.subTest(change=change): self.assertFalse(P.skip_statement(lowerer, actual, '$.body[1]'))
        for change in ('path', 'ctx_shadow', 'ctx_field_owner'):
            lowerer = self.lowerer(owner, method)
            path = '$.body[1]'
            if change == 'path': path = '$.wrong'
            elif change == 'ctx_shadow': lowerer.locals['ctx'] = 'context'
            else: lowerer.fields['ctx'] = (owner, lowerer.fields['ctx'][1])
            with self.subTest(change=change), self.assertRaises(T.Unsupported): P.skip_statement(lowerer, node, path)
        for name in ('pooled', 'runes'):
            lowerer = self.lowerer(P.SHAMAN, '_readyInit');lowerer.locals[name] = 'bool'
            with self.subTest(name=name), self.assertRaises(T.Unsupported):
                P.skip_statement(lowerer, P.owned(self.program, P.SHAMAN, '_readyInit').body[2], '$.body[2]')

    def test_changed_source_cpp_evidence_and_new_cold_getter_routes_fail_closed(self):
        key = P.ECHO + '::onPrepare'
        mutations = [lambda p: p.update(source_universe_sha256='bad'),
                     lambda p: p['false_trace_evidence'].update(sha256='bad'),
                     lambda p: p['shaman_private_state'].update(class_ast_sha256='bad'),
                     lambda p: p['entries'][key].update(method_ast_sha256='bad'),
                     lambda p: p['entries'][key].update(statement_ast_sha256=[]),
                     lambda p: p['entries'][key]['cpp'].update(function_sha256='bad')]
        for mutate in mutations:
            cfg = self.config();mutate(cfg[P.POLICY])
            with self.subTest(mutate=mutate), self.assertRaises(T.Unsupported): P.validate(self.program, cfg[P.POLICY], cfg)
        for change in ('entry', 'external_call'):
            cfg = self.config()
            if change == 'entry': cfg['entry_points']['cold'] = {'method': 'getRelatedItems'}
            else: cfg['calls']['item::getGatedDescriptor'] = {}
            with self.subTest(change=change), self.assertRaises(T.Unsupported): P.validate(self.program, cfg[P.POLICY], cfg)


if __name__ == '__main__': unittest.main()
