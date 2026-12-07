"""Bounded actual509/497/296 generation and fail-closed Source checks;no Native."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
import character_tail_policy as P

ORIGINAL=C.SessionLowerer._expr
def hook(lowerer,node,path):
    value=P.lower(lowerer,node,path)
    return ORIGINAL(lowerer,node,path)if value is None else value


class CharacterTailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=F.load_program();here=Path(__file__).parent
        cls.main=json.loads((here/'host_contract.json').read_bytes())
        cls.fragment=json.loads((here/'character_tail_contract.json').read_bytes())

    def config(self):
        cfg=copy.deepcopy(self.main)
        cfg['calls'].update(copy.deepcopy(self.fragment['calls']))
        cfg['source_bindings'].update(copy.deepcopy(self.fragment['source_bindings']))
        cfg['source_bindings'].update(copy.deepcopy(self.fragment['dependency_source_bindings']))
        cfg[P.POLICY]=copy.deepcopy(self.fragment[P.POLICY])
        return json.loads(json.dumps(cfg))

    def variant(self,owner,text):
        sources=dict(self.program.sources);sources[owner]=text
        return F.Program(self.program.parser,sources,self.program.identities)

    def test_actual_whole_three_leaves_one_bounded_generation(self):
        cfg=self.config();cfg['target_item_ids']=[296,497,509]
        with patch.object(C.SessionLowerer,'_expr',hook):
            report,header=C.build(self.program,cfg)
        self.assertEqual(report['body_closed_item_ids'],[296,497,509],
            [(r['item_id'],r['blocked'])for r in report['items']])
        self.assertIn('rule_character_change_dodge_stacks(',header)
        self.assertIn('rule_character_lose_poison_tail(',header)
        self.assertIn('rule_character_lose_buff_tail(',header)
        self.assertIn('h.rule_core_const_buffs()',header)
        # Source following calls and hit/threshold behavior remain generated.
        self.assertIn('h.damage_has_hit(',header)
        severity=cfg['calls'][P.CORE+'::addCritSeverity']
        if isinstance(severity,list):severity=severity[0]
        self.assertTrue(severity['cpp'].split('(')[0]+'('in header,'actual Source crit-adder binding remains generated')

    def test_json_roundtrip_and_old_loss_overloads_untouched(self):
        cfg=self.config();self.assertEqual(P.make_policy(self.program,cfg),cfg[P.POLICY])
        for key in ('character::loseEmpower','character::loseSpikes'):
            self.assertEqual(cfg['calls'].get(key),self.main['calls'].get(key))
        self.assertEqual(cfg['calls']['character::losePoison']['result'],'event')
        self.assertEqual(cfg['calls']['character::loseStacks']['result'],'event')
        for name in ('losePoison','loseStacks'):
            self.assertNotIn('emits_signals',cfg['calls']['character::'+name])
            self.assertNotIn('ready_effect',cfg['calls']['character::'+name])

    def test_missing_off_binding_nullable_result_or_primitive_drift_rejected(self):
        for which in ('missing','off','binding','return','primitive'):
            cfg=self.config()
            if which=='missing':cfg.pop(P.POLICY)
            elif which=='off':cfg[P.POLICY]['enabled']=False
            elif which=='binding':cfg['calls']['character::losePoison']['cpp']='h.fake({recv})'
            elif which=='return':cfg['calls']['character::losePoison']['result']='void'
            else:cfg[P.POLICY]['primitive_files'][0]['sha256']='0'*64
            with self.subTest(which=which),patch.object(C.SessionLowerer,'_expr',hook),self.assertRaises(T.Unsupported):
                C.Compiler(self.program,cfg).compile(P.WAR,P.WAR,'onPreDealDamage_early',['damage_result'],'void')

    def test_foreign_bare_self_super_external_calls_rejected_before_generic(self):
        owner='gd_core_items/CharacterTailProbe.gd'
        for method in P.CALLERS:
            args={'changeDodgeStacks':'1','losePoison':'1,self','loseStacks':'101,1,self'}[method]
            for call in (method+'('+args+')','self.'+method+'('+args+')','.'+method+'('+args+')','other.'+method+'('+args+')'):
                source='extends Item\nfunc probe(other):\n\t'+call+'\n'
                with self.subTest(call=call),patch.object(C.SessionLowerer,'_expr',hook),self.assertRaises(T.Unsupported):
                    C.Compiler(self.variant(owner,source),self.config()).compile(owner,owner,'probe',['character'],'void')

    def test_source_arguments_foreach_and_virtual_actor_changes_rejected(self):
        changes=[(P.WING,'changeDodgeStacks(dodges)','changeDodgeStacks(null)'),
            (P.WING,'var dodges','var dodges: float'),
            (P.WAR,'losePoison(poisonNeeded, self)','losePoison(poisonNeeded, self, null)'),
            (P.WAR,'poisonNeeded = int(getP("poisont"))','poisonNeeded = getP("poisont")'),
            (P.MRS,'CoreConst.getBuffs()','CoreConst.getStacks()'),
            (P.MRS,'loseStacks(buff, 1, self)','loseStacks(buff, 1.0, self)')]
        for owner,old,new in changes:
            source=self.program.sources[owner].replace(old,new);self.assertNotEqual(source,self.program.sources[owner])
            with self.subTest(change=new),self.assertRaises(T.Unsupported):
                # Complete persisted proof,including source-universe/ready writers,
                # must differ;call-site hard pins also reject shape changes.
                P.validate(self.variant(owner,source),self.config())
        for owner in (P.WING,P.WAR,P.MRS):
            source=self.program.sources[owner]+'\nfunc opponent():\n\treturn null\n'
            with self.subTest(owner=owner),self.assertRaises(T.Unsupported):
                P.validate(self.variant(owner,source),self.config())

    def test_cloned_node_and_local_shadow_fail(self):
        for name,(owner,method,_,field,_)in P.CALLERS.items():
            cfg=self.config();lowerer=C.SessionLowerer(C.Compiler(self.program,cfg),owner,owner)
            lowerer.current_method=method
            with self.subTest(name=name),self.assertRaises(T.Unsupported):
                P.lower(lowerer,copy.deepcopy(P.nodes(self.program)[name]),'clone')
            lowerer.locals[field or'opponent']='i64'
            with self.subTest(shadow=name),self.assertRaises(T.Unsupported):
                P.lower(lowerer,P.nodes(self.program)[name],'shadow')

    def test_host_field_injection_and_snapshot_source_observer_rejected(self):
        cfg=self.config();cfg['fields'][P.WING+'::dodges']={'type':'i64','storage':'host','cpp':'h.injected'}
        with self.assertRaises(T.Unsupported):P.make_policy(self.program,cfg)
        owner='gd_core/CoreHooks.gd';source=self.program.sources[owner]
        marker='func snapshotCharacterStat(character, statType, withNextEvent: bool = false, event = null) -> void :\n\tpass'
        changed=source.replace(marker,marker.replace('\tpass','\tcharacter.changeDodgeStacks(1)'))
        self.assertNotEqual(changed,source)
        actual=P.make_policy(self.variant(owner,changed),self.config())
        self.assertNotEqual(actual,self.config()[P.POLICY])


if __name__=='__main__':unittest.main()
