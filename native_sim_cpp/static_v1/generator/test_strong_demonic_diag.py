"""Inject existing _PROGRAM/_FRAGMENT;never construct a Program or run Native.

Root-statement walker fixture checks hook/path protocol ONLY. It is not a
replacement Compiler or proof that the ordinary business tail is closed.
"""
import copy,json,sys,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import strong_demonic_diag_policy as P

class StrongDemonicDiagnosticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=globals().get('_PROGRAM')
        if cls.program is None:raise RuntimeError('Inject Root existing Program;no F.load allowed')
        cls.main=json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        cls.fragment=globals().get('_FRAGMENT')or P.make_fragment(cls.program,cls.main)

    def cfg(self):
        cfg=dict(self.main);cfg[P.POLICY]=copy.deepcopy(self.fragment[P.POLICY]);return cfg

    def lowerer(self):
        record={'provided':['i64','event'],'payload':['i64','event'],'error':None}
        return SimpleNamespace(program=self.program,contract=self.cfg(),owner=P.OWNER,leaf=P.OWNER,
          current_method=P.METHOD,locals={'event':'event'},fields=self.program.fields(P.OWNER),
          session=SimpleNamespace(callbacks={(P.OWNER,P.OWNER,'onPlayerDamaged',('i64','event')):record}))

    def changed_row(self,section,key,row):
        cfg=self.cfg();cfg[section]=dict(cfg.get(section,{}));cfg[section][key]=row;return cfg

    def test_real_JSON_roundtrip_four_roots_and_original_tail(self):
        cfg=json.loads(json.dumps(self.cfg()));P.validate(self.program,cfg)
        self.assertEqual(P.make_policy(self.program,cfg),cfg[P.POLICY])
        fn,prefix=P.nodes(self.program);self.assertEqual(len(prefix),4)
        self.assertEqual([type(s).__name__ for s in prefix],['VarStmt','VarStmt','ForStmt','ExprStmt'])
        l=self.lowerer()
        for index,stmt in enumerate(fn.body):
            self.assertEqual(P.skip_statement(l,stmt,'$.body['+str(index)+']'),index<4)
        self.assertEqual({x[2]for x in l.session.pruned_strong_demonic_diagnostics},set(P.PATHS))
        self.assertEqual(P.digest(fn.body[4:]),cfg[P.POLICY]['tail_ast_sha256'])
        for section in ('calls','fields','attributes','views','entry_points','typed_arrays','typed_dicts'):
            self.assertNotIn(section,self.fragment)
        self.assertFalse(self.fragment['native_passed'])

    def test_real_statement_walker_keeps_tail_object_and_original_indices(self):
        fn,_=P.nodes(self.program);fixture=self.lowerer()
        class Walker(T.Lowerer):
            def skip_source_dead_statement(self,stmt,path):return P.skip_statement(self,stmt,path)
            def project_source_statement(self,stmt,path):
                # Exterior observer of root transport only;no business body is
                # substituted into production or claimed compiled by this test.
                self.seen.append((stmt,path));return []
        l=Walker(self.program,P.OWNER,fixture.contract)
        l.leaf=P.OWNER;l.current_method=P.METHOD;l.locals=fixture.locals;l.session=fixture.session;l.seen=[]
        self.assertEqual(l.statements(fn.body,'$.body'),[])
        self.assertEqual(l.seen,[(fn.body[i],'$.body['+str(i)+']')for i in range(4,9)])
        self.assertIs(fn.body,self.program.method(P.OWNER,P.METHOD)[1].body)

    def test_global_authenticated_session_initializes_its_own_node_cache(self):
        fn,prefix=P.nodes(self.program);l=self.lowerer()
        l.session._strong_demonic_diag_authenticated=True
        self.assertFalse(hasattr(l.session,'_strong_demonic_diag_nodes'))
        for i,stmt in enumerate(prefix):self.assertTrue(P.skip_statement(l,stmt,P.PATHS[i]))
        self.assertEqual(l.session._strong_demonic_diag_nodes,prefix)
        self.assertFalse(P.skip_statement(l,fn.body[4],'$.body[4]'))

    def test_scope_off_missing_clone_foreign_shadow_callback_and_context(self):
        _,prefix=P.nodes(self.program)
        for mode in ('off','missing','clone','foreign','leaf','path','shadow','event','context','callback'):
            l=self.lowerer();node=prefix[0];path=P.PATHS[0]
            if mode=='off':l.contract[P.POLICY]['enabled']=False
            elif mode=='missing':l.contract.pop(P.POLICY)
            elif mode=='clone':node=copy.deepcopy(node)
            elif mode=='foreign':l.owner=P.POTION
            elif mode=='leaf':l.leaf=P.ITEM
            elif mode=='path':path='$.body[99]'
            elif mode=='shadow':l.locals['ctx']='context'
            elif mode=='event':l.locals['event']='i64'
            elif mode=='context':l.fields=dict(l.fields);l.fields['ctx']=(P.OWNER,l.fields['ctx'][1])
            else:l.session.callbacks={}
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.skip_statement(l,node,path)
        l=self.lowerer();l.owner=P.CORE
        self.assertFalse(P.skip_statement(l,copy.deepcopy(prefix[0]),'$.parent_ordinary'))
        l=self.lowerer();l.current_method='_readyInit'
        self.assertFalse(P.skip_statement(l,prefix[0],'$.unrelated_method'))

    def test_all_owned_parent_aliases_and_plain_entry_remaps_rejected(self):
        # Contract-only negatives run guard FIRST;do not repeatedly parse the
        # Program or regenerate the already-verified primitive proof inventory.
        for target in P._STATIC['protected']:
            for section in P.TABLES:
                row={'args':[],'result':'void','cpp':'h.skip()'}
                with self.subTest(target=target,section=section),self.assertRaises(T.Unsupported):
                    P.guard_contract(self.changed_row(section,target,row))
        for section in P.TABLES:
            for owner,method in ((P.OWNER,P.METHOD),(P.POTION,'activate'),(P.ITEM,'_readyInit'),(P.CORE,'_readyInit')):
                for form in ('source_method','owner_method','bare','item'):
                    key='foreign';row={'args':[],'result':'void','cpp':'h.skip()'}
                    if form=='source_method':row['source_method']=owner+'::'+method
                    elif form=='owner_method':row.update(owner=owner,method=method)
                    elif form=='bare':key=method
                    else:key='item::'+method
                    with self.subTest(section=section,form=form,owner=owner),self.assertRaises(T.Unsupported):
                        P.guard_contract(self.changed_row(section,key,row))
        for method in P._STATIC['protected_names']:
            with self.subTest(entry=method),self.assertRaises(T.Unsupported):
                P.guard_contract(self.changed_row('entry_points','foreign_entry',{'method':method,'args':[],'result':'void'}))
        P.guard_contract(self.main) # legitimate parent ready/default entry/table preserved

    def test_state_producers_trace_flags_and_complete_proof_drift_rejected(self):
        for key in [P.OWNER+'::'+n for n in P._STATIC['own_fields']]+[P.POTION+'::isFull',P.RNG+'::oracle_trace']:
            with self.subTest(field=key),self.assertRaises(T.Unsupported):
                P.guard_contract(self.changed_row('fields',key,{'type':'bool','cpp':'false'}))
        for key in ('context::rng','core_rng::oracle_trace','core_rng::_stacktrace'):
            with self.subTest(attribute=key),self.assertRaises(T.Unsupported):
                P.guard_contract(self.changed_row('attributes',key,{'type':'bool','readonly':True,'cpp':'false'}))
        for part in ('callback_connect','timer_factories'):
            cfg=self.cfg();cfg[part]={}
            with self.subTest(producer=part),self.assertRaises(T.Unsupported):P.guard_contract(cfg)
        cfg=self.cfg();cfg['source_dead_diagnostics']=copy.deepcopy(cfg['source_dead_diagnostics'])
        cfg['source_dead_diagnostics']['enabled']=False
        with self.assertRaises(T.Unsupported):P.make_policy(self.program,cfg)
        for mode in ('source','AST','MRO','tree'):
            p=copy.copy(self.program)
            if mode=='source':p.sources=dict(p.sources);p.sources[P.OWNER]+='\n# drift\n'
            elif mode in ('AST','MRO'):
                p.classes=dict(p.classes);p.classes[P.OWNER]=copy.deepcopy(p.classes[P.OWNER])
                if mode=='MRO':p.classes[P.OWNER].base=P.ITEM
                else:next(f for f in p.classes[P.OWNER].decl.funcs if f.name==P.METHOD).body[4:]=[]
            else:p.by_tree=copy.deepcopy(p.by_tree);p.by_tree['gd_core_items']['CoreRng']=P.OWNER
            with self.subTest(program=mode),self.assertRaises(T.Unsupported):P.make_policy(p,self.cfg())

    def test_frozen_whole_files_function_region_and_Mr_gate_reuse(self):
        gate=P.frozen_gate();proof=self.fragment[P.POLICY]
        self.assertEqual(gate,proof['gate'])
        self.assertEqual(proof['reused_mr_trace_projection']['existing_proof'],self.main['source_dead_diagnostics'])
        self.assertEqual(proof['reused_mr_trace_projection']['complete_gate_function_sha256'],gate['gate_function']['sha256'])
        self.assertIn(P.CALLER,gate['frozen_cpp_files'])
        self.assertNotEqual(gate['function_sha256'],gate['frozen_cpp_files'][P.CALLER])
        original=P.cpp_function
        def changed(path,marker):
            text=original(path,marker)
            return text.replace('native_trace_diag_enabled(this->f_ctx)','false')if marker==P.CALLER_MARKER else text
        with patch.object(P,'cpp_function',changed),self.assertRaises(T.Unsupported):P.frozen_gate()
        fn,_=P.nodes(self.program)
        self.assertEqual(F.symbol_path(fn.body[4].expr.callee),'drink')
        self.assertEqual(F.symbol_path(fn.body[5].expr.callee),'triggerPotion')
        self.assertEqual(F.symbol_path(fn.body[8].expr.callee),'activate')

if __name__=='__main__':unittest.main()
