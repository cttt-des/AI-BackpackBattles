"""Inject existing _PROGRAM. No F.load, target, whole or Native in this suite."""
import copy,json,sys,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import bomb_stack_policy as P

class BombStackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if globals().get('_PROGRAM')is None:raise RuntimeError('Inject existing Program;never load one here')
        cls.program=_PROGRAM
        cls.main=json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        cls.proof=P.make_policy(cls.program,cls.main)

    def cfg(self):
        cfg=copy.deepcopy(self.main);cfg[P.POLICY]=copy.deepcopy(self.proof)
        return cfg

    def lowerer(self,cfg=None):
        n=P.node(self.program);trace=[];deps=[]
        cfg=self.cfg()if cfg is None else cfg
        mapping={id(n.args[0]):T.Value('i64','local',data='buff'),
            id(n.args[1]):T.Value('i64','local',data='numStacks'),
            id(n.args[2]):T.Value('item','self'),
            id(n.callee.recv):T.Value('character','call',[],
                {'key':P.CORE+'::character','binding':copy.deepcopy(P.CHARACTER),'receiver':False})}
        def expr(node,path):trace.append(node);return mapping[id(node)]
        l=SimpleNamespace(owner=P.OWNER,leaf=P.OWNER,current_method='doCooldownEffect',
            locals={'buff':'i64','numStacks':'i64','removedBuffs':'i64'},program=self.program,contract=cfg,
            expr=expr,require_phase=lambda binding,path:deps.append(('phase',binding,path)),
            session=SimpleNamespace(require_host_dependencies=lambda *a:deps.append(a)))
        return l,n,mapping,trace,deps

    def test_json_roundtrip_and_real_original_node_private_event(self):
        cfg=json.loads(json.dumps(self.cfg()));P.validate(self.program,cfg)
        self.assertEqual(P.make_policy(self.program,cfg),self.proof)
        detached=P.make_policy(self.program,cfg)
        detached['primitives']['character']['cpp']='h.fake()'
        detached['primitives']['enum_view']['element_cpp']='I64{100}'
        self.assertEqual(P.CHARACTER['cpp'],'h.rule_base_character({self})')
        self.assertNotIn('element_cpp',P.ENUM_VIEW)
        P.validate(self.program,cfg)
        l,n,mapping,trace,deps=self.lowerer(cfg);value=P.lower(l,n,P.PATH)
        self.assertEqual(trace,[*n.args,n.callee.recv])
        self.assertEqual(value.type,'event');self.assertEqual(value.data['binding'],P.BINDING)
        self.assertEqual(T.evaluation_indices(value),[1,2,3,0])
        self.assertEqual(deps[0],(P.OWNER,P.KEY,P.BINDING))
        self.assertNotIn('emits_signals',P.BINDING);self.assertNotIn('dispatches',P.BINDING)
        self.assertNotIn('ready_effect',P.BINDING)
        lines,result=T.CppEmitter(cfg).expr(value,'')
        emitted='\n'.join(lines)
        self.assertIn('h.rule_bomb_use_stacks(',emitted)
        self.assertLess(emitted.index('numStacks'),emitted.index('h.rule_base_character('))
        self.assertNotIn('begin_delayed_logging',emitted);self.assertNotIn('flush_logging',emitted)
        self.assertNotIn('character::useStacks',cfg['calls'])
        self.assertEqual(self.program.method(P.OWNER,'doCooldownEffect')[1].body[0].branches[0][1][2].body[2].expr,n)

    def test_off_missing_tamper_scope_clone_shadow_and_exact_tags(self):
        for mode in ('missing','off','proof','leaf','owner','method','path','clone','bare','self','super',
            'shadow','float_amount','null_amount','foreign_key','actor','binding'):
            cfg=self.cfg();l,n,mapping,_,_=self.lowerer(cfg);path=P.PATH
            if mode=='missing':cfg.pop(P.POLICY)
            elif mode=='off':cfg[P.POLICY]['enabled']=False
            elif mode=='proof':cfg[P.POLICY]['binding']['result']='void'
            elif mode=='leaf':l.leaf=P.ITEM
            elif mode=='owner':l.owner=P.ITEM
            elif mode=='method':l.current_method='_readyInit'
            elif mode=='path':path='$.body[0]'
            elif mode=='clone':n=copy.deepcopy(n)
            elif mode in ('bare','self','super'):
                n=copy.deepcopy(n)
                if mode=='bare':n.callee=self.program.parser.IdentExpr('useStacks')
                elif mode=='self':n.callee.recv=self.program.parser.IdentExpr('self')
                else:n=self.program.parser.SuperCallExpr('useStacks',n.args)
            elif mode=='shadow':l.locals['character']='item'
            elif mode in ('float_amount','null_amount'):mapping[id(n.args[1])]=T.Value('f64'if mode=='float_amount'else'null','literal',data=1.0)
            elif mode=='foreign_key':mapping[id(n.args[0])]=T.Value('i64','literal',data=101)
            elif mode=='actor':mapping[id(n.callee.recv)].type='item'
            elif mode=='binding':cfg['calls'][P.CORE+'::character']['cpp']='h.fake()'
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.lower(l,n,path)

    def test_remake_cannot_authorize_host_alias_fields_or_entry_remap(self):
        for section in ('calls','static_calls','literal_methods','literal_calls','entries','helper_signatures'):
            for shape in ('qualified','source_method','owner_method','generic'):
                cfg=self.cfg();key=P.OWNER+'::_readyInit'if shape=='qualified'else'foreign'
                row={'args':[],'result':'void','cpp':'h.fake()'}
                if shape=='source_method':row['source_method']=P.OWNER+'::doCooldownEffect'
                elif shape=='owner_method':row.update(owner=P.OWNER,method='_readyInit')
                elif shape=='generic':key='item::doCooldownEffect'
                cfg.setdefault(section,{})[key]=row
                with self.subTest(section=section,shape=shape),self.assertRaises(T.Unsupported):P.make_policy(self.program,cfg)
        for mode in ('field','attribute','private_entry','private_cpp','useStacks','getStacks','enum_view','entry_ready','entry_inherited'):
            cfg=self.cfg()
            if mode=='field':cfg['fields'][P.OWNER+'::damFactor']={'type':'f64','cpp':'0.0'}
            elif mode=='attribute':cfg['attributes']['item::activationParticles']={'type':'bool','cpp':'false'}
            elif mode=='private_entry':cfg['calls'][P.KEY]={'args':[],'result':'void','cpp':'h.fake()'}
            elif mode=='private_cpp':cfg['calls']['foreign']={'args':['i64'],'result':'event','cpp':'h.rule_bomb_use_stacks(0,101,{arg0},self)'}
            elif mode=='useStacks':cfg['calls']['character::useStacks']={'args':['i64','i64','item'],'result':'event','cpp':'h.fake()'}
            elif mode=='getStacks':cfg['calls']['character::getStacks'][0]['cpp']='h.fake()'
            elif mode=='enum_view':cfg['views']['i64_enum_view']['element_cpp']='I64{100}'
            elif mode=='entry_ready':cfg['entry_points']['foreign']={'method':'_readyInit','args':[],'result':'void'}
            else:cfg['entry_points']['trigger']['method']='onAfterEffectFinished'
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.make_policy(self.program,cfg)

    def test_source_whole_caller_and_producer_or_frozen_primitive_changes_reject(self):
        for mode in ('source','method','MRO','enum','registry','cpp_function','buff_cpp','enum_cpp'):
            p=copy.copy(self.program);p.classes=dict(p.classes);cfg=self.cfg()
            if mode=='source':p.sources=dict(p.sources);p.sources[P.OWNER]+='\n'
            elif mode in ('method','enum'):
                owner=P.OWNER if mode=='method'else P.CONST
                info=copy.deepcopy(p.classes[owner]);p.classes[owner]=info
                if mode=='method':next(f for f in info.decl.funcs if f.name=='doCooldownEffect').body=[]
                else:next(f for f in info.decl.funcs if f.name=='getBuffs').body=[]
            elif mode=='MRO':
                with patch.object(p,'lineage',return_value=[P.OWNER,P.CORE]),self.assertRaises(T.Unsupported):P.make_policy(p,cfg)
                continue
            if mode in ('registry','buff_cpp','enum_cpp'):
                original=Path.read_bytes
                def read(path):
                    raw=original(path)
                    if mode=='registry'and path==F.RUNTIME:
                        j=json.loads(raw);list(j['items'].values())[52]['script']='res://wrong.gd';return json.dumps(j).encode()
                    drift='scalar_views.hpp'if mode=='enum_cpp'else'buff_runtime.hpp'
                    return raw+b'\n//drift'if path.name==drift else raw
                with patch.object(Path,'read_bytes',read),self.assertRaises(T.Unsupported):P.make_policy(p,cfg)
            elif mode=='cpp_function':
                with patch.object(P,'cpp_function',return_value='changed'),self.assertRaises(T.Unsupported):P.make_policy(p,cfg)
            else:
                with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.make_policy(p,cfg)

    def test_foreign_ordinary_call_keeps_original_lowering_and_no_private_alias(self):
        l,n,_,_,_=self.lowerer();other=copy.deepcopy(n);l.owner=l.leaf=P.ITEM
        self.assertIsNone(P.lower(l,other,P.PATH))
        plain=self.program.parser.LitExpr('int',1)
        self.assertIsNone(P.lower(l,plain,'$'))
        fragment=P.make_fragment(self.program,self.main)
        for key in ('calls','static_calls','entries','fields'):self.assertNotIn(key,fragment)
        self.assertEqual(fragment[P.POLICY],self.proof)
        self.assertIn('bomb_stack_dependency::'+P.CHAR+'::useStacks',fragment['source_bindings'])

if __name__=='__main__':unittest.main()
