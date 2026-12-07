"""Pure ctypes tests for the post437 placement-count binding repair.

No DLL may be loaded,initialized or called. These tests intentionally require
V.set_directed_placement_count;Root runs them after adding that narrow helper.
"""
import ctypes
import importlib.util
from pathlib import Path
import struct
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'native_sim_cpp'))


def make_handle(item_type):
    items=(item_type*1)();item=items[0]
    item.item_id=459;item.rotation=270;item.storage=0;item.crafted=1
    item.occupied_off=12;item.n_occupied=1;item.collision_off=13;item.n_collision=1
    item.affected_group_off=4;item.n_affected_groups=2
    item.charge_frame_x=-7;item.charge_frame_y=9;item.n_sockets=1
    item.n_gems=1
    for slot in range(8):item.gems[slot]=93 if slot==0 else -1
    for row in range(8):item.effects[row].trigger_type=3;item.effects[row].stack_type=110
    order=(ctypes.c_int32*1)(0)
    return SimpleNamespace(_items_buf=items,_ao_buf=order,
        side=SimpleNamespace(n_items=1,n_activation_order=1,activation_order=order))


class DirectedEffectsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.no_dll=patch.object(ctypes,'CDLL',side_effect=AssertionError('Native DLL loading forbidden in pure ctypes tests'))
        cls.loader=cls.no_dll.start()
        cls.addClassCleanup(cls.no_dll.stop)
        spec=importlib.util.spec_from_file_location('cpp_verify_directed_effects_under_test',ROOT/'tools/_cpp_verify_events.py')
        cls.V=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.V)
        from native_sim.sim import PackedItem as Legacy
        from backpack_native.sim import PackedItem as Canonical
        cls.Legacy,cls.Canonical=Legacy,Canonical
        # Attribute presence is checked explicitly only when Root runs this
        # suite after implementing the helper;there is no fallback fake helper.

    def helper(self,item,count):
        self.assertTrue(hasattr(self.V,'set_directed_placement_count'),
                        'Root must implement the narrow ctypes helper after437 ends')
        return self.V.set_directed_placement_count(item,count)

    def assert_count_bytes(self,item,count):
        self.assertEqual(struct.unpack_from('<H',bytes(item),30)[0],count)
        canonical=self.Canonical.from_buffer_copy(bytes(item))
        self.assertEqual(canonical.n_placement_effects,count)

    def test_legacy_array_second_retrieval_persists_and_ignores_dynamic_attribute(self):
        handle=make_handle(self.Legacy);item=handle._items_buf[0]
        item.n_placement_effects=7 # A decoy Python attribute,not a C field.
        self.assertNotIn('n_placement_effects',[name for name,*_ in self.Legacy._fields_])
        before=bytes(item);self.helper(item,3)
        fresh=handle._items_buf[0]
        self.assertEqual(fresh._pad0,3)
        self.assert_count_bytes(fresh,3)
        self.assertFalse(hasattr(fresh,'n_placement_effects'))
        self.assertEqual(bytes(fresh)[:30]+bytes(fresh)[32:],before[:30]+before[32:])

    def test_canonical_and_legacy_produce_equivalent_actual_abi_bytes(self):
        legacy=make_handle(self.Legacy);canonical=make_handle(self.Canonical)
        self.assertEqual(ctypes.sizeof(self.Legacy),96);self.assertEqual(ctypes.sizeof(self.Canonical),96)
        self.assertEqual(self.Legacy._pad0.offset,30);self.assertEqual(self.Canonical.n_placement_effects.offset,30)
        for count in (0,1,3,8):
            self.helper(legacy._items_buf[0],count);self.helper(canonical._items_buf[0],count)
            self.assertEqual(bytes(legacy._items_buf[0]),bytes(canonical._items_buf[0]))
            self.assert_count_bytes(legacy._items_buf[0],count)
        self.loader.assert_not_called()

    def test_count_0_to_8_and_signed16_alias_accept_but_bad_counts_reject(self):
        signed_fields=[(name,ctypes.c_int16 if name=='_pad0' else typ) for name,typ in self.Legacy._fields_]
        Signed=type('SignedLegacyPackedItem',(ctypes.Structure,),{'_fields_':signed_fields})
        for typ in (self.Legacy,self.Canonical,Signed):
            for count in range(9):
                item=make_handle(typ)._items_buf[0];self.helper(item,count);self.assert_count_bytes(item,count)
            for count in (-1,9,1<<63,True,False,1.0,'3',None):
                item=make_handle(typ)._items_buf[0];before=bytes(item)
                with self.subTest(typ=typ.__name__,count=count),self.assertRaises((ValueError,TypeError)):
                    self.helper(item,count)
                self.assertEqual(bytes(item),before)

    def test_bad_descriptor_type_missing_field_and_wrong_offsets_reject(self):
        fields=list(self.Legacy._fields_)
        missing=[('reserved30' if name=='_pad0' else name,typ)for name,typ in fields]
        byte_field=[]
        for name,typ in fields:
            byte_field.append((name,ctypes.c_uint8 if name=='_pad0' else typ))
            if name=='_pad0':byte_field.append(('extra_byte31',ctypes.c_uint8))
        swapped=list(fields)
        sockets=next(i for i,v in enumerate(swapped)if v[0]=='n_sockets')
        padding=next(i for i,v in enumerate(swapped)if v[0]=='_pad0')
        swapped[sockets],swapped[padding]=swapped[padding],swapped[sockets]
        wrong_arrays=list(fields)
        gems=next(i for i,v in enumerate(wrong_arrays)if v[0]=='gems')
        effects=next(i for i,v in enumerate(wrong_arrays)if v[0]=='effects')
        wrong_arrays[gems],wrong_arrays[effects]=wrong_arrays[effects],wrong_arrays[gems]
        for name,decl in [('Missing',missing),('ByteCount',byte_field),('WrongCountOffset',swapped),('WrongArrays',wrong_arrays)]:
            Bad=type(name,(ctypes.Structure,),{'_fields_':decl});item=Bad();item.n_placement_effects=3
            before=bytes(item)
            with self.subTest(name=name),self.assertRaises((ValueError,TypeError)):self.helper(item,2)
            self.assertEqual(bytes(item),before)

    def test_apply_override_writes_real_count_and_saved_then_placement_payload_only(self):
        saved=[[0,101],[0,108]];placement=[[1,105],[1,110]]
        for typ in (self.Legacy,self.Canonical):
            handles=[make_handle(typ),make_handle(typ)];before=[bytes(h._items_buf[0])for h in handles]
            override={'side':'player','item_index':0,'expect_item_id':459,'fields':{},
                      'effects':{'saved':saved,'placement':placement}}
            self.V.apply_directed_packed_overrides(handles,[override])
            actual=bytes(handles[0]._items_buf[0]);self.assert_count_bytes(handles[0]._items_buf[0],2)
            self.assertEqual(actual[27],2)
            self.assertEqual(actual[64:80],b''.join(struct.pack('<hh',*row)for row in saved+placement))
            changed=set([27,30,31,*range(64,80)])
            self.assertTrue(all(actual[i]==before[0][i]for i in range(96)if i not in changed))
            self.assertEqual(bytes(handles[1]._items_buf[0]),before[1])
            self.assertEqual(list(handles[0].side.activation_order),[0])
            self.assertEqual(list(handles[1].side.activation_order),[0])
        self.loader.assert_not_called()

    def test_existing_effect_schema_capacity_and_signed16_guards_remain(self):
        malformed=[{'saved':[[0,101]]*5,'placement':[[1,110]]*4},
                   {'saved':[[0,101.0]],'placement':[]},
                   {'saved':[[0,40000]],'placement':[]},
                   {'saved':[[0,101]],'placement':[],'unknown':0}]
        for effects in malformed:
            handles=[make_handle(self.Legacy),make_handle(self.Legacy)];before=bytes(handles[0]._items_buf[0])
            with self.subTest(effects=effects),self.assertRaises(ValueError):
                self.V.apply_directed_packed_overrides(handles,[{'side':'player','item_index':0,
                    'expect_item_id':459,'fields':{},'effects':effects}])
            self.assertEqual(bytes(handles[0]._items_buf[0]),before)
        self.loader.assert_not_called()


if __name__=='__main__':unittest.main()
