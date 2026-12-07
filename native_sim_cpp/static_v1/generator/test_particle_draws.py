"""Source/IR-only particle admission checks;C++ component is run centrally."""
import copy
import json
from pathlib import Path
import unittest
import frontend as F
import compile_rules as C
import typed_pass as T
import particle_draws_policy as P

class ParticleDrawTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=F.load_program();root=Path(__file__).parent
        cls.main=json.loads((root/'host_contract.json').read_bytes())
        cls.fragment=json.loads((root/'particle_draws_contract.json').read_bytes())
    def config(self):
        cfg=copy.deepcopy(self.main)
        for name in ('calls','attributes','source_bindings','dependency_source_bindings','attribute_source_bindings'):
            cfg.setdefault(name,{}).update(copy.deepcopy(self.fragment[name]))
        cfg[P.SECTION]=copy.deepcopy(self.fragment[P.SECTION])
        return cfg
    def test_actual_mega_closes_without_leaf_replacement(self):
        cfg=self.config();P.validate(self.program,cfg);cfg['target_item_ids']=[285]
        report,cpp=C.build(self.program,cfg)
        self.assertEqual(report['body_closed_item_ids'],[285],report['items'])
        self.assertFalse(report['native_passed'])
        self.assertIn('rule_context_mega_particle_schedule(',cpp)
        self.assertIn('rule_schedule_particle_draws(',cpp)
        self.assertIn('rule_activate(',cpp)
        self.assertNotIn('rule_mega_clover(',cpp)
    def test_exact_source_cpp_and_implementation_pins(self):
        P.validate(self.program,self.config());C.Compiler(self.program,self.config())
        for row in self.fragment['primitive_files']:
            self.assertEqual(F.sha((F.ROOT/row['path']).read_bytes()),row['sha256'])
        self.assertEqual(set(self.fragment[P.SECTION]['methods']),
            {P.CONTEXT+'::'+n for n in P.METHODS}|{P.OWNER+'::'+n for n in ('onPrepare','onLuckyChanged','_readyInit')})
    def test_proof_binding_and_public_observer_drift_rejected(self):
        for what in ('proof','constant','call','public','private'):
            cfg=self.config()
            if what=='proof':cfg[P.SECTION]['cpp_functions'][0]['sha256']='0'*64
            elif what=='constant':cfg['attributes']['context::'+P.NAME]['readonly']=False
            elif what=='call':cfg['calls']['context::scheduleParticleDraws']['args']=['item_array']
            elif what=='public':cfg['entry_points']['scheduleParticleDraws']={'args':['i64_array'],'result':'void'}
            else:cfg['calls']['context::restartLoversParticleDraws']={'args':[],'result':'void'}
            with self.subTest(what=what),self.assertRaises(T.Unsupported):P.validate(self.program,cfg)
    def test_constant_mutation_or_second_source_caller_rejected(self):
        for text in ('ctx.scheduleParticleDraws(ctx.MEGA_CLOVER_PARTICLE_DRAWS)',
                     'ctx.MEGA_CLOVER_PARTICLE_DRAWS.clear()'):
            sources=dict(self.program.sources)
            sources['gd_core_items/ParticleEscape.gd']='extends Item\nfunc run():\n\t'+text+'\n'
            program=F.Program(self.program.parser,sources,self.program.identities)
            with self.subTest(text=text),self.assertRaises(T.Unsupported):P.make_policy(program)
    def test_existing_int_array_typing_not_other_families(self):
        owner='gd_core_items/ParticleProbe.gd';sources=dict(self.program.sources)
        sources[owner]='extends Item\nfunc run(values):\n\tctx.scheduleParticleDraws(values)\n'
        program=F.Program(self.program.parser,sources,self.program.identities)
        # Interface typing only;this deliberately foreign Source is NOT granted
        # the production policy (the previous test proves that rejection).
        cfg=self.config();node=program.method(owner,'run')[1].body[0].expr
        lowerer=T.Lowerer(program,owner,cfg);lowerer.locals['values']='i64_array'
        value=lowerer.expr(node,'$typing_probe')
        self.assertEqual(value.type,'void')
        self.assertIn('rule_schedule_particle_draws',value.data['binding']['cpp'])
        for typ in ('item_array','f64','item','event'):
            lowerer=T.Lowerer(program,owner,cfg);lowerer.locals['values']=typ
            with self.subTest(typ=typ),self.assertRaises(T.Unsupported):
                lowerer.expr(node,'$typing_probe')
    def test_native_and_integration_claims_remain_false(self):
        self.assertFalse(self.fragment['native_passed'])
        self.assertFalse(self.fragment['automatic_admission'])
        cpp=(Path(__file__).parent/'particle_draws_atoms.inc').read_text()
        self.assertIn('visuals.math_draws(s,count)',cpp)
        self.assertNotIn('s.rng.core',cpp)
        self.assertEqual(len(self.fragment['semantics']['root_required_integration']),4)

if __name__=='__main__':unittest.main()
