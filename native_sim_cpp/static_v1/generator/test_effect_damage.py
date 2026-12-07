"""Owned effect-Source contract/IR only;the actual engine fixture is C++.

No reference DLL is loaded here and no Python damage algorithm is a substitute
for the separate actual-include component or whole-battle differential gate.
"""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import compile_rules as C
import typed_pass as T

HERE = Path(__file__).resolve().parent
KEY = 'gd_core/CoreItem.gd::dealEffectDamage'
LEAF = 'gd_core_items/EffectDamageProbe.gd'
DARKNESS = 'gd_core_items/Exclusive/AmuletofDarkness.gd'


class EffectDamageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = F.load_program()
        cls.fragment = json.loads((HERE / 'effect_damage_atoms_contract.json').read_bytes())
        cls.contract = json.loads((HERE / 'host_contract.json').read_bytes())
        for key in ('calls', 'source_bindings'):
            cls.contract.setdefault(key, {}).update(copy.deepcopy(cls.fragment[key]))
        sources = dict(cls.program.sources)
        sources[LEAF] = ('extends CoreItem\n'
            'func omitted():\n\treturn dealEffectDamage(3)\n'
            'func explicit(parent):\n\treturn dealEffectDamage(3.5,parent,null)\n'
            'func null_parent():\n\treturn dealEffectDamage(3,null,null)\n'
            'func bool_amount():\n\treturn dealEffectDamage(true)\n'
            'func source_argument(source):\n\treturn dealEffectDamage(3,null,source)\n')
        cls.probe = F.Program(cls.program.parser, sources, cls.program.identities)

    def test_fixed_tags_and_source_parent_domains(self):
        compiler = C.Compiler(self.program, self.contract)
        rows = self.fragment['calls'][KEY]
        self.assertEqual(len(rows), 10)
        for amount in ('i64', 'f64'):
            for tail in ([], ['event'], ['null'], ['event', 'null'], ['null', 'null']):
                row = compiler.select_binding(KEY, [amount] + tail)
                self.assertEqual(row['result'], 'damage_result')
                self.assertIn('rule_deal_effect_damage_owned', row['cpp'])
                self.assertEqual(row['phase'], 'after_setup')
                self.assertNotIn('emits_signals', row)
                self.assertEqual(row['dispatches'], ['character', 'opponent',
                    'onPreDealDamage_early', 'onPreDealDamage_late', 'onDealtDamage'])
        for args in (['bool'], ['null'], ['damage_source'], ['f64', 'item'],
                     ['f64', 'event', 'damage_source'], ['i64', 'null', 'damage_source']):
            with self.subTest(args=args), self.assertRaises(T.Unsupported):
                compiler.select_binding(KEY, args)

    def test_int_float_visitor_saves_amount_and_parent_before_active_branch(self):
        compiler = C.Compiler(self.program, self.contract)
        rows = self.fragment['calls'][KEY]
        for tail in ([], ['event']):
            types = [T.EVOLVING_NUMERIC] + tail
            joined = compiler.select_binding(KEY, types)
            self.assertEqual(joined['numeric_join'], [0])
            self.assertIn('numeric_value::visit', joined['cpp'])
            self.assertEqual(joined['args'], types)
            # Both active tags use the same effect/dispatch/result contract;
            # the saved Value is unwrapped only inside the active visitor.
            actual = [compiler.select_binding(KEY, [tag] + tail) for tag in ('i64', 'f64')]
            self.assertEqual({k: v for k, v in actual[0].items() if k != 'args'},
                             {k: v for k, v in actual[1].items() if k != 'args'})
            for tag, literal, factory in (('i64', 3, 'from_int'), ('f64', 3.5, 'from_float')):
                amount = T.Value(T.EVOLVING_NUMERIC, 'number_wrap', [T.Value(tag, 'literal', data=literal)])
                children = [amount]
                if tail:
                    children.append(T.Value('event', 'call', [], {'receiver': False,
                        'binding': {'cpp': 'h.next_parent()', 'result': 'event'}}))
                value = T.Value('damage_result', 'call', children,
                    {'key': KEY, 'receiver': False, 'binding': joined})
                lines, result = T.CppEmitter(compiler.contract).expr(value, '    ')
                cpp = '\n'.join(lines)
                self.assertIsNotNone(result)
                self.assertEqual(cpp.count('numeric_value::visit('), 1)
                self.assertEqual(cpp.count('h.rule_deal_effect_damage_owned('), 1)
                self.assertLess(cpp.index('Value::' + factory), cpp.index('numeric_value::visit('))
                if tail:
                    self.assertEqual(cpp.count('h.next_parent()'), 1)
                    self.assertLess(cpp.index('Value::' + factory), cpp.index('h.next_parent()'))
                    self.assertLess(cpp.index('h.next_parent()'), cpp.index('numeric_value::visit('))
        for args in ([T.EVOLVING_NUMERIC, 'null'],
                     [T.EVOLVING_NUMERIC, 'event', 'null'],
                     [T.EVOLVING_NUMERIC, 'null', 'null'],
                     [T.EVOLVING_NUMERIC, 'event', 'damage_source']):
            with self.subTest(args=args), self.assertRaises(T.Unsupported):
                compiler.select_binding(KEY, args)
        disabled = copy.deepcopy(self.contract)
        disabled['numeric_evolution']['enabled'] = False
        self.assertIsNone(T.join_numeric_bindings(disabled, rows, [T.EVOLVING_NUMERIC], KEY))

    def test_omitted_parent_does_not_infer_caller_event(self):
        compiler = C.Compiler(self.probe, self.contract)
        ir = compiler.compile(LEAF, LEAF, 'omitted', [])
        cpp = T.CppEmitter(compiler.contract).method(ir)
        self.assertEqual(ir['result'], 'damage_result')
        self.assertIn('h.rule_deal_effect_damage_owned(self,', cpp)
        self.assertNotIn('parent', cpp)
        self.assertNotIn('activate', cpp)

    def test_explicit_parent_and_null_selectors_have_fixed_shapes(self):
        compiler = C.Compiler(self.probe, self.contract)
        ir = compiler.compile(LEAF, LEAF, 'explicit', ['event'])
        cpp = T.CppEmitter(compiler.contract).method(ir)
        self.assertEqual(ir['params'][0]['type'], 'event')
        self.assertIn('EventId v_parent', cpp)
        self.assertIn('h.rule_deal_effect_damage_owned(self,', cpp)
        self.assertNotIn('DamageId source', cpp)
        ir = compiler.compile(LEAF, LEAF, 'null_parent', [])
        cpp = T.CppEmitter(compiler.contract).method(ir)
        self.assertIn('no_event', cpp)
        for name, args in (('bool_amount', []), ('source_argument', ['damage_source'])):
            with self.subTest(name=name), self.assertRaises(T.Unsupported):
                compiler.compile(LEAF, LEAF, name, args)

    def test_actual_darkness_methods_have_no_remaining_ir_blocker(self):
        compiler = C.Compiler(self.program, self.contract)
        activated = compiler.compile(DARKNESS, DARKNESS, 'onItemActivated', ['event'])
        compiler.compile(DARKNESS, DARKNESS, 'onPrepare', [])
        cpp = '\n'.join(T.CppEmitter(compiler.contract).method(row) for row in compiler.order)
        self.assertEqual(activated['result'], 'void')
        self.assertIn('h.rule_deal_effect_damage_owned(', cpp)
        self.assertNotIn('damage::item_attack', (HERE / 'effect_damage_atoms.inc').read_text())

    def test_effective_source_and_cpp_identities_are_enforced(self):
        for key, field in ((KEY, 'method_ast_sha256'),
                           ('effect_damage::gd_core/CoreDamageSource.gd::updateEffect', 'effective_source_sha256')):
            bad = copy.deepcopy(self.contract)
            bad['source_bindings'][key][field] = '0' * 64
            with self.subTest(key=key), self.assertRaises(T.Unsupported):
                C.Compiler(self.program, bad)
        bad = copy.deepcopy(self.contract)
        bad['source_bindings'][KEY]['frozen_cpp'][0]['sha256'] = '0' * 64
        with self.assertRaises(T.Unsupported):
            C.Compiler(self.program, bad)

    def test_field_and_implementation_evidence_matches_current_source(self):
        for proof in self.fragment['field_source_proofs']:
            info = self.program.classes[proof['source']]
            decl = next(v for v in info.decl.vars if v.name == proof['field'])
            serialized = json.dumps(F.serialize(decl), sort_keys=True, separators=(',', ':'), allow_nan=False)
            self.assertEqual(F.sha(serialized.encode()), proof['field_ast_sha256'])
            self.assertEqual(F.sha(self.program.sources[info.source].encode()), proof['effective_source_sha256'])
            self.assertEqual(decl.type_ann, proof['annotation'])
        for ref in self.fragment['implementation']:
            self.assertEqual(F.sha((F.ROOT / ref['path']).read_bytes()), ref['sha256'])

    def test_owned_in_place_update_precedes_target_and_shared_engine(self):
        from source_identifier_projection import cpp_function
        text = (HERE / 'effect_damage_atoms.inc').read_text()
        owned=cpp_function(str(HERE / 'effect_damage_atoms.inc'),'DamageId rule_deal_effect_damage_owned(')
        helper=cpp_function(str(HERE / 'effect_damage_atoms.inc'),'DamageId rule_deal_effect_damage_source(')
        guard=owned[owned.index('{')+1:owned.index('    return rule_deal_effect_damage_source(')].strip()
        self.assertEqual(F.sha(guard.encode()),'0fd763f67d06ff3c5fc525b072b032289afe2c4dba19774c926d04ecd49d5c21')
        body=helper[helper.index('source.origin=self;'):helper.rfind('}')].strip()
        self.assertEqual(F.sha(body.encode()),'770a73b18a595b4bf1d6300c0e90d131823fab6f4e55ebe64c29b5c19639d069')
        self.assertEqual(owned.count('return rule_deal_effect_damage_source(self,amount,parent,source);'),1)
        positions=[helper.index(token)for token in ('source.origin=self','rule_character(self)',
            'numeric::add(','numeric::mul(amount,factor)','numeric::mul(first,s.item(self).bonus_damage_factor)',
            'damage::set_damage(','source.crit_chance=','rule_opponent(self)','damage::take_damage(')]
        self.assertEqual(positions,sorted(positions))
        self.assertIn('!source.initialized',owned)
        self.assertIn('handle!=static_cast<DamageId>(self)',owned)
        for token in ('source.flags=','source.types[','source.accuracy=',
                      'source=damage::source','item_attack(','rule_activate('):
            self.assertNotIn(token,text)

if __name__ == '__main__':
    unittest.main()
