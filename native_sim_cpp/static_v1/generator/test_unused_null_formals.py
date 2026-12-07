"""Dedicated Null for one unobserved formal;no ordinary Null value family."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
from test_potion_literal_signals import potion_literal_signal_contract

KEY='gd_core_items/Potion.gd::activate'


def unused_null_formal_contract(program):
    owner,name=KEY.rsplit('::',1);fn=program.method(owner,name)[1]
    path='native_sim_cpp/versions/1.1.10/gen/shards/shard_11.cpp'
    return {'unused_literal_null_formals': {KEY: {'source_method':KEY,
        'formals':[{'index':3,'name':'animationOverride'}], 'cpp_type':'std::nullptr_t'}},
        'source_bindings': {KEY: {'source':owner,'method':name,
            'effective_source_sha256':F.sha(program.sources[owner].encode()),
            'method_ast_sha256':F.sha(json.dumps(F.serialize(fn),sort_keys=True,separators=(',',':'),allow_nan=False).encode()),
            'frozen_cpp':[{'path':path,'sha256':F.sha((F.ROOT/path).read_bytes())}],
            'scope':'Only unused unannotated animationOverride literal Null/default;body and later defaults contain no formal reference;'
                    'provided nonnull values retain their original type/evaluation,not a numeric or identity Null'}}}


class UnusedNullFormalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.parser,cls.sources,cls.identities=F.load_inputs()

    def program(self, run='activate()', body='mark()', declaration='animationOverride=null', later='emitSignal:bool=true', extra=''):
        source='extends Reference\nfunc activate(a=1,b=true,c=false,'+declaration+','+later+'):\n\t'+body+'\n'+extra+'\nfunc run():\n\t'+run+'\n'
        return F.Program(self.parser,{'gd_core_items/Potion.gd':source},{})

    def contract(self,p):
        c=unused_null_formal_contract(p)
        c['calls']={'builtin::mark':{'args':[],'result':'void','cpp':'h.mark()'},
            'builtin::effect':{'args':[],'result':'f64','cpp':'h.effect()'},
            'builtin::first':{'args':[],'result':'i64','cpp':'h.first()'},
            'builtin::last':{'args':[],'result':'bool','cpp':'h.last()'}}
        return c

    def compile(self,p):
        c=C.Compiler(p,self.contract(p));ir=c.compile('gd_core_items/Potion.gd','gd_core_items/Potion.gd','run',[])
        return c,ir,T.CppEmitter(c.contract).method(ir)

    def test_default_and_explicit_literal_null_use_only_dedicated_parameter_type(self):
        c,_,_=self.compile(self.program())
        callee=next(row for row in c.order if row['name']=='activate')
        self.assertEqual(callee['defaults'][3]['raw_type'],T.UNUSED_FORMAL_NULL)
        self.assertFalse(any(row.get('name')=='animationOverride' for row in callee['body']))
        c,_,cpp=self.compile(self.program('activate(0,true,false,null,true)'))
        callee=next(row for row in c.order if row['name']=='activate')
        self.assertEqual(callee['params'][3]['type'],T.UNUSED_FORMAL_NULL)
        self.assertIn('std::nullptr_t',cpp)
        self.assertIn('nullptr',cpp)
        self.assertNotIn('numeric::as_',cpp)

    def test_provided_effect_and_original_scalar_type_stay_in_source_argument_order(self):
        c,_,cpp=self.compile(self.program('activate(first(),true,false,effect(),last())'))
        callee=next(row for row in c.order if row['name']=='activate')
        self.assertEqual(callee['params'][3]['type'],'f64')
        self.assertEqual(cpp.count('h.effect()'),1)
        self.assertLess(cpp.index('h.first()'),cpp.index('h.effect()'))
        self.assertLess(cpp.index('h.effect()'),cpp.index('h.last()'))
        self.assertIn('volatile F64',cpp)
        self.assertNotIn('std::nullptr_t',cpp)
        for expression,typ in [('99','i64'),('true','bool'),('2.5','f64')]:
            c,_,_=self.compile(self.program('activate(0,true,false,'+expression+',true)'))
            self.assertEqual(next(row for row in c.order if row['name']=='activate')['params'][3]['type'],typ)

    def test_ignored_numeric_helper_keeps_independent_fp_work(self):
        p=self.program('activate(0,true,false,numeric())',extra='func numeric():\n\treturn 1.0 / 3.0\n')
        c,_,cpp=self.compile(p)
        helper=next(row for row in c.order if row['name']=='numeric')
        self.assertTrue(helper['source_fp_context'])
        self.assertTrue(helper['preserve_source_fp'])
        self.assertIn('volatile F64',T.CppEmitter(c.contract).method(helper))
        self.assertIn('volatile F64',cpp)

    def test_formal_read_forward_write_annotation_or_later_default_reject(self):
        for kwargs in ({'body':'return animationOverride'}, {'body':'mark(animationOverride)'},
                       {'body':'animationOverride=0'}, {'declaration':'animationOverride:float=null'},
                       {'declaration':'animationOverride=0'}, {'later':'emitSignal=animationOverride'}):
            p=self.program(**kwargs)
            with self.subTest(kwargs=kwargs),self.assertRaises(T.Unsupported):C.Compiler(p,self.contract(p))
        p=self.program();contract=self.contract(p);changed=self.program(body='mark()\n\tmark()')
        with self.assertRaises(T.Unsupported):C.Compiler(changed,contract)

    def test_no_general_null_local_field_return_or_other_formal_is_opened(self):
        for run,extra in [('var x=null',''),('return null',''),('return field','var field=null\n'),
                          ('return int(null)',''),('other(null)','func other(x=null):\n\tpass\n')]:
            p=self.program(run,extra=extra)
            with self.subTest(run=run),self.assertRaises(T.Unsupported):self.compile(p)
        p=self.program(extra='func other(x):\n\tpass\n');c=C.Compiler(p,self.contract(p))
        with self.assertRaisesRegex(T.Unsupported,'ordinary parameter'):
            c.compile('gd_core_items/Potion.gd','gd_core_items/Potion.gd','other',[T.UNUSED_FORMAL_NULL])

    def test_actual_potion_activate_natural_defaults_and_explicit_null(self):
        p=F.Program(self.parser,self.sources,self.identities)
        c=json.loads((Path(__file__).resolve().parent/'host_contract.json').read_text(encoding='utf8'))
        for fragment in (potion_literal_signal_contract(p),unused_null_formal_contract(p)):
            for key,value in fragment.items():c.setdefault(key,{}).update(copy.deepcopy(value))
        compiler=C.Compiler(p,c);leaf='gd_core_items/ManaPotion.gd';owner='gd_core_items/Potion.gd'
        ir=compiler.compile(leaf,owner,'activate',[])
        self.assertEqual(ir['result'],'void')
        self.assertEqual(next(row for row in ir['defaults'] if row['index']==3)['raw_type'],T.UNUSED_FORMAL_NULL)
        self.assertIn('rule_bus_emit_item',T.CppEmitter(compiler.contract).method(ir))
        ir=compiler.compile(leaf,owner,'activate',['damage_result','bool','bool',T.UNUSED_FORMAL_NULL,'bool'])
        self.assertEqual(ir['params'][3]['type'],T.UNUSED_FORMAL_NULL)
        self.assertIn('std::nullptr_t',T.CppEmitter(compiler.contract).method(ir))


if __name__=='__main__':unittest.main()
