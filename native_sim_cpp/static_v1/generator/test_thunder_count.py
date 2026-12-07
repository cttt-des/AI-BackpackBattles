"""Exact Source/IR guards only;no whole470 or generic Dict-index admission."""
import copy,json,sys,unittest
from unittest import mock
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import thunder_count_policy as P
from source_identifier_projection import cpp_function

class ThunderCountTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=globals().get('_PROGRAM')or F.load_program()
        cls.main=json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        cls.fragment=globals().get('_FRAGMENT')or P.make_fragment(cls.program,cls.main)

    def config(self):
        c=copy.deepcopy(self.main);c[P.POLICY]=copy.deepcopy(self.fragment[P.POLICY]);return c

    def lowerer(self,method):
        return SimpleNamespace(owner=P.OWNER,leaf=P.OWNER,current_method=method,locals={},
          program=self.program,contract=self.config(),session=SimpleNamespace(host_calls=set()),
          require_phase=lambda *a:None)

    def test_roundtrip_manifest_fresh_rebind_and_no_general_read(self):
        c=json.loads(json.dumps(self.config()));P.validate(self.program,c)
        self.assertFalse(c[P.POLICY]['totality'])
        manifest=P.field_manifest(self.program)
        self.assertEqual(manifest['family'],'item_index_dict')
        self.assertEqual(set(manifest['writers']),{P.OWNER+'::onPrepare'})
        self.assertEqual(set(manifest['uses']),{P.OWNER+'::'+m for m in ('onPrepare','onDealtDamage','onBuffEnded')})
        self.assertEqual(P.field_policy(self.program,c,{P.OWNER}),{P.FIELD:manifest})
        self.assertEqual(P.field_policy(self.program,c,{P.CORE}),{})
        self.assertNotIn('calls',self.fragment)
        self.assertNotIn(P.FIELD,self.main['fields'])
        node=P.nodes(self.program)['onBuffEnded'].args[0].right
        self.assertIsNone(P.lower(self.lowerer('onBuffEnded'),node,'ordinary_index'))
        # Storage factory already belongs to old ItemIndexDict;no new family.
        self.assertEqual(T.DICT_FACTORIES[P.FAMILY],'rule_item_index_dict_empty')
        self.assertIn('no IndexExpr hook',self.fragment['integration']['prehook'])

    def test_actual_private_producer(self):
        n=P.nodes(self.program)['producer'];l=self.lowerer('onPrepare')
        l.expr=lambda *a:(_ for _ in ()).throw(AssertionError('literal enum must not become general value transport'))
        value=P.lower(l,n,'actual')
        self.assertEqual((value.type,value.data['key']),(P.FAMILY,'projection::thunder_count'))
        self.assertEqual([v.type for v in value.children],['item'])

    def test_actual_complete_calls_preserve_argument_order_and_tags(self):
        for method in ('onDealtDamage','onBuffEnded'):
            n=P.nodes(self.program)[method];l=self.lowerer(method);l.locals={'item':'item'}
            values=[T.Value('f64','field',data=P.OWNER+'::buffSpeed'),T.Value(P.FAMILY,'field',data=P.FIELD),
                    T.Value('item','local',data='item'),T.Value('item','local',data='item')]
            seen=[]
            def expr(node,path):seen.append(node);return values[len(seen)-1]
            l.expr=expr;v=P.lower(l,n,'actual')
            self.assertEqual(seen,[n.args[0].left,n.args[0].right.recv,n.args[0].right.key,n.callee.recv])
            self.assertEqual(v.children,values);self.assertEqual(T.evaluation_indices(v),[0,1,2,3])
            self.assertIn('<'+('true'if method=='onBuffEnded'else'false')+'>',v.data['binding']['cpp'])

    def test_foreign_clone_shadow_off_missing_wrong_tags(self):
        for key,method in [('producer','onPrepare'),('onDealtDamage','onDealtDamage'),('onBuffEnded','onBuffEnded')]:
            actual=P.nodes(self.program)[key]
            for mode in ('owner','leaf','method','clone','shadow','off','missing','tag'):
                l=self.lowerer(method);l.locals={'item':'item'}if key!='producer'else{};node=actual
                l.expr=lambda *a:(_ for _ in ()).throw(AssertionError('unexpected expression evaluation'))
                if mode=='owner':l.owner=P.CORE
                elif mode=='leaf':l.leaf=P.CORE
                elif mode=='method':l.current_method='_readyInit'
                elif mode=='clone':node=copy.deepcopy(actual)
                elif mode=='shadow':l.locals['lightningMultiplicity']='item_index_dict'
                elif mode=='off':l.contract[P.POLICY]['enabled']=False
                elif mode=='missing':l.contract.pop(P.POLICY)
                elif key=='producer':
                    node=copy.deepcopy(actual);node.args=[]
                else:l.expr=lambda *a:T.Value('i64','literal',data=0)
                with self.subTest(key=key,mode=mode),self.assertRaises(T.Unsupported):P.lower(l,node,'guard')
        ordinary=copy.deepcopy(P.nodes(self.program)['onDealtDamage']);ordinary.args=[ordinary.args[0].left]
        self.assertIsNone(P.lower(self.lowerer('other'),ordinary,'ordinary_add'))

    def test_source_ast_identity_binding_and_trace_fail_closed(self):
        for mode in ('source','ast','tree','field','binding','trace','flag','manifest'):
            p=self.program;c=self.config()
            if mode=='source':p=copy.copy(p);p.sources=dict(p.sources);p.sources[P.OWNER]+='\n#drift\n'
            elif mode=='ast':
                p=copy.copy(p);p.classes=dict(p.classes);p.classes[P.OWNER]=copy.deepcopy(p.classes[P.OWNER]);p.classes[P.OWNER].decl.funcs[0].body=[]
            elif mode=='tree':p=copy.copy(p);p.by_tree=copy.deepcopy(p.by_tree);p.by_tree['gd_core']['CoreConst']=P.OWNER
            elif mode=='field':c['fields'][P.CORE+'::speedScale']['cpp']='h.fake()'
            elif mode=='binding':c['calls']['item::reduceSpeed'][0]['cpp']='h.skip()'
            elif mode=='trace':c['source_dead_diagnostics']['enabled']=False
            elif mode=='flag':c['fields']['gd_core/CoreRng.gd::oracle_trace']={'type':'bool','cpp':'true'}
            else:c[P.POLICY]['field']['family']='float_dict'
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.validate(p,c)

    def test_remake_cannot_authorize_own_host_or_entry_remap(self):
        for mode in ('field','qualified','alias','entry','producer_api','index_api'):
            c=self.config()
            if mode=='field':c['fields'][P.FIELD]={'type':P.FAMILY,'cpp':'h.fake()'}
            elif mode=='qualified':c['calls'][P.OWNER+'::onPrepare']={'args':[],'result':'void','cpp':'h.skip()'}
            elif mode=='alias':c['literal_methods']['item::foreign']={'source_method':P.OWNER+'::onBuffEnded','cpp':'h.skip()'}
            elif mode=='entry':c['entry_points']['onPrepare']['method']='onBuffEnded'
            elif mode=='producer_api':c['calls'][P.CORE+'::'+P.METHOD]={'args':['i64'],'result':P.FAMILY,'cpp':'h.fake()'}
            else:c['calls'][P.FAMILY+'::get']={'args':['item'],'result':'i64','cpp':'0'}
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.make_policy(self.program,c)

    def test_atom_exact_missing_branch_and_cold_counterexample_plan(self):
        text=Path(__file__).with_name('thunder_count_atoms.inc').read_text(encoding='utf-8')
        self.assertIn('geometry::cached_points(s,self,3)',text)
        self.assertNotIn('rule_can_affect',text)
        self.assertNotIn('item.affected[',text)
        self.assertIn('speed_scale=F64{0.0}',text)
        missing=text.split('} else {',1)[1]
        self.assertNotIn('numeric::mul',missing);self.assertNotIn('rule_scalar_reduce_speed',missing)
        self.assertNotIn('stop(',text)
        self.assertIn('volatile F64 evaluated=numeric::mul(scale,count.value)',text)
        self.assertEqual([x['kind']for x in P.cold_plan()['placement_order']],[470,516,516])

    def test_component_production_slices_are_exact(self):
        path=Path(__file__).parents[1]/'tests/thunder_count_tests.cpp'
        component=path.read_text(encoding='utf-8')
        for source,marker in P.COMPONENT_SLICES:
            with self.subTest(marker=marker):self.assertIn(cpp_function(source,marker),component)
        self.assertIn('Scalar-domain projection',component)
        self.assertIn('actual legal CABI has no overlap rejection',component)

    def test_new_virtual_override_and_effectful_receiver_are_rejected(self):
        p=copy.copy(self.program);p.classes=dict(p.classes)
        foreign='gd_core_items/Foreign.gd';i=copy.deepcopy(p.classes[P.OWNER]);i.source=foreign
        fn=copy.deepcopy(i.decl.funcs[0]);fn.name='addSpeed';i.decl.funcs=[fn];p.classes[foreign]=i
        with self.assertRaises(T.Unsupported):P.make_policy(p,self.config())
        n=P.nodes(self.program)['onBuffEnded'];l=self.lowerer('onBuffEnded');l.locals={'item':'item'}
        values=iter([T.Value('f64','field',data=P.OWNER+'::buffSpeed'),T.Value(P.FAMILY,'field',data=P.FIELD),
                     T.Value('item','local',data='item'),T.Value('item','call',[],{})])
        l.expr=lambda *a:next(values)
        with self.assertRaises(T.Unsupported):P.lower(l,n,'effectful')

    def test_frozen_cpp_cannot_be_remade(self):
        original=Path.read_bytes
        def read(path):
            value=original(path)
            return value+b'\n//drift\n' if path.name=='shard_13.cpp'else value
        with mock.patch.object(Path,'read_bytes',read),self.assertRaises(T.Unsupported):
            P.make_policy(self.program,self.config())

if __name__=='__main__':unittest.main()
