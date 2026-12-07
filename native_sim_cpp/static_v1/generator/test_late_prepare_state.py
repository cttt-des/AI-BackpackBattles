"""Optional ready->prepare data-flow checks; no Native or whole-kind scan.

This proves supplied typed IR, not Source admission. The Compiler remains
responsible for authenticating each deferred field's provider/reader domain.
"""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import state_layout as S
import compile_rules as C


class LatePrepareStateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser, cls.sources, cls.identities = F.load_inputs()

    def fixture(self, ready='pass', prepare='cache=1.0', *, calls=None, initial=''):
        owner = 'gd_core_items/LatePrepare.gd'
        text = ('extends Reference\nvar cache' + initial + '\nfunc _readyInit():\n\t' +
                ready.replace('\n', '\n\t') + '\nfunc onPrepare():\n\t' +
                prepare.replace('\n', '\n\t') +
                '\nfunc reader():\n\tvar value=cache\n')
        program = F.Program(self.parser, {owner: text}, {})
        key = owner + '::cache'
        cfg = {'fields': {key: {'type': 'f64', 'cpp': 'h.cache'}},
               'calls': {'builtin::register': {'args': [], 'result': 'void', 'cpp': 'h.register_reader()',
                          'registers_callback': 'reader', 'registered_signal': 'changed'},
                         'builtin::fanout': {'args': [], 'result': 'void', 'cpp': 'h.fanout()',
                          'registers_callback': 'reader', 'registered_signal': 'changed',
                          'forbidden_during_ready': True},
                         'builtin::pulse': {'args': [], 'result': 'void', 'cpp': 'h.pulse()',
                          'emits_signals': ['changed']},
                         'builtin::value': {'args': [], 'result': 'f64', 'cpp': 'h.value()',
                          'ready_effect': 'readonly_no_dispatch', 'emits_signals': []},
                         'builtin::flag': {'args': [], 'result': 'bool', 'cpp': 'h.flag()',
                          'ready_effect': 'readonly_no_dispatch', 'emits_signals': []}},
               'entries': {owner + '::' + name: {'args': [], 'result': 'void'}
                           for name in ('_readyInit', 'onPrepare', 'reader')}}
        cfg['calls'].update(calls or {})
        plan = S.plan_layout(program, {1: owner}, [key], type_hints={key: 'f64'},
                             candidates=[], contract=cfg)
        methods = {}
        for name in ('_readyInit', 'onPrepare', 'reader'):
            ir = T.Lowerer(program, owner, cfg).lower(name)
            ir['leaf'] = owner
            methods[name] = ir
        return owner, key, plan, methods

    def prove(self, fixture, *, deferred=True, resolver=None):
        owner, key, plan, methods = fixture
        return S.prove_ready(plan, owner, methods['_readyInit'], list(methods.values()),
            resolver or (lambda name: methods.get(name)),
            callbacks={'reader': {'cpp_name': methods['reader']['cpp_name']}},
            **({'prepare': methods['onPrepare'], 'deferred_fields': [key]} if deferred else {}))

    def test_default_ready_proof_stays_closed_and_opt_in_is_explicit(self):
        f = self.fixture()
        with self.assertRaisesRegex(T.Unsupported, 'ready does not definitely initialize'):
            self.prove(f, deferred=False)
        owner, key, plan, methods = f
        for kwargs in ({'deferred_fields': [key]}, {'prepare': methods['onPrepare']},
                       {'prepare': methods['onPrepare'], 'deferred_fields': ['unknown::field']}):
            with self.subTest(kwargs=kwargs.keys()), self.assertRaises(T.Unsupported):
                S.prove_ready(plan, owner, methods['_readyInit'], list(methods.values()),
                              lambda _: None, **kwargs)
        with self.assertRaisesRegex(T.Unsupported, 'Source-Null'):
            self.prove(self.fixture(initial='=0.0'))

    def test_first_and_repeated_prepare_keep_source_null_until_provider(self):
        # First pulse precedes this item's registration. On re-prepare that
        # listener is already live, and its cache is the previous Float value.
        f = self.fixture(prepare='pulse()\nfanout()\ncache=value()\npulse()')
        owner, key, plan, _ = f
        proof = self.prove(f)
        self.assertFalse(plan.unresolved(owner, proof))
        self.assertIsNone(plan.fields[key].initial_value)
        self.assertEqual(plan.initialization_cpp(owner, proofs=proof), '')
        self.assertTrue(all('repeat_prepare/live listeners verified' in p for p in proof.values()))

    def test_deferred_does_not_allow_ready_or_prepare_early_reads(self):
        for ready, prepare in (('var value=cache', 'cache=1.0'),
                               ('pass', 'var value=cache\ncache=1.0')):
            with self.subTest(ready=ready), self.assertRaisesRegex(T.Unsupported, 'reads source Null'):
                self.prove(self.fixture(ready, prepare))

    def test_live_ready_listener_is_carried_into_prepare(self):
        with self.assertRaisesRegex(T.Unsupported, 'prepare path reads source Null'):
            self.prove(self.fixture('register()', 'pulse()\ncache=1.0'))
        with self.assertRaisesRegex(T.Unsupported, 'prepare path reads source Null'):
            self.prove(self.fixture(prepare='fanout()\npulse()\ncache=1.0'))

    def test_registration_is_not_assignment_and_fanout_stays_prepare_only(self):
        with self.assertRaisesRegex(T.Unsupported, 'prepare does not definitely initialize'):
            self.prove(self.fixture(prepare='fanout()'))
        with self.assertRaisesRegex(T.Unsupported, 'Prepare-only callback fanout'):
            self.prove(self.fixture('fanout()', 'cache=1.0'))

    def test_dispatch_or_unknown_effect_before_provider_stays_closed(self):
        for binding, message in (({'dispatches': ['reader']}, 'reads source Null'),
                                  ({}, 'opaque prepare effect')):
            calls = {'builtin::effect': dict(args=[], result='void', cpp='h.effect()', **binding)}
            with self.subTest(binding=binding), self.assertRaisesRegex(T.Unsupported, message):
                self.prove(self.fixture(prepare='effect()\ncache=1.0', calls=calls))

    def test_all_prepare_return_paths_must_assign(self):
        for body in ('if flag():\n\tcache=1.0', 'if flag():\n\treturn\ncache=1.0'):
            with self.subTest(body=body), self.assertRaisesRegex(T.Unsupported, 'prepare does not definitely initialize'):
                self.prove(self.fixture(prepare=body))

    def test_prepare_ir_cannot_cross_leaf_or_method_set(self):
        for change in ('leaf', 'cpp_name'):
            f = self.fixture()
            altered = copy.deepcopy(f[3]['onPrepare'])
            altered[change] = 'foreign'
            with self.subTest(change=change), self.assertRaisesRegex(T.Unsupported, 'same closed leaf'):
                S.prove_ready(f[2], f[0], f[3]['_readyInit'], list(f[3].values()), lambda _: None,
                              prepare=altered, deferred_fields=[f[1]])

    def test_actual_wolpertinger_first_prepare_callback_and_cpp(self):
        program = F.Program(self.parser, self.sources, self.identities)
        cfg = json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        owner = 'gd_core_items/Wolpertinger.gd'
        key = owner + '::staminaRegenPerBuff'
        # Narrow, local harness evidence only: these resolved Core methods do
        # not emit Buff signals. Retain their dispatch/mutation information;
        # do not globally turn virtual getters into readonly Host calls.
        # Production Source-policy admission is owned by Compiler.
        for name in ('character', 'getAffectedItems', 'addSpeed'):
            self.assertEqual(program.method(owner, name)[0], 'gd_core/CoreItem.gd')
            binding = cfg['calls']['gd_core/CoreItem.gd::' + name]
            for row in binding if isinstance(binding, list) else [binding]:
                row['emits_signals'] = []
        compiler = C.Compiler(program, cfg)
        ready = compiler.entry(owner, '_readyInit')
        prepare = compiler.entry(owner, 'onPrepare')
        plan = compiler.scalar_plans[owner]
        self.assertIsNone(plan.fields[key].initial_value)
        with self.assertRaisesRegex(T.Unsupported, 'ready does not definitely initialize'):
            S.prove_ready(plan, owner, ready, compiler.order, lambda name: compiler.entry(owner, name),
                          callbacks={r['method_id']: r for r in compiler.callback_order if r['leaf'] == owner})
        proof = S.prove_ready(plan, owner, ready, compiler.order, lambda name: compiler.entry(owner, name),
            prepare=prepare, deferred_fields=[key],
            callbacks={r['method_id']: r for r in compiler.callback_order if r['leaf'] == owner})
        self.assertFalse(plan.unresolved(owner, proof))
        callback = next(ir for ir in compiler.order if ir['name'] == 'onBuffChanged')
        self.assertIn('staminaRegenPerBuff', T.CppEmitter(compiler.contract).method(callback))
        cpp = T.CppEmitter(compiler.contract).method(prepare)
        self.assertLess(cpp.index('h.add_speed'), cpp.index('h.rule_connect'))
        for ir in compiler.order:
            T.CppEmitter(compiler.contract).method(ir)


if __name__ == '__main__':
    unittest.main()
