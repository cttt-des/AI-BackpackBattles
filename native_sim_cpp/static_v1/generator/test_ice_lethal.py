"""Inject existing _PROGRAM. No F.load, whole/target generation or Native."""
import copy,json,re,sys,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import ice_lethal_policy as P

class IceLethalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if globals().get('_PROGRAM')is None:raise RuntimeError('Inject authorized existing Program')
        cls.program=_PROGRAM
        cls.main=json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        cls.proof=P.make_policy(cls.program,cls.main)

    def cfg(self):
        c=copy.deepcopy(self.main);c[P.POLICY]=copy.deepcopy(self.proof);return c

    def lowerer(self,which,cfg=None):
        cfg=self.cfg()if cfg is None else cfg
        n=P.nodes(self.program)[which];trace=[];dependencies=[]
        result=T.Value('damage_result','local',data='damageRes')
        actor=lambda name:T.Value('character','call',[],{'key':P.CORE+'::'+name,
            'binding':copy.deepcopy(P.PRIMITIVES[P.CORE+'::'+name]),'receiver':False})
        parent=T.Value('event','call',[result],{'key':'damage_result::event','receiver':True,'binding':copy.deepcopy(P.EVENT)})
        mapping=({id(n.args[0]):actor('character'),id(n.callee.recv):result}if which=='lethal'else
            {id(n.args[0]):T.Value('i64','local',data='opponentCold'),id(n.args[1]):T.Value('item','self'),
             id(n.args[2]):parent,id(n.callee.recv):actor('opponent')})
        def expr(node,path):trace.append(node);return mapping[id(node)]
        l=SimpleNamespace(program=self.program,contract=cfg,owner=P.OWNER,leaf=P.OWNER,
            current_method='onCharacterAttacked',locals={'damageRes':'damage_result','opponentCold':'i64'},
            expr=expr,require_phase=lambda b,p:dependencies.append(('phase',b,p)),
            session=SimpleNamespace(require_host_dependencies=lambda *a:dependencies.append(a)))
        return l,n,mapping,trace,dependencies

    def test_roundtrip_two_actual_nodes_cpp_order_and_detached_proof(self):
        c=json.loads(json.dumps(self.cfg()));P.validate(self.program,c)
        self.assertEqual(P.make_policy(self.program,c),self.proof)
        detached=P.make_policy(self.program,c);detached['primitives'][P.CORE+'::character']['cpp']='fake'
        self.assertEqual(P.PRIMITIVES[P.CORE+'::character']['cpp'],'h.rule_base_character({self})')
        for which in ('lethal','cold'):
            l,n,mapping,trace,deps=self.lowerer(which,c);v=P.lower(l,n,P.PATHS[which])
            self.assertEqual(trace,[*n.args,n.callee.recv])
            self.assertEqual(T.evaluation_indices(v),list(range(1,len(v.children)))+[0])
            self.assertEqual(v.type,'bool'if which=='lethal'else'event')
            self.assertEqual(v.data['binding'],P.BINDINGS[which]);self.assertEqual(deps[0][0],P.OWNER)
            lines,_=T.CppEmitter(c).expr(v,'');text='\n'.join(lines)
            self.assertIn('h.rule_ice_will_be_lethal('if which=='lethal'else'h.rule_ice_lose_cold(',text)
            if which=='lethal':self.assertLess(text.index('h.rule_base_character('),text.index('v_damageRes'))
            else:self.assertLess(text.index('h.rule_damage_result_event('),text.index('h.rule_base_opponent('))
        self.assertEqual(P.BINDINGS['lethal']['emits_signals'],[])
        self.assertNotIn('emits_signals',P.BINDINGS['cold'])
        fragment=P.make_fragment(self.program,self.main)
        for section in ('calls','static_calls','fields','entry_points'):self.assertNotIn(section,fragment)
        self.assertIn('ice_lethal_dependency::'+P.RESULT+'::willBeLethal',fragment['source_bindings'])

    def test_missing_off_scope_clone_shadow_and_foreign_calls(self):
        for which in ('lethal','cold'):
            for mode in ('missing','off','proof','owner','leaf','method','path','clone','shadow','bare','self','super'):
                c=self.cfg();l,n,_,_,_=self.lowerer(which,c);path=P.PATHS[which]
                if mode=='missing':c.pop(P.POLICY)
                elif mode=='off':c[P.POLICY]['enabled']=False
                elif mode=='proof':c[P.POLICY]['bindings'][which]['result']='void'
                elif mode=='owner':l.owner=P.ITEM
                elif mode=='leaf':l.leaf=P.ITEM
                elif mode=='method':l.current_method='onPrepare'
                elif mode=='path':path='$'
                elif mode=='clone':n=copy.deepcopy(n)
                elif mode=='shadow':l.locals['character']='item'
                else:
                    n=copy.deepcopy(n);name='willBeLethal'if which=='lethal'else'loseCold'
                    if mode=='bare':n.callee=self.program.parser.IdentExpr(name)
                    elif mode=='self':n.callee.recv=self.program.parser.IdentExpr('self')
                    else:n=self.program.parser.SuperCallExpr(name,n.args)
                with self.subTest(which=which,mode=mode),self.assertRaises(T.Unsupported):P.lower(l,n,path)
            l,n,_,_,_=self.lowerer(which);l.owner=l.leaf=P.ITEM
            self.assertIsNone(P.lower(l,copy.deepcopy(n),P.PATHS[which]))

    def test_exact_tag_actor_parent_and_immutable_primitive_guards(self):
        for which,modes in (('lethal',('result_tag','result_local','actor_tag','actor_key','actor_cpp')),
            ('cold',('amount_float','amount_literal','item_tag','parent_tag','parent_local','parent_binding','actor_key'))):
            for mode in modes:
                l,n,mapping,_,_=self.lowerer(which)
                if which=='lethal':
                    a=mapping[id(n.args[0])];r=mapping[id(n.callee.recv)]
                    if mode=='result_tag':r.type='event'
                    elif mode=='result_local':r.data='foreign'
                    elif mode=='actor_tag':a.type='item'
                    elif mode=='actor_key':a.data['key']=P.CORE+'::opponent'
                    else:a.data['binding']['cpp']='h.fake()'
                else:
                    a=mapping[id(n.args[0])];parent=mapping[id(n.args[2])]
                    if mode=='amount_float':a.type='f64'
                    elif mode=='amount_literal':a.op='literal';a.data=1
                    elif mode=='item_tag':mapping[id(n.args[1])].type='character'
                    elif mode=='parent_tag':parent.type='damage_result'
                    elif mode=='parent_local':parent.children[0].data='foreign'
                    elif mode=='parent_binding':parent.data['binding']['cpp']='no_event'
                    else:mapping[id(n.callee.recv)].data['key']=P.CORE+'::character'
                with self.subTest(which=which,mode=mode),self.assertRaises(T.Unsupported):P.lower(l,n,P.PATHS[which])
        for key in P.PRIMITIVES:
            c=self.cfg();c['calls'][key]['cpp']='h.fake()'
            with self.subTest(key=key),self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
        for mode in ('event','connect','entry'):
            c=self.cfg()
            if mode=='event':c['attributes']['damage_result::event']['cpp']='no_event'
            elif mode=='connect':c['callback_connect']['cpp']='h.drop_callback()'
            else:c['entry_points']['trigger']['method']='onPrepare'
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.make_policy(self.program,c)

    def test_all_owned_methods_aliases_fields_and_private_cpp_not_exported(self):
        for section in ('calls','static_calls','literal_methods','literal_calls','entries','helper_signatures'):
            for method in sorted(P.METHODS):
                for shape in ('qualified','source_method','owner_method'):
                    c=self.cfg();key=P.OWNER+'::'+method if shape=='qualified'else'foreign'
                    row={'args':[],'result':'void','cpp':'h.fake()'}
                    if shape=='source_method':row['source_method']=P.OWNER+'::'+method
                    elif shape=='owner_method':row.update(owner=P.OWNER,method=method)
                    c.setdefault(section,{})[key]=row
                    with self.subTest(section=section,method=method,shape=shape),self.assertRaises(T.Unsupported):P.guard_contract(c)
        for field in P.FIELDS:
            c=self.cfg();c['fields'][P.OWNER+'::'+field]={'type':'bool','cpp':'false'}
            with self.subTest(field=field),self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
        for helper in ('rule_ice_will_be_lethal','rule_ice_lose_cold'):
            c=self.cfg();c['calls']['foreign']={'args':[],'result':'void','cpp':'h.'+helper+'()'}
            with self.subTest(helper=helper),self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
            for section in ('fields','attributes'):
                c=self.cfg();c[section]['damage_result::critical']={'type':'bool','cpp':'h.'+helper+'()'}
                with self.subTest(helper=helper,section=section),self.assertRaises(T.Unsupported):P.make_policy(self.program,c)

    def test_source_ast_registry_pool_getter_and_frozen_scalar_drift_rejects(self):
        for mode in ('universe','caller','result','character','MRO','cpp','registry','scalar'):
            p=copy.copy(self.program);p.classes=dict(p.classes);c=self.cfg()
            if mode=='universe':p.sources=dict(p.sources);p.sources[P.OWNER]+='\n'
            elif mode in ('caller','result','character'):
                owner=P.OWNER if mode=='caller'else P.RESULT if mode=='result'else P.CHAR
                info=copy.deepcopy(p.classes[owner]);p.classes[owner]=info
                name='onCharacterAttacked'if mode=='caller'else'willBeLethal'if mode=='result'else'getCurrentHealth'
                next(f for f in info.decl.funcs if f.name==name).body=[]
            elif mode=='MRO':
                with patch.object(p,'lineage',return_value=[P.OWNER,P.CORE]),self.assertRaises(T.Unsupported):P.make_policy(p,c)
                continue
            elif mode=='cpp':
                with patch.object(P,'cpp_function',return_value='changed'),self.assertRaises(T.Unsupported):P.make_policy(p,c)
                continue
            if mode in ('registry','scalar'):
                original=Path.read_bytes
                def read(path):
                    raw=original(path)
                    if mode=='registry'and path==F.RUNTIME:
                        j=json.loads(raw);list(j['items'].values())[419]['script']='res://wrong.gd';return json.dumps(j).encode()
                    return raw+b'\n//drift'if path.name=='numeric.hpp'else raw
                with patch.object(Path,'read_bytes',read),self.assertRaises(T.Unsupported):P.make_policy(p,c)
            else:
                with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.make_policy(p,c)

    def test_component_slices_are_exact_actual_production_getters(self):
        text=(Path(__file__).parents[1]/'tests/ice_lethal_tests.cpp').read_text(encoding='utf8')
        for index in P.GETTER_SLICES:
            path,marker,sha=P.FUNCTIONS[index]
            found=re.search(r'// BEGIN FROZEN_GETTER '+str(index)+r'\n(.*?)\n// END FROZEN_GETTER '+str(index),text,re.S)
            self.assertIsNotNone(found,index)
            self.assertEqual(found.group(1),P.cpp_function(path,marker))
            self.assertEqual(F.sha(found.group(1).encode()),sha)
        self.assertIn('#include "../generator/ice_lethal_atoms.inc"',text)
        self.assertIn('0x8000u',text);self.assertIn('0x40u',text)

if __name__=='__main__':unittest.main()
