"""Isolated static519 PGO/LTO driver. No compilation occurs on import or plan.

Root first freezes reviewed519 sources and ordinary semantic evidence with
`plan`; `build` must run inside ONE run_native_managed.py session. Results here
are build/training evidence, never strict2604 acceptance or timing samples.
"""
from __future__ import annotations

import argparse
import ctypes as ct
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import shutil
import sys
import threading
import time
import zipfile

ROOT = Path(__file__).resolve().parents[4]
ENTRY = "native_sim_cpp/static_v1/kernel_api.cpp"
RULES = "native_sim_cpp/static_v1/generator/rules.hpp"
BINDING = "backpack_native/sim.py"
RUNTIME = "backpack_native/gd_core_runtime.json"
REAL200 = "output/_v1110/native_perf50/damage_domain_consumers_20261129/cached_real200_jobs.json"
TRAIN600 = "output/_v1110/native_perf50/bottleneck_reassessment_20261128/training_inputs.json"
SUPPORT = ("tools/build_native_runtime.py", "output/_v1110/run_native_managed.py",
           "output/_v1110/native_build_storage.py", "output/_v1110/native_storage_hook/sitecustomize.py",
           "simulator/__init__.py", "simulator/gd_core_engine.py", BINDING, RUNTIME,
           REAL200, TRAIN600, "output/_v1110/static_v1/wave2/build_static_final.py")
BASE = ("-std=c++20", "-O3", "-g0", "-march=skylake", "-mprefer-vector-width=128",
        "-ffp-contract=off", "-fno-fast-math", "-Wa,-mbig-obj", "-flto=1",
        "-static-libgcc", "-static-libstdc++", "-flto-partition=none")
GIB = 2 ** 30
START_AVAILABLE = int(3.2 * GIB)
SCHEMA = "static519-pgo-lto-v1"
COMPILE_ENV = ("PATH", "GCC_EXEC_PREFIX", "COMPILER_PATH", "LIBRARY_PATH", "CPATH",
               "CPLUS_INCLUDE_PATH", "C_INCLUDE_PATH", "MAKE", "MAKEFLAGS")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def json_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                    allow_nan=False).encode()).hexdigest()


