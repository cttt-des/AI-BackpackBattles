"""Two explicit Potion signal extensions of the fixed self/item emit shape."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
import test_charge_closure as Q


def potion_literal_signal_contract(program):
    fragment = Q.charge_closure_contract(program)
    result = {key: fragment[key] for key in ('literal_signal_emits', 'source_bindings')}
    result['literal_signal_emits']['core_bus::emitSignal']['additional_signals'] = ['potion_triggered', 'potion_emptied']
    result['source_bindings']['core_bus::emitSignal']['scope'] = (
        'Only charge_emitted/potion_triggered/potion_emptied;exact self,literal,[self],ctx.bus;'
        'Source arguments before receiver;emitEvent(no_event) owns logging/queue')
    return result


class PotionLiteralSignalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser, cls.sources, cls.identities = F.load_inputs()
        cls.actual = F.Program(cls.parser, cls.sources, cls.identities)

    def fixture(self, call, extra=None):
        # Reuse the frozen fixed-shape component scaffold,not its whole tests.
        scaffold = Q.ChargeClosureTests()
        scaffold.parser, scaffold.actual_program = self.parser, self.actual
        p = scaffold.program('func run():\n\t' + call + '\n')
        c = scaffold.contract()
        c['literal_signal_emits']['core_bus::emitSignal']['additional_signals'] = (
            ['potion_triggered', 'potion_emptied'] if extra is None else extra)
        return p,c

    def test_two_catalog_signals_fixed_payload_order_and_ready_metadata(self):
        for name,key in [('potion_triggered',119),('potion_emptied',118)]:
            p,c = self.fixture('ctx.bus.emitSignal(self,"' + name + '",[self])')
            compiler = C.Compiler(p,c)
            ir = compiler.compile('gd_core_items/Leaf.gd','gd_core_items/Leaf.gd','run',[])
            value=ir['body'][0]['value']; cpp=T.CppEmitter(compiler.contract).method(ir)
            with self.subTest(name=name):
                self.assertEqual(T.evaluation_indices(value),[1,2,0])
                self.assertEqual(value.data['binding']['emits_signals'],[name])
                self.assertEqual([v.type for v in value.children],['core_bus','item','item'])
                self.assertIn(', ' + str(key) + ', ',cpp)
                self.assertLess(cpp.index('= self;'),cpp.index('h.context()'))

    def test_old_charge_only_contract_remains_compatible(self):
        p,c = self.fixture('ctx.bus.emitSignal(self,"charge_emitted",[self])',[])
        compiler=C.Compiler(p,c)
        self.assertEqual(compiler.compile('gd_core_items/Leaf.gd','gd_core_items/Leaf.gd','run',[])['result'],'void')
        p,c=self.fixture('ctx.bus.emitSignal(self,"potion_triggered",[self])',[])
        with self.assertRaises(T.Unsupported):C.Compiler(p,c).compile('gd_core_items/Leaf.gd','gd_core_items/Leaf.gd','run',[])

    def test_used_heat_preserves_event_payload_and_source_argument_order(self):
        scaffold = Q.ChargeClosureTests()
        scaffold.parser, scaffold.actual_program = self.parser, self.actual
        p = scaffold.program('func run(event):\n\tctx.bus.emitSignal(self,"used_heat",[event])\n')
        c = scaffold.contract()
        c['literal_signal_emits']['core_bus::emitSignal']['typed_payload_signals'] = {
            'used_heat': {'payload': ['event'],
                'cpp': 'h.rule_bus_emit_event({recv}, {arg0}, {signal_key}, {arg1})'}}
        compiler = C.Compiler(p, c)
        ir = compiler.compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'run', ['event'])
        value = ir['body'][-1]['value']
        self.assertEqual(T.evaluation_indices(value), [1, 2, 0])
        self.assertEqual([v.type for v in value.children], ['core_bus', 'item', 'event'])
        self.assertEqual(value.data['binding']['emits_signals'], ['used_heat'])
        cpp = T.CppEmitter(compiler.contract).method(ir)
        self.assertIn('h.rule_bus_emit_event(', cpp)
        self.assertIn(', 121, ', cpp)

    def test_used_heat_does_not_accept_item_payload_or_another_schema(self):
        p, c = self.fixture('ctx.bus.emitSignal(self,"used_heat",[self])')
        c['literal_signal_emits']['core_bus::emitSignal']['typed_payload_signals'] = {
            'used_heat': {'payload': ['event'],
                'cpp': 'h.rule_bus_emit_event({recv}, {arg0}, {signal_key}, {arg1})'}}
        with self.assertRaisesRegex(T.Unsupported, 'fixed typed domain'):
            C.Compiler(p, c).compile('gd_core_items/Leaf.gd', 'gd_core_items/Leaf.gd', 'run', [])
        c['literal_signal_emits']['core_bus::emitSignal']['typed_payload_signals']['used_heat']['payload'] = ['item']
        with self.assertRaisesRegex(T.Unsupported, 'exact blocked DamageResult or used_heat Event'):
            C.Compiler(p, c)

    def test_dynamic_other_signal_and_payload_shapes_reject(self):
        for call in ('ctx.bus.emitSignal(self,"activated",[self])',
                     'ctx.bus.emitSignal(self,self,[self])',
                     'ctx.bus.emitSignal(self,"potion_triggered",[])',
                     'ctx.bus.emitSignal(self,"potion_emptied",[self,self])'):
            p,c=self.fixture(call)
            with self.subTest(call=call),self.assertRaises(T.Unsupported):
                C.Compiler(p,c).compile('gd_core_items/Leaf.gd','gd_core_items/Leaf.gd','run',[])
        for extra in (['activated'],['potion_triggered','potion_triggered'], '*'):
            p,c=self.fixture('ctx.bus.emitSignal(self,"potion_triggered",[self])',extra)
            with self.subTest(extra=extra),self.assertRaises(T.Unsupported):C.Compiler(p,c)

    def test_actual_potion_methods_compile_with_real_leaf_dispatch(self):
        p=self.actual
        c=json.loads((Path(__file__).resolve().parent/'host_contract.json').read_text(encoding='utf8'))
        c.pop('unused_literal_null_formals',None) # This earlier component tests only the emission extension.
        for key,value in potion_literal_signal_contract(p).items():c.setdefault(key,{}).update(copy.deepcopy(value))
        compiler=C.Compiler(p,c)
        leaf='gd_core_items/ManaPotion.gd';owner='gd_core_items/Potion.gd'
        for name,args in [('triggerPotion',['event']),('activate',['damage_result','bool','bool','i64','bool'])]:
            with self.subTest(name=name):
                ir=compiler.compile(leaf,owner,name,args)
                cpp=T.CppEmitter(compiler.contract).method(ir)
                self.assertEqual(ir['result'],'void')
                self.assertIn('rule_bus_emit_item',cpp)
        with self.assertRaisesRegex(T.Unsupported,r'activate.params\[3\].default'):
            compiler.compile(leaf,owner,'activate',[])
        try:
            compiler.compile(leaf,leaf,'onManaChanged',['i64','event'])
        except T.Unsupported as error:
            self.assertTrue(any(gap in str(error) for gap in ('item::triggerPotion','activate.params[3].default')))
            # Independent external-dispatch/unused-default gaps,not an emission pass.


if __name__=='__main__':unittest.main()
