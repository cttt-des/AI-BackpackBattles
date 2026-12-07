"""Pure two-expression transport/guards. No target or new Runtime component."""
import copy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import dual_stamina_policy as P

class DualStaminaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=globals().get('_PROGRAM')or F.load_program()
        cls.main=json.loads((Path(__file__).parent/'host_contract.json').read_bytes())
        cls.fragment=globals().get('_FRAGMENT')or json.loads((Path(__file__).parent/'dual_stamina_contract.json').read_bytes())

    def config(self):
        cfg=copy.deepcopy(self.main);cfg[P.POLICY]=copy.deepcopy(self.fragment[P.POLICY]);return cfg

    def lowerer(self,method='canAffect_global'):
        return SimpleNamespace(owner=P.OWNER,leaf=P.OWNER,current_method=method,locals={'item':'item'},
          program=self.program,contract=self.config(),session=SimpleNamespace(host_calls=set()),
          expr=lambda *args:T.Value('item','local',data='item'),require_phase=lambda *args:None)

    def test_roundtrip_two_full_ands_and_unmodified_business(self):
        cfg=self.config();P.validate(self.program,cfg)
        self.assertEqual(P.make_policy(self.program,cfg),cfg[P.POLICY])
        selected=P.nodes(self.program)
        self.assertEqual(set(selected),{'canAffect_global','onPrepare'})
        for method,(condition,comparison)in selected.items():
            self.assertEqual(condition.op,'and');self.assertIs(condition.right,comparison)
            result=P.lower(self.lowerer(method),comparison,'actual')
            self.assertEqual((result.type,result.data['key']),('bool',P.KEY))
            self.assertEqual(result.data['binding']['cpp'],'h.rule_stamina_base_capable({arg0})')
        self.assertEqual(set(self.fragment)-{P.POLICY,'dependency_source_bindings','integration'},
                         {'schema_version','fragment_only','native_passed'})
        fn=self.program.method(P.OWNER,'checkItems')[1]
        self.assertEqual((fn.body[0].name,fn.body[0].init.kind,fn.body[0].init.val),('numWeapons','int',0))
        self.assertEqual(P.digest(self.program.classes[P.OWNER].decl),P.DECL_SHA)

    def test_original_lazy_IR_keeps_weapon_before_private_comparison(self):
        policy=P
        class Local(T.Lowerer):
            def __init__(self,program,cfg,method):
                super().__init__(program,policy.OWNER,cfg);self.leaf=policy.OWNER
                self.current_method=method;self.locals={'item':'item'}
                self.session=SimpleNamespace(host_calls=set())
            def _expr(self,node,path):
                result=policy.lower(self,node,path)
                return result if result is not None else super()._expr(node,path)
        for method,(condition,_)in P.nodes(self.program).items():
            lowerer=Local(self.program,self.config(),method);value=lowerer.expr(condition,'original_and')
            lines,name=T.CppEmitter(lowerer.contract).expr(value,'    ');cpp='\n'.join(lines)
            self.assertEqual(value.type,'bool')
            self.assertEqual(value.data,'and')
            self.assertEqual(value.children[1].data['key'],P.KEY)
            self.assertLess(cpp.index('if ('),cpp.index('rule_stamina_base_capable'))
            self.assertNotIn('rule_base_stamina_cost(',cpp)
            self.assertNotIn('dispatch_canUseStamina',cpp)
            self.assertNotIn('rule_spell_stamina_truth',cpp)
            if method=='onPrepare':self.assertIn('I64{4}',cpp) # actual Weapon enum,not Ranged20.

    def test_scope_off_missing_clone_shadow_foreign_raw_calls(self):
        node=P.nodes(self.program)['canAffect_global'][1]
        for mode in ('off','missing','clone','foreign','leaf','method','type','shadow','CoreConst'):
            l=self.lowerer();selected=node
            if mode=='off':l.contract[P.POLICY]['enabled']=False
            elif mode=='missing':l.contract.pop(P.POLICY)
            elif mode=='clone':selected=copy.deepcopy(node)
            elif mode=='foreign':l.owner='gd_core_items/Exclusive/HogusBogus.gd'
            elif mode=='leaf':l.leaf=P.CORE
            elif mode=='method':l.current_method='checkItems'
            elif mode=='type':l.locals['item']='descriptor'
            else:l.locals[mode if mode=='CoreConst'else'active']='bool'
            with self.subTest(mode=mode),self.assertRaises(T.Unsupported):P.lower(l,selected,'guard')
        raw=node.left
        for state in ('current','off','missing'):
            l=self.lowerer();l.owner=l.leaf=P.CORE
            if state=='off':l.contract[P.POLICY]['enabled']=False
            elif state=='missing':l.contract.pop(P.POLICY)
            with self.subTest(raw=state),self.assertRaises(T.Unsupported):P.lower(l,raw,'raw')
        l=self.lowerer();l.owner=P.CORE;l.locals['item']='descriptor'
        self.assertIsNone(P.lower(l,raw,'unrelated_nonItem'))
        self.assertIsNone(P.lower(self.lowerer(),node.right,'unrelated_int_literal'))

    def test_source_and_ast_drift_cannot_remake(self):
        for owner in (P.OWNER,P.CORE,P.DATA,P.CONST):
            p=copy.copy(self.program);p.sources=dict(p.sources);p.sources[owner]+='\n# drift\n'
            with self.subTest(source=owner),self.assertRaises(T.Unsupported):P.make_policy(p,self.config())
        p=copy.copy(self.program);p.classes=dict(p.classes);p.classes[P.CORE]=copy.deepcopy(p.classes[P.CORE])
        next(fn for fn in p.classes[P.CORE].decl.funcs if fn.name==P.METHOD).ret_type='int'
        with self.assertRaises(T.Unsupported):P.make_policy(p,self.config())
        for tree in (False,True):
            p=copy.copy(self.program)
            if tree:p.by_tree=copy.deepcopy(p.by_tree);p.by_tree['gd_core']['CoreConst']=P.OWNER
            else:p.by_name=dict(p.by_name);p.by_name['CoreConst']=P.OWNER
            with self.assertRaises(T.Unsupported):P.make_policy(p,self.config())

    def test_fields_aliases_entry_remaps_and_generic_getter_closed(self):
        protected=[P.OWNER+'::'+f.name for f in self.program.classes[P.OWNER].decl.funcs]+[P.CORE+'::'+P.METHOD]
        for section in ('calls','literal_methods','entries','helper_signatures','entry_points'):
            for target in protected:
                for form in ('qualified','source_method','owner_method','item_cpp','bare_cpp','entry_remap'):
                    c=self.config();method=target.rsplit('::',1)[1]
                    key=target if form=='qualified'else'item::foreign'
                    row={'args':[],'result':'void','cpp':'h.skip()'}
                    if form=='source_method':row['source_method']=target
                    elif form=='owner_method':row['owner'],row['method']=target.rsplit('::',1)
                    elif form=='item_cpp':key='item::'+method
                    elif form=='bare_cpp':key=method
                    elif form=='entry_remap':row.update(owner=target.rsplit('::',1)[0],method=method)
                    c.setdefault(section,{})[key]=row
                    with self.subTest(section=section,target=target,form=form),self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
        for key in [P.OWNER+'::'+v.name for v in self.program.classes[P.OWNER].decl.vars]+[P.CORE+'::descriptor',P.DATA+'::staminaCost']:
            c=self.config();c['fields'][key]={'type':'f64','cpp':'h.fake()'}
            with self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
        c=self.config();c['entry_points']['onPrepare']={'args':[],'result':'void'}
        P.make_policy(self.program,c) # ordinary table signature is not a replacement.

    def test_live_raw_binding_drift_rejected(self):
        for section,keys in [('calls',P.CALLS),('fields',P.FIELDS),('attributes',P.ATTRS)]:
            for key in keys:
                c=self.config();value=c[section][key];row=value[0]if isinstance(value,list)else value;row['cpp']='h.modified_cost()'
                with self.subTest(key=key),self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
        c=self.config();c['attribute_source_bindings']['descriptor::staminaCost']['field_ast_sha256']='0'*64
        with self.assertRaises(T.Unsupported):P.make_policy(self.program,c)
        with patch.object(P,'cpp_function',return_value='foreign getter body'),self.assertRaises(T.Unsupported):
            P.make_policy(self.program,self.config())

if __name__=='__main__':unittest.main()
