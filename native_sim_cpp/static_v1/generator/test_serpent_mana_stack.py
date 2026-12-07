"""Root injects an existing Program. This module never loads one or runs Native."""
import copy
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
import frontend as F
import typed_pass as T
import serpent_mana_stack_policy as P

_PROGRAM=None

class SerpentManaStackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if _PROGRAM is None:raise RuntimeError('Inject module._PROGRAM;no F.load_program is used')
        cls.program=_PROGRAM
        cls.main=json.loads((Path(__file__).parent/'host_contract.json').read_bytes())
        cls.prepared=copy.deepcopy(cls.main)
        cls.prepared[P.POLICY]=P.make_policy(cls.program,cls.prepared)
        cls.selected=P.nodes(cls.program)

    def cfg(self):
        return copy.deepcopy(self.prepared)

    def lowerer(self,key):
        cfg=self.cfg();row=self.selected[key];binding={'type':'i64','storage':'rule','cpp':'canonical_depth'}
        trace=[]
        session=SimpleNamespace(automatic_scalar_state=True,scalar_binding=lambda *a:binding,
                                require_host_dependencies=lambda *a:None,
                                _serpent_mana_authenticated=True,_serpent_mana_nodes=self.selected)
        l=SimpleNamespace(program=self.program,contract=cfg,owner=P.OWNER,leaf=P.OWNER,
          current_method=row['method'],locals={'manaUseEvent':'event'},session=session,
          used_fields={P.FIELD:binding},require_phase=lambda *a:None)
        def expr(node,path):
            trace.append((node,path))
            if node is row['node'].callee.recv:return T.Value('i64','field',data=P.FIELD)
            if key=='push'and node is row['node'].args[0]:return T.Value('event','local',data='manaUseEvent')
            raise AssertionError('Projection attempted to lower other Source business')
        l.expr=expr
        return l,row,trace

    def test_factory_roundtrip_and_array_initial_metadata(self):
        cfg=json.loads(json.dumps(self.cfg()));P.validate(self.program,cfg)
        hint=P.field_candidate(self.program,cfg,P.FIELD)
        self.assertEqual(hint['inferred_type'],'i64');self.assertTrue(hint['private_array_depth'])
        value=P.initializer(self.program,cfg,P.FIELD,'i64')
        self.assertEqual((value.type,value.op,value.data),('i64','literal',0))
        self.assertEqual(P.initial_metadata(self.program,cfg,P.FIELD)['initial_kind'],'Array')
        self.assertIsNone(P.initializer(self.program,cfg,P.OWNER+'::damageAcc'))
        self.assertEqual(cfg[P.POLICY]['depth_proof']['event_capacity'],500000)
        rows=cfg['calls']['item::addBonusDamage']
        self.assertEqual(len(rows),3)
        self.assertEqual(rows[-1],P.CANONICAL_I64_ROW)
        self.assertEqual(sum(row['args']==['i64']for row in rows),1)
        for row in cfg[P.POLICY]['frozen_cpp']:
            self.assertEqual(F.sha((F.ROOT/row['path']).read_bytes()),row['sha256'])
        old=P.make_policy(self.program,cfg)
        cfg[P.POLICY]['depth_proof']['event_capacity']=1
        with self.assertRaises(T.Unsupported):P.validate(self.program,cfg)
        self.assertEqual(P.make_policy(self.program,self.main),old)

    def test_real_normalized_Main_fields_keep_complete_canonical_rows_strict(self):
        # Use the actual full normalizer, including its existing family gates.
        normalized=T.normalize_contract(self.cfg())
        normalized[P.POLICY]=P.make_policy(self.program,normalized)
        P.validate(self.program,normalized)
        for section,key,expected in P._STATIC['canonical']:
            if section!='fields':continue
            self.assertEqual(normalized['fields'][key],P.normalized_canonical_field(expected))
            for mode in ('wrong_cpp','field_id','extra_key','missing'):
                cfg=copy.deepcopy(normalized)
                if mode=='missing':cfg['fields'].pop(key)
                elif mode=='wrong_cpp':cfg['fields'][key]['cpp']='h.foreign_field()'
                elif mode=='field_id':cfg['fields'][key]['field_id']='foreign_field'
                else:cfg['fields'][key]['foreign_extra']=True
                with self.subTest(field=key,mode=mode),self.assertRaises(T.Unsupported):
                    P.guard_contract(cfg)

    def test_actual_three_assignments_and_argument_before_field(self):
        for key in ('clear','push','pop'):
            l,row,trace=self.lowerer(key)
            result=P.lower_statement(l,row['statement'],row['path'][:-5])
            self.assertEqual(len(result),1);self.assertEqual(result[0]['op'],'assign')
            self.assertEqual(result[0]['target'].data,P.FIELD)
            call=result[0]['value'];self.assertEqual(call.type,'i64')
            self.assertEqual(call.data['binding']['emits_signals'],[])
            self.assertNotIn('dispatches',call.data['binding'])
            if key=='push':
                self.assertIs(trace[0][0],row['node'].args[0]);self.assertIs(trace[1][0],row['node'].callee.recv)
                self.assertEqual([v.type for v in call.children],['event','i64'])
            else:self.assertEqual(len(trace),1)
        l,row,_=self.lowerer('empty');out=P.lower(l,row['node'],row['path'])
        self.assertEqual(out.type,'bool');self.assertEqual(out.children[0].data,P.FIELD)

    def test_original_node_owner_method_path_scope_and_policy_off(self):
        for key in ('clear','push','empty','pop'):
            for mode in ('off','missing','clone','owner','leaf','method','path','shadow','hostslot'):
                l,row,_=self.lowerer(key);node=row['node'];stmt=row['statement'];path=row['path']
                if mode=='off':
                    l.contract[P.POLICY]['enabled']=False;l.session._serpent_mana_authenticated=False
                elif mode=='missing':
                    l.contract.pop(P.POLICY);l.session._serpent_mana_authenticated=False
                elif mode=='clone':node=copy.deepcopy(node);stmt=copy.deepcopy(stmt)
                elif mode=='owner':l.owner=P.WEAPON
                elif mode=='leaf':l.leaf=P.WEAPON
                elif mode=='method':l.current_method='_readyInit'
                elif mode=='path':path+='.moved'
                elif mode=='shadow':l.locals['manaUseEvents']='i64'
                else:l.used_fields[P.FIELD]={'type':'i64','cpp':'h.fake()'}
                with self.subTest(key=key,mode=mode),self.assertRaises(T.Unsupported):
                    if key=='empty':P.lower(l,node,path)
                    else:P.lower_statement(l,stmt,path[:-5]if mode!='path'else path)
        l,row,_=self.lowerer('clear');l.owner=P.WEAPON
        self.assertIsNone(P.lower(l,SimpleNamespace(), '$.ordinary_parent_factory'))

    def test_empty_uses_independently_pinned_compiler_condition_namespace(self):
        l,row,_=self.lowerer('empty')
        # These constants are independent of P.nodes/lower_path. Actual
        # typed_pass.Lowerer.statements names branches[i].condition and .body.
        compiler_path='$.body[0].branches[0].condition.right.expr'
        tuple_path='$.body[0].branches[0][0].right.expr'
        self.assertEqual(row['path'],compiler_path)
        self.assertEqual(P.lower(l,row['node'],compiler_path).type,'bool')
        with self.assertRaises(T.Unsupported):P.lower(l,row['node'],tuple_path)
        expected={
          'clear':'$.body[0].expr',
          'push':'$.body[1].branches[0].body[1].expr',
          'pop':'$.body[0].branches[0].body[3].expr'}
        for key,path in expected.items():
            self.assertEqual(self.selected[key]['path'],path)

    def test_parent_host_alias_remap_and_canonical_missing_are_denied(self):
        # These four actual Main aliases are already in the frozen complete
        # entry inventory. Exact rows remain legal; no suffix-based exception.
        P.guard_contract(self.cfg())
        for key in P.EXISTING_ENTRY_ALIASES:
            expected=P._STATIC['entry_inventory']['entry_points'][key]
            self.assertEqual(self.cfg()['entry_points'][key],expected)
            for mode in ('delete','method','args','metadata','new_remap'):
                cfg=self.cfg()
                if mode=='delete':cfg['entry_points'].pop(key)
                elif mode=='method':cfg['entry_points'][key]['method']='foreign_plain_method'
                elif mode=='args':cfg['entry_points'][key]['args']=[]
                elif mode=='metadata':cfg['entry_points'][key]['foreign_extra']=True
                else:cfg['entry_points']['foreign_'+key]=copy.deepcopy(expected)
                with self.subTest(existing_alias=key,mode=mode),self.assertRaises(T.Unsupported):
                    P.guard_contract(cfg)
        for owner,names in P.FROZEN_STATIC_METHODS.items():
            for method in names:
                for section in ('calls','static_calls','helper_signatures'):
                    cfg=self.cfg();cfg.setdefault(section,{})['foreign_static']={
                      'source_method':owner+'::'+method,'args':[],'result':'i64','cpp':'h.fake()'}
                    with self.subTest(existing_static=owner+'::'+method,section=section),self.assertRaises(T.Unsupported):
                        P.guard_contract(cfg)
        for owner,names in P._STATIC['methods'].items():
            # Full method inventory is protected; test representative production
            # Weapon attack/ready and every Serpent business method explicitly.
            selected=set(names)if owner==P.OWNER else set(names)&{'attack','doCooldownEffect','_readyInit','tryUseMana','useMana'}
            for method in selected:
                for section in P.SECTIONS:
                    cfg=self.cfg();cfg.setdefault(section,{})['foreign_alias']={
                      'source_method':owner+'::'+method,'args':[],'result':'void','cpp':'h.rule_base_ready({self})'}
                    with self.subTest(owner=owner,method=method,section=section),self.assertRaises(T.Unsupported):P.guard_contract(cfg)
                cfg=self.cfg();cfg['entry_points']['foreign_entry']={'method':method,'args':[],'result':'void'}
                with self.assertRaises(T.Unsupported):P.guard_contract(cfg)
        for section,key,row in P._STATIC['canonical']:
            if key not in (P.ITEM+'::_readyInit',P.CORE+'::_readyInit','item::attack','item::doCooldownEffect'):continue
            cfg=self.cfg();cfg[section].pop(key)
            with self.assertRaises(T.Unsupported):P.guard_contract(cfg)
            cfg=self.cfg();cfg[section][key]=dict(row,cpp='h.fake()')
            with self.assertRaises(T.Unsupported):P.guard_contract(cfg)

    def test_field_family_and_public_reflection_entrances_are_denied(self):
        for section in ('fields','attributes'):
            for name in P.OWN_FIELDS:
                cfg=self.cfg();cfg.setdefault(section,{})[P.OWNER+'::'+name]={'type':'i64','cpp':'h.fake()'}
                with self.assertRaises(T.Unsupported):P.guard_contract(cfg)
        for section in ('typed_arrays','typed_dicts','numeric_evolution'):
            cfg=self.cfg();cfg.setdefault(section,{}).setdefault('fields',{})[P.FIELD]={'family':'i64_array'}
            with self.assertRaises(T.Unsupported):P.guard_contract(cfg)
        cfg=self.cfg();cfg['entry_points']['private_array_observer']={'method':'get','args':['i64'],'result':'event'}
        with self.assertRaises(T.Unsupported):P.guard_contract(cfg)

    def test_source_ast_shadow_and_new_observer_cannot_be_remade(self):
        p=copy.copy(self.program);p.sources=dict(p.sources);p.sources[P.OWNER]+='\n# drift\n'
        with self.assertRaises(T.Unsupported):P.make_policy(p,self.cfg())
        p=copy.copy(self.program);p.classes=dict(p.classes);p.classes[P.OWNER]=copy.deepcopy(p.classes[P.OWNER])
        next(f for f in p.classes[P.OWNER].decl.funcs if f.name=='onDealtDamage').body=[]
        with self.assertRaises(T.Unsupported):P.make_policy(p,self.cfg())
        p=copy.copy(self.program);p.by_tree=copy.deepcopy(p.by_tree)
        p.by_tree['gd_core_items']['CoreDamageSource']=P.OWNER
        with self.assertRaises(T.Unsupported):P.make_policy(p,self.cfg())
        p=copy.copy(self.program);p.classes=dict(p.classes);p.classes[P.CORE]=copy.deepcopy(p.classes[P.CORE])
        next(f for f in p.classes[P.CORE].decl.funcs if f.name=='_f32eng').body=[]
        with self.assertRaises(T.Unsupported):P.make_policy(p,self.cfg())

    def test_component_real_producer_extract_and_no_whole_claim(self):
        text=(F.ROOT/'native_sim_cpp/static_v1/tests/serpent_mana_stack_tests.cpp').read_text(encoding='utf8')
        actual=text.split('// BEGIN TRY_MANA\n',1)[1].split('\n// END TRY_MANA',1)[0]
        original=P.cpp_function('native_sim_cpp/static_v1/generator/core_atoms.inc','template<class N> EventId rule_atom_try_use_mana(')
        self.assertEqual(actual,original)
        self.assertIn('events::max_events',text)
        self.assertIn('after inflict callback current depth',text)
        self.assertIn('not whole Serpent/actual generated damage body',text)
        for method in ('onPrepare','onPreDealDamage_early','onDealtDamage','_readyInit'):
            self.assertEqual(self.program.method(P.OWNER,method)[0],P.OWNER)

if __name__=='__main__':unittest.main()
