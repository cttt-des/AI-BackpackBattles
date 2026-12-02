"""Opt-in Stop hooks for existing, visible Codex / Antigravity sessions.

Waiting and database checks happen locally. No model or app API is called.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import time
from pathlib import Path

from native_collab import Broker, ROOT, ROLES, encode


def initialize(broker):
    broker.db.executescript("""
        CREATE TABLE IF NOT EXISTS wake_sessions (
            role TEXT PRIMARY KEY, session_id TEXT NOT NULL,
            enabled INTEGER NOT NULL, wait_seconds INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS wake_deliveries (
            task TEXT NOT NULL, role TEXT NOT NULL, session_id TEXT NOT NULL,
            PRIMARY KEY(task,role,session_id)
        );
    """)


def bind(broker, role, session, wait_seconds=1800):
    if not session.strip() or not 0 <= wait_seconds <= 3600:
        raise ValueError("需要有效会话 ID，等待时间范围为 0..3600 秒")
    with broker.transaction():
        broker.db.execute("INSERT INTO wake_sessions VALUES(?,?,1,?) ON CONFLICT(role) DO UPDATE "
                          "SET session_id=excluded.session_id,enabled=1,wait_seconds=excluded.wait_seconds",
                          (role, session, wait_seconds))
        broker.event(None, "wake_bound", {"role": role, "session": session})
    return {"role": role, "session": session, "wait_seconds": wait_seconds}


def disabled(broker, role, session):
    broker.db.execute("UPDATE wake_sessions SET enabled=0 WHERE role=? AND session_id=?", (role, session))


def handle(broker, role, payload, poll_interval=2):
    """Return the event-specific continuation only for new, runnable tasks."""
    event = payload.get("hook_event_name", payload.get("hookEventName", ""))
    session = payload.get("session_id", payload.get("conversationId", ""))
    if not session:
        return {}
    cwd = payload.get("cwd", "")
    if not cwd or not Path(cwd).resolve().is_relative_to(broker.root):
        return {}
    broker.event(None, "hook_observed", {"role": role, "session": session, "event": event})
    if event in ("UserPromptSubmit", "PreInvocation"):
        prompt = payload.get("prompt", payload.get("lastUserInput", ""))
        if "[native-collab:start]" in prompt:
            old = broker.db.execute("SELECT session_id,enabled FROM wake_sessions WHERE role=?", (role,)).fetchone()
            if event == "UserPromptSubmit" or old is None or old["session_id"] != session:
                bind(broker, role, session)
        return {}
    row = broker.db.execute("SELECT * FROM wake_sessions WHERE role=? AND session_id=? AND enabled=1",
                            (role, session)).fetchone()
    if row is None:
        return {}
    reason = payload.get("terminationReason", "")
    if event == "Interrupt" or reason == "USER_CANCELED":
        disabled(broker, role, session)
        return {}
    if event != "Stop":
        return {}
    # Application limits and errors are never treated as normal handoffs.
    if reason and reason not in ("NO_TOOL_CALL", "TERMINAL_STEP_TYPE"):
        return {}
    if payload.get("error") or payload.get("fullyIdle") is False:
        return {}
    broker.event(None, "stop_hook_entered", {"role": role, "session": session})
    deadline = time.monotonic() + row["wait_seconds"]
    while True:
        active = broker.db.execute("SELECT enabled,session_id FROM wake_sessions WHERE role=?", (role,)).fetchone()
        if active is None or not active["enabled"] or active["session_id"] != session:
            return {}
        with broker.transaction():
            for task in broker.runnable(role):
                delivered = broker.db.execute("INSERT OR IGNORE INTO wake_deliveries VALUES(?,?,?)",
                                              (task["id"], role, session))
                if delivered.rowcount:
                    broker.event(task["id"], "hook_continuation", {"role": role, "session": session})
                    message = (f"共享队列出现可处理任务 {task['id']}。请在当前可见会话运行 "
                               f"python tools/native_collab.py next --role {role}，核对实际基线并接续工作。"
                               "优先处理审查交接，有独立待办时并行推进。")
                    return {"decision": "block" if role == "codex" else "continue", "reason": message}
        # No in-flight collaboration means this conversation can finish.
        outstanding = broker.db.execute("SELECT 1 FROM tasks WHERE state IN ('pending','running') LIMIT 1").fetchone()
        if not outstanding or time.monotonic() >= deadline:
            broker.event(None, "stop_hook_released", {"role": role, "session": session})
            return {}
        time.sleep(min(poll_interval, max(0, deadline - time.monotonic())))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--role", choices=ROLES, required=True)
    parser.add_argument("--bind", metavar="SESSION_ID")
    parser.add_argument("--park", action="store_true")
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--wait-seconds", type=int, default=1800)
    args = parser.parse_args()
    broker = Broker(ROOT)
    try:
        initialize(broker)
        if args.bind:
            result = bind(broker, args.role, args.bind, args.wait_seconds)
        elif args.status:
            result = [dict(row) for row in broker.db.execute("SELECT * FROM wake_sessions")]
        elif args.park:
            broker.db.execute("UPDATE wake_sessions SET enabled=0 WHERE role=?", (args.role,))
            result = {"parked": args.role}
        else:
            payload = json.loads(sys.stdin.read())
            result = handle(broker, args.role, payload)
            if not result and args.role == "gemini" and payload.get("hookEventName") == "Stop":
                result = {"decision": "stop"}
        print(encode(result))
        return 0
    except (ValueError, OSError, KeyError, TypeError, sqlite3.Error) as error:
        # A broken hook must not trap the visible conversation in a loop.
        print("native_collab_hook: " + str(error), file=sys.stderr)
        print("{}")
        return 0
    finally:
        broker.close()


if __name__ == "__main__":
    raise SystemExit(main())
