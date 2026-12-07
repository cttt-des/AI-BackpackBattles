"""Mr295 independent proof tests. Whole target waits for Root hook integration."""
import copy
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import frontend as F
import typed_pass as T
import mr_struggles_policy as P

SLICES={
    'add_int':('native_sim_cpp/static_v1/generator/character_extra_atoms.inc',
        'template<auto Member,class N> void rule_character_add_int('),
    'add_fatigue':('native_sim_cpp/static_v1/generator/character_modifier_atoms.inc',
        'template<class N> void rule_character_add_fatigue_damage('),
    'create_stack_event':('native_sim_cpp/static_v1/runtime/core_runtime.hpp',
        '    EventId create_stack_event(const buffs::StackEvent& value) {'),
    'emit_stack_changed':('native_sim_cpp/static_v1/runtime/core_runtime.hpp',
        '    void emit_stack_changed(std::uint8_t side, int type, std::int64_t delta, EventId id) {'),
    'item_stack_gain':('native_sim_cpp/static_v1/generator/temporary_stack_atoms.inc',
        'template<bool Temporary,class Key,class Amount,class Duration>\nEventId rule_item_stack_gain('),
    'give_stacks_temporary':('native_sim_cpp/static_v1/generator/temporary_stack_atoms.inc',
        'template<class Key,class Amount,class Duration>\nEventId rule_give_stacks_temporary('),
    'check_trigger_count':('native_sim_cpp/static_v1/runtime/core_frame.inc',
        'bool check_trigger_count(EntityId id, std::int64_t limit) {')}


class MrStrugglesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=globals().get('_PROGRAM') or F.load_program()
        here=Path(__file__).parent
        cls.main=json.loads((here/'host_contract.json').read_bytes())
        cls.fragment=json.loads((here/'mr_struggles_contract.json').read_bytes())

    def config(self):
        cfg=copy.deepcopy(self.main)
        for section in ('calls','source_bindings'):
            cfg[section].update(copy.deepcopy(self.fragment[section]))
        cfg[P.POLICY]=copy.deepcopy(self.fragment[P.POLICY])
        return json.loads(json.dumps(cfg))

    def source_change(self,owner,old,new):
        program=copy.copy(self.program);program.sources=dict(self.program.sources)
        program.sources[owner]=program.sources[owner].replace(old,new)
        self.assertNotEqual(program.sources[owner],self.program.sources[owner])
        return program

    def test_roundtrip_symbolic_signals_and_exact_source_proof(self):
        cfg=self.config();P.validate(self.program,cfg)
        proof=cfg[P.POLICY]
        self.assertEqual([r['name']for r in proof['signals']],list(P.SIGNALS))
        self.assertEqual(proof['debuff_types'],[108,109,110])
        self.assertTrue(all(r['payload']==['i64','event']for r in proof['signals']))
        # A different SignalKey with a coincidentally equal integer is never
        # used as a proof of Event.type or nonnull Event payload.
        self.assertNotIn('blinding_light_ended',[r['name']for r in proof['signals']])
        self.assertNotIn('emits_signals',P.FATIGUE)
        self.assertNotIn('ready_effect',P.FATIGUE)
        self.assertNotIn('event::type',cfg.get('attributes',{}))

    def test_missing_off_or_changed_primitive_rejects(self):
        for which in ('missing','off','primitive','function','signals'):
            cfg=self.config()
            if which=='missing':cfg.pop(P.POLICY)
            elif which=='off':cfg[P.POLICY]['enabled']=False
            elif which=='primitive':cfg[P.POLICY]['primitive_files'][0]['sha256']='0'*64
            elif which=='function':cfg[P.POLICY]['runtime_functions'][0]['sha256']='0'*64
            else:cfg[P.POLICY]['signals'][0]['payload']=[]
            with self.subTest(which=which),self.assertRaises(T.Unsupported):P.validate(self.program,cfg)

    def test_owned_fields_and_host_overrides_cannot_remake_authority(self):
        for field in P.OWN_FIELDS:
            cfg=self.config();cfg['fields'][P.OWNER+'::'+field]={'type':'f64','storage':'host','cpp':'h.injected'}
            with self.subTest(field=field),self.assertRaises(T.Unsupported):P.make_policy(self.program,cfg)
        for key in (P.KEY,P.CORE+'::opponent','character::addFatigueDamage','character::takeFatigueDamage'):
            cfg=self.config();binding=cfg['calls'][key]
            (binding[0]if isinstance(binding,list)else binding)['cpp']='h.injected()'
            with self.subTest(key=key),self.assertRaises(T.Unsupported):P.make_policy(self.program,cfg)

    def test_full_source_order_default_and_class_changes_rejected(self):
        changes=[(P.OWNER,'extends Item','extends Weapon'),
            (P.OWNER,'CoreConst.getDebuffs()','CoreConst.getBuffs()'),
            (P.OWNER,'inflictFatigueDamage(fatigueDam)','inflictFatigueDamage()'),
            (P.OWNER,'var debuffType = event.type','var debuffType = event.getType()'),
            (P.OWNER,'getParam("duration", - 1)','getParam("duration", - 1.0)'),
            (P.CORE,'opponent().takeFatigueDamage(self)','character().takeFatigueDamage(self)'),
            (P.CHAR,'bonusFatigueDamage += amount','bonusFatigueDamage += 1')]
        for owner,old,new in changes:
            with self.subTest(change=new),self.assertRaises(T.Unsupported):
                P.make_policy(self.source_change(owner,old,new),self.config())

    def test_foreign_or_cloned_node_and_missing_ordinary_entry_do_not_borrow(self):
        actual=P.nodes(self.program)['fatigue']
        for kind in ('foreign','derived','method'):
            lowerer=SimpleNamespace(owner=P.OWNER,leaf=P.OWNER,current_method='doCooldownEffect',locals={})
            if kind=='foreign':lowerer.owner='gd_core_items/Foreign.gd'
            elif kind=='derived':lowerer.leaf='gd_core_items/Derived.gd'
            else:lowerer.current_method='onPrepare'
            with self.subTest(kind=kind),self.assertRaises(T.Unsupported):P.lower(lowerer,actual,'guard')
        # At the right owner an authenticated session still cannot accept a
        # cloned/new AST expression. No fake getter/helper is supplied here.
        lowerer=SimpleNamespace(owner=P.OWNER,leaf=P.OWNER,current_method='doCooldownEffect',locals={},
            program=self.program,contract=self.config(),session=SimpleNamespace(_mr295_authenticated=True))
        with self.assertRaises(T.Unsupported):P.lower(lowerer,copy.deepcopy(actual),'clone')
        cfg=self.config();cfg['helper_signatures'][P.OWNER+'::onDebuffed']={'args':['i64','event'],'result':'void'}
        with self.assertRaises(T.Unsupported):P.make_policy(self.program,cfg)

    def test_no_generic_event_or_duration_scalar_or_callback_payload_escape(self):
        for key in ('event::type','CoreEvent.new'):
            cfg=self.config()
            cfg['attributes'if key=='event::type'else'static_calls'][key]={'type':'i64','cpp':'h.fake()'}
            with self.subTest(key=key),self.assertRaises(T.Unsupported):P.make_policy(self.program,cfg)
        node=P.nodes(self.program)['duration']
        lowerer=SimpleNamespace(owner=P.OWNER,leaf=P.OWNER,current_method=P.METHOD,
            locals={'amount':'i64','event':'event'},program=self.program,contract=self.config(),
            session=SimpleNamespace(_mr295_authenticated=True,callbacks={}))
        with self.assertRaisesRegex(T.Unsupported,'registered'):P.lower(lowerer,node,'public')
        lowerer.locals['bonusSpeed']='f64'
        with self.assertRaisesRegex(T.Unsupported,'shadowed'):P.lower(lowerer,node,'shadow')

    def test_cpp_fixture_functions_are_exact_production_extractions(self):
        text=(F.NATIVE/'static_v1/tests/mr_struggles_tests.cpp').read_text(encoding='utf8')
        for name,(path,marker)in SLICES.items():
            start='    // BEGIN_PRODUCTION_'+name+'\n'
            end='\n    // END_PRODUCTION_'+name
            with self.subTest(name=name):
                self.assertEqual(text.count(start),1);self.assertEqual(text.count(end),1)
                actual=text.split(start,1)[1].split(end,1)[0]
                self.assertEqual(actual,P.cpp_function(path,marker))

    def test_ready_and_prepare_qualified_host_metadata_cannot_remake_policy(self):
        for method in ('_readyInit','onPrepare'):
            for section in ('calls','entry_points','entries','helper_signatures','literal_methods'):
                cfg=self.config();cfg.setdefault(section,{})[P.OWNER+'::'+method]={
                    'args':[],'result':'void','cpp':'h.skip_actual_source({self})'}
                with self.subTest(method=method,section=section),self.assertRaisesRegex(T.Unsupported,'actual Source bodies'):
                    P.make_policy(self.program,cfg)
        # A disguised literal/self metadata alias cannot borrow the same body.
        cfg=self.config();cfg.setdefault('literal_methods',{})['item::onPrepare']={
            'source_method':P.OWNER+'::onPrepare','args':[],'result':'void','cpp':'h.skip()'}
        with self.assertRaises(T.Unsupported):P.make_policy(self.program,cfg)

    def test_temporary_parent_duration_and_fanout_cannot_remake_join(self):
        for mutation in ('parent','duration','fanout'):
            cfg=self.config()
            for row in cfg['calls'][P.CORE+'::giveStacksTemporary']:
                if row['args']not in [r['args']for r in P.temporary_bindings()]:continue
                if mutation=='parent':row['cpp']=row['cpp'].replace('{arg4}','no_event')
                elif mutation=='duration':row['cpp']=row['cpp'].replace('{arg3}','numeric::as_float({arg3})')
                else:row['emits_signals']=[]
            # Both modified overloads still join, which was the old loophole.
            self.assertIsNotNone(T.join_numeric_bindings(cfg,cfg['calls'][P.CORE+'::giveStacksTemporary'],
                ['character','i64','i64',T.EVOLVING_NUMERIC,'event'],'negative'))
            with self.subTest(mutation=mutation),self.assertRaisesRegex(T.Unsupported,'complete original 5arg'):
                P.make_policy(self.program,cfg)

    def test_trace_projection_requires_exact_source_gate_flags_and_body(self):
        cfg=self.config();proof=P.trace_projection(self.program,cfg)
        self.assertEqual(proof['source_path'],'$.body[0]')
        self.assertEqual(proof['statement_ast_sha256'],P.digest(P.nodes(self.program)['trace']))
        for mutation in ('off','scope','entry_proof','context_type','rng_type','context_binding','public_flag'):
            cfg=self.config()
            if mutation=='off':cfg['source_dead_diagnostics']['enabled']=False
            elif mutation=='scope':cfg['source_dead_diagnostics']['execution_domain']='arbitrary_trace_off'
            elif mutation=='entry_proof':cfg['source_dead_diagnostics']['entries'][0]['required_frozen_cpp'][0]['sha256']='0'*64
            elif mutation=='context_type':cfg['fields'][P.CORE+'::ctx']['type']='item'
            elif mutation=='rng_type':cfg['attributes']['context::rng']['type']='item'
            elif mutation=='context_binding':cfg['fields'][P.CORE+'::ctx']['cpp']='h.foreign_context()'
            else:cfg['attributes']['core_rng::oracle_trace']={'type':'bool','cpp':'true','readonly':True}
            with self.subTest(mutation=mutation),self.assertRaises(T.Unsupported):P.make_policy(self.program,cfg)
        for owner,old,new in [(P.OWNER,'"MSROLL"','"OTHER"'),
            (P.RNG,'var oracle_trace := false','var oracle_trace := true'),
            (P.RNG,'var _stacktrace := false','var _stacktrace := true')]:
            with self.subTest(source=owner,new=new),self.assertRaises(T.Unsupported):
                P.make_policy(self.source_change(owner,old,new),self.config())
        original_read=Path.read_bytes
        def changed_gate(path):
            raw=original_read(path)
            return raw.replace(b'return true;',b'return false;',1)if path.name=='native_inline_dispatch.hpp'else raw
        with patch.object(Path,'read_bytes',changed_gate),self.assertRaisesRegex(T.Unsupported,'gate implementation changed'):
            P.trace_projection(self.program,self.config())
        body=self.program.method(P.OWNER,P.METHOD)[1].body
        for which in ('clone','derived','ctx_shadow'):
            lowerer=SimpleNamespace(owner=P.OWNER,leaf=P.OWNER,current_method=P.METHOD,
                program=self.program,contract=self.config(),locals={},
                session=SimpleNamespace(_mr295_authenticated=True))
            candidate=body
            if which=='clone':candidate=copy.deepcopy(body)
            elif which=='derived':lowerer.leaf='gd_core_items/DerivedMr.gd'
            else:lowerer.locals['ctx']='context'
            with self.subTest(which=which),self.assertRaises(T.Unsupported):
                P.lower_statements(lowerer,candidate,'$.body')

    def test_private_count_int10_source_base_fields_and_production_slice(self):
        cfg=self.config();proof=P.counter_proof(self.program,cfg)
        self.assertEqual(proof['runtime_function_sha256'],P.COUNT_RUNTIME_SHA)
        self.assertEqual(cfg['calls'][P.COUNT_KEY]['result'],'bool')
        for literal in ('null','10.0','11','true'):
            with self.subTest(literal=literal),self.assertRaises(T.Unsupported):
                P.make_policy(self.source_change(P.OWNER,'checkTriggerCount(10)','checkTriggerCount('+literal+')'),self.config())
        with self.assertRaises(T.Unsupported):
            P.make_policy(self.source_change(P.CORE,'ctx.replay_util_time + ctx.time','ctx.time'),self.config())
        for mutation in ('count_field','last_time_field','binding','time','public','helper'):
            cfg=self.config()
            if mutation=='count_field':cfg['fields'][P.CORE+'::triggersThisFrame']['cpp']='h.injected_count()'
            elif mutation=='last_time_field':cfg['fields'][P.CORE+'::lastTriggerTime']['storage']='host'
            elif mutation=='binding':cfg['calls'][P.COUNT_KEY]['cpp']='true'
            elif mutation=='time':cfg['attributes']['context::time']['type']='i64'
            elif mutation=='public':cfg['entry_points']['count_probe']={'method':'checkTriggerCount','args':['i64'],'result':'bool'}
            else:cfg['helper_signatures'][P.COUNT_KEY]={'args':['i64'],'result':'bool'}
            with self.subTest(mutation=mutation),self.assertRaises(T.Unsupported):P.counter_proof(self.program,cfg)
        node=P.nodes(self.program)['count']
        for mutation in ('foreign','derived','clone','shadow'):
            lowerer=SimpleNamespace(owner=P.OWNER,leaf=P.OWNER,current_method=P.METHOD,locals={},
                program=self.program,contract=self.config(),session=SimpleNamespace(_mr295_authenticated=True))
            candidate=node
            if mutation=='foreign':lowerer.owner='gd_core_items/Foreign.gd'
            elif mutation=='derived':lowerer.leaf='gd_core_items/Derived.gd'
            elif mutation=='clone':candidate=copy.deepcopy(node)
            else:lowerer.locals['checkTriggerCount']='item'
            with self.subTest(mutation=mutation),self.assertRaises(T.Unsupported):P.lower(lowerer,candidate,'count')
        text=(F.NATIVE/'static_v1/tests/mr_struggles_tests.cpp').read_text(encoding='utf8')
        actual=text.split('    // BEGIN_PRODUCTION_check_trigger_count\n',1)[1].split('\n    // END_PRODUCTION_check_trigger_count',1)[0]
        self.assertEqual(actual,P.cpp_function(*SLICES['check_trigger_count']))


if __name__=='__main__':unittest.main()
