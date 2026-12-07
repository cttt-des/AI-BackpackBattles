"""Two exact Source bridges;pure emission checks,not Native or kind admission."""
import copy
import json
from pathlib import Path
import unittest

import frontend as F
import compile_rules as C
import typed_pass as T


class AttackEffectDamageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=F.load_program()
        cls.root=Path(__file__).parent
        cls.fragment=json.loads((cls.root/'attack_effect_damage_atoms_contract.json').read_bytes())
        cls.cfg=json.loads((cls.root/'host_contract.json').read_bytes())
        for table in ('calls','entry_points','source_bindings'):
            cls.cfg.setdefault(table,{}).update(copy.deepcopy(cls.fragment[table]))

    def test_source_and_implementation_bindings(self):
        for key,row in self.fragment['source_bindings'].items():
            with self.subTest(key=key):
                owner,fn=self.program.method(row['source'],row['method'])
                self.assertEqual(owner,row['source'])
                self.assertEqual(F.sha(self.program.sources[owner].encode()),row['effective_source_sha256'])
                self.assertEqual(F.sha(json.dumps(F.serialize(fn),sort_keys=True,separators=(',',':')).encode()),row['method_ast_sha256'])
        for row in self.fragment['runtime_cpp']:
            self.assertEqual(F.sha((F.ROOT/row['path']).read_bytes()),row['sha256'])

    def test_hungry_actual_callback_keeps_i64_amount_and_existing_fp_chain(self):
        c=C.Compiler(self.program,self.cfg)
        leaf='gd_core_items/HungryBlade.gd'
        c.entry(leaf,'onPrepare')
        callback=next(ir for ir in c.order if ir['leaf']==leaf and ir['name']=='onVampirismChanged')
        self.assertEqual([p['type'] for p in callback['params']],['i64','event'])
        cpp=T.CppEmitter(c.contract).method(callback)
        self.assertIn('h.rule_bound_add_max_damage',cpp)
        self.assertEqual(self.cfg['calls']['gd_core/CoreItem.gd::addMaxDamage']['args'],['i64'])
        c.entry(leaf,'_readyInit')
        c.audit_initializers(leaf);c.finalize_scalars(leaf);c.finalize_runtime_dependencies(leaf)

    def test_actual_receiver_predicate_and_three_true_overrides_are_ast(self):
        c=C.Compiler(self.program,self.cfg)
        ir=c.entry('gd_core_items/Exclusive/EnchantedWeapons.gd','canAffect')
        self.assertIn('h.rule_external_has_attack_effect',T.CppEmitter(c.contract).method(ir))
        for leaf in ('gd_core_items/BowandArrow.gd','gd_core_items/PoisonBow.gd','gd_core_items/ThornBow.gd'):
            ir=c.entry(leaf,'hasAttackEffect')
            self.assertEqual(ir['owner'],leaf)
            self.assertEqual(ir['result'],'bool')
            self.assertEqual(ir['body'][0]['op'],'return')
            self.assertEqual(ir['body'][0]['value'].op,'literal')
            self.assertIs(ir['body'][0]['value'].data,True)
            self.assertIn('= true;',T.CppEmitter(c.contract).method(ir))
        base=c.entry('gd_core_items/Garlic.gd','hasAttackEffect')
        self.assertIn('h.rule_base_has_attack_effect',T.CppEmitter(c.contract).method(base))

    def test_fixed_domains_and_mandatory_table(self):
        self.assertEqual(self.fragment['entry_points']['hasAttackEffect'],{'args':[],'result':'bool'})
        self.assertNotIn('optional',self.fragment['entry_points']['hasAttackEffect'])
        self.assertEqual(self.fragment['calls']['item::hasAttackEffect']['external_entry_required'],['hasAttackEffect'])
        self.assertIn('Null',self.fragment['source_semantics']['null'])
        body=(self.root/'attack_effect_damage_atoms.inc').read_text(encoding='utf8')
        self.assertLess(body.index('numeric::add'),body.index('rule_log_snapshot_tooltip'))
        self.assertNotIn('numeric::neg',body)

    def test_enchanted_actual_prepare_passes_only_f64_chance(self):
        c=C.Compiler(self.program,self.cfg)
        leaf='gd_core_items/Exclusive/EnchantedWeapons.gd'
        ir=c.entry(leaf,'onPrepare')
        cpp=T.CppEmitter(c.contract).method(ir)
        self.assertIn('h.rule_external_give_double_attack_effect_chance',cpp)
        self.assertEqual(self.cfg['calls']['item::giveDoubleAttackEffectChance']['args'],['f64'])
        self.assertEqual(self.program.method(leaf,'getChance')[0],'gd_core/CoreItem.gd')
        c.entry(leaf,'_readyInit')
        c.audit_initializers(leaf);c.finalize_scalars(leaf);c.finalize_runtime_dependencies(leaf)


if __name__=='__main__':
    unittest.main()
