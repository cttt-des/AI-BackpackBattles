"""Source-bound fixed debuff callbacks;no String value or reflective dispatch."""
import copy
import json
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
import state_layout as S

KEY = 'gd_core/CoreItem.gd::connectToOpponentDebuffs'
SIGNALS = ['character_poison_changed', 'character_blind_changed', 'character_cold_changed']


def literal_callback_fanout_contract(program):
    owner, method = KEY.rsplit('::', 1); fn = program.method(owner, method)[1]
    paths = ['native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp',
             'native_sim_cpp/versions/1.1.10/gen/shards/shard_02.cpp',
             'native_sim_cpp/versions/1.1.10/gen/shards/shard_06.cpp']
    refs = [{'path': path, 'sha256': F.sha((F.ROOT / path).read_bytes())} for path in paths]
    return {'literal_callback_fanouts': {KEY: {'source_method': KEY, 'ordered_types': [108, 109, 110],
        'ordered_signals': SIGNALS.copy(), 'payload': ['i64', 'event'], 'getter_entry': 'opponent',
        'execution_domain': 'prepare_nonnull_signal_owner', 'phase': 'after_setup', 'forbidden_during_ready': True,
        'cpp': 'h.rule_connect_opponent_debuff({self}, {arg0}, {arg1}, {signal_key}, {callback_id})',
        'frozen_cpp': copy.deepcopy(refs)}},
        'source_bindings': {KEY: {'source': owner, 'method': method,
            'effective_source_sha256': F.sha(program.sources[owner].encode()),
            'method_ast_sha256': F.sha(json.dumps(F.serialize(fn), sort_keys=True, separators=(',', ':'), allow_nan=False).encode()),
            'frozen_cpp': refs,
            'scope': 'Prepare-only literal callback;108/109/110;two virtual opponent calls then one connection per iteration;'
                     'second Character must be nonnull,first retains its independent emitter identity'}}}


class LiteralCallbackFanoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser, cls.sources, cls.identities = F.load_inputs()

    def program(self, text=None):
        base = 'extends Reference\nvar ctx\nfunc opponent():\n\tpass\n' \
            'func connectToOpponentDebuffs(methodName):\n\tfor debuff in CoreConst.getDebuffs():\n' \
            '\t\tconnectForCombat(opponent(),opponent().buffs[debuff].signalName,methodName)\n'
        return F.Program(self.parser, {'gd_core/CoreItem.gd': base,
            'gd_core_items/Leaf.gd': 'extends CoreItem\n' + (text or
                'func run():\n\tconnectToOpponentDebuffs("changed")\nfunc changed(amount,event):\n\tobserve(amount,event)\n')}, {})

    def contract(self, p):
        result = literal_callback_fanout_contract(p)
        result['calls'] = {'gd_core/CoreItem.gd::opponent': {'args': [], 'result': 'character',
            'cpp': 'h.opponent({self})', 'ready_effect': 'readonly_no_dispatch'},
            'builtin::observe': {'args': ['i64', 'event'], 'result': 'void', 'cpp': 'h.observe({arg0},{arg1})'}}
        return result

    def compile(self, text=None, p=None, contract=None):
        p = p or self.program(text)
        c = C.Compiler(p, contract or self.contract(p))
        ir = c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'run', [])
        return c, ir, T.CppEmitter(c.contract).method(ir)

    def test_ordered_six_getters_three_connections_one_leaf_callback(self):
        c, ir, cpp = self.compile()
        value = ir['body'][0]['value']
        self.assertEqual(value.op, 'void_sequence')
        self.assertEqual([child.data['binding']['registered_signal'] for child in value.children], SIGNALS)
        self.assertEqual(len(c.callback_order), 1)
        self.assertEqual(c.callback_order[0]['payload'], ['i64', 'event'])
        self.assertEqual(cpp.count('h.opponent(self)'), 6)
        self.assertEqual(cpp.count('h.rule_connect_opponent_debuff'), 3)
        positions = [cpp.index('h.rule_connect_opponent_debuff')]
        positions += [cpp.index('h.rule_connect_opponent_debuff', positions[-1] + 1)]
        positions += [cpp.index('h.rule_connect_opponent_debuff', positions[-1] + 1)]
        boundaries = [-1] + positions
        for begin, end in zip(boundaries, positions): self.assertEqual(cpp[begin + 1:end].count('h.opponent(self)'), 2)
        self.assertLess(cpp.index(', 11, '), cpp.index(', 106, '))
        self.assertLess(cpp.index(', 106, '), cpp.index(', 107, '))
        self.assertIn('h.observe(', T.CppEmitter(c.contract).method(next(row for row in c.order if row['name'] == 'changed')))

    def test_implicit_explicit_and_super_preserve_actual_source_binding(self):
        for call in ('connectToOpponentDebuffs("changed")', 'self.connectToOpponentDebuffs("changed")',
                     '.connectToOpponentDebuffs("changed")'):
            with self.subTest(call=call):
                _, _, cpp = self.compile('func run():\n\t' + call + '\nfunc changed():\n\tpass\n')
                self.assertEqual(cpp.count('rule_connect_opponent_debuff'), 3)

    def test_dynamic_missing_callback_wrong_arity_and_context_reject(self):
        for call in ('connectToOpponentDebuffs(self)', 'connectToOpponentDebuffs("missing")',
                     'connectToOpponentDebuffs()', 'connectToOpponentDebuffs("changed",true)'):
            with self.subTest(call=call), self.assertRaises(T.Unsupported):
                self.compile('func run():\n\t' + call + '\nfunc changed():\n\tpass\n')
        shadowed = self.program('var ctx\nfunc run():\n\tconnectToOpponentDebuffs("changed")\nfunc changed():\n\tpass\n')
        with self.assertRaisesRegex(T.Unsupported, 'actual leaf context'): self.compile(p=shadowed)

    def test_prepare_only_fanout_cannot_be_proved_as_ready(self):
        c, ir, _ = self.compile()
        leaf = 'gd_core_items/Leaf.gd'
        plan = SimpleNamespace(leaves={leaf: SimpleNamespace(fields=())}, fields={}, obligations=lambda leaf: [])
        with self.assertRaisesRegex(T.Unsupported, 'Prepare-only'):
            S.prove_ready(plan, leaf, ir, c.order, lambda entry: None)

    def test_source_order_policy_cpp_and_payload_changes_reject(self):
        for change in ('order', 'payload', 'phase', 'cpp', 'proof'):
            p = self.program(); contract = self.contract(p); row = contract['literal_callback_fanouts'][KEY]
            if change == 'order': row['ordered_types'] = [109, 108, 110]
            if change == 'payload': row['payload'] = ['f64', 'event']
            if change == 'phase': row['execution_domain'] = 'all_lifecycle'
            if change == 'cpp': row['frozen_cpp'][0]['sha256'] = '0' * 64
            if change == 'proof': del contract['source_bindings'][KEY]
            with self.subTest(change=change), self.assertRaises(T.Unsupported): C.Compiler(p, contract)

    def test_actual_darksaber_probe_and_corrupted_origin_block_remains_explicit(self):
        p = F.Program(self.parser, self.sources, self.identities)
        contract = json.loads((Path(__file__).resolve().parent / 'host_contract.json').read_text(encoding='utf8'))
        contract.pop('origin_item_guards', None) # This test owns the fanout-only boundary even after Root enables Origin guards.
        for key, value in literal_callback_fanout_contract(p).items(): contract.setdefault(key, {}).update(value)
        c = C.Compiler(p, contract)
        owner = 'gd_core_items/Darksaber.gd'
        ir = c.compile(owner, owner, 'onPrepare', [])
        self.assertEqual(T.CppEmitter(c.contract).method(ir).count('rule_connect_opponent_debuff'), 3)
        owner = 'gd_core_items/Gems/CorruptedCrystal.gd'
        with self.assertRaisesRegex(T.Unsupported, 'IsExpr'):
            c.compile(owner, owner, 'prepareArmor', [])


if __name__ == '__main__': unittest.main()
