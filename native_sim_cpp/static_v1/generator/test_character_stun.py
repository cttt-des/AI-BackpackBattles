"""Exact two direct stun consumers and unchanged old-wrapper delegation."""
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
import character_stun_policy as P
from source_identifier_projection import cpp_function

ORIGINAL=C.SessionLowerer._expr
def hook(lowerer,node,path):
    result=ORIGINAL(lowerer,node,path);P.authorize(lowerer,node,path,result);return result

def refresh_atoms(value):
    if isinstance(value,dict):
        if value.get('path')=='native_sim_cpp/static_v1/generator/combat_scalar_atoms.inc' and 'sha256'in value:
            value['sha256']=F.sha((F.ROOT/value['path']).read_bytes())
        for child in value.values():refresh_atoms(child)
    elif isinstance(value,list):
        for child in value:refresh_atoms(child)

class CharacterStunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=F.load_program();root=Path(__file__).parent
        cls.main=json.loads((root/'host_contract.json').read_bytes())
        cls.fragment=json.loads((root/'character_stun_contract.json').read_bytes())

    def config(self):
        cfg=copy.deepcopy(self.main);refresh_atoms(cfg)
        for section in ('calls','source_bindings'):cfg.setdefault(section,{}).update(copy.deepcopy(self.fragment[section]))
        cfg[P.POLICY]=copy.deepcopy(self.fragment[P.POLICY]);return cfg

    def test_actual_two_callers_keep_receiver_duration_self_and_event(self):
        with patch.object(C.SessionLowerer,'_expr',hook):
            compiler=C.Compiler(self.program,self.config())
            for owner,method in P.CALLERS.items():
                args=['damage_result']if method=='onDealtDamage'else[]
                ir=compiler.compile(owner,owner,method,args,'void')
                cpp=T.CppEmitter(compiler.contract).method(ir)
                self.assertIn('rule_character_stun_direct',cpp)
                self.assertIn('rule_combat_stun',cpp)
        self.assertNotIn('opponent',cpp_function('native_sim_cpp/static_v1/generator/character_stun_atoms.inc',
            'void rule_character_stun_direct('))

    def test_old_wrapper_only_resolves_opponent_once_and_delegates(self):
        wrapper=cpp_function('native_sim_cpp/static_v1/generator/combat_scalar_atoms.inc',
            'template<class N> void rule_combat_stun(')
        self.assertEqual(wrapper.count('rule_opponent(self)'),1)
        self.assertEqual(wrapper.count('rule_stun_character_item(target,duration,self,parent)'),1)
        self.assertNotIn('roll_percent',wrapper)
        shared=cpp_function('native_sim_cpp/static_v1/generator/character_stun_atoms.inc',
            'template<class N> void rule_stun_character_item(')
        self.assertEqual(shared.count('roll_percent('),1)
        self.assertIn('duration_int',shared);self.assertIn('duration_float',shared)
        self.assertLess(shared.index('emit(target'),shared.rindex('damage::resisted_label_position'))
        with patch.object(C.SessionLowerer,'_expr',hook):
            for typ in ('i64','f64'):
                c=C.Compiler(self.program,self.config());ir=c.compile('gd_core_items/Item.gd','gd_core/CoreItem.gd','stun',[typ,'event'],'void')
                self.assertIn('rule_combat_stun',T.CppEmitter(c.contract).method(ir))

    def test_synthetic_foreign_null_origin_and_duration_tags_are_rejected(self):
        owner='gd_core_items/StunProbe.gd'
        for args,types in [('duration,self',['f64']),('duration,other',['f64','item']),('duration,null',['f64']),
                           ('duration,self',['i64']),('duration,self',['bool']),('null,self',[])]:
            params='duration,other'if 'other'in args else 'duration'if types else''
            sources=dict(self.program.sources);sources[owner]='extends Item\nfunc run('+params+'):\n\tcharacter().stun('+args+')\n'
            program=F.Program(self.program.parser,sources,self.program.identities)
            with self.subTest(args=args,types=types),patch.object(C.SessionLowerer,'_expr',hook),self.assertRaises(T.Unsupported):
                C.Compiler(program,self.config()).compile(owner,owner,'run',types,'void')

    def test_method_expression_binding_and_primitive_proof_drift_reject(self):
        owner=next(iter(P.CALLERS));method=P.CALLERS[owner]
        for change in ('binding','method','source','primitive','off'):
            cfg=self.config()
            if change=='binding':cfg['calls'][P.KEY][0]['cpp']='h.wrong()'
            elif change=='method':cfg[P.POLICY]['callers'][owner]['method_ast_sha256']='0'*64
            elif change=='source':cfg[P.POLICY]['common_source']['stun_ast_sha256']='0'*64
            elif change=='primitive':cfg[P.POLICY]['refs'][0]['sha256']='0'*64
            else:cfg.pop(P.POLICY)
            with self.subTest(change=change),patch.object(C.SessionLowerer,'_expr',hook),self.assertRaises(T.Unsupported):
                C.Compiler(self.program,cfg).compile(owner,owner,method,['damage_result'],'void')

    def test_effective_source_and_frozen_cpp_bindings_validate(self):
        C.Compiler(self.program,self.config())
        fn=self.program.method('gd_core/CoreCharacter.gd','stun')[1]
        self.assertIsNone(fn.params[0].type_ann)
        for key in (P.KEY,'gd_core/CoreCharacter.gd::stunResisted','gd_core/CoreHooks.gd::playStunAnimation'):
            cfg=self.config();cfg['source_bindings'][key]['method_ast_sha256']='0'*64
            with self.subTest(key=key),self.assertRaises(T.Unsupported):C.Compiler(self.program,cfg)

if __name__=='__main__':unittest.main()
