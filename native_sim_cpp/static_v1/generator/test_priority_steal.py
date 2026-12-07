"""Pure fixed priority consumer proofs and one real217 generation;no Native."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import compile_rules as C
import typed_pass as T
import priority_steal_policy as P
from source_identifier_projection import cpp_function

ORIGINAL=C.SessionLowerer._expr
def hook(lowerer,node,path):
    value=P.lower(lowerer,node,path)
    return value if value is not None else ORIGINAL(lowerer,node,path)

class PriorityStealTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=F.load_program();cls.root=Path(__file__).parent
        cls.main=json.loads((cls.root/'host_contract.json').read_bytes())
        cls.fragment=json.loads((cls.root/'priority_steal_contract.json').read_bytes())

    def config(self):
        cfg=copy.deepcopy(self.main)
        for section in('calls','source_bindings'):cfg.setdefault(section,{}).update(copy.deepcopy(self.fragment[section]))
        cfg[P.POLICY]=P.make_policy(self.program,cfg)
        return cfg

    def lowerer(self,cfg=None):
        compiler=C.Compiler(self.program,self.config()if cfg is None else cfg)
        lowerer=C.SessionLowerer(compiler,P.OWNER,P.OWNER);lowerer.current_method=P.METHOD
        return compiler,lowerer

    def test_actual_source_snapshot_priority_parent_and_frozen_functions(self):
        _,node=P.actual_node(self.program)
        self.assertEqual(F.symbol_path(node.args[2].callee),'CoreConst.getBuffs')
        self.assertEqual(F.symbol_path(node.args[3]),'CoreConst.EventType.Regeneration')
        for row in self.fragment['frozen_cpp_functions']:
            self.assertEqual(F.sha(cpp_function(row['path'],row['marker']).encode()),row['function_sha256'])
        fn=self.program.method(P.CORE,'stealRandomBuff')[1]
        picker=fn.body[1].init
        self.assertEqual(F.symbol_path(picker.callee),'pickRandomStacks')
        self.assertEqual([F.symbol_path(x)for x in picker.args[:2]],['possibleBuffs','numBuffs'])
        self.assertEqual(F.symbol_path(picker.args[-1]),'priorityBuff')
        loop=fn.body[3]
        give=loop.body[1].expr
        self.assertEqual(F.symbol_path(give.callee),'giveStacks')
        self.assertEqual(F.symbol_path(give.args[-1]),'triggerEvent')

    def test_exact_new_signature_retains_old_overloads_and_open_flush_fanout(self):
        cfg=self.config();compiler=C.Compiler(self.program,cfg)
        self.assertEqual(cfg['calls'][P.KEY][:-1],self.fragment['legacy_overloads_unchanged'])
        self.assertEqual(compiler.select_binding(P.KEY,P.ARGS),P.BINDING)
        self.assertNotIn('emits_signals',P.BINDING)
        self.assertNotIn('ready_effect',P.BINDING)
        for args in(['f64','null','i64_enum_view','i64'],['bool','null','i64_enum_view','i64'],
            ['null','null','i64_enum_view','i64'],['i64','event','i64_enum_view','i64'],
            ['i64','null','i64_array','i64'],['i64','null','i64_enum_view','f64'],['i64','null','i64_enum_view','null']):
            with self.subTest(args=args),self.assertRaises(T.Unsupported):compiler.select_binding(P.KEY,args)
        self.assertEqual(compiler.select_binding(P.KEY,['i64'])['cpp'],self.main['calls'][P.KEY][0]['cpp'])
        self.assertIn('rule_steal_random_buff_selected',compiler.select_binding(P.KEY,['i64','event','i64_array'])['cpp'])

    def test_actual_node_cpp_keeps_existing_producer_and_original_activation(self):
        compiler,lowerer=self.lowerer()
        value=P.lower(lowerer,P.actual_node(self.program)[1],'$.actual')
        self.assertEqual([v.type for v in value.children],P.ARGS)
        self.assertEqual(value.children[1].op,'null_selector')
        self.assertEqual(value.children[2].data['key'],'static::CoreConst.getBuffs')
        self.assertEqual(value.children[3].data,102)
        # A standalone expression emitter needs the canonical bindings that
        # Compiler.method/build normally merges from this lowerer's used fields.
        emission=copy.deepcopy(compiler.contract)
        emission.setdefault('fields',{}).update(copy.deepcopy(lowerer.used_fields))
        cpp='\n'.join(T.CppEmitter(emission).expr(value,'')[0])
        self.assertEqual(cpp.count('h.rule_core_const_buffs()'),1)
        self.assertLess(cpp.index('h.rule_core_const_buffs()'),cpp.index('h.rule_steal_random_buff_priority_enum('))
        self.assertIn('no_event',cpp)
        self.assertNotIn('rule_array_copy',cpp)

    def test_missing_off_foreign_bare_self_super_and_external_fail_before_core_return(self):
        shapes={'bare':'stealRandomBuff(2,null,CoreConst.getBuffs(),CoreConst.EventType.Regeneration)',
            'self':'self.stealRandomBuff(2,null,CoreConst.getBuffs(),CoreConst.EventType.Regeneration)',
            'super':'.stealRandomBuff(2,null,CoreConst.getBuffs(),CoreConst.EventType.Regeneration)',
            'external':'other.stealRandomBuff(2,null,CoreConst.getBuffs(),CoreConst.EventType.Regeneration)'}
        for shape,expr in shapes.items():
            owner='gd_core_items/PriorityForeign_'+shape+'.gd'
            params='other'if shape=='external'else''
            sources=dict(self.program.sources);sources[owner]='extends Item\nfunc probe('+params+'):\n\t'+expr+'\n'
            program=F.Program(self.program.parser,sources,self.program.identities)
            for mode in('on','off','missing'):
                cfg=self.config()
                if mode=='off':cfg[P.POLICY]['enabled']=False
                elif mode=='missing':cfg.pop(P.POLICY)
                compiler=C.Compiler(program,cfg)
                with self.subTest(shape=shape,mode=mode),patch.object(C.SessionLowerer,'_expr',hook),self.assertRaises(T.Unsupported):
                    compiler.compile(owner,owner,'probe',['item']if params else[],'void')
        for mode in('missing','off'):
            cfg=self.config()
            if mode=='missing':cfg.pop(P.POLICY)
            else:cfg[P.POLICY]['enabled']=False
            _,lowerer=self.lowerer(cfg)
            with self.subTest(actual=mode),self.assertRaisesRegex(T.Unsupported,'enabled HeartofDarkness'):
                P.lower(lowerer,P.actual_node(self.program)[1],'$.actual_disabled')

    def test_clone_shadow_host_field_and_primitive_binding_drift_reject(self):
        compiler,lowerer=self.lowerer();node=P.actual_node(self.program)[1]
        for mode in('clone','shadow','leaf','method','used_field'):
            test=C.SessionLowerer(compiler,P.OWNER,P.OWNER);test.current_method=P.METHOD;candidate=node
            if mode=='clone':candidate=copy.deepcopy(node)
            elif mode=='shadow':test.locals['CoreConst']='i64'
            elif mode=='leaf':test.leaf='gd_core_items/Item.gd'
            elif mode=='method':test.current_method='onPrepare'
            else:
                test.field('numStealedBuffs','$.field');test.used_fields[P.FIELD]['cpp']='h.fake_amount()'
                # bound_arguments rereads the canonical field,so test the
                # policy inventory directly for an actual Host replacement.
                test.contract.setdefault('fields',{})[P.FIELD]={'type':'i64','storage':'host','cpp':'h.fake_amount()'}
            try:
                with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.lower(test,candidate,'$.bad')
            finally:test.contract.get('fields',{}).pop(P.FIELD,None)
        for change in('getter','binding','primitive','source','by_name'):
            cfg=self.config();_,test=self.lowerer(cfg)
            if change=='getter':test.contract['static_calls']['CoreConst.getBuffs']['cpp']='h.other_view()'
            elif change=='binding':test.contract['calls'][P.KEY][-1]['emits_signals']=[]
            elif change=='primitive':test.contract[P.POLICY]['primitive_files'][0]['sha256']='0'*64
            elif change=='source':
                sources=dict(self.program.sources);sources[P.OWNER]+='\n# byte drift\n'
                test.program=F.Program(self.program.parser,sources,self.program.identities)
            else:
                test.program=copy.copy(self.program);test.program.by_name=dict(self.program.by_name);test.program.by_name['CoreConst']=P.CORE
            with self.subTest(change=change),self.assertRaises(T.Unsupported):P.lower(test,node,'$.drift')

    def test_real_old_coil_fedora_calls_are_unchanged(self):
        cfg=self.config()
        cases=[('gd_core_items/Exclusive/Coil.gd','onChargeReceived',['i64'],'rule_steal_random_buff_default'),
            ('gd_core_items/Exclusive/Fedora.gd','doCooldownEffect',[],'rule_steal_random_buff_selected')]
        with patch.object(C.SessionLowerer,'_expr',hook):
            for owner,name,args,expected in cases:
                compiler=C.Compiler(self.program,copy.deepcopy(cfg));ir=compiler.compile(owner,owner,name,args,'void')
                cpp=T.CppEmitter(compiler.contract).method(ir)
                self.assertIn(expected,cpp);self.assertNotIn('rule_steal_random_buff_priority_enum',cpp)

    def test_real_target217_closes_once_without_native_claim(self):
        cfg=self.config();cfg['target_item_ids']=[217]
        with patch.object(C.SessionLowerer,'_expr',hook):report,header=C.build(self.program,cfg)
        self.assertEqual(report['body_closed_item_ids'],[217],report['items'][0]['blocked'])
        self.assertFalse(report['native_passed'])
        self.assertIn('rule_steal_random_buff_priority_enum(',header)
        self.assertIn('onRegenChanged_callback',header)
        print(json.dumps({'body_closed_item_ids':[217],'native_passed':False,'scope':'one217 Source probe,not Native/corpus acceptance'}))

if __name__=='__main__':unittest.main()
