"""Source-only Pumpkin projection proof;no integrated target/Native claim."""
import copy,json,sys,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import pumpkin_descriptor_policy as P

class PumpkinDescriptorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=globals().get('_PROGRAM')or F.load_program()
        cls.main=json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        cls.proof=P.make_policy(cls.program,cls.main)
    def cfg(self):
        c=copy.deepcopy(self.main);c[P.POLICY]=copy.deepcopy(self.proof);return c
    def lowerer(self,cfg=None):
        c=self.cfg()if cfg is None else cfg
        return SimpleNamespace(program=self.program,owner=P.OWNER,leaf=P.OWNER,
          current_method='onPrepare',locals={},contract=c,session=SimpleNamespace(contract=c))

    def test_roundtrip_exact_write_and_remaining_real_business(self):
        cfg=json.loads(json.dumps(self.cfg()));node=P.validate(self.program,cfg)
        self.assertTrue(cfg[P.POLICY]['not_idempotent'])
        self.assertEqual(cfg[P.POLICY]['Source_initial_tag'],'Null')
        self.assertEqual(cfg[P.POLICY]['Source_written_tag'],['Int',15])
        fn=self.program.method(P.OWNER,'onPrepare')[1];before=P.digest(fn.body[1])
        l=self.lowerer(cfg)
        self.assertTrue(P.skip_statement(l,node,'$.body[0]'))
        self.assertFalse(P.skip_statement(l,fn.body[1],'$.body[1]'))
        self.assertEqual(P.digest(fn.body[1]),before)
        self.assertEqual(F.symbol_path(fn.body[1].expr.callee),'connectForCombat')
        self.assertEqual(fn.body[1].expr.args[1].val,'fatigue_start')
        self.assertEqual(fn.body[1].expr.args[2].val,'onFatigueStarted')
        self.assertEqual(P.digest(self.program.classes[P.OWNER].decl),P.CLASSES[P.OWNER][1])
        self.assertEqual(len(cfg[P.POLICY]['read_write_inventory']),6)

    def test_scope_off_missing_clone_shadow_path_and_auto_overlay(self):
        node=P.nodes(self.program)[0]
        for mode in ('off','missing','clone','foreign','leaf','method','path','descriptor','ActivationAni'):
            c=self.cfg();l=self.lowerer(c);selected=node;path='$.body[0]'
            if mode=='off':c[P.POLICY]['enabled']=False
            elif mode=='missing':c.pop(P.POLICY)
            elif mode=='clone':selected=copy.deepcopy(node)
            elif mode=='foreign':l.owner=l.leaf=P.LEGACY
            elif mode=='leaf':l.leaf=P.FOOD
            elif mode=='method':l.current_method='_readyInit'
            elif mode=='path':path='$.body[1]'
            else:l.locals[mode]='item'
            if mode in ('off','missing','foreign'):self.assertFalse(P.skip_statement(l,selected,path))
            else:
                with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.skip_statement(l,selected,path)
        l=self.lowerer();l.contract=copy.deepcopy(l.contract)
        l.contract['fields'][P.OWNER+'::heat']={'type':'i64','cpp':'h.generated_slot()'}
        self.assertTrue(P.skip_statement(l,node,'$.body[0]')) # immutable session Main,not autooverlay

    def test_Source_read_write_enum_and_reflection_drift_cannot_remake(self):
        for mode in ('value','operator','newread','reader','Source','resolve'):
            p=copy.copy(self.program);p.classes=dict(p.classes)
            info=copy.deepcopy(p.classes[P.OWNER]);p.classes[P.OWNER]=info
            fn=next(f for f in info.decl.funcs if f.name=='onPrepare')
            if mode=='value':fn.body[0].val=p.parser.LitExpr('int',0)
            elif mode=='operator':fn.body[0].op='+='
            elif mode=='newread':fn.body.append(p.parser.ExprStmt(p.parser.AttrExpr(p.parser.IdentExpr('descriptor'),'activationAni')))
            elif mode=='reader':
                owner='gd_core_items/Exclusive/Coil.gd';other=copy.deepcopy(p.classes[owner]);p.classes[owner]=other
                other.decl.funcs[0].body.append(p.parser.ExprStmt(p.parser.AttrExpr(p.parser.IdentExpr('descriptor'),'activationAni')))
            elif mode=='Source':p.sources=dict(p.sources);p.sources[P.CORE]+='\n#changed\n'
            else:p.by_tree=copy.deepcopy(p.by_tree);p.by_tree['gd_core_items']['Pumpkin']=P.LEGACY
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.make_policy(p,self.cfg())

    def test_Host_alias_entry_descriptor_and_animation_bridges_reject(self):
        for section in ('calls','literal_methods','literal_calls','helper_signatures','static_calls','entries','attributes','fields'):
            for form in ('qualified','source_method','owner','list'):
                c=self.cfg();key=P.OWNER+'::onPrepare';row={'args':[],'result':'void','cpp':'h.fake()'}
                if form=='source_method':key='foreign';row['source_method']=P.OWNER+'::onPrepare'
                elif form=='owner':key='foreign';row.update(owner=P.OWNER,method='onPrepare')
                elif form=='list':key='foreign';row['source_method']=P.OWNER+'::onPrepare';row=[row]
                c.setdefault(section,{})[key]=row
                with self.subTest(section=section,form=form),self.assertRaises(T.Unsupported):P.guard_contract(c)
        for mode in ('field','entry','getter','setter','bridge','readerAlias','trait'):
            c=self.cfg()
            if mode=='field':c['fields'][P.OWNER+'::normalTexture']={'type':'i64','cpp':'0'}
            elif mode=='entry':c['entry_points']['onPrepare']['method']='onFatigueStarted'
            elif mode=='getter':c['attributes']['descriptor::activationAni']={'type':'i64','cpp':'15'}
            elif mode=='setter':c['calls']['descriptor::set']={'args':[],'result':'void','cpp':'h.set()'}
            elif mode=='bridge':c['calls'][P.ITEM+'::playActivationAnimation']['cpp']='h.fake()'
            elif mode=='readerAlias':c['literal_methods']['item::playActivationAnimation']={'source_method':P.ITEM+'::playActivationAnimation','args':[],'result':'void','cpp':'h.fake()'}
            else:c['calls']['descriptor::isNeutral']['cpp']='h.expose_animation()'
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
        # Missing/off must not turn a reserved Source Hoststub into authorization.
        for mode in ('off','missing'):
            c=self.cfg()
            if mode=='off':c[P.POLICY]['enabled']=False
            else:c.pop(P.POLICY)
            c['calls'][P.OWNER+'::onPrepare']={'args':[],'result':'void','cpp':'h.skip()'}
            with self.assertRaises(T.Unsupported):P.guard_contract(c)

    def test_frozen_domain_and_full_proof_cannot_be_remade(self):
        original=Path.read_bytes
        for suffix in ('activation_animation_atoms.inc','native_scalar_equal.hpp','assembly_schema.hpp'):
            def changed(path):
                raw=original(path);return raw+b'\n//drift\n'if path.name==suffix else raw
            with patch.object(Path,'read_bytes',changed),self.assertRaises(T.Unsupported):P.make_policy(self.program,self.cfg())
        c=self.cfg();c[P.POLICY]['Source_written_tag']=['Int',0]
        with self.assertRaises(T.Unsupported):P.validate(self.program,c)

    def test_reader_owner_method_and_Data_factory_alias_cannot_bypass(self):
        for owner,method in [(P.ITEM,'playActivationAnimation'),(P.ITEM,'resetSprite'),(P.DATA,'fromDict')]:
            c=self.cfg();c['literal_calls']['getP']={'owner':owner,'method':method,
              'args':['i64'],'result':'f64','cpp':'h.observe_descriptor()'}
            with self.subTest(owner=owner,method=method),self.assertRaises(T.Unsupported):P.guard_contract(c)

    def test_factory_parser_reference_identity_fixed(self):
        for key in P.REFERENCE:
            p=copy.copy(self.program);p.identities=dict(p.identities);p.identities[key]='0'*64
            with self.subTest(key=key),self.assertRaises(T.Unsupported):P.make_policy(p,self.cfg())

if __name__=='__main__':unittest.main()
