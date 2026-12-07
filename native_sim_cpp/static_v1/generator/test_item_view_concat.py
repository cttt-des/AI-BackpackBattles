"""Exact Source ItemView concat lowering; no Native admission or execution."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
from test_typed_array_lowering import typed_array_contract


def digest(value):
    return F.sha(json.dumps(F.serialize(value), sort_keys=True, separators=(',', ':')).encode())


class ItemViewConcatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).parent
        cls.program = F.load_program()
        cls.fragment = json.loads((cls.root / 'item_view_concat_atoms_contract.json').read_bytes())
        cls.main = json.loads((cls.root / 'host_contract.json').read_bytes())

    def synthetic(self, left='item_view', right='item_view', effects=False, expression='first()+second()'):
        owner = 'gd_core_items/ConcatProbe.gd'
        program = F.Program(self.program.parser, {owner: 'extends Reference\nfunc run():\n\treturn ' + expression + '\n'}, {})
        cfg = typed_array_contract()
        cfg['views'] = {'item_view': {'cpp': 'typename Host::RuleItemView', 'element': 'item',
                                    'immutable_elements': True}}
        cfg['item_view_concat'] = copy.deepcopy(self.fragment['item_view_concat'])
        cfg['calls'].update({'builtin::' + name: {'args': [], 'result': typ, 'cpp': 'h.' + name + '()',
            'ready_effect': 'may_dispatch' if effects and name == 'second' else 'readonly_no_dispatch',
            'emits_signals': []} for name, typ in [('first', left), ('second', right)]})
        node = program.method(owner, 'run')[1].body[0].expr
        cfg['item_view_concat']['sources'] = {owner: {'effective_source_sha256': F.sha(program.sources[owner].encode()),
            'expression_ast_sha256': [digest(node)]}}
        return owner, program, cfg

    def test_concat_has_fresh_array_result_and_evaluates_operands_once(self):
        owner, program, cfg = self.synthetic()
        ir = C.Compiler(program, cfg).compile(owner, owner, 'run', [])
        self.assertEqual(ir['result'], 'item_array')
        cpp = T.CppEmitter(cfg).method(ir)
        self.assertEqual(cpp.count('h.first()'), 1)
        self.assertEqual(cpp.count('h.second()'), 1)
        self.assertLess(cpp.index('h.first()'), cpp.index('h.second()'))
        self.assertLess(cpp.index('h.second()'), cpp.index('h.rule_item_view_concat('))
        self.assertNotIn('numeric::add', cpp)

    def test_contract_source_ast_and_runtime_fragment_are_required(self):
        for change in ('disabled', 'source', 'ast', 'fragment', 'view', 'family'):
            owner, program, cfg = self.synthetic()
            policy = cfg['item_view_concat']
            if change == 'disabled': policy['enabled'] = False
            elif change == 'source': policy['sources'][owner]['effective_source_sha256'] = '0' * 64
            elif change == 'ast': policy['sources'][owner]['expression_ast_sha256'] = []
            elif change == 'fragment': policy['member_fragment']['sha256'] = '0' * 64
            elif change == 'view': cfg['views']['item_view']['immutable_elements'] = False
            else: cfg['typed_arrays']['enabled'] = False
            with self.subTest(change=change), self.assertRaisesRegex(T.Unsupported, 'exact Source/Runtime'):
                C.Compiler(program, cfg).compile(owner, owner, 'run', [])

    def test_effectful_and_other_container_operands_are_rejected(self):
        owner, program, cfg = self.synthetic(effects=True)
        with self.assertRaisesRegex(T.Unsupported, 'readonly commutation'):
            C.Compiler(program, cfg).compile(owner, owner, 'run', [])
        for left, right in [('item_array', 'item_array'), ('i64_array', 'i64_array'), ('item_view', 'item_array')]:
            owner, program, cfg = self.synthetic(left, right)
            with self.subTest(left=left, right=right), self.assertRaises(T.Unsupported):
                C.Compiler(program, cfg).compile(owner, owner, 'run', [])
        for expression in ('first()+null', 'null+first()', 'first()-second()', 'first()==second()'):
            owner, program, cfg = self.synthetic(expression=expression)
            with self.subTest(expression=expression), self.assertRaises(T.Unsupported):
                C.Compiler(program, cfg).compile(owner, owner, 'run', [])

    def test_actual_time_dilator_preparation_uses_item_array_capture(self):
        owner = 'gd_core_items/Exclusive/TimeDilator.gd'
        cfg = copy.deepcopy(self.main)
        cfg['item_view_concat'] = copy.deepcopy(self.fragment['item_view_concat'])
        compiler = C.Compiler(self.program, cfg)
        ir = compiler.compile(owner, owner, 'onPrepare', [], 'void')
        cpp = T.CppEmitter(compiler.contract).method(ir)
        self.assertIn('h.rule_item_view_concat(', cpp)
        self.assertIn('h.rule_array_capture(', cpp)
        self.assertIn('arrays::captured_at_assume_in_range(', cpp)

    def test_real_472_build_retains_other_blockers_without_native_claim(self):
        cfg = copy.deepcopy(self.main)
        cfg['item_view_concat'] = copy.deepcopy(self.fragment['item_view_concat'])
        cfg['target_item_ids'] = [472]
        report, _ = C.build(self.program, cfg)
        self.assertFalse(report['native_passed'])
        reasons = [row['reason'] for row in report['items'][0]['blocked']]
        self.assertFalse(any('non-numeric operator' in reason or 'ItemView concat' in reason for reason in reasons))
        print(json.dumps({'scope': '472 Source with in-memory concat contract; no Native',
            'body_closed_item_ids': report['body_closed_item_ids'], 'remaining': reasons}))


if __name__ == '__main__':
    unittest.main()
