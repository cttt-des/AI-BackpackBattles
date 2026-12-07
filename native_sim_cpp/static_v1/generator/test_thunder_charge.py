"""Exact consumer tests;one Program injected/cached,no target or Native."""
import copy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import thunder_charge_policy as P

class ThunderChargeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=globals().get('_PROGRAM')or F.load_program()
        cls.main=json.loads((Path(__file__).parent/'host_contract.json').read_bytes())
        cls.fragment=globals().get('_FRAGMENT')or P.make_fragment(cls.program,cls.main)

    def cfg(self):
        c=copy.deepcopy(self.main);c['entry_points'].update(copy.deepcopy(P.ALIASES))
        c[P.POLICY]=copy.deepcopy(self.fragment[P.POLICY]);return c

    def lowerer(self,method='zapItem'):
        calls=[]
        return SimpleNamespace(owner=P.OWNER,leaf=P.OWNER,current_method=method,locals={'item':'item'},
          program=self.program,contract=self.cfg(),session=SimpleNamespace(require_host_dependencies=lambda *a:calls.append(a)),
          require_phase=lambda *a:None)

    def test_roundtrip_real_callbacks_catalog_and_old_charge_domain(self):
        c=json.loads(json.dumps(self.cfg()));P.validate(self.program,c)
        proof=c[P.POLICY]
        self.assertEqual(len(proof['callbacks']),16)
        self.assertTrue(all(r['formal_reads']==0 for r in proof['callbacks'].values()))
        self.assertEqual(len(proof['registry_flags']),519)
        for key,row in P.OLD_CALLS.items():self.assertEqual(c['calls'][key],row)
        for key,row in P.OLD_ENTRIES.items():self.assertEqual(c['entry_points'][key],row)
        self.assertEqual(c['entry_points']['onChargeReceived_item']['args'],['item'])
        self.assertEqual(proof,P.make_policy(self.program,c))

    def test_full_sources_and_callback_formal_read_reject(self):
        for owner in (P.OWNER,P.ITEM,P.RNG,P.PREFIX+'TeslaCoil.gd'):
            p=copy.copy(self.program);p.sources=dict(p.sources);p.sources[owner]+='\n#different\n'
            with self.subTest(owner=owner),self.assertRaises(T.Unsupported):P.make_policy(p,self.cfg())
        p=copy.copy(self.program);p.classes=dict(p.classes);owner=P.PREFIX+'Coil.gd'
        info=copy.deepcopy(p.classes[owner]);fn=next(f for f in info.decl.funcs if f.name=='onChargeReceived')
        # Change actual AST only:read/forward the previously ignored argument.
        fn.body.append(p.parser.ExprStmt(p.parser.IdentExpr('_charge')));p.classes[owner]=info
        with self.assertRaises(T.Unsupported):P.make_policy(p,self.cfg())

    def test_entry_remap_host_aliases_and_ready_flags_cannot_remake(self):
        for mode in ('alias_method','alias_type','extra_entry','zap_entry','prepare_remap','callback_host','center_host','generic_flag','counter','rng','ctx'):
            c=self.cfg()
            if mode=='alias_method':c['entry_points']['onChargeReceived_item']['method']='onChargeLeft'
            elif mode=='alias_type':c['entry_points']['onChargeReceived_item']['args']=['charge']
            elif mode=='extra_entry':c['entry_points']['foreign']={'method':'onChargeReceived','args':['item'],'result':'void'}
            elif mode=='zap_entry':c['entry_points']['zapItem']={'args':['item'],'result':'void'}
            elif mode=='prepare_remap':c['entry_points']['onPrepare']['method']='onBuffEnded'
            elif mode=='callback_host':c['calls'][P.PREFIX+'Coil.gd::onChargeReceived']={'args':['item'],'result':'void','cpp':'h.fake()'}
            elif mode=='center_host':c['literal_methods']['item::fake']={'owner':P.ITEM,'method':'getGlobalCenter','args':[],'result':'i64','cpp':'0'}
            elif mode=='generic_flag':c['attributes']['item::hasOnChargeReceivedEffect']={'type':'bool','cpp':'false'}
            elif mode=='counter':c['fields'][P.CORE+'::numCharges']['cpp']='h.fake_count()'
            elif mode=='rng':c['attributes']['context::rng']['cpp']='h.fake_rng()'
            else:c['fields'][P.CORE+'::ctx']['cpp']='h.fake_context()'
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.make_policy(self.program,c)

    def test_source_own_fields_and_new_observer_reject(self):
        for v in self.program.classes[P.OWNER].decl.vars:
            c=self.cfg();c['fields'][P.OWNER+'::'+v.name]={'type':'f64','cpp':'h.fake()'}
            with self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
        p=copy.copy(self.program);p.classes=dict(p.classes);owner=P.PREFIX+'Coil.gd';info=copy.deepcopy(p.classes[owner])
        fn=copy.deepcopy(info.decl.funcs[-1]);fn.name='foreignFlag';fn.body=[p.parser.ExprStmt(p.parser.AttrExpr(p.parser.IdentExpr('item'),'hasOnChargeReceivedEffect'))]
        info.decl.funcs.append(fn);p.classes[owner]=info
        with self.assertRaises(T.Unsupported):P.make_policy(p,self.cfg())

    def test_actual_item_calls_and_rng_evaluation_order(self):
        nodes=P.shape(self.program)[0]
        for method,name in [('onDealtDamage','chargeLeft'),('onBuffEnded','chargeLeft'),('zapItem','chargeReceived')]:
            node=nodes[method+'::'+name];l=self.lowerer(method)
            values=iter([T.Value('item','local',data='item'),T.Value('item','self')]);l.expr=lambda *a:next(values)
            v=P.lower(l,node,'call');self.assertEqual(T.evaluation_indices(v),[1,0])
            self.assertEqual(v.children[1].op,'self');self.assertEqual(v.data['binding']['args'],['item'])
        l=self.lowerer();values=iter([T.Value('core_rng','local',data='rng'),T.Value('f64','literal',data=4.0),T.Value('f64','literal',data=4.02)]);l.expr=lambda *a:next(values)
        v=P.lower(l,nodes['rng'],'rng');self.assertEqual(v.type,'void');self.assertEqual(T.evaluation_indices(v),[1,2,0])
        self.assertIn('rule_thunder_zap_rng',v.data['binding']['cpp'])

    def test_postcallback_flag_and_only_dead_pure_local(self):
        nodes=P.shape(self.program)[0];l=self.lowerer();l.expr=lambda *a:T.Value('item','local',data='item')
        v=P.lower(l,nodes['flag'],'flag');self.assertEqual(v.type,'bool')
        self.assertTrue(P.skip_statement(l,nodes['dead'],'dead'))
        with self.assertRaises(T.Unsupported):P.skip_statement(l,copy.deepcopy(nodes['dead']),'clone')
        foreign=self.lowerer();foreign.owner=foreign.leaf=P.ITEM
        self.assertFalse(P.skip_statement(foreign,nodes['dead'],'foreign'))
        # The original statement ordering itself is part of whole Source hash.
        fn=self.program.method(P.OWNER,'zapItem')[1]
        self.assertIs(fn.body[0].expr,nodes['zapItem::chargeReceived'])

    def test_missing_off_foreign_super_and_old_motion_identity(self):
        node=P.shape(self.program)[0]['zapItem::chargeReceived']
        for mode in ('missing','off','foreign','clone','shadow','method'):
            l=self.lowerer();n=node;l.expr=lambda *a:(_ for _ in ()).throw(AssertionError('unexpected evaluation'))
            if mode=='missing':l.contract.pop(P.POLICY)
            elif mode=='off':l.contract[P.POLICY]['enabled']=False
            elif mode=='foreign':l.owner=l.leaf=P.ITEM
            elif mode=='clone':n=copy.deepcopy(node)
            elif mode=='shadow':l.locals['ctx']='context'
            else:l.current_method='onPrepare'
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.lower(l,n,'guard')
        fn=self.program.method(P.CORE,'_chargeEnterCell')[1]
        old=next(n for n,_,_ in F.walk(fn.body)if type(n).__name__=='CallExpr'and type(n.callee).__name__=='AttrExpr'and n.callee.attr=='chargeReceived')
        l=self.lowerer();l.owner=l.leaf=P.CORE;l.current_method='_chargeEnterCell'
        self.assertIsNone(P.lower(l,old,'old'))
        with self.assertRaises(T.Unsupported):P.lower(l,copy.deepcopy(old),'fake_old')

    def test_private_atoms_keep_one_actual_float_result(self):
        text=(Path(__file__).parent/'thunder_charge_atoms.inc').read_text(encoding='utf8')
        self.assertEqual(text.count('rule_core_rng_randf_range(rng,low,high)'),1)
        self.assertIn('const volatile F64 draw=',text)
        self.assertNotIn('ChargeRef',text);self.assertNotIn('_mm_setcsr',text)
        self.assertNotIn('fight_ended',text);self.assertNotIn('clamp(',text)

    def test_aliases_keep_original_bodies_and_existing_tesla_blocker(self):
        import compile_rules as C
        compiler=C.Compiler(self.program,self.cfg(),automatic_scalar_state=True)
        for method,names in [('onChargeReceived',P.RECEIVED),('onChargeLeft',P.LEFT)]:
            for name in names:
                owner=P.PREFIX+name+'.gd'
                compiler.entry(owner,'_readyInit')
                if name=='TeslaCoil':
                    errors=[]
                    for entry in (method,method+'_item'):
                        with self.assertRaises(T.Unsupported)as caught:compiler.entry(owner,entry)
                        errors.append((caught.exception.path,caught.exception.reason))
                    self.assertEqual(errors[0],errors[1])
                    self.assertEqual(errors[0][1],'identity equality requires an explicit matching domain contract')
                    continue
                old=compiler.entry(owner,method)
                new=compiler.entry(owner,method+'_item')
                self.assertEqual((new['owner'],new['name']),(owner,method))
                self.assertEqual([p['type']for p in new['params']],['item'])
                self.assertEqual([p['type']for p in old['params']],['charge'])
                # Only the unobserved formal's prologue transport changes;
                # all original statements and their calls stay identical.
                self.assertEqual(P.digest(new['body'][1:]),P.digest(old['body'][1:]))
                self.assertNotIn('_charge',new['param_reads'])
        for alias in P.ALIASES:self.assertIsNone(compiler.entry(P.OWNER,alias))

    def test_exact_inventory_alias_order_and_component_fp_boundary(self):
        P.validate(self.program,self.cfg())
        c=self.cfg();row=c['entry_points'].pop('onChargeReceived');c['entry_points']['onChargeReceived']=row
        with self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
        for mode in ('field_shadow','core_observer','ready_writer'):
            p=copy.copy(self.program);p.classes=dict(p.classes)
            owner=P.PREFIX+'Coil.gd'if mode=='field_shadow'else P.CORE
            info=copy.deepcopy(p.classes[owner]);p.classes[owner]=info
            if mode=='field_shadow':
                info.decl.vars.append(copy.deepcopy(next(v for v in p.classes[P.CORE].decl.vars if v.name=='hasOnChargeReceivedEffect')))
            elif mode=='core_observer':
                fn=copy.deepcopy(p.method(P.CORE,'reactsToCharges')[1]);fn.name='newObserver';info.decl.funcs.append(fn)
            else:
                fn=next(f for f in info.decl.funcs if f.name=='_readyInit')
                write=next(n for n,_,_ in F.walk(fn.body)if type(n).__name__=='AssignStmt'and F.symbol_path(n.target)=='hasOnChargeReceivedEffect')
                write.val=p.parser.LitExpr('bool',False)
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.make_policy(p,self.cfg())
        for section in ('entry_points','static_calls','literal_signal_emits'):
            c=self.cfg();c.setdefault(section,{})['foreign']={'owner':P.ITEM,'method':'getGlobalCenter','args':[],'result':'i64','cpp':'0'}
            with self.subTest(section=section),self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
        cpp=(Path(__file__).parent.parent/'tests/thunder_charge_tests.cpp').read_text(encoding='utf8')
        self.assertIn('versions/1.1.10/gd_rt.hpp',cpp)
        self.assertIn('return rng.randf_range(low,high)',cpp)
        self.assertIn('__attribute__((noinline,noipa))',cpp)
        self.assertIn('candidate_range(h,a,b)',cpp)
        self.assertIn('#include "../generator/context_atoms.inc"',cpp)
        self.assertIn('#include "../generator/thunder_charge_atoms.inc"',cpp)
        self.assertNotIn('volatile F32',cpp)

if __name__=='__main__':unittest.main()
