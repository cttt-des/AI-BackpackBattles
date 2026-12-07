"""Same-tag ternaries, lazy CPP text and ready-flow counterexamples only."""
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


class TernaryLoweringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = F.load_program()
        cls.parser = cls.program.parser
        cls.main = json.loads(Path(__file__).with_name('host_contract.json').read_bytes())

    def synthetic(self, text, calls=None):
        owner = 'gd_core_items/TernaryLeaf.gd'
        p = F.Program(self.parser, {owner: 'extends Reference\n' + text}, {})
        cfg = {'entry_points': {'_readyInit': {'args': [], 'result': 'void'}}, 'calls': {
            'builtin::flag': {'args': [], 'result': 'bool', 'cpp': 'h.flag()',
                             'ready_effect': 'readonly_no_dispatch', 'emits_signals': []}}}
        cfg['calls'].update(calls or {})
        return owner, p, C.Compiler(p, cfg)

    def test_parser_shape_condition_first_and_untaken_calls_stay_inside_arms(self):
        owner, p, c = self.synthetic('func choose():\n\treturn first() if flag() else second()\n', {
            'builtin::first': {'args': [], 'result': 'f64', 'cpp': 'h.first()'},
            'builtin::second': {'args': [], 'result': 'f64', 'cpp': 'h.second()'}})
        node = p.method(owner, 'choose')[1].body[0].expr
        self.assertEqual(type(node).__name__, 'TernaryExpr')
        self.assertEqual((F.symbol_path(node.then_e.callee), F.symbol_path(node.cond_e.callee),
                          F.symbol_path(node.else_e.callee)), ('first', 'flag', 'second'))
        ir = c.compile(owner, owner, 'choose', [])
        self.assertEqual((ir['result'], ir['body'][-1]['value'].op), ('f64', 'ternary'))
        cpp = T.CppEmitter(c.contract).method(ir)
        for name in ('flag', 'first', 'second'): self.assertEqual(cpp.count('h.' + name + '()'), 1)
        self.assertLess(cpp.index('h.flag()'), cpp.index('if (numeric::truth('))
        self.assertLess(cpp.index('if (numeric::truth('), cpp.index('h.first()'))
        self.assertLess(cpp.index('h.first()'), cpp.index('} else {'))
        self.assertLess(cpp.index('} else {'), cpp.index('h.second()'))
        self.assertNotIn(' ? ', cpp)

    def test_same_numeric_and_existing_identity_tags_are_preserved(self):
        for a, b, typ in [('1', '2', 'i64'), ('-0.0', '0.5', 'f64'), ('true', 'false', 'bool')]:
            owner, _, c = self.synthetic('func choose():\n\treturn ' + a + ' if flag() else ' + b + '\n')
            self.assertEqual(c.compile(owner, owner, 'choose', [])['result'], typ)
        for typ in T.IDENTITIES:
            owner, _, c = self.synthetic('func choose():\n\treturn first() if flag() else second()\n', {
                'builtin::first': {'args': [], 'result': typ, 'cpp': 'h.first()'},
                'builtin::second': {'args': [], 'result': typ, 'cpp': 'h.second()'}})
            ir = c.compile(owner, owner, 'choose', [])
            with self.subTest(typ=typ):
                self.assertEqual(ir['result'], typ)
                self.assertEqual([child.type for child in ir['body'][-1]['value'].children], ['bool', typ, typ])

    def test_mixed_null_container_string_and_unbound_inventory_view_are_rejected(self):
        for a, b in [('1', '2.0'), ('true', '1'), ('false', '0.0'), ('null', '1'),
                     ('null', 'null'), ('[]', '[]'), ('"a"', '"b"')]:
            owner, _, c = self.synthetic('func choose():\n\treturn ' + a + ' if flag() else ' + b + '\n')
            with self.subTest(a=a, b=b), self.assertRaises(T.Unsupported): c.compile(owner, owner, 'choose', [])
        for left, right in [('item', 'character'), ('inventory', 'inventory'), ('item_array', 'item_array'), ('int_float', 'int_float')]:
            owner, _, c = self.synthetic('func choose():\n\treturn first() if flag() else second()\n', {
                'builtin::first': {'args': [], 'result': left, 'cpp': 'h.first()'},
                'builtin::second': {'args': [], 'result': right, 'cpp': 'h.second()'}})
            with self.subTest(left=left, right=right), self.assertRaises(T.Unsupported): c.compile(owner, owner, 'choose', [])

    def test_inventory_ternary_only_copies_same_typed_handle_lazily(self):
        owner, _, c = self.synthetic('func choose():\n\treturn first() if flag() else second()\n', {
            'builtin::first': {'args': [], 'result': 'inventory', 'cpp': 'h.first()'},
            'builtin::second': {'args': [], 'result': 'inventory', 'cpp': 'h.second()'}})
        c.contract['views'] = {'inventory': {'cpp': 'static_v1::InventoryRef'}}
        ir = c.compile(owner, owner, 'choose', [])
        self.assertEqual(ir['result'], 'inventory')
        cpp = T.CppEmitter(c.contract).method(ir)
        self.assertIn('static_v1::InventoryRef ', cpp)
        self.assertLess(cpp.index('h.flag()'), cpp.index('if (numeric::truth('))
        self.assertLess(cpp.index('if (numeric::truth('), cpp.index('h.first()'))
        self.assertLess(cpp.index('} else {'), cpp.index('h.second()'))
        self.assertNotIn(' ? ', cpp)
        self.assertNotIn('inventory', T.IDENTITIES)
        owner, _, c = self.synthetic('func choose():\n\treturn first() if flag() else first()\n', {
            'builtin::first': {'args': [], 'result': 'inventory', 'cpp': 'h.first()'}})
        c.contract['views'] = {'inventory': {'cpp': 'SomeOtherInventory'}}
        with self.assertRaises(T.Unsupported): c.compile(owner, owner, 'choose', [])
        for expression in ('first() if flag() else null', 'null if flag() else first()',
                           'first() if flag() else 1', 'first() == first()', 'bool(first())'):
            owner, _, c = self.synthetic('func choose():\n\treturn ' + expression + '\n', {
                'builtin::first': {'args': [], 'result': 'inventory', 'cpp': 'h.first()'}})
            c.contract['views'] = {'inventory': {'cpp': 'static_v1::InventoryRef'}}
            with self.subTest(expression=expression), self.assertRaises(T.Unsupported):
                c.compile(owner, owner, 'choose', [])

    def test_nested_condition_and_effectful_arguments_are_lazy_within_each_arm(self):
        calls = { 'builtin::' + name: {'args': [], 'result': 'i64', 'cpp': 'h.' + name + '()'}
                 for name in ('arg1', 'arg2', 'tail') }
        calls['builtin::combine'] = {'args': ['i64', 'i64'], 'result': 'i64', 'cpp': 'h.combine({arg0}, {arg1})'}
        owner, _, c = self.synthetic('func choose():\n\treturn combine(arg1(),arg2()) if flag() else (tail() if flag() else 7)\n', calls)
        cpp = T.CppEmitter(c.contract).method(c.compile(owner, owner, 'choose', []))
        self.assertEqual(cpp.count('h.flag()'), 2)
        self.assertLess(cpp.index('if (numeric::truth('), cpp.index('h.arg1()'))
        self.assertLess(cpp.index('h.arg1()'), cpp.index('h.arg2()'))
        self.assertLess(cpp.index('h.arg2()'), cpp.index('h.combine('))
        self.assertLess(cpp.index('} else {'), cpp.rindex('h.flag()'))
        self.assertLess(cpp.rindex('h.flag()'), cpp.index('h.tail()'))

    def test_ready_branch_writes_never_initialize_the_other_branch(self):
        source = ('var cache\nfunc write():\n\tcache=1.0\n\treturn 1\n'
                  'func read():\n\treturn int(cache)\n'
                  'func _readyInit():\n\tvar answer=write() if flag() else read()\n')
        owner, _, c = self.synthetic(source)
        c.entry(owner, '_readyInit')
        with self.assertRaisesRegex(T.Unsupported, 'source Null before assignment'): c.finalize_scalars(owner)
        source = ('var cache\nfunc write1():\n\tcache=1.0\n\treturn 1\n'
                  'func write2():\n\tcache=2.0\n\treturn 2\n'
                  'func _readyInit():\n\tvar answer=write1() if flag() else write2()\n\tvar after=cache\n')
        owner, _, c = self.synthetic(source)
        c.entry(owner, '_readyInit'); c.finalize_scalars(owner)
        self.assertTrue(c.scalar_proofs[owner])

    def test_one_branch_listener_registration_remains_possible_after_join(self):
        calls = {'builtin::register': {'args': [], 'result': 'i64', 'cpp': 'h.register_listener()',
                    'registers_callback': 0, 'registered_signal': 99, 'emitter_domain': 'item', 'emits_signals': []},
                 'builtin::emit': {'args': [], 'result': 'void', 'cpp': 'h.emit()', 'emits_signals': [99]}}
        owner, _, c = self.synthetic('var cache\nfunc onSignal():\n\tvar value=cache\n'
            'func _readyInit():\n\tvar selected=register() if flag() else 0\n\temit()\n\tcache=1.0\n', calls)
        ready = c.entry(owner, '_readyInit')
        callback = c.compile(owner, owner, 'onSignal', [], 'void')
        with self.assertRaisesRegex(T.Unsupported, 'source Null before assignment'):
            S.prove_ready(c.scalar_plans[owner], owner, ready, c.order, lambda name: None,
                          callbacks={0: {'cpp_name': callback['cpp_name']}})

    def test_real_targets_ternaries_close_without_native_claim(self):
        owner = 'gd_core_items/Exclusive/TimeDilator.gd'
        c = C.Compiler(self.program, copy.deepcopy(self.main))
        ir = c.compile(owner, owner, 'playActivationSound', [], 'void')
        self.assertTrue('if (numeric::truth(' in T.CppEmitter(c.contract).method(ir))
        cfg = copy.deepcopy(self.main); cfg['target_item_ids'] = [395, 472]
        report, _ = C.build(self.program, cfg)
        self.assertFalse(report['native_passed'])
        reasons = [entry['reason'] for row in report['items'] for entry in row['blocked']]
        self.assertFalse(any('TernaryExpr' in reason for reason in reasons))
        self.assertFalse(any('ternary branches' in reason for reason in reasons))
        self.assertFalse(any('INVENTORY' in reason or 'isCooldownActive' in reason for reason in reasons))
        print(json.dumps({'scope': 'two actual ternary targets Source only',
            'body_closed_item_ids': report['body_closed_item_ids'],
            'remaining': {row['item_id']: row['blocked'] for row in report['items']}, 'native_passed': False}))


if __name__ == '__main__':
    unittest.main()
