"""Ring primitive Source/ABI authentication only; C++ component runs centrally."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import compile_rules as C
import typed_pass as T

HERE=Path(__file__).resolve().parent
OWNER='gd_core_items/Exclusive/MagicRing.gd'
INNER=OWNER+'::RingEffect'
METHODS={'hasCooldown','hasStartofBattle','onPrepare','onCombatStart',
         'doCooldownEffect','onDamaged','onOppoDamaged','giveStacksFromEffect',
         'sortEffects','randEffects','setCraftedEffects','onCraftedFrom','_readyInit'}

def digest(value):
    return F.sha(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode())

class RingEffectsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p=F.load_program()
        cls.cfg=json.loads((HERE/'ring_effects_contract.json').read_bytes())

    def test_existing_production_validator_authenticates_sources_and_references(self):
        # No host_contract read/merge or target compilation is needed. These
        # ordinary bindings run the real existing Source/CPP proof validator.
        C.Compiler(self.p,copy.deepcopy(self.cfg))
        expected={OWNER+'::'+method for method in METHODS}|{'gd_core/CoreUtil.gd::dictAppend'}
        self.assertEqual(set(self.cfg['source_bindings']),expected)
        actual=digest({key:F.sha(value.encode()) for key,value in sorted(self.p.sources.items())})
        self.assertEqual(self.cfg['ring_effects']['source_universe_sha256'],actual)

    def test_changed_source_ast_or_cpp_proof_is_rejected(self):
        key=OWNER+'::sortEffects'
        for change in ('source','ast','header','atoms','runtime'):
            cfg=copy.deepcopy(self.cfg);row=cfg['source_bindings'][key]
            if change=='source':row['effective_source_sha256']='0'*64
            elif change=='ast':row['method_ast_sha256']='0'*64
            else:
                name={'header':'ring_effects.hpp','atoms':'ring_effects_atoms.inc','runtime':'gd_rt.cpp'}[change]
                next(ref for ref in row['frozen_cpp'] if ref['path'].endswith('/'+name))['sha256']='0'*64
            with self.subTest(change=change),self.assertRaises(T.Unsupported):
                C.Compiler(self.p,cfg)

    def test_record_has_exact_two_int_fields_and_distinct_registry_variants(self):
        declarations=self.p.classes[INNER].decl.vars
        self.assertEqual({row.name for row in declarations},{'stackType','triggerType'})
        for row in declarations:
            self.assertEqual(row.type_ann,'int')
            self.assertIsNone(row.init)
            self.assertFalse(row.is_const)
        fields=self.cfg['ring_effects']['field_declarations']
        self.assertEqual(set(fields),{OWNER+'::effects',OWNER+'::effectDict',OWNER+'::ringTypes',
                                     INNER+'::stackType',INNER+'::triggerType'})
        for key,proof in fields.items():
            info=self.p.classes[proof['source']]
            row=next(row for row in info.decl.vars if row.name==proof['field'])
            self.assertEqual(proof['field_ast_sha256'],digest(F.serialize(row)),key)
            self.assertEqual(proof['declaration'],F.serialize(row),key)
        variants=[(i,name,row['descr']['namedParams']['effects'])
                  for i,(name,row) in enumerate(json.loads(F.RUNTIME.read_bytes())['items'].items())
                  if row['script']=='res://'+OWNER]
        self.assertEqual(variants,[(273,'Magic Ring',2.0),(459,'Superior Ring',3.0)])
        # This metadata does not constrain saved/placement rows to 2/3.
        self.assertTrue(self.cfg['budget']['limits_not_fixed_to_two_or_three_effects'])

    def test_mutable_record_properties_require_exact_annotated_field_proofs(self):
        for field in ('stackType','triggerType'):
            key='effect_ref::'+field
            self.assertEqual(self.cfg['attributes'][key]['type'],'i64')
            self.assertEqual(self.cfg['attributes'][key]['write']['coerce'],'i64')
            for change in ('missing','ast','wrong_owner','wrong_tag'):
                cfg=copy.deepcopy(self.cfg)
                if change=='missing':del cfg['attribute_source_bindings'][key]
                elif change=='ast':cfg['attribute_source_bindings'][key]['field_ast_sha256']='0'*64
                elif change=='wrong_owner':cfg['attribute_source_bindings'][key]['source']=OWNER
                else:cfg['attributes'][key]['write']['coerce']='f64'
                with self.subTest(field=field,change=change),self.assertRaises(T.Unsupported):
                    C.Compiler(self.p,cfg)

    def test_source_uses_fresh_objects_and_bucket_clear_append_aliases(self):
        source=self.p.sources[OWNER]
        self.assertEqual(source.count('RingEffect.new()'),2)
        self.assertEqual(source.count('effectDict.clear()'),1)
        self.assertEqual(source.count('ctx.util.dictAppend(effectDict, effect.triggerType, effect)'),1)
        for trigger in ('StartOfBattle','Every','PlayerLow','OppoLow'):
            self.assertIn('for effect in effectDict[TriggerType.'+trigger+']:',source)
        self.assertIn('effects.append_array(baseItem.effects)',source)
        self.assertIn('effects.append_array(ingredients[0].effects)',source)
        self.assertIn('effects.remove(ctx.rng.randi_range(0, 3))',source)
        self.assertIn('effect.triggerType = ctx.rng.randi_range(0, 3)',source)
        # Ordinary proof bindings do not replace these Source-generated leaves.
        self.assertNotIn('calls',self.cfg)
        self.assertFalse(self.cfg['automatic_admission'])
        self.assertFalse(self.cfg['native_passed'])

    def test_fragment_refs_and_component_boundary_remain_explicit(self):
        for ref in self.cfg['ring_effects']['refs']:
            self.assertEqual(F.sha((F.ROOT/ref['path']).read_bytes()),ref['sha256'],ref['path'])
        component=self.cfg['component']
        self.assertEqual(F.sha((F.ROOT/component['path']).read_bytes()),component['sha256'])
        self.assertIn('not_run',component['execution'])
        atoms=(HERE/'ring_effects_atoms.inc').read_text(encoding='utf-8')
        for name in ('giveStacks','randi_range','getP(','activate(','onDamaged('):
            self.assertNotIn(name,atoms)
        self.assertEqual(self.cfg['ring_effects']['map_key_domain']['inclusive_max'],3)
        self.assertIn('IntArray',self.cfg['ring_effects']['null_foreach'])
        self.assertIn('ring_effects::captured_at_assume_in_range',self.cfg['interface']['foreach_read'])

if __name__=='__main__':unittest.main()
