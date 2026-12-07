"""312 field/IR/authorization checks, not a target/whole-battle proof."""
import copy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import state_layout as S
import perpetuum_policy as P

class PerpetuumTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=globals().get('_PROGRAM')or F.load_program()
        cls.main=json.loads((Path(__file__).parent/'host_contract.json').read_bytes())
        cls.fragment=globals().get('_FRAGMENT')or json.loads((Path(__file__).parent/'perpetuum_contract.json').read_bytes())

    def config(self):
        cfg=copy.deepcopy(self.main)
        for section in ('typed_dicts','numeric_evolution'):
            cfg[section]['fields'].update(copy.deepcopy(self.fragment[section]['fields']))
        cfg[P.POLICY]=copy.deepcopy(self.fragment[P.POLICY])
        return cfg

    def lowerer(self):
        return SimpleNamespace(owner=P.ITEM,leaf=P.ITEM,current_method='canAffect',native_truth_entry=True,
            locals={'item':'item'},program=self.program,contract=self.config(),
            session=SimpleNamespace(host_calls=set()),require_phase=lambda *a:None,
            expr=lambda node,path:T.Value('item','local',data='item'))

    def test_roundtrip_existing_families_and_ctor_tags(self):
        cfg=self.config();P.validate(self.program,cfg)
        self.assertEqual(P.make_policy(self.program,cfg),cfg[P.POLICY])
        self.assertEqual(set(self.fragment['typed_dicts']['fields']),{P.DICT})
        self.assertEqual(set(self.fragment['numeric_evolution']['fields']),{P.NUMBER})
        self.assertNotIn('calls',self.fragment)
        candidates=T.field_candidates(self.program,contract=cfg,owner_scope=self.program.lineage(P.ITEM))
        plan=S.plan_layout(self.program,{312:P.ITEM},[P.DICT,P.NUMBER],candidates=candidates,contract=cfg)
        self.assertEqual(plan.fields[P.DICT].type,'float_dict')
        self.assertEqual(plan.fields[P.DICT].initial_value.op,'dict_empty')
        value=plan.fields[P.NUMBER].initial_value
        self.assertEqual((plan.fields[P.NUMBER].type,plan.fields[P.NUMBER].initial_kind),('int_float','Float'))
        self.assertEqual((value.op,value.children[0].type,value.children[0].data),('number_wrap','f64',0.0))
        self.assertTrue(plan.unresolved()) # representation, not reachable-body proof.
        self.assertEqual(plan.initialization_cpp(P.ITEM).count('rule_float_dict_empty'),1)

    def test_actual_truth_positive_and_scope_guards(self):
        node=P.nodes(self.program);l=self.lowerer();result=P.lower(l,node,'actual')
        self.assertEqual((result.type,result.data['key']),('bool','projection::perpetuum_engineer_truth'))
        self.assertEqual(result.children[0].data,'item')
        for which in ('clone','foreign','otherleaf','wrongmethod','raw','shadow','wrongtype','off','missing'):
            l=self.lowerer();candidate=node
            if which=='clone':candidate=copy.deepcopy(node)
            elif which=='foreign':l.owner='gd_core_items/Exclusive/SpellScrollNature.gd'
            elif which=='otherleaf':l.leaf=P.CORE
            elif which=='wrongmethod':l.current_method='onPrepare'
            elif which=='raw':l.native_truth_entry=False
            elif which=='shadow':l.locals['usedStacks']='float_dict'
            elif which=='wrongtype':l.locals['item']='i64'
            elif which=='off':l.contract[P.POLICY]['enabled']=False
            else:l.contract.pop(P.POLICY)
            with self.subTest(which=which),self.assertRaises(T.Unsupported):P.lower(l,candidate,'guard')

    def test_foreign_bare_self_super_nonnull_reject_old_forms_unaffected(self):
        actual=P.nodes(self.program)
        bare=copy.deepcopy(actual);bare.callee=copy.deepcopy(actual.callee.recv);bare.callee.name=P.METHOD
        selfcall=copy.deepcopy(actual);selfcall.callee.recv.name='self'
        supercall=copy.deepcopy(self.program.method(P.ITEM,'_readyInit')[1].body[0].expr)
        supercall.method=P.METHOD;supercall.args=copy.deepcopy(actual.args)
        for node in (actual,bare,selfcall,supercall):
            for state in ('current','off','missing'):
                l=self.lowerer();l.owner=l.leaf=P.CORE
                if state=='off':l.contract[P.POLICY]['enabled']=False
                elif state=='missing':l.contract.pop(P.POLICY)
                with self.subTest(shape=type(node).__name__,state=state),self.assertRaises(T.Unsupported):P.lower(l,node,'foreign')
        default=copy.deepcopy(actual);default.args=[];l=self.lowerer();l.owner=P.CORE
        self.assertIsNone(P.lower(l,default,'old_default'))
        oldnull=copy.deepcopy(actual);oldnull.args=[copy.deepcopy(self.program.method(P.CORE,'isClassItem')[1].params[0].default)]
        self.assertIsNone(P.lower(l,oldnull,'old_null'))

    def test_source_ast_byname_and_producer_drift_failclosed(self):
        for which in ('source','newwriter','ast','byname','bytree','fanout','parent','descriptor','attribute_source','manifest',
                      'typed_dicts','numeric_evolution','typed_arrays','event_used_param','callback_connect',
                      'producer_null_event','producer_direct_call'):
            p=copy.copy(self.program);cfg=self.config()
            if which in ('source','newwriter'):
                p.sources=dict(p.sources);p.sources[P.ITEM]+='\n# changed\n' if which=='source'else'\nfunc other():\n\tusedStacks[108]=0.0\n'
            elif which=='ast':
                p.classes=dict(p.classes);p.classes[P.ITEM]=copy.copy(p.classes[P.ITEM]);p.classes[P.ITEM].decl=copy.deepcopy(p.classes[P.ITEM].decl)
                p.classes[P.ITEM].decl.funcs[0].body=[]
            elif which=='byname':p.by_name=dict(p.by_name);p.by_name['CoreConst']=P.ITEM
            elif which=='bytree':p.by_tree=copy.deepcopy(p.by_tree);p.by_tree['gd_core']['CoreConst']=P.ITEM
            elif which=='fanout':cfg['literal_callback_fanouts'][P.CORE+'::connectToCharacterBuffs']['ordered_signals']=[]
            elif which=='parent':cfg['calls'][P.CORE+'::giveStacks'][0]['cpp']='h.drop_parent()'
            elif which=='descriptor':cfg['attributes']['descriptor::classes']['cpp']='I64{64}'
            elif which=='attribute_source':cfg['attribute_source_bindings']['descriptor::classes']['method_ast_sha256']='0'*64
            elif which in ('typed_dicts','numeric_evolution','typed_arrays'):cfg[which]['enabled']=False
            elif which=='event_used_param':cfg[which]['cpp']='false'
            elif which=='callback_connect':cfg[which]['cpp']='h.skip_connection()'
            elif which in ('producer_null_event','producer_direct_call'):
                buff='gd_core/CoreBuff.gd';p.classes=dict(p.classes);p.classes[buff]=copy.copy(p.classes[buff])
                p.classes[buff].decl=copy.deepcopy(p.classes[buff].decl)
                fn=next(f for f in p.classes[buff].decl.funcs if f.name=='changeCurrentLogShowLabel')
                if which=='producer_null_event':
                    emit=next(n for n,_,_ in F.walk(fn.body)if type(n).__name__=='CallExpr'and F.symbol_path(n.callee)=='ctx.bus.emitEvent')
                    emit.args[2]=copy.deepcopy(self.program.method(P.CORE,'isClassItem')[1].params[0].default)
                else:
                    stmt=copy.deepcopy(self.program.method(P.ITEM,'onCombatStart')[1].body[1])
                    stmt.expr.callee.name='onBuffChanged';fn.body.append(stmt)
            else:cfg['numeric_evolution']['fields'][P.NUMBER]['writers']={}
            with self.subTest(which=which),self.assertRaises(T.Unsupported):P.make_policy(p,cfg)

    def test_all_own_fields_and_five_host_alias_tables_reject_remake(self):
        for field in self.program.classes[P.ITEM].decl.vars:
            cfg=self.config();cfg['fields'][P.ITEM+'::'+field.name]={'type':'f64','cpp':'0.0'}
            with self.subTest(field=field.name),self.assertRaises(T.Unsupported):P.make_policy(self.program,cfg)
        methods=[fn.name for fn in self.program.classes[P.ITEM].decl.funcs]
        for section in ('calls','entries','literal_methods','entry_points','helper_signatures'):
            for method in methods:
                for shape in ('qualified','source_method','owner_method','item_cpp','bare_cpp'):
                    cfg=self.config();key=P.ITEM+'::'+method if shape=='qualified'else'item::alias_'+method
                    if shape=='item_cpp':key='item::'+method
                    if shape=='bare_cpp':key=method
                    row={'args':[],'result':'void','cpp':'h.skip_source()'}
                    if shape=='source_method':row['source_method']=P.ITEM+'::'+method
                    if shape=='owner_method':row.update(owner=P.ITEM,method=method)
                    cfg.setdefault(section,{})[key]=row
                    with self.subTest(section=section,method=method,shape=shape),self.assertRaises(T.Unsupported):P.make_policy(self.program,cfg)
        cfg=self.config();cfg['entry_points']['onPrepare']={'args':[],'result':'void'}
        P.make_policy(self.program,cfg) # ordinary unqualified table signature is not an implementation.

    def test_actual_entry_method_remap_rejects_before_remake(self):
        for name in ('onPrepare','onCombatStart','prepare','combatStart','trigger','onItemAdded','onItemRemoved'):
            cfg=self.config()
            cfg['entry_points'][name]=dict(cfg['entry_points'][name],method='doCooldownEffect')
            with self.subTest(entry=name),self.assertRaises(T.Unsupported):P.make_policy(self.program,cfg)

    def test_real_numeric_writer_and_cooldown_transport_only(self):
        # Isolated normal Lowerer transport, not production Host injection or
        # target closure: callbacks/connections/ready still await Root target.
        cfg=self.config();P.validate(self.program,cfg)
        probe=P.component_cpp(self.program,cfg);cpp=probe['cpp']
        self.assertIn('Value::from_float(numeric_value::add(',cpp)
        self.assertNotIn('numeric_value::as_float',cpp)
        cpp=probe['pieces']['doCooldownEffect']
        self.assertLess(cpp.index('rule_dict_keys'),cpp.index('rule_dict_lookup'))
        self.assertLess(cpp.index('numeric::sub('),cpp.index('rule_dict_set'))
        self.assertLess(cpp.index('rule_dict_set'),cpp.index('rule_give_stacks'))
        self.assertLess(cpp.index('rule_give_stacks'),cpp.index('rule_give_stamina'))
        self.assertLess(cpp.index('rule_give_stamina'),cpp.index('Value::from_int'))
        self.assertLess(cpp.index('Value::from_int'),cpp.index('rule_activate'))
        self.assertIn('numeric_value::mul(',cpp)
        self.assertNotIn('rule_float_dict_empty',cpp)
        self.assertEqual(F.sha(probe['cpp'].encode()),self.fragment['component_source_probe']['source_sha256'])
        component=(Path(__file__).parents[1]/'tests/perpetuum_tests.cpp').read_text(encoding='utf-8')
        self.assertIn(probe['cpp'],component)
        callbacks=probe['pieces']['onBuffChanged']
        self.assertLess(callbacks.index('numeric::lt'),callbacks.index('rule_event_used_param'))
        self.assertLess(callbacks.index('rule_event_used_param'),callbacks.index('rule_event_type'))
        inventory=cfg[P.POLICY]['producer_inventory']
        self.assertEqual(len(inventory['all_Source_emits']),53)
        self.assertEqual(inventory['direct_callback_calls'],[])

if __name__=='__main__':unittest.main()
