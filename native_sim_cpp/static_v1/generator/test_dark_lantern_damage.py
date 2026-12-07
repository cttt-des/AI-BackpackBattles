"""Own-Source getter selection and exact actual consumer;no Native claim."""
import copy,json
from pathlib import Path
import unittest
from unittest.mock import patch
import frontend as F
import compile_rules as C
import typed_pass as T
import dark_lantern_damage_policy as D

ORIGINAL=C.SessionLowerer._expr
def hook(lowerer,node,path):
    result=D.lower(lowerer,node,path)
    return result if result is not None else ORIGINAL(lowerer,node,path)

class DarkDamageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=F.load_program();root=Path(__file__).parent
        cls.main=json.loads((root/'host_contract.json').read_bytes())
        cls.fragment=json.loads((root/'dark_lantern_damage_contract.json').read_bytes())
    def config(self):
        cfg=copy.deepcopy(self.main);cfg[D.SECTION]=copy.deepcopy(self.fragment[D.SECTION]);return cfg
    def test_actual_callback_uses_live_shared_bound(self):
        with patch.object(C.SessionLowerer,'_expr',hook):
            compiler=C.Compiler(self.program,self.config())
            ir=compiler.compile(D.OWNER,D.OWNER,D.METHOD,['event'],'void')
        cpp=T.CppEmitter(compiler.contract).method(ir)
        self.assertIn('rule_dark_lantern_min_damage(',cpp)
        self.assertIn('rule_deal_effect_damage_owned(',cpp)
        self.assertNotIn('descriptor.minDam',cpp)
    def test_source_runtime_and_factory_drift_reject(self):
        for key in ('source_universe_sha256','method_ast_sha256','expression_ast_sha256'):
            cfg=self.config();cfg[D.SECTION][key]='0'*64
            with self.subTest(key=key),self.assertRaises(T.Unsupported):D.validate(self.program,cfg)
        cfg=self.config();cfg[D.SECTION]['runtime_functions'][0]['sha256']='0'*64
        with self.assertRaises(T.Unsupported):D.validate(self.program,cfg)
        cfg=self.config();cfg['calls']['damage_source::setItem']['cpp']='h.wrong()'
        with self.assertRaises(T.Unsupported):D.validate(self.program,cfg)
    def test_other_leaf_or_explicit_source_does_not_gain_getter(self):
        for expression in ('getMinDamage()','getMinDamage(damageSource)'):
            owner='gd_core_items/DarkGetterProbe.gd';sources=dict(self.program.sources)
            sources[owner]='extends Item\nfunc read():\n\treturn '+expression+'\n'
            program=F.Program(self.program.parser,sources,self.program.identities)
            with patch.object(C.SessionLowerer,'_expr',hook),self.assertRaises(T.Unsupported):
                C.Compiler(program,self.config()).compile(owner,owner,'read',[],'i64')
    def test_both_character_specializations_reuse_the_same_common_body(self):
        atoms=(F.ROOT/D.ATOMS).read_text(encoding='utf8')
        self.assertIn('if(item.placed)',atoms)
        self.assertIn('damage::item_damage_bound(*this,self,item.damage_source,false)',atoms)
        self.assertIn('damage::item_damage_bound_with_character<false>',atoms)
        self.assertNotIn('m.min_damage',atoms)

if __name__=='__main__':unittest.main()
