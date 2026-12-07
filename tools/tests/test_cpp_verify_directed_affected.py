"""Pure ctypes directed affected-span selectors;DLL loading is forbidden."""
import ctypes
import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'native_sim_cpp'))

def handle(item_type,opponent=False):
    items=(item_type*3)()
    for index,kind in enumerate((376,142,100)):
        item=items[index];item.item_id=kind;item.storage=0;item.crafted=1
        item.rotation=90*index;item.n_sockets=2;item.n_gems=1
        for slot in range(8):item.gems[slot]=93 if slot==0 else -1
        item.occupied_off=3+index*11;item.n_occupied=index+1
        item.collision_off=5+index*13;item.n_collision=index+2
        item.n_affected_groups=(2,4,0)[index]+(1 if opponent else 0)
        item.affected_group_off=(7,13,17)[index]+(20 if opponent else 0)
    order=(ctypes.c_int32*3)(2,0,1)
    return SimpleNamespace(_items_buf=items,_ao_buf=order,
        side=SimpleNamespace(n_items=3,n_activation_order=3,activation_order=order))

class DirectedAffectedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        guard=patch.object(ctypes,'CDLL',side_effect=AssertionError('Native DLL load forbidden'))
        cls.loader=guard.start();cls.addClassCleanup(guard.stop)
        spec=importlib.util.spec_from_file_location('cpp_verify_affected_under_test',ROOT/'tools/_cpp_verify_events.py')
        cls.V=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.V)
        from native_sim.sim import PackedItem as Legacy
        from backpack_native.sim import PackedItem as Canonical
        cls.types=(Legacy,Canonical)
    @staticmethod
    def override(index=0,kind=376,source=1,source_kind=142,**extra):
        return dict(side='player',item_index=index,expect_item_id=kind,fields={},
            affected_from_item_index=source,expect_affected_item_id=source_kind,**extra)
    def test_only_two_physical_fields_change_and_same_side_source_stays_original(self):
        for typ in self.types:
            with self.subTest(abi=typ.__module__):
                packs=[handle(typ),handle(typ,True)]
                before=[[bytes(item)for item in p._items_buf]for p in packs]
                self.V.apply_directed_packed_overrides(packs,[self.override()])
                expected=bytearray(before[0][0])
                for name in ('n_affected_groups','affected_group_off'):
                    offset=getattr(typ,name).offset
                    size=ctypes.sizeof(dict(typ._fields_)[name])
                    expected[offset:offset+size]=before[0][1][offset:offset+size]
                self.assertEqual(bytes(packs[0]._items_buf[0]),bytes(expected))
                self.assertEqual([bytes(x)for x in packs[0]._items_buf[1:]],before[0][1:])
                self.assertEqual([bytes(x)for x in packs[1]._items_buf],before[1])
                self.assertEqual(packs[0]._items_buf[0].n_affected_groups,4)
                self.assertEqual(list(packs[0].side.activation_order[:3]),[2,0,1])
    def test_empty_span_and_geometry_selector_independent_meaning(self):
        typ=self.types[0];packs=[handle(typ),handle(typ)]
        before=bytes(packs[0]._items_buf[0])
        self.V.apply_directed_packed_overrides(packs,[dict(side='player',item_index=0,
            expect_item_id=376,fields={},geometry_from_item_index=1,expect_geometry_item_id=142)])
        target=packs[0]._items_buf[0]
        self.assertEqual((target.n_affected_groups,target.affected_group_off),(2,7))
        self.assertEqual((target.occupied_off,target.n_occupied,target.collision_off,target.n_collision),(14,2,18,3))
        self.V.apply_directed_packed_overrides(packs,[self.override(source=2,source_kind=100)])
        self.assertEqual((target.n_affected_groups,target.affected_group_off),(0,17))
        self.assertEqual((target.occupied_off,target.n_occupied,target.collision_off,target.n_collision),(14,2,18,3))
        self.assertNotEqual(bytes(target),before)
        packs=[handle(typ),handle(typ)]
        self.V.apply_directed_packed_overrides(packs,[self.override(source=2,source_kind=100,
            geometry_from_item_index=1,expect_geometry_item_id=142)])
        self.assertEqual((packs[0]._items_buf[0].n_affected_groups,packs[0]._items_buf[0].occupied_off),(0,14))
    def test_all_selectors_use_pre_override_pack_snapshot(self):
        typ=self.types[0];packs=[handle(typ),handle(typ)]
        first=self.override(index=1,kind=142,source=2,source_kind=100);first['fields']={'item_id':300}
        self.V.apply_directed_packed_overrides(packs,[first,self.override()])
        self.assertEqual((packs[0]._items_buf[1].item_id,packs[0]._items_buf[1].n_affected_groups),(300,0))
        self.assertEqual((packs[0]._items_buf[0].n_affected_groups,packs[0]._items_buf[0].affected_group_off),(4,13))
        packs=[handle(typ),handle(typ)]
        with self.assertRaises(ValueError):
            self.V.apply_directed_packed_overrides(packs,[first,self.override(source_kind=300)])
    def test_selector_pair_kind_type_range_and_unknown_fields_rejected(self):
        variants=[]
        for index in (-1,3,True,1.0,'1',None):variants.append(self.override(source=index))
        for kind in (True,142.0,'142',None,100):variants.append(self.override(source_kind=kind))
        missing_kind=self.override();missing_kind.pop('expect_affected_item_id');variants.append(missing_kind)
        missing_index=self.override();missing_index.pop('affected_from_item_index');missing_index['fields']={'crafted':0};variants.append(missing_index)
        unknown=self.override();unknown['copy_affected']=True;variants.append(unknown)
        for bad in variants:
            with self.subTest(override=bad),self.assertRaises(ValueError):
                self.V.apply_directed_packed_overrides([handle(self.types[0]),handle(self.types[0])],[bad])
    def test_no_override_or_old_scalar_path_default_producer_and_reader_unchanged(self):
        packs=[handle(self.types[0]),handle(self.types[0])]
        before=[bytes(p._items_buf)for p in packs];identity=self.V.assembly_reader_identity()
        self.V.apply_directed_packed_overrides(packs,[])
        self.assertEqual([bytes(p._items_buf)for p in packs],before)
        self.V.apply_directed_packed_overrides(packs,[dict(side='player',item_index=0,expect_item_id=376,fields={'rotation':270})])
        self.assertEqual((packs[0]._items_buf[0].n_affected_groups,packs[0]._items_buf[0].affected_group_off),(2,7))
        self.assertEqual(self.V.assembly_reader_identity(),identity)
        self.assertEqual(identity['comparison_ast_sha256'],self.V.ASSEMBLY_LOCAL_REUSE_COMPARISON_SHA256)
        audit=self.V.producer_audit()
        self.assertEqual(audit['producer_ast'],self.V.PRIOR_PRODUCER_AST)
        self.assertTrue(audit['prior_default_producer_ast_verified'])
        self.loader.assert_not_called()
    def test_existing_selector_free_handles_without_affected_fields_still_work(self):
        items=[SimpleNamespace(item_id=376,storage=0,occupied_off=0,n_occupied=0,collision_off=0,n_collision=0)]
        order=(ctypes.c_int32*1)(0)
        old=SimpleNamespace(_items_buf=items,_ao_buf=order,side=SimpleNamespace(n_items=1,n_activation_order=1,activation_order=order))
        self.V.apply_directed_packed_overrides([old,old],[])
        self.assertFalse(hasattr(items[0],'n_affected_groups'))
        with self.assertRaises(ValueError):self.V.apply_directed_packed_overrides([old,old],[self.override(source=0,source_kind=376)])

if __name__=='__main__':unittest.main()
