"""Float/Int additive chance bridge Source/lowering proof; no Native calls."""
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


class ChanceAdditiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).parent
        cls.program = F.load_program()
        cls.fragment = json.loads((cls.root / 'chance_additive_contract.json').read_bytes())
        cls.main = json.loads((cls.root / 'host_contract.json').read_bytes())

    def config(self):
        cfg = copy.deepcopy(self.main)
        for table in ('calls', 'source_bindings', 'dependency_source_bindings'):
            cfg.setdefault(table, {}).update(copy.deepcopy(self.fragment[table]))
        return cfg

    def test_actual_source_tags_null_and_conditional_snapshot_contract(self):
        owner, fn = self.program.method('gd_core/CoreItem.gd', 'addBonusChance_additive')
        self.assertEqual(owner, 'gd_core/CoreItem.gd')
        definitions = [key for key, info in self.program.classes.items()
                       if any(method.name == 'addBonusChance_additive' for method in info.decl.funcs)]
        self.assertEqual(definitions, [owner])
        self.assertEqual([param.type_ann for param in fn.params], [None, None])
        self.assertEqual(F.serialize(fn.params[1].default), {'node': 'LitExpr', 'kind': 'null', 'val': None})
        self.assertEqual([type(stmt).__name__ for stmt in fn.body], ['AssignStmt', 'IfStmt', 'ExprStmt', 'IfStmt'])
        self.assertEqual(F.symbol_path(fn.body[0].target), 'bonusChancePercent_additive1')
        conditional = fn.body[1]
        self.assertEqual(F.symbol_path(conditional.branches[0][0].left), 'amount2')
        self.assertEqual(conditional.branches[0][0].right.kind, 'null')
        self.assertEqual(F.symbol_path(conditional.branches[0][1][0].val), 'amount1')
        self.assertEqual(F.symbol_path(conditional.else_body[0].val), 'amount2')
        self.assertEqual(F.symbol_path(fn.body[2].expr.args[1]), 'CoreConst.ItemStat.Chance')
        self.assertEqual(F.symbol_path(fn.body[3].branches[0][1][0].expr.args[1]), 'CoreConst.ItemStat.Chance2')
        condition = fn.body[3].branches[0][0]
        self.assertEqual((condition.op, F.symbol_path(condition.left), condition.right.kind, condition.right.val),
                         ('!=', 'amount2', 'int', 0))
        for name in ('bonusChancePercent_additive1', 'bonusChancePercent_additive2'):
            declaration = next(row for row in self.program.classes[owner].decl.vars if row.name == name)
            self.assertEqual((declaration.type_ann, declaration.init.kind, declaration.init.val), ('float', 'float', 0.0))

    def test_proofs_and_shared_runtime_dependencies_are_bound(self):
        C.Compiler(self.program, self.fragment)
        row = self.fragment['host_implementation']
        self.assertEqual(F.sha((F.ROOT / row['path']).read_bytes()), row['sha256'])
        for path, sha in self.fragment['support_implementation_sha256'].items():
            self.assertEqual(F.sha((F.ROOT / path).read_bytes()), sha)
        for key, binding in self.fragment['calls'].items():
            self.assertEqual((binding['args'], binding['result']), (['f64', 'i64'], 'void'))
            self.assertEqual(binding['dispatches'], ['character'])
            self.assertEqual(binding['emits_signals'], [])
        changed = copy.deepcopy(self.fragment)
        changed['source_bindings']['item::addBonusChance_additive']['method_ast_sha256'] = '0' * 64
        with self.assertRaises(T.Unsupported): C.Compiler(self.program, changed)

    def test_helper_writes_both_float_fields_before_separate_live_snapshots(self):
        cpp = (self.root / 'chance_additive_atoms.inc').read_text(encoding='utf8')
        self.assertLess(cpp.index('if(receiver==no_entity)return;'), cpp.index('s.item(receiver)'))
        first = cpp.index('first=numeric::as_float(numeric::add(first,amount1))')
        second = cpp.index('second=numeric::as_float(numeric::add(second,amount2))')
        snapshot1 = cpp.index('rule_log_snapshot_tooltip(CombatLogRef{},receiver,I64{7},true)')
        condition = cpp.index('if(!numeric::eq(amount2,I64{0}))')
        snapshot2 = cpp.index('rule_log_snapshot_tooltip(CombatLogRef{},receiver,I64{8},true)')
        self.assertLess(first, second)
        self.assertLess(second, snapshot1)
        self.assertLess(snapshot1, condition)
        self.assertLess(condition, snapshot2)
        self.assertNotIn('bonus_chance_mult', cpp)
        self.assertNotIn('finite(', cpp)
        self.assertNotIn('/100', cpp)
        self.assertNotIn('rule_character(', cpp)  # service owns each independent lookup

    def compile_external(self, expression):
        owner = 'gd_core_items/ChanceAdditiveProbe.gd'
        sources = dict(self.program.sources)
        sources[owner] = 'extends Reference\nfunc run(other:CoreItem):\n\t' + expression + '\n'
        program = F.Program(self.program.parser, sources, self.program.identities)
        compiler = C.Compiler(program, self.fragment)
        ir = compiler.compile(owner, owner, 'run', ['item'], 'void')
        return T.CppEmitter(compiler.contract).method(ir)

    def test_only_explicit_float_int_form_is_bound(self):
        for value in ('0', '3', '-2'):
            self.assertIn('h.rule_item_additive_chance_float_int(',
                          self.compile_external('other.addBonusChance_additive(0.5,' + value + ')'))
        for arguments in ('0.5', '0.5,null', '0.5,0.0', '0.5,false', '1,0', 'true,0', 'null,0', '0.5,0,0'):
            with self.subTest(arguments=arguments), self.assertRaises(T.Unsupported):
                self.compile_external('other.addBonusChance_additive(' + arguments + ')')

    def test_actual_shielded_loop_and_whole_leaf_close_without_native_claim(self):
        owner = 'gd_core_items/Exclusive/Shielded.gd'
        compiler = C.Compiler(self.program, self.config())
        ir = compiler.compile(owner, owner, 'onPrepare', [], 'void')
        cpp = T.CppEmitter(compiler.contract).method(ir)
        self.assertIn('h.rule_item_additive_chance_float_int(', cpp)
        self.assertRegex(cpp, r'for \(')
        self.assertIn('h.rule_gem_item_add_speed(', cpp)
        cfg = self.config()
        cfg['target_item_ids'] = [394]
        report, _ = C.build(self.program, cfg)
        self.assertEqual(report['body_closed_item_ids'], [394])
        self.assertFalse(report['items'][0]['blocked'])
        self.assertFalse(report['native_passed'])
        print(json.dumps({'scope': '394 additive chance Float/Int Source only',
            'body_closed_item_ids': report['body_closed_item_ids'], 'native_passed': False}))


if __name__ == '__main__':
    unittest.main()
