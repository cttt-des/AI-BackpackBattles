"""Exact Source-control tests;existing _PROGRAM only,no new Program/F.load."""
import copy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import ukulele_loop_policy as P

class UkuleleLoopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if globals().get('_PROGRAM')is None:raise RuntimeError('Inject Root-coordinated existing Program')
        cls.program=_PROGRAM
        cls.main=json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        cls.fragment=globals().get('_FRAGMENT')or P.make_fragment(cls.program,cls.main)

    def cfg(self):
        cfg=copy.deepcopy(self.main)
        cfg['source_while_loops']['loops'].update(copy.deepcopy(self.fragment['source_while_loops']['loops']))
        cfg[P.POLICY]=copy.deepcopy(self.fragment[P.POLICY]);return cfg

    def lowerer(self,cfg=None):
        return SimpleNamespace(owner=P.OWNER,leaf=P.OWNER,current_method=P.METHOD,
          locals={'event':'event'},program=self.program,contract=self.cfg()if cfg is None else cfg,
          session=SimpleNamespace(),source_i64_loop_depth=0)

    def test_real_json_roundtrip_exact_two_distinct_while_roles(self):
        cfg=json.loads(json.dumps(self.cfg()));P.validate(self.program,cfg)
        fn,loop,brk,core_fn,core_loop=P.nodes(self.program)
        self.assertIs(fn.body[0],loop);self.assertIsNot(core_loop,loop)
        self.assertEqual(len([n for n,_,_ in F.walk(loop)if type(n).__name__=='BreakStmt']),1)
        self.assertFalse(any(type(n).__name__=='ContinueStmt'for n,_,_ in F.walk(loop)))
        self.assertEqual(loop.cond.val,True)
        proof=P.authorize_while(self.lowerer(cfg),loop,P.PATH)
        self.assertEqual(proof[P.MARKER],P.POLICY)
        self.assertEqual(proof['break_ast_sha256'],P.digest(brk))
        self.assertEqual(self.fragment['source_while_loops']['loops'][P.KEY],P.loop_manifest(self.program))

    def test_control_scope_only_inside_original_loop_and_finally_restores(self):
        cfg=self.cfg();fn,loop,brk,_,_=P.nodes(self.program)
        lowerer=T.Lowerer(self.program,P.OWNER,cfg)
        lowerer.leaf=P.OWNER;lowerer.current_method=P.METHOD;lowerer.locals={'event':'event'}
        lowerer.session=SimpleNamespace()
        proof=P.authorize_while(lowerer,loop,P.PATH)
        with self.assertRaises(T.Unsupported):lowerer.statements([brk],'outside')
        with P.loop_control_scope(lowerer,loop,P.PATH,proof):
            self.assertIs(P.authorize_control(lowerer,brk,P.BREAK_PATH),True)
            # statements appends [index]. Two no-op placeholders preserve the
            # original branch's real body[2] path without lowering unrelated
            # field/call expressions in this lexical-control-only test.
            statements=[self.program.parser.PassStmt(),self.program.parser.PassStmt(),brk]
            ir=lowerer.statements(statements,P.BREAK_PATH.rsplit('[',1)[0])
            self.assertEqual(ir,[{'op':'loop_control','kind':'break'}])
            self.assertEqual(T.CppEmitter(cfg).statements(ir,'    '),['    break;'])
        self.assertEqual(lowerer.source_i64_loop_depth,0)
        with self.assertRaisesRegex(RuntimeError,'probe'):
            with P.loop_control_scope(lowerer,loop,P.PATH,proof):raise RuntimeError('probe')
        self.assertEqual(lowerer.source_i64_loop_depth,0)
        with self.assertRaises(T.Unsupported):lowerer.statements([brk],'after')
        # Merely setting a nonzero legacy depth cannot launder an original or
        # synthetic Ukulele control at another position.
        lowerer.source_i64_loop_depth=7
        with self.assertRaises(T.Unsupported):P.authorize_control(lowerer,brk,P.BREAK_PATH)
        with P.loop_control_scope(lowerer,loop,P.PATH,proof):
            for foreign,path in ((copy.deepcopy(brk),P.BREAK_PATH),(brk,P.BREAK_PATH+'.nested'),
                (self.program.parser.ContinueStmt(),P.BREAK_PATH)):
                with self.assertRaises(T.Unsupported):P.authorize_control(lowerer,foreign,path)
            with self.assertRaises(T.Unsupported):
                with P.loop_control_scope(lowerer,loop,P.PATH,proof):pass
        self.assertEqual(lowerer.source_i64_loop_depth,7)

    def test_missing_off_clone_foreign_shadow_and_wrong_proof_reject(self):
        loop=P.nodes(self.program)[1]
        for mode in ('missing','off','clone','leaf','method','path','shadow','proof'):
            cfg=self.cfg();lowerer=self.lowerer(cfg);node=loop;path=P.PATH
            if mode=='missing':cfg.pop(P.POLICY)
            elif mode=='off':cfg[P.POLICY]['enabled']=False
            elif mode=='clone':node=copy.deepcopy(loop)
            elif mode=='leaf':lowerer.leaf=P.ITEM
            elif mode=='method':lowerer.current_method='onPrepare'
            elif mode=='path':path='$.body[1]'
            elif mode=='shadow':lowerer.locals['activateIndex']='i64'
            elif mode=='proof':cfg[P.POLICY]['break_ast_sha256']='wrong'
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.authorize_while(lowerer,node,path)
        foreign=self.lowerer();foreign.owner=P.CORE
        proof=P.authorize_while(self.lowerer(),loop,P.PATH)
        self.assertIsNone(P.authorize_while(foreign,loop,P.PATH))
        with self.assertRaises(T.Unsupported):
            with P.loop_control_scope(foreign,loop,P.PATH,proof):pass

    def test_old_two_loops_and_control_rejection_unchanged(self):
        cfg=self.cfg()
        for key,row in P.OLD_LOOPS.items():
            owner,method=key.rsplit('::',1);fn=self.program.method(owner,method)[1]
            loop=next(n for n,_,_ in F.walk(fn.body)if type(n).__name__=='WhileStmt')
            lowerer=T.Lowerer(self.program,owner,cfg);lowerer.leaf=owner;lowerer.current_method=method
            self.assertIsNone(P.authorize_while(lowerer,loop,'old'))
            self.assertEqual(lowerer.require_source_while(loop,'old'),row)
            before=getattr(lowerer,'source_i64_loop_depth',0)
            with P.loop_control_scope(lowerer,loop,'old',row):
                self.assertEqual(getattr(lowerer,'source_i64_loop_depth',0),before)

    def test_source_ast_writer_and_loop_control_drift_reject(self):
        cfg=self.cfg()
        for mode in ('source','continue','writer'):
            p=copy.copy(self.program);p.classes=dict(p.classes)
            if mode=='source':p.sources=dict(p.sources);p.sources[P.OWNER]+='\n'
            else:
                info=copy.deepcopy(p.classes[P.OWNER]);p.classes[P.OWNER]=info
                if mode=='continue':
                    fn=next(f for f in info.decl.funcs if f.name==P.METHOD)
                    fn.body[0].body[2].branches[0][1][-1]=self.program.parser.ContinueStmt()
                else:
                    fn=next(f for f in info.decl.funcs if f.name=='onPrepare');fn.body=[]
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.make_policy(p,cfg)

    def test_host_alias_all_own_fields_binding_and_old_manifest_drift_reject(self):
        cfg=self.cfg()
        for section in ('calls','literal_methods','literal_calls','static_calls','entries','helper_signatures','entry_points'):
            bad=copy.deepcopy(cfg);bad.setdefault(section,{})['foreign_alias']={'source_method':P.KEY,
              'owner':P.OWNER,'method':P.METHOD,'args':[],'result':'void','cpp':'h.fake()'}
            with self.subTest(section=section),self.assertRaises(T.Unsupported):P.make_policy(self.program,bad)
        for field in P.FIELDS:
            bad=copy.deepcopy(cfg);bad['fields'][P.OWNER+'::'+field]={'type':'i64','cpp':'0'}
            with self.subTest(field=field),self.assertRaises(T.Unsupported):P.make_policy(self.program,bad)
        for key in ('item::advanceCooldownPercent','item_array::erase'):
            bad=copy.deepcopy(cfg);bad['calls'][key]={'args':[],'result':'void','cpp':'h.fake()'}
            with self.assertRaises(T.Unsupported):P.make_policy(self.program,bad)
        for key in P.OLD_LOOPS:
            bad=copy.deepcopy(cfg);bad['source_while_loops']['loops'][key]['loop_ast_sha256']='wrong'
            with self.assertRaises(T.Unsupported):P.make_policy(self.program,bad)

if __name__=='__main__':unittest.main()
