"""Few exact Source/ABI checks and one actual376 generation;never Native."""
import copy
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
import rope_ledger_policy as P

ORIGINAL=C.SessionLowerer._expr
def hook(lowerer,node,path):
    result=P.lower(lowerer,node,path)
    return result if result is not None else ORIGINAL(lowerer,node,path)

class RopeLedgerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=F.load_program()
        cls.main=json.loads((Path(__file__).parent/'host_contract.json').read_bytes())
    def config(self):
        c=copy.deepcopy(self.main);c[P.POLICY]=P.make_policy(self.program,c);return c
    def lowerer(self,c=None,method='onTriggerItemActivated'):
        l=C.SessionLowerer(C.Compiler(self.program,self.config() if c is None else c),P.OWNER,P.OWNER)
        l.current_method=method;return l
    def test_actual_four_nodes_and_json_complete_inventory(self):
        cfg=json.loads(json.dumps(self.config()));self.assertEqual(cfg[P.POLICY],P.make_policy(self.program,cfg))
        nodes,inventory,decl=P.shape(self.program);self.assertEqual(len(inventory),5)
        self.assertEqual(type(decl.init).__name__,'DictExpr')
        for (method,op),node in nodes.items():
            value=P.lower(self.lowerer(cfg,method),node,'$.actual')
            self.assertEqual(value.type,'f64');self.assertEqual([v.type for v in value.children],['item','f64'])
            self.assertIn('rule_rope_ledger_'+op,value.data['binding']['cpp'])
        self.assertNotIn('context::rope_speedups',cfg.get('attributes',{}))
    def test_off_missing_clone_foreign_shadow_and_materialized_rejected(self):
        node=P.shape(self.program)[0][('onTriggerItemActivated','get')]
        for change in ('off','missing','clone','foreign','shadow','materialized'):
            l=self.lowerer();n=node
            if change=='off':l.contract[P.POLICY]['enabled']=False
            elif change=='missing':l.contract.pop(P.POLICY)
            elif change=='clone':n=copy.deepcopy(n)
            elif change=='foreign':l.leaf=P.CORE
            elif change=='shadow':l.locals['ctx']='context'
            else:n=node.callee.recv
            with self.subTest(change=change),self.assertRaises(T.Unsupported):P.lower(l,n,'$.bad')
    def test_canonical_storage_context_factory_callback_and_timer_drift_cannot_be_remade(self):
        for change in ('field','ctx','factory','callback','stop','materialized','reflection'):
            c=self.config()
            if change=='field':c.setdefault('fields',{})[P.OWNER+'::speedUpItem']={'type':'item','storage':'host','cpp':'h.fake()'}
            elif change=='ctx':c['fields'][P.CORE+'::ctx']['cpp']='h.other_context()'
            elif change=='factory':c['timer_factories'][P.CORE+'::newItemTimer']['cpp']='h.foreign_owner()'
            elif change=='callback':c['callback_connect']['receiver']='emitter'
            elif change=='stop':c['calls']['timer::stop']['cpp']='h.ignore_stop()'
            elif change=='materialized':c.setdefault('attributes',{})['context::rope_speedups']={'type':'float_dict','cpp':'h.fake()'}
            else:c.setdefault('calls',{})['context::get']={'args':['i64'],'result':'context','cpp':'h.reflect()'}
            with self.subTest(change=change),self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
    def test_source_new_observer_initializer_alias_common_write_or_ready_drift_rejected(self):
        variants=[(P.OWNER,self.program.sources[P.OWNER]+'\n# byte drift\n'),
            ('gd_core_items/Banana.gd',self.program.sources['gd_core_items/Banana.gd']+'\nfunc leakRope():\n\tvar alias = ctx.rope_speedups\n'),
            ('gd_core_items/Banana.gd',self.program.sources['gd_core_items/Banana.gd']+'\nvar ledgerAlias = ctx.rope_speedups\n'),
            (P.UTIL,self.program.sources[P.UTIL].replace('var val2 = dict.get(key, 0) - val','var val2 = dict.get(key, 0) + val'))]
        for owner,text in variants:
            sources=dict(self.program.sources);sources[owner]=text;p=F.Program(self.program.parser,sources,self.program.identities)
            with self.subTest(owner=owner),self.assertRaises(T.Unsupported):P.make_policy(p,self.main)
    def test_actual376_one_target_preserves_timer_callbacks_and_leaf_clip_body(self):
        cfg=self.config();cfg['target_item_ids']=[376]
        with patch.object(C.SessionLowerer,'_expr',hook):report,cpp=C.build(self.program,cfg)
        self.assertEqual(report['body_closed_item_ids'],[376],report['items'][0]['blocked'])
        self.assertFalse(report['native_passed'])
        for name in ('get','add','sub'):self.assertIn('h.rule_rope_ledger_'+name+'(',cpp)
        for text in ('onSpeedTimeout','onTriggerItemActivated','rule_new_item_timer','rule_timer_start','rule_timer_stop','numeric::min'):
            self.assertIn(text,cpp)
        print(json.dumps({'body_closed_item_ids':[376],'native_passed':False,'scope':'one actual Rope Source target'}))

    def test_unrelated_substring_call_ignored_but_real_foreign_property_rejected(self):
        parser=self.program.parser
        lowerer=SimpleNamespace(owner=P.CORE,leaf=P.CORE,current_method='foreign',locals={})
        ordinary=parser.CallExpr(parser.IdentExpr('abs'),[parser.IdentExpr('rope_speedups_note')])
        self.assertIsNone(P.lower(lowerer,ordinary,'$.ordinary'))
        for expr in (parser.AttrExpr(parser.IdentExpr('foreign'),'rope_speedups'),
                     parser.CallExpr(parser.IdentExpr('abs'),
                                     [parser.AttrExpr(parser.IdentExpr('foreign'),'rope_speedups')]),
                     parser.CallExpr(parser.AttrExpr(parser.AttrExpr(parser.IdentExpr('foreign'),'rope_speedups'),'get'),
                                     [parser.IdentExpr('rope_speedups_note')])):
            with self.subTest(expr=type(expr).__name__),self.assertRaises(T.Unsupported):
                P.lower(lowerer,expr,'$.foreign')

if __name__=='__main__':unittest.main()
