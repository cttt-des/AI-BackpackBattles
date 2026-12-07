"""Actual Chainsaw calls plus bounded authorization counterexamples;no Native."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
import chainsaw_fraction_policy as P

ORIGINAL=C.SessionLowerer._expr
def hook(lowerer,node,path):
    value=P.lower(lowerer,node,path)
    return ORIGINAL(lowerer,node,path) if value is None else value


class ChainsawFractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=F.load_program();here=Path(__file__).parent
        cls.main=json.loads((here/'host_contract.json').read_bytes())
        cls.fragment=json.loads((here/'chainsaw_fraction_contract.json').read_bytes())

    def config(self):
        cfg=copy.deepcopy(self.main)
        cfg['calls'].update(copy.deepcopy(self.fragment['calls']))
        cfg['source_bindings'].update(copy.deepcopy(self.fragment['source_bindings']))
        cfg['source_bindings'].update(copy.deepcopy(self.fragment['dependency_source_bindings']))
        cfg[P.POLICY]=copy.deepcopy(self.fragment[P.POLICY])
        return json.loads(json.dumps(cfg))

    def variant(self,owner,text):
        sources=dict(self.program.sources);sources[owner]=text
        return F.Program(self.program.parser,sources,self.program.identities)

    def test_actual_entry_retains_hit_charge_branches_following_slowdown_and_two_calls(self):
        cfg=self.config()
        with patch.object(C.SessionLowerer,'_expr',hook):
            compiler=C.Compiler(self.program,cfg)
            ir=compiler.compile(P.OWNER,P.OWNER,P.METHOD,['damage_result'],'void')
            cpp=T.CppEmitter(compiler.contract).method(ir)
        self.assertEqual(cpp.count('rule_steal_buffs_fraction_default('),1)
        self.assertEqual(cpp.count('rule_remove_buffs_fraction_default('),1)
        self.assertIn('h.damage_has_hit(',cpp)
        self.assertIn('num_charges',cpp)
        self.assertGreater(cpp.index('reduce_speed('),cpp.index('rule_remove_buffs_fraction_default('))
        self.assertGreater(cpp.index('reduce_speed('),cpp.index('rule_steal_buffs_fraction_default('))
        self.assertEqual(cfg['calls'][P.CORE+'::stealStack'],self.main['calls'][P.CORE+'::stealStack'])

    def test_roundtrip_and_open_logging_fanout(self):
        cfg=self.config();self.assertEqual(P.make_policy(self.program,cfg),cfg[P.POLICY])
        for binding in P.BINDINGS.values():
            self.assertEqual(binding['args'],['f64','i64'])
            self.assertNotIn('emits_signals',binding)
            self.assertNotIn('ready_effect',binding)
        atom=(Path(__file__).parent/'chainsaw_fraction_atoms.inc').read_text()
        self.assertEqual(atom.count('if(picked.is_null)return;'),2)
        self.assertEqual(atom.count('begin_delayed_logging();'),2)
        self.assertEqual(atom.count('flush_logging();'),2)
        self.assertIn('rule_steal_stack(self,I64{type},amount,parent)',atom)

    def test_missing_off_binding_and_primitive_drift_fail_before_generic_binding(self):
        for which in ('missing','off','cpp','fanout','primitive'):
            cfg=self.config()
            if which=='missing':cfg.pop(P.POLICY)
            elif which=='off':cfg[P.POLICY]['enabled']=False
            elif which=='cpp':cfg['calls'][P.CORE+'::stealBuffsFraction']['cpp']='h.fake({self})'
            elif which=='fanout':cfg['calls'][P.CORE+'::stealBuffsFraction']['emits_signals']=[]
            else:cfg[P.POLICY]['primitive_files'][0]['sha256']='0'*64
            with self.subTest(which=which),patch.object(C.SessionLowerer,'_expr',hook),self.assertRaises(T.Unsupported):
                C.Compiler(self.program,cfg).compile(P.OWNER,P.OWNER,P.METHOD,['damage_result'],'void')

    def test_foreign_bare_self_super_and_external_calls_reject(self):
        src='gd_core_items/ChainsawFractionProbe.gd'
        expressions=('stealBuffsFraction(0.5,1000)','removeBuffsFraction(0.5,1000)',
                     'self.stealBuffsFraction(0.5,1000)', '.removeBuffsFraction(0.5,1000)',
                     'other.removeBuffsFraction(0.5,1000)')
        for expr in expressions:
            text='extends Item\nfunc probe(other):\n\t'+expr+'\n'
            with self.subTest(expr=expr),patch.object(C.SessionLowerer,'_expr',hook),self.assertRaises(T.Unsupported):
                C.Compiler(self.variant(src,text),self.config()).compile(src,src,'probe',['item'],'void')

    def test_source_argument_shadow_and_virtual_override_cannot_refresh_authority(self):
        source=self.program.sources[P.OWNER]
        variants=[source.replace('stealBuffsFraction(removeBuffs, 1000)','stealBuffsFraction(null, 1000)'),
                  source.replace('stealBuffsFraction(removeBuffs, 1000)','stealBuffsFraction(1, 1000)'),
                  source.replace('stealBuffsFraction(removeBuffs, 1000)','stealBuffsFraction(false, 1000)'),
                  source.replace('stealBuffsFraction(removeBuffs, 1000)','stealBuffsFraction(removeBuffs, 1000.0)'),
                  source.replace('stealBuffsFraction(removeBuffs, 1000)','stealBuffsFraction(removeBuffs, 1000, null)'),
                  source+'\nfunc getStackFraction(target,fraction,limit,keys):\n\treturn null\n',
                  source+'\nvar stealBuffsFraction\n']
        for text in variants:
            self.assertNotEqual(text,source)
            with self.subTest(tail=text[-65:]),self.assertRaises(T.Unsupported):
                P.make_policy(self.variant(P.OWNER,text),self.config())

    def test_clone_and_injected_host_field_reject(self):
        cfg=self.config();compiler=C.Compiler(self.program,cfg)
        lowerer=C.SessionLowerer(compiler,P.OWNER,P.OWNER);lowerer.current_method=P.METHOD
        clone=copy.deepcopy(P.nodes(self.program)['stealBuffsFraction'])
        with self.assertRaises(T.Unsupported):P.lower(lowerer,clone,'clone')
        cfg=self.config();cfg['fields'][P.FIELD]={'type':'f64','storage':'host','cpp':'h.injected_fraction'}
        with self.assertRaises(T.Unsupported):P.make_policy(self.program,cfg)
        lowerer=C.SessionLowerer(C.Compiler(self.program,self.config()),P.OWNER,P.OWNER)
        lowerer.current_method=P.METHOD;lowerer.locals['removeBuffs']='f64'
        with self.assertRaises(T.Unsupported):P.lower(lowerer,P.nodes(self.program)['stealBuffsFraction'],'shadow')


if __name__=='__main__':unittest.main()
