"""Exact nullable comparison producer/Source checks;no DLL or Native load."""
import copy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import compile_rules as C
import typed_pass as T
import water_event_truth_policy as P

ORIGINAL=C.SessionLowerer._expr
def hook(lowerer,node,path):
    result=P.lower(lowerer,node,path)
    return ORIGINAL(lowerer,node,path)if result is None else result


class WaterEventTruthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=F.load_program();cls.here=Path(__file__).parent
        cls.main=json.loads((cls.here/'host_contract.json').read_bytes())
        cls.fragment=json.loads((cls.here/'water_event_truth_contract.json').read_bytes())
        cls.base=copy.deepcopy(cls.main)
        cls.base[P.POLICY]=P.make_policy(cls.program,cls.base)

    def config(self):
        return copy.deepcopy(self.base)

    def variant(self,owner,text):
        sources=dict(self.program.sources);sources[owner]=text
        return F.Program(self.program.parser,sources,self.program.identities)

    def test_manifest_roundtrip_nullable_tag_and_closed_producers(self):
        cfg=self.config();proof=cfg[P.POLICY]
        self.assertEqual(proof,P.make_policy(self.program,json.loads(json.dumps(cfg))))
        self.assertEqual(proof['event_factories'][0][:2],['gd_core/CoreCombatLog.gd','createEvent'])
        self.assertEqual(proof['event_type_writers'][0][:2],[P.EVENT,'_init'])
        self.assertEqual(proof['signal']['payload'],['i64','event'])
        self.assertNotIn('event::type',cfg['attributes'])
        self.assertNotIn('attributes',self.fragment)
        self.assertEqual(proof['binding']['args'],['event'])
        decl=next(v for v in self.program.classes[P.EVENT].decl.vars if v.name=='type')
        self.assertIsNone(decl.init);self.assertIsNone(decl.type_ann)
        atom=(self.here/'water_event_truth_atoms.inc').read_text()
        self.assertIn('id!=no_event && rule_event_type(id)==I64{105}',atom)
        self.assertNotIn('as_int',atom);self.assertNotIn('event.events.count',atom)

    def test_real_target498_once(self):
        cfg=self.config();cfg['target_item_ids']=[498]
        with patch.object(C.SessionLowerer,'_expr',hook):report,header=C.build(self.program,cfg)
        self.assertEqual(report['body_closed_item_ids'],[498],report['items'][0]['blocked'])
        self.assertFalse(report['native_passed'])
        self.assertEqual([(r['name'],r['payload'])for r in report['callbacks']],[(P.METHOD,['i64','event'])])
        self.assertIn('h.rule_water_event_is_mana(',header)
        self.assertIn('onStateChanged',header)
        print(json.dumps({'target':[498],'body_closed_item_ids':[498],'native_passed':False,
                          'scope':'one actual whole498 Source probe,not Native/corpus acceptance'}))

    def test_actual_callback_short_circuit_emission(self):
        compiler=C.Compiler(self.program,self.config())
        with patch.object(C.SessionLowerer,'_expr',hook):
            compiler.compile(P.OWNER,P.OWNER,'onPrepare',[],'void')
        callback_ir=next(ir for ir in compiler.order if ir['owner']==P.OWNER and ir['name']==P.METHOD)
        callback=T.CppEmitter(compiler.contract).method(callback_ir)
        self.assertEqual(callback.count('h.rule_water_event_is_mana('),1)
        first=callback.index('h.rule_water_event_is_mana(')
        used=callback.index('h.rule_event_used_param(')
        self.assertLess(callback.index('numeric::lt('),first)
        self.assertLess(first,used)
        self.assertIn('if (',callback[:first]);self.assertIn('if (',callback[first:used])
        self.assertNotIn('h.rule_event_type(',callback)
        self.assertIn('numeric::abs(',callback)
        self.assertIn('h.rule_add_bonus_damage(',callback)

    def test_missing_off_policy_reject_actual_callback_before_fallback(self):
        for which in ('missing','off'):
            cfg=self.config()
            if which=='missing':cfg.pop(P.POLICY)
            else:cfg[P.POLICY]['enabled']=False
            with self.subTest(which=which),patch.object(C.SessionLowerer,'_expr',hook),self.assertRaises(T.Unsupported):
                C.Compiler(self.program,cfg).compile(P.OWNER,P.OWNER,'onPrepare',[],'void')

    def test_foreign_external_raw_attribute_and_integer_event_do_not_enter(self):
        owner='gd_core_items/WaterEventTruthForeignProbe.gd'
        for text in ('extends Item\nfunc probe(event):\n\tif event.type == CoreConst.EventType.Mana:\n\t\tpass\n',
                     'extends Item\nfunc probe(other):\n\tif other.type == 105:\n\t\tpass\n'):
            with self.subTest(text=text),patch.object(C.SessionLowerer,'_expr',hook),self.assertRaisesRegex(T.Unsupported,'sealed'):
                C.Compiler(self.variant(owner,text),self.config()).compile(owner,owner,'probe',['event'],'void')
        # Correct actual Source method still cannot convert I64 into EventId.
        with patch.object(C.SessionLowerer,'_expr',hook),self.assertRaisesRegex(T.Unsupported,'payload'):
            C.Compiler(self.program,self.config()).compile(P.OWNER,P.OWNER,P.METHOD,['i64','i64'],'void',discard_return=True)
        # An ordinary helper must not borrow the Bus callback producer proof.
        with patch.object(C.SessionLowerer,'_expr',hook),self.assertRaisesRegex(T.Unsupported,'registered callback'):
            C.Compiler(self.program,self.config()).compile(P.OWNER,P.OWNER,P.METHOD,['i64','event'],'void',discard_return=True)

    def test_clone_method_leaf_and_name_shadow_reject(self):
        compiler=C.Compiler(self.program,self.config());node=P.nodes(self.program)[2]
        for change in ('clone','owner','leaf','method','class_shadow','wrong_event_tag','wrong_amount_tag'):
            lowerer=C.SessionLowerer(compiler,P.OWNER,P.OWNER);lowerer.current_method=P.METHOD
            lowerer.locals.update({'event':'event','amount':'i64'});candidate=node
            if change=='clone':candidate=copy.deepcopy(node)
            elif change=='owner':lowerer.owner=P.CORE
            elif change=='leaf':lowerer.leaf=P.CORE
            elif change=='method':lowerer.current_method='onDealtDamage'
            elif change=='class_shadow':lowerer.locals['CoreConst']='i64'
            elif change=='wrong_event_tag':lowerer.locals['event']='origin'
            else:lowerer.locals['amount']='f64'
            with self.subTest(change=change),self.assertRaises(T.Unsupported):P.lower(lowerer,candidate,'$.bad')

    def test_raw_typed_event_property_never_borrows_injected_attribute(self):
        owner='gd_core_items/WaterRawEventForeignProbe.gd'
        program=self.variant(owner,'extends Item\nfunc probe(ev):\n\treturn ev.type\n')
        for which in ('current','off','missing'):
            cfg=self.config()
            cfg['attributes']['event::type']={'type':'i64','cpp':'h.rule_event_type({recv})',
                'readonly':True,'phase':'after_setup','emits_signals':[]}
            if which=='off':cfg[P.POLICY]['enabled']=False
            elif which=='missing':cfg.pop(P.POLICY)
            with self.subTest(which=which),patch.object(C.SessionLowerer,'_expr',hook),self.assertRaisesRegex(T.Unsupported,'raw nullable'):
                C.Compiler(program,cfg).compile(owner,owner,'probe',['event'],'i64')

    def test_non_event_type_comparison_is_not_intercepted(self):
        node=copy.deepcopy(P.nodes(self.program)[2]);node.left.recv.name='target'
        lowerer=SimpleNamespace(owner='gd_core_items/NonEventTypeProbe.gd',
            leaf='gd_core_items/NonEventTypeProbe.gd',current_method='probe',locals={'target':'item'})
        self.assertIsNone(P.lower(lowerer,node,'$.item_type'))
        self.assertIsNone(P.lower(lowerer,node.left,'$.raw_item_type'))
        # The identical syntax with a typed EventId local still rejects in a
        # foreign owner before any policy/Host binding fallback is consulted.
        lowerer.locals['target']='event'
        with self.assertRaisesRegex(T.Unsupported,'sealed'):P.lower(lowerer,node,'$.foreign_event')
        with self.assertRaisesRegex(T.Unsupported,'raw nullable'):P.lower(lowerer,node.left,'$.raw_event')
        actual=SimpleNamespace(owner=P.OWNER,leaf=P.OWNER,current_method=P.METHOD,
            locals={'amount':'i64','event':'item'},program=self.program,contract=self.config())
        with self.assertRaisesRegex(T.Unsupported,'payload'):
            P.lower(actual,P.nodes(self.program)[2],'$.actual_wrong_local_tag')

    def test_source_factory_float_writer_and_class_shadow_fail_closed(self):
        variants=[(P.EVENT,self.program.sources[P.EVENT].replace('type = _type','type = float(_type)')),
                  (P.EVENT,self.program.sources[P.EVENT].replace('_type = null','_type = 105.0')),
                  ('gd_core_items/WaterEventFloatWriterProbe.gd','extends Item\nfunc probe(event):\n\tevent.type = 105.0\n'),
                  ('gd_core_items/WaterEventFactoryProbe.gd','extends Item\nfunc probe():\n\treturn CoreEvent.new(1)\n'),
                  ('gd_core_items/WaterCoreConstShadow.gd','extends Reference\nclass_name CoreConst\n'),
                  ('gd_core_items/WaterCoreBuffShadow.gd','extends Reference\nclass_name CoreBuff\n'),
                  (P.OWNER,self.program.sources[P.OWNER].replace('event.type == CoreConst.EventType.Mana','event.type == 105.0'))]
        for owner,text in variants:
            with self.subTest(owner=owner),self.assertRaises(T.Unsupported):P.make_policy(self.variant(owner,text),self.config())

    def test_contract_surface_getter_schema_and_proof_drift_reject(self):
        compiler=C.Compiler(self.program,self.config())
        for change in ('attribute','factory','entry','getter','used','callback','primitive','signal'):
            cfg=self.config()
            if change=='attribute':cfg['attributes']['event::type']={'type':'i64','cpp':'h.fake()','readonly':True}
            elif change=='factory':cfg['static_calls']['CoreEvent.new']={'args':[],'result':'event','cpp':'h.fake_event()'}
            elif change=='entry':cfg['entry_points']['forbidden']={'method':P.METHOD,'args':['i64','event'],'result':'void'}
            elif change=='getter':cfg['calls']['event::getType']['cpp']='h.fake_type({recv})'
            elif change=='used':cfg['event_used_param']['cpp']='h.fake_used({recv})'
            elif change=='callback':cfg['callback_connect']['cpp']='h.fake_connect({self})'
            elif change=='primitive':cfg[P.POLICY]['primitive_files'][0]['sha256']='0'*64
            else:cfg[P.POLICY]['signal']['payload']=['f64','event']
            lowerer=C.SessionLowerer(compiler,P.OWNER,P.OWNER);lowerer.current_method=P.METHOD
            lowerer.contract=cfg;lowerer.locals.update({'event':'event','amount':'i64'})
            with self.subTest(change=change),self.assertRaises(T.Unsupported):
                P.lower(lowerer,P.nodes(self.program)[2],'$.drift')


if __name__=='__main__':unittest.main()
