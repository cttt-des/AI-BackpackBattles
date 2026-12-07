"""Narrow policy/canonical-state guards only;whole target probe is Root's step."""
import copy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import combat_tail_policy as P

class CombatTailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=globals().get('_PROGRAM')or F.load_program()
        here=Path(__file__).parent
        cls.main=json.loads((here/'host_contract.json').read_bytes())
        cls.fragment=json.loads((here/'combat_tail_contract.json').read_bytes())

    def config(self):
        cfg=copy.deepcopy(self.main)
        for section in ('calls','source_bindings'):
            cfg[section].update(copy.deepcopy(self.fragment[section]))
        cfg['source_bindings'].update(copy.deepcopy(self.fragment['dependency_source_bindings']))
        cfg[P.POLICY]=copy.deepcopy(self.fragment[P.POLICY])
        return cfg

    def variant(self,owner,text):
        sources=dict(self.program.sources);sources[owner]=text
        return F.Program(self.program.parser,sources,self.program.identities)

    def lowerer(self,owner,method,leaf=None,cfg=None):
        # No fake helper/call result:negative checks must fail before expr is
        # reached. This fixture does not claim compilation or leaf closure.
        def forbidden(*args):raise AssertionError('negative guard evaluated caller expression')
        return SimpleNamespace(owner=owner,leaf=leaf or owner,current_method=method,
            locals={},contract=cfg or self.config(),program=self.program,
            session=SimpleNamespace(),expr=forbidden)

    def test_persisted_roundtrip_actual_three_nodes_and_old_effect_unchanged(self):
        cfg=self.config();P.validate(self.program,cfg)
        self.assertEqual(P.make_policy(self.program,cfg),cfg[P.POLICY])
        self.assertEqual(len(P.nodes(self.program)),3)
        self.assertEqual(cfg['calls']['character::changeEffectDamageFactor'],
            self.main['calls']['character::changeEffectDamageFactor'])
        self.assertNotIn(P.CORE+'::purgeDamage',self.fragment['calls'])
        self.assertNotIn(P.CHAR+'::changeTypedDamageFactor',self.fragment['calls'])

    def test_off_missing_binding_source_helper_drift_reject(self):
        for change in ('off','missing','binding','source_binding','helper'):
            cfg=self.config()
            if change=='off':cfg[P.POLICY]['enabled']=False
            elif change=='missing':cfg.pop(P.POLICY)
            elif change=='binding':cfg['calls']['item::purgeDamage']['cpp']='h.fake({recv})'
            elif change=='source_binding':cfg['source_bindings']['item::purgeDamage']['method_ast_sha256']='0'*64
            else:cfg[P.POLICY]['primitive_files'][0]['sha256']='0'*64
            with self.subTest(change=change),self.assertRaises(T.Unsupported):P.validate(self.program,cfg)

    def test_all_own_fields_cannot_be_host_injected_even_after_remake(self):
        for owner in P.SOURCE_HASHES:
            for field in self.program.classes[owner].decl.vars:
                cfg=self.config();cfg['fields'][owner+'::'+field.name]={
                    'type':'f64','cpp':'0.0','readonly':True,'phase':'after_setup'}
                with self.subTest(owner=owner,field=field.name),self.assertRaises(T.Unsupported):
                    P.make_policy(self.program,cfg)
            cfg=self.config();cfg['calls'][owner+'::_readyInit']={
                'args':[],'result':'void','cpp':'h.fake_ready({self})','phase':'after_setup'}
            with self.subTest(owner=owner,method='readyHost'),self.assertRaises(T.Unsupported):
                P.make_policy(self.program,cfg)

    def test_source_keys_override_writers_hooks_and_registry_shadow_reject(self):
        changes=[(P.STONE,'Type.Ranged','Type.Melee'),
            (P.RIB,'purgeDamage(removeDam)','purgeDamage(1.0)'),
            (P.KATANA,'removeMostBuffs(removeBuffs)','removeMostBuffs(3)'),
            (P.CHAR,'typedDamageFactors[damageType] += amount','typedDamageFactors[damageType] -= amount'),
            ('gd_core/CoreHooks.gd','func snapshotCharacterStat(','func otherSnapshotCharacterStat(')]
        for owner,old,new in changes:
            changed=self.program.sources[owner].replace(old,new)
            self.assertNotEqual(changed,self.program.sources[owner])
            with self.subTest(change=new),self.assertRaises(T.Unsupported):
                P.validate(self.variant(owner,changed),self.config())
        clone=copy.copy(self.program);clone.by_name=dict(self.program.by_name)
        clone.by_name['CoreDamageSource']=P.CORE
        with self.assertRaises(T.Unsupported):P.validate(clone,self.config())

    def test_all_host_alias_tables_cannot_replace_declared_source_methods(self):
        # In particular Katana's super-ready resolves RibSaw's actual Source
        # method;an item::_readyInit literal override must never bypass it.
        for owner in P.SOURCE_HASHES:
            methods={fn.name for fn in self.program.classes[owner].decl.funcs}
            self.assertIn('_readyInit',methods)
            for section in ('entry_points','entries','helper_signatures','calls','literal_methods'):
                for method in ('_readyInit',):
                    for spelling in ('source_method','owner_method','list_alias'):
                        cfg=self.config();table=cfg.setdefault(section,{})
                        row={'args':[],'result':'void','cpp':'h.skip_source_ready({recv})',
                            'ready_effect':'readonly_no_dispatch','emits_signals':[]}
                        key='item::'+method
                        if spelling in ('source_method','list_alias'):row['source_method']=owner+'::'+method
                        if spelling=='owner_method':row.update(owner=owner,method=method)
                        table[key]=[row]if spelling=='list_alias'else row
                        with self.subTest(owner=owner,section=section,method=method,spelling=spelling),self.assertRaises(T.Unsupported):
                            P.make_policy(self.program,cfg)
        # Existing global entry signatures and common Core primitives survive.
        P.validate(self.program,self.config())

    def test_foreign_bare_self_super_external_missing_and_off_failclosed(self):
        for name in P.NAMES:
            for expression in (name+'(1.0)','self.'+name+'(1.0)',
                '.'+name+'(1.0)','other.'+name+'(1.0)'):
                owner='gd_core_items/CombatTailForeign.gd'
                variant=self.variant(owner,'extends Item\nfunc probe(other):\n\t'+expression+'\n')
                node=variant.method(owner,'probe')[1].body[0].expr
                for state in ('current','off','missing'):
                    cfg=self.config()
                    if state=='off':cfg[P.POLICY]['enabled']=False
                    if state=='missing':cfg.pop(P.POLICY)
                    l=self.lowerer(owner,'probe',cfg=cfg);l.program=variant
                    with self.subTest(expression=expression,state=state),self.assertRaises(T.Unsupported):
                        P.lower(l,node,'foreign')

    def test_clone_shadow_and_wrong_leaf_rejected_before_expression(self):
        for key,node in P.nodes(self.program).items():
            owner,method=key.split('::');l=self.lowerer(owner,method)
            with self.subTest(key=key),self.assertRaises(T.Unsupported):
                P.lower(l,copy.deepcopy(node),'clone')
            for name in ('self','opponent','removeDam','damReduction','CoreDamageSource'):
                l=self.lowerer(owner,method);l.locals[name]='i64'
                with self.subTest(key=key,shadow=name),self.assertRaises(T.Unsupported):P.lower(l,node,'shadow')
            l=self.lowerer(owner,method,leaf=P.KATANA if owner==P.STONE else P.STONE)
            with self.assertRaises(T.Unsupported):P.lower(l,node,'leaf')

    def test_unrelated_call_is_ignored_and_actual_purge_write_order_retained(self):
        l=self.lowerer(P.STONE,'onPrepare')
        node=self.program.method(P.STONE,'onPrepare')[1].body[0].expr
        self.assertIsNone(P.lower(l,node,'unrelated'))
        atoms=(Path(__file__).parent/'combat_tail_atoms.inc').read_text(encoding='utf8')
        body=atoms.split('void rule_combat_tail_purge_damage',1)[1]
        starts=[body.index('item.'+name+'=')for name in ('removable_damage','bonus_min_damage','bonus_max_damage')]
        self.assertEqual(starts,sorted(starts))
        self.assertEqual(body.count('rule_log_snapshot_tooltip('),2)
        self.assertIn('visuals.next_item_label_position(s,receiver,label_point)',body)
        self.assertIn('volatile F64 label_x=label_point.x,label_y=label_point.y',body)

if __name__=='__main__':unittest.main()
