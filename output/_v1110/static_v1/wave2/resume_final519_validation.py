"""Explicit user-pause resume: reuse strict passes;execute only remaining IDs.

No import-time Native/Program/packing. Root alone runs this through the managed
launcher. New receipts preserve previous directories and state segmented scope.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

W = Path(__file__).resolve().parent
A = W / "artifacts"
ROOT = W.parents[3]
PLAN = A / "final519_resume_plan.json"
spec = importlib.util.spec_from_file_location("_final519_base_resume", W / "run_final519_validation.py")
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)


def checked_ref(row):
    path = Path(row["path"]).resolve()
    B.require(path.is_relative_to(ROOT.resolve()) and B.sha(path) == row["sha256"], "Changed/outside resume evidence: " + str(path))
    return path


def read_inventory(reference):
    path = checked_ref(reference)
    rows = B.load(path)
    B.require(isinstance(rows, list), "Resume inventory must be a real list")
    return rows


def source_segment(previous, pause_path, cfg, base_cfg, full_ids, dll, pgo):
    """Validate this exact user-paused first11;never guess missing success."""
    previous = previous.resolve()
    B.require(previous == Path(cfg["initial_from"]).resolve() and pause_path.resolve() == Path(cfg["initial_pause"]).resolve(), "This reviewed resume applies only to the frozen first11 pause")
    result_path, admission_path = previous / "result.json", previous / "admission.json"
    result, admission = B.load(result_path), B.load(admission_path)
    pause = B.load(pause_path)
    candidate_sha = B.sha(dll)
    B.require(pause["status"] == "paused_at_user_request" and pause["candidate_sha256"] == candidate_sha and
              not pause["partial_json_files"] and not pause["active_task_processes"], "Only a completed explicit pause boundary may resume")
    B.require(result["status"] == "failed" and result["candidate"]["sha256"] == admission["candidate"]["sha256"] == candidate_sha,
              "Prior run is not this interrupted final candidate")
    B.require(checked_ref(result["admission"]) == admission_path and result["full_jobs_sha256"] == admission["full_jobs_sha256"] == base_cfg["full_jobs"]["sha256"],
              "Prior admission/full2604 identity differs")
    B.require(admission["PGO"] == pgo, "Prior PGO evidence differs")
    B.require(not result.get("segmented_resume"), "A later pause requires a new explicit Root recovery admission")
    B.require(checked_ref(admission["driver_plan"]) == B.PLAN.resolve() and admission["runner"]["sha256"] == base_cfg["driver_sha256"], "Prior original driver/config differs")
    B.require(admission["selected_ids"] == full_ids, "Original interrupted full batch order differs")
    B.require(not (previous / "stamina").exists(), "Frozen first segment must not already contain stamina execution")
    current = read_inventory(result["attempt_case_inventory"])
    pause_records = {row["case_id"]: row for row in pause["records"]}
    B.require(len(pause_records) == len(pause["records"]) == len(current) == pause["completed_final_original_records"], "Pause/current inventory count differs")
    actual = {p.name for p in (previous / "canonical").glob("*.json") if p.name not in ("plan.json", "summary.json")}
    B.require(actual == {Path(row["path"]).name for row in current}, "Unaccounted/partial old raw JSON")
    resources = [B.ref(result_path), B.ref(admission_path), result["attempt_case_inventory"], B.ref(pause_path)]
    passes = {}
    own_passed = 0
    for row in current:
        path = checked_ref(row)
        cid = path.stem
        B.require(path.parent == (previous / "canonical").resolve() and cid in full_ids and cid not in passes and cid in pause_records,
                  "Prior current segment identity collision")
        record = B.load(path)  # Invalid/partial JSON stops before any battle.
        bound = pause_records[cid]
        B.require(bound["sha256"] == row["sha256"] and bound["category"] == record["category"], "Pause record SHA/category differs")
        if record["category"] == "pass":
            B.check_record(path, cid, candidate_sha)
            passes[cid] = {"case_id": cid, **B.ref(path)}
            own_passed += 1
    B.require(own_passed == pause["passed_final_original_records"], "Pause pass count differs")
    if previous == Path(cfg["initial_from"]).resolve():
        B.require(len(current) == own_passed == len(passes) == 11 and list(passes) == full_ids[:11], "Initial pause is not exact first11")
        for reference in cfg["initial_source_refs"].values():
            checked_ref(reference)
            resources.append(reference)
    resources.append(cfg["independent_prefix_review"])
    ordered = [passes[cid] for cid in full_ids if cid in passes]
    return ordered, resources, result, admission


def preflight(previous, pause_path):
    cfg = B.load(PLAN)
    B.require(cfg["driver"]["sha256"] == B.sha(__file__) and cfg["base_driver"]["sha256"] == B.sha(W / "run_final519_validation.py"), "Resume/base runner changed")
    checked_ref(cfg["base_driver_plan"])
    checked_ref(cfg["independent_prefix_review"])
    base_cfg, jobs_path, jobs, full_ids, _ = B.frozen_inputs()
    dll, pgo = B.pgo_candidate(base_cfg)
    B.require(B.sha(dll) == cfg["candidate_sha256"] and B.ids_hash(full_ids) == cfg["full_ordered_ids_sha256"], "Resume candidate/full ordered set differs")
    rows, resources, prior_result, prior_admission = source_segment(previous, pause_path, cfg, base_cfg, full_ids, dll, pgo)
    reused = {row["case_id"] for row in rows}
    remaining = [cid for cid in full_ids if cid not in reused]
    B.require(len(rows) == len(reused) and len(rows) + len(remaining) == 2604 and not (reused & set(remaining)), "Resume partition collision")
    if previous.resolve() == Path(cfg["initial_from"]).resolve():
        B.require(len(rows) == 11 and len(remaining) == 2593, "Initial partition must be11+2593")
    return cfg, base_cfg, jobs_path, jobs, full_ids, dll, pgo, rows, resources, remaining, prior_result, prior_admission


def verify_summary(group, count, candidate_sha):
    summary = B.load(group / "summary.json")
    B.require(summary["total_requested"] == summary["total"] == summary["passed"] == count and summary["candidate_loaded"]["sha256"] == candidate_sha, "Incomplete resumed canonical results")
    for key in ("result_400B_checks_executed", "result_400B_checks_passed", "raw_event_checks_executed", "raw_event_checks_passed", "phase_checks_executed", "phase_checks_passed", "candidate_completed_native_battles"):
        B.require(summary[key] == count, "Missing resumed strict check: " + key)
    B.require(summary["strict_item_origins"] is True and summary["strict_gem_origins"] is True and summary["phase_checks_not_run"] == 0 and
              summary["assembly_observation"]["checks_executed"] == summary["assembly_observation"]["checks_passed"] == count, "Incomplete resumed origin/phase/assembly")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from", dest="previous", type=Path, default=A / "final519_validation_1")
    parser.add_argument("--pause", type=Path, default=A / "phase1_user_pause_20261207_after_pgo.json")
    parser.add_argument("--out", type=Path, default=A / "final519_validation_resume1")
    args = parser.parse_args()
    session = B.managed()
    cfg, base_cfg, jobs_path, jobs, full_ids, dll, pgo, reused, resources, remaining, prior_result, prior_admission = preflight(args.previous, args.pause)
    out = args.out.resolve()
    B.require(out.is_relative_to(A.resolve()) and not out.exists(), "Resume needs a new output directory")
    candidate_sha = B.sha(dll)
    out.mkdir()
    # This new lock never mutates previous run evidence or its original lock.
    B.create(A / ("final519_pause_resume_" + B.sha(args.previous / "result.json")[:20] + ".admission.json"),
             {"previous_result": B.ref(args.previous / "result.json"), "pause": B.ref(args.pause), "out": str(out), "remaining_ids": remaining})
    remaining_set = set(remaining)
    filtered = {"schema": 1, "jobs": [{**j, "case_ids": [cid for cid in j["case_ids"] if cid in remaining_set]} for j in jobs["jobs"]]}
    filtered["jobs"] = [j for j in filtered["jobs"] if j["case_ids"]]
    B.require([cid for j in filtered["jobs"] for cid in j["case_ids"]] == remaining, "Filtered remaining order differs")
    B.create(out / "remaining_jobs.json", filtered)
    B.create(out / "reused_records_inventory.json", reused)
    before_git = B.git_state()
    admission = {"status": "admitted-before-any-new-battle", "segmented_resume": True, "runner": B.ref(__file__), "driver_plan": B.ref(PLAN),
                 "base_driver_plan": B.ref(B.PLAN), "candidate": B.ref(dll), "PGO": pgo, "full_jobs_sha256": B.sha(jobs_path),
                 "jobs": B.ref(out / "remaining_jobs.json"), "selected_ids": remaining, "full_ordered_ids": full_ids,
                 "original2604_ordered_ids_sha256": B.ids_hash(full_ids), "original2604_exact_membership": True,
                 "reused_records": B.ref(out / "reused_records_inventory.json"), "resume_from": {"result": B.ref(args.previous / "result.json"), "admission": B.ref(args.previous / "admission.json"), "pause": B.ref(args.pause)},
                 "independent_prefix_review": cfg["independent_prefix_review"], "strict400B_raw_origins_phase_assembly": True,
                 "managed_session": str(session), "git_before": before_git, "strict400B_Raw_origins_6phase_assembly": True,
                 "stamina_fixture": base_cfg["directed_stamina"], "bag_socket_variant_added": False,
                 "invalid_chess_gem_retraction": base_cfg["invalid_chess_gem_retraction"], "timing_samples": 0, "certificate": False}
    B.create(out / "admission.json", admission)
    result = {"status": "failed", "segmented_resume": True, "candidate": B.ref(dll), "full_jobs_sha256": B.sha(jobs_path), "base_driver_plan": B.ref(B.PLAN),
              "admission": B.ref(out / "admission.json"), "groups": [], "reused_records": B.ref(out / "reused_records_inventory.json"),
              "reused_original_records": len(reused), "new_requested_original_records": len(remaining), "complete_original2604_this_invocation": False,
              "complete_original2604_across_segments": False, "original2604_ordered_ids_sha256": B.ids_hash(full_ids), "certificate": False, "timing_samples": 0}
    base = [sys.executable, "-u", "-X", "utf8", str(ROOT / "tools/_cpp_verify_events.py"), "--dll", str(dll),
            "--runtime-data", str(ROOT / "backpack_native/gd_core_runtime.json"), "--reference-dll", str(ROOT / "backpack_native/libgdcore.dll"),
            "--oracle-dll", str(ROOT / "output/_v1110/native_perf50/stage0_20261203/oracle_build/diagnostic.dll"),
            "--assembly-reference-dll", str(ROOT / base_cfg["assembly_reference"]["path"]), "--assembly-reference-gate", str(ROOT / base_cfg["assembly_gate"]["path"]),
            "--reference-cache", str(ROOT / "output/_v1110/static_v1/references"), "--strict-item-origins", "--strict-gem-origins", "--below-master"]
    try:
        fresh = []
        if remaining:
            command_dir = out / "canonical_command"
            command_dir.mkdir()
            group = out / "canonical"
            B.launch(base + ["--native-only", "--prepared-corpus-jobs", str(out / "remaining_jobs.json"), "--out", str(group)], ROOT, command_dir)
            verify_summary(group, len(remaining), candidate_sha)
            fresh = [{"case_id": cid, **B.check_record(group / (cid + ".json"), cid, candidate_sha)} for cid in remaining]
            B.create(out / "canonical_records.json", fresh)
            result["groups"].append({"name": "canonical", "count": len(remaining), "summary": B.ref(group / "summary.json"), "records": B.ref(out / "canonical_records.json")})
        union = {row["case_id"]: row for row in reused + fresh}
        B.require(len(union) == len(reused) + len(fresh) == 2604 and set(union) == set(full_ids), "Strict original2604 union incomplete/duplicated")
        B.create(out / "original2604_union_records.json", [union[cid] for cid in full_ids])
        result.update(complete_original2604_across_segments=True, original2604_union_records=B.ref(out / "original2604_union_records.json"))
        stamina_id = base_cfg["directed_stamina"]["fixture_id"]
        command_dir = out / "stamina_command"
        command_dir.mkdir()
        group = out / "stamina"
        B.launch(base + ["--directed-fixtures", str(ROOT / base_cfg["directed_stamina"]["path"]), "--out", str(group)], ROOT, command_dir)
        summary = B.load(group / "summary.json")
        B.require(summary["total"] == summary["passed"] == 1 and summary["candidate_loaded"]["sha256"] == candidate_sha, "Stamina1 failed")
        B.check_record(group / (stamina_id + ".json"), stamina_id, candidate_sha, original=False)
        result["groups"].append({"name": "stamina", "count": 1, "summary": B.ref(group / "summary.json"), "record": B.ref(group / (stamina_id + ".json"))})
        result["status"] = "requested-strict-validation-passed"
    except BaseException as error:
        result["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        current = [B.ref(out / "canonical" / (cid + ".json")) for cid in remaining if (out / "canonical" / (cid + ".json")).is_file()]
        B.create(out / "attempt_case_inventory.json", current)
        result["attempt_case_inventory"] = B.ref(out / "attempt_case_inventory.json")
        try:
            final_cfg, _, _, final_ids, _ = B.frozen_inputs()
            final_dll, final_pgo = B.pgo_candidate(final_cfg)
            B.require(final_ids == full_ids and final_dll == dll and final_pgo == pgo and B.git_state() == before_git, "Final PGO/input/HEAD/index identity drift")
            B.require(B.ref(PLAN) == admission["driver_plan"] and B.ref(__file__) == admission["runner"], "Resume code/config changed during Native")
            for row in resources + reused:
                checked_ref(row)
        except BaseException as error:
            result["status"] = "failed"
            result["final_identity_error"] = {"type": type(error).__name__, "message": str(error)}
        B.create(out / "result.json", result)
        print(json.dumps(result, ensure_ascii=False), flush=True)
    B.require(result["status"] == "requested-strict-validation-passed", "Final resumed identity check failed")


if __name__ == "__main__":
    main()
