"""Exact Source projection tests;no Ring closure,Native or C++ claim."""
import copy
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import frontend as F
import typed_pass as T
import ring_projection_policy as R

class RingProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=F.load_program();root=Path(__file__).parent
        cls.fragment=json.loads((root/'ring_projection_contract.json').read_bytes())
        cls.main=json.loads((root/'host_contract.json').read_bytes())
    def config(self):
        cfg=copy.deepcopy(self.main);cfg[R.SECTION]=copy.deepcopy(self.fragment[R.SECTION]);return cfg
    def test_production_make_merge_json_roundtrip_is_identical_and_valid(self):
        # Root builds policy in memory,merges it into real Main,and serializes
        # Main for production. Both public validation paths must be identical.
        cfg=copy.deepcopy(self.main);cfg[R.SECTION]=R.make_policy(self.program)
        R.validate(self.program,cfg)
        wire=json.dumps(cfg,ensure_ascii=False,sort_keys=True,allow_nan=False)
        reopened=json.loads(wire)
        self.assertEqual(cfg[R.SECTION],reopened[R.SECTION])
        self.assertEqual(R.make_policy(self.program),json.loads(json.dumps(R.make_policy(self.program))))
        R.validate(self.program,reopened)
        self.assertEqual(R.ignored_fields(self.program,reopened,R.OWNER),frozenset(R.IGNORED))
    def lowerer(self,name,program=None,contract=None):
        p=program or self.program
        return SimpleNamespace(program=p,contract=contract or self.config(),owner=R.OWNER,leaf=R.OWNER,
            current_method=name,fields=p.fields(R.OWNER),locals={},session=SimpleNamespace())
    def changed(self,source,old,new):
        sources=dict(self.program.sources);self.assertIn(old,sources[source])
        sources[source]=sources[source].replace(old,new,1)
        return F.Program(self.program.parser,sources,self.program.identities)
    def test_ready_removes_only_actual_ui_nodes_and_keeps_random_branch(self):
        lowerer=self.lowerer('_readyInit');body=R.owned(self.program,'_readyInit').body
        before=R.digest(self.program.classes[R.OWNER].decl)
        with patch.object(T.Lowerer,'statements',lambda _,nodes,path:tuple(nodes)):
            result=R.lower_statements(lowerer,body,'$.body')
        self.assertEqual(len(result),5)
        self.assertTrue(all(a is b for a,b in zip(result,[*body[:4],body[7]])))
        self.assertEqual(R.digest(self.program.classes[R.OWNER].decl),before)
        self.assertIn('randEffects',json.dumps(F.serialize(result[-1])))
        self.assertEqual(lowerer.session.ring_projection_audit['_readyInit']['omitted_indices'],[4,5,6])
    def test_sort_keeps_map_clear_type_logic_inventory_and_display_predicate(self):
        body=R.owned(self.program,'sortEffects').body;lowerer=self.lowerer('sortEffects')
        with patch.object(T.Lowerer,'statements',lambda _,nodes,path:tuple(nodes)):
            result=R.lower_statements(lowerer,body,'$.body')
        self.assertTrue(all(a is b for a,b in zip(result,[*body[:3],body[5]])))
        text=json.dumps(F.serialize(result))
        for name in ('gainedStacks','effectDict','ringTypes','stackToTypes','onItemTypeChanged','isOnlyForDisplay'):
            self.assertIn(name,text)
        self.assertNotIn('effectI',text)
        self.assertEqual(R.digest(R.owned(self.program,'isOnlyForDisplay')),
                         self.fragment[R.SECTION]['methods']['isOnlyForDisplay'])
    def test_only_three_source_bound_fields_can_be_ignored(self):
        cfg=self.config();self.assertEqual(R.ignored_fields(self.program,cfg,R.OWNER),frozenset(R.IGNORED))
        self.assertNotIn(R.OWNER+'::stackToTypes',R.ignored_fields(self.program,cfg,R.OWNER))
        self.assertFalse(R.ignored_fields(self.program,cfg,'gd_core_items/Other.gd'))
        cfg.pop(R.SECTION);self.assertFalse(R.ignored_fields(self.program,cfg,R.OWNER))
        cfg=self.config();cfg[R.SECTION]['allowed_ignored_fields'].append(R.OWNER+'::stackToTypes')
        with self.assertRaises(T.Unsupported):R.validate(self.program,cfg)
    def test_full_source_inventory_rejects_new_observers_aliases_and_count_reads(self):
        probes=[(R.OWNER,'func getTypes() -> Array:','func observe():\n\treturn stones\n\nfunc getTypes() -> Array:'),
                (R.OWNER,'\tstones = []','\tstones = [ctx.rng.randi()]'),
                (R.OWNER,'\tsymbols = []','\tsymbols = stones'),
                (R.OWNER,'\tvar effectI = 0','\tvar effectI = ctx.rng.randi()'),
                (R.OWNER,'\tif not isOnlyForDisplay():','\tvar observed = effectI\n\tif not isOnlyForDisplay():'),
                (R.OWNER,'Color(0.329826, 1, 0.263672)','Color(ctx.rng.randf(), 1, 0.263672)')]
        for source,old,new in probes:
            with self.subTest(new=new),self.assertRaises(T.Unsupported):R.validate(self.changed(source,old,new),self.config())
        for expr in ('item.stones','item.get("stackToColor")'):
            sources=dict(self.program.sources);sources['gd_core_items/ColdRingObserver.gd']='extends Item\nfunc observe(item):\n\treturn '+expr+'\n'
            p=F.Program(self.program.parser,sources,self.program.identities)
            with self.subTest(expr=expr),self.assertRaises(T.Unsupported):R.make_policy(p)
    def test_contract_reflection_source_or_cpp_drift_rejected(self):
        for mutation in ('field','public','reflection','source','cpp'):
            cfg=self.config()
            if mutation=='field':cfg['fields'][R.OWNER+'::stones']={'type':'i64_array'}
            elif mutation=='public':cfg['entry_points']['stones']={'args':[],'result':'void'}
            elif mutation=='reflection':cfg.setdefault('literal_methods',{})['item::get']={'key':'stackToColor'}
            elif mutation=='source':cfg[R.SECTION]['source_universe_sha256']='0'*64
            else:cfg[R.SECTION]['cpp_functions'][0]['sha256']='0'*64
            with self.subTest(mutation=mutation),self.assertRaises(T.Unsupported):R.validate(self.program,cfg)
    def test_wrong_leaf_copy_path_disabled_and_shadow_do_not_prune(self):
        body=R.owned(self.program,'_readyInit').body;lowerer=self.lowerer('_readyInit')
        self.assertIsNone(R.lower_statements(lowerer,copy.deepcopy(body),'$.body'))
        self.assertIsNone(R.lower_statements(lowerer,body,'$.nested'))
        lowerer.leaf='gd_core_items/Other.gd';self.assertIsNone(R.lower_statements(lowerer,body,'$.body'))
        lowerer.leaf=R.OWNER;lowerer.contract[R.SECTION]['enabled']=False
        self.assertIsNone(R.lower_statements(lowerer,body,'$.body'))
        for name in ('stones','effects','numEffects','effectI','ctx','CoreConst','Color'):
            lowerer=self.lowerer('_readyInit');lowerer.locals[name]='i64'
            with self.subTest(name=name),self.assertRaises(T.Unsupported):R.lower_statements(lowerer,body,'$.body')
    def test_frozen_constructor_uses_double_colors_and_retains_rng_methods(self):
        R.validate(self.program,self.config())
        for row in self.fragment['primitive_files']:
            self.assertEqual(F.sha((F.ROOT/row['path']).read_bytes()),row['sha256'])
        fn=R.owned(self.program,'randEffects')
        calls=[n for n,_,_ in F.walk(fn) if type(n).__name__=='CallExpr' and F.symbol_path(n.callee)=='ctx.rng.randi_range']
        self.assertEqual(len(calls),2)
        self.assertFalse(self.fragment['native_passed']);self.assertFalse(self.fragment['whole_ring_body_closed'])

if __name__=='__main__':unittest.main()
