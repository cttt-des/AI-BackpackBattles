"""Per-Compiler planning preparation equivalence; no Native or whole scan."""
import copy
from pathlib import Path
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import state_layout as S


class LayoutPlanningContextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser = F.load_inputs()[0]

    def fixture(self):
        sources = {'gd_core_items/Base.gd': 'extends Reference\nconst divisor=2\nvar numerator=7\nvar ratio:float=numerator/divisor\n',
                   'gd_core_items/Leaf.gd': 'extends Base\nvar cache\nfunc _readyInit():\n\tcache=ratio\n',
                   'gd_core_items/Other.gd': 'extends Reference\nvar other:bool\n'}
        program = F.Program(self.parser, sources, {})
        owner = 'gd_core_items/Leaf.gd'
        selected = ['gd_core_items/Base.gd::numerator', 'gd_core_items/Base.gd::ratio', owner + '::cache']
        candidates = [{'owner': key.rsplit('::', 1)[0], 'field': key.rsplit('::', 1)[1],
                       'inferred_type': 'i64' if key.endswith('::numerator') else 'f64'} for key in selected]
        contract = {'fields': {'cold::flag': {'type': 'bool', 'storage': 'base', 'field_id': 'Flag'}},
                    'calls': {'builtin::cold': {'args': [], 'result': 'i64', 'cpp': 'h.cold()',
                                              'emits_signals': [], 'metadata': {'scope': ['cold']}}},
                    'entries': {owner + '::_readyInit': {'args': [], 'result': 'void'}}}
        return program, owner, selected, candidates, contract

    def plan(self, fixture, context=None, **kwargs):
        program, owner, selected, candidates, contract = fixture
        defaults = dict(candidates=candidates, contract=contract, context=context)
        defaults.update(kwargs)
        return S.plan_layout(program, {1: owner}, selected, **defaults)

    def proof(self, plan, program, owner):
        contract = dict(plan.contract)
        contract['fields'] = dict(contract.get('fields', {}))
        contract['fields'].update(plan._bindings(owner))
        ready = T.Lowerer(program, owner, contract).lower('_readyInit')
        ready['leaf'] = owner
        return S.prove_ready(plan, owner, ready, [ready], lambda _: None)

    def test_cached_and_uncached_report_initializer_declarations_and_proofs_match(self):
        f = self.fixture()
        context = S.PlanningContext(f[0], f[4])
        plain, cached = self.plan(f), self.plan(f, context)
        old_proof, new_proof = self.proof(plain, f[0], f[1]), self.proof(cached, f[0], f[1])
        self.assertEqual(plain.report(), cached.report())
        self.assertEqual(plain.declarations_cpp(), cached.declarations_cpp())
        self.assertEqual(plain.initialization_cpp(f[1], proofs=old_proof),
                         cached.initialization_cpp(f[1], proofs=new_proof))
        self.assertEqual(old_proof, new_proof)
        self.assertEqual(plain.bindings(f[1], proofs=old_proof), cached.bindings(f[1], proofs=new_proof))
        self.assertIn('numeric::div', cached.initialization_cpp(f[1], proofs=new_proof))
        self.assertIsNone(cached.fields[f[3][-1]['owner'] + '::cache'].initial_value)

    def test_normalization_and_declaration_index_run_once_only_in_context(self):
        f = self.fixture()
        with mock.patch.object(T, 'normalize_contract', wraps=T.normalize_contract) as normalize, \
             mock.patch.object(S, '_declaration_index', wraps=S._declaration_index) as declarations:
            context = S.PlanningContext(f[0], f[4])
            self.plan(f, context)
            S.plan_layout(f[0], {2: 'gd_core_items/Other.gd'}, ['gd_core_items/Other.gd::other'],
                          candidates=[], contract=f[4], context=context)
            self.assertEqual((normalize.call_count, declarations.call_count), (1, 1))
        with mock.patch.object(T, 'normalize_contract', wraps=T.normalize_contract) as normalize:
            self.plan(f)
            self.plan(f)
            self.assertEqual(normalize.call_count, 2) # standalone default remains uncached

    def test_initializer_and_emitter_overlays_do_not_mutate_input_or_shared_rows(self):
        f = self.fixture()
        before = copy.deepcopy(f[4])
        context = S.PlanningContext(f[0], f[4])
        normalized_before = copy.deepcopy(context._normalized_contract)
        plan = self.plan(f, context)
        plan.initialization_cpp(f[1])
        plan.declarations_cpp()
        overlay = S._fields_overlay(plan.contract, {'extra::slot': {'type': 'i64', 'cpp': 'h.extra'}})
        self.assertIsNot(overlay['fields'], plan.contract['fields'])
        self.assertIs(overlay['calls'], plan.contract['calls'])
        self.assertEqual(f[4], before)
        self.assertEqual(context._normalized_contract, normalized_before)
        self.assertNotIn('cpp', f[4]['fields']['cold::flag'])
        self.assertNotIn('extra::slot', plan.contract['fields'])

    def test_candidates_and_hints_are_rechecked_and_failures_are_not_cached(self):
        f = self.fixture()
        context = S.PlanningContext(f[0], f[4])
        good = self.plan(f, context).report()
        candidates = copy.deepcopy(f[3])
        candidates[-1]['conflicting_scalar_types'] = True
        with self.assertRaisesRegex(T.Unsupported, 'conflicting scalar tags'):
            self.plan(f, context, candidates=candidates)
        with self.assertRaisesRegex(T.Unsupported, 'type hint contradicts'):
            self.plan(f, context, type_hints={f[2][-1]: 'i64'})
        with self.assertRaisesRegex(T.Unsupported, 'type/initializer not closed'):
            self.plan(f, context, candidates=[])
        self.assertEqual(self.plan(f, context).report(), good)

    def test_selected_fields_items_and_lineage_remain_per_plan(self):
        f = self.fixture()
        context = S.PlanningContext(f[0], f[4])
        for fields, message in ((['missing::slot'], 'unknown selected fields'),
                                (['gd_core_items/Base.gd::divisor'], 'constant is not mutable'),
                                (['gd_core_items/Other.gd::other'], 'outside registered leaf lineage')):
            with self.subTest(fields=fields), self.assertRaisesRegex(T.Unsupported, message):
                S.plan_layout(f[0], {1: f[1]}, fields, candidates=f[3], contract=f[4], context=context)
        with self.assertRaisesRegex(T.Unsupported, 'invalid registered'):
            S.plan_layout(f[0], {1: 'missing'}, [], candidates=[], contract=f[4], context=context)
        # A prior full plan cannot return stale fields for an empty selection.
        self.plan(f, context)
        empty = S.plan_layout(f[0], {1: f[1]}, [], candidates=[], contract=f[4], context=context)
        self.assertEqual(empty.fields, {})

    def test_context_rejects_other_program_other_contract_and_input_mutation(self):
        f = self.fixture()
        context = S.PlanningContext(f[0], f[4])
        other_program = F.Program(self.parser, dict(f[0].sources), {})
        for program, contract in ((other_program, f[4]), (f[0], copy.deepcopy(f[4]))):
            with self.subTest(program=program is f[0]), self.assertRaisesRegex(T.Unsupported, 'different Program/contract'):
                S.plan_layout(program, {1: f[1]}, f[2], candidates=f[3], contract=contract, context=context)
        f[4]['calls']['builtin::cold']['metadata']['scope'].append('changed')
        with self.assertRaisesRegex(T.Unsupported, 'input contract changed'):
            self.plan(f, context)

    def test_bad_contract_still_validates_and_cannot_publish_failed_context(self):
        f = self.fixture()
        f[4]['fields']['cold::flag']['field_id'] = 'invalid::token'
        with self.assertRaisesRegex(ValueError, 'invalid Field token'):
            S.PlanningContext(f[0], f[4])
        with self.assertRaisesRegex(ValueError, 'invalid Field token'):
            self.plan(f)
        f[4]['fields']['cold::flag']['field_id'] = 'Repaired'
        repaired = S.PlanningContext(f[0], f[4])
        self.assertEqual(self.plan(f).report(), self.plan(f, repaired).report())


if __name__ == '__main__':
    unittest.main()
