"""Root-coordinated existing Program only;no target/Native claims."""
import copy,json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import artifact_fatigue_policy as P
from source_identifier_projection import cpp_function

class ArtifactFatigueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if globals().get('_PROGRAM')is None:raise RuntimeError('Inject existing Root-coordinated Program;never start another')
        cls.program=_PROGRAM
        cls.main=json.loads(Path(__file__).with_name('host_contract.json').read_bytes())
        cls.fragment=globals().get('_FRAGMENT')or P.make_fragment(cls.program,cls.main)

    def cfg(self):
        c=copy.deepcopy(self.main);c[P.POLICY]=copy.deepcopy(self.fragment[P.POLICY]);return c

    def lowerer(self,which,cfg=None):
        trace=[];selected=P.nodes(self.program)
        l=SimpleNamespace(owner=P.OWNER,leaf=P.OWNER,current_method='preHit'if which=='inflict'else'onFatigueDamageChanged',
          locals={},program=self.program,contract=self.cfg()if cfg is None else cfg,
          session=SimpleNamespace(require_host_dependencies=lambda *args:None),require_phase=lambda *args:None)
        def expr(node,path):
            trace.append((node,path))
            self.assertIs(node,selected['bonus'].callee.recv)
            return T.Value('character','call',[],{'key':P.CORE+'::opponent','receiver':False,
              'binding':copy.deepcopy(P.CANONICAL[('calls',P.CORE+'::opponent')])})
        l.expr=expr;return l,selected[which],trace

    def test_real_json_roundtrip_three_exact_nodes_no_public_API(self):
        cfg=json.loads(json.dumps(self.cfg()));P.validate(self.program,cfg)
        self.assertEqual(P.make_policy(self.program,cfg),cfg[P.POLICY])
        for section in ('calls','attributes','fields','views','entry_points'):self.assertNotIn(section,self.fragment)
        for which in ('min','bonus','inflict'):
            l,n,trace=self.lowerer(which);v=P.lower(l,n,P.PATHS[which])
            self.assertEqual(v.type,'void'if which=='inflict'else'i64')
            self.assertEqual(v.data['binding'],P.BINDINGS[which])
            self.assertEqual(len(trace),1 if which=='bonus'else 0)
            lines,result=T.CppEmitter(l.contract).expr(v,'    ');code='\n'.join(lines)
            if which=='inflict':self.assertIn('I64{1}',code)
            if which=='bonus':
                self.assertEqual(code.count('rule_base_opponent('),1)
                self.assertLess(code.index('rule_base_opponent('),code.index('rule_artifact_bonus_fatigue('))

    def test_original_integer_arithmetic_and_callback_sequence_unchanged(self):
        selected=P.nodes(self.program)
        l,_,_=self.lowerer('bonus');minimum=P.lower(l,selected['min'],P.PATHS['min'])
        bonus=P.lower(l,selected['bonus'],P.PATHS['bonus'])
        total=T.Value(T.numeric_result(minimum.type,bonus.type),'binary',[minimum,bonus],'+')
        diff=T.Value(T.numeric_result(total.type,'i64'),'binary',[total,T.Value('i64','local',data='last')],'-')
        self.assertEqual((total.type,diff.type),('i64','i64'))
        lines,_=T.CppEmitter(l.contract).expr(diff,'    ');code='\n'.join(lines)
        self.assertIn('numeric::add(',code);self.assertIn('numeric::sub(',code)
        self.assertNotIn('numeric::as_float',code)
        fn=self.program.method(P.OWNER,'onFatigueDamageChanged')[1]
        self.assertEqual([type(s).__name__ for s in fn.body],['VarStmt','VarStmt','AssignStmt','ForStmt'])
        self.assertEqual(F.symbol_path(fn.body[2].target),'lastFatigueDam')
        self.assertEqual(F.symbol_path(fn.body[3].seq.callee),'getAffectedItems')
        self.assertNotIn('emits_signals',P.BINDINGS['inflict']) # open synchronous101 fanout

    def test_scope_off_missing_foreign_clone_shadow_and_paths(self):
        for which in P.PATHS:
            for mode in ('off','missing','foreign','leaf','method','clone','path','shadow'):
                l,n,_=self.lowerer(which);path=P.PATHS[which]
                if mode=='off':l.contract[P.POLICY]['enabled']=False
                elif mode=='missing':l.contract.pop(P.POLICY)
                elif mode=='foreign':l.owner=P.CORE
                elif mode=='leaf':l.leaf=P.CORE
                elif mode=='method':l.current_method='_readyInit'
                elif mode=='clone':n=copy.deepcopy(n)
                elif mode=='path':path+='.moved'
                else:l.locals['opponent']='item'
                with self.subTest(which=which,mode=mode),self.assertRaises(T.Unsupported):P.lower(l,n,path)
        # Ordinary existing Mr/ancestor call is neither admitted nor rejected by
        # this projection. Original-node borrowing above remains rejected.
        l,n,_=self.lowerer('inflict');l.owner=P.CORE
        self.assertIsNone(P.lower(l,copy.deepcopy(n),'foreign_ordinary_call'))

    def test_complete_owned_Host_alias_fields_and_binding_guards(self):
        for section in ('calls','literal_methods','literal_calls','static_calls','entries','helper_signatures','entry_points'):
            for method in P.METHODS:
                for form in ('qualified','source_method','owner_method','bare','item','entry_remap'):
                    if form=='entry_remap' and section!='entry_points':continue
                    cfg=self.cfg();key=P.OWNER+'::'+method;row={'args':[],'result':'void','cpp':'h.skip()'}
                    if form=='source_method':key='item::foreign';row['source_method']=P.OWNER+'::'+method
                    elif form=='owner_method':key='item::foreign';row.update(owner=P.OWNER,method=method)
                    elif form=='bare':key=method
                    elif form=='item':key='item::'+method
                    elif form=='entry_remap':key='foreign_entry';row={'args':[],'result':'void','method':method}
                    cfg.setdefault(section,{})[key]=row
                    with self.subTest(section=section,method=method,form=form),self.assertRaises(T.Unsupported):P.guard_contract(cfg)
        for section,key in P.CANONICAL:
            cfg=self.cfg();cfg[section][key]={'cpp':'h.skip()'}
            with self.subTest(canonical=key),self.assertRaises(T.Unsupported):P.guard_contract(cfg)
        for name in P.FIELDS:
            cfg=self.cfg();cfg.setdefault('fields',{})[P.OWNER+'::'+name]={'type':'i64','cpp':'0'}
            with self.assertRaises(T.Unsupported):P.guard_contract(cfg)
        cfg=self.cfg();cfg.setdefault('attributes',{})['context::fatigueDamageSource']={'type':'damage_source','cpp':'h.fake()'}
        with self.assertRaises(T.Unsupported):P.guard_contract(cfg)
        cfg=self.cfg();cfg['callback_connect']=dict(cfg['callback_connect'],cpp='h.skip()')
        with self.assertRaises(T.Unsupported):P.make_policy(self.program,cfg)

    def test_inherited_Stone_business_and_parent_ready_cannot_be_Host_replaced(self):
        self.assertEqual({f.name for f in self.program.classes[P.STONE].decl.funcs},P.STONE_METHODS)
        for method in P.STONE_METHODS:
            for section in ('calls','literal_methods','literal_calls','static_calls','entries','helper_signatures','entry_points'):
                cfg=self.cfg();cfg.setdefault(section,{})['foreign_alias']={
                    'source_method':P.STONE+'::'+method,'args':[],'result':'void','cpp':'h.skip()'}
                with self.subTest(method=method,section=section),self.assertRaises(T.Unsupported):P.guard_contract(cfg)
            cfg=self.cfg();cfg['entry_points']['foreign_entry']={'method':method,'args':[],'result':'void'}
            with self.subTest(remap=method),self.assertRaises(T.Unsupported):P.guard_contract(cfg)
        cfg=self.cfg();cfg['entry_points']['doCooldownEffect']={'method':'setBagOfStones','args':[],'result':'void'}
        with self.assertRaises(T.Unsupported):P.guard_contract(cfg)
        for(section,key),row in P.PARENT_READY.items():
            cfg=self.cfg();cfg[section][key]=dict(row,cpp='h.skip()')
            with self.assertRaises(T.Unsupported):P.guard_contract(cfg)
            cfg=self.cfg();cfg[section].pop(key)
            with self.assertRaises(T.Unsupported):P.guard_contract(cfg)

    def test_source_ast_tree_and_real_publication_cannot_be_remade(self):
        for owner in (P.OWNER,P.CORE,P.CHAR,P.COMBAT,P.CONTEXT,P.SOURCE):
            p=copy.copy(self.program);p.sources=dict(p.sources);p.sources[owner]+='\n# drift\n'
            with self.subTest(source=owner),self.assertRaises(T.Unsupported):P.make_policy(p,self.cfg())
        p=copy.copy(self.program);p.classes=dict(p.classes);p.classes[P.CHAR]=copy.deepcopy(p.classes[P.CHAR])
        next(f for f in p.classes[P.CHAR].decl.funcs if f.name=='getBonusFatigueDamage').body=[]
        with self.assertRaises(T.Unsupported):P.make_policy(p,self.cfg())
        p=copy.copy(self.program);p.by_name=dict(p.by_name);p.by_name['CoreCharacter']=P.OWNER
        with self.assertRaises(T.Unsupported):P.make_policy(p,self.cfg())
        p=copy.copy(self.program);p.by_tree=copy.deepcopy(p.by_tree);p.by_tree['gd_core']['CoreDamageSource']=P.OWNER
        with self.assertRaises(T.Unsupported):P.make_policy(p,self.cfg())
        original=P.cpp_function
        def broken(path,marker):
            text=original(path,marker)
            return text.replace('published_fatigue_min_damage=amount','published_fatigue_min_damage=0')if marker.startswith('void set_fatigue_damage')else text
        with patch.object(P,'cpp_function',broken),self.assertRaises(T.Unsupported):P.publication()

    def test_component_real_slices_and_orthogonal_CSR_scope(self):
        text=(F.ROOT/'native_sim_cpp/static_v1/tests/artifact_fatigue_tests.cpp').read_text(encoding='utf8')
        for label,path,marker in (
          ('SETTER','native_sim_cpp/static_v1/runtime/core_frame.inc','void set_fatigue_damage(std::int64_t amount)'),
          ('INFLICT','native_sim_cpp/static_v1/generator/mr_struggles_atoms.inc','void rule_item_inflict_fatigue('),
          ('NULL_NUMERIC','native_sim_cpp/static_v1/generator/character_scalar_atoms.inc','bool rule_character_require_scalar_result(')):
            actual=text.split('// BEGIN '+label+'\n',1)[1].split('\n// END '+label,1)[0]
            self.assertEqual(P.strip_cpp(actual),P.strip_cpp(cpp_function(path,marker)))
        self.assertIn('(mode&4)?0x8000u:0u',text);self.assertIn('(mode&8)?0x40u:0u',text)
        self.assertIn('0x20u',text);self.assertIn('"new publication/getters plus real frame/shared inflict;exterior observers mocked;not whole23"',text)
        self.assertNotIn('rule_character_take_fatigue(',text.split('// BEGIN INFLICT')[0])

if __name__=='__main__':unittest.main()
