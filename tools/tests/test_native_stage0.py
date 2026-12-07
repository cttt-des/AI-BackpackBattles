"""Failure boundaries for Stage 0 input projection; no DLL is loaded."""
import ctypes
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest

spec = importlib.util.spec_from_file_location("stage0_prepare", Path(__file__).parents[1] / "prepare_native_stage0.py")
stage0 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stage0)


class ProjectionTests(unittest.TestCase):
    def test_process_addresses_are_not_input_identity(self):
        class Side(ctypes.Structure):
            _fields_ = [("count", ctypes.c_int), ("rows", ctypes.POINTER(ctypes.c_int))]
        a, b = (ctypes.c_int * 1)(7), (ctypes.c_int * 1)(7)
        self.assertNotEqual(ctypes.addressof(a), ctypes.addressof(b))
        self.assertEqual(stage0.value(Side(1, a)), stage0.value(Side(1, b)))
        self.assertEqual(stage0.value(Side(1, a)), {"count": 1})

    def test_float_sign_and_payload_are_retained(self):
        self.assertNotEqual(stage0.value(0.0), stage0.value(-0.0))
        self.assertEqual(stage0.value(-0.0), {"f64_bits": "8000000000000000"})

    def check_entry(self, entry, **kwargs):
        sim = SimpleNamespace(data={}, _charge_frame_of=lambda *args: (0, 0),
                              pack_side=lambda *args, **kw: "packed")
        mod = SimpleNamespace(_extract_placed_entries=lambda *args: [entry])
        return stage0.check_side(mod, sim, [{}], kwargs)

    def test_gem_truncation_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Gem truncation"):
            self.check_entry({"gems": [None] * 9})

    def test_effect_narrowing_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Effect integer narrowing"):
            self.check_entry({"effects": [{"triggerType": 32768, "stackType": 0}]})

    def test_geometry_narrowing_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "coordinate narrowing"):
            self.check_entry({"occupied": [[32768, 0]]})

    def test_duplicate_activation_indices_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "activation order"):
            self.check_entry({}, activation_order=[0, 0])

    def test_null_socket_positions_are_preserved(self):
        self.assertEqual(self.check_entry({"gems": [None, "Chipped Sapphire", None]}, gem_lens=[3]), "packed")

    def test_socket_origin_uses_gem_identity_not_item_identity(self):
        def gem_identity(i, gem, host, coords):
            gem._obj.value = b"Chipped Sapphire"
            host._obj.value = b"Death Scythe"
            coords[:] = [1, 3, 4, 1]
            return 1
        lib = SimpleNamespace(gd_sim_dbg_event_count=lambda: 1,
            gd_sim_dbg_event_line=lambda i: b"ts=f:0000000000000000|type=110|id=1|tgt=1|parent=0|origin=o:item:Chipped Sapphire#7|params=d:{}",
            gd_sim_dbg_event_item_origin=lambda *args: 0,
            gd_sim_dbg_event_gem_origin=gem_identity)
        rows = stage0.debug_rows(lib)
        self.assertIsNone(rows[0]["item"])
        self.assertEqual(rows[0]["gem"], ["Chipped Sapphire", "Death Scythe", 1, 3, 4, 1])
        lib.gd_sim_dbg_event_gem_origin = lambda *args: 0
        with self.assertRaisesRegex(ValueError, "Missing gem identity"):
            stage0.debug_rows(lib)


if __name__ == "__main__":
    unittest.main()
