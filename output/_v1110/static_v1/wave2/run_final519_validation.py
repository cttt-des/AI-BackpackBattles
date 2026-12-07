"""One final PGO519 strict2604 batch plus unchanged stamina1;no deployment.

Run only through run_native_managed.py. Import/text preflight loads no DLL.
Fresh directories and one admission lock preserve failures. A later explicit
--retry-failed-from may replay only failed completed records,never old passes.
Root reviews receipts and issues any final certificate separately.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[4]
W = Path(__file__).resolve().parent
A = W / "artifacts"
PLAN = A / "final519_validation_driver_plan.json"
PGO = A / "final519_pgo_attempt2"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def load(path):
    return json.loads(Path(path).read_bytes())


def ref(path):
    return {"path": str(path), "sha256": sha(path)}


def create(path, value):
    with Path(path).open("x", encoding="utf8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def ids_hash(ids):
    return hashlib.sha256(json.dumps(ids, separators=(",", ":")).encode()).hexdigest()


def frozen_inputs():
    cfg = load(PLAN)
    require(cfg["driver_sha256"] == sha(__file__), "Reviewed runner changed")
    for path, expected in cfg["protected"].items():
        require(sha(ROOT / path) == expected, "Protected input changed: " + path)
    plan = load(A / "chess519_pre_native_plan.json")
    require(plan["eligible_originals"] == 2604 and plan["source_kinds"] == 519, "Not final519 membership plan")
    jobs_path = Path(plan["full_usable_jobs"]["path"])
    require(sha(jobs_path) == plan["full_usable_jobs"]["sha256"] == cfg["full_jobs"]["sha256"], "Full usable jobs changed")
    jobs = load(jobs_path)
    ids = [cid for row in jobs["jobs"] for cid in row["case_ids"]]
    audit = load(ROOT / plan["audit"]["path"])
    original = [row["case_id"] for row in audit["cases"]]
    require(len(ids) == len(set(ids)) == len(original) == 2604 and set(ids) == set(original), "Not exact canonical2604 membership")
    require(ids_hash(ids) == cfg["full_jobs"]["ordered_ids_sha256"], "Frozen prepared order changed")
    repair = load(Path(plan["input_repairs"]["path"]))
    require(sha(Path(plan["input_repairs"]["path"])) == plan["input_repairs"]["sha256"], "run948 repair manifest changed")
    require(len(repair["repairs"]) == 1 and repair["repairs"][0]["case_id"] == "run948_r18", "Repair scope changed")
    target = repair["repairs"][0]["replacement_job"]
    actual = [j for j in jobs["jobs"] if "run948_r18" in j["case_ids"]]
    require(len(actual) == 1 and actual[0]["case_ids"] == ["run948_r18"] and all(Path(actual[0][k]).resolve() == Path(target[k]).resolve() for k in ("cases_json", "fights_root", "align_root", "original_dir")), "run948 repaired job differs")
    for row in cfg["run948_leaf_bindings"]:
        require(sha(row["path"]) == row["sha256"], "run948 actual leaf/repair evidence changed: " + row["path"])
    return cfg, jobs_path, jobs, ids, repair


def pgo_candidate(cfg):
    receipt_path = PGO / "build_receipt.json"
    receipt = load(receipt_path)
    frozen_path = PGO / "frozen_plan.json"
    frozen = load(frozen_path)
    require(receipt["status"] == "build-and800-differential-passed" and receipt["performance_samples"] == 0,
            "PGO generate/train/use800 did not complete successfully")
    require(receipt["plan_sha256"] == sha(frozen_path) and frozen["schema"] == "static519-pgo-lto-v1" and
            frozen["frozen"] is True and frozen["closed_kind_count"] == 519, "PGO frozen plan mismatch")
    require(frozen["attestation"] == "Root-reviewed519-and-ordinary-semantics", "Ordinary semantic prerequisite not attested")
    require(receipt["source_fingerprint"] == frozen["source_fingerprint"], "PGO source fingerprint mismatch")
    fingerprint = hashlib.sha256(json.dumps(frozen["sources"], sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    require(fingerprint == receipt["source_fingerprint"], "Invalid source closure fingerprint")
    header = cfg["rule_header_sha256"]
    require(frozen["sources"]["native_sim_cpp/static_v1/generator/rules.hpp"] == header, "PGO is not reviewed game519 Source")
    for name, row in frozen["prerequisites"].items():
        require(sha(ROOT / row["path"]) == row["sha256"], "PGO ordinary prerequisite changed: " + name)
    ordinary = frozen["prerequisites"]["ordinary_sources"]
    with zipfile.ZipFile(ROOT / ordinary["path"]) as archive:
        identity = json.loads(archive.read("build_identity.json"))
        require(identity["identity"]["sources"] == frozen["sources"], "Ordinary/PGO source closure differs")
        for name, expected in frozen["sources"].items():
            require(hashlib.sha256(archive.read(name)).hexdigest() == expected, "Ordinary source bytes differ: " + name)
    require(sha(PGO / "sources.zip") == receipt["source_archive_sha256"], "PGO source archive changed")
    with zipfile.ZipFile(PGO / "sources.zip") as archive:
        for name, expected in (frozen["sources"] | frozen["support"]).items():
            require(hashlib.sha256(archive.read(name)).hexdigest() == expected, "PGO archived input differs: " + name)
    stages = receipt["stages"]
    require([row["phase"] for row in stages] == ["generate", "use"], "PGO stage order changed")
    for phase, count in (("generate", 800), ("use", 800)):
        data = load(PGO / (phase + "-workload.json"))
        stage = stages[0 if phase == "generate" else 1]
        require(sha(PGO / (phase + "-workload.json")) == stage["workload_sha256"] and data["passed"] is True and
                len(data["cases"]) == count, "PGO workload receipt incomplete")
    require(load(PGO / "generate-workload.json")["cases"] == load(PGO / "use-workload.json")["cases"], "PGO800 differential no longer matches")
    dll = PGO / "candidate_pgo_lto.dll"
    require(sha(dll) == stages[1]["artifact_sha256"] == receipt["exported_files"][dll.name] == load(PGO / "use-workload.json")["dll_sha256"], "PGO candidate DLL identity differs")
    return dll, {"receipt": ref(receipt_path), "frozen_plan": ref(frozen_path), "source_archive": ref(PGO / "sources.zip"), "candidate": ref(dll)}


def managed():
    import psutil
    require(os.name == "nt", "Reviewed Windows ABI only")
    value = os.environ.get("NATIVE_BUILD_SESSION")
    require(bool(value), "Use existing run_native_managed.py")
    session = Path(value).resolve()
    require(session.is_relative_to(Path("D:/CodexNativeBuilds/work").resolve()) and str(session).isascii(), "Not managed ASCII workspace")
    marker = load(session / ".native_owner.json")
    owner = psutil.Process(marker["pid"])
    require(abs(owner.create_time() - marker["created"]) < .01 and owner.pid in {p.pid for p in psutil.Process().parents()}, "Managed owner identity/ancestry mismatch")
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    return session


def git_state():
    directory = ROOT / ".git"
    if directory.is_file():
        text = directory.read_text(encoding="utf8").strip()
        require(text.startswith("gitdir: "), "Unknown .git indirection")
        directory = (ROOT / text[8:]).resolve()
    state = {name: ref(directory / name) if (directory / name).is_file() else None for name in ("HEAD", "index")}
    head = directory / "HEAD"
    if head.is_file() and head.read_text(encoding="utf8").startswith("ref: "):
        target = head.read_text(encoding="utf8").strip()[5:]
        resolved = directory / target
        state["symbolic_HEAD_target"] = ref(resolved) if resolved.is_file() else None
        state["packed_refs"] = ref(directory / "packed-refs") if (directory / "packed-refs").is_file() else None
    return state


def check_record(path, cid, candidate_sha, original=True):
    row = load(path)
    require(row.get("caseId" if original else "fixture_id") == cid and row["category"] == "pass", "Case failed: " + cid)
    fields = ("result_400B_first", "reference_raw_events_first", "strict_gem_first", "strict_item_first") if original else ("result_400B_first", "raw_events_first")
    for key in fields:
        require(key in row and row[key] is None, "Missing/mismatching strict field: " + cid + "/" + key)
    require(len(bytes.fromhex(row["candidate_result_abi_hex"])) == 400 and row["candidate_result_abi_hex"] == row["reference_result_abi_hex"], "400B mismatch: " + cid)
    if original:
        require(row["natural_ending_match"] is True and row["winner_match"] is True and not row["missing_fields"] and row["native_last_error"] == 0, "Original termination/origin input mismatch: " + cid)
    phases = row["candidate_snapshots"]
    require(row["phase_check"]["executed"] is True and row["phase_check"]["passed"] is True and
            phases["status"] == 0 and phases["phase_mask"] == 63 and phases["count"] == 6 and
            [x["phase"] for x in phases["snapshots"]] == [1, 2, 3, 4, 5, 6], "Incomplete six-phase RNG/FP: " + cid)
    assembly = row["assembly_check"]
    require(assembly["executed"] is True and assembly["passed"] is True and assembly["reference_certified"] is True and
            assembly["candidate_loaded"]["sha256"] == candidate_sha, "Strict assembly failed: " + cid)
    return ref(path)


def launch(command, cwd, out):
    record = {"command": command, "cwd": str(cwd), "performance_sample": False}
    try:
        with (out / "stdout.log").open("x", encoding="utf8") as stream:
            result = subprocess.run(command, cwd=cwd, stdout=stream, stderr=subprocess.STDOUT,
                                    creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        record["exit_code"] = result.returncode
    except OSError as error:
        record.update(exit_code=None, exception={"type": type(error).__name__, "message": str(error), "errno": error.errno, "winerror": getattr(error, "winerror", None)})
        create(out / "command.json", record)
        raise
    create(out / "command.json", record)
    require(record["exit_code"] == 0, "Verifier subprocess failed;preserve output: " + str(out))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=A / "final519_validation_1")
    parser.add_argument("--retry-failed-from", type=Path)
    args = parser.parse_args()
    session = managed()
    cfg, jobs_path, jobs, full_ids, _ = frozen_inputs()
    dll, pgo = pgo_candidate(cfg)
    candidate_sha = sha(dll)
    out = args.out.resolve()
    require(out.is_relative_to(A.resolve()) and not out.exists(), "Validation requires new isolated artifact directory")
    selected = list(full_ids)
    previous = None
    if args.retry_failed_from:
        previous = args.retry_failed_from.resolve()
        prior = load(previous / "result.json")
        require(prior["status"] == "failed" and prior["candidate"]["sha256"] == candidate_sha and
                prior["full_jobs_sha256"] == sha(jobs_path), "Retry identity differs")
        prior_admission = load(previous / "admission.json")
        require(sha(previous / "admission.json") == prior["admission"]["sha256"] and
                prior_admission["driver_plan"]["sha256"] == sha(PLAN), "Prior admission/config changed")
        inventory = prior["attempt_case_inventory"]
        require(sha(inventory["path"]) == inventory["sha256"], "Prior case inventory changed")
        certified = {Path(r["path"]).name: r for r in load(inventory["path"])}
        for cid in full_ids:
            old_path = previous / "canonical" / (cid + ".json")
            require(old_path.name in certified and sha(old_path) == certified[old_path.name]["sha256"], "Prior canonical record changed: " + cid)
            if load(old_path)["category"] == "pass":
                check_record(old_path, cid, candidate_sha)
        # Only completed,explicitly failed records. Missing/crashed records need
        # a separate Root decision,never automatic replay of already-passed cases.
        require(all((previous / "canonical" / (cid + ".json")).is_file() for cid in full_ids), "Cannot infer failure-only retry from incomplete original batch")
        selected = [cid for cid in full_ids if load(previous / "canonical" / (cid + ".json"))["category"] != "pass"]
        require(bool(selected) or not (previous / "stamina" / "summary.json").is_file() or load(previous / "stamina" / "summary.json")["passed"] != 1, "No explicitly failed group to retry")
    out.mkdir()
    if previous is None:
        create(A / "final519_validation_full_admission_lock.json", {"candidate": ref(dll), "out": str(out), "full_jobs": ref(jobs_path), "ordered_ids_sha256": ids_hash(full_ids)})
    else:
        create(A / ("final519_retry_" + sha(previous / "result.json")[:20] + ".admission.json"), {"prior_result": ref(previous / "result.json"), "out": str(out), "failed_only_ids": selected})
        filtered = {"schema": 1, "jobs": [{**j, "case_ids": [cid for cid in j["case_ids"] if cid in set(selected)]} for j in jobs["jobs"]]}
        filtered["jobs"] = [j for j in filtered["jobs"] if j["case_ids"]]
        jobs_path = out / "failed_only_jobs.json"
        create(jobs_path, filtered)
    before_git = git_state()
    admission = {"status": "admitted-before-any-battle", "runner": ref(__file__), "driver_plan": ref(PLAN), "candidate": ref(dll), "PGO": pgo,
                 "full_jobs_sha256": cfg["full_jobs"]["sha256"], "jobs": ref(jobs_path), "selected_ids": selected, "original2604_exact_membership": True,
                 "retry_failed_from": str(previous) if previous else None, "managed_session": str(session), "git_before": before_git,
                 "strict400B_Raw_origins_6phase_assembly": True, "stamina_fixture": cfg["directed_stamina"], "bag_socket_variant_added": False,
                 "invalid_chess_gem_retraction": cfg["invalid_chess_gem_retraction"], "timing_samples": 0, "certificate": False}
    create(out / "admission.json", admission)
    result = {"status": "failed", "candidate": ref(dll), "full_jobs_sha256": cfg["full_jobs"]["sha256"], "admission": ref(out / "admission.json"), "groups": [], "certificate": False, "timing_samples": 0}
    base = [sys.executable, "-u", "-X", "utf8", str(ROOT / "tools/_cpp_verify_events.py"), "--dll", str(dll),
            "--runtime-data", str(ROOT / "backpack_native/gd_core_runtime.json"), "--reference-dll", str(ROOT / "backpack_native/libgdcore.dll"),
            "--oracle-dll", str(ROOT / "output/_v1110/native_perf50/stage0_20261203/oracle_build/diagnostic.dll"),
            "--assembly-reference-dll", str(ROOT / cfg["assembly_reference"]["path"]), "--assembly-reference-gate", str(ROOT / cfg["assembly_gate"]["path"]),
            "--reference-cache", str(ROOT / "output/_v1110/static_v1/references"), "--strict-item-origins", "--strict-gem-origins", "--below-master"]
    try:
        group = out / "canonical"
        # The verifier itself creates this directory exclusively;command/log
        # evidence lives in a separate runner-owned directory.
        command_out = out / "canonical_command"
        command_out.mkdir()
        if selected:
            launch(base + ["--native-only", "--prepared-corpus-jobs", str(jobs_path), "--out", str(group)], ROOT, command_out)
            summary = load(group / "summary.json")
            require(summary["total_requested"] == summary["total"] == summary["passed"] == len(selected) and summary["candidate_loaded"]["sha256"] == candidate_sha, "Incomplete canonical results")
            for field in ("result_400B_checks_executed", "result_400B_checks_passed", "raw_event_checks_executed", "raw_event_checks_passed", "phase_checks_executed", "phase_checks_passed", "candidate_completed_native_battles"):
                require(summary[field] == len(selected), "Incomplete summary strict checks: " + field)
            require(summary["strict_item_origins"] is True and summary["strict_gem_origins"] is True and summary["phase_checks_not_run"] == 0 and
                    summary["assembly_observation"]["checks_executed"] == summary["assembly_observation"]["checks_passed"] == len(selected), "Origins/phase/assembly incomplete")
            record_hashes = [check_record(group / (cid + ".json"), cid, candidate_sha) for cid in selected]
            create(out / "canonical_record_inventory.json", record_hashes)
            result["groups"].append({"name": "canonical", "count": len(selected), "summary": ref(group / "summary.json"), "records": ref(out / "canonical_record_inventory.json")})
        else:
            result["groups"].append({"name": "canonical", "reused_all_passed_from": str(previous), "no_new_battles": True})
        stamina = out / "stamina"
        command_out = out / "stamina_command"
        command_out.mkdir()
        previous_stamina = previous / "stamina" / "summary.json" if previous else None
        if previous_stamina and previous_stamina.is_file() and load(previous_stamina)["passed"] == 1:
            old_summary = load(previous_stamina)
            old_group = next(g for g in prior["groups"] if g["name"] == "stamina")
            require(sha(previous_stamina) == old_group["summary"]["sha256"] and
                    sha(previous_stamina.parent / (cfg["directed_stamina"]["fixture_id"] + ".json")) == old_group["record"]["sha256"], "Prior stamina receipt changed")
            require(old_summary["candidate_loaded"]["sha256"] == candidate_sha, "Prior stamina candidate differs")
            check_record(previous_stamina.parent / (cfg["directed_stamina"]["fixture_id"] + ".json"), cfg["directed_stamina"]["fixture_id"], candidate_sha, original=False)
            result["groups"].append({"name": "stamina", "reused_passed_summary": ref(previous_stamina), "no_new_battles": True})
        else:
            launch(base + ["--directed-fixtures", str(ROOT / cfg["directed_stamina"]["path"]), "--out", str(stamina)], ROOT, command_out)
            summary = load(stamina / "summary.json")
            require(summary["total"] == summary["passed"] == 1 and summary["candidate_loaded"]["sha256"] == candidate_sha, "Directed stamina failed")
            fixture_id = cfg["directed_stamina"]["fixture_id"]
            check_record(stamina / (fixture_id + ".json"), fixture_id, candidate_sha, original=False)
            result["groups"].append({"name": "stamina", "count": 1, "summary": ref(stamina / "summary.json"), "record": ref(stamina / (fixture_id + ".json"))})
        result["status"] = "requested-strict-validation-passed"
        result["complete_original2604_this_invocation"] = previous is None
    except BaseException as error:
        result["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        # Preserve actual completed raw-record identities even if verifier exit
        # was nonzero;failure-only retry cannot trust mutable category labels.
        existing = [ref(out / "canonical" / (cid + ".json")) for cid in selected if (out / "canonical" / (cid + ".json")).is_file()]
        create(out / "attempt_case_inventory.json", existing)
        result["attempt_case_inventory"] = ref(out / "attempt_case_inventory.json")
        try:
            frozen_inputs()
            require(sha(dll) == candidate_sha and git_state() == before_git, "Candidate/Git identity changed")
            final_dll, final_pgo = pgo_candidate(cfg)
            require(final_dll == dll and final_pgo == pgo, "PGO complete leaf closure changed during validation")
        except BaseException as error:
            result["status"] = "failed"
            result["final_identity_error"] = {"type": type(error).__name__, "message": str(error)}
        create(out / "result.json", result)
        print(json.dumps(result, ensure_ascii=False), flush=True)
    require(result["status"] == "requested-strict-validation-passed", "Final protected identity check failed")


if __name__ == "__main__":
    main()
