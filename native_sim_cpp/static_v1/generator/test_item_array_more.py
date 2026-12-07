"""Flat Item Array family + exact shuffleEngine literal tag;no Native calls."""
import copy
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
from test_typed_array_lowering import typed_array_contract


def more_contract():
    fragment=json.loads((Path(__file__).resolve().parent/'item_array_more_atoms_contract.json').read_bytes())
    contract=typed_array_contract();contract['item_array_more']=fragment['item_array_more']
    contract['views']={'item_view':{'cpp':'typename Host::RuleItemView','element':'item','immutable_elements':True},
                       'core_rng':{'cpp':'CoreRngRef'}}
    contract['calls'].update({'builtin::items':{'args':[],'result':'item_view','cpp':'h.items()','emits_signals':[]},
                              'builtin::rng_receiver':{'args':[],'result':'core_rng','cpp':'h.rng_receiver()','emits_signals':[]},
                              'builtin::array_arg':{'args':[],'result':'item_array','cpp':'h.array_arg()','emits_signals':[]}})
    return contract


class ItemArrayMoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser,cls.sources,cls.identities=F.load_inputs()

    def compile(self,text,args=('item_array',),contract=None):
        sources=dict(self.sources);leaf='gd_core_items/ArrayMoreProbe.gd';sources[leaf]='extends Reference\n'+text
        p=F.Program(self.parser,sources,self.identities)
        c=C.Compiler(p,more_contract() if contract is None else contract)
        ir=c.compile(leaf,leaf,'run',list(args));return ir,T.CppEmitter(c.contract).method(ir)

    def test_duplicate_append_shuffle_fixed_item_forms(self):
        ir,cpp=self.compile('func run(values):\n\tvar copied=values.duplicate(true)\n\tvalues.append_array(values)\n\tvalues.shuffle()\n\treturn copied\n')
        self.assertEqual(ir['result'],'item_array')
        for name in ('rule_item_array_duplicate_more','rule_item_array_append_more','rule_item_array_math_shuffle_more'):
            self.assertIn(name,cpp)
        _,cpp=self.compile('func run(values):\n\tvar copy=items().duplicate()\n\tvalues.append_array(items())\n\tvalues.append_array(null)\n')
        self.assertIn('rule_item_view_duplicate_more',cpp)
        self.assertIn('rule_item_array_append_view_more',cpp)
        self.assertIn('rule_item_array_append_null_more',cpp)

    def test_existing_noarg_duplicate_is_preserved(self):
        _,cpp=self.compile('func run(values):\n\treturn values.duplicate()\n')
        self.assertIn('h.rule_array_duplicate(',cpp)

    def test_shuffle_engine_literal_tag_and_argument_order(self):
        _,cpp=self.compile('func run():\n\trng_receiver().shuffleEngine(array_arg(),"fixed source tag")\n',[])
        self.assertIn('rule_core_shuffle_engine_item_more',cpp)
        self.assertLess(cpp.index('h.array_arg()'),cpp.index('h.rng_receiver()'))
        self.assertNotIn('fixed source tag',cpp)
        _,cpp=self.compile('func run(values):\n\trng_receiver().shuffleEngine(values)\n')
        self.assertIn('rule_core_shuffle_engine_item_more',cpp)

    def test_dynamic_tags_numeric_deep_and_foreign_arrays_reject(self):
        for text,args in [('func run(values,tag):\n\trng_receiver().shuffleEngine(values,tag)\n',['item_array','i64']),
                          ('func run(values):\n\trng_receiver().shuffleEngine(values,"a"+"b")\n',['item_array']),
                          ('func run(values):\n\treturn values.duplicate(1)\n',['item_array']),
                          ('func run(values):\n\tvalues.append_array([1,2])\n',['item_array']),
                          ('func run(values):\n\tvalues.shuffle()\n',['i64_array']),
                          ('func run(values):\n\trng_receiver().shuffle(values)\n',['item_array'])]:
            with self.subTest(text=text),self.assertRaises(T.Unsupported):self.compile(text,args)

    def test_source_proof_and_fixed_cpp_cannot_be_tampered(self):
        for mode in ('domain','cpp','fragment','ast','disabled'):
            contract=more_contract();policy=contract['item_array_more']
            if mode=='domain':policy['execution_domain']='any_context'
            elif mode=='cpp':policy['frozen_cpp'][0]['sha256']='0'*64
            elif mode=='fragment':policy['member_fragment']['sha256']='0'*64
            elif mode=='ast':policy['method_ast_sha256']='0'*64
            else:policy['enabled']=False
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):
                self.compile('func run(values):\n\trng_receiver().shuffleEngine(values,"tag")\n',contract=contract)
        contract=more_contract();contract['calls']['item_array::shuffle']={'args':[],'result':'void','cpp':'h.core_shuffle({recv})'}
        with self.assertRaises(T.Unsupported):self.compile('func run(values):\n\tvalues.shuffle()\n',contract=contract)


if __name__=='__main__':unittest.main()
