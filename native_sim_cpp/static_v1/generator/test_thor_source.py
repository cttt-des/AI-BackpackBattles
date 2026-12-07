"""Exact Thor transport tests; inject Root's existing _PROGRAM, no F.load."""
import copy,json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import thor_source_policy as P

class ThorSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if globals().get('_PROGRAM')is None:raise RuntimeError('Inject Root-coordinated existing Program')
        cls.program=_PROGRAM
        cls.main=json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        cls.fragment=globals().get('_FRAGMENT')or P.make_fragment(cls.program,cls.main)

    def cfg(self):
        c=copy.deepcopy(self.main);c[P.POLICY]=copy.deepcopy(self.fragment[P.POLICY]);return c

    def lowerer(self,which,cfg=None):
        c=self.cfg()if cfg is None else cfg;actual=P.nodes(self.program);trace=[];deps=[]
        fields={k:{'type':t,'storage':'rule','cpp':'actual_'+k.rsplit('::',1)[-1],
          'state':'actual_ThorState','member':k.rsplit('::',1)[-1]}
          for k,t in ((P.FIELD,P.FAMILY),(P.AMOUNT,'i64'))}
        l=SimpleNamespace(owner=P.OWNER,leaf=P.OWNER,current_method='_readyInit'if which!='effect'else'onDealtDamage',
          program=self.program,contract=c,locals={}if which!='effect'else{'damageRes':'damage_result','event':'event'},
          used_fields=copy.deepcopy(fields),session=SimpleNamespace(automatic_scalar_state=True,
            scalar_binding=lambda leaf,key:fields[key],require_host_dependencies=lambda *args:deps.append(args)),
          require_phase=lambda *args:None)
        def expr(n,path):
            trace.append(n)
            if n is actual['new']:return P.lower(l,n,P.PATHS['new'])
            name=F.symbol_path(n)
            if name=='self':return T.Value('item','self')
            if name=='CoreDamageSource.Type.Effect':return T.Value('i64','literal',data=2)
            if name=='event':return T.Value('event','local',data='event')
            if name in ('effectDmg','effectDmgSource'):
                key=P.OWNER+'::'+name;return T.Value(fields[key]['type'],'field',data=key)
            raise AssertionError((name,path))
        l.expr=expr
        return l,actual[which],trace,deps

    def test_real_json_roundtrip_exact_nodes_and_private_candidate(self):
        c=json.loads(json.dumps(self.cfg()));P.validate(self.program,c)
        self.assertEqual(P.make_policy(self.program,c),self.fragment[P.POLICY])
        self.assertEqual(P.field_candidate(self.program,c,P.FIELD)['inferred_type'],P.FAMILY)
        self.assertIsNone(P.field_candidate(self.program,c,P.AMOUNT))
        for key in ('calls','fields','static_calls','views','entry_points'):self.assertNotIn(key,self.fragment)
        self.assertEqual(P.EFFECT['dispatches'],['character','opponent'])
        self.assertNotIn('emits_signals',P.EFFECT)
        self.assertEqual(P.INIT['emits_signals'],[])

    def test_original_factory_init_order_and_single_consumer_tags(self):
        l,n,trace,deps=self.lowerer('init');v=P.lower(l,n,P.PATHS['init'])
        self.assertEqual(trace,[*n.args,n.callee.recv])
        self.assertEqual(T.evaluation_indices(v),[1,2,3,0])
        self.assertEqual(v.type,P.FAMILY);self.assertEqual(v.children[0].data['binding'],P.NEW)
        self.assertEqual(v.data['binding'],P.INIT)
        l,n,trace,deps=self.lowerer('effect');v=P.lower(l,n,P.PATHS['effect'])
        self.assertEqual(trace,n.args);self.assertEqual(v.type,'damage_result')
        self.assertEqual([x.type for x in v.children],['i64','event',P.FAMILY])
        self.assertEqual(v.data['binding'],P.EFFECT)
        self.assertEqual(deps[0][0],P.OWNER)

    def test_missing_off_clone_scope_shadow_and_field_binding_reject(self):
        for which in ('new','init','effect'):
            for mode in ('missing','off','clone','owner','leaf','method','path','shadow','proof'):
                c=self.cfg();l,n,_,_=self.lowerer(which,c);path=P.PATHS[which]
                if mode=='missing':c.pop(P.POLICY)
                elif mode=='off':c[P.POLICY]['enabled']=False
                elif mode=='clone':n=copy.deepcopy(n)
                elif mode=='owner':l.owner=P.CORE
                elif mode=='leaf':l.leaf=P.ITEM
                elif mode=='method':l.current_method='onPrepare'
                elif mode=='path':path='foreign'
                elif mode=='shadow':l.locals['CoreDamageSource']='item'
                else:c[P.POLICY]['nodes']['ready']='wrong'
                with self.subTest(which=which,mode=mode),self.assertRaises(T.Unsupported):P.lower(l,n,path)
        for field in (P.AMOUNT,P.FIELD):
            l,n,_,_=self.lowerer('effect');l.used_fields[field]['cpp']='h.foreign()'
            with self.assertRaises(T.Unsupported):P.lower(l,n,P.PATHS['effect'])
        for bad_type in ('bool','f64','null','damage_source'):
            l,n,_,_=self.lowerer('effect');original=l.expr
            def expr(a,path):return T.Value(bad_type,'literal',data=0)if a is n.args[2]else original(a,path)
            l.expr=expr
            with self.subTest(tag=bad_type),self.assertRaises(T.Unsupported):P.lower(l,n,P.PATHS['effect'])

    def test_factory_exception_only_original_node_and_ready_owner(self):
        c=self.cfg();actual=P.nodes(self.program);compiler=SimpleNamespace(program=self.program,contract=c)
        self.assertTrue(P.authorize_factory(compiler,P.OWNER,actual['ready'],P.OWNER+'::_readyInit',[],actual['new']))
        self.assertFalse(P.authorize_factory(compiler,P.WEAPON,actual['ready'],P.WEAPON+'::_readyInit',[],actual['new']))
        for fn,args,node in ((copy.deepcopy(actual['ready']),[],actual['new']),
          (actual['ready'],['item'],actual['new']),(actual['ready'],[],copy.deepcopy(actual['new']))):
            with self.assertRaises(T.Unsupported):P.authorize_factory(compiler,P.OWNER,fn,P.OWNER+'::_readyInit',args,node)

    def test_owned_source_escape_writer_source_ast_and_class_resolution_reject(self):
        for mode in ('bytes','alias','factory','mro','by_name'):
            p=copy.copy(self.program)
            if mode=='bytes':p.sources=dict(p.sources);p.sources[P.OWNER]+='\n'
            elif mode in ('alias','factory'):
                p.classes=dict(p.classes);info=copy.deepcopy(p.classes[P.OWNER]);p.classes[P.OWNER]=info
                fn=next(f for f in info.decl.funcs if f.name=='_readyInit')
                if mode=='alias':fn.body[4].target.name='damageSource'
                else:fn.body.append(copy.deepcopy(fn.body[4]))
            elif mode=='mro':p.classes=dict(p.classes);info=copy.copy(p.classes[P.OWNER]);p.classes[P.OWNER]=info;info.base=P.ITEM
            else:p.by_name=dict(p.by_name);p.by_name['CoreDamageSource']=P.OWNER
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.make_policy(p,self.cfg())

    def test_host_alias_private_args_fields_entry_and_descriptor_drift_reject(self):
        c=self.cfg()
        for section in ('calls','literal_methods','literal_calls','static_calls','entries','helper_signatures','entry_points'):
            for row in ({'source_method':P.OWNER+'::_readyInit','args':[],'result':'void','cpp':'h.fake()'},
              {'source_method':P.WEAPON+'::_readyInit','args':[],'result':'void','cpp':'h.fake()'},
              {'source_method':P.CORE+'::dealEffectDamage','args':[],'result':'void','cpp':'h.fake()'},
              {'args':[P.FAMILY],'result':'void','cpp':'h.fake()'},
              {'args':[],'result':P.FAMILY,'cpp':'h.fake()'}):
                bad=copy.deepcopy(c);bad.setdefault(section,{})['foreign_alias']=row
                with self.subTest(section=section,row=row),self.assertRaises(T.Unsupported):P.make_policy(self.program,bad)
        for field in P.FIELDS:
            bad=copy.deepcopy(c);bad['fields'][P.OWNER+'::'+field]={'type':'i64','cpp':'h.fake()'}
            with self.assertRaises(T.Unsupported):P.make_policy(self.program,bad)
        bad=copy.deepcopy(c);bad['entry_points']['onDealtDamage']['method']='_readyInit'
        with self.assertRaises(T.Unsupported):P.make_policy(self.program,bad)
        bad=copy.deepcopy(c);bad['fields'][P.CORE+'::descriptor']['readonly']=False
        with self.assertRaises(T.Unsupported):P.make_policy(self.program,bad)

    def test_real_inherited_primary_factory_keeps_ordinary_path(self):
        from types import SimpleNamespace
        fn=self.program.method(P.WEAPON,'_readyInit')[1]
        node=next(n for n,_,_ in F.walk(fn)if type(n).__name__=='CallExpr'and F.symbol_path(n.callee)=='CoreDamageSource.new')
        lowerer=SimpleNamespace(owner=P.WEAPON,leaf=P.OWNER,current_method='_readyInit',program=self.program)
        self.assertIsNone(P.lower(lowerer,node,'parent'))
        with self.assertRaises(T.Unsupported):P.lower(lowerer,copy.deepcopy(node),'parent')

if __name__=='__main__':unittest.main()
