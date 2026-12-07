"""Text guards run without Program;Root injects one for Source/IR checks."""
import copy,json,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import frontend as F
import typed_pass as T
import pestilence_diag_policy as P

class PestilenceTextTests(unittest.TestCase):
    def cfg(self):return json.loads(Path(P.__file__).with_name('host_contract.json').read_bytes())
    def test_actual_two_whole_caller_gates_and_recipe(self):
        gates=P.frozen_gates();self.assertEqual(len(gates['callers']),2)
        own,parent=gates['callers']
        self.assertIn('native_trace_diag_enabled',own['guard_header'])
        self.assertIn('&&',own['guard_header'])
        self.assertEqual(parent['guard_header'],'if (gd::native_trace_diag_enabled(this->f_ctx)) {')
        self.assertEqual(P.PATHS[P.OWNER,'getAffectedItems'],('$.body[1]',))
        self.assertEqual(P.PATHS[P.PARENT,'onOpponentHeal'],('$.body[1]','$.body[2]','$.body[3]','$.body[4]'))
        original=P.cpp_function
        def trace_call_only(path,marker):
            text=original(path,marker)
            if 'StrongPestilenceFlask::fn_getAffectedItems'in marker:return text.replace(' && gd::native_trace_diag_enabled(this->f_ctx)','')
            return text
        with patch.object(P,'cpp_function',trace_call_only),self.assertRaises(T.Unsupported):P.frozen_gates()
    def test_parent_fields_getters_and_trace_protocol_cannot_be_injected(self):
        main=self.cfg();P.guard_contract(main)
        for section in P.TABLES:
            for name in ('getAffectedItems','onOpponentHeal','newItemTimer','_readyInit','getP1','getP3','getP4'):
                cfg=copy.deepcopy(main);cfg.setdefault(section,{})['foreign::'+name]={'args':[],'result':'void','cpp':'h.skip()'}
                with self.subTest(section=section,name=name),self.assertRaises(T.Unsupported):P.guard_contract(cfg)
        for section in ('fields','attributes'):
            for key in (P.OWNER+'::poisonTimer','core_rng::oracle_trace','core_rng::_stacktrace'):
                cfg=copy.deepcopy(main);cfg.setdefault(section,{})[key]={'type':'bool','cpp':'true'}
                with self.assertRaises(T.Unsupported):P.guard_contract(cfg)
        for key in ('callback_connect','source_dead_diagnostics','param_pos'):
            cfg=copy.deepcopy(main);cfg.pop(key)
            with self.assertRaises(T.Unsupported):P.guard_contract(cfg)
    def test_unrelated_change_not_an_all_Main_snapshot(self):
        cfg=self.cfg();cfg['unrelated_note']='allowed metadata'
        cfg.setdefault('calls',{})['foreign::unrelated']={'args':[],'result':'i64','cpp':'I64{0}'}
        P.guard_contract(cfg)

class PestilenceExistingProgramTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=globals().get('_PROGRAM')
        if cls.program is None:raise RuntimeError('Inject existing _PROGRAM;no loader/factory at authoring time')
        cls.main=json.loads(Path(P.__file__).with_name('host_contract.json').read_bytes())
        cls.fragment=globals().get('_FRAGMENT')or P.make_fragment(cls.program,cls.main)
        cls.cfg=copy.deepcopy(cls.main);cls.cfg[P.POLICY]=cls.fragment[P.POLICY]
        cls.selected=P.nodes(cls.program)
    def lowerer(self,owner,method):
        record={'provided':['i64','event'],'payload':['i64','event'],'error':None}
        return SimpleNamespace(program=self.program,contract=copy.deepcopy(self.cfg),owner=owner,leaf=P.OWNER,
          current_method=method,fields=self.program.fields(P.OWNER),locals={'color':'i64','_r':'item_array'}if owner==P.OWNER else{'_amount':'i64','event':'event'},
          session=SimpleNamespace(callbacks={(P.OWNER,P.PARENT,'onOpponentHeal',('i64','event')):record}))
    def test_roundtrip_five_roots_and_every_retained_root_unchanged(self):
        cfg=json.loads(json.dumps(self.cfg));P.validate(self.program,cfg)
        self.assertEqual(P.make_policy(self.program,cfg),cfg[P.POLICY])
        for token,(fn,roots)in self.selected.items():
            l=self.lowerer(*token)
            before=P.digest(fn)
            for i,node in enumerate(fn.body):
                self.assertEqual(P.skip_statement(l,node,'$.body['+str(i)+']'),any(node is r for r in roots))
            self.assertEqual(P.digest(fn),before)
        self.assertEqual(len(self.selected[P.OWNER,'getAffectedItems'][0].body),3)
        self.assertEqual(len(self.selected[P.PARENT,'onOpponentHeal'][0].body),10)
    def test_missing_off_clone_path_shadow_and_callback_required(self):
        for token,(fn,roots)in self.selected.items():
            root=roots[0];path=P.PATHS[token][0]
            for mode in ('missing','off','clone','path','ctx','callback'):
                if mode=='callback'and token[0]!=P.PARENT:continue
                l=self.lowerer(*token);node=root;at=path
                if mode=='missing':l.contract.pop(P.POLICY)
                elif mode=='off':l.contract[P.POLICY]['enabled']=False
                elif mode=='clone':node=copy.deepcopy(root)
                elif mode=='path':at='$.body[999]'
                elif mode=='ctx':l.locals['ctx']='context'
                else:l.session.callbacks={}
                with self.subTest(token=token,mode=mode),self.assertRaises(T.Unsupported):P.skip_statement(l,node,at)
            l=self.lowerer(*token);l.leaf=P.PARENT
            self.assertFalse(P.skip_statement(l,root,path)) # sibling/base never pruned
    def test_source_AST_MRO_and_initializer_observer_drift(self):
        p=copy.copy(self.program);p.sources=dict(p.sources);p.sources[P.OWNER]+='\n# drift\n'
        with self.assertRaises(T.Unsupported):P.nodes(p)
        p=copy.copy(self.program);p.classes=dict(p.classes);p.classes[P.OWNER]=copy.deepcopy(p.classes[P.OWNER]);p.classes[P.OWNER].base=P.POTION
        with self.assertRaises(T.Unsupported):P.nodes(p)
        p=copy.copy(self.program);p.classes=dict(p.classes);p.classes[P.PARENT]=copy.deepcopy(p.classes[P.PARENT])
        next(fn for fn in p.classes[P.PARENT].decl.funcs if fn.name=='onOpponentHeal').body.pop(1)
        with self.assertRaises(T.Unsupported):P.nodes(p)

    def test_actual_source_tree_and_global_namesakes_are_separately_sealed(self):
        P.nodes(self.program)
        for name,owner in (('StrongPestilenceFlask',P.OWNER),('PestilenceFlask',P.PARENT)):
            self.assertEqual(self.program.by_name[name],'gd_core/'+name+'.gd')
            self.assertEqual(self.program.by_tree['gd_core_items'][name],owner)
            p=copy.copy(self.program);p.by_name=dict(p.by_name);p.by_name[name]=owner
            with self.assertRaises(T.Unsupported):P.nodes(p)
            p=copy.copy(self.program);p.by_tree={k:dict(v)for k,v in p.by_tree.items()}
            p.by_tree['gd_core_items'][name]='gd_core/'+name+'.gd'
            with self.assertRaises(T.Unsupported):P.nodes(p)

if __name__=='__main__':unittest.main()
