"""Exact Source omission proof only;no target/whole/Native battle claimed."""
import copy,json,sys,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import cold_connection_policy as P

class ColdConnectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=globals().get('_PROGRAM')or F.load_program()
        cls.main=json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        cls.proof=globals().get('_PROOF')or P.make_policy(cls.program,cls.main)

    def cfg(self):
        c=copy.deepcopy(self.main);c[P.POLICY]=copy.deepcopy(self.proof);return c

    def lowerer(self,owner,cfg=None):
        cfg=self.cfg()if cfg is None else cfg
        return SimpleNamespace(program=self.program,owner=owner,leaf=owner,current_method='_readyInit',
          locals={},fields=self.program.fields(owner),contract=cfg,
          session=SimpleNamespace(program=self.program,contract=cfg))

    def test_production_roundtrip_real_registration_not_noop(self):
        c=json.loads(json.dumps(self.cfg()));cache=P.validate(self.program,c)
        self.assertEqual(len(cache),5);self.assertEqual(len(c[P.POLICY]['Node_builtin_inventory']),10)
        self.assertTrue(c[P.POLICY]['real_registration_not_noop'])
        self.assertEqual(c[P.POLICY],P.make_policy(self.program,c))
        from source_identifier_projection import cpp_function
        body=cpp_function(P.FUNCTIONS[1][0],P.FUNCTIONS[1][1])
        self.assertIn('arena.make<GdConn>()',body);self.assertIn('tail->next = c',body)

    def test_only_original_five_statements_all_other_ready_preserved(self):
        cfg=self.cfg();session=SimpleNamespace(program=self.program,contract=cfg)
        for row in P.EXACT_ROWS:
            owner=row['source'];l=self.lowerer(owner,cfg);l.session=session
            fn=self.program.method(owner,'_readyInit')[1]
            for index,stmt in enumerate(fn.body):
                path='$.body['+str(index)+']'
                self.assertEqual(P.skip_statement(l,stmt,path),path==row['statement_path'])
        self.assertEqual(len(session.pruned_cold_connection_nodes),5)
        skill=next(r for r in P.EXACT_ROWS if r['kind']==484)
        fn=self.program.method(skill['source'],'_readyInit')[1]
        self.assertEqual(type(fn.body[2]).__name__,'IfStmt')

    def test_missing_off_no_skip_and_reserved_host_stubs_still_reject(self):
        row=P.EXACT_ROWS[0];stmt=self.program.method(row['source'],'_readyInit')[1].body[1]
        for mode in ('missing','off'):
            c=self.cfg()
            if mode=='missing':c.pop(P.POLICY)
            else:c[P.POLICY]['enabled']=False
            self.assertFalse(P.skip_statement(self.lowerer(row['source'],c),stmt,row['statement_path']))
            with self.assertRaises(T.Unsupported):P.validate(self.program,c)
            for key in ('builtin::connect',row['source']+'::_readyInit'):
                bad=copy.deepcopy(c);bad['calls'][key]={'args':[],'result':'void','cpp':'h.fake()'}
                with self.subTest(mode=mode,key=key),self.assertRaises(T.Unsupported):P.guard_contract(bad)

    def test_clone_scope_shadow_path_and_changed_arguments_reject(self):
        row=P.EXACT_ROWS[0];node=self.program.method(row['source'],'_readyInit')[1].body[1]
        for mode in ('clone','leaf','method','self','connect','path','literal','arity','effect'):
            l=self.lowerer(row['source']);stmt=node;path=row['statement_path']
            if mode=='clone':stmt=copy.deepcopy(node)
            elif mode=='leaf':l.leaf=P.ITEM
            elif mode=='method':l.current_method='onDropped'
            elif mode in ('self','connect'):l.locals[mode]='item'
            elif mode=='path':path='$.body[0]'
            else:
                stmt=copy.deepcopy(node)
                if mode=='literal':stmt.expr.args[0].val='combat_start'
                elif mode=='arity':stmt.expr.args.append(self.program.parser.LitExpr('bool',True))
                else:stmt.expr.args[1]=self.program.parser.CallExpr(self.program.parser.IdentExpr('draw'),[])
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.skip_statement(l,stmt,path)
        l=self.lowerer(row['source']);l.owner=l.leaf=P.CORE
        self.assertFalse(P.skip_statement(l,node,row['statement_path']))

    def test_source_bytes_class_ast_identity_and_registry_proof_reject(self):
        owner=P.EXACT_ROWS[0]['source']
        for mode in ('source','ast','tree','parser'):
            p=copy.copy(self.program)
            if mode=='source':p.sources=dict(p.sources);p.sources[owner]+='\n# changed\n'
            elif mode=='ast':
                p.classes=dict(p.classes);info=copy.deepcopy(p.classes[owner]);p.classes[owner]=info
                next(f for f in info.decl.funcs if f.name=='onDropped').body=[]
            elif mode=='tree':p.by_tree=copy.deepcopy(p.by_tree);p.by_tree['gd_core_items']['AmuletUnidentified']=P.ITEM
            else:p.identities=copy.deepcopy(p.identities);p.identities['parser_effective_sha256']='0'*64
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.make_policy(p,self.cfg())

    def test_new_builtin_observer_emitter_override_and_reflected_callback_reject(self):
        for method in ('is_connected','emit_signal','connect','call'):
            p=copy.copy(self.program);p.classes=dict(p.classes)
            owner='gd_core/CoreCombat.gd';info=copy.deepcopy(p.classes[owner]);p.classes[owner]=info
            fn=copy.deepcopy(info.decl.funcs[0]);fn.name='connect'if method=='connect'else'newObserver'
            literal='onDropped'if method=='call'else'dropped'
            fn.body=[p.parser.ExprStmt(p.parser.CallExpr(p.parser.IdentExpr(method),[p.parser.LitExpr('str',literal)]))]
            info.decl.funcs.append(fn)
            with self.subTest(method=method),self.assertRaises(T.Unsupported):P.make_policy(p,self.cfg())

    def test_host_aliases_cold_entries_signal_observers_and_fields_cannot_remake(self):
        owner=P.EXACT_ROWS[0]['source']
        for section in ('calls','literal_methods','literal_calls','helper_signatures','entries','static_calls','attributes','fields'):
            for target in (owner+'::_readyInit',owner+'::onDropped'):
                for spelling in ('source_method','owner_method'):
                    c=self.cfg();row={'args':[],'result':'void','cpp':'h.fake()'}
                    if spelling=='source_method':row['source_method']=target
                    else:row['owner'],row['method']=target.rsplit('::',1)
                    c.setdefault(section,{})['item::foreign']=row
                    with self.subTest(section=section,target=target,spelling=spelling),self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
        for method in ('onDropped','is_connected','getRecipeDescriptor','_readyInit'):
            c=self.cfg();c['entry_points']['foreign']={'method':method,'args':[],'result':'void'}
            with self.subTest(entry=method),self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
        c=self.cfg();c['literal_signal_emits']['core_bus::emitSignal']['additional_signals'].append('dropped')
        with self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
        c=self.cfg();c['fields'][P.EXACT_ROWS[2]['source']+'::itemValue']={'type':'i64','cpp':'0'}
        with self.assertRaises(T.Unsupported):P.make_policy(self.program,c)

    def test_core_bus_and_foreign_inner_connection_untouched(self):
        before=copy.deepcopy(self.main)
        P.guard_contract(self.main);P.make_policy(self.program,self.main)
        self.assertEqual(before,self.main)
        owner=P.ITEM+'::SignalConnection';fn=self.program.method(owner,'_init')[1]
        l=self.lowerer(P.EXACT_ROWS[0]['source']);l.owner=l.leaf=owner;l.current_method='_init'
        self.assertFalse(P.skip_statement(l,fn.body[4],'$.body[4]'))

    def test_frozen_registration_cannot_be_reauthorized(self):
        original=Path.read_bytes
        def read(path):
            data=original(path)
            return data+b'\n// drift\n'if path.name=='gd_rt.cpp'else data
        with mock.patch.object(Path,'read_bytes',read),self.assertRaises(T.Unsupported):P.make_policy(self.program,self.cfg())

    def test_auto_field_overlay_does_not_reauthorize_or_block_canonical_main(self):
        row=next(r for r in P.EXACT_ROWS if r['kind']==262);l=self.lowerer(row['source'])
        l.contract=copy.deepcopy(l.contract)
        l.contract['fields'][row['source']+'::itemValue']={'type':'i64','cpp':'h.generated_actual_scalar_slot()','storage':'rule'}
        # Authentication uses the immutable Compiler Main,not this Lowerer
        # emitter overlay produced after the earlier genuine Source assignment.
        node=self.program.method(row['source'],'_readyInit')[1].body[2]
        self.assertTrue(P.skip_statement(l,node,row['statement_path']))

if __name__=='__main__':unittest.main()
