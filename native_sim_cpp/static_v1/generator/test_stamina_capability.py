"""Pure narrow guards;reuse injected immutable Program and no target build."""
import copy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import stamina_capability_policy as P

class StaminaCapabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=globals().get('_PROGRAM')or F.load_program()
        cls.main=json.loads((Path(__file__).parent/'host_contract.json').read_bytes())
        cls.fragment=globals().get('_FRAGMENT')or json.loads((Path(__file__).parent/'stamina_capability_contract.json').read_bytes())

    def config(self):
        cfg=copy.deepcopy(self.main)
        for section in ('calls','source_bindings','entry_points'):
            cfg.setdefault(section,{}).update(copy.deepcopy(self.fragment[section]))
        cfg['source_bindings'].update(copy.deepcopy(self.fragment['dependency_source_bindings']))
        cfg['source_while_loops']['loops'].update(copy.deepcopy(self.fragment['source_while_loops']['loops']))
        cfg[P.POLICY]=copy.deepcopy(self.fragment[P.POLICY])
        return cfg

    def source_change(self,owner,old,new):
        program=copy.copy(self.program);program.sources=dict(self.program.sources)
        source=program.sources[owner];program.sources[owner]=source.replace(old,new)
        self.assertNotEqual(program.sources[owner],source)
        return program

    def lowerer(self,owner=P.SPELL,method='canAffect'):
        def no_expr(*args):raise AssertionError('guard evaluated caller expression')
        return SimpleNamespace(owner=owner,leaf=owner,current_method=method,native_truth_entry=True,
            locals={'item':'item'},program=self.program,contract=self.config(),session=SimpleNamespace(),expr=no_expr)

    def test_roundtrip_real_override_set_and_only_one_added_loop(self):
        cfg=self.config();P.validate(self.program,cfg)
        self.assertEqual(P.make_policy(self.program,cfg),cfg[P.POLICY])
        self.assertEqual(cfg[P.POLICY]['declarations'],{P.METHOD:sorted([P.CORE,P.HOGUS]),'getBaseStaminaCost':[P.CORE]})
        self.assertNotIn('item::canUseStamina',self.fragment['calls'])
        self.assertEqual(set(self.fragment['source_while_loops']['loops']),{P.LOOP})
        for k,row in self.main['source_while_loops']['loops'].items():
            self.assertEqual(cfg['source_while_loops']['loops'][k],row)

    def test_source_hogus_raw_cost_loop_and_new_writer_drift(self):
        changes=[(P.SPELL,'item.canUseStamina()','item.getStaminaCost() > 0'),
            (P.SPELL,'staminaNeeded - 0.0001','staminaNeeded'),
            (P.SPELL,'staminaAcc -= staminaNeeded','staminaAcc = 0.0'),
            (P.HOGUS,'func canUseStamina() -> bool:\n\treturn true','func canUseStamina() -> bool:\n\treturn false'),
            (P.CORE,'return descriptor.staminaCost','return descriptor.staminaCost * 2.0')]
        for owner,old,new in changes:
            with self.subTest(change=new),self.assertRaises(T.Unsupported):
                P.validate(self.source_change(owner,old,new),self.config())
        program=copy.copy(self.program);program.sources=dict(self.program.sources)
        program.sources[P.HOGUS]+='\nfunc foreignWriter():\n\tdescriptor.staminaCost = 9.0\n'
        with self.assertRaises(T.Unsupported):P.validate(program,self.config())

    def test_off_missing_raw_null_binding_dispatch_loop_and_parent_drift(self):
        for which in ('missing','off','generic_null','table','while','parent','base'):
            cfg=self.config()
            if which=='missing':cfg.pop(P.POLICY)
            elif which=='off':cfg[P.POLICY]['enabled']=False
            elif which=='generic_null':cfg['calls']['item::canUseStamina']={'args':[],'result':'bool','cpp':'h.false()'}
            elif which=='table':cfg['entry_points'][P.METHOD]['result']='i64'
            elif which=='while':cfg['source_while_loops']['loops'][P.LOOP]['loop_ast_sha256']='0'*64
            elif which=='base':cfg['calls'][P.KEY]['cpp']='h.rule_base_stamina_cost({self})'
            else:
                key=P.CORE+'::giveStamina'
                for row in cfg['calls'][key]:row['cpp']=row['cpp'].replace('{arg1}','no_event')
            with self.subTest(which=which),self.assertRaises(T.Unsupported):P.validate(self.program,cfg)

    def test_own_state_and_host_aliases_cannot_remake_proof(self):
        for field in self.program.classes[P.SPELL].decl.vars:
            cfg=self.config();cfg['fields'][P.SPELL+'::'+field.name]={'type':'f64','cpp':'0.0','readonly':True}
            with self.subTest(field=field.name),self.assertRaises(T.Unsupported):P.make_policy(self.program,cfg)
        for section in ('calls','literal_methods','entries','helper_signatures','entry_points'):
            cfg=self.config();cfg.setdefault(section,{})['item::onItemUsedStamina']={
                'source_method':P.LOOP,'args':['f64'],'result':'void','cpp':'h.skip_loop({recv})'}
            with self.subTest(section=section),self.assertRaises(T.Unsupported):P.make_policy(self.program,cfg)
        cfg=self.config();cfg['literal_methods']['item::canUseStamina']={
            'source_method':P.HOGUS+'::canUseStamina','args':[],'result':'bool','cpp':'false'}
        with self.assertRaises(T.Unsupported):P.make_policy(self.program,cfg)

    def test_foreign_raw_clone_shadow_and_nonnative_truth_reject(self):
        node=P.nodes(self.program)[0]
        for which in ('foreign','method','raw','clone','shadow','wrong_parameter'):
            l=self.lowerer();selected=node
            if which=='foreign':l.owner=l.leaf=P.HOGUS
            elif which=='method':l.current_method='onPrepare'
            elif which=='raw':l.native_truth_entry=False
            elif which=='clone':selected=copy.deepcopy(node)
            elif which=='shadow':l.locals['staminaAcc']='f64'
            else:l.locals['item']='i64'
            with self.subTest(which=which),self.assertRaises(T.Unsupported):P.lower(l,selected,'guard')

    def test_no_loop_rewrite_or_modified_cost_in_atoms(self):
        text=(Path(__file__).parent/'stamina_capability_atoms.inc').read_text(encoding='utf8')
        self.assertIn('generated::dispatch_canUseStamina<Runtime>',text)
        self.assertIn('ItemMetadata::stamina_cost',text)
        self.assertNotIn('rule_base_stamina_cost(',text)
        self.assertNotIn('while(',text)
        self.assertNotIn('for(',text)
        unrelated=self.program.method(P.SPELL,'onPrepare')[1].body[1].seq
        self.assertIsNone(P.lower(self.lowerer(method='onPrepare'),unrelated,'unrelated'))

    def test_foreign_bare_self_super_shapes_fail_even_missing_or_off(self):
        actual=P.nodes(self.program)[0]
        bare=copy.deepcopy(actual);bare.callee=copy.deepcopy(actual.callee.recv);bare.callee.name=P.METHOD
        self_call=copy.deepcopy(actual);self_call.callee.recv.name='self'
        super_call=copy.deepcopy(self.program.method(P.SPELL,'_readyInit')[1].body[0].expr)
        self.assertEqual(type(super_call).__name__,'SuperCallExpr');super_call.method=P.METHOD
        for node in (bare,self_call,super_call,actual):
            for state in ('current','missing','off'):
                lowerer=self.lowerer(owner=P.HOGUS)
                if state=='missing':lowerer.contract.pop(P.POLICY)
                if state=='off':lowerer.contract[P.POLICY]['enabled']=False
                with self.subTest(shape=type(node).__name__,state=state),self.assertRaises(T.Unsupported):
                    P.lower(lowerer,node,'foreign')

if __name__=='__main__':unittest.main()
