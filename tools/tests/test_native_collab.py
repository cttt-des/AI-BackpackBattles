"""Broker regressions: cross-session handoff, races, stale evidence and locks."""
import concurrent.futures
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "native_collab.py"
spec = importlib.util.spec_from_file_location("native_collab", MODULE)
collab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(collab)


class BrokerFixture(unittest.TestCase):
    def setUp(self):
        temporary = Path("D:/CodexNativeBuilds/work")
        temporary.mkdir(parents=True, exist_ok=True)
        self.temporary = tempfile.TemporaryDirectory(prefix="collab_test_", dir=temporary)
        self.root = Path(self.temporary.name)
        source = self.root / "native_sim_cpp/versions/1.1.10"
        source.mkdir(parents=True)
        (source / "engine.cpp").write_text("baseline", encoding="utf-8")
        validation = self.root / "docs/validation"
        validation.mkdir(parents=True)
        dll_sha = None
        for directory in ("backpack_native", "dist/native_1_1_10"):
            folder = self.root / directory
            folder.mkdir(parents=True)
            for name in ("libgdcore.dll", "sim.py", "gd_core_runtime.json"):
                (folder / name).write_bytes(b"fixture")
            hashes = {p.name: collab.digest(p) for p in folder.iterdir()}
            dll_sha = hashes["libgdcore.dll"]
            (folder / "manifest.json").write_text(json.dumps({"sha256": hashes}))
        (validation / "native_1_1_10_source.json").write_text(json.dumps({
            "dll_sha256": dll_sha, "files": {"engine.cpp": collab.digest(source / "engine.cpp")}}))
        (validation / "native_1_1_10_full_gate.json").write_text("{}")
        (self.root / "evidence.txt").write_text("frozen evidence")
        self.broker = collab.Broker(self.root)

    def tearDown(self):
        self.broker.close()
        self.temporary.cleanup()

    def send(self, **kwargs):
        return self.broker.send("codex", "gemini", "discovery", "Investigate any C++ hotspot", **kwargs)


