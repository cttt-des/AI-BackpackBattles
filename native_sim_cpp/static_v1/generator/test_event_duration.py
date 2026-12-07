"""The actual ExtraAngy callback keeps duration tags to Float assignment."""
import copy
import json
from pathlib import Path
import unittest
import frontend as F
import compile_rules as C
import typed_pass as T
import event_duration_policy as P


class EventDurationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=Path(__file__).parent
        cls.p=F.load_program()
        cls.main=json.loads((cls.root/'host_contract.json').read_bytes())
        cls.fragment=json.loads((cls.root/'event_duration_contract.json').read_bytes())

    def config(self):
        cfg=copy.deepcopy(self.main)
        cfg[P.SECTION]=copy.deepcopy(self.fragment[P.SECTION])
        cfg['source_bindings'].update(self.fragment['source_bindings'])
        return cfg

    def test_real_callback_preserves_read_tag_until_annotated_assignment(self):
        c=C.Compiler(self.p,self.config())
        ir=c.compile(P.OWNER,P.OWNER,P.METHOD,['event'],'void')
        def assignments(node):
            if isinstance(node,dict):
                if node.get('op')=='assign':yield node
                for child in node.values():yield from assignments(child)
            elif isinstance(node,(list,tuple)):
                for child in node:yield from assignments(child)
        assignment=next(row for row in assignments(ir['body'])
            if row['target'].op=='field' and row['target'].data.endswith('::battleRageDur'))
        value=assignment['value']
        self.assertEqual((value.op,value.type),('cast','f64'))
        self.assertEqual((value.children[0].op,value.children[0].type),('call',T.EVOLVING_NUMERIC))
        cpp=T.CppEmitter(c.contract).method(ir)
        self.assertLess(cpp.index('h.rule_event_duration_param_zero('),cpp.index('numeric_value::as_float('))
        self.assertEqual(cpp.count('h.rule_event_duration_param_zero('),1)

    def test_source_call_default_and_representation_drift_are_rejected(self):
        for mode in ('disabled','caller','call','getter','fragment','representation'):
            cfg=self.config();p=cfg[P.SECTION]
            if mode=='disabled':p['enabled']=False
            elif mode=='caller':p['effective_source_sha256']='0'*64
            elif mode=='call':p['call_ast_sha256']='0'*64
            elif mode=='getter':p['getter_method_ast_sha256']='0'*64
            elif mode=='fragment':p['member_fragment']['sha256']='0'*64
            else:p['runtime_cpp'][0]['sha256']='0'*64
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):
                C.Compiler(self.p,cfg).compile(P.OWNER,P.OWNER,P.METHOD,['event'],'void')

    def test_other_keys_defaults_and_callers_have_no_new_permission(self):
        for query in ('event.getParam("duration",0.0)','event.getParam("duration",false)',
                      'event.getParam("duration",1)','event.getParam("other",0)'):
            sources=dict(self.p.sources)
            sources[P.OWNER]=sources[P.OWNER].replace('event.getParam("duration", 0)',query)
            program=F.Program(self.p.parser,sources,self.p.identities)
            with self.subTest(query=query),self.assertRaises(T.Unsupported):
                C.Compiler(program,self.config()).compile(P.OWNER,P.OWNER,P.METHOD,['event'],'void')
        owner='gd_core_items/DurationProbe.gd'
        sources=dict(self.p.sources);sources[owner]='extends Item\nfunc read(event):\n\tvar answer = event.getParam("duration",0)\n'
        program=F.Program(self.p.parser,sources,self.p.identities)
        with self.assertRaises(T.Unsupported):
            C.Compiler(program,self.config()).compile(owner,owner,'read',['event'],'void')

    def test_getter_frozen_bodies_and_whole_kind_are_bound(self):
        for row in self.fragment['source_bindings'].values():
            owner,fn=self.p.method(row['source'],row['method'])
            self.assertEqual(owner,row['source'])
            self.assertEqual(P.digest(fn),row['method_ast_sha256'])
            for ref in row['frozen_cpp']:
                body=(F.ROOT/ref['path']).read_bytes()
                self.assertEqual(F.sha(body),ref['sha256'])
                marker=('Gd__'+row['source'].removesuffix('.gd').replace('/','__')+'::fn_'+row['method']).encode()
                self.assertIn(marker,body)
        cfg=self.config();cfg['target_item_ids']=[162]
        report,_=C.build(self.p,cfg)
        self.assertEqual(report['body_closed_item_ids'],[162])
        self.assertFalse(report['native_passed'])


if __name__=='__main__':unittest.main()
