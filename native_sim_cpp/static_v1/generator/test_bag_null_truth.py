"""Exact nullable-empty Truth seam;pure entry and fail-closed checks only."""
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
import bag_null_truth_policy as P
from source_identifier_projection import cpp_function

ORIGINAL=C.SessionLowerer._expr
def hook(lowerer,node,path):
    result=P.lower(lowerer,node,path)
    return result if result is not None else ORIGINAL(lowerer,node,path)

class BagNullTruthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=F.load_program();cls.root=Path(__file__).parent
        cls.main=json.loads((cls.root/'host_contract.json').read_bytes())
        cls.fragment=json.loads((cls.root/'bag_null_truth_contract.json').read_bytes())

    def config(self):
        cfg=copy.deepcopy(self.main);cfg[P.POLICY]=P.make_policy(self.program,cfg)
        return cfg

    def lowerer(self,cfg=None):
        compiler=C.Compiler(self.program,self.config()if cfg is None else cfg)
        lowerer=C.SessionLowerer(compiler,P.OWNER,P.OWNER);lowerer.current_method=P.METHOD
        lowerer.field('itemsInside','$.original_assignment.target')
        return compiler,lowerer

    def test_actual_source_frozen_cpp_and_null_truth_scope(self):
        fn,assignment,condition,getter,decl=P.nodes(self.program)
        self.assertEqual(condition.op,'not')
        self.assertIs(self.program.method(P.OWNER,P.METHOD)[1].body[1].branches[0][0],condition)
        self.assertEqual(F.symbol_path(assignment.val.callee),'getItemsInside')
        self.assertIsNot(assignment.val,getter)
        self.assertIsNone(decl.type_ann)
        for ref in self.fragment['frozen_cpp_functions']:
            self.assertEqual(F.sha(cpp_function(ref['path'],ref['marker']).encode()),ref['function_sha256'])
        atom=(self.root/'bag_null_truth_atoms.inc').read_text()
        self.assertIn('!values.is_null() && values.node->length==0',atom)
        self.assertNotIn('numeric::',atom);self.assertNotIn('rule_array_empty',atom)

    def test_actual_onprepare_entry_preserves_two_getters_field_not_connect_foreach(self):
        compiler=C.Compiler(self.program,self.config())
        with patch.object(C.SessionLowerer,'_expr',hook):
            ir=compiler.compile(P.OWNER,P.OWNER,P.METHOD,[],'void')
        cpp=T.CppEmitter(compiler.contract).method(ir)
        getter='h.rule_bag_get_items_inside(self)'
        self.assertEqual(cpp.count(getter),2)
        first=cpp.index(getter);second=cpp.index(getter,first+1)
        self.assertLess(first,cpp.index('.itemsInside ='))
        self.assertLess(cpp.index('.itemsInside ='),second)
        self.assertLess(second,cpp.index('h.rule_bag_null_empty_truth('))
        self.assertLess(cpp.index('h.rule_bag_null_empty_truth('),cpp.index('h.rule_connect_for_combat('))
        self.assertIn('(!numeric::truth(',cpp)
        self.assertIn('h.rule_array_capture(',cpp)
        self.assertRegex(cpp,r'rule_(?:base_)?character')
        self.assertNotIn('h.rule_array_empty(',cpp)
        self.assertEqual(ir['body'][0]['target'].data,P.FIELD)
        self.assertEqual(ir['body'][1]['branches'][0][0].data,'not')

    def test_missing_off_foreign_clone_shadow_and_inner_escape_reject(self):
        cfg=self.config();compiler,lowerer=self.lowerer(cfg)
        actual=P.nodes(self.program)[2]
        for change in ('missing','off','owner','leaf','method','clone','shadow_field','shadow_getter','inner'):
            # A fresh lowerer reuses the already authenticated Compiler/layout;
            # no whole class generation is repeated for the negative matrix.
            test=C.SessionLowerer(compiler,P.OWNER,P.OWNER);test.current_method=P.METHOD
            test.field('itemsInside','$.assignment.target');node=actual
            original_policy=test.contract.get(P.POLICY)
            if change=='missing':test.contract.pop(P.POLICY,None)
            elif change=='off':test.contract[P.POLICY]={**original_policy,'enabled':False}
            elif change=='owner':test.owner=P.BAG
            elif change=='leaf':test.leaf=P.BAG
            elif change=='method':test.current_method='onLuckyChanged'
            elif change=='clone':node=copy.deepcopy(actual)
            elif change=='shadow_field':test.locals['itemsInside']='item_array'
            elif change=='shadow_getter':test.locals['getItemsInside']='i64'
            else:node=actual.expr
            try:
                with self.subTest(change=change),self.assertRaises(T.Unsupported):P.lower(test,node,'$.bad')
            finally:test.contract[P.POLICY]=original_policy

    def test_host_slot_or_used_binding_drift_cannot_replace_saved_field(self):
        for storage in ('host','rule'):
            cfg=self.config();cfg.setdefault('fields',{})[P.FIELD]={
                'type':'item_array','storage':storage,'cpp':'h.fake_inside()'}
            with self.subTest(storage=storage),self.assertRaisesRegex(T.Unsupported,'canonical generated field binding'):
                P.make_policy(self.program,cfg)
        _,lowerer=self.lowerer();lowerer.used_fields[P.FIELD]['cpp']='h.fake_inside()'
        with self.assertRaisesRegex(T.Unsupported,'field binding'):
            P.lower(lowerer,P.nodes(self.program)[2],'$.wrong_binding')

    def test_actual_bytes_getter_binding_or_truth_primitive_proof_drift_reject(self):
        actual=P.nodes(self.program)[2]
        for change in ('source','getter','primitive','field'):
            cfg=self.config();_,lowerer=self.lowerer(cfg)
            if change=='source':
                sources=dict(self.program.sources);sources[P.OWNER]+='\n# byte drift\n'
                lowerer.program=F.Program(self.program.parser,sources,self.program.identities)
            elif change=='getter':lowerer.contract['calls'][P.GETTER]['cpp']='h.fake_getter()'
            elif change=='primitive':lowerer.contract[P.POLICY]['primitive_files'][0]['sha256']='0'*64
            else:lowerer.contract[P.POLICY]['field_ast_sha256']='0'*64
            with self.subTest(change=change),self.assertRaises(T.Unsupported):P.lower(lowerer,actual,'$.drift')

    def test_generic_local_array_empty_and_foreign_shape_are_not_opened(self):
        # Direct generic Array.empty stays the original checked Bool API. No
        # shared calls/bindings are installed by this fragment.
        self.assertNotIn('calls',self.fragment)
        sources=dict(self.program.sources);owner='gd_core_items/BagTruthForeignProbe.gd'
        sources[owner]='extends Bag\nfunc probe():\n\tif not getItemsInside().empty():\n\t\tpass\n'
        program=F.Program(self.program.parser,sources,self.program.identities)
        with patch.object(C.SessionLowerer,'_expr',hook),self.assertRaisesRegex(T.Unsupported,'actual RangerBag not/if'):
            C.Compiler(program,self.config()).compile(owner,owner,'probe',[],'void')
        generic=type(P.nodes(self.program)[3])(callee=type(P.nodes(self.program)[2].expr.callee)(
            recv=type(P.nodes(self.program)[3].callee)(name='localArray'),attr='empty'),args=[])
        _,lowerer=self.lowerer();self.assertIsNone(P.lower(lowerer,generic,'$.generic'))

if __name__=='__main__':unittest.main()
