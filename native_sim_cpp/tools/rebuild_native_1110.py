"""Audit/replay the frozen 1.1.10 generator in an isolated managed workspace.

This entry point never compiles or loads a native library.  The audit command
measures the missing text transformation before a replay recipe is adopted.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import re
import shutil
import sys


REPO = Path(__file__).resolve().parents[2]
SOURCE = REPO / "native_sim_cpp/versions/1.1.10"
HISTORICAL = REPO / "output/_v1110/sim_native/native_sim_cpp"
GENERATOR = REPO / "native_sim_cpp/tools/gd_to_cpp.py"
MANIFEST = REPO / "docs/validation/native_1_1_10_source.json"
RECIPE = REPO / "native_sim_cpp/generation/1.1.10"


class ReplayError(ValueError):
    """An input or transformation no longer matches the frozen recipe."""


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def json_bytes(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf8")


def check_bytes(data: bytes, digest: str, label: str) -> bytes:
    actual = sha(data)
    if actual != digest:
        raise ReplayError(f"SHA mismatch for {label}: expected {digest}, got {actual}")
    return data


def safe_path(root: Path, relative: str) -> Path:
    if "\\" in relative or not relative or Path(relative).is_absolute():
        raise ReplayError(f"Invalid relative path: {relative!r}")
    path = (root / relative).resolve()
    if path == root.resolve() or not path.is_relative_to(root.resolve()):
        raise ReplayError(f"Path escapes its root: {relative!r}")
    return path


def make_patch(before: bytes, after: bytes, relative: str) -> bytes:
    """Standard unified diff, including explicit missing-final-newline markers."""
    lines = difflib.unified_diff(before.decode("utf8").splitlines(keepends=True),
                                 after.decode("utf8").splitlines(keepends=True),
                                 fromfile="a/" + relative, tofile="b/" + relative, n=3)
    output = []
    for line in lines:
        output.append(line)
        if not line.endswith("\n"):
            output.append("\n\\ No newline at end of file\n")
    return "".join(output).encode("utf8")


def apply_patch_exact(before: bytes, patch: bytes, relative: str) -> bytes:
    """Apply exactly at recorded offsets; never search, fuzz, or reset a file.

    Bytes in unchanged lines retain their line endings.  Context/removal lines
    must match verbatim, including CRLF versus LF.  Whole-file replacement
    hunks are rejected: a replay must retain original generated text.
    """
    source = before.decode("utf8").splitlines(keepends=True)
    lines = patch.decode("utf8").splitlines(keepends=True)
    expected_headers = ["--- a/" + relative + "\n", "+++ b/" + relative + "\n"]
    if lines[:2] != expected_headers:
        raise ReplayError(f"Unexpected patch headers for {relative}")
    cursor = 0
    output = []
    index = 2
    removed_total = 0
    hunk_count = 0
    while index < len(lines):
        header = re.fullmatch(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@\n", lines[index])
        if not header:
            raise ReplayError(f"Malformed hunk header for {relative}: {lines[index]!r}")
        old_start, old_count, new_start, new_count = (
            int(header[1]), int(header[2] or 1), int(header[3]), int(header[4] or 1))
        old_offset = old_start - 1 if old_count else old_start
        new_offset = new_start - 1 if new_count else new_start
        if old_offset < cursor or old_offset > len(source):
            raise ReplayError(f"Invalid/overlapping hunk offset for {relative}")
        output.extend(source[cursor:old_offset])
        if len(output) != new_offset:
            raise ReplayError(f"New hunk offset mismatch for {relative}")
        index += 1
        body = []
        while index < len(lines) and not lines[index].startswith("@@ "):
            line = lines[index]
            if line == "\\ No newline at end of file\n":
                if not body or not body[-1][1].endswith("\n"):
                    raise ReplayError(f"Invalid missing-newline marker for {relative}")
                body[-1] = (body[-1][0], body[-1][1][:-1])
            elif line[:1] in (" ", "+", "-"):
                body.append((line[0], line[1:]))
            else:
                raise ReplayError(f"Malformed patch content for {relative}")
            index += 1
        old = [text for kind, text in body if kind in (" ", "-")]
        new = [text for kind, text in body if kind in (" ", "+")]
        if len(old) != old_count or len(new) != new_count:
            raise ReplayError(f"Hunk length mismatch for {relative}")
        if source[old_offset:old_offset + old_count] != old:
            raise ReplayError(f"Context/removal conflict for {relative} at line {old_start}")
        removed_total += sum(kind == "-" for kind, _ in body)
        output.extend(new)
        cursor = old_offset + old_count
        hunk_count += 1
    if not hunk_count or (source and removed_total >= len(source)):
        raise ReplayError(f"Refuse empty patch or whole-file replacement for {relative}")
    output.extend(source[cursor:])
    return "".join(output).encode("utf8")


def apply_bound_patch(before: bytes, patch: bytes, spec: dict) -> bytes:
    check_bytes(before, spec["before_sha256"], "patch preimage " + spec["path"])
    check_bytes(patch, spec["patch_sha256"], "patch " + spec["patch"])
    after = apply_patch_exact(before, patch, spec["path"])
    return check_bytes(after, spec["after_sha256"], "patch result " + spec["path"])


def gd_files(root: Path) -> dict[str, Path]:
    return {p.relative_to(root).as_posix(): p
            for directory in ("gd_core", "gd_core_items")
            for p in sorted((root / directory).rglob("*.gd"))}


def managed_workspace(name: str) -> Path:
    session = os.environ.get("NATIVE_BUILD_SESSION")
    if not session:
        raise ValueError("Run through output/_v1110/run_native_managed.py")
    base = Path(session).resolve()
    allowed = Path("D:/CodexNativeBuilds/work").resolve()
    if not base.is_relative_to(allowed) or not str(base).isascii():
        raise ValueError("Managed workspace must be an ASCII child of the D: work root")
    target = base / name
    target.mkdir()
    return target


def load_generator(path: Path):
    spec = importlib.util.spec_from_file_location("_native1110_generator", path)
    if spec is None or spec.loader is None:
        raise ValueError("Cannot load generator")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def audit() -> dict:
    work = managed_workspace("regeneration-audit")
    staged = work / "input"
    staged.mkdir()
    base_files = gd_files(REPO / "native_sim_cpp")
    historical_files = gd_files(HISTORICAL)
    if set(base_files) != set(historical_files) or len(base_files) != 663:
        raise ValueError("Unexpected GDScript input inventory")
    adaptations = []
    for name, path in base_files.items():
        before = path.read_bytes()
        after = historical_files[name].read_bytes()
        destination = staged / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(after)
        if before != after:
            adaptations.append(dict(path=name, before_sha256=sha(before), after_sha256=sha(after)))
    script = staged / "tools/gd_to_cpp.py"
    script.parent.mkdir()
    # This is a candidate source, not an assertion that its postprocessing is complete.
    script.write_bytes((HISTORICAL / "tools/gd_to_cpp.py").read_bytes())
    builtin = staged / "native_sim/builtin_syms.hpp"
    builtin.parent.mkdir()
    shutil.copyfile(SOURCE / "builtin_syms.hpp", builtin)
    generator = load_generator(script)
    order, by_name = generator.scan_and_parse()
    generator.generate_cpp(order, by_name)
    manifest = json.loads(MANIFEST.read_bytes())
    expected = manifest["files"]
    actual_root = staged / "native_sim"
    expected_gen = {n for n in expected if n.startswith("gen/")}
    actual_gen = {p.relative_to(actual_root).as_posix()
                  for p in (actual_root / "gen").rglob("*") if p.is_file()}
    if expected_gen != actual_gen:
        raise ValueError("Unexpected generated file inventory")
    rows = []
    for name in sorted(expected_gen):
        before = (actual_root / name).read_bytes()
        after = (SOURCE / name).read_bytes()
        if sha(after) != expected[name]:
            raise ValueError(f"Frozen target changed: {name}")
        if before == after:
            continue
        old_lines = before.decode("utf8").splitlines()
        new_lines = after.decode("utf8").splitlines()
        delta = list(difflib.unified_diff(old_lines, new_lines, fromfile=name, tofile=name, n=3))
        rows.append(dict(path=name, before_sha256=sha(before), after_sha256=sha(after),
                         before_lines=len(old_lines), after_lines=len(new_lines),
                         added_lines=sum(x.startswith("+") and not x.startswith("+++") for x in delta),
                         removed_lines=sum(x.startswith("-") and not x.startswith("---") for x in delta),
                         diff_lines=len(delta), newline_only=old_lines == new_lines))
    result = dict(command="audit", generated_classes=len(order), gd_input_files=len(base_files),
                  gd_adaptations=adaptations, generator_sha256=sha(script.read_bytes()),
                  target_manifest_sha256=sha(MANIFEST.read_bytes()), generated_files=len(expected_gen),
                  changed_generated_files=len(rows), changed=rows,
                  added_lines=sum(r["added_lines"] for r in rows),
                  removed_lines=sum(r["removed_lines"] for r in rows),
                  generated_root=str(actual_root), isolated_text_only=True,
                  no_native_compilation_or_execution=True)
    (work / "audit.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    return result


def freeze_recipe(audit_root: Path) -> dict:
    """One-time recipe preparation; never needed by a normal replay."""
    if RECIPE.exists():
        raise ReplayError("Recipe already exists; review a new version instead of overwriting")
    audit_data = json.loads((audit_root / "audit.json").read_bytes())
    check_bytes(MANIFEST.read_bytes(), audit_data["target_manifest_sha256"], "audit target manifest")
    frozen = json.loads(MANIFEST.read_bytes())["files"]
    before_root = REPO / "native_sim_cpp"
    staged = audit_root / "input"
    inputs = gd_files(before_root)
    if set(inputs) != set(gd_files(staged)) or len(inputs) != 663:
        raise ReplayError("Audit input inventory changed")
    pending = {}

    def describe(name: str, before: bytes, after: bytes, patch_name: str, provenance: str) -> dict:
        patch = make_patch(before, after, name)
        if apply_patch_exact(before, patch, name) != after:
            raise ReplayError("Patch round trip failed: " + name)
        pending[patch_name] = patch
        return dict(path=name, patch=patch_name, patch_sha256=sha(patch),
                    before_sha256=sha(before), after_sha256=sha(after),
                    provenance=provenance)

    gd_adaptations = []
    for name, path in inputs.items():
        before, after = path.read_bytes(), (staged / name).read_bytes()
        if before != after:
            check_bytes(after, next(r["after_sha256"] for r in audit_data["gd_adaptations"]
                                    if r["path"] == name), "adapted GD " + name)
            gd_adaptations.append(describe(name, before, after, "gd/" + name + ".patch",
                                           "output/_v1110/sim_native/native_sim_cpp/" + name))
    generator_after = (staged / "tools/gd_to_cpp.py").read_bytes()
    generator_spec = describe("tools/gd_to_cpp.py", GENERATOR.read_bytes(), generator_after,
                              "generator/math_rng.patch",
                              "output/_v1110/sim_native/native_sim_cpp/tools/gd_to_cpp.py")
    generated_root = staged / "native_sim"
    generated = {n: sha((generated_root / n).read_bytes()) for n in frozen if n.startswith("gen/")}
    postgen = []
    for name in sorted(generated):
        before, after = (generated_root / name).read_bytes(), (SOURCE / name).read_bytes()
        check_bytes(after, frozen[name], "target " + name)
        if before != after:
            postgen.append(describe(name, before, after, "postgen/" + name + ".patch",
                                    "native_sim_cpp/versions/1.1.10/" + name))
    support = {n: dict(path="native_sim_cpp/versions/1.1.10/" + n, sha256=digest)
               for n, digest in frozen.items() if not n.startswith("gen/")}
    for name, spec in support.items():
        check_bytes((SOURCE / name).read_bytes(), spec["sha256"], "support " + name)
    recipe = dict(schema=1, game_version="1.1.10", purpose="frozen zero-typing replay only",
                  frozen_source_root="native_sim_cpp/versions/1.1.10",
                  target_manifest_path=MANIFEST.relative_to(REPO).as_posix(),
                  target_manifest_sha256=sha(MANIFEST.read_bytes()),
                  target_dll_sha256=json.loads(MANIFEST.read_bytes())["dll_sha256"],
                  repository_gd_root="native_sim_cpp",
                  repository_gd_sha256={n: sha(p.read_bytes()) for n, p in inputs.items()},
                  gd_adaptations=gd_adaptations,
                  generator=dict(repository_path=GENERATOR.relative_to(REPO).as_posix(), **generator_spec),
                  raw_generated_sha256=generated, postgen_patches=postgen,
                  support_inputs=support, expected_output_sha256=frozen,
                  patch_policy="Exact complete preimage SHA, exact offsets/context, exact result SHA; no fuzz, search, fallback, or full-file reset.",
                  typing_policy="Not a typing migration. Any generated change, including a typed field, conflicts with the raw-generation hash before postprocessing; no GdVal restoration is attempted.",
                  provenance_notes=[
                      "Inputs are identified by hashes and the 16 explicit adaptation patches, not by directory/version names.",
                      "Current repository generator already includes the scoped live EventBus listener loop repair; math_rng.patch adds global seed/randi lowering.",
                      "Postgen patches are the readable cumulative delta to the independently frozen v3 source manifest; they include historical fixes and optimizations, not newly proven speedups.",
                      "20 non-generated files are explicit source inputs, not outputs claimed to be generated.",
                      "694 generated outputs include 677 byte-identical raw outputs and 17 strictly patched outputs.",
                      "A future typed generator must explicitly forward-port affected transforms; this recipe cannot silently accept it."])
    if len(gd_adaptations) != 16 or len(postgen) < 17 or len(support) != 20:
        raise ReplayError("Unexpected recipe scope")
    pending["recipe.json"] = json_bytes(recipe)
    pending["recipe.lock.json"] = json_bytes(dict(recipe_sha256=sha(pending["recipe.json"])))
    RECIPE.mkdir(parents=True)
    for name, data in pending.items():
        destination = safe_path(RECIPE, name)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
    return dict(recipe=str(RECIPE), gd_adaptations=len(gd_adaptations), postgen_patches=len(postgen),
                patch_bytes=sum(len(v) for k, v in pending.items() if k.endswith(".patch")),
                recipe_sha256=sha(pending["recipe.json"]), ready_for_typing=False)


def load_recipe(path: Path) -> tuple[dict, bytes]:
    data = (path / "recipe.json").read_bytes()
    lock = json.loads((path / "recipe.lock.json").read_bytes())
    check_bytes(data, lock["recipe_sha256"], "recipe.json")
    recipe = json.loads(data)
    if recipe["schema"] != 1 or recipe["game_version"] != "1.1.10":
        raise ReplayError("Unsupported recipe")
    return recipe, data


def check_source_inventory(root: Path, expected: dict) -> None:
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    if actual != set(expected):
        missing = sorted(set(expected) - actual)
        extra = sorted(actual - set(expected))
        raise ReplayError(f"Frozen source inventory changed: missing={missing[:8]}, extra={extra[:8]}")


def preflight(repo_root: Path, recipe_dir: Path) -> tuple:
    """Read-only validation shared by replay and actual-file mutation tests."""
    recipe, recipe_bytes = load_recipe(recipe_dir)
    check_bytes(safe_path(repo_root, recipe["target_manifest_path"]).read_bytes(),
                recipe["target_manifest_sha256"], "target manifest")
    manifest = json.loads(safe_path(repo_root, recipe["target_manifest_path"]).read_bytes())
    if manifest["files"] != recipe["expected_output_sha256"]:
        raise ReplayError("Manifest/recipe output inventories differ")
    reference_root = safe_path(repo_root, recipe["frozen_source_root"])
    check_source_inventory(reference_root, manifest["files"])
    for name, digest in manifest["files"].items():
        check_bytes(safe_path(reference_root, name).read_bytes(), digest, "frozen source " + name)
    source_root = safe_path(repo_root, recipe["repository_gd_root"])
    inputs = gd_files(source_root)
    if set(inputs) != set(recipe["repository_gd_sha256"]):
        raise ReplayError("GDScript source inventory changed")
    # Validate everything before executing even the text-only generator.
    source_data = {n: check_bytes(p.read_bytes(), recipe["repository_gd_sha256"][n], n)
                   for n, p in inputs.items()}
    generator_spec = recipe["generator"]
    generator_data = check_bytes(safe_path(repo_root, generator_spec["repository_path"]).read_bytes(),
                                 generator_spec["before_sha256"], "repository generator")
    support_data = {n: check_bytes(safe_path(repo_root, spec["path"]).read_bytes(), spec["sha256"], n)
                    for n, spec in recipe["support_inputs"].items()}
    patch_specs = [*recipe["gd_adaptations"], generator_spec, *recipe["postgen_patches"]]
    patches = {spec["patch"]: check_bytes(safe_path(recipe_dir, spec["patch"]).read_bytes(),
                                          spec["patch_sha256"], spec["patch"]) for spec in patch_specs}
    return recipe, recipe_bytes, source_data, generator_data, support_data, patches


def replay(recipe_dir: Path = RECIPE) -> tuple[dict, Path]:
    recipe, recipe_bytes, source_data, generator_data, support_data, patches = preflight(REPO, recipe_dir)
    generator_spec = recipe["generator"]
    work = managed_workspace("regeneration-replay")
    staged = work / "input"
    staged.mkdir()
    adapted = dict(source_data)
    for spec in recipe["gd_adaptations"]:
        adapted[spec["path"]] = apply_bound_patch(adapted[spec["path"]], patches[spec["patch"]], spec)
    for name, data in adapted.items():
        target = safe_path(staged, name)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    generator_data = apply_bound_patch(generator_data, patches[generator_spec["patch"]], generator_spec)
    script = staged / "tools/gd_to_cpp.py"
    script.parent.mkdir()
    script.write_bytes(generator_data)
    output = staged / "native_sim"
    output.mkdir()
    (output / "builtin_syms.hpp").write_bytes(support_data["builtin_syms.hpp"])
    generator = load_generator(script)
    order, by_name = generator.scan_and_parse()
    generator.generate_cpp(order, by_name)
    actual_gen = {p.relative_to(output).as_posix() for p in (output / "gen").rglob("*") if p.is_file()}
    if actual_gen != set(recipe["raw_generated_sha256"]):
        raise ReplayError("Generated output inventory changed")
    raw_generated = {}
    for name, digest in recipe["raw_generated_sha256"].items():
        data = safe_path(output, name).read_bytes()
        check_bytes(data, digest, "raw generated output (typing requires reviewed forward-port) " + name)
        raw_generated[name] = sha(data)
        if name == "gen/hdrs/Gd__gd_core__CoreItem.hpp":
            (work / "negative_raw_CoreItem.hpp").write_bytes(data)
    applied = []
    for spec in recipe["postgen_patches"]:
        destination = safe_path(output, spec["path"])
        data = apply_bound_patch(destination.read_bytes(), patches[spec["patch"]], spec)
        destination.write_bytes(data)
        applied.append({k: spec[k] for k in ("path", "patch", "patch_sha256", "before_sha256", "after_sha256")})
    for name, data in support_data.items():
        destination = safe_path(output, name)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
    actual = {p.relative_to(output).as_posix(): sha(p.read_bytes()) for p in output.rglob("*") if p.is_file()}
    if actual != recipe["expected_output_sha256"]:
        raise ReplayError("Final 714-file output differs from the frozen manifest")
    receipt = dict(passed=True, zero_typing_only=True, ready_for_typing=False,
                   recipe_sha256=sha(recipe_bytes), target_manifest_sha256=recipe["target_manifest_sha256"],
                   reference_dll_sha256=recipe["target_dll_sha256"],
                   environment=dict(python=platform.python_version(), system=platform.system()),
                   repository_gd_sha256=recipe["repository_gd_sha256"],
                   adapted_gd_sha256={n: sha(data) for n, data in adapted.items()},
                   generator_before_sha256=generator_spec["before_sha256"],
                   generator_after_sha256=sha(generator_data),
                   input_and_generator_patches=[{k: s[k] for k in ("path", "patch", "patch_sha256", "before_sha256", "after_sha256")}
                                                for s in [*recipe["gd_adaptations"], generator_spec]],
                   raw_generated_sha256=raw_generated, postgen_patches=applied,
                   support_input_sha256={n: sha(data) for n, data in support_data.items()},
                   output_sha256=actual, output_count=len(actual), generated_classes=len(order),
                   output_directory=str(output), no_native_compilation_or_execution=True,
                   limitation="Exact zero-typing replay; future typed changes require explicitly reviewed transform changes.")
    (work / "replay_receipt.json").write_bytes(json_bytes(receipt))
    return receipt, work


def negative_checks(recipe_dir: Path, work: Path) -> dict:
    """Mutation checks reuse one generated tree; no repeated generation."""
    recipe, _ = load_recipe(recipe_dir)
    results = {}

    def rejected(label, operation):
        try:
            operation()
        except ReplayError as exc:
            results[label] = dict(rejected=True, reason=str(exc))
        else:
            raise ReplayError("Negative check unexpectedly accepted: " + label)

    # Copy only text inputs, then mutate actual files seen by the replay's own
    # preflight. Originals and all historical evidence remain untouched.
    probe_repo = work / "negative_repository"
    paths = {recipe["target_manifest_path"], recipe["generator"]["repository_path"]}
    paths.update(recipe["frozen_source_root"] + "/" + name for name in recipe["expected_output_sha256"])
    paths.update(recipe["repository_gd_root"] + "/" + name for name in recipe["repository_gd_sha256"])
    paths.update(spec["path"] for spec in recipe["support_inputs"].values())
    for name in sorted(paths):
        destination = safe_path(probe_repo, name)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(safe_path(REPO, name).read_bytes())
    probe_recipe = work / "negative_recipe"
    shutil.copytree(recipe_dir, probe_recipe)
    preflight(probe_repo, probe_recipe)

    def mutate_file(label, path):
        original = path.read_bytes()
        try:
            path.write_bytes(original + b"\n// injected change\n")
            rejected(label, lambda: preflight(probe_repo, probe_recipe))
        finally:
            path.write_bytes(original)

    first_gd = next(iter(recipe["repository_gd_sha256"]))
    mutate_file("gd_input_changed", safe_path(probe_repo, recipe["repository_gd_root"] + "/" + first_gd))
    mutate_file("support_source_changed", safe_path(probe_repo, recipe["support_inputs"]["gd_rt.hpp"]["path"]))
    mutate_file("generated_source_changed", safe_path(probe_repo, recipe["frozen_source_root"] + "/gen/hdrs/Gd__gd_core__CoreItem.hpp"))
    mutate_file("generator_changed", safe_path(probe_repo, recipe["generator"]["repository_path"]))
    mutate_file("recipe_changed", probe_recipe / "recipe.json")
    mutate_file("target_manifest_changed", safe_path(probe_repo, recipe["target_manifest_path"]))
    unexpected = safe_path(probe_repo, recipe["frozen_source_root"] + "/gen/shards/unlisted.cpp")
    unexpected.parent.mkdir(parents=True, exist_ok=True)
    try:
        unexpected.write_bytes(b"// unlisted compiler input\n")
        rejected("unlisted_build_input_added", lambda: preflight(probe_repo, probe_recipe))
    finally:
        unexpected.unlink()
    spec = next(s for s in recipe["postgen_patches"] if s["path"].endswith("CoreItem.hpp"))
    raw = (work / "negative_raw_CoreItem.hpp").read_bytes()
    patch = safe_path(recipe_dir, spec["patch"]).read_bytes()
    mutate_file("patch_bytes_changed", safe_path(probe_recipe, spec["patch"]))
    if b"gd::GdVal f_descriptor;" not in raw:
        raise ReplayError("Typed-field negative probe anchor changed")
    typed = raw.replace(b"gd::GdVal f_descriptor;", b"double f_descriptor;", 1)
    rejected("typed_field_before_postgen", lambda: apply_bound_patch(typed, patch, spec))
    rejected("typed_field_raw_generation_gate", lambda: check_bytes(typed, recipe["raw_generated_sha256"][spec["path"]], "injected typed raw header"))
    # Exercise context matching independently of the complete-file SHA guard.
    context = next(line[1:] for line in patch.splitlines(keepends=True) if line.startswith(b" ") and line[1:].strip())
    rejected("context_conflict", lambda: apply_patch_exact(raw.replace(context, b"    // injected context conflict\r\n", 1), patch, spec["path"]))
    if b"double f_descriptor;" not in typed:
        raise ReplayError("Typed probe was unexpectedly overwritten")
    result = dict(passed=all(v["rejected"] for v in results.values()), checks=results,
                  native_execution=False, typed_input_not_overwritten=True)
    (work / "negative_checks.json").write_bytes(json_bytes(result))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("audit", "freeze-recipe", "replay", "self-test"))
    parser.add_argument("--audit-root", type=Path)
    parser.add_argument("--recipe", type=Path, default=RECIPE)
    args = parser.parse_args()
    if args.command == "audit":
        result = audit()
        concise = {k: v for k, v in result.items() if k not in ("changed", "gd_adaptations")}
        concise["largest_changes"] = sorted(result["changed"], key=lambda r: r["diff_lines"], reverse=True)[:8]
    elif args.command == "freeze-recipe":
        if args.audit_root is None:
            parser.error("freeze-recipe requires --audit-root")
        concise = freeze_recipe(args.audit_root.resolve())
    else:
        result, work = replay(args.recipe.resolve())
        concise = {k: result[k] for k in ("passed", "zero_typing_only", "ready_for_typing", "output_count", "recipe_sha256", "output_directory")}
        if args.command == "self-test":
            concise["negative_checks"] = negative_checks(args.recipe.resolve(), work)
    print(json.dumps(concise, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
