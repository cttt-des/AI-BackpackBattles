"""Three Source-only reincarnations and fail-closed dead Heal metric proof."""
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
import character_reincarnate_policy as P

ORIGINAL=C.SessionLowerer._expr
def hook(lowerer,node,path):
    result=ORIGINAL(lowerer,node,path);P.authorize(lowerer,node,path,result);return result

class ReincarnateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=F.load_program();root=Path(__file__).parent
        cls.main=json.loads((root/'host_contract.json').read_bytes())
        cls.fragment=json.loads((root/'character_reincarnate_contract.json').read_bytes())

    def config(self):
        cfg=copy.deepcopy(self.main)
        for section in ('calls','source_bindings'):cfg.setdefault(section,{}).update(copy.deepcopy(self.fragment[section]))
        cfg[P.POLICY]=copy.deepcopy(self.fragment[P.POLICY]);return cfg

    def test_three_actual_methods_use_true_owner_amount_false_self_event(self):
        with patch.object(C.SessionLowerer,'_expr',hook):
            for leaf in P.LEAVES.values():
                owner=self.program.method(leaf,'onDamaged')[0]
                compiler=C.Compiler(self.program,self.config())
                ir=compiler.compile(leaf,owner,'onDamaged',['f64','event'],'void')
                cpp=T.CppEmitter(compiler.contract).method(ir)
                self.assertIn('rule_character_reincarnate',cpp)
                self.assertNotIn('item_metrics',cpp)
                self.assertEqual(owner,P.DARK if leaf==P.DARK else P.PHOENIX)
        self.assertEqual(set(self.fragment[P.POLICY]['allowed_leaves']),{'123','314','315'})

    def test_synthetic_foreign_null_true_and_wrong_arity_rejected(self):
        synthetic='gd_core_items/ReincarnateProbe.gd'
        sources=dict(self.program.sources)
        sources[synthetic]='extends Item\nfunc run(event):\n\tcharacter().reincarnate(1,false,self,event)\n'
        program=F.Program(self.program.parser,sources,self.program.identities)
        with patch.object(C.SessionLowerer,'_expr',hook),self.assertRaises(T.Unsupported):
            C.Compiler(program,self.config()).compile(synthetic,synthetic,'run',['event'],'void')
        original=self.program.sources[P.PHOENIX]
        for name,replacement in [('foreign','false, other, event'),('null','false, null, event'),
                                 ('true','true, self, event'),('arity','false, self')]:
            changed=original.replace('false, self, event',replacement)
            args=['f64','event']
            if name=='foreign':
                changed=changed.replace('func onDamaged(_damage, event):','func onDamaged(_damage, event, other):');args+=['item']
            sources=dict(self.program.sources);sources[P.PHOENIX]=changed
            program=F.Program(self.program.parser,sources,self.program.identities)
            with self.subTest(name=name),patch.object(C.SessionLowerer,'_expr',hook),self.assertRaises(T.Unsupported):
                C.Compiler(program,self.config()).compile(P.PHOENIX,P.PHOENIX,'onDamaged',args,'void')

    def test_new_float_heal_writer_and_new_metric_observer_reject(self):
        sources=dict(self.program.sources)
        sources[P.PHOENIX]+='\nfunc newHealWriter():\n\theal(1.0)\n'
        program=F.Program(self.program.parser,sources,self.program.identities)
        with self.assertRaises(T.Unsupported):P.make_policy(program,self.config())
        for name in ('getter','renamed_getter','field','private_getter'):
            cfg=self.config()
            if name=='getter':cfg['entry_points']['getMetric']={'args':['i64'],'result':'i64'}
            elif name=='renamed_getter':cfg['entry_points']['readHealing']={'method':'getMetric','args':['i64'],'result':'i64'}
            elif name=='field':cfg['attributes']['item::itemMetrics']={'type':'i64'}
            else:cfg['calls'][P.CORE+'::getMetric']={'args':['i64'],'result':'i64','cpp':'h.new_metric_reader()'}
            with self.subTest(name=name),self.assertRaises(T.Unsupported):P.make_policy(self.program,cfg)

    def test_actual_source_content_and_runtime_observer_hashes_are_bound(self):
        owner=P.PHOENIX
        for change in ('raw_content','hook','runtime_observer','binding','off'):
            cfg=self.config();program=self.program
            if change=='raw_content':
                sources=dict(program.sources);sources[P.PHOENIX]+='\n# changed actual Source bytes\n'
                program=F.Program(program.parser,sources,program.identities)
            elif change=='hook':
                sources=dict(program.sources);old='func onHealthChangedUI(character) -> void :\n\tpass'
                self.assertIn(old,sources[P.HOOKS]);sources[P.HOOKS]=sources[P.HOOKS].replace(old,old.replace('\tpass','\treturn'))
                program=F.Program(program.parser,sources,program.identities)
            elif change=='runtime_observer':cfg[P.POLICY]['refs'][0]['sha256']='0'*64
            elif change=='binding':cfg['calls'][P.KEY][0]['cpp']='h.wrong()'
            else:cfg.pop(P.POLICY)
            with self.subTest(change=change),patch.object(C.SessionLowerer,'_expr',hook),self.assertRaises(T.Unsupported):
                C.Compiler(program,cfg).compile(owner,owner,'onDamaged',['f64','event'],'void')

    def test_counter_is_int_only_in_this_domain_and_public_output_is_activation4(self):
        policy=P.make_policy(self.program,self.config())
        self.assertEqual(policy,self.fragment[P.POLICY])
        self.assertEqual(len(policy['metric_closure']['targeted_ordinary_heal']),1)
        self.assertEqual(self.program.method(P.CHAR,'reincarnate')[1].params[0].type_ann,'int')
        for method in ('snapshotItemMetric','onHealthChangedUI'):
            self.assertEqual([type(n).__name__ for n in self.program.method(P.HOOKS,method)[1].body],['PassStmt'])
        wrapper=(F.ROOT/'native_sim_cpp/versions/1.1.10/engine_wrapper.cpp').read_text(encoding='utf8')
        extraction=wrapper[wrapper.index('    if (opts.record_per_item) {\n        int32_t n_rec'):]
        self.assertIn('im.arr->data[4].as_int()',extraction)
        self.assertNotIn('im.arr->data[1]',extraction)
        for name in ('assembly_schema.hpp','assembly_observation.hpp','assembly_oracle.hpp','observation.hpp'):
            text=(F.ROOT/'native_sim_cpp/static_v1/runtime'/name).read_text(encoding='utf8')
            self.assertNotIn('item_metrics',text);self.assertNotIn('itemMetrics',text)
        print(json.dumps({'scope':'exact123/314/315 self-origin Int Heal1 omission proof;method IR only',
                          'native_passed':False,'full_item_closed_unclaimed':True}))

if __name__=='__main__':unittest.main()
