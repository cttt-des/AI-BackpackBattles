"""Private195 field proof tests;no target/Native or planner integration claim."""
import copy,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import fullbody_truth_policy as P

class FullbodyTruthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=globals().get('_PROGRAM')or F.load_program()
        cls.main=json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        cls.proof=P.make_policy(cls.program,cls.main)

    def cfg(self):
        c=copy.deepcopy(self.main);c[P.POLICY]=copy.deepcopy(self.proof);return c

    def test_exact_private_truth_initializer_and_roundtrip(self):
        c=json.loads(json.dumps(self.cfg()));P.validate(self.program,c)
        value=P.initializer(self.program,c,P.FIELD,'bool')
        self.assertEqual((value.type,value.op,value.data),('bool','literal',False))
        self.assertEqual(c[P.POLICY]['Source_initial_kind'],'Null')
        self.assertEqual(c[P.POLICY]['initial_kind'],'NullProjectedToBoolTruth')
        facts=P.nodes(self.program)
        self.assertEqual(len(facts['writers']),3)
        self.assertEqual(facts['truth_read'][:2],['onPrepare','$[1].branches[0][0]'])
        # Pure finite quotient proof:the original only observes native truth.
        q=lambda value:False if value is None else value
        for initial in (None,False,True):
            physical=q(initial)
            for write in (False,True,False):
                self.assertIs(physical,q(initial))
                initial,physical=write,write
                self.assertIs(physical,q(initial))
        # Unrelated Source Null fields do NOT inherit this projection.
        self.assertIsNone(P.initializer(self.program,{},P.OWNER+'::blockAmp','bool'))
        self.assertIsNone(P.initializer(self.program,{},'foreign::active','bool'))

    def test_missing_off_drift_and_wrong_type_fail_closed(self):
        for mode in ('missing','off','physical','field','type'):
            c=self.cfg();typ='bool'
            if mode=='missing':c.pop(P.POLICY)
            elif mode=='off':c[P.POLICY]['enabled']=False
            elif mode=='physical':c[P.POLICY]['physical_initializer']=True
            elif mode=='field':c[P.POLICY]['field']='foreign::active'
            else:typ='i64'
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):
                P.initializer(self.program,c,P.FIELD,typ)

    def test_Source_consumers_and_writers_cannot_be_remade(self):
        for mode in ('return','equality','writeInt','annotation','shadow','foreignAttr','reflection','subclass','MRO'):
            p=copy.copy(self.program);p.classes=dict(p.classes)
            info=copy.deepcopy(p.classes[P.OWNER]);p.classes[P.OWNER]=info
            prepare=next(fn for fn in info.decl.funcs if fn.name=='onPrepare')
            if mode=='return':prepare.body.append(p.parser.ReturnStmt(p.parser.IdentExpr('active')))
            elif mode=='equality':prepare.body[1].branches[0]=(p.parser.BinExpr('==',p.parser.IdentExpr('active'),p.parser.LitExpr('null',None)),prepare.body[1].branches[0][1])
            elif mode=='writeInt':next(fn for fn in info.decl.funcs if fn.name=='onRemoveFromInventory').body[0].val=p.parser.LitExpr('int',0)
            elif mode=='annotation':info.decl.vars[0].type_ann='bool'
            elif mode=='shadow':prepare.body.insert(0,p.parser.VarStmt('active',None,p.parser.LitExpr('bool',False)))
            elif mode=='foreignAttr':
                other='gd_core_items/Exclusive/Coil.gd';foreign=copy.deepcopy(p.classes[other]);p.classes[other]=foreign
                foreign.decl.funcs[0].body.append(p.parser.ExprStmt(p.parser.AttrExpr(p.parser.IdentExpr('item'),'active')))
            elif mode=='reflection':prepare.body.append(p.parser.ExprStmt(p.parser.LitExpr('str','active')))
            elif mode=='subclass':
                foreign=copy.deepcopy(info);foreign.base=P.OWNER
                p.classes['gd_core_items/Foreign.gd']=foreign
            else:p.by_name=dict(p.by_name);p.by_name['Item']=P.CORE
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.make_policy(p,self.cfg())

    def test_host_alias_field_and_entry_observers_cannot_be_remade(self):
        methods=['_readyInit','onPrepare','checkItems','onRemoveFromInventory','preTakeDamage']
        for section in ('calls','literal_methods','literal_calls','static_calls','entries','helper_signatures','attributes'):
            for form in ('qualified','source_method','owner_method','list'):
                c=self.cfg();m=methods[0];key=P.OWNER+'::'+m;row={'args':[],'result':'void','cpp':'h.fake()'}
                if form=='source_method':key='foreign';row['source_method']=P.OWNER+'::'+m
                elif form=='owner_method':key='foreign';row.update(owner=P.OWNER,method=m)
                elif form=='list':key='foreign';row['source_method']=P.OWNER+'::'+m;row=[row]
                c.setdefault(section,{})[key]=row
                with self.subTest(section=section,form=form),self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
        for name in ('active','blockAmp','damReduction'):
            c=self.cfg();c['fields'][P.OWNER+'::'+name]={'type':'bool','cpp':'false'}
            with self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
        for mode in ('getter','newEntry','remap','ready','inventory'):
            c=self.cfg()
            if mode=='getter':c['attributes']['item::active']={'type':'bool','cpp':'false'}
            elif mode=='newEntry':c['entry_points']['read_private']={'method':'getData','args':[],'result':'item'}
            elif mode=='remap':c['entry_points']['onPrepare']['method']='checkItems'
            elif mode=='ready':c['calls'][P.CORE+'::_readyInit']['cpp']='h.skip_ready()'
            else:c['fields'][P.CORE+'::inventory']['cpp']='h.fake_inventory()'
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.make_policy(self.program,c)

    def test_frozen_truth_observer_and_Source_identity_cannot_be_remade(self):
        for source in P.SOURCES:
            p=copy.copy(self.program);p.sources=dict(p.sources);p.sources[source]+='\n#changed\n'
            with self.subTest(source=source),self.assertRaises(T.Unsupported):P.make_policy(p,self.cfg())
        original=Path.read_bytes
        for suffix in ('shard_07.cpp','gd_rt.hpp','assembly_schema.hpp','packed_input.hpp'):
            def changed(path):
                data=original(path);return data+b'\n//observer drift\n'if path.name==suffix else data
            with patch.object(Path,'read_bytes',changed),self.assertRaises(T.Unsupported):P.make_policy(self.program,self.cfg())

if __name__=='__main__':unittest.main()
