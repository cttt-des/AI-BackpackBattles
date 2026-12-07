"""Pure driver checks: no build, Program, packing, DLL load or subprocess."""
import ast
import hashlib
import importlib.util
import io
import json
import types
from pathlib import Path
import unittest
import zipfile
from unittest.mock import patch

PATH = Path(__file__).with_name("build_static_final.py")
SPEC = importlib.util.spec_from_file_location("_static_final_text_under_test", PATH)
D = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(D)


class FinalDriverTextTests(unittest.TestCase):
    def test_519_table_is_a_real_gate_not_a_count_attestation(self):
        for count, false, accepted in ((519, False, True), (519, True, False), (518, False, False)):
            values = ["true"] * count
            if false:
                values[40] = "false"
            text = "inline constexpr std::array<bool, 519> body_closed = {" + ",".join(values) + "};"
            with self.subTest(count=count, false=false), patch.object(Path, "read_text", return_value=text):
                if accepted:
                    D.closed519(Path("D:/fake-frozen"))
                else:
                    with self.assertRaises(ValueError):
                        D.closed519(Path("D:/fake-frozen"))

    def test_profile_diagnostics_are_not_downgraded(self):
        for text in ("warning: profile for function missing", "error: profile count data file not found",
                     "libgcov profiling error:C:/x:overwriting an existing profile data with a different checksum",
                     "coverage mismatch detected", "warning: coverage file invalid"):
            with self.subTest(text=text):
                self.assertTrue(D.profile_diagnostic(text))
        for text in ("ordinary compiler progress", "-fprofile-use=D:/fixed/profiles", "warning: unused variable"):
            self.assertFalse(D.profile_diagnostic(text))

    def test_flags_common_FP_and_single_worker_are_preserved(self):
        profile = Path("D:/fixed/profiles")
        generated, used = D.phase_flags(profile, False), D.phase_flags(profile, True)
        self.assertEqual(generated[:len(D.BASE)], used[:len(D.BASE)])
        for flag in ("-ffp-contract=off", "-fno-fast-math", "-mprefer-vector-width=128", "-flto=1", "-flto-partition=none"):
            self.assertIn(flag, generated)
            self.assertIn(flag, used)
        self.assertIn("-fprofile-generate=" + profile.as_posix(), generated)
        self.assertIn("-fprofile-use=" + profile.as_posix(), used)
        for flag in ("-Werror=missing-profile", "-Werror=coverage-mismatch"):
            self.assertIn(flag, used)
        self.assertFalse(any("Wno" in flag or "fast-math" == flag.lstrip("-") for flag in used))

    def test_actual_build_paths_and_child_isolation(self):
        text = PATH.read_text(encoding="utf8")
        tree = ast.parse(text)
        functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
        build = ast.get_source_segment(text, functions["build"])
        worker = ast.get_source_segment(text, functions["worker"])
        self.assertIn('[cxx, *flags, "-c", ENTRY, "-o", "kernel.o"]', build)
        self.assertIn('[cxx, *flags, "-shared", "-static", "kernel.o", "-o", "kernel.dll"]', build)
        self.assertIn('for phase, using in (("generate", False), ("use", True))', build)
        self.assertIn('record["profiles"] == generated_profiles', build)
        self.assertIn('result["cases"] == reference', build)
        self.assertIn('"No profiles flushed at normal training-process exit"', build)
        self.assertIn('sim.run_one(left, right, **kwargs)', worker)
        self.assertIn('== 1, "Runtime identity not authenticated"', worker)
        self.assertIn('== 0,\n                "Scene not admitted by generated backend', worker)
        self.assertIn('"Worker must execute the frozen staged copy"', worker)
        self.assertNotIn("collect_profiles(", text)
        self.assertNotIn("import step2", text)
        self.assertNotIn("import build_native_hot_lto", text)
        self.assertNotIn("run_batch(", text)
        self.assertNotIn("timing_ab.json", text)
        self.assertNotIn("gate.json", text)

    def test_pointerfree_identity_copies_instead_of_rebinding_live_buffers(self):
        tree = ast.parse(PATH.read_text(encoding="utf8"))
        node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "packed_identity")
        body = ast.get_source_segment(PATH.read_text(encoding="utf8"), node)
        self.assertIn("bytearray(bytes(handle.side))", body)
        self.assertIn('("items", "cells_xy", "affected_groups", "activation_order")', body)
        self.assertIn('("_items_buf", "_cells_buf", "_aff_buf", "_ao_buf")', body)
        self.assertNotIn("setattr", body)
        self.assertEqual(D.json_hash({"a": 1, "b": 2}), D.json_hash({"b": 2, "a": 1}))

    def test_training_profile_preimage_is_exported_before_samepath_recompile(self):
        text = PATH.read_text(encoding="utf8")
        self.assertIn('archive_files(out / "generated-profiles.zip"', text)
        self.assertIn('stage.rglob("*.gcno")', text)
        self.assertIn('record["profile_archive_sha256"] = sha(out / "generated-profiles.zip")', text)
        self.assertIn('if not using:', text)
        self.assertIn('profile_note_files=notes', text)
        self.assertIn('lib.stage0_abi_version() == 1', text)
        self.assertIn('"Adapter default runtime differs"', text)

    def test_ordinary_source_archive_rejects_wrong_manifest_or_wrong_actual_bytes(self):
        sources = {"native_sim_cpp/static_v1/kernel_api.cpp": hashlib.sha256(b"actual source").hexdigest()}
        for mode in ("valid", "wrong_manifest", "wrong_bytes"):
            data = io.BytesIO()
            manifest = sources if mode != "wrong_manifest" else {**sources, "extra.hpp": "0" * 64}
            with zipfile.ZipFile(data, "w") as archive:
                archive.writestr("build_identity.json", json.dumps({"identity": {"sources": manifest}}))
                archive.writestr(next(iter(sources)), b"wrong source" if mode == "wrong_bytes" else b"actual source")
            data.seek(0)
            with self.subTest(mode=mode):
                if mode == "valid":
                    D.verify_ordinary_source_archive(data, sources)
                else:
                    with self.assertRaises(ValueError):
                        D.verify_ordinary_source_archive(data, sources)

    def test_existing_3_2_GiB_admission_and_2_GiB_reserve_remain_separate_checks(self):
        self.assertEqual(D.START_AVAILABLE, int(3.2 * 2 ** 30))
        text = PATH.read_text(encoding="utf8")
        self.assertNotIn('rss >', text)
        self.assertNotIn('compiler_tree_rss_budget_bytes', text)
        self.assertIn('free >= 2 * GIB', text)
        self.assertIn('memory_poll_s=.5', text)

    def test_launch_OSError_records_exact_command_before_reraising(self):
        error = OSError(193, "bad executable image;pure fake launch")
        saved = []
        logs = []
        state = types.SimpleNamespace(stopped=False, joined=False)
        class Event:
            def set(self): state.stopped = True
        class Thread:
            def __init__(self, **kwargs): pass
            def start(self): pass  # No actual thread or subprocess.
            def join(self): state.joined = True
        class Output:
            def __init__(self, name=""): self.name = name
            def __truediv__(self, name): return Output(name)
            def write_text(self, text, **kwargs): logs.append((self.name, text))
        tool = types.SimpleNamespace(checked_run=lambda *args: (_ for _ in ()).throw(error))
        fake_psutil = types.SimpleNamespace(virtual_memory=lambda: types.SimpleNamespace(available=8 * 2 ** 30))
        with patch.dict("sys.modules", {"psutil": fake_psutil}), \
             patch.object(D.threading, "Event", Event), patch.object(D.threading, "Thread", Thread), \
             patch.object(D.time, "monotonic", return_value=100.0), \
             patch.object(D, "save_new", side_effect=lambda path, value: saved.append((path.name, value))):
            with self.assertRaises(OSError) as caught:
                D.run_bounded(tool, ["compiler.exe", "-c", "kernel.cpp"], Path("D:/fixed"), 30, 200, Output(), "generate-compile")
        self.assertIs(caught.exception, error)
        self.assertTrue(state.stopped and state.joined)
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0][0], "generate-compile.command.json")
        record = saved[0][1]
        self.assertEqual(record["command"], ["compiler.exe", "-c", "kernel.cpp"])
        self.assertEqual(Path(record["cwd"]), Path("D:/fixed"))
        self.assertEqual(record["budget_s"], 30)
        self.assertEqual(record["launch_exception"]["errno"], 193)
        self.assertIsNone(record["exit_code"])
        self.assertFalse(record["performance_sample"])
        self.assertEqual(logs, [("generate-compile.log", "")])


if __name__ == "__main__":
    unittest.main(verbosity=2)
