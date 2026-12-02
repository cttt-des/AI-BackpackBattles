"""Exercise strict replay conflicts and real-file input validation, without DLLs."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "_native_regeneration_tested", ROOT / "native_sim_cpp/tools/rebuild_native_1110.py")
REBUILD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = REBUILD
SPEC.loader.exec_module(REBUILD)


class StrictPatchTests(unittest.TestCase):
    def test_new_source_units_cannot_hide_outside_the_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "gen/shards/known.cpp"
            target.parent.mkdir(parents=True)
            target.write_bytes(b"// known\n")
            expected = {"gen/shards/known.cpp": REBUILD.sha(target.read_bytes())}
            REBUILD.check_source_inventory(root, expected)
            for name in ("extra.cpp", "extra.hpp", "extra.gd"):
                unexpected = target.parent / name
                with self.subTest(name=name):
                    try:
                        unexpected.write_bytes(b"// unlisted\n")
                        with self.assertRaisesRegex(REBUILD.ReplayError, "inventory changed"):
                            REBUILD.check_source_inventory(root, expected)
                    finally:
                        unexpected.unlink()
            REBUILD.check_source_inventory(root, expected)

    def test_roundtrip_keeps_mixed_newline_contract_and_final_line(self):
        before = b"head\r\nkeep\nold\r\nlast"
        after = b"head\r\nkeep\nnew\r\nlast"
        patch = REBUILD.make_patch(before, after, "gen/test.cpp")
        self.assertEqual(REBUILD.apply_patch_exact(before, patch, "gen/test.cpp"), after)
        self.assertIn(b"No newline at end of file", patch)

    def test_context_conflict_does_not_search_a_later_matching_copy(self):
        before = b"head\nkeep\nold\ntail\n"
        after = b"head\nkeep\nnew\ntail\n"
        patch = REBUILD.make_patch(before, after, "gen/test.cpp")
        with self.assertRaises(REBUILD.ReplayError):
            REBUILD.apply_patch_exact(b"inserted\n" + before, patch, "gen/test.cpp")

    def test_entire_file_replacement_is_rejected(self):
        before, after = b"first\nsecond\n", b"replacement\n"
        patch = REBUILD.make_patch(before, after, "gen/test.cpp")
        with self.assertRaisesRegex(REBUILD.ReplayError, "whole-file replacement"):
            REBUILD.apply_patch_exact(before, patch, "gen/test.cpp")

    def test_typed_field_is_rejected_before_an_unrelated_patch_can_reset_it(self):
        before = b"gd::GdVal f_value;\nkeep\nold\ntail\n"
        after = b"gd::GdVal f_value;\nkeep\nnew\ntail\n"
        patch = REBUILD.make_patch(before, after, "gen/test.hpp")
        spec = dict(path="gen/test.hpp", patch="postgen/test.patch",
                    before_sha256=REBUILD.sha(before), after_sha256=REBUILD.sha(after),
                    patch_sha256=REBUILD.sha(patch))
        typed = before.replace(b"gd::GdVal f_value;", b"double f_value;")
        with self.assertRaisesRegex(REBUILD.ReplayError, "patch preimage"):
            REBUILD.apply_bound_patch(typed, patch, spec)
        self.assertIn(b"double f_value;", typed)

    def test_paths_cannot_escape_recipe_root(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(REBUILD.ReplayError):
                REBUILD.safe_path(Path(directory), "../../unowned")


class PreflightMutationTests(unittest.TestCase):
    def test_actual_changed_input_support_generator_and_patch_all_stop(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "repo"
            recipe_dir = Path(directory) / "recipe"
            originals = {
                "native_sim_cpp/gd_core/CoreItem.gd": b"extends Reference\n",
                "native_sim_cpp/tools/gd_to_cpp.py": b"old generator\nkeep\n",
                "native_sim_cpp/versions/1.1.10/gd_rt.hpp": b"support\n",
            }
            for name, data in originals.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            generated = root / "native_sim_cpp/versions/1.1.10/gen/test.cpp"
            generated.parent.mkdir(parents=True)
            generated.write_bytes(b"frozen generated output\n")
            output = {"gen/test.cpp": REBUILD.sha(generated.read_bytes()),
                      "gd_rt.hpp": REBUILD.sha(originals["native_sim_cpp/versions/1.1.10/gd_rt.hpp"])}
            manifest_data = REBUILD.json_bytes(dict(files=output))
            manifest = root / "docs/manifest.json"
            manifest.parent.mkdir(parents=True)
            manifest.write_bytes(manifest_data)
            before = originals["native_sim_cpp/tools/gd_to_cpp.py"]
            after = before.replace(b"old", b"new")
            patch = REBUILD.make_patch(before, after, "tools/gd_to_cpp.py")
            recipe_dir.mkdir()
            patch_path = recipe_dir / "generator.patch"
            patch_path.write_bytes(patch)
            generator = dict(repository_path="native_sim_cpp/tools/gd_to_cpp.py", path="tools/gd_to_cpp.py",
                             patch="generator.patch", patch_sha256=REBUILD.sha(patch),
                             before_sha256=REBUILD.sha(before), after_sha256=REBUILD.sha(after))
            recipe = dict(schema=1, game_version="1.1.10", target_manifest_path="docs/manifest.json",
                          frozen_source_root="native_sim_cpp/versions/1.1.10",
                          target_manifest_sha256=REBUILD.sha(manifest_data), expected_output_sha256=output,
                          repository_gd_root="native_sim_cpp", repository_gd_sha256={
                              "gd_core/CoreItem.gd": REBUILD.sha(originals["native_sim_cpp/gd_core/CoreItem.gd"])},
                          generator=generator, gd_adaptations=[], postgen_patches=[], support_inputs={
                              "gd_rt.hpp": dict(path="native_sim_cpp/versions/1.1.10/gd_rt.hpp",
                                                sha256=REBUILD.sha(originals["native_sim_cpp/versions/1.1.10/gd_rt.hpp"]))})
            recipe_data = REBUILD.json_bytes(recipe)
            (recipe_dir / "recipe.json").write_bytes(recipe_data)
            (recipe_dir / "recipe.lock.json").write_bytes(REBUILD.json_bytes(dict(recipe_sha256=REBUILD.sha(recipe_data))))
            REBUILD.preflight(root, recipe_dir)
            for path in [*(root / n for n in originals), generated, manifest, patch_path, recipe_dir / "recipe.json"]:
                with self.subTest(path=str(path)):
                    original = path.read_bytes()
                    try:
                        path.write_bytes(original + b"\nchanged\n")
                        with self.assertRaises(REBUILD.ReplayError):
                            REBUILD.preflight(root, recipe_dir)
                    finally:
                        path.write_bytes(original)
            REBUILD.preflight(root, recipe_dir)


if __name__ == "__main__":
    unittest.main()
