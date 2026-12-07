"""Source origin stays Character/Item/Null; only exact consumers gain lowering."""
import copy,json
from pathlib import Path
import unittest
import frontend as F
import compile_rules as C
import typed_pass as T
import source_origin_policy as P

class SourceOriginTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=Path(__file__).parent;cls.p=F.load_program()
        cls.main=json.loads((cls.root/'host_contract.json').read_bytes())
        cls.fragment=json.loads((cls.root/'source_origin_contract.json').read_bytes())
    def config(self):
        c=copy.deepcopy(self.main)
        for key in ('attributes','attribute_source_bindings'):c[key].update(copy.deepcopy(self.fragment[key]))
        c[P.SECTION]=copy.deepcopy(self.fragment[P.SECTION]);return c
    def test_both_actual_consumers_close_without_generic_item_cast(self):
        cfg=self.config();cfg['target_item_ids']=[284,316];report,_=C.build(self.p,cfg)
        self.assertEqual(report['body_closed_item_ids'],[284,316]);self.assertFalse(report['native_passed'])
        c=C.Compiler(self.p,cfg)
        mecha=c.compile(P.MECHA,P.MECHA,'onOpponentDamaged',['damage_result'],'void')
        cpp=T.CppEmitter(c.contract).method(mecha)
        self.assertIn('rule_source_origin_ref(',cpp);self.assertIn('rule_source_origin_in_items(',cpp)
        self.assertNotIn('rule_event_origin(',cpp)
        piercing=c.compile(P.PIERCING,P.PIERCING,'onItemAttacks',['damage_result'],'void')
        self.assertIn('rule_source_origin_remove_block_item_signal(',T.CppEmitter(c.contract).method(piercing))
    def test_source_or_runtime_or_binding_drift_fails_closed(self):
        for change in ('source','expression','primitive','signal','binding'):
            cfg=self.config();policy=cfg[P.SECTION]
            if change=='source':policy['consumers']['mecha_membership']['source_sha256']='0'*64
            elif change=='expression':policy['consumers']['mecha_membership']['expression_ast_sha256']='0'*64
            elif change=='primitive':policy['primitive_files'][0]['sha256']='0'*64
            elif change=='signal':policy['runtime_functions'][0]['sha256']='0'*64
            else:cfg['attributes']['damage_source::origin']['type']='item'
            with self.subTest(change=change),self.assertRaises(T.Unsupported):
                C.Compiler(self.p,cfg).compile(P.MECHA,P.MECHA,'onOpponentDamaged',['damage_result'],'void')
    def test_missing_proof_inventory_fails_closed(self):
        for key in ('contract_bindings','runtime_functions','primitive_files'):
            cfg=self.config();cfg[P.SECTION][key]={} if key=='contract_bindings' else []
            with self.subTest(key=key),self.assertRaises(T.Unsupported):
                C.Compiler(self.p,cfg).compile(P.MECHA,P.MECHA,'onOpponentDamaged',['damage_result'],'void')

    def test_other_callers_cannot_gain_origin_item_methods_or_membership(self):
        owner='gd_core_items/SourceOriginProbe.gd'
        for expression in ('damageRes.damageSource.origin.removeBlock(1)',
                           'damageRes.damageSource.origin in getAffectedItems()'):
            sources=dict(self.p.sources);sources[owner]='extends Item\nfunc read(damageRes):\n\t'+expression+'\n'
            program=F.Program(self.p.parser,sources,self.p.identities)
            with self.subTest(expression=expression),self.assertRaises(T.Unsupported):
                C.Compiler(program,self.config()).compile(owner,owner,'read',['damage_result'],'void')
    def test_source_origin_field_definition_is_bound(self):
        binding=self.fragment['attribute_source_bindings']['damage_source::origin']
        decl=next(v for v in self.p.classes[binding['source']].decl.vars if v.name=='origin')
        self.assertEqual(P.digest(decl),binding['field_ast_sha256'])
        self.assertEqual(F.sha(self.p.sources[binding['source']].encode()),binding['effective_source_sha256'])
        for ref in binding['frozen_cpp']:self.assertEqual(F.sha((F.ROOT/ref['path']).read_bytes()),ref['sha256'])
        self.assertEqual(self.fragment['attributes']['damage_source::origin']['type'],'origin')
        self.assertTrue(self.fragment['attributes']['damage_source::origin']['readonly'])

if __name__=='__main__':unittest.main()
