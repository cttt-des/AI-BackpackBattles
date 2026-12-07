"""One real134/450 generation;bounded Source/descriptor negatives,no Native."""
import copy
import json
from pathlib import Path
import sys
import unittest
from zipfile import ZipFile
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C

HERE=Path(__file__).resolve().parent
CORE='gd_core/CoreItem.gd'
KEY=CORE+'::connectToCharacterDebuffs'
DIVINE='gd_core_items/Exclusive/DivinePotion.gd'
STRONG='gd_core_items/Exclusive/StrongDivinePotion.gd'
SIGNALS=['character_poison_changed','character_blind_changed','character_cold_changed']


def merged(main,fragment):
    cfg=copy.deepcopy(main)
    for name in ('literal_callback_fanouts','source_bindings','helper_signatures'):
        cfg.setdefault(name,{}).update(copy.deepcopy(fragment.get(name,{})))
    return json.loads(json.dumps(cfg))


class CharacterDebuffFanoutTests(unittest.TestCase):
    PROBE=None

    @classmethod
    def setUpClass(cls):
        cls.program=F.load_program()
        cls.main=json.loads((HERE/'host_contract.json').read_bytes())
        cls.fragment=json.loads((HERE/'character_debuff_fanout_contract.json').read_bytes())
        archive=F.ROOT/'output/_v1110/static_v1/wave2/artifacts/generator_fraction_priority_gem_observer.sources.zip'
        if F.sha(archive.read_bytes())!='860f50c70a13d58cd34fb981016037879e769a797e978de440fd6bd2f313644c':
            raise AssertionError('frozen445 Source archive identity changed')
        with ZipFile(archive)as z:
            names=[name for name in z.namelist()if name.endswith('/host_contract.json')or name=='host_contract.json']
            if len(names)!=1:raise AssertionError('one frozen Main required')
            cls.frozen=json.loads(z.read(names[0]))

    def config(self):return merged(self.main,self.fragment)

    def variant(self,owner,text):
        sources=dict(self.program.sources);sources[owner]=text
        return F.Program(self.program.parser,sources,self.program.identities)

    def test_actual_dual_target_once_full_callbacks_and_potion_business(self):
        cfg=self.config();cfg['target_item_ids']=[134,450]
        report,header=C.build(self.program,cfg)
        blocked=[(r['item_id'],r['blocked'])for r in report['items']]
        CharacterDebuffFanoutTests.PROBE={'closed':report['body_closed_item_ids'],
            'blocked':blocked,'header_sha256':F.sha(header.encode()),
            'source_scope':'Actual C.build134450 with production Main+fragment;no mocks/stubs or Native.'}
        self.assertEqual(report['body_closed_item_ids'],[134,450],blocked)
        for text in ('rule_connect_character_buff(', 'rule_cleanse_random_debuffs(',
                     'rule_give_random_buffs(', 'rule_external_trigger_potion('):
            self.assertTrue(text in header,'real generated Potion business missing:'+text)
        self.assertTrue('I64 debuffsNeeded;'in header,'real inherited Int threshold storage required')
        self.assertEqual(header.count('h.rule_connect_character_buff('),6)
        callbacks=[r for r in report['callbacks']if r['name']=='debuffsChanged']
        self.assertEqual(sorted(r['leaf']for r in callbacks),[DIVINE,STRONG])
        self.assertTrue(all(r['payload']==['i64','event']for r in callbacks))
        # Keep nullable parent defaults in actual generated calls. No event
        # forwarding is fabricated from debuffsChanged's unused event formal.
        cleanse_lines=[line for line in header.splitlines()if'h.rule_cleanse_random_debuffs('in line]
        give_lines=[line for line in header.splitlines()if'h.rule_give_random_buffs('in line]
        self.assertTrue(cleanse_lines and all('no_event'in line for line in cleanse_lines))
        self.assertTrue(give_lines and all('no_event'in line for line in give_lines))
        CharacterDebuffFanoutTests.PROBE.update({'callback_rows':callbacks,
            'connection_call_count':6,'cleanse_lines':cleanse_lines,'give_lines':give_lines,
            'default_event_signature':cfg['helper_signatures']['gd_core_items/Potion.gd::consumePotion']})

    def test_fragment_roundtrip_keeps_original_two_descriptors_exact(self):
        cfg=self.config();self.assertEqual(set(self.fragment['literal_callback_fanouts']),{KEY})
        for key in (CORE+'::connectToCharacterBuffs',CORE+'::connectToOpponentDebuffs'):
            self.assertEqual(cfg['literal_callback_fanouts'][key],self.main['literal_callback_fanouts'][key])
            self.assertEqual(cfg['literal_callback_fanouts'][key],self.frozen['literal_callback_fanouts'][key])
        self.assertEqual(cfg['literal_callback_fanouts'][KEY]['ordered_types'],[108,109,110])
        self.assertEqual(cfg['literal_callback_fanouts'][KEY]['ordered_signals'],SIGNALS)
        self.assertNotIn('calls',self.fragment)
        self.assertEqual(cfg['literal_callback_fanouts'][KEY]['runtime_cpp'],
                         cfg['literal_callback_fanouts'][CORE+'::connectToCharacterBuffs']['runtime_cpp'])
        consume='gd_core_items/Potion.gd::consumePotion'
        self.assertEqual(cfg['helper_signatures'][consume],{'args':['event','bool'],'result':'void'})
        self.assertNotIn(consume,cfg.get('unused_literal_null_formals',{}))
        compiler=C.Compiler(self.program,cfg)
        lowerer=C.SessionLowerer(compiler,DIVINE,'gd_core_items/Potion.gd')
        fn=self.program.method('gd_core_items/Potion.gd','consumePotion')[1]
        _,prologue,_=compiler.parameter_prologue(lowerer,fn,consume,[])
        self.assertEqual(lowerer.locals,{'event':'event','withActivate':'bool'})
        self.assertEqual(prologue[0]['value'].type,'event')
        self.assertEqual(prologue[0]['value'].op,'constant')
        self.assertEqual(prologue[0]['value'].data,T.IDENTITIES['event'])
        self.assertEqual(prologue[1]['value'].type,'bool')
        self.assertTrue(prologue[1]['value'].data)

    def test_off_by_removed_key_and_missing_source_proof_fail(self):
        for which in ('off','missing','event_context_missing'):
            cfg=self.config()
            if which=='off':cfg['literal_callback_fanouts'].pop(KEY)
            elif which=='missing':cfg['source_bindings'].pop(KEY)
            else:cfg['helper_signatures'].pop('gd_core_items/Potion.gd::consumePotion')
            with self.subTest(which=which),self.assertRaises(T.Unsupported):
                C.Compiler(self.program,cfg).compile(DIVINE,DIVINE,'onPrepare',[],'void')

    def test_foreign_helper_override_and_context_shadow_fail(self):
        owner='gd_core_items/CharacterDebuffShadowProbe.gd'
        for extra in ('func connectToCharacterDebuffs(callback):\n\tpass\n','var ctx\n'):
            text='extends Item\n'+extra+'func onPrepare():\n\tconnectToCharacterDebuffs("changed")\nfunc changed(amount,event):\n\tpass\n'
            with self.subTest(extra=extra),self.assertRaises(T.Unsupported):
                C.Compiler(self.variant(owner,text),self.config()).compile(owner,owner,'onPrepare',[],'void')

    def test_actual_source_order_and_coreconst_changes_fail(self):
        core=self.program.sources[CORE]
        start=core.index('func connectToCharacterDebuffs(')
        end=core.index('\nfunc ',start+1)
        old=core[start:end]
        changes=[old.replace('CoreConst.getDebuffs()','CoreConst.getBuffs()'),
                 old.replace('connectForCombat(character(),','connectForCombat(opponent(),'),
                 old.replace('character().buffs[debuff].signalName','opponent().buffs[debuff].signalName')]
        for changed in changes:
            self.assertNotEqual(changed,old)
            with self.subTest(change=changed[:80]),self.assertRaises(T.Unsupported):
                C.Compiler(self.variant(CORE,core[:start]+changed+core[end:]),self.config())
        owner='gd_core/CoreConst.gd';text=self.program.sources[owner]
        changed=text.replace('return range(EventType.Poison, EventType.Cold + 1)',
                             'return range(EventType.Blind, EventType.Cold + 1)')
        self.assertNotEqual(changed,text)
        with self.assertRaises(T.Unsupported):C.Compiler(self.variant(owner,changed),self.config())

    def test_runtime_proof_schema_order_phase_and_domain_drift_fail(self):
        for which in ('runtime','order','payload','getter','phase','domain','ready'):
            cfg=self.config();row=cfg['literal_callback_fanouts'][KEY]
            if which=='runtime':row['runtime_cpp'][0]['sha256']='0'*64
            elif which=='order':row['ordered_types'].reverse()
            elif which=='payload':row['payload']=['f64','event']
            elif which=='getter':row['getter_entry']='opponent'
            elif which=='phase':row['phase']='ready'
            elif which=='domain':row['execution_domain']='all_nullable_signal_owners'
            else:row['forbidden_during_ready']=False
            with self.subTest(which=which),self.assertRaises(T.Unsupported):C.Compiler(self.program,cfg)

    def test_nonliteral_unknown_callback_arity_and_ready_calls_fail(self):
        for call in ('connectToCharacterDebuffs(self)','connectToCharacterDebuffs("missing")',
                     'connectToCharacterDebuffs()','connectToCharacterDebuffs("debuffsChanged",true)'):
            text=self.program.sources[DIVINE].replace('connectToCharacterDebuffs("debuffsChanged")',call)
            with self.subTest(call=call),self.assertRaises(T.Unsupported):
                C.Compiler(self.variant(DIVINE,text),self.config()).compile(DIVINE,DIVINE,'onPrepare',[],'void')
        owner='gd_core_items/CharacterDebuffReadyProbe.gd'
        text='extends Item\nfunc _readyInit():\n\tconnectToCharacterDebuffs("changed")\nfunc changed(a,b):\n\tpass\n'
        with self.assertRaises(T.Unsupported):
            C.Compiler(self.variant(owner,text),self.config()).compile(owner,owner,'_readyInit',[],'void')
        # The real default parent is Event/Null,not a numeric/item sentinel.
        owner='gd_core_items/PotionParentDomainProbe.gd'
        for argument in ('0','false','self'):
            source='extends Potion\nfunc run():\n\tconsumePotion('+argument+')\n'
            with self.subTest(parent=argument),self.assertRaises(T.Unsupported):
                C.Compiler(self.variant(owner,source),self.config()).compile(owner,owner,'run',[],'void')


if __name__=='__main__':unittest.main()
