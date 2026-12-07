"""Seven real Buff connections;pure Source/IR checks,not a battle gate."""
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

HERE = Path(__file__).resolve().parent
KEY = 'gd_core/CoreItem.gd::connectToCharacterBuffs'
LEAF = 'gd_core_items/BuffFanoutProbe.gd'
SIGNALS = ['character_' + name + '_changed' for name in
           ('lucky', 'regeneration', 'vampirism', 'spikes', 'mana', 'empower', 'heat')]


def merge(contract, fragment):
    result = copy.deepcopy(contract)
    for key in ('literal_callback_fanouts', 'source_bindings'):
        result.setdefault(key, {}).update(copy.deepcopy(fragment[key]))
    return result


class CharacterBuffFanoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser, cls.sources, cls.identities = F.load_inputs()
        cls.fragment = json.loads((HERE / 'character_buff_fanout_atoms_contract.json').read_bytes())

    def program(self, text=None, extra=None):
        base = ('extends Reference\nvar ctx\nfunc character():\n\tpass\n'
            'func connectToCharacterBuffs(methodName):\n\tfor buff in CoreConst.getBuffs():\n'
            '\t\tconnectForCombat(character(),character().buffs[buff].signalName,methodName)\n')
        sources = {'gd_core/CoreItem.gd': base, LEAF: 'extends CoreItem\n' + (text or
            'func run():\n\tconnectToCharacterBuffs("changed")\n'
            'func changed(amount,event):\n\tobserve(amount,event)\n')}
        sources.update(extra or {})
        return F.Program(self.parser, sources, {})

    def contract(self, program):
        contract = copy.deepcopy(self.fragment)
        fn = program.method('gd_core/CoreItem.gd', 'connectToCharacterBuffs')[1]
        proof = contract['source_bindings'][KEY]
        proof['effective_source_sha256'] = F.sha(program.sources['gd_core/CoreItem.gd'].encode())
        proof['method_ast_sha256'] = F.sha(json.dumps(F.serialize(fn), sort_keys=True, separators=(',', ':'), allow_nan=False).encode())
        contract['calls'] = {'gd_core/CoreItem.gd::character': {'args': [], 'result': 'character',
            'cpp': 'h.character({self})', 'ready_effect': 'readonly_no_dispatch'},
            'builtin::observe': {'args': ['i64', 'event'], 'result': 'void', 'cpp': 'h.observe({arg0}, {arg1})'},
            'builtin::observe_float': {'args': ['f64', 'event'], 'result': 'void', 'cpp': 'h.observe_float({arg0}, {arg1})'},
            'builtin::effect': {'args': ['i64', 'event'], 'result': 'i64', 'cpp': 'h.effect({arg0}, {arg1})'},
            'builtin::leaf_character': {'args': [], 'result': 'character', 'cpp': 'h.leaf_character()'}}
        return contract

    def lower(self, text=None, program=None, contract=None, args=None):
        program = program or self.program(text)
        compiler = C.Compiler(program, self.contract(program) if contract is None else contract)
        ir = compiler.compile(LEAF, LEAF, 'run', args or [])
        return compiler, ir, T.CppEmitter(compiler.contract).method(ir)

    def test_fourteen_virtual_getters_interleaved_with_seven_ordered_connections(self):
        compiler, ir, cpp = self.lower()
        sequence = ir['body'][0]['value']
        self.assertEqual(sequence.op, 'void_sequence')
        self.assertEqual([call.data['binding']['registered_signal'] for call in sequence.children], SIGNALS)
        keys = [compiler.signals()['by_name'][name]['key'] for name in SIGNALS]
        self.assertEqual(cpp.count('h.character(self)'), 14)
        self.assertEqual(cpp.count('h.rule_connect_character_buff('), 7)
        previous = 0
        for key in keys:
            position = cpp.index('h.rule_connect_character_buff(', previous)
            self.assertEqual(cpp[previous:position].count('h.character(self)'), 2)
            self.assertIn(', ' + str(key) + ', ', cpp[position:cpp.index(';', position)])
            previous = cpp.index(';', position) + 1
        self.assertEqual(len(compiler.callback_order), 1)
        self.assertEqual(compiler.callback_order[0]['payload'], ['i64', 'event'])
        callback = next(row for row in compiler.order if row['name'] == 'changed')
        self.assertIn('h.observe(', T.CppEmitter(compiler.contract).method(callback))

    def test_duplicate_connections_append_and_first_callback_id_is_reused(self):
        compiler, ir, cpp = self.lower('func run():\n\tconnectToCharacterBuffs("changed")\n'
            '\tconnectToCharacterBuffs("changed")\nfunc changed():\n\tpass\n')
        self.assertEqual(cpp.count('rule_connect_character_buff('), 14)
        self.assertEqual(cpp.count('h.character(self)'), 28)
        self.assertEqual(len(compiler.callback_order), 1)
        self.assertEqual(compiler.callback_order[0]['provided'], [])
        calls = [call for stmt in ir['body'] for call in stmt['value'].children]
        self.assertEqual({row.data['binding']['registers_callback'] for row in calls}, {0})

    def test_actual_leaf_virtual_getter_and_lexical_helper_scope(self):
        text = ('func character():\n\treturn leaf_character()\n'
            'func run():\n\tvar character=3\n\tself.connectToCharacterBuffs("changed")\n'
            'func changed():\n\tpass\n')
        compiler, ir, cpp = self.lower(text)
        sequence = ir['body'][-1]['value']
        getters = [value for call in sequence.children for value in call.children]
        lexical = next(row for row in compiler.order if row['name'] == 'character' and row['owner'] == LEAF)
        self.assertTrue(all(value.data['callee_cpp'] == lexical['cpp_name'] for value in getters))
        self.assertEqual(cpp.count(lexical['cpp_name'] + '(h, self)'), 14)
        self.assertIn('h.leaf_character()', T.CppEmitter(compiler.contract).method(lexical))

    def test_callback_actual_owner_annotation_and_discarded_return_effects(self):
        other = 'gd_core_items/OtherBuffFanoutProbe.gd'
        program = self.program(extra={other: 'extends CoreItem\nfunc run():\n\tconnectToCharacterBuffs("changed")\n'
            'func changed(amount:float,event):\n\tobserve_float(amount,event)\n'})
        compiler = C.Compiler(program, self.contract(program))
        compiler.compile(LEAF, LEAF, 'run', [])
        compiler.compile(other, other, 'run', [])
        self.assertEqual([row['leaf'] for row in compiler.callback_order], [LEAF, other])
        self.assertTrue(all(row['payload'] == ['i64', 'event'] for row in compiler.callback_order))
        typed = next(row for row in compiler.order if row['name'] == 'changed' and row['leaf'] == other)
        self.assertEqual([param['type'] for param in typed['params']], ['i64', 'event'])
        self.assertEqual(typed['body'][0]['value'].type, 'f64')
        compiler, _, _ = self.lower('func run():\n\t.connectToCharacterBuffs("changed")\n'
            'func changed(amount,event):\n\treturn effect(amount,event)\n')
        callback = next(row for row in compiler.order if row['name'] == 'changed')
        self.assertEqual(callback['result'], 'void')
        self.assertIn('h.effect(', T.CppEmitter(compiler.contract).method(callback))
        self.assertEqual(callback['body'][-2]['op'], 'eval')
        self.assertEqual(callback['body'][-1], {'op': 'return', 'value': None})

    def test_unknown_handler_dynamic_literal_arity_and_context_reject(self):
        for call in ('connectToCharacterBuffs(self)', 'connectToCharacterBuffs("missing")',
                     'connectToCharacterBuffs()', 'connectToCharacterBuffs("changed",true)'):
            with self.subTest(call=call), self.assertRaises(T.Unsupported):
                self.lower('func run():\n\t' + call + '\nfunc changed():\n\tpass\n')
        for body in ('var ctx\n', ''):
            text = body + 'func run():\n\tconnectToCharacterBuffs("changed")\nfunc changed(a,b,c):\n\tpass\n'
            with self.subTest(body=body), self.assertRaises(T.Unsupported): self.lower(text)

    def test_ready_and_before_setup_calls_are_rejected_without_noop_connections(self):
        compiler, ir, _ = self.lower()
        plan = SimpleNamespace(leaves={LEAF: SimpleNamespace(fields=())}, fields={}, obligations=lambda _: [])
        with self.assertRaisesRegex(T.Unsupported, 'Prepare-only'):
            S.prove_ready(plan, LEAF, ir, compiler.order, lambda _: None)
        lowerer = C.SessionLowerer(compiler, LEAF, LEAF); lowerer.phase = 'init_fields'
        call = compiler.program.method(LEAF, 'run')[1].body[0].expr
        with self.assertRaises(T.Unsupported): compiler.lower_literal_callback_fanout(lowerer, KEY, call.args, '$early')
        program = self.program('func _readyInit():\n\tconnectToCharacterBuffs("changed")\n'
            'func changed():\n\tpass\n')
        with self.assertRaisesRegex(T.Unsupported, 'Prepare-only'):
            C.Compiler(program, self.contract(program)).compile(LEAF, LEAF, '_readyInit', [])
        text = (HERE / 'character_buff_fanout_atoms.inc').read_text(encoding='utf8')
        self.assertIn('s.phase!=battle::Phase::Prepare || second==no_entity', text)
        self.assertIn('rule_connect_for_combat(self,rule_entity_emitter(first),key,callback);', text)
        self.assertNotIn('first==second', text)

    def test_fixed_signals_payload_getter_bridge_and_source_proof_reject_drift(self):
        program = self.program()
        for mode in ('types', 'signals', 'payload', 'getter', 'domain', 'cpp', 'runtime', 'source', 'unknown_family'):
            contract = self.contract(program); row = contract['literal_callback_fanouts'][KEY]
            if mode == 'types': row['ordered_types'].reverse()
            if mode == 'signals': row['ordered_signals'][0] = 'unknown'
            if mode == 'payload': row['payload'] = ['f64', 'event']
            if mode == 'getter': row['getter_entry'] = 'opponent'
            if mode == 'domain': row['execution_domain'] = 'all_lifecycle'
            if mode == 'cpp': row['frozen_cpp'][0]['sha256'] = '0' * 64
            if mode == 'runtime': row['runtime_cpp'][0]['sha256'] = '0' * 64
            if mode == 'source': contract['source_bindings'][KEY]['method_ast_sha256'] = '0' * 64
            if mode == 'unknown_family': contract['literal_callback_fanouts']['gd_core/CoreItem.gd::connectToOpponentBuffs'] = row
            with self.subTest(mode=mode), self.assertRaises(T.Unsupported): C.Compiler(program, contract)

    def test_actual_cupcake_and_wolpertinger_callbacks_close_but_other_blockers_remain(self):
        program = F.Program(self.parser, self.sources, self.identities)
        contract = merge(json.loads((HERE / 'host_contract.json').read_bytes()), self.fragment)
        for leaf, method in [('gd_core_items/Exclusive/CupcakeStaff.gd', 'onBuffsChanged'),
                             ('gd_core_items/Wolpertinger.gd', 'onBuffChanged')]:
            compiler = C.Compiler(program, contract)
            ir = compiler.compile(leaf, leaf, 'onPrepare', [])
            cpp = T.CppEmitter(compiler.contract).method(ir)
            self.assertEqual(cpp.count('rule_connect_character_buff('), 7)
            callbacks = [row for row in compiler.callback_order if row['leaf'] == leaf]
            self.assertEqual([(row['name'], row['payload']) for row in callbacks], [(method, ['i64', 'event'])])
        # This package never provides a Dict type/field or a generic Event
        # getter. Agility retains its independently reported callback blocker.
        self.assertNotIn('fields', self.fragment)
        compiler = C.Compiler(program, contract)
        with self.assertRaises(T.Unsupported):
            compiler.compile('gd_core_items/Exclusive/AmuletofAgility.gd',
                'gd_core_items/Exclusive/AmuletofAgility.gd', 'onPrepare', [])


if __name__ == '__main__': unittest.main()
