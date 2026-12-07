"""Finite-key pure checks;effect representation is supplied by Root's package."""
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
import ring_param_policy as P

ORIGINAL=C.SessionLowerer._expr
def hook(lowerer,node,path):
    result=P.lower(lowerer,node,path)
    if result is not None:return result
    result=ORIGINAL(lowerer,node,path);P.authorize(lowerer,node,path,result);return result

def effect_attributes():
    # Root's agreed getter/setter interface. This is test-memory only;this file
    # neither installs nor claims the independent effect_ref implementation.
    result={}
    for name,suffix in(('stackType','stack'),('triggerType','trigger')):
        result['effect_ref::'+name]={'type':'i64','cpp':'h.rule_ring_effect_'+suffix+'({recv})',
            'readonly':False,'phase':'after_setup','source_field':P.INNER+'::'+name,
            'write':{'cpp':'h.rule_ring_effect_set_'+suffix+'({recv}, {value})','coerce':'i64','emits_signals':[]}}
    return result

class RingParamTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=F.load_program();root=Path(__file__).parent
        cls.main=json.loads((root/'host_contract.json').read_bytes())
        cls.fragment=json.loads((root/'ring_param_contract.json').read_bytes())

    def config(self):
        cfg=copy.deepcopy(self.main)
        for section in('views','helper_signatures'):cfg.setdefault(section,{}).update(copy.deepcopy(self.fragment[section]))
        cfg['views'].setdefault('effect_ref',{'cpp':'test_only_effect_ref'})
        cfg['attributes'].update(effect_attributes())
        for name in('stackType','triggerType'):
            field=self.program.fields(P.INNER)[name][1]
            cfg.setdefault('attribute_source_bindings',{})['effect_ref::'+name]={
                'source':P.INNER,'field':name,'effective_source_sha256':F.sha(self.program.sources[P.OWNER].encode()),
                'field_ast_sha256':P.digest(field),'frozen_cpp':[]}
        cfg[P.POLICY]=P.make_policy(self.program,cfg)
        return cfg

    def test_actual_get_scaled_param_keeps_getP_float_multiply_round(self):
        with patch.object(C.SessionLowerer,'_expr',hook):
            compiler=C.Compiler(self.program,self.config())
            ir=compiler.compile(P.OWNER,P.OWNER,'getScaledParam',[P.TYPE,'f64'],'f64')
        cpp=T.CppEmitter(compiler.contract).method(ir)
        self.assertIn('rule_ring_param_get',cpp)
        self.assertIn('numeric::mul',cpp);self.assertIn('numeric::round',cpp)
        self.assertNotIn('getScaledParam',self.config().get('calls',{}))
        returns=ir['body'][-1]['value']
        self.assertEqual(returns.type,'f64')
        self.assertEqual(set(compiler.ring_param_audit['roles']),{'helper_get'})

    def test_actual_stack_and_scale_producers_preserve_original_Int_add(self):
        compiler=C.Compiler(self.program,self.config());lowerer=C.SessionLowerer(compiler,P.OWNER,P.OWNER)
        lowerer.current_method='giveStacksFromEffect';lowerer.locals['effect']='effect_ref'
        nodes=P.nodes(self.program)
        with patch.object(C.SessionLowerer,'_expr',hook):
            stack=lowerer.expr(nodes['stack'],'$.stack')
            scale=lowerer.expr(nodes['scale'],'$.scale')
            value=lowerer.expr(nodes['scale_get'],'$.scale_get')
        self.assertEqual(stack.type,P.TYPE);self.assertEqual(scale.type,P.TYPE);self.assertEqual(value.type,'f64')
        self.assertEqual(scale.children[0].op,'binary');self.assertEqual(scale.children[0].data,'+')
        self.assertEqual(scale.children[0].children[1].data,1)
        cpp='\n'.join(T.CppEmitter(compiler.contract).expr(scale,'')[0])
        self.assertLess(cpp.index('numeric::add'),cpp.index('rule_ring_scale_key'))
        self.assertEqual([(i,k)for i,_,k in P.STACKS],[(101,'lucky'),(102,'regeneration'),(103,'vampirism'),
            (104,'spikes'),(105,'mana'),(106,'empower'),(107,'heat'),(108,'poison'),(109,'blind'),(110,'cold')])

    def test_private_helper_domain_and_no_opaque_state_api_escape(self):
        for section,key,row in [('fields',P.OWNER+'::newKey',{'type':P.TYPE}),
            ('entry_points','readRingKey',{'args':[P.TYPE],'result':'f64'}),
            ('helper_signatures','other',{'args':[P.TYPE],'result':'f64'}),
            ('calls',P.HELPER,{'args':[P.TYPE,'f64'],'result':'f64','cpp':'h.handwritten_ring_leaf()'})]:
            cfg=self.config();cfg.setdefault(section,{})[key]=row
            with self.subTest(section=section),self.assertRaises(T.Unsupported):P.make_policy(self.program,cfg)
        with patch.object(C.SessionLowerer,'_expr',hook),self.assertRaises(T.Unsupported):
            C.Compiler(self.program,self.config()).compile(P.OWNER,P.OWNER,'getScaledParam',['i64','f64'],'f64')

    def test_shadow_by_name_inner_MRO_actual_bytes_and_foreign_node_reject(self):
        for change in('by_name','inner_shadow','actual_bytes'):
            if change=='actual_bytes':
                sources=dict(self.program.sources);sources[P.OWNER]+='\n# actual byte drift\n'
                program=F.Program(self.program.parser,sources,self.program.identities)
            else:
                program=copy.copy(self.program);program.by_name=dict(program.by_name)
                program.by_name['MagicRing'if change=='by_name'else'RingEffect']='gd_core_items/Item.gd'
            cfg=self.config()
            with self.subTest(change=change),self.assertRaises(T.Unsupported):
                compiler=C.Compiler(program,cfg);lowerer=C.SessionLowerer(compiler,P.OWNER,P.OWNER)
                lowerer.current_method='getScaledParam';P.context(lowerer)
        compiler=C.Compiler(self.program,self.config());lowerer=C.SessionLowerer(compiler,P.OWNER,P.OWNER)
        lowerer.current_method='giveStacksFromEffect';lowerer.locals['effect']='effect_ref'
        self.assertIsNone(P.lower(lowerer,copy.deepcopy(P.nodes(self.program)['stack']),'$.foreign'))
        lowerer.locals['str']='i64'
        with self.assertRaises(T.Unsupported):P.lower(lowerer,P.nodes(self.program)['scale'],'$.shadow')

    def test_explicit_binding_and_primitive_hash_drift_reject(self):
        for change in('attr','primitive','signature'):
            cfg=self.config()
            if change=='attr':cfg['attributes']['effect_ref::stackType']['cpp']='h.wrong()'
            elif change=='primitive':cfg[P.POLICY]['refs'][0]['sha256']='0'*64
            else:cfg['helper_signatures'][P.HELPER]['args'][0]='i64'
            compiler=C.Compiler(self.program,cfg);lowerer=C.SessionLowerer(compiler,P.OWNER,P.OWNER)
            lowerer.current_method='getScaledParam'
            with self.subTest(change=change),self.assertRaises(T.Unsupported):P.context(lowerer)
        print(json.dumps({'scope':'finite14 keys and actual getScaledParam Source IR only',
                          'native_passed':False,'full_ring_closed_unclaimed':True}))

if __name__=='__main__':unittest.main()
