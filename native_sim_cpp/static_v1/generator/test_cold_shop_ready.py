"""Inject Root/Next's existing _PROGRAM;never load another Program here."""
import copy,json,sys,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import cold_shop_ready_policy as P
import cold_connection_policy as COLD

class ColdShopReadyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if globals().get('_PROGRAM')is None:raise RuntimeError('Inject the already-authorized existing Program;this suite never F.load_program')
        cls.program=_PROGRAM
        cls.main=json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        cls.proof=globals().get('_PROOF')or P.make_policy(cls.program,cls.main)

    def cfg(self):
        cfg=copy.deepcopy(self.main);cfg[P.POLICY]=copy.deepcopy(self.proof);return cfg

    def lowerer(self,cfg=None):
        cfg=self.cfg()if cfg is None else cfg
        return SimpleNamespace(owner=P.OWNER,leaf=P.OWNER,current_method='_readyInit',locals={},
          fields=self.program.fields(P.OWNER),program=self.program,contract=cfg,
          session=SimpleNamespace(program=self.program,contract=cfg))

    def test_roundtrip_exact_constructor_and_tagged_owner_domain(self):
        cfg=json.loads(json.dumps(self.cfg()));P.validate(self.program,cfg)
        self.assertEqual(P.make_policy(self.program,cfg),cfg[P.POLICY])
        self.assertEqual(cfg[P.POLICY]['fresh_owner_values'],[1,3,7])
        self.assertEqual(cfg[P.POLICY]['Owner_enum']['Shop'],0)
        self.assertEqual(cfg[P.POLICY]['owner_field']['type'],'i64')
        self.assertEqual(len(cfg[P.POLICY]['Source_owner_writes']),3)
        self.assertEqual(cfg[P.POLICY]['Source_Item_factories'],[])

    def test_only_original_whole_if_other_ready_and_connect_independent(self):
        fn=self.program.method(P.OWNER,'_readyInit')[1];l=self.lowerer()
        for index,stmt in enumerate(fn.body):self.assertEqual(P.skip_statement(l,stmt,'$.body['+str(index)+']'),index==2)
        self.assertTrue(COLD.skip_statement(l,fn.body[1],'$.body[1]'))
        self.assertFalse(COLD.skip_statement(l,fn.body[2],P.PATH))
        self.assertEqual(l.session.pruned_cold_shop_ready_if['path'],P.PATH)

    def test_missing_off_no_projection_and_owner_stub_still_rejected(self):
        stmt=self.program.method(P.OWNER,'_readyInit')[1].body[2]
        for mode in ('off','missing'):
            cfg=self.cfg()
            if mode=='off':cfg[P.POLICY]['enabled']=False
            else:cfg.pop(P.POLICY)
            self.assertFalse(P.skip_statement(self.lowerer(cfg),stmt,P.PATH))
            with self.assertRaises(T.Unsupported):P.validate(self.program,cfg)
            cfg['fields'][P.CORE+'::ownerType']['cpp']='I64{0}'
            with self.assertRaises(T.Unsupported):P.guard_contract(cfg)

    def test_actual_node_scope_shadow_and_path_guards(self):
        stmt=self.program.method(P.OWNER,'_readyInit')[1].body[2]
        for mode in ('clone','leaf','method','ownerType','CoreConst','self','path','field'):
            l=self.lowerer();n=stmt;path=P.PATH
            if mode=='clone':n=copy.deepcopy(stmt)
            elif mode=='leaf':l.leaf=P.ITEM
            elif mode=='method':l.current_method='onDropped'
            elif mode in ('ownerType','CoreConst','self'):l.locals[mode]='i64'
            elif mode=='path':path='$.body[1]'
            else:l.fields=dict(l.fields);l.fields['ownerType']=(P.ITEM,l.fields['ownerType'][1])
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.skip_statement(l,n,path)
        l=self.lowerer();l.owner=l.leaf=P.ITEM
        self.assertFalse(P.skip_statement(l,stmt,P.PATH))

    def test_source_ast_enum_owner_write_and_ready_reentry_drift(self):
        for mode in ('enum','owner_writer','ready_call','reflect_ready','condition'):
            p=copy.copy(self.program);p.classes=dict(p.classes)
            owner=P.CONST if mode=='enum'else P.OWNER if mode=='condition'else'gd_core_items/WoodenSword.gd'
            info=copy.deepcopy(p.classes[owner]);p.classes[owner]=info
            if mode=='enum':next(e for e in info.decl.enums if e.name=='Owner').members[0]=('Shop',1)
            elif mode=='condition':
                fn=next(f for f in info.decl.funcs if f.name=='_readyInit');fn.body[2].branches[0][0].op='!='
            else:
                fn=copy.deepcopy(self.program.method(P.CORE,'initSockets')[1]);fn.name='newReadyWriter'
                if mode=='owner_writer':fn.body=[p.parser.AssignStmt(p.parser.IdentExpr('ownerType'),'=',p.parser.LitExpr('int',0))]
                else:
                    name='_readyInit'if mode=='ready_call'else'call'
                    args=[]if mode=='ready_call'else[p.parser.LitExpr('str','_readyInit')]
                    fn.body=[p.parser.ExprStmt(p.parser.CallExpr(p.parser.IdentExpr(name),args))]
                info.decl.funcs.append(fn)
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.make_policy(p,self.cfg())

    def test_owner_primitive_base_ready_factory_and_host_alias_cannot_remake(self):
        for mode in ('owner_type','owner_slot','readonly','base','item_base','owner_alias','base_alias','factory','entry'):
            cfg=self.cfg()
            if mode in ('owner_type','owner_slot','readonly'):
                key,value=('type','f64')if mode=='owner_type'else('cpp','I64{0}')if mode=='owner_slot'else('readonly',False)
                cfg['fields'][P.CORE+'::ownerType'][key]=value
            elif mode in ('base','item_base'):
                owner=P.CORE if mode=='base'else P.ITEM;cfg['calls'][owner+'::_readyInit']['cpp']='h.fake()'
            elif mode=='owner_alias':cfg['attributes']['item::ownerType']={'type':'i64','cpp':'0'}
            elif mode=='base_alias':cfg['literal_methods']['item::foreign']={'source_method':P.CORE+'::_readyInit','args':[],'result':'void','cpp':'h.fake()'}
            elif mode=='factory':cfg['static_calls']['Item.new']={'args':[],'result':'item','cpp':'h.shop0()'}
            else:cfg['entry_points']['foreign']={'method':'_readyInit','args':[],'result':'void'}
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.make_policy(self.program,cfg)

    def test_runtime_owner_injection_or_ready_primitive_cannot_be_resealed(self):
        original=Path.read_bytes
        def read(path):
            raw=original(path);return raw+b'\n//owner drift\n'if path.name=='lifecycle.hpp'else raw
        with mock.patch.object(Path,'read_bytes',read),self.assertRaises(T.Unsupported):P.make_policy(self.program,self.cfg())

if __name__=='__main__':unittest.main()
