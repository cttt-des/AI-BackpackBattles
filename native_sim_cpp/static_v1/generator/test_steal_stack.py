"""Pure exact-consumer generation/authentication; never loads Native."""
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
import steal_stack_policy as P
from source_identifier_projection import cpp_function

ORIGINAL=C.SessionLowerer._expr
def hook(lowerer,node,path):
    result=P.lower(lowerer,node,path)
    return result if result is not None else ORIGINAL(lowerer,node,path)

class StealStackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=F.load_program();cls.root=Path(__file__).parent
        cls.main=json.loads((cls.root/'host_contract.json').read_bytes())
        cls.fragment=json.loads((cls.root/'steal_stack_contract.json').read_bytes())

    def config(self):
        cfg=copy.deepcopy(self.main)
        for key in ('calls','source_bindings'):cfg.setdefault(key,{}).update(copy.deepcopy(self.fragment[key]))
        cfg[P.POLICY]=P.make_policy(self.program,cfg)
        return cfg

    def lowerer(self,cfg=None,leaf=P.OWNER,owner=P.OWNER):
        compiler=C.Compiler(self.program,cfg or self.config())
        lowerer=C.SessionLowerer(compiler,leaf,owner);lowerer.current_method=P.METHOD
        lowerer.locals['luckToRemove']='i64'
        return lowerer

    def test_actual_source_signature_original_amount_removal_parent_and_frozen_cpp(self):
        owner,fn=self.program.method(P.CORE,'stealStack')
        self.assertEqual(owner,P.CORE)
        self.assertEqual([(p.name,p.type_ann)for p in fn.params],[('type','int'),('amount',None),('triggerEvent',None)])
        self.assertEqual(fn.params[2].default.kind,'null')
        remove,give,ret=fn.body
        self.assertEqual(F.symbol_path(remove.init.callee.recv.callee),'opponent')
        self.assertEqual([F.symbol_path(v)for v in remove.init.args],['type','amount','self','triggerEvent'])
        self.assertEqual(F.symbol_path(give.init.args[0].callee),'character')
        self.assertEqual([F.symbol_path(v)for v in give.init.args[1:]],['type','amount','removeEvent'])
        self.assertEqual(ret.expr.name,'giveEvent')
        cpp=cpp_function('native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp',
            'gd::GdVal Gd__gd_core__CoreItem::fn_stealStack(')
        self.assertLess(cpp.index('fn_opponent'),cpp.index('lv_giveEvent ='))
        self.assertIn('lv_type, lv_amount, lv_removeEvent',cpp)
        self.assertNotIn('getAmount',cpp)
        for row in self.fragment['original_cpp_functions']:
            self.assertEqual(F.sha(cpp_function(row['path'],row['marker']).encode()),row['function_sha256'])
        for key,row in self.fragment['source_bindings'].items():
            self.assertEqual(row['effective_source_sha256'],F.sha(self.program.sources[row['source']].encode()),key)
            self.assertEqual(row['method_ast_sha256'],P.digest(self.program.method(row['source'],row['method'])[1]),key)

    def test_only_actual_crow_int_call_default_parent_and_virtual_dependencies(self):
        cfg=self.config();compiler=C.Compiler(self.program,cfg)
        binding=compiler.select_binding(P.KEY,['i64','i64'])
        self.assertEqual(binding['dispatches'],['opponent','character'])
        self.assertEqual(binding['emits_signals'],['character_lucky_changed'])
        for args in (['i64','f64'],['i64','bool'],['i64','null'],['i64','i64','event'],['null','i64']):
            with self.subTest(args=args),self.assertRaises(T.Unsupported):compiler.select_binding(P.KEY,args)
        value=P.lower(self.lowerer(cfg),P.actual_node(self.program)[1],'$.actual')
        self.assertEqual(value.type,'event');self.assertEqual(value.children[0].data,101)
        self.assertEqual(value.data['binding']['cpp'],'h.rule_steal_stack({self}, {arg0}, {arg1}, no_event)')

    def test_disabled_missing_foreign_leaf_bare_self_super_and_external_fail_closed(self):
        node=P.actual_node(self.program)[1]
        for change in ('missing','off','foreign_owner','foreign_leaf','clone','self_shape','super_shape','external','shadow'):
            cfg=self.config();lowerer=self.lowerer(cfg);candidate=node
            if change=='missing':lowerer.contract.pop(P.POLICY,None)
            elif change=='off':lowerer.contract[P.POLICY]['enabled']=False
            elif change=='foreign_owner':lowerer.owner=P.CORE
            elif change=='foreign_leaf':lowerer.leaf=P.CORE
            elif change=='clone':candidate=copy.deepcopy(node)
            elif change in ('self_shape','external'):
                candidate=copy.deepcopy(node)
                candidate.callee=type(node.args[0])(recv=type(node.callee)(name='self'if change=='self_shape'else'other'),attr='stealStack')
            elif change=='super_shape':
                source='extends Crow\nfunc run():\n\t.stealStack(101,1)\n'
                program=F.Program(self.program.parser,{**self.program.sources,'gd_core_items/StealStackForeign.gd':source},self.program.identities)
                owner='gd_core_items/StealStackForeign.gd';fn=program.method(owner,'run')[1]
                candidate=fn.body[0].expr;lowerer.program=program;lowerer.owner=owner;lowerer.leaf=owner
            elif change=='shadow':lowerer.locals['stealStack']='i64'
            with self.subTest(change=change),self.assertRaises(T.Unsupported):P.lower(lowerer,candidate,'$.bad')

    def test_source_binding_primitive_bytes_and_caller_drift_reject(self):
        for change in ('binding','primitive','source','by_name'):
            lowerer=self.lowerer();node=P.actual_node(self.program)[1]
            if change=='binding':lowerer.contract['calls'][P.KEY][0]['cpp']='h.wrong()'
            elif change=='primitive':lowerer.contract[P.POLICY]['refs'][0]['sha256']='0'*64
            elif change=='source':
                sources=dict(self.program.sources);sources[P.OWNER]+='\n# byte drift\n'
                lowerer.program=F.Program(self.program.parser,sources,self.program.identities)
            elif change=='by_name':
                lowerer.program=copy.copy(self.program);lowerer.program.by_name=dict(self.program.by_name)
                lowerer.program.by_name['CoreConst']=P.CORE
            with self.subTest(change=change),self.assertRaises(T.Unsupported):P.lower(lowerer,node,'$.drift')

    def test_shared_primitive_order_null_coercion_original_tag_and_no_flush(self):
        cpp=(self.root/'steal_stack_atoms.inc').read_text(encoding='utf-8')
        self.assertLess(cpp.index('rule_opponent(self)'),cpp.index('if(loser!=no_entity)'))
        self.assertLess(cpp.index('if(loser!=no_entity)'),cpp.index('numeric::as_int(original)'))
        self.assertLess(cpp.index('stacks.lose('),cpp.index('rule_character(self)'))
        self.assertLess(cpp.index('rule_character(self)'),cpp.index('return rule_random_stack_give('))
        self.assertIn('amount,removed)',cpp)
        self.assertNotIn('flush_logging',cpp);self.assertNotIn('begin_delayed_logging',cpp)

    def test_real_target109_source_closes_with_one_temporary_merge_and_no_native_claim(self):
        cfg=self.config();cfg['target_item_ids']=[109]
        with patch.object(C.SessionLowerer,'_expr',hook):report,header=C.build(self.program,cfg)
        self.assertEqual(report['body_closed_item_ids'],[109])
        self.assertTrue(all(not r['blocked']for r in report['items']))
        self.assertIn('h.rule_steal_stack(',header)
        self.assertFalse(report['native_passed'])
        print(json.dumps({'body_closed_item_ids':[109],'native_passed':False,'scope':'Crow Source generation only'}))

if __name__=='__main__':unittest.main()
