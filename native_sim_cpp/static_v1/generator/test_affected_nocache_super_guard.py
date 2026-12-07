"""Production-Compiler regression for the reviewed lexical-super escape.

No patched lowerer,Native load,full-target generation or shared-file mutation.
The three formerly accepted foreign calls must fail at the actual pre-hook,
including when its policy is disabled/missing but the Core call binding exists.
"""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import compile_rules as C
import typed_pass as T
import affected_nocache_policy as P


class AffectedNocacheSuperGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=F.load_program()
        cls.main=json.loads((Path(__file__).parent/'host_contract.json').read_bytes())
        cls.foreign='gd_core_items/NocacheReviewSuperProbe.gd'
        sources=dict(cls.program.sources)
        sources[cls.foreign]='extends Item\nfunc probe():\n\treturn .getAffectedItems_nocache()\n'
        cls.foreign_program=F.Program(cls.program.parser,sources,cls.program.identities)

    def assert_super_rejected_by_production_pre_hook(self,mode):
        cfg=copy.deepcopy(self.main)
        if mode=='off':cfg[P.POLICY]['enabled']=False
        elif mode=='missing':cfg.pop(P.POLICY,None)
        # Keep the new Host call installed,so the test reproduces the original
        # dangerous state rather than falling back to an absent-binding error.
        self.assertEqual(cfg['calls'][P.KEY],P.BINDINGS)
        node=self.foreign_program.method(self.foreign,'probe')[1].body[0].expr
        self.assertEqual(type(node).__name__,'SuperCallExpr')
        resolved=self.foreign_program.method(self.foreign,P.METHOD,start_at_base=True)
        self.assertEqual(resolved[0],P.CORE)
        compiler=C.Compiler(self.foreign_program,cfg)
        with self.assertRaisesRegex(T.Unsupported,'does not open lexical-super consumers'):
            compiler.compile(self.foreign,self.foreign,'probe',[],'item_array')

    def test_foreign_super_rejected_with_current_policy(self):
        self.assert_super_rejected_by_production_pre_hook('current')

    def test_foreign_super_rejected_with_policy_off(self):
        self.assert_super_rejected_by_production_pre_hook('off')

    def test_foreign_super_rejected_with_policy_missing(self):
        self.assert_super_rejected_by_production_pre_hook('missing')

    def test_actual_two_counter_entries_still_use_shared_fresh_query(self):
        # Entry-only compilation reuses the unchanged real Source and Main;
        # no new whole-kind/full-corpus report or Native result is claimed.
        cases=[('gd_core_items/Exclusive/LittleMimic.gd',[]),
               ('gd_core_items/Exclusive/Scale.gd',['i64'])]
        for owner,args in cases:
            with self.subTest(owner=owner):
                compiler=C.Compiler(self.program,copy.deepcopy(self.main))
                ir=compiler.compile(owner,owner,'getCounterValue',args,'i64')
                cpp=T.CppEmitter(compiler.contract).method(ir)
                self.assertIn('h.rule_affected_items_nocache(self',cpp)
                self.assertEqual(ir['result'],'i64')


if __name__=='__main__':unittest.main()
