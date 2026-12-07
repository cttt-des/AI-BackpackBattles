"""Source-bound scalar While IR/proof checks; no Native or whole-kind scan."""
import copy
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
import state_layout as S


def digest(node):
    return F.sha(json.dumps(F.serialize(node), sort_keys=True, separators=(',', ':')).encode())


def synthetic_loop_policy(program, owner, name):
    fn = program.method(owner, name)[1]
    loop = next(n for n, _, _ in F.walk(fn.body) if type(n).__name__ == 'WhileStmt')
    return {'enabled': True, 'domain': 'source_bound_scalar_while', 'loops': {owner + '::' + name: {
        'effective_source_sha256': F.sha(program.sources[owner].encode()),
        'method_ast_sha256': digest(fn), 'loop_ast_sha256': digest(loop)}}}


class SourceWhileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = F.load_program()
        cls.root = Path(__file__).parent
        cls.fragment = json.loads((cls.root / 'while_contract.json').read_bytes())

    def program_contract(self, text, *, name='run', args=(), result='void', extra=None):
        owner = 'gd_core_items/TestWhile.gd'
        program = F.Program(self.program.parser, {owner: 'extends Reference\n' + text}, {})
        contract = {'source_while_loops': synthetic_loop_policy(program, owner, name),
            'entries': {owner + '::' + name: {'args': list(args), 'result': result}}}
        if extra:
            contract.update(extra)
        return program, owner, contract

    def lower(self, text, **kwargs):
        p, owner, contract = self.program_contract(text, **kwargs)
        lowerer = T.Lowerer(p, owner, contract)
        ir = lowerer.lower(next(iter(contract['entries'])).rsplit('::', 1)[1])
        return p, owner, contract, ir, T.CppEmitter(contract).method(ir)

    def test_default_off_and_other_owner_or_method_stay_closed(self):
        p, owner, cfg = self.program_contract('func run(flag:bool):\n\twhile flag:\n\t\tpass\n', args=['bool'])
        for change in ('disabled', 'other_method'):
            contract = copy.deepcopy(cfg)
            if change == 'disabled':
                contract['source_while_loops']['enabled'] = False
            else:
                proof = contract['source_while_loops']['loops'].pop(owner + '::run')
                contract['source_while_loops']['loops'][owner + '::different'] = proof
            with self.subTest(change=change), self.assertRaisesRegex(T.Unsupported, 'WhileStmt'):
                T.Lowerer(p, owner, contract).lower('run')

    def test_condition_anf_is_inside_loop_and_not_hoisted_or_shortcut(self):
        extra = {'calls': {'builtin::next_condition': {'args': [], 'result': 'bool', 'cpp': 'h.next_condition()'}}}
        _, _, _, ir, cpp = self.lower('func run():\n\twhile next_condition():\n\t\tpass\n', extra=extra)
        self.assertEqual(ir['body'][0]['op'], 'while')
        start = cpp.index('while (true)')
        self.assertLess(start, cpp.index('h.next_condition()'))
        self.assertLess(cpp.index('h.next_condition()'), cpp.index('if (!numeric::truth'))
        self.assertEqual(cpp.count('h.next_condition()'), 1) # one site executed at every loop test
        for forbidden in ('fight_ended', 'h.good', 'iteration_limit', 'max_iterations'):
            self.assertNotIn(forbidden, cpp)

    def test_strict_gt_and_scalar_update_order_remain_literal_source(self):
        _, _, _, ir, cpp = self.lower('func run(counter:int,needed:int):\n\tvar n=0\n'
            '\twhile counter>needed:\n\t\tn+=1\n\t\tcounter-=needed\n', args=['i64', 'i64'])
        loop = ir['body'][1]
        self.assertEqual((loop['condition'].op, loop['condition'].data), ('binary', '>'))
        self.assertEqual([stmt['target'].data for stmt in loop['body']], ['n', 'counter'])
        self.assertIn('numeric::gt(', cpp)
        self.assertNotIn('numeric::ge(', cpp)
        self.assertNotIn('numeric::div(', cpp)

    def test_new_locals_and_origin_facts_do_not_escape_zero_iteration_loop(self):
        text = 'func run(flag:bool):\n\twhile flag:\n\t\tvar inside=1\n\treturn inside\n'
        p, owner, contract = self.program_contract(text, args=['bool'], result='i64')
        with self.assertRaisesRegex(T.Unsupported, 'unresolved identifier:inside'):
            T.Lowerer(p, owner, contract).lower('run')
        p, owner, contract = self.program_contract('func run(flag:bool):\n\twhile flag:\n\t\tpass\n', args=['bool'])
        lowerer = T.Lowerer(p, owner, contract)
        lowerer.origin_guards = {('origin_local', 'before_loop')}
        lowerer.lower('run')
        self.assertEqual(lowerer.origin_guards, set())

    def test_loop_local_phase_change_break_and_continue_are_not_opened(self):
        for statement in ('value+=0.5', 'break', 'continue'):
            text = 'func run(flag:bool):\n\tvar value=0\n\twhile flag:\n\t\t' + statement + '\n'
            p, owner, cfg = self.program_contract(text, args=['bool'], extra={'local_numeric_phases': {'enabled': True}})
            with self.subTest(statement=statement), self.assertRaises(T.Unsupported):
                T.Lowerer(p, owner, cfg).lower('run')

    def test_changed_source_method_or_loop_identity_is_rejected(self):
        p, owner, cfg = self.program_contract('func run(flag:bool):\n\twhile flag:\n\t\tpass\n', args=['bool'])
        for key in ('effective_source_sha256', 'method_ast_sha256', 'loop_ast_sha256'):
            contract = copy.deepcopy(cfg);contract['source_while_loops']['loops'][owner + '::run'][key] = '0' * 64
            with self.subTest(key=key), self.assertRaisesRegex(T.Unsupported, 'identity differs'):
                T.Lowerer(p, owner, contract).lower('run')

    def test_return_collection_includes_loop_but_loop_is_not_terminal(self):
        text = 'func run(flag:bool):\n\twhile flag:\n\t\treturn 0.5\n\treturn 0\n'
        p, owner, cfg = self.program_contract(text, args=['bool'], result='i64')
        with self.assertRaisesRegex(T.Unsupported, 'return type'):
            T.Lowerer(p, owner, cfg).lower('run')
        with self.assertRaisesRegex(T.Unsupported, 'mixed dynamic return'):
            C.Compiler(p, cfg).compile(owner, owner, 'run', ['bool'], 'i64')
        text = 'func run(flag:bool):\n\twhile flag:\n\t\treturn 1\n'
        p, owner, cfg = self.program_contract(text, args=['bool'], result='i64')
        with self.assertRaisesRegex(T.Unsupported, 'implicit-null'):
            T.Lowerer(p, owner, cfg).lower('run')

    def test_native_return_projection_visits_returns_inside_while(self):
        statements = [{'op': 'while', 'condition': T.Value('bool', 'literal', data=True),
                       'body': [{'op': 'return', 'value': T.Value('i64', 'literal', data=1)}]}]
        C.project_native_returns(statements, '$test')
        self.assertEqual(statements[0]['body'][0]['value'].type, 'bool')

    def test_mutations_include_condition_and_body_effects(self):
        text = 'var cache:float\nfunc run():\n\twhile condition():\n\t\tcache=1.0\n'
        extra = {'fields': {'gd_core_items/TestWhile.gd::cache': {'type': 'f64', 'cpp': 'h.cache'}},
                 'calls': {'builtin::condition': {'args': [], 'result': 'bool', 'cpp': 'h.mutating_condition()'}}}
        p, owner, cfg = self.program_contract(text, extra=extra)
        compiler = C.Compiler(p, cfg, automatic_scalar_state=False)
        ir = compiler.compile(owner, owner, 'run', [], 'void')
        effects = compiler.method_mutations(ir['cpp_name'])
        self.assertTrue(effects['unknown']) # condition call cannot be dropped
        self.assertIn(owner + '::cache', effects['fields'])

    def ready_fixture(self, text, calls=None):
        p, owner, cfg = self.program_contract(text, name='_readyInit')
        key = owner + '::cache'
        cfg['fields'] = {key: {'type': 'f64', 'cpp': 'h.cache'}}
        cfg['calls'] = calls or {}
        plan = S.plan_layout(p, {1: owner}, [key], type_hints={key: 'f64'}, candidates=[], contract=cfg)
        ready = T.Lowerer(p, owner, cfg).lower('_readyInit');ready['leaf'] = owner
        return p, owner, cfg, plan, ready

    def test_ready_body_assignments_are_not_definite_after_zero_iterations(self):
        text = 'var cache\nfunc _readyInit():\n\twhile false:\n\t\tcache=1.0\n\tvar after=cache\n'
        _, owner, _, plan, ready = self.ready_fixture(text)
        with self.assertRaisesRegex(T.Unsupported, 'before assignment'):
            S.prove_ready(plan, owner, ready, [ready], lambda _: None)

    def test_ready_condition_reads_are_checked_before_body_assigns(self):
        text = 'var cache\nfunc _readyInit():\n\twhile cache>0.0:\n\t\tcache=1.0\n'
        _, owner, _, plan, ready = self.ready_fixture(text)
        with self.assertRaisesRegex(T.Unsupported, 'before assignment'):
            S.prove_ready(plan, owner, ready, [ready], lambda _: None)

    def test_ready_listener_fixedpoint_rechecks_next_condition(self):
        text = ('var cache\nfunc _readyInit():\n\twhile pulse():\n\t\tregister()\n\tcache=1.0\n'
                'func listener():\n\tvar read=cache\n')
        calls = {'builtin::pulse': {'args': [], 'result': 'bool', 'cpp': 'h.pulse()', 'emits_signals': ['signal']},
                 'builtin::register': {'args': [], 'result': 'void', 'cpp': 'h.register_listener()',
                    'registers_callback': 'cb', 'registered_signal': 'signal'}}
        p, owner, cfg, plan, ready = self.ready_fixture(text, calls)
        cfg['entries'][owner + '::listener'] = {'args': [], 'result': 'void'}
        listener = T.Lowerer(p, owner, cfg).lower('listener');listener['leaf'] = owner
        with self.assertRaisesRegex(T.Unsupported, 'before assignment'):
            S.prove_ready(plan, owner, ready, [ready, listener], lambda _: None,
                          callbacks={'cb': {'cpp_name': listener['cpp_name']}})

    def test_actual_bismuth_callback_ready_and_cpp_keep_post_loop_batch_order(self):
        contract = json.loads((self.root / 'host_contract.json').read_bytes())
        contract['source_while_loops'] = copy.deepcopy(self.fragment['source_while_loops'])
        contract.setdefault('source_bindings', {}).update(self.fragment['dependency_source_bindings'])
        owner = 'gd_core_items/Exclusive/BismuthCube.gd'
        compiler = C.Compiler(self.program, contract)
        ir = compiler.compile(owner, owner, 'onBuffsChanged', ['i64', 'event'], 'void')
        compiler.entry(owner, '_readyInit')
        compiler.finalize_scalars(owner)
        cpp = T.CppEmitter(compiler.contract).method(ir)
        branch = next(body for stmt in ir['body'] if stmt['op'] == 'if'
                      for _, body in stmt['branches'] if any(n['op'] == 'while' for n in body))
        loop = next(stmt for stmt in branch if stmt['op'] == 'while')
        self.assertEqual(loop['condition'].data, '>')
        self.assertEqual([(s['target'].type, s['operator'], s['value'].type) for s in loop['body']],
                         [('i64', '+', 'i64'), (T.EVOLVING_NUMERIC, '-', 'f64')])
        self.assertLess(cpp.index('while (true)'), cpp.index('numeric_value::gt'))
        self.assertIn('Value::from_float(numeric_value::sub', cpp)
        # Source batch actions stay after the complete deduction loop. Claim
        # precedes advance;the later state expression reads numActivations live.
        self.assertLess(cpp.index('while (true)'), cpp.index('h.rule_dict_get_or'))
        advance = contract['calls']['item::advanceCooldownSeconds'][0]['cpp'].split('(')[0]
        self.assertLess(cpp.index('h.rule_dict_set'), cpp.index(advance))
        for method in compiler.order:
            T.CppEmitter(compiler.contract).method(method)
        self.assertTrue(compiler.scalar_proofs[owner])


if __name__ == '__main__':
    unittest.main()
