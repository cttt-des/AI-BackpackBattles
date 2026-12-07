"""Real IR lifecycle proof: no Source-Null default or generated body rewrite."""
import copy,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F,compile_rules as C,state_layout as S,typed_pass as T
import late_scalar_tail_policy as P

class LateScalarTailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=F.load_program()
        cls.cfg=json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        cls.cfg[P.SECTION]=P.make_policy(cls.program,cls.cfg)
        cls.compilers={}
        for leaf in P.FIELDS:
            co=C.Compiler(cls.program,copy.deepcopy(cls.cfg),automatic_scalar_state=True)
            co.entry(leaf,'_readyInit');co.entry(leaf,'onPrepare');co.entry(leaf,P.READERS[leaf])
            cls.compilers[leaf]=co

    def inputs(self,leaf):
        co=self.compilers[leaf]
        return P.proof_inputs(self.program,self.cfg,leaf,co.entry(leaf,'_readyInit'),co.order,
            lambda name:co.entry(leaf,name),prepare=co.entry(leaf,'onPrepare'),
            callbacks={r['method_id']:r for r in co.callback_order if r['leaf']==leaf})

    def check(self,leaf,pi,prepare=None):
        return S.prove_ready(self.compilers[leaf].scalar_plans[leaf],leaf,pi.ready,pi.methods,
            pi.resolve_entry,callbacks=pi.callbacks,prepare=pi.prepare if prepare is None else prepare,
            deferred_fields=pi.deferred_fields)

    def test_real_prepare_proves_both_without_runtime_defaults(self):
        for leaf,field in P.FIELDS.items():
            with self.subTest(leaf=leaf):
                co=self.compilers[leaf];before=F.serialize(co.order);pi=self.inputs(leaf)
                proofs=self.check(leaf,pi)
                self.assertIn(leaf+'::'+field+'#initialized_before_read',proofs)
                self.assertEqual(co.scalar_plans[leaf].fields[leaf+'::'+field].initial_kind,'Null')
                self.assertIsNone(co.scalar_plans[leaf].fields[leaf+'::'+field].initial_value)
                self.assertEqual(F.serialize(co.order),before)
                self.assertFalse(pi.audit['runtime_initialization_added'])

    def test_early_real_reader_is_rejected_before_prepare_provider(self):
        for leaf in P.FIELDS:
            with self.subTest(leaf=leaf):
                pi=self.inputs(leaf)
                field=self.compilers[leaf].scalar_plans[leaf]._bindings(leaf)[leaf+'::'+P.FIELDS[leaf]]
                early=copy.deepcopy(pi.prepare)
                early['body'].insert(0,{'op':'eval','value':T.Value(field['type'],'field',data=leaf+'::'+P.FIELDS[leaf])})
                with self.assertRaisesRegex(T.Unsupported,'source Null before assignment'):
                    self.check(leaf,pi,early)

    def test_source_binding_host_alias_and_boundary_drift_rejected(self):
        for mode in ('source','ast','getter','query','field','alias','boundary','outer_prepare','outer_entry'):
            program=self.program;cfg=copy.deepcopy(self.cfg)
            if mode=='source':
                program=copy.copy(program);program.sources=dict(program.sources);program.sources[P.EVER]+='\n# drift\n'
            elif mode=='ast':cfg[P.SECTION]['leaves'][P.EVER]['complete_leaf_ast_sha256']='0'*64
            elif mode=='getter':cfg['calls'][P.OWNED]['cpp']='h.unproved({self})'
            elif mode=='query':cfg['calls']['gd_core_items/Item.gd::countAllInInventoryOfType']['cpp']='h.unproved({self})'
            elif mode=='field':cfg['fields'][P.EVER+'::numFlames']={'type':'i64','cpp':'h.zero()'}
            elif mode=='alias':cfg.setdefault('literal_methods',{})['forged']={'owner':P.EVER,'method':'onPrepare','cpp':'h.skip()'}
            elif mode=='outer_prepare':
                cfg['calls'][P.CORE+'::prepare']['cpp']='h.skip({self})'
                with self.assertRaises(T.Unsupported):P.make_policy(program,cfg)
            elif mode=='outer_entry':
                cfg['entry_points']['prepare']['method']='onPrepare'
                with self.assertRaises(T.Unsupported):P.make_policy(program,cfg)
            else:cfg[P.SECTION]['functions'].pop()
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.authenticate(program,cfg,P.EVER)

if __name__=='__main__':unittest.main()
