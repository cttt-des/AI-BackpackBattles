"""Simulated host events; these tests do not establish app integration."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import native_collab_hook as hook
import test_native_collab as fixtures


class HookTests(fixtures.BrokerFixture):
    def setUp(self):
        super().setUp()
        hook.initialize(self.broker)

    def payload(self, role, **extra):
        if role == "codex":
            result = {"hook_event_name": "Stop", "session_id": "visible-codex", "cwd": str(self.root)}
        else:
            result = {"hookEventName": "Stop", "conversationId": "visible-gemini", "cwd": str(self.root),
                      "terminationReason": "NO_TOOL_CALL", "fullyIdle": True}
        result.update(extra)
        return result

    def test_unbound_conversation_is_untouched(self):
        self.send()
        self.assertEqual(hook.handle(self.broker, "gemini", self.payload("gemini")), {})

    def test_both_host_contracts_and_deduplication(self):
        for role, sender in (("codex", "gemini"), ("gemini", "codex")):
            task = self.broker.send(sender, role, "review", "Review source")
            hook.bind(self.broker, role, "visible-" + role, 0)
            result = hook.handle(self.broker, role, self.payload(role))
            self.assertEqual(result["decision"], "block" if role == "codex" else "continue")
            self.assertIn(task, result["reason"])
            self.assertEqual(hook.handle(self.broker, role, self.payload(role)), {})

    def test_user_cancel_disables_wake(self):
        self.send()
        hook.bind(self.broker, "gemini", "visible-gemini", 0)
        result = hook.handle(self.broker, "gemini", self.payload("gemini", terminationReason="USER_CANCELED"))
        self.assertEqual(result, {})
        self.assertEqual(hook.handle(self.broker, "gemini", self.payload("gemini")), {})

    def test_errors_and_limits_are_not_overridden(self):
        self.send()
        hook.bind(self.broker, "gemini", "visible-gemini", 0)
        for reason in ("ERROR", "MAX_TOKEN_BUDGET_EXCEEDED", "MAX_INVOCATIONS"):
            self.assertEqual(hook.handle(self.broker, "gemini", self.payload("gemini", terminationReason=reason)), {})

    def test_only_bound_session_and_workspace_can_continue(self):
        self.send()
        hook.bind(self.broker, "gemini", "visible-gemini", 0)
        self.assertEqual(hook.handle(self.broker, "gemini", self.payload("gemini", conversationId="another")), {})
        self.assertEqual(hook.handle(self.broker, "gemini", self.payload("gemini", cwd=str(self.root.parent))), {})

    def test_wait_does_not_invoke_model_or_claim_task(self):
        self.send()
        hook.bind(self.broker, "codex", "visible-codex", 0)
        self.assertEqual(hook.handle(self.broker, "codex", self.payload("codex")), {})
        self.assertEqual(self.broker.status()["tasks"][0]["state"], "pending")

    def test_explicit_start_marker_binds_visible_session(self):
        payload = self.payload("codex", hook_event_name="UserPromptSubmit", prompt="[native-collab:start] 继续协作")
        self.assertEqual(hook.handle(self.broker, "codex", payload), {})
        row = self.broker.db.execute("SELECT session_id FROM wake_sessions WHERE role='codex'").fetchone()
        self.assertEqual(row[0], "visible-codex")

    def test_ready_event_arrives_during_local_wait(self):
        # Distinct connections exercise the same shared-file path as the apps.
        import concurrent.futures
        import time
        self.send()
        hook.bind(self.broker, "codex", "visible-codex", 2)
        def deliver():
            time.sleep(0.05)
            other = fixtures.collab.Broker(self.root)
            try:
                return other.send("gemini", "codex", "review", "New event")
            finally:
                other.close()
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(deliver)
            result = hook.handle(self.broker, "codex", self.payload("codex"), poll_interval=0.02)
            self.assertIn(future.result(), result["reason"])


if __name__ == "__main__":
    unittest.main()
