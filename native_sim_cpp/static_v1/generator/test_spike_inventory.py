"""Narrow Source/contract/lowering tests;one injected or cached Program."""
import copy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import spike_inventory_policy as P

class SpikeInventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=globals().get('_PROGRAM')or F.load_program()
        cls.main=json.loads((Path(__file__).parent/'host_contract.json').read_bytes())
        cls.fragment=globals().get('_FRAGMENT')or P.make_fragment(cls.program,cls.main)

    def config(self):
        c=copy.deepcopy(self.main)
        c['calls'].update(copy.deepcopy(self.fragment['calls']))
        c[P.POLICY]=copy.deepcopy(self.fragment[P.POLICY]);return c

    def test_real_roundtrip_and_numeric_producers(self):
        c=json.loads(json.dumps(self.config()));P.validate(self.program,c)
        self.assertEqual(P.make_policy(self.program,c),c[P.POLICY])
        n=P.nodes(self.program)[P.THORN]
        self.assertEqual(F.symbol_path(n.args[0].left.callee),'getChance')
        self.assertEqual(F.symbol_path(n.args[0].right.callee),'getNumAffectedItems')
        self.assertEqual(P.PRODUCERS[P.CORE+'::getChance']['result'],'f64')
        self.assertEqual(P.PRODUCERS[P.CORE+'::getNumAffectedItems'][0]['result'],'i64')
        self.assertEqual(P.BINDINGS['inventory::changeBuffAmplification_allItems']['args'],['i64','f64'])

    def test_complete_source_and_mro_drift(self):
        for owner in P.SOURCES:
            p=copy.copy(self.program);p.sources=dict(p.sources);p.sources[owner]+='\n#different bytes\n'
            with self.subTest(owner=owner),self.assertRaises(T.Unsupported):P.validate(p,self.config())
        p=copy.copy(self.program);p.by_name=dict(p.by_name);p.by_name['CoreGrid']=P.CORE
        with self.assertRaises(T.Unsupported):P.make_policy(p,self.config())
        p=copy.copy(self.program);p.lineage=lambda key:[key,P.CORE]
        with self.assertRaises(T.Unsupported):P.make_policy(p,self.config())

    def test_off_missing_producer_binding_and_inventory_slot(self):
        for mode in ('missing','off','counter_float','chance_int','slot','primitive','cpp'):
            c=self.config()
            if mode=='missing':c.pop(P.POLICY)
            elif mode=='off':c[P.POLICY]['enabled']=False
            elif mode=='counter_float':c['calls'][P.CORE+'::getNumAffectedItems'][0]['result']='f64'
            elif mode=='chance_int':c['calls'][P.CORE+'::getChance']['result']='i64'
            elif mode=='slot':c['fields'][P.CORE+'::inventory']['cpp']='h.foreign_inventory()'
            elif mode=='primitive':c['calls']['item::changeAmplificiationChancePercent']['cpp']='h.fake()'
            else:c['calls']['character::changeSpikesCritChancePercent']['cpp']='h.fake()'
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.validate(self.program,c)

    def test_heat_ordinal_drift_cannot_be_remade(self):
        p=copy.copy(self.program);p.sources=dict(p.sources)
        self.assertIn('Heat = 107',p.sources[P.CONST])
        p.sources[P.CONST]=p.sources[P.CONST].replace('Heat = 107','Heat = 106')
        with self.assertRaises(T.Unsupported):P.make_policy(p,self.config())

    def test_remake_cannot_authorize_host_aliases(self):
        for o in (P.THORN,P.SOLAR):
            for field in self.program.classes[o].decl.vars:
                c=self.config();c['fields'][o+'::'+field.name]={'type':'f64','cpp':'h.fake()'}
                with self.subTest(field=field.name),self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
        for key in (P.CHAR+'::spikeDamageSource',P.SOURCE+'::critChancePercent',P.CORE+'::buffAmplificationChances'):
            c=self.config();c['fields'][key]={'type':'f64','cpp':'0.0'}
            with self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
        for section in ('calls','entries','entry_points','literal_methods','helper_signatures'):
            c=self.config();c.setdefault(section,{})['item::foreign']={'source_method':P.SOLAR+'::onPrepare','args':[],'result':'void','cpp':'h.fake()'}
            with self.subTest(section=section),self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
        c=self.config();c['literal_methods']['item::fakeChance']={'source_method':P.CORE+'::getChance',
          'args':[],'result':'f64','cpp':'h.foreign_chance()'}
        with self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
        c=self.config();c['literal_methods']['item::fakeChance']={'owner':P.CORE,'method':'getChance',
          'args':[],'result':'f64','cpp':'h.foreign_chance()'}
        with self.assertRaises(T.Unsupported):P.make_policy(self.program,c)

    def test_new_override_and_foreign_private_observer_reject(self):
        p=copy.copy(self.program);p.classes=dict(p.classes)
        foreign='gd_core_items/Foreign.gd';info=copy.deepcopy(p.classes[P.THORN])
        info.source=foreign;info.decl.funcs=[copy.deepcopy(p.method(P.GRID,'getItemsAndGems')[1])]
        p.classes[foreign]=info
        with self.assertRaises(T.Unsupported):P.make_policy(p,self.config())
        p=copy.copy(self.program);p.classes=dict(p.classes);info=copy.deepcopy(p.classes[P.SOLAR])
        # Add a foreign access AST without changing the authenticated target
        # files:the full observer inventory independently rejects it.
        fn=copy.deepcopy(p.method(P.SOLAR,'getData')[1])
        fn.name='foreignObserver';fn.body[0].expr=p.parser.AttrExpr(p.parser.IdentExpr('item'),'spikeDamageSource')
        info.decl.funcs.append(fn);p.classes[P.SOLAR]=info
        with self.assertRaises(T.Unsupported):P.make_policy(p,self.config())

    def lowerer(self,leaf):
        return SimpleNamespace(owner=leaf,leaf=leaf,current_method='onPrepare',locals={},
          program=self.program,contract=self.config(),session=SimpleNamespace(host_calls=set()),
          require_phase=lambda binding,path:None)

    def test_actual_node_lowering_keeps_receiver_argument_order_and_tags(self):
        # Only the surrounding Lowerer expression service is supplied;not a
        # generated target/leaf or Runtime behavior proof.
        for leaf in (P.THORN,P.SOLAR):
            node=P.nodes(self.program)[leaf];l=self.lowerer(leaf);seen=[]
            recv=T.Value('character'if leaf==P.THORN else'inventory','local',data='receiver')
            mul=T.Value('f64','binary',[T.Value('f64','local',data='chance'),T.Value('i64','local',data='count')],'*')
            values=[recv,mul]if leaf==P.THORN else[recv,T.Value('i64','literal',data=107),T.Value('f64','local',data='chance2')]
            def expr(n,path):seen.append(n);return values[len(seen)-1]
            l.expr=expr;v=P.lower(l,node,'actual')
            self.assertEqual(seen,[node.callee.recv,*node.args]);self.assertEqual(v.children,values)
            self.assertEqual(T.evaluation_indices(v),list(range(1,len(values)))+[0])
            if leaf==P.THORN:self.assertEqual([x.type for x in v.children[1].children],['f64','i64'])

    def test_foreign_self_super_clone_shadow_and_off_reject_before_eval(self):
        for leaf in (P.THORN,P.SOLAR):
            actual=P.nodes(self.program)[leaf]
            for mode in ('foreign','method','clone','shadow','missing','off','tag'):
                l=self.lowerer(leaf);node=actual
                l.expr=lambda *a:(_ for _ in ()).throw(AssertionError('unexpected expression evaluation'))
                if mode=='foreign':l.owner=l.leaf=P.CORE
                elif mode=='method':l.current_method='_readyInit'
                elif mode=='clone':node=copy.deepcopy(actual)
                elif mode=='shadow':l.locals['inventory']='inventory'
                elif mode=='missing':l.contract.pop(P.POLICY)
                elif mode=='off':l.contract[P.POLICY]['enabled']=False
                else:
                    seq=iter([T.Value('character'if leaf==P.THORN else'inventory','local'),T.Value('i64','literal',data=107),T.Value('i64','literal',data=1)])
                    l.expr=lambda *a:next(seq)
                with self.subTest(leaf=leaf,mode=mode),self.assertRaises(T.Unsupported):P.lower(l,node,'guard')
            bare=copy.deepcopy(actual);bare.callee=copy.deepcopy(actual.args[0]);bare.callee=self.program.parser.IdentExpr(actual.callee.attr)
            with self.assertRaises(T.Unsupported):P.lower(self.lowerer(leaf),bare,'bare')
            self_call=copy.deepcopy(actual);self_call.callee.recv=self.program.parser.IdentExpr('self')
            with self.assertRaises(T.Unsupported):P.lower(self.lowerer(leaf),self_call,'self')
            super_call=copy.deepcopy(self.program.method(leaf,'_readyInit')[1].body[0].expr)
            super_call.method=actual.callee.attr
            with self.assertRaises(T.Unsupported):P.lower(self.lowerer(leaf),super_call,'super')
        self.assertIsNone(P.lower(self.lowerer(P.THORN),P.nodes(self.program)[P.THORN].args[0].left,'ordinary'))

    def test_atoms_reuse_real_snapshot_and_scalar_update(self):
        text=(Path(__file__).parent/'spike_inventory_atoms.inc').read_text(encoding='utf8')
        self.assertEqual(text.count('rule_inventory_items_and_gems(inventory)'),1)
        self.assertIn('const auto length=items.size()',text)
        self.assertIn('rule_item_single_amplification(items[index],buff_type,chance)',text)
        self.assertIn('numeric::add(chance,amount)',text)
        self.assertNotIn('clamp(',text);self.assertNotIn('Float',P.BINDINGS['character::changeSpikesCritChancePercent']['cpp'])

if __name__=='__main__':unittest.main()
