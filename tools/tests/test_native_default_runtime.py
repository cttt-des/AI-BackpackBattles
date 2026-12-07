"""Runtime-path selection only;DLL,signatures and registry are mocked."""
import json
from pathlib import Path
import unittest
from unittest.mock import MagicMock, patch

from backpack_native import sim


class NativeDefaultRuntimeTests(unittest.TestCase):
    def construct(self, runtime_path=None):
        fake_library = MagicMock()
        payload = {"runtime_path_unit_only": True}
        with patch.object(sim.ctypes, "CDLL", return_value=fake_library) as loader, \
             patch.object(sim.NativeSimulator, "_bind_signatures"), \
             patch.object(sim.NativeSimulator, "_register_runtime"), \
             patch.object(sim, "runtime_data", side_effect=AssertionError("legacy assets lookup forbidden")), \
             patch.object(Path, "read_bytes", autospec=True, return_value=json.dumps(payload).encode()) as reader:
            instance = sim.NativeSimulator("mock-library.dll", runtime_path=runtime_path)
        loader.assert_called_once_with("mock-library.dll")
        fake_library.gd_sim_init.assert_called_once_with()
        self.assertEqual(instance.data, payload)
        return reader

    def test_default_reads_adjacent_native_runtime(self):
        self.construct().assert_called_once_with(sim._ROOT / "gd_core_runtime.json")

    def test_explicit_runtime_path_retains_previous_selection(self):
        for value in (Path("custom-runtime.json"), "custom-runtime.json"):
            with self.subTest(value=value):
                self.construct(value).assert_called_once_with(Path(value))


if __name__ == "__main__":
    unittest.main(verbosity=2)
