"""Pure exact Source/ABI checks. No Native or stubbed two-target generation."""
import copy
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
import blinding_idle_policy as P

class BlindingIdleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=F.load_program()
        cls.main=json.loads((Path(__file__).parent/'host_contract.json').read_bytes())
    def config(self):
        cfg=copy.deepcopy(self.main);cfg[P.POLICY]=P.make_policy(self.program,cfg);return cfg
    def simple(self,cfg=None):
        return SimpleNamespace(program=self.program,contract=self.config()if cfg is None else cfg,
            owner=P.LIGHT,leaf=P.LIGHT,current_method='onRegenChanged',locals={})
    def test_real_main_roundtrip_and_actual_three_nodes_both_leaves(self):
        cfg=json.loads(json.dumps(self.config()))
        self.assertEqual(cfg[P.POLICY],P.make_policy(self.program,cfg))
        nodes,inventory=P.shape(self.program)
        self.assertEqual(len(nodes),3);self.assertEqual(len(inventory),51)
        compiler=C.Compiler(self.program,cfg)
        for leaf in P.LEAVES.values():
            for(method,op),node in nodes.items():
                lowerer=C.SessionLowerer(compiler,leaf,P.LIGHT);lowerer.current_method=method
                value=P.lower(lowerer,node,'$.actual')
                self.assertEqual(value.type,'bool'if op=='read'else'void')
                self.assertEqual([v.type for v in value.children],['character'])
                self.assertEqual(value.children[0].data['key'],P.CORE+'::character')
                self.assertIn('blinding',value.data['binding']['cpp'])
        self.assertNotIn('character::blindingLightActive',cfg['attributes'])
    def test_off_missing_foreign_shadow_clone_and_wrong_args_rejected(self):
        node=P.shape(self.program)[0][('onRegenChanged','read')]
        for mode in ('off','missing','foreign_owner','foreign_leaf','shadow','clone'):
            lowerer=self.simple();testnode=node
            if mode=='off':lowerer.contract[P.POLICY]['enabled']=False
            elif mode=='missing':lowerer.contract.pop(P.POLICY)
            elif mode=='foreign_owner':lowerer.owner=P.CORE
            elif mode=='foreign_leaf':lowerer.leaf=P.DUP
            elif mode=='shadow':lowerer.locals['character']='character'
            else:testnode=copy.deepcopy(node)
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.lower(lowerer,testnode,'$.bad')
        queue=copy.deepcopy(P.shape(self.program)[0][('onBlindingLightTimeout','queue')])
        queue.args.append(self.program.parser.ArrayExpr([]))
        lowerer=self.simple();lowerer.current_method='onBlindingLightTimeout'
        with self.assertRaises(T.Unsupported):P.lower(lowerer,queue,'$.explicit_not_implicit_args')
    def test_contract_cannot_remake_foreign_character_context_timer_or_public_surface(self):
        for mode in ('character','context','util','timer','callback','field','public_bool','generic_idle'):
            c=self.config()
            if mode=='character':c['calls'][P.CORE+'::character']['cpp']='h.other_character({self})'
            elif mode=='context':c['fields'][P.CORE+'::ctx']['readonly']=False
            elif mode=='util':c['attributes']['context::util']['cpp']='h.foreign_util()'
            elif mode=='timer':c['timer_factories'][P.CORE+'::newItemTimer']['cpp']='h.foreign_timer_owner()'
            elif mode=='callback':c['callback_connect']['receiver']='emitter'
            elif mode=='field':c.setdefault('fields',{})[P.LIGHT+'::blind']={'type':'i64','storage':'host','cpp':'h.fake()'}
            elif mode=='public_bool':c['attributes']['character::blindingLightActive']={'type':'bool','cpp':'false'}
            else:c['calls']['core_util::callNextFrame']={'args':['character'],'result':'void','cpp':'h.ignore()'}
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
    def test_source_bytes_new_observer_shadow_or_queue_alias_rejected(self):
        changes=[(P.LIGHT,self.program.sources[P.LIGHT]+'\n# changed source\n'),
            ('gd_core_items/Banana.gd',self.program.sources['gd_core_items/Banana.gd']+'\nfunc newObserver():\n\treturn character().blindingLightActive\n'),
            ('gd_core_items/Banana.gd',self.program.sources['gd_core_items/Banana.gd']+'\nfunc readIdle():\n\treturn ctx._idle_frame_calls\n'),
            (P.CTX,self.program.sources[P.CTX].replace('var _idle_frame_calls: Array = []','var _idle_frame_calls: Array = [null]')),
            (P.SCISSORS,self.program.sources[P.SCISSORS]+'\nfunc character():\n\treturn null\n')]
        for owner,text in changes:
            sources=dict(self.program.sources);sources[owner]=text
            program=F.Program(self.program.parser,sources,self.program.identities)
            with self.subTest(owner=owner),self.assertRaises(T.Unsupported):P.make_policy(program,self.main)
    def test_unrelated_names_and_foreign_object_properties_are_not_intercepted(self):
        parser=self.program.parser;lowerer=self.simple()
        for node in (parser.CallExpr(parser.IdentExpr('abs'),[parser.IdentExpr('blindingLightActive_note')]),
                     parser.AttrExpr(parser.IdentExpr('other'),'blindingLightActive'),
                     parser.CallExpr(parser.AttrExpr(parser.IdentExpr('other'),'callNextFrame'),[])):
            self.assertIsNone(P.lower(lowerer,node,'$.ordinary'))

    def test_derived_field_host_injection_cannot_be_authorized_by_remaking_policy(self):
        cfg=self.config()
        cfg.setdefault('fields',{})[P.SCISSORS+'::regen']={
            'type':'i64','storage':'host','cpp':'h.fake_derived_regen()'}
        with self.assertRaises(T.Unsupported):P.make_policy(self.program,cfg)

if __name__=='__main__':unittest.main()
