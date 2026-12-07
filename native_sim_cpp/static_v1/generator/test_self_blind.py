"""Own-Character Blind109 shared bridge; Source/call ordering only, no Native."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
from source_identifier_projection import cpp_function


class SelfBlindTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).parent
        cls.program = F.load_program()
        cls.fragment = json.loads((cls.root / 'self_blind_contract.json').read_bytes())
        cls.main = json.loads((cls.root / 'host_contract.json').read_bytes())
        cls.hit = json.loads((cls.root / 'damage_hit_contract.json').read_bytes())

    def config(self, hit=False):
        cfg = copy.deepcopy(self.main)
        for fragment in ([self.hit, self.fragment] if hit else [self.fragment]):
            for table in ('calls', 'source_bindings', 'dependency_source_bindings', 'attributes', 'attribute_source_bindings'):
                cfg.setdefault(table, {}).update(copy.deepcopy(fragment.get(table, {})))
        return cfg

    def test_actual_source_enum_and_frozen_cpp_name_blind_not_poison(self):
        owner, fn = self.program.method('gd_core/CoreItem.gd', 'selfInflictBlind')
        self.assertEqual(owner, 'gd_core/CoreItem.gd')
        call = fn.body[0].expr
        self.assertEqual(F.symbol_path(call.callee), 'giveStacks')
        self.assertEqual(F.symbol_path(call.args[0].callee), 'character')
        self.assertEqual(F.symbol_path(call.args[1]), 'CoreConst.EventType.Blind')
        self.assertEqual([F.symbol_path(arg) for arg in call.args[2:]], ['amount', 'triggerEvent'])
        enum = next(row for row in self.program.classes['gd_core/CoreConst.gd'].decl.enums if row.name == 'EventType')
        self.assertEqual((dict(enum.members)['Poison'], dict(enum.members)['Blind']), (108, 109))
        row = self.fragment['original_cpp_function']
        cpp = cpp_function(row['path'], row['marker'])
        self.assertEqual(F.sha(cpp.encode()), row['function_sha256'])
        self.assertIn('gd::GdVal::from_int(109LL)', cpp)
        self.assertNotIn('gd::GdVal::from_int(108LL)', cpp)

    def test_three_raw_numeric_tags_parent_shapes_and_source_bindings(self):
        cfg = self.config()
        compiler = C.Compiler(self.program, cfg)
        key = 'gd_core/CoreItem.gd::selfInflictBlind'
        self.assertEqual(len(cfg['calls'][key]), 6)
        for typ in ('i64', 'f64', 'bool'):
            for parent in ([], ['event']):
                row = compiler.select_binding(key, [typ] + parent)
                self.assertEqual(row['result'], 'event')
                self.assertEqual(row['dispatches'], ['character'])
                self.assertEqual(row['emits_signals'], ['character_blind_changed'])
        # Existing same-CPP numeric join transports only the saved active
        # Int/Float tag; this package adds no union or Null transport rule.
        joined = compiler.select_binding(key, [T.EVOLVING_NUMERIC])
        self.assertEqual(joined['numeric_join'], [0])
        self.assertIn('numeric_value::visit', joined['cpp'])
        for args in (['null'], ['item'], ['i64', 'i64'], ['i64', 'damage_result']):
            with self.subTest(args=args), self.assertRaises(T.Unsupported): compiler.select_binding(key, args)
        changed = self.config()
        changed['source_bindings'][key]['method_ast_sha256'] = '0' * 64
        with self.assertRaises(T.Unsupported): C.Compiler(self.program, changed)

    def test_helper_retains_character_before_guard_and_existing_float_round_null_order(self):
        cpp = (self.root / 'self_blind_atoms.inc').read_text(encoding='utf8')
        self.assertLess(cpp.index('rule_character(self)'), cpp.index('return rule_random_stack_give('))
        self.assertIn('rule_random_stack_give(self,target,109,amount,parent)', cpp)
        self.assertNotIn('rule_opponent', cpp)
        self.assertNotIn('if(', cpp)
        self.assertNotIn('numeric::as_int', cpp)
        shared = (self.root / 'random_stack_atoms.inc').read_text(encoding='utf8')
        self.assertLess(shared.index('if(!numeric::gt(amount,I64{0}))'),
                        shared.index('const volatile F64 rounded=numeric::round(numeric::mul(amount,'))
        self.assertLess(shared.index('const volatile F64 rounded=numeric::round(numeric::mul(amount,'),
                        shared.index('if(target==no_entity)return no_event;'))
        self.assertLess(shared.index('if(target==no_entity)return no_event;'),
                        shared.index('const I64 count=numeric::as_int(rounded)'))
        for path, expected in self.fragment['support_implementation_sha256'].items():
            self.assertEqual(F.sha((F.ROOT / path).read_bytes()), expected)

    def compile_probe(self, expression, calls=None):
        owner = 'gd_core_items/SelfBlindProbe.gd'
        sources = dict(self.program.sources)
        sources[owner] = 'extends CoreItem\nfunc run():\n\treturn ' + expression + '\n'
        program = F.Program(self.program.parser, sources, self.program.identities)
        # Synthetic call shapes need only this fragment, not repeated full
        # Main policy/Source closure authentication for each scalar literal.
        cfg = copy.deepcopy(self.fragment)
        cfg['entry_points'] = {'character': {'args': [], 'result': 'character'}}
        character = 'gd_core/CoreItem.gd::character'
        cfg['calls'][character] = copy.deepcopy(self.main['calls'][character])
        cfg['source_bindings'][character] = copy.deepcopy(self.main['source_bindings'][character])
        cfg['calls'].update(calls or {})
        compiler = C.Compiler(program, cfg)
        ir = compiler.compile(owner, owner, 'run', [], 'event')
        return T.CppEmitter(compiler.contract).method(ir)

    def test_source_args_evaluate_before_actual_shared_character_lookup(self):
        calls = {'builtin::nextAmount': {'args': [], 'result': 'i64', 'cpp': 'h.next_amount()'},
                 'builtin::nextParent': {'args': [], 'result': 'event', 'cpp': 'h.next_parent()'}}
        cpp = self.compile_probe('selfInflictBlind(nextAmount(),nextParent())', calls)
        self.assertLess(cpp.index('h.next_amount()'), cpp.index('h.next_parent()'))
        self.assertLess(cpp.index('h.next_parent()'), cpp.index('h.rule_self_inflict_blind('))
        for amount in ('0', '-2', '0.5', 'true'):
            for tail in ('', ',null'):
                self.assertIn('h.rule_self_inflict_blind(', self.compile_probe('selfInflictBlind(' + amount + tail + ')'))
        with self.assertRaises(T.Unsupported): self.compile_probe('selfInflictBlind(null)')

    def test_combined_real_molten_leaves_close_without_native_claim(self):
        cfg = self.config(hit=True)
        cfg['target_item_ids'] = [290, 291]
        report, _ = C.build(self.program, cfg)
        self.assertEqual(report['body_closed_item_ids'], [290, 291])
        self.assertTrue(all(not row['blocked'] for row in report['items']))
        self.assertFalse(report['native_passed'])
        print(json.dumps({'scope': '290/291 hit setter + own Blind109 Source only',
            'body_closed_item_ids': report['body_closed_item_ids'], 'native_passed': False}))


if __name__ == '__main__':
    unittest.main()