def save_new(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def bytes_new(path, value):
    with Path(path).open("xb") as stream:
        stream.write(value)


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def safe_relative(root, value):
    path = (root / value).resolve()
    require(path.is_relative_to(root.resolve()), "Path escapes frozen root")
    return path


def closed519(root):
    text = (root / RULES).read_text(encoding="utf8")
    match = re.search(r"inline constexpr std::array<bool,\s*519>\s+body_closed\s*=\s*\{([^}]+)\}", text)
    require(match is not None, "Actual generated519 body_closed table missing")
    values = [x.strip() for x in match[1].split(",") if x.strip()]
    require(len(values) == 519 and all(x == "true" for x in values), "All519 bodies must be closed before final PGO")


def profile_diagnostic(text):
    # Missing/mismatched profiles are a failed build, never a quiet fallback.
    return bool(re.search(r"warning:[^\n]*(?:profil(?:e|ing)|coverage)|"
                          r"(?:profil(?:e|ing)|coverage)[^\n]*(?:not found|missing|mismatch|corrupt|different checksum|error)",
                          text, re.IGNORECASE))


def phase_flags(profile, using):
    flag = "-fprofile-use=" if using else "-fprofile-generate="
    extra = ("-fprofile-partial-training", "-Werror=missing-profile", "-Werror=coverage-mismatch") if using else ()
    return [*BASE, flag + profile.as_posix(), *extra]


def verify_ordinary_source_archive(path, sources):
    with zipfile.ZipFile(path) as archive:
        identity = json.loads(archive.read("build_identity.json"))
        require(identity["identity"]["sources"] == sources, "Ordinary candidate source closure differs")
        for name, expected in sources.items():
            require(hashlib.sha256(archive.read(name)).hexdigest() == expected, "Ordinary archived source differs: " + name)


def verify_frozen(plan, root):
    require(plan["schema"] == SCHEMA and plan["frozen"] is True, "Not an approved frozen build plan")
    require(plan["closed_kind_count"] == 519 and plan["attestation"] == "Root-reviewed519-and-ordinary-semantics", "Prerequisite attestation missing")
    require(set(plan["support"]) == set(SUPPORT), "Frozen Python/data support inventory incomplete")
    for name, expected in (plan["sources"] | plan["support"]).items():
        require(sha(safe_relative(root, name)) == expected, "Frozen input changed: " + name)
    closed519(root)
    require(plan["source_fingerprint"] == json_hash(plan["sources"]), "Invalid source fingerprint")
    require(plan["base_flags"] == list(BASE), "Unreviewed compiler flags")
    for value in plan["budgets"].values():
        require(type(value) is int and 0 < value <= 7200, "Invalid frozen budget")
    require(set(plan["budgets"]) == {"compile_s", "link_s", "train_s", "validate_s", "total_s"}, "Budget schema changed")
    require(plan["resources"] == dict(compile_workers=1, lto_workers=1, native_workers=1, priority="BelowNormal",
            start_available_bytes=START_AVAILABLE, minimum_reserve_bytes=2 * GIB), "Resource policy changed")


def make_plan(args):
    # Safe helper module: its ordinary/old build branches are never called.
    tool = load_module("_static_final_build_helpers", ROOT / "tools/build_native_runtime.py")
    closed519(ROOT)
    source = {p.relative_to(ROOT).as_posix(): digest for p, digest in sorted(tool.source_closure(ROOT / ENTRY).items())}
    cxx = Path(shutil.which(args.cxx) or args.cxx).resolve()
    require(cxx.is_file() and str(cxx).isascii(), "Need actual ASCII-path MinGW compiler")
    require(args.attest_reviewed_519, "Root must attest accepted Source review and ordinary semantic evidence")
    require(args.out.resolve().is_relative_to((ROOT / "output/_v1110/static_v1").resolve())
            and args.out.suffix == ".json", "New plan must stay in static_v1")
    evidence = {}
    for key, value in (("source_review", args.source_review), ("ordinary_semantics", args.ordinary_semantics)):
        path = value.resolve()
        require(path.is_file() and path.is_relative_to(ROOT), "Evidence must be an existing repository artifact")
        json.loads(path.read_bytes())
        evidence[key] = dict(path=path.relative_to(ROOT).as_posix(), sha256=sha(path))
    for key, value in (("ordinary_dll", args.ordinary_dll), ("ordinary_sources", args.ordinary_sources)):
        path = value.resolve()
        require(path.is_file() and path.is_relative_to(ROOT), "Need actual isolated ordinary artifact/archive")
        evidence[key] = dict(path=path.relative_to(ROOT).as_posix(), sha256=sha(path))
    # Reuse the ordinary builder's real frozen closure, not an old candidate
    # label or a human-supplied count. Semantic acceptance is still Root's job.
    verify_ordinary_source_archive(args.ordinary_sources, source)
    plan = dict(schema=SCHEMA, frozen=True, closed_kind_count=519,
                attestation="Root-reviewed519-and-ordinary-semantics", prerequisites=evidence,
                prerequisite_scope="Root attests these actual same-source receipts;driver binds bytes,does not infer semantic acceptance from arbitrary JSON schemas",
                sources=source, source_fingerprint=json_hash(source),
                support={name: sha(ROOT / name) for name in SUPPORT},
                compiler=dict(path=str(cxx), sha256=sha(cxx)), base_flags=list(BASE),
                compiler_environment={key: os.environ.get(key) for key in COMPILE_ENV},
                budgets=dict(compile_s=args.compile_seconds, link_s=args.link_seconds,
                             train_s=args.train_seconds, validate_s=args.validate_seconds, total_s=args.total_seconds),
                resources=dict(compile_workers=1, lto_workers=1, native_workers=1, priority="BelowNormal",
                               start_available_bytes=START_AVAILABLE, minimum_reserve_bytes=2 * GIB),
                training=dict(real200_cases=200, training_cases=600, repetitions=1, performance_samples=0),
                final_acceptance="pending;requires new optimized519 strict2604,appropriate directed checks and frozen performance protocol;never overwrites active DLL")
    verify_frozen(plan, ROOT)
    save_new(args.out, plan)
    print(json.dumps(dict(plan=str(args.out), sha256=sha(args.out), source_fingerprint=plan["source_fingerprint"])))


def managed_session():
    import psutil
    require(os.name == "nt", "This driver targets the reviewed Windows MinGW ABI")
    value = os.environ.get("NATIVE_BUILD_SESSION")
    require(bool(value), "Use output/_v1110/run_native_managed.py;no nested workspace")
    path = Path(value).resolve()
    owned = Path("D:/CodexNativeBuilds/work").resolve()
    require(path != owned and path.is_relative_to(owned) and str(path).isascii(), "Unexpected managed session")
    marker = json.loads((path / ".native_owner.json").read_bytes())
    owner = psutil.Process(marker["pid"])
    require(abs(owner.create_time() - marker["created"]) < .01, "Managed owner identity changed")
    require(owner.pid in {p.pid for p in psutil.Process().parents()}, "Managed owner is not a live ancestor")
    for sibling in owned.iterdir():
        other = sibling / ".native_owner.json"
        if sibling == path or not other.is_file():
            continue
        data = json.loads(other.read_bytes())
        try:
            active = abs(psutil.Process(data["pid"]).create_time() - data["created"]) < .01
        except psutil.NoSuchProcess:
            active = False
        require(not active, "Another live managed session exists;do not overlap native work")
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    return path


def run_bounded(tool, command, cwd, seconds, deadline, out, label):
    import psutil
    require(psutil.virtual_memory().available >= START_AVAILABLE, "Need3.2GiB available at admission,then maintain2GiB reserve")
    remaining = min(seconds, int(deadline - time.monotonic()))
    require(remaining > 0, "Frozen total budget exhausted")
    stop = threading.Event()
    violation = []
    available = [psutil.virtual_memory().available]
    peak_tree_rss = [0]

    def monitor():
        while not stop.wait(.5):
            free = psutil.virtual_memory().available
            available[0] = min(available[0], free)
            children = psutil.Process().children(recursive=True)
            rss = 0
            for child in children:
                try:
                    rss += child.memory_info().rss
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            peak_tree_rss[0] = max(peak_tree_rss[0], rss)
            if free >= 2 * GIB:
                continue
            violation.append("2GiB reserve exhausted")
            for child in reversed(children):
                try:
                    child.kill()
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            return

    watcher = threading.Thread(target=monitor, daemon=True)
    watcher.start()
    launch_error = None
    attempted_at = time.monotonic()
    try:
        record = tool.checked_run(list(map(str, command)), cwd, remaining)
    except OSError as error:
        # Popen may fail before checked_run has any process/result to return.
        # Preserve the actual attempted command below, then rethrow unchanged.
        launch_error = error
        record = dict(exit_code=None, elapsed_s=time.monotonic() - attempted_at,
                      output="", launch_exception=dict(type=type(error).__name__,
                          message=str(error), repr=repr(error), errno=error.errno,
                          winerror=getattr(error, "winerror", None)))
    finally:
        stop.set()
        watcher.join()
    record.update(command=list(map(str, command)), cwd=str(cwd), budget_s=remaining,
                  reserve_violations=violation, minimum_available_bytes=available[0],
                  sampled_peak_tree_rss_bytes=peak_tree_rss[0], memory_poll_s=.5, performance_sample=False)
    save_new(out / (label + ".command.json"), record)
    (out / (label + ".log")).write_text(record["output"], encoding="utf8")
    if launch_error is not None:
        raise launch_error
    require(record["exit_code"] == 0 and not record.get("timed_out") and not violation,
            "Managed phase failed: " + label)
    require(not profile_diagnostic(record["output"]), "Profile diagnostic is fatal: " + label)
    return record["output"].strip()


def archive_files(destination, rows):
    with zipfile.ZipFile(destination, "x", compression=zipfile.ZIP_DEFLATED) as bundle:
        for name, path, expected in rows:
            require(sha(path) == expected, "Archive input changed: " + str(path))
            bundle.write(path, name)
            require(sha(path) == expected, "Archive source changed during copy")


def profile_inventory(root):
    return {p.relative_to(root).as_posix(): sha(p) for p in sorted(root.rglob("*")) if p.is_file()}


def build(args):
    session = managed_session()
    require(not any(key.startswith("GCOV_") for key in os.environ), "Do not remap or hide profile output through GCOV environment")
    plan_raw = args.plan.read_bytes()
    plan = json.loads(plan_raw)
    verify_frozen(plan, ROOT)
    require(plan["compiler_environment"] == {key: os.environ.get(key) for key in COMPILE_ENV}, "Compiler environment changed since plan")
    tool = load_module("_static_final_current_helpers", ROOT / "tools/build_native_runtime.py")
    closure = {p.relative_to(ROOT).as_posix(): value for p, value in tool.source_closure(ROOT / ENTRY).items()}
    require(closure == plan["sources"], "Quoted source closure differs from frozen plan")
    for row in plan["prerequisites"].values():
        require(sha(ROOT / row["path"]) == row["sha256"], "Prerequisite evidence changed")
    out = args.out.resolve()
    require(out.is_relative_to((ROOT / "output/_v1110/static_v1").resolve()), "Artifacts must stay in static_v1;no active DLL path")
    out.mkdir(parents=True, exist_ok=False)
    work = session / "static-final-pgo"
    work.mkdir(exist_ok=False)
    stage = work / "source"
    stage.mkdir()
    profiles = work / "profiles"
    profiles.mkdir()
    bytes_new(out / "frozen_plan.json", plan_raw)
    source_rows = []
    for name, expected in (plan["sources"] | plan["support"]).items():
        target = stage / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
        require(sha(target) == expected, "Input changed while staging: " + name)
        source_rows.append((name, target, expected))
    # gd_core_engine's default runtime lookup stays within the frozen stage.
    runtime_copy = stage / "assets/gd_core_runtime.json"
    runtime_copy.parent.mkdir(exist_ok=True)
    shutil.copyfile(stage / RUNTIME, runtime_copy)
    source_rows.append(("assets/gd_core_runtime.json", runtime_copy, plan["support"][RUNTIME]))
    archive_files(out / "sources.zip", source_rows)
    tool = load_module("_static_final_staged_helpers", stage / "tools/build_native_runtime.py")
    cxx = Path(plan["compiler"]["path"])
    require(sha(cxx) == plan["compiler"]["sha256"], "Compiler changed")
    deadline = time.monotonic() + plan["budgets"]["total_s"]
    receipt = dict(status="failed", semantic_acceptance=False, performance_samples=0,
                   plan_sha256=hashlib.sha256(plan_raw).hexdigest(), managed_session=str(session),
                   source_archive_sha256=sha(out / "sources.zip"), source_fingerprint=plan["source_fingerprint"],
                   stages=[], note="Fresh isolated build only;strict2604/directed/performance acceptance remains separate")
    toolchain_rows = [("g++.exe", cxx, sha(cxx))]
    try:
        version = run_bounded(tool, [cxx, "-v"], stage, 30, deadline, out, "compiler-version")
        tools = {}
        for name in ("cc1plus", "lto1", "lto-wrapper", "collect2", "as", "ld"):
            value = run_bounded(tool, [cxx, "-print-prog-name=" + name], stage, 30, deadline, out, "compiler-" + name)
            path = Path(shutil.which(value) or value).resolve()
            require(path.is_file(), "Cannot identify compiler component: " + name)
            tools[name] = dict(path=str(path), sha256=sha(path))
            toolchain_rows.append((name + "/" + path.name, path, sha(path)))
        for name in ("libgcov.a", "libgcc.a", "libstdc++.a"):
            value = run_bounded(tool, [cxx, "-print-file-name=" + name], stage, 30, deadline, out, "compiler-" + name)
            path = Path(value).resolve()
            require(path.is_file(), "Cannot identify static compiler library: " + name)
            tools[name] = dict(path=str(path), sha256=sha(path))
            toolchain_rows.append(("libraries/" + name, path, sha(path)))
        save_new(out / "compiler.json", dict(driver=plan["compiler"], version=version, components=tools,
                    python=dict(executable=sys.executable, sha256=sha(sys.executable), version=sys.version),
                    scope="Actual compiler binaries/static libs preserved;Windows OS and complete system header SDK are external environment,not a hermetic SDK release"))
        archive_files(out / "compiler.zip", toolchain_rows)
        frozen = stage / "static-final-plan.json"
        bytes_new(frozen, plan_raw)
        worker = stage / "output/_v1110/static_v1/wave2/build_static_final.py"
        for phase, using in (("generate", False), ("use", True)):
            verify_frozen(plan, stage)
            flags = phase_flags(profiles, using)
            # BOTH phases use precisely the same relative input/output/cwd.
            # Never relocate profile paths or rename an object for profile-use.
            run_bounded(tool, [cxx, *flags, "-c", ENTRY, "-o", "kernel.o"], stage,
                        plan["budgets"]["compile_s"], deadline, out, phase + "-compile")
            object_sha = sha(stage / "kernel.o")
            run_bounded(tool, [cxx, *flags, "-shared", "-static", "kernel.o", "-o", "kernel.dll"], stage,
                        plan["budgets"]["link_s"], deadline, out, phase + "-link")
            artifact = out / ("instrumented.dll" if not using else "candidate_pgo_lto.dll")
            shutil.copyfile(stage / "kernel.dll", artifact)
            budget = plan["budgets"]["validate_s" if using else "train_s"]
            result_path = out / (phase + "-workload.json")
            run_bounded(tool, [sys.executable, "-u", "-X", "utf8", worker, "_worker",
                               "--plan", frozen, "--dll", stage / "kernel.dll", "--out", result_path],
                        stage, budget, deadline, out, phase + "-workload")
            result = json.loads(result_path.read_bytes())
            require(result["passed"] is True and len(result["cases"]) == 800, "Incomplete training/validation")
            require(result["dll_sha256"] == sha(artifact), "Worker loaded a different DLL")
            record = dict(phase=phase, flags=flags, object_sha256=object_sha, artifact_sha256=sha(artifact),
                          workload_sha256=sha(result_path), profiles=profile_inventory(profiles))
            receipt["stages"].append(record)
            if not using:
                require(any(name.endswith(".gcda") for name in record["profiles"]), "No profiles flushed at normal training-process exit")
                require(all((profiles / name).stat().st_size > 0 for name in record["profiles"]), "Empty profile")
                reference = result["cases"]
                generated_profiles = record["profiles"]
                notes = {p.relative_to(stage).as_posix(): sha(p) for p in sorted(stage.rglob("*.gcno"))}
                record["profile_note_files"] = notes
                # Preserve the exact generate/train preimage before recompiling
                # the same object/output paths, even if profile-use later fails.
                archive_files(out / "generated-profiles.zip",
                              [("data/" + name, profiles / name, value) for name, value in generated_profiles.items()] +
                              [("notes/" + name, stage / name, value) for name, value in notes.items()])
                record["profile_archive_sha256"] = sha(out / "generated-profiles.zip")
            else:
                require(result["cases"] == reference, "Optimized800 packed inputs/results differ from instrumented build")
                require(record["profiles"] == generated_profiles, "Profile-use binary unexpectedly wrote/changed gcda")
        verify_frozen(plan, ROOT)
        require(args.plan.read_bytes() == plan_raw, "Build plan changed during build")
        require(sha(cxx) == plan["compiler"]["sha256"], "Compiler changed during build")
        for row in tools.values():
            require(sha(row["path"]) == row["sha256"], "Compiler component changed during build")
        receipt["status"] = "build-and800-differential-passed"
    finally:
        inventory = profile_inventory(profiles)
        notes = {p.relative_to(stage).as_posix(): sha(p) for p in sorted(stage.rglob("*.gcno"))}
        archive_files(out / "profiles.zip", [("data/" + name, profiles / name, digest) for name, digest in inventory.items()] +
                      [("notes/" + name, stage / name, digest) for name, digest in notes.items()])
        receipt.update(profile_archive_sha256=sha(out / "profiles.zip"), profile_files=inventory,
                       profile_note_files=notes,
                       exported_files={p.name: sha(p) for p in out.iterdir() if p.is_file()})
        save_new(out / "build_receipt.json", receipt)


def packed_identity(handle):
    raw = bytearray(bytes(handle.side))
    for field in ("items", "cells_xy", "affected_groups", "activation_order"):
        offset = getattr(type(handle.side), field).offset
        raw[offset:offset + ct.sizeof(ct.c_void_p)] = b"\0" * ct.sizeof(ct.c_void_p)
    parts = {"side_without_addresses": raw.hex()}
    for field in ("_items_buf", "_cells_buf", "_aff_buf", "_ao_buf"):
        value = getattr(handle, field)
        parts[field] = bytes(value).hex() if value is not None else ""
    return json_hash(parts)


def worker(args):
    # This child is the ONLY DLL-loading path. A normal child exit flushes the
    # instrumented DLL's libgcov data before the parent starts profile-use.
    session = managed_session()
    require(ROOT.resolve() == (session / "static-final-pgo/source").resolve(), "Worker must execute the frozen staged copy")
    require(args.dll.resolve() == (ROOT / "kernel.dll").resolve()
            and args.plan.resolve() == (ROOT / "static-final-plan.json").resolve(), "Worker path must be the fixed staged ABI DLL/plan")
    plan = json.loads(args.plan.read_bytes())
    verify_frozen(plan, ROOT)
    require(sha(ROOT / "assets/gd_core_runtime.json") == plan["support"][RUNTIME], "Adapter default runtime differs")
    sys.path.insert(0, str(ROOT))
    module = load_module("_static_final_abi", ROOT / BINDING)
    sim = module.NativeSimulator(lib_path=args.dll.resolve(), runtime_path=ROOT / RUNTIME)
    require(ct.sizeof(module.BattleResult) == 400, "BattleResult ABI changed")
    lib = sim.lib
    lib.stage0_abi_version.argtypes = []
    lib.stage0_abi_version.restype = ct.c_int32
    require(lib.stage0_abi_version() == 1, "Static CABI version changed")
    lib.static_v1_authenticate_runtime_sha256.argtypes = [ct.c_char_p]
    lib.static_v1_authenticate_runtime_sha256.restype = ct.c_int32
    require(lib.static_v1_authenticate_runtime_sha256(plan["support"][RUNTIME].encode()) == 1, "Runtime identity not authenticated")
    lib.gd_sim_last_error.argtypes = []
    lib.gd_sim_last_error.restype = ct.c_int32
    lib.gd_static_v1_admission.argtypes = [ct.POINTER(module.PackedSide), ct.POINTER(module.PackedSide), ct.POINTER(module.BattleOptions)]
    lib.gd_static_v1_admission.restype = ct.c_int32
    for name in ("gd_sim_set_dbg_events", "gd_sim_set_dbg_item_origins", "gd_stage0_oracle_enable", "gd_static_assembly_enable"):
        function = getattr(lib, name)
        function.argtypes = [ct.c_int32]
        function(0)
    cached = json.loads((ROOT / REAL200).read_bytes())
    training = json.loads((ROOT / TRAIN600).read_bytes())
    require(cached["binding_sha256"] == plan["support"][BINDING] and cached["runtime_sha256"] == plan["support"][RUNTIME], "Cached packing producer identity changed")
    require(len(cached["jobs"]) == len(cached["case_hashes"]) == 200, "Not frozen real200")
    require(len(training["players"]) == 3 and len(training["pool"]) == 100 and training["seeds"] == 2, "Not frozen training600")
    cases = []

    def run_case(key, left, right, options, expected=None):
        kwargs = dict(options)
        plain = {k: v for k, v in kwargs.items() if k not in ("training", "replay_initial")}
        opts = sim.make_options(**plain)
        require(lib.gd_static_v1_admission(ct.byref(left.side), ct.byref(right.side), ct.byref(opts)) == 0,
                "Scene not admitted by generated backend: " + key)
        outcome = sim.run_one(left, right, **kwargs)
        require(lib.gd_sim_last_error() == 0, "Actual CABI rejected scene: " + key)
        require(outcome.ticks > 0 and math.isfinite(outcome.combat_time) and outcome.combat_time > 0
                and not outcome.timed_out and not outcome.formal_ev_capped, "Training case not naturally complete: " + key)
        raw = bytes(outcome)
        digest = hashlib.sha256(raw).hexdigest()
        require(expected is None or digest == expected, "Original real200400B mismatch: " + key)
        cases.append(dict(case_id=key, player=packed_identity(left), opponent=packed_identity(right),
                          options=json_hash(options), effective_options_sha256=hashlib.sha256(bytes(opts)).hexdigest(),
                          result_sha256=digest, ticks=outcome.ticks))

    for index, job in enumerate(cached["jobs"]):
        sides = []
        for positional, keywords in job["side_calls"]:
            keywords = dict(keywords)
            require(keywords.get("strict", True) is True, "Cannot drop unknown items during training")
            keywords["strict"] = True
            sides.append(sim.pack_side(*positional, **keywords))
        require(len(sides) == 2, "Cached side count changed")
        run_case(job["case_id"], *sides, job["options"], expected=cached["case_hashes"][index])
    players = [sim.pack_side(x, strict=True) for x in training["players"]]
    opponents = [sim.pack_side(x, strict=True) for x in training["pool"]]
    for pi, player in enumerate(players):
        for oi, opponent in enumerate(opponents):
            for sd in range(training["seeds"]):
                options = dict(seed=int(training["seed_base"]) + oi * 100 + sd, round_id=player.round_id, training=True)
                run_case(f"training600/{pi}/{oi}/{sd}", player, opponent, options)
    save_new(args.out, dict(passed=True, dll_sha256=sha(args.dll), cases=cases, performance_samples=0,
                           scope="Actual public ABI scenes;200 original cached400B checks plus600 training-mode scenes;not strict event acceptance"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    p = commands.add_parser("plan", help="Read-only freeze;no DLL load or compiler invocation")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--cxx", default="D:/mingw64/bin/g++.exe")
    p.add_argument("--source-review", type=Path, required=True)
    p.add_argument("--ordinary-semantics", type=Path, required=True)
    p.add_argument("--ordinary-dll", type=Path, required=True)
    p.add_argument("--ordinary-sources", type=Path, required=True)
    p.add_argument("--attest-reviewed-519", action="store_true")
    for name, default in (("compile", 1800), ("link", 900), ("train", 300), ("validate", 300), ("total", 6000)):
        p.add_argument("--" + name + "-seconds", type=int, default=default)
    b = commands.add_parser("build", help="One managed generate/train/use/LTO scope;no deployment")
    b.add_argument("--plan", type=Path, required=True)
    b.add_argument("--out", type=Path, required=True)
    w = commands.add_parser("_worker", help=argparse.SUPPRESS)
    w.add_argument("--plan", type=Path, required=True)
    w.add_argument("--dll", type=Path, required=True)
    w.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    {"plan": make_plan, "build": build, "_worker": worker}[args.action](args)


if __name__ == "__main__":
    main()
