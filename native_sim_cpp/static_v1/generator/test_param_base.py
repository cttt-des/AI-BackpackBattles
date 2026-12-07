"""Literal damblock base-value getter and Pine's original arithmetic."""
import copy
import json
from pathlib import Path
import unittest
import frontend as F
import compile_rules as C
import typed_pass as T


class ParamBaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=Path(__file__).parent;cls.p=F.load_program()
        cls.main=json.loads((cls.root/'host_contract.json').read_bytes())
        cls.fragment=json.loads((cls.root/'param_base_contract.json').read_bytes())
        cls.pine=json.loads((cls.root/'pine_max_spikes_contract.json').read_bytes())

    def config(self):
        c=copy.deepcopy(self.main)
        for key in ('literal_methods','source_bindings'):c[key].update(self.fragment[key])
        c['numeric_evolution']['fields'].update(self.pine['numeric_evolution']['fields'])
        current=c['calls']['builtin::min']
        c['calls']['builtin::min']=current+[copy.deepcopy(row) for row in self.pine['calls']['builtin::min'] if row not in current]
        return c

    def test_actual_pine_base_is_evaluated_before_modified_getter(self):
        c=C.Compiler(self.p,self.config());owner='gd_core_items/Exclusive/PineProtector.gd'
        ir=c.compile(owner,owner,'getDamageBlock',[],'f64')
        cpp=T.CppEmitter(c.contract).method(ir)
        self.assertIn('numeric_value::add(',cpp)
        self.assertIn('rule_get_param_modified_base<catalog::ParamKey::damblock>',cpp)
        self.assertLess(cpp.index('numeric_value::add('),cpp.index('rule_get_param_modified_base<'))
        self.assertEqual(ir['result'],'f64')

    def test_other_keys_and_nonfloat_bases_remain_rejected(self):
        owner='gd_core_items/ParamBaseProbe.gd'
        for expression in ('getParamModified("damblock",1)','getParamModified("damblock",null)',
                           'getParamModified("unknown",1.0)','getParamModified("damblock")'):
            sources=dict(self.p.sources);sources[owner]='extends Item\nfunc read():\n\treturn '+expression+'\n'
            program=F.Program(self.p.parser,sources,self.p.identities)
            with self.subTest(expression=expression),self.assertRaises(T.Unsupported):
                C.Compiler(program,self.config()).compile(owner,owner,'read',[],'f64')

    def test_frozen_getter_and_runtime_member_are_bound(self):
        definitions=[source for source,info in self.p.classes.items()
            if any(fn.name=='getParamModified' for fn in info.decl.funcs)]
        self.assertEqual(definitions,['gd_core/CoreItem.gd'])
        for row in self.fragment['source_bindings'].values():
            owner,fn=self.p.method(row['source'],row['method'])
            self.assertEqual(owner,row['source'])
            self.assertEqual(F.sha(json.dumps(F.serialize(fn),sort_keys=True,separators=(',',':')).encode()),row['method_ast_sha256'])
            for ref in row['frozen_cpp']:self.assertEqual(F.sha((F.ROOT/ref['path']).read_bytes()),ref['sha256'])
        for row in self.fragment['runtime_cpp']:
            self.assertEqual(F.sha((F.ROOT/row['path']).read_bytes()),row['sha256'])

    def test_pine_and_original_shields_close_with_exact_join(self):
        c=self.config();c['target_item_ids']=[320,424,426]
        report,_=C.build(self.p,c)
        self.assertEqual(report['body_closed_item_ids'],[320,424,426])
        self.assertFalse(report['native_passed'])


if __name__=='__main__':unittest.main()