class BrokerTests(BrokerFixture):
    def test_cross_session_handoff(self):
        task = self.send()
        claim = self.broker.next("gemini")
        self.broker.close()
        self.broker = collab.Broker(self.root)
        result = self.broker.finish(task, claim["token"], {
            "summary": "Three hypotheses with source evidence", "decision": "done",
            "evidence": ["evidence.txt"], "handoff": {"kind": "review", "text": "Review these hypotheses"}})
        peer = self.broker.next("codex")
        self.assertEqual(peer["id"], result["handoff"])
        self.assertEqual(peer["task"]["parent"], task)
        self.assertIn("evidence.txt", peer["task"]["evidence"])

    def test_competing_claims_do_not_duplicate(self):
        self.send()
        def claim():
            other = collab.Broker(self.root)
            try:
                return other.next("gemini")["status"]
            finally:
                other.close()
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as workers:
            results = list(workers.map(lambda _: claim(), range(2)))
        self.assertCountEqual(results, ["running", "claimed"])

    def test_dedup_and_changed_request(self):
        task = self.send(key="initial")
        self.assertEqual(task, self.send(key="initial"))
        with self.assertRaises(ValueError):
            self.broker.send("codex", "gemini", "plan", "different", key="initial")

    def test_changed_source_marks_stale(self):
        self.send()
        (self.root / "native_sim_cpp/versions/1.1.10/engine.cpp").write_text("changed")
        self.assertEqual(self.broker.next("gemini")["status"], "stale")

    def test_changed_attachment_marks_stale(self):
        self.send(paths=["evidence.txt"])
        (self.root / "evidence.txt").write_text("changed")
        self.assertEqual(self.broker.next("gemini")["status"], "stale")

    def test_finish_is_atomic_and_requires_owner(self):
        task = self.send()
        claim = self.broker.next("gemini")
        with self.assertRaises(ValueError):
            self.broker.finish(task, "wrong", {"summary": "x", "decision": "go"})
        with self.assertRaises(ValueError):
            self.broker.finish(task, claim["token"], {
                "summary": "x", "decision": "go", "handoff": {"kind": "invalid", "text": "x"}})
        self.assertEqual(self.broker.show(task)["state"], "running")
        self.assertEqual(len(self.broker.status()["tasks"]), 1)

    def test_compute_lock_is_exclusive_and_released_on_error(self):
        first = self.send()
        a = self.broker.next("gemini")
        second = self.broker.send("gemini", "codex", "verification", "check")
        b = self.broker.next("codex")
        with self.assertRaises(RuntimeError):
            with self.broker.compute_lock(first, a["token"]):
                with self.assertRaises(ValueError):
                    with self.broker.compute_lock(second, b["token"]):
                        pass
                with self.assertRaises(ValueError):
                    self.broker.cancel(first, "still computing")
                raise RuntimeError("failed probe")
        self.assertEqual(self.broker.status()["resources"], [])

    def test_external_path_rejected(self):
        with self.assertRaises(ValueError):
            self.broker.evidence(["../outside.txt"])

    def test_waiting_peer_is_distinct_from_idle(self):
        self.assertEqual(self.broker.next("codex")["status"], "idle")
        task = self.send()
        self.assertEqual(self.broker.next("codex")["status"], "awaiting_peer")
        claim = self.broker.next("gemini")
        self.broker.finish(task, claim["token"], {"summary": "closed", "decision": "stop"})
        self.assertEqual(self.broker.next("codex")["status"], "idle")

    def test_stale_task_remains_visible_after_first_detection(self):
        self.send()
        (self.root / "native_sim_cpp/versions/1.1.10/engine.cpp").write_text("changed")
        self.assertEqual(self.broker.next("gemini")["status"], "stale")
        self.assertEqual(self.broker.next("gemini")["status"], "attention")

    def test_dependency_wait_does_not_block_independent_work(self):
        parent = self.send()
        self.broker.send("gemini", "codex", "implementation", "dependent", depends_on=[parent])
        independent = self.broker.send("codex", "codex", "discovery", "Independent source audit")
        self.assertEqual(self.broker.next("codex")["id"], independent)

    def test_failed_dependency_blocks_implementation(self):
        parent = self.send()
        self.broker.send("gemini", "codex", "implementation", "dependent", depends_on=[parent])
        claim = self.broker.next("gemini")
        self.broker.finish(parent, claim["token"], {"summary": "rejected", "decision": "stop"})
        self.assertEqual(self.broker.next("codex")["status"], "attention")

    def test_self_review_is_rejected(self):
        with self.assertRaises(ValueError):
            self.broker.send("codex", "codex", "review", "self review")

    def test_ready_review_has_priority(self):
        self.broker.send("codex", "codex", "discovery", "Independent audit")
        review = self.broker.send("gemini", "codex", "review", "Review ready evidence")
        self.assertEqual(self.broker.next("codex")["id"], review)

    def test_self_assigned_work_hands_off_to_peer(self):
        task = self.broker.send("codex", "codex", "discovery", "Independent audit")
        claim = self.broker.next("codex")
        completed = self.broker.finish(task, claim["token"], {
            "summary": "completed", "decision": "done", "handoff": {"kind": "review", "text": "Review audit"}})
        self.assertEqual(completed["recipient"], "gemini")

    def test_background_listener_does_not_claim(self):
        self.assertEqual(self.broker.listen("codex", 0)["status"], "timeout")
        task = self.broker.send("gemini", "codex", "review", "Ready review")
        self.assertEqual(self.broker.listen("codex", 0), {"status": "ready", "role": "codex", "id": task})
        self.assertEqual(self.broker.show(task)["state"], "pending")

    def test_explicit_priority_and_claimed_work(self):
        self.broker.send("gemini", "codex", "review", "Ordinary review")
        urgent = self.broker.send("gemini", "codex", "plan", "Integration blocker")
        self.broker.prioritize(urgent, 9, "Unblock visible-session wake")
        self.assertEqual(self.broker.next("codex")["id"], urgent)
        with self.assertRaises(ValueError):
            self.broker.prioritize(urgent, 1, "already claimed")

    def test_correlated_listener_ignores_other_ready_work(self):
        self.send(key="ordinary")
        self.assertEqual(self.broker.listen("gemini", 0, key="wake-event")["status"], "timeout")
        task = self.broker.send("codex", "gemini", "verification", "Correlated wake event", key="wake-event")
        self.assertEqual(self.broker.listen("gemini", 0, key="wake-event")["id"], task)

    def test_alternate_evidence_field_is_hash_bound(self):
        task = self.send()
        claim = self.broker.next("gemini")
        self.broker.finish(task, claim["token"], {
            "summary": "receipt", "decision": "done", "evidence_paths": ["evidence.txt"]})
        result = self.broker.show(task)["result"]
        self.assertEqual(result["evidence_sha256"]["evidence.txt"], collab.digest(self.root / "evidence.txt"))
        self.assertEqual(result["response"]["evidence"], ["evidence.txt"])

    def test_conflicting_evidence_fields_are_rejected(self):
        task = self.send()
        claim = self.broker.next("gemini")
        with self.assertRaises(ValueError):
            self.broker.finish(task, claim["token"], {"summary": "receipt", "decision": "done",
                               "evidence": [], "evidence_paths": ["evidence.txt"]})
        self.assertEqual(self.broker.show(task)["state"], "running")


if __name__ == "__main__":
    unittest.main()
