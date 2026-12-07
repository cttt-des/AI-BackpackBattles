"""Source-bound Context Bool admission,not native battle evidence."""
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
import context_bool_policy as P


class ContextBoolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = F.load_program()
        cls.contract = json.loads((Path(__file__).parent / 'host_contract.json').read_text(encoding='utf-8'))

    def test_actual_three_writers_and_source_methods_stay_ordered(self):
        nodes = P.validate(self.program, self.contract)
        self.assertEqual(set(nodes), P.WRITERS)
        self.assertTrue(all(len(v) == 1 for v in nodes.values()))
        compiler = C.Compiler(self.program, self.contract)
        leaf = 'gd_core_items/Exclusive/Sandbag.gd'
        for name in ['onPreCombatStart', 'buffEnded']:
            ir = compiler.compile(leaf, leaf, name, [])
            cpp = T.CppEmitter(compiler.contract).method(ir)
            self.assertIn('rule_set_context_sandbag_active', cpp)
            self.assertTrue(compiler.method_mutations(ir['cpp_name'])['properties'] >= {P.ATTRIBUTE})
            if name == 'onPreCombatStart':
                self.assertLess(cpp.index('rule_set_context_sandbag_active'), cpp.index('rule_scalar_change_damage_resistance'))
            else:
                self.assertGreater(cpp.index('rule_set_context_sandbag_active'), cpp.index('rule_scalar_change_damage_resistance'))

    def test_default_off_field_and_writer_identity_changes_fail(self):
        for change in [lambda c: c.pop(P.SECTION),
                       lambda c: c[P.SECTION].update(field_ast_sha256='bad'),
                       lambda c: c[P.SECTION]['writers'].pop(next(iter(P.WRITERS))),
                       lambda c: c[P.SECTION]['runtime_cpp'].pop(),
                       lambda c: c[P.SECTION]['runtime_cpp'].append(copy.deepcopy(c[P.SECTION]['runtime_cpp'][0])),
                       lambda c: c[P.SECTION]['runtime_cpp'][0].update(sha256='bad')]:
            cfg = copy.deepcopy(self.contract)
            change(cfg)
            with self.assertRaises(T.Unsupported):
                P.validate(self.program, cfg)

    def test_cloned_writer_and_ctx_shadow_are_not_source_nodes(self):
        key = 'gd_core_items/Exclusive/Sandbag.gd::buffEnded'
        owner, name = key.split('::')
        stmt = next(n for n, _, _ in F.walk(self.program.method(owner, name)[1]) if P.is_write(n))
        lowerer = T.Lowerer(self.program, owner, self.contract)
        lowerer.session = SimpleNamespace()
        lowerer.current_method = name
        P.check_assignment(lowerer, stmt.target, stmt.val, stmt.op, '$.actual')
        clone = copy.deepcopy(stmt)
        with self.assertRaisesRegex(T.Unsupported, 'exact Source Bool literal'):
            P.check_assignment(lowerer, clone.target, clone.val, clone.op, '$.clone')
        lowerer.locals['ctx'] = 'context'
        with self.assertRaisesRegex(T.Unsupported, 'actual CoreItem Context'):
            P.check_assignment(lowerer, stmt.target, stmt.val, stmt.op, '$.shadow')

    def test_standalone_pass_does_not_coerce_numeric_or_compound_into_bool(self):
        owner = 'gd_core_items/TestBool.gd'
        for value, operator in [('0', '='), ('0.0', '='), ('1==1', '='), ('true', '+=')]:
            program = F.Program(self.program.parser, {owner: 'extends Reference\nfunc run(ctx):\n\tctx.sandbag_active' + operator + value + '\n'}, {})
            cfg = {'attributes': {P.ATTRIBUTE: self.contract['attributes'][P.ATTRIBUTE]},
                   'entries': {owner + '::run': {'args': ['context'], 'result': 'void'}}}
            with self.subTest(value=value, operator=operator), self.assertRaisesRegex(T.Unsupported, 'Source literal Bool'):
                T.Lowerer(program, owner, cfg).lower('run')


if __name__ == '__main__':
    unittest.main()
