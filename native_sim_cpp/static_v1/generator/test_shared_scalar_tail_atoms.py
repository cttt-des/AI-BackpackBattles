"""Shared Source bridges: contract identity and actual caller lowering."""
import json
from pathlib import Path
import unittest
import frontend as F
import compile_rules as C
import typed_pass as T

class SharedScalarTailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=Path(__file__).parent
        cls.p=F.load_program()
        cls.fragment=json.loads((cls.root/'shared_scalar_tail_atoms_contract.json').read_bytes())
        cls.cfg=json.loads((cls.root/'host_contract.json').read_bytes())

    def test_actual_frozen_source_and_cpp(self):
        for key,row in self.fragment['source_bindings'].items():
            with self.subTest(key=key):
                owner,fn=self.p.method(row['source'],row['method'])
                self.assertEqual(owner,row['source'])
                self.assertEqual(F.sha(self.p.sources[owner].encode()),row['effective_source_sha256'])
                self.assertEqual(F.sha(json.dumps(F.serialize(fn),sort_keys=True,separators=(',',':')).encode()),row['method_ast_sha256'])
                for ref in row['frozen_cpp']:
                    self.assertEqual(F.sha((F.ROOT/ref['path']).read_bytes()),ref['sha256'])

    def test_actual_bow_draw_and_booleans_are_not_percent_roll(self):
        c=C.Compiler(self.p,self.cfg)
        ir=c.compile('gd_core_items/BowandArrow.gd','gd_core/CoreItem.gd','rollDoubleAttackEffect',[], 'i64')
        cpp=T.CppEmitter(c.contract).method(ir)
        self.assertIn('h.rule_roll_double_attack_effect',cpp)
        body=(self.root/'shared_scalar_tail_atoms.inc').read_text()
        self.assertIn('rule_core_rng_flip(CoreRngRef{},s.item(self).double_attack_effect_chance)',body)
        self.assertNotIn('flip_percent',body)

    def test_all_external_numeric_tags_keep_void_and_null_contract(self):
        for key,rows in self.fragment['calls'].items():
            if not isinstance(rows,list) or any(row['result']!='void' for row in rows):
                continue
            self.assertEqual([r['args'] for r in rows],[['i64'],['f64'],['bool']])
            self.assertTrue(all(r['result']=='void' and r['emits_signals']==[] for r in rows))
        self.assertIn('Null skips',self.fragment['source_semantics']['null'])

    def test_descriptor_predicate_and_debuff_range_are_distinct(self):
        self.assertEqual(self.fragment['calls']['descriptor::isMeleeWeapon']['result'],'bool')
        self.assertEqual(self.fragment['calls']['item::changeAmplificiationChancePercent_allDebuffs']['args'],['f64'])
        body=(self.root/'shared_scalar_tail_atoms.inc').read_text()
        self.assertIn('meta.has_type(19)&&meta.is_weapon',body)
        self.assertIn('unsigned type=108;type<=110',body)

    def test_external_getters_keep_actual_dispatch_and_source_order(self):
        definitions = {name: [owner for owner, info in self.p.classes.items()
            if any(fn.name == name for fn in info.decl.funcs)]
            for name in ('isGem', 'getModifiedCooldown', 'getSpeed')}
        self.assertEqual(set(definitions['isGem']),
                         {'gd_core/CoreItem.gd', 'gd_core_items/Gems/Gem.gd'})
        self.assertEqual(definitions['getModifiedCooldown'], ['gd_core/CoreItem.gd'])
        self.assertEqual(definitions['getSpeed'], ['gd_core/CoreItem.gd'])
        self.assertEqual(self.fragment['calls']['item::isGem']['external_entry_required'], ['isGem'])
        self.assertEqual(self.fragment['calls']['item::getModifiedCooldown']['external_entry_required'], ['getCooldown'])
        body=(self.root/'shared_scalar_tail_atoms.inc').read_text()
        getter=body[body.index('F64 rule_external_get_modified_cooldown'):]
        self.assertLess(getter.index('rule_get_cooldown(item)'), getter.index('rule_cooldown_more_advance_speed(item)'))
        self.assertIn('numeric::div(cooldown,speed)',getter)
        self.assertIn('generated::dispatch_isGem<Runtime>[s.item(item).item_id]',body)

    def test_character_bridges_retain_both_aliases_and_lose_signals(self):
        for name in ('inventory','INVENTORY'):
            row=self.fragment['attributes']['character::'+name]
            self.assertEqual(row['type'],'inventory')
            self.assertEqual(row['cpp'],'h.rule_character_inventory_ref({recv})')
        for name,signal in [('loseSpikes','character_spikes_changed'),
                            ('loseEmpower','character_empower_changed')]:
            rows=self.fragment['calls']['character::'+name]
            self.assertTrue(rows)
            self.assertTrue(all(row['emits_signals']==[signal] for row in rows))
        self.assertEqual(self.cfg['calls']['item::isCooldownActive']['ready_effect'],'readonly_no_dispatch')

    def test_time_dilator_closes_with_integrated_common_dependencies(self):
        cfg=dict(self.cfg,target_item_ids=[472])
        report,_=C.build(self.p,cfg)
        self.assertEqual(report['body_closed_item_ids'],[472])
        self.assertFalse(report['native_passed'])

if __name__=='__main__':
    unittest.main()
