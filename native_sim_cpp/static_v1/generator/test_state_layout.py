"""Pure scalar-layout checks; no C++ compiler, DLL load or battle execution."""
import json
from pathlib import Path
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import state_layout as S
import typed_pass as T
import compile_rules as C


class ScalarLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser, cls.sources, cls.identities = F.load_inputs()

    def program(self, files):
        return F.Program(self.parser, {'gd_core_items/' + key + '.gd': text for key, text in files.items()}, {})

    def plan(self, program, items, fields, **kwargs):
        return S.plan_layout(program, {kind: 'gd_core_items/' + leaf + '.gd' for kind, leaf in items.items()},
                             fields, candidates=T.field_candidates(program), **kwargs)

    @staticmethod
    def proofs(plan):
        # External proof plumbing only: these strings do not assert a real
        # compiled lifecycle/battle has been accepted by this component test.
        return {row.key: 'synthetic component supplied closure evidence' for row in plan.obligations()}

    def test_annotated_defaults_match_source_kinds(self):
        p = self.program({'Leaf': 'extends Reference\nvar i: int\nvar f: float\nvar b: bool\n'})
        keys = ['gd_core_items/Leaf.gd::' + x for x in ('i', 'f', 'b')]
        plan = self.plan(p, {1: 'Leaf'}, keys)
        self.assertEqual([plan.fields[k].initial_kind for k in keys], ['Int', 'Float', 'Bool'])
        self.assertEqual([plan.fields[k].initial_value.data for k in keys], [0, 0.0, False])
        self.assertFalse(plan.unresolved())
        self.assertEqual(plan.fields[keys[1]].type, 'f64')

    def test_explicit_initializers_remain_runtime_scalar_operations(self):
        p = self.program({'Leaf': 'extends Reference\nvar i = 7 / 2\nvar f: float = 3\nvar z = -0.0\n'})
        keys = ['gd_core_items/Leaf.gd::' + x for x in ('i', 'f', 'z')]
        plan = self.plan(p, {1: 'Leaf'}, keys)
        self.assertEqual(plan.fields[keys[0]].type, 'i64')
        self.assertEqual(plan.fields[keys[0]].initial_value.op, 'binary')
        self.assertEqual(plan.fields[keys[1]].initial_value.op, 'cast')
        cpp = plan.initialization_cpp('gd_core_items/Leaf.gd')
        self.assertIn('numeric::div', cpp)
        self.assertIn('numeric::as_float', cpp)
        self.assertIn('numeric::neg', cpp)
        self.assertNotIn('gd::', cpp)

    def test_scalar_const_is_not_allocated_or_replaced_by_a_getter(self):
        p = self.program({'Leaf': 'extends Reference\nconst amount: float = 2\nvar cache = amount * 3.0\n'})
        key = 'gd_core_items/Leaf.gd::cache'
        plan = self.plan(p, {1: 'Leaf'}, [key])
        self.assertEqual(plan.fields[key].type, 'f64')
        self.assertNotIn('amount', plan.declarations_cpp())
        binding = plan.bindings('gd_core_items/Leaf.gd', proofs=self.proofs(plan))[key]['cpp']
        self.assertIn('.cache', binding)
        self.assertNotIn('param', binding)

    def test_null_until_ready_requires_two_distinct_proofs(self):
        p = self.program({'Leaf': 'extends Reference\nvar cache\nfunc _readyInit():\n\tcache = 1.0\n'})
        key = 'gd_core_items/Leaf.gd::cache'
        plan = self.plan(p, {1: 'Leaf'}, [key])
        self.assertEqual(plan.fields[key].initial_kind, 'Null')
        self.assertIsNone(plan.fields[key].initial_value)
        self.assertEqual({o.kind for o in plan.obligations()}, {'initialized_before_read', 'write_type_closed'})
        self.assertEqual(plan.initialization_cpp('gd_core_items/Leaf.gd'), '')
        with self.assertRaisesRegex(T.Unsupported, 'unproved'):
            plan.bindings('gd_core_items/Leaf.gd')
        with self.assertRaisesRegex(T.Unsupported, 'write_type_closed'):
            plan.bindings('gd_core_items/Leaf.gd', proofs={S.proof_key(key, 'initialized_before_read'): 'ready'})
        self.assertIn(key, plan.bindings('gd_core_items/Leaf.gd', proofs=self.proofs(plan)))

    def test_explicit_null_with_numeric_annotation_is_source_coerced_zero(self):
        p = self.program({'Leaf': 'extends Reference\nvar cache: float = null\n'})
        key = 'gd_core_items/Leaf.gd::cache'
        plan = self.plan(p, {1: 'Leaf'}, [key])
        self.assertEqual(plan.fields[key].initial_kind, 'Float')
        self.assertEqual(plan.fields[key].initial_value.data, 0.0)
        self.assertFalse(plan.obligations())

    def test_unknown_container_and_tag_conflicts_are_not_f64(self):
        for text in ('var cache\n', 'var cache = []\n', 'var cache: String = "x"\n',
                     'var cache = 1\nfunc _readyInit():\n\tcache = 2.0\n'):
            p = self.program({'Leaf': 'extends Reference\n' + text})
            with self.subTest(text=text), self.assertRaises(T.Unsupported):
                self.plan(p, {1: 'Leaf'}, ['gd_core_items/Leaf.gd::cache'])

    def test_type_hint_cannot_override_an_existing_source_tag(self):
        p = self.program({'Leaf': 'extends Reference\nvar cache: int\n'})
        key = 'gd_core_items/Leaf.gd::cache'
        with self.assertRaisesRegex(T.Unsupported, 'contradicts'):
            self.plan(p, {1: 'Leaf'}, [key], type_hints={key: 'f64'})

    def test_most_derived_composite_accepts_parent_child_scalar_states(self):
        p = self.program({'Base': 'extends Reference\nvar first: int\n',
                          'Child': 'extends Base\nvar second: float\n', 'Empty': 'extends Reference\n'})
        a, b = 'gd_core_items/Base.gd::first', 'gd_core_items/Child.gd::second'
        plan = self.plan(p, {1: 'Base', 2: 'Child', 3: 'Child', 4: 'Empty'}, [a, b])
        child = plan.leaves['gd_core_items/Child.gd']
        self.assertEqual(child.fields, (a, b))
        self.assertEqual(child.kinds, (2, 3))
        self.assertEqual(plan.allocate_actual([2, 1, 3, 4, 2]), {
            'local_slots': [0, 0, 1, S.NO_LAYOUT, 2],
            'actual_counts': {'gd_core_items/Child.gd': 3, 'gd_core_items/Base.gd': 1}, 'initialized_objects': 4})
        cpp = plan.declarations_cpp()
        self.assertIn('struct ' + child.composite + ' : ' + plan.fields[a].state + ', ' + plan.fields[b].state, cpp)
        self.assertIn('reset(counts[group])', cpp)
        self.assertNotIn('pool_0.reset(actual_kinds.size())', cpp)
        self.assertNotIn('strcmp', cpp)
        binding = plan.bindings(child.leaf)[a]['cpp']
        self.assertIn(child.tag, binding)
        self.assertNotIn('switch', binding)

    def test_qualified_shadowed_fields_keep_separate_slots(self):
        p = self.program({'Base': 'extends Reference\nvar value: int = 1\n',
                          'Child': 'extends Base\nvar value: float = 2.0\n'})
        a, b = 'gd_core_items/Base.gd::value', 'gd_core_items/Child.gd::value'
        plan = self.plan(p, {1: 'Child'}, [a, b])
        self.assertEqual(p.fields('gd_core_items/Child.gd')['value'][0], 'gd_core_items/Child.gd')
        self.assertEqual(len(plan.leaves['gd_core_items/Child.gd'].fields), 2)
        self.assertNotEqual(plan.fields[a].state, plan.fields[b].state)
        self.assertEqual((plan.fields[a].type, plan.fields[b].type), ('i64', 'f64'))

    def test_initializer_base_then_own_declaration_order(self):
        p = self.program({'Base': 'extends Reference\nvar first: int = 3\nvar second: float = float(first)\n',
                          'Child': 'extends Base\nvar third = second + 1.0\n'})
        keys = ['gd_core_items/Base.gd::first', 'gd_core_items/Base.gd::second', 'gd_core_items/Child.gd::third']
        plan = self.plan(p, {1: 'Child'}, reversed(keys))
        self.assertEqual(plan.leaves['gd_core_items/Child.gd'].fields, tuple(keys))
        cpp = plan.initialization_cpp('gd_core_items/Child.gd')
        self.assertLess(cpp.index('.first ='), cpp.index('.second ='))
        self.assertLess(cpp.index('.second ='), cpp.index('.third ='))

    def test_forward_or_null_field_reads_are_not_assumed_zero(self):
        p = self.program({'Leaf': 'extends Reference\nvar first = second\nvar second: int = 3\n'})
        with self.assertRaisesRegex(T.Unsupported, 'uninitialized/Null'):
            self.plan(p, {1: 'Leaf'}, ['gd_core_items/Leaf.gd::first', 'gd_core_items/Leaf.gd::second'])
        p = self.program({'Leaf': 'extends Reference\nvar first\nvar second = first + 1\n'})
        with self.assertRaisesRegex(T.Unsupported, 'uninitialized/Null'):
            self.plan(p, {1: 'Leaf'}, ['gd_core_items/Leaf.gd::first', 'gd_core_items/Leaf.gd::second'],
                      type_hints={'gd_core_items/Leaf.gd::first': 'i64'})

    def test_initializer_parameter_is_once_only_and_phase_must_be_proved(self):
        p = self.program({'Leaf': 'extends Reference\nvar cache = getP1()\n'})
        key = 'gd_core_items/Leaf.gd::cache'
        plan = self.plan(p, {1: 'Leaf'}, [key], contract={'param_pos': 'h.template param_index<{index}>(self)'})
        with self.assertRaisesRegex(T.Unsupported, 'phase unproved'):
            plan.initialization_cpp('gd_core_items/Leaf.gd')
        cpp = plan.initialization_cpp('gd_core_items/Leaf.gd', proofs=self.proofs(plan))
        self.assertEqual(cpp.count('param_index'), 1)
        binding = plan.bindings('gd_core_items/Leaf.gd', proofs=self.proofs(plan))[key]['cpp']
        self.assertNotIn('param_index', binding)

    def test_actual_goobert_inheritance_and_cache_fields(self):
        names = ['gd_core/CoreItem.gd', 'gd_core_items/Item.gd', 'gd_core_items/Goobert.gd',
                 'gd_core_items/BloodGoobert.gd', 'gd_core_items/Exclusive/SewingCase.gd', 'gd_core_items/Bag.gd']
        p = F.Program(self.parser, {name: self.sources[name] for name in names}, self.identities)
        keys = ['gd_core_items/Goobert.gd::activations', 'gd_core_items/Goobert.gd::activationsToTrigger',
                'gd_core_items/BloodGoobert.gd::dam', 'gd_core_items/BloodGoobert.gd::vampirism',
                'gd_core_items/Exclusive/SewingCase.gd::bonusSpeed']
        plan = S.plan_layout(p, {1: 'gd_core_items/Goobert.gd', 2: 'gd_core_items/BloodGoobert.gd',
                                 3: 'gd_core_items/Exclusive/SewingCase.gd'}, keys, candidates=T.field_candidates(p))
        self.assertEqual(plan.fields[keys[0]].initial_kind, 'Int')
        # Frozen shard_14.cpp:1538 explicitly int(getP("vampirism")); the
        # other three values retain the Float result, not a blanket JSON type.
        self.assertEqual([plan.fields[key].type for key in keys[1:]], ['f64', 'f64', 'i64', 'f64'])
        self.assertTrue(all(plan.fields[key].initial_kind == 'Null' for key in keys[1:]))
        self.assertEqual(plan.leaves['gd_core_items/BloodGoobert.gd'].fields, tuple(keys[:4]))
        self.assertEqual(plan.report()['native_passed'], 0)
        json.dumps(plan.report(), allow_nan=False)

    def test_empty_and_unknown_active_kinds(self):
        p = self.program({'Empty': 'extends Reference\n'})
        plan = self.plan(p, {3: 'Empty'}, [])
        self.assertEqual(plan.allocate_actual([])['initialized_objects'], 0)
        self.assertEqual(plan.allocate_actual([3, 3])['local_slots'], [S.NO_LAYOUT, S.NO_LAYOUT])
        with self.assertRaisesRegex(T.Unsupported, 'unknown active kind'):
            plan.allocate_actual([2])

    def compiler(self, program, leaf='Leaf', extra=None):
        contract = {'entry_points': {'_readyInit': {'args': [], 'result': 'void'},
                                    'invoke': {'args': [], 'result': 'f64'}}}
        if extra:
            contract.update(extra)
        compiler = C.Compiler(program, contract)
        owner = 'gd_core_items/' + leaf + '.gd'
        for entry in contract['entry_points']:
            compiler.entry(owner, entry)
        return compiler, owner

    def test_compiler_automatically_uses_cache_slot_and_proves_ready(self):
        p = self.program({'Leaf': 'extends Reference\nvar cache\nfunc _readyInit():\n\tcache = 3.0\nfunc invoke() -> float:\n\treturn cache\n'})
        compiler, leaf = self.compiler(p)
        compiler.finalize_scalars(leaf)
        plan = compiler.scalar_plans[leaf]
        binding = plan.bindings(leaf, proofs=compiler.scalar_proofs[leaf])['gd_core_items/Leaf.gd::cache']
        self.assertIn('scalar_rule<generated::', binding['cpp'])
        self.assertFalse(plan.unresolved(leaf, compiler.scalar_proofs[leaf]))
        ir = compiler.entry(leaf, 'invoke')
        self.assertIn('.cache', T.CppEmitter(compiler.contract).method(ir))

    def test_compiler_reuses_layout_only_for_identical_successful_field_set(self):
        p = self.program({'Leaf': 'extends Reference\nvar first: float\nvar second: int\nvar bad = {}\n'})
        compiler = C.Compiler(p, {})
        leaf = 'gd_core_items/Leaf.gd'
        first, second, bad = (leaf + '::' + name for name in ('first', 'second', 'bad'))
        with mock.patch.object(S, 'plan_layout', wraps=S.plan_layout) as planned:
            initial = compiler.scalar_binding(leaf, first)
            self.assertEqual(compiler.scalar_binding(leaf, first), initial)
            self.assertEqual(planned.call_count, 1)
            compiler.scalar_binding(leaf, second)
            self.assertEqual(compiler.scalar_binding(leaf, first), initial)
            self.assertEqual(planned.call_count, 2)
            with self.assertRaises(T.Unsupported):
                compiler.scalar_binding(leaf, bad)
            # selected now contains a failed new field; an old successful plan
            # must never bypass that failure, even when requesting first again.
            with self.assertRaises(T.Unsupported):
                compiler.scalar_binding(leaf, first)
            self.assertEqual(planned.call_count, 4)

    def test_compiler_layout_cache_is_per_leaf_and_compiler(self):
        p = self.program({'Base': 'extends Reference\nvar value: float\n',
                          'Left': 'extends Base\n', 'Right': 'extends Base\n'})
        key = 'gd_core_items/Base.gd::value'
        compiler = C.Compiler(p, {})
        with mock.patch.object(S, 'plan_layout', wraps=S.plan_layout) as planned:
            left = compiler.scalar_binding('gd_core_items/Left.gd', key)
            right = compiler.scalar_binding('gd_core_items/Right.gd', key)
            self.assertNotEqual(left['cpp'], right['cpp'])
            self.assertEqual(compiler.scalar_binding('gd_core_items/Left.gd', key), left)
            self.assertEqual(C.Compiler(p, {}).scalar_binding('gd_core_items/Left.gd', key), left)
            self.assertEqual(planned.call_count, 3)

    def test_leaf_candidate_scope_excludes_siblings_but_keeps_ancestor_writes(self):
        p = self.program({'Base': 'extends Reference\nvar cache\nfunc _readyInit():\n\tcache = 1\n',
                          'Good': 'extends Base\n',
                          'Mixed': 'extends Base\nfunc changed():\n\tcache = 2.0\n'})
        key = 'gd_core_items/Base.gd::cache'
        global_row = next(row for row in T.field_candidates(p) if row['field'] == 'cache')
        self.assertTrue(global_row['conflicting_scalar_types'])
        for order in (('Good', 'Mixed'), ('Mixed', 'Good')):
            compiler = C.Compiler(p, {})
            for name in order:
                leaf = 'gd_core_items/' + name + '.gd'
                if name == 'Mixed':
                    with self.assertRaisesRegex(T.Unsupported, 'conflicting scalar tags'):
                        compiler.scalar_binding(leaf, key)
                else:
                    compiler.scalar_binding(leaf, key)
                    self.assertEqual(compiler.scalar_plans[leaf].fields[key].type, 'i64')
            self.assertEqual(compiler.scalar_plans['gd_core_items/Good.gd'].fields[key].initial_kind, 'Null')

    def test_scoped_candidates_do_not_mutate_contract_or_hide_unknown_writes(self):
        p = self.program({'Base': 'extends Reference\nvar cache\nfunc _readyInit():\n\tcache = 1\n',
                          'Child': 'extends Base\nfunc changed():\n\tcache = unknown_factory()\n'})
        contract = {'fields': {'some::value': {'type': 'i64', 'cpp': 'h.value()'}}}
        before = json.dumps(contract, sort_keys=True)
        T.field_candidates(p, contract=contract, owner_scope=p.lineage('gd_core_items/Child.gd'))
        self.assertEqual(json.dumps(contract, sort_keys=True), before)
        compiler = C.Compiler(p, {'entry_points': {'changed': {'args': [], 'result': 'void'}}})
        with self.assertRaises(T.Unsupported):
            compiler.entry('gd_core_items/Child.gd', 'changed')

    def test_closed_leaf_merge_ignores_rejected_sibling_and_rechecks_null_proof(self):
        p = self.program({'Base': 'extends Reference\nvar cache\nfunc _readyInit():\n\tcache = 1\n',
                          'Good': 'extends Base\n',
                          'Mixed': 'extends Base\nfunc changed():\n\tcache = 2.0\n'})
        key = 'gd_core_items/Base.gd::cache'
        plans = {leaf: S.plan_layout(p, {0: leaf}, [key], candidates=T.field_candidates(p, owner_scope=p.lineage(leaf)))
                 for leaf in ('gd_core_items/Base.gd', 'gd_core_items/Good.gd')}
        merged = S.merge_leaf_candidates(plans, set(plans))
        self.assertEqual(merged[0]['types'], ['i64'])
        final = S.plan_layout(p, {1: 'gd_core_items/Base.gd', 2: 'gd_core_items/Good.gd'}, [key], candidates=merged)
        for leaf in plans:
            self.assertEqual(final.fields[key].initial_kind, 'Null')
            with self.assertRaisesRegex(T.Unsupported, 'unproved'):
                final.bindings(leaf)

    def test_closed_leaf_merge_rejects_same_declaration_different_types(self):
        p = self.program({'Base': 'extends Reference\nvar cache\n',
                          'Left': 'extends Base\nfunc _readyInit():\n\tcache = 1\n',
                          'Right': 'extends Base\nfunc _readyInit():\n\tcache = 1.0\n'})
        key = 'gd_core_items/Base.gd::cache'
        plans = {leaf: S.plan_layout(p, {0: leaf}, [key], candidates=T.field_candidates(p, owner_scope=p.lineage(leaf)))
                 for leaf in ('gd_core_items/Left.gd', 'gd_core_items/Right.gd')}
        self.assertEqual({plan.fields[key].type for plan in plans.values()}, {'i64', 'f64'})
        with self.assertRaisesRegex(T.Unsupported, 'closed leaf layouts disagree'):
            S.merge_leaf_candidates(plans, set(plans))

    def test_actual_spiked_shield_lineages_keep_pine_mixed_blocked(self):
        names = ['gd_core/CoreItem.gd', 'gd_core_items/Item.gd', 'gd_core_items/Shield.gd',
                 'gd_core_items/SpikedShield.gd', 'gd_core_items/Exclusive/SpikedWall.gd',
                 'gd_core_items/Exclusive/PineProtector.gd']
        p = F.Program(self.parser, {name: self.sources[name] for name in names}, self.identities)
        contract = {'param_modified': 'h.template param<{key}>(self)',
                    'calls': {'gd_core/CoreItem.gd::getNumAffectedItems': {'args': [], 'result': 'i64',
                        'cpp': 'h.num_affected(self)', 'readonly_no_dispatch': True}}}
        key = 'gd_core_items/SpikedShield.gd::maxSpikes'
        for kind, leaf in ((424, 'gd_core_items/SpikedShield.gd'),
                           (426, 'gd_core_items/Exclusive/SpikedWall.gd'),
                           (320, 'gd_core_items/Exclusive/PineProtector.gd')):
            candidates = T.field_candidates(p, contract=contract, owner_scope=p.lineage(leaf))
            row = next(row for row in candidates if row['owner'] + '::' + row['field'] == key)
            with self.subTest(kind=kind):
                if kind == 320:
                    self.assertEqual(row['types'], ['f64', 'i64'])
                    with self.assertRaisesRegex(T.Unsupported, 'conflicting scalar tags'):
                        S.plan_layout(p, {kind: leaf}, [key], candidates=candidates)
                else:
                    self.assertEqual(row['types'], ['i64'])
                    plan = S.plan_layout(p, {kind: leaf}, [key], candidates=candidates)
                    self.assertEqual(plan.fields[key].type, 'i64')
                    self.assertEqual(plan.fields[key].initial_kind, 'Null')

    def test_actual_puppy_compound_int_to_float_stays_blocked(self):
        # Actual source and Host signatures: the candidate's Int initializer is
        # not a proof that later compound writes preserve its tag. This is the
        # old/default-off path; explicit Num positives live in test_numeric_fields.
        p = F.Program(self.parser, self.sources, self.identities)
        contract = json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        contract.pop('numeric_evolution', None)
        compiler = C.Compiler(p, contract)
        leaf = 'gd_core_items/Exclusive/ArmoredWisdomPuppy.gd'
        with self.assertRaisesRegex(T.Unsupported, 'compound assignment would change runtime scalar type'):
            compiler.entry(leaf, 'doCooldownEffect')
        self.assertEqual(compiler.scalar_plans[leaf].fields[leaf + '::bonusBlock'].type, 'i64')

    def test_compiler_ready_proof_is_per_leaf_and_respects_super(self):
        p = self.program({'Base': 'extends Reference\nvar cache\nfunc _readyInit():\n\tcache = 1.0\n',
                          'Good': 'extends Base\nfunc _readyInit():\n\t._readyInit()\nfunc invoke() -> float:\n\treturn cache\n',
                          'Bad': 'extends Base\nfunc _readyInit():\n\tpass\nfunc invoke() -> float:\n\treturn cache\n'})
        good, leaf = self.compiler(p, 'Good')
        good.finalize_scalars(leaf)
        bad, leaf = self.compiler(p, 'Bad')
        with self.assertRaisesRegex(T.Unsupported, 'does not definitely initialize'):
            bad.finalize_scalars(leaf)

    def test_compiler_checks_synchronous_host_callback_before_write(self):
        p = self.program({'Leaf': 'extends Reference\nvar cache\nfunc _readyInit():\n\tchange()\n\tcache = 1.0\nfunc changed():\n\tif cache > 0.0:\n\t\tpass\nfunc invoke() -> float:\n\treturn cache\n'})
        extra = {'calls': {'builtin::change': {'args': [], 'result': 'void', 'cpp': 'h.change(self)',
                                               'dispatches': ['changed']}},
                 'entry_points': {'_readyInit': {'args': [], 'result': 'void'},
                                  'changed': {'args': [], 'result': 'void'}, 'invoke': {'args': [], 'result': 'f64'}}}
        compiler, leaf = self.compiler(p, extra=extra)
        with self.assertRaisesRegex(T.Unsupported, 'reads source Null'):
            compiler.finalize_scalars(leaf)

    def test_conditional_or_short_circuit_write_is_not_definite(self):
        for ready in ('if condition():\n\t\tcache = 1.0', 'false and fill()'):
            p = self.program({'Leaf': 'extends Reference\nvar cache\nfunc fill() -> bool:\n\tcache = 1.0\n\treturn true\nfunc _readyInit():\n\t' + ready + '\nfunc invoke() -> float:\n\treturn cache\n'})
            compiler, leaf = self.compiler(p, extra={'calls': {'builtin::condition': {'args': [], 'result': 'bool', 'cpp': 'h.condition()'}}})
            with self.subTest(ready=ready), self.assertRaises(T.Unsupported):
                compiler.finalize_scalars(leaf)

    def test_annotated_field_assignment_preserves_source_coercion(self):
        p = self.program({'Leaf': 'extends Reference\nvar cache: float\nfunc _readyInit():\n\tcache = 1\nfunc invoke() -> float:\n\treturn cache\n'})
        compiler, leaf = self.compiler(p)
        compiler.finalize_scalars(leaf)
        ready = compiler.entry(leaf, '_readyInit')
        self.assertEqual(ready['body'][0]['value'].op, 'cast')
        self.assertIn('numeric::as_float', T.CppEmitter(compiler.contract).method(ready))

    def test_unselected_constructor_effect_and_pre_setup_param_are_rejected(self):
        p = self.program({'Leaf': 'extends Reference\nvar unused = effectfulFactory()\nfunc invoke() -> float:\n\treturn 1.0\n'})
        compiler, leaf = self.compiler(p)
        with self.assertRaisesRegex(T.Unsupported, 'unmodeled effect/FP initializer'):
            compiler.audit_initializers(leaf)
        p = self.program({'Leaf': 'extends Reference\nvar cache = getP1()\nfunc invoke() -> float:\n\treturn cache\n'})
        with self.assertRaisesRegex(T.Unsupported, 'pre-setup phase adapter'):
            self.compiler(p)

    def test_real_whetstone_cache_has_automatic_ready_coverage(self):
        # Production contract binds methods in other classes too; keep its full
        # frozen source closure instead of bypassing those identity checks.
        p = F.Program(self.parser, self.sources, self.identities)
        contract = json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        compiler = C.Compiler(p, contract)
        leaf = 'gd_core_items/Whetstone.gd'
        for entry in contract['entry_points']:
            compiler.entry(leaf, entry)
        compiler.finalize_scalars(leaf)
        key = leaf + '::dam'
        self.assertIn(key, compiler.scalar_fields[leaf])
        self.assertEqual(compiler.scalar_plans[leaf].fields[key].type, 'f64')
        self.assertIn(S.proof_key(key, 'initialized_before_read'), compiler.scalar_proofs[leaf])


if __name__ == '__main__':
    unittest.main()
