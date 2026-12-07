"""Source-owned charge emission/table closure;no Native or whole-kind scan."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C

SEND = 'gd_core/CoreItem.gd::sendCharge'
ENTRIES = {'onChargeEnteredCell': ['charge', 'i64'], 'onChargeReceived': ['charge'], 'onChargeLeft': ['charge']}


def charge_closure_contract(program):
    """Root's explicit merge fragment;the Runtime remains owned by ROOT."""
    owner = 'gd_core/CoreEventBus.gd'; fn = program.method(owner, 'emitSignal')[1]
    path = 'native_sim_cpp/versions/1.1.10/gen/shards/shard_12.cpp'
    return {'literal_signal_emits': {'core_bus::emitSignal': {
        'source_method': owner + '::emitSignal', 'receiver_field': 'gd_core/CoreItem.gd::ctx',
        'receiver_path': 'ctx.bus', 'signal': 'charge_emitted', 'payload': ['item'],
        'source_shape': 'self_literal_signal_array_self', 'phase': 'after_setup',
        'cpp': 'h.rule_bus_emit_item({recv}, {arg0}, {signal_key}, {arg1})'}},
        'source_bindings': {'core_bus::emitSignal': {'source': owner, 'method': fn.name,
            'effective_source_sha256': F.sha(program.sources[owner].encode()),
            'method_ast_sha256': F.sha(json.dumps(F.serialize(fn), sort_keys=True, separators=(',', ':'), allow_nan=False).encode()),
            'frozen_cpp': [{'path': path, 'sha256': F.sha((F.ROOT / path).read_bytes())}],
            'scope': 'literal charge_emitted,[self] only;arguments before ctx.bus receiver;emitEvent(no_event) owns logging/queue'}},
        'runtime_table_dependencies': {SEND: {'source_method': SEND,
            'dispatch_mode': 'source_owned_synchronous_runtime_tables', 'entries': list(ENTRIES),
            'frozen_cpp': [{'path': 'native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp',
                            'sha256': F.sha((F.NATIVE / 'versions/1.1.10/gen/shards/shard_00.cpp').read_bytes())}],
            'runtime_cpp': [{'path': 'native_sim_cpp/static_v1/generator/charge_atoms.inc',
                             'sha256': F.sha((Path(__file__).resolve().parent / 'charge_atoms.inc').read_bytes())}]}}}


class ChargeClosureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser, cls.sources, cls.identities = F.load_inputs()
        cls.actual_program = F.Program(cls.parser, cls.sources, cls.identities)

    def program(self, text):
        return F.Program(self.parser, {'gd_core/CoreItem.gd': 'extends Reference\nvar ctx\nfunc sendCharge():\n\tpass\n',
            'gd_core_items/Leaf.gd': 'extends CoreItem\n' + text}, {})

    def contract(self):
        result = charge_closure_contract(self.actual_program)
        # Component fixtures have no real Source identity;all actual probes use
        # the complete unmodified source_bindings plus the real fragment below.
        result.pop('source_bindings')
        result.update({'fields': {'gd_core/CoreItem.gd::ctx': {'type': 'context', 'cpp': 'h.context()', 'readonly': True}},
            'views': {'context': {'cpp': 'static_v1::ContextRef'}, 'core_bus': {'cpp': 'static_v1::CoreBusRef'},
                      'charge': {'cpp': 'static_v1::ChargeRef'}},
            'attributes': {'context::bus': {'type': 'core_bus', 'cpp': 'h.bus({recv})', 'readonly': True}},
            'calls': {SEND: {'args': [], 'result': 'void', 'cpp': 'h.send_charge()', 'dispatches': list(ENTRIES)}},
            'entry_points': {name: {'args': args, 'result': 'void', 'optional': True} for name, args in ENTRIES.items()}})
        return result

    def test_fixed_emit_payload_and_source_argument_order(self):
        c = C.Compiler(self.program('func run():\n\tctx.bus.emitSignal(self,"charge_emitted",[self])\n'), self.contract())
        ir = c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'run', [])
        value = ir['body'][0]['value']; cpp = T.CppEmitter(c.contract).method(ir)
        self.assertEqual(T.evaluation_indices(value), [1, 2, 0])
        self.assertEqual(value.data['binding']['emits_signals'], ['charge_emitted'])
        self.assertEqual([child.type for child in value.children], ['core_bus', 'item', 'item'])
        self.assertIn('h.rule_bus_emit_item(', cpp)
        self.assertIn(', 114, ', cpp)
        self.assertLess(cpp.index('= self;'), cpp.index('h.context()'))
        self.assertNotIn('arrays::', cpp)

    def test_dynamic_signal_payload_and_context_shadow_rejected(self):
        for call, params in [('ctx.bus.emitSignal(self,"unknown",[self])', ''),
            ('ctx.bus.emitSignal(self,key,[self])', 'key:CoreItem'),
            ('ctx.bus.emitSignal(self,"charge_emitted",[])', ''),
            ('ctx.bus.emitSignal(self,"charge_emitted",[self,self])', ''),
            ('ctx.bus.emitSignal(null,"charge_emitted",[self])', ''),
            ('ctx.bus.emitSignal(self,"charge_emitted",[self])', 'ctx:CoreItem')]:
            c = C.Compiler(self.program('func run(' + params + '):\n\t' + call + '\n'), self.contract())
            with self.subTest(call=call, params=params), self.assertRaises(T.Unsupported):
                c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'run', ['item'] if params else [])

    def test_blocked_damage_payload_preserves_schema_and_argument_order(self):
        contract = self.contract()
        contract['literal_signal_emits']['core_bus::emitSignal']['typed_payload_signals'] = {
            'blocked': {'payload': ['damage_result'],
                        'cpp': 'h.rule_bus_emit_damage({recv}, {arg0}, {signal_key}, {arg1})'}}
        program = self.program('func run(result):\n\tctx.bus.emitSignal(self,"blocked",[result])\n')
        compiler = C.Compiler(program, contract)
        ir = compiler.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'run', ['damage_result'])
        value = next(stmt['value'] for stmt in ir['body'] if stmt['op'] == 'eval')
        self.assertEqual(T.evaluation_indices(value), [1, 2, 0])
        self.assertEqual([child.type for child in value.children], ['core_bus', 'item', 'damage_result'])
        self.assertEqual(value.data['binding']['emits_signals'], ['blocked'])
        cpp = T.CppEmitter(compiler.contract).method(ir)
        self.assertIn('h.rule_bus_emit_damage(', cpp)
        self.assertIn(', 111, ', cpp)
        self.assertLess(cpp.index('= v_result;'), cpp.index('h.context()'))

    def test_blocked_payload_contract_cannot_admit_other_signals_or_types(self):
        contract = self.contract()
        binding = contract['literal_signal_emits']['core_bus::emitSignal']
        binding['typed_payload_signals'] = {'blocked': {'payload': ['damage_result'],
            'cpp': 'h.rule_bus_emit_damage({recv}, {arg0}, {signal_key}, {arg1})'}}
        for payload in ('self', 'null', '1'):
            program = self.program('func run():\n\tctx.bus.emitSignal(self,"blocked",[' + payload + '])\n')
            with self.subTest(payload=payload), self.assertRaises(T.Unsupported):
                C.Compiler(program, contract).compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'run', [])
        for replacement in ({'unknown': binding['typed_payload_signals']['blocked']},
                            {'blocked': {'payload': ['item'], 'cpp': binding['cpp']}}):
            changed = copy.deepcopy(contract)
            changed['literal_signal_emits']['core_bus::emitSignal']['typed_payload_signals'] = replacement
            with self.subTest(replacement=replacement), self.assertRaises(T.Unsupported):
                C.Compiler(self.program('func run():\n\tpass\n'), changed)

    def test_source_owned_runtime_cycle_resolves_to_real_entry_ir(self):
        text = 'func onChargeEnteredCell(charge,index):\n\tpass\nfunc onChargeLeft(charge):\n\tpass\n' \
               'func onChargeReceived(charge):\n\tsendCharge()\n'
        c = C.Compiler(self.program(text), self.contract())
        ir = c.entry('gd_core_items/Leaf.gd', 'onChargeReceived')
        self.assertIn(('gd_core_items/Leaf.gd', 'onChargeReceived'), c.pending_runtime_entries)
        c.finalize_runtime_dependencies('gd_core_items/Leaf.gd')
        self.assertEqual(c.resolved_runtime_entries[('gd_core_items/Leaf.gd', 'onChargeReceived')], ir['cpp_name'])
        self.assertEqual(c.required_entries['gd_core_items/Leaf.gd']['onChargeReceived'], ir['cpp_name'])
        self.assertEqual(sum(row['name'] == 'onChargeReceived' for row in c.order), 1)

    def test_missing_optin_and_failed_forward_body_cannot_pass(self):
        text = 'func onChargeEnteredCell(charge,index):\n\tpass\nfunc onChargeLeft(charge):\n\tpass\n' \
               'func onChargeReceived(charge):\n\tsendCharge()\n'
        contract = self.contract(); del contract['runtime_table_dependencies']
        c = C.Compiler(self.program(text), contract)
        with self.assertRaisesRegex(T.Unsupported, 'recursive rule'): c.entry('gd_core_items/Leaf.gd', 'onChargeReceived')
        c = C.Compiler(self.program(text + '\tunbound()\n'), self.contract())
        with self.assertRaises(T.Unsupported): c.entry('gd_core_items/Leaf.gd', 'onChargeReceived')
        with self.assertRaises(T.Unsupported): c.finalize_runtime_dependencies('gd_core_items/Leaf.gd')
        self.assertFalse(c.resolved_runtime_entries)

    def test_plain_ast_recursion_and_other_runtime_atoms_remain_blocked(self):
        c = C.Compiler(self.program('func run():\n\trun()\n'), self.contract())
        with self.assertRaisesRegex(T.Unsupported, 'recursive rule'):
            c.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'run', [])
        for change in ('other_atom', 'entry', 'cpp', 'generic_emit'):
            contract = self.contract(); policy = contract['runtime_table_dependencies'][SEND]
            if change == 'other_atom': contract['runtime_table_dependencies']['other::atom'] = policy
            if change == 'entry': contract['entry_points']['onChargeReceived']['args'] = ['item']
            if change == 'cpp': policy['runtime_cpp'][0]['sha256'] = '0' * 64
            if change == 'generic_emit': contract['literal_signal_emits']['core_bus::emitSignal']['payload'] = ['any']
            with self.subTest(change=change), self.assertRaises(T.Unsupported): C.Compiler(self.program('func run():\n\tpass\n'), contract)

    def test_actual_battery_and_charge_splitter_entry_probes(self):
        p = self.actual_program
        contract = json.loads((Path(__file__).resolve().parent / 'host_contract.json').read_text(encoding='utf8'))
        for key, value in charge_closure_contract(p).items():
            contract.setdefault(key, {}).update(value)
        c = C.Compiler(p, contract)
        owner = 'gd_core_items/Exclusive/Battery.gd'
        ir = c.entry(owner, 'onCombatStart')
        self.assertIn('rule_bus_emit_item', T.CppEmitter(c.contract).method(ir))
        owner = 'gd_core_items/Exclusive/ChargeSplitter.gd'
        ir = c.entry(owner, 'onChargeReceived')
        c.finalize_runtime_dependencies(owner)
        self.assertEqual(ir['result'], 'void')
        self.assertTrue(c.resolved_runtime_entries)
        for leaf, name in c.pending_runtime_entries:
            self.assertIn((leaf, name), c.resolved_runtime_entries)
            self.assertTrue(c.required_entries[leaf][name])


if __name__ == '__main__': unittest.main()
