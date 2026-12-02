"""Durable file-based broker for visible Codex / Antigravity conversations.

This program runs no model, desktop automation, or hidden conversation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import subprocess
import sys
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROLES = ("codex", "gemini")
KINDS = ("discovery", "plan", "review", "implementation", "verification", "measurement", "decision")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


class Broker:
    def __init__(self, root=ROOT):
        self.root = Path(root).resolve()
        self.directory = self.root / "output/_v1110/native_collaboration"
        self.directory.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.directory / "board.sqlite3", timeout=30, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY, dedup TEXT UNIQUE, state TEXT NOT NULL,
                sender TEXT NOT NULL, recipient TEXT NOT NULL, kind TEXT NOT NULL,
                packet TEXT NOT NULL, token TEXT, result TEXT, created REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS events (
                seq INTEGER PRIMARY KEY, time REAL NOT NULL, task TEXT,
                action TEXT NOT NULL, detail TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS resources (
                name TEXT PRIMARY KEY, task TEXT NOT NULL, token TEXT NOT NULL
            );
        """)

    def close(self):
        self.db.close()

    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
        except BaseException:
            self.db.execute("ROLLBACK")
            raise
        else:
            self.db.execute("COMMIT")

    def event(self, task, action, detail):
        self.db.execute("INSERT INTO events(time,task,action,detail) VALUES(?,?,?,?)",
                        (time.time(), task, action, encode(detail)))

    def relative(self, value):
        path = (self.root / value).resolve()
        if not path.is_relative_to(self.root):
            raise ValueError("证据路径必须位于当前项目内")
        return path

    def evidence(self, paths):
        return {self.relative(p).relative_to(self.root).as_posix(): digest(self.relative(p))
                for p in paths}

    def baseline(self):
        """Read actual sources and installed runtime, including uncommitted bytes."""
        source = self.root / "native_sim_cpp/versions/1.1.10"
        manifest = self.root / "docs/validation/native_1_1_10_source.json"
        if not source.is_dir() or not manifest.is_file():
            raise ValueError("缺少版本化源码或源码清单")
        paths = [p for p in source.rglob("*") if p.is_file()
                 and "__pycache__" not in p.parts and p.suffix.lower() not in (".pyc", ".dll", ".o", ".obj")]
        paths += [manifest, self.root / "docs/validation/native_1_1_10_full_gate.json"]
        for folder in ("backpack_native", "dist/native_1_1_10"):
            for name in ("manifest.json", "libgdcore.dll", "sim.py", "gd_core_runtime.json"):
                paths.append(self.root / folder / name)
        missing = [p.relative_to(self.root).as_posix() for p in paths if not p.is_file()]
        if missing:
            raise ValueError("缺少基线文件 " + encode(missing))
        files = self.evidence(paths)
        return {"sha256": hashlib.sha256(encode(files).encode()).hexdigest(), "files": files}

    def doctor(self):
        first = self.baseline()
        if first != self.baseline():
            raise ValueError("基线正在变化，请等当前收口完成后重试")
        manifest = json.loads((self.root / "docs/validation/native_1_1_10_source.json").read_bytes())
        for name, expected in manifest["files"].items():
            path = self.relative("native_sim_cpp/versions/1.1.10/" + name)
            if digest(path) != expected:
                raise ValueError("源码与清单不一致 " + name)
        for folder in ("backpack_native", "dist/native_1_1_10"):
            data = json.loads((self.root / folder / "manifest.json").read_bytes())
            for name, expected in data["sha256"].items():
                if digest(self.relative(folder + "/" + name)) != expected:
                    raise ValueError("运行时与清单不一致 " + folder + "/" + name)
            if data["sha256"]["libgdcore.dll"] != manifest["dll_sha256"]:
                raise ValueError("运行时与源码清单的 DLL 身份不同")
        return {"baseline": first["sha256"], "files": len(first["files"]),
                "dll": manifest["dll_sha256"], "transport": "shared-files", "visible_sessions_only": True}

    def send(self, sender, recipient, kind, text, paths=(), key=None, parent=None, baseline=None, depends_on=(), priority=0):
        if sender not in ROLES or recipient not in ROLES or kind not in KINDS:
            raise ValueError("角色或任务类型无效")
        if sender == recipient and kind in ("review", "decision"):
            raise ValueError("审查与采纳决策需要交给另一方")
        for dependency in depends_on:
            if self.db.execute("SELECT 1 FROM tasks WHERE id=?", (dependency,)).fetchone() is None:
                raise ValueError("依赖任务不存在 " + dependency)
        if not isinstance(text, str) or not text.strip():
            raise ValueError("任务说明不能为空")
        if baseline is None:
            self.doctor()
            baseline = self.baseline()
        packet = {"sender": sender, "recipient": recipient, "kind": kind, "text": text,
                  "parent": parent, "baseline": baseline, "evidence": self.evidence(paths)}
        if depends_on:
            packet["depends_on"] = list(dict.fromkeys(depends_on))
        if priority:
            packet["priority"] = priority
        task = uuid.uuid4().hex[:16]
        with self.transaction():
            if key:
                old = self.db.execute("SELECT * FROM tasks WHERE dedup=?", (key,)).fetchone()
                if old:
                    if old["packet"] != encode(packet):
                        raise ValueError("同一去重键已绑定其他任务或基线")
                    return old["id"]
            self.db.execute("INSERT INTO tasks VALUES(?,?,?,?,?,?,?,?,?,?)",
                            (task, key, "pending", sender, recipient, kind, encode(packet), None, None, time.time()))
            self.event(task, "sent", {"from": sender, "to": recipient})
        (self.directory / task).mkdir(exist_ok=True)
        return task

    def check(self, packet):
        current = self.baseline()
        if packet["baseline"] != current:
            old = packet["baseline"]["files"]
            changed = [p for p in set(old) | set(current["files"])
                       if old.get(p) != current["files"].get(p)]
            raise ValueError("基线已变化，需要新任务 " + encode(sorted(changed)[:12]))
        if self.evidence(packet["evidence"]) != packet["evidence"]:
            raise ValueError("任务引用的证据已变化，需要重新发送")

    def dependency_status(self, packet):
        waiting = False
        for dependency in packet.get("depends_on", []):
            row = self.db.execute("SELECT state,result FROM tasks WHERE id=?", (dependency,)).fetchone()
            if row is None or row["state"] in ("cancelled", "stale"):
                return "blocked"
            if row["state"] != "done":
                waiting = True
            elif json.loads(row["result"])["response"]["decision"] not in ("go", "done"):
                return "blocked"
        return "waiting" if waiting else "ready"

    def runnable(self, role):
        rows = self.db.execute("SELECT * FROM tasks WHERE recipient=? AND state='pending' "
                               "ORDER BY CASE kind WHEN 'review' THEN 0 WHEN 'verification' THEN 1 ELSE 2 END,created",
                               (role,)).fetchall()
        ready = [row for row in rows if self.dependency_status(json.loads(row["packet"])) == "ready"]
        return sorted(ready, key=lambda row: -json.loads(row["packet"]).get("priority", 0))

    def prioritize(self, task, priority, reason):
        with self.transaction():
            row = self.db.execute("SELECT packet FROM tasks WHERE id=? AND state='pending'", (task,)).fetchone()
            if row is None:
                raise ValueError("只能调整尚未领取任务的优先级")
            packet = json.loads(row["packet"])
            packet["priority"] = priority
            self.db.execute("UPDATE tasks SET packet=? WHERE id=?", (encode(packet), task))
            self.event(task, "prioritized", {"priority": priority, "reason": reason})
        return {"id": task, "priority": priority}

    def listen(self, role, wait_seconds, poll_interval=2, key=None):
        """Non-claiming queue listener suitable for a host's background command."""
        deadline = time.monotonic() + wait_seconds
        while True:
            ready = self.runnable(role)
            if key is not None:
                ready = [row for row in ready if row["dedup"] == key]
            if ready:
                return {"status": "ready", "role": role, "id": ready[0]["id"]}
            if time.monotonic() >= deadline:
                return {"status": "timeout", "role": role}
            time.sleep(min(poll_interval, max(0, deadline - time.monotonic())))

    def next(self, role):
        with self.transaction():
            row = self.db.execute("SELECT * FROM tasks WHERE recipient=? AND state='running' ORDER BY created LIMIT 1",
                                  (role,)).fetchone()
            ready = self.runnable(role) if row is None else []
            if ready:
                row = ready[0]
            if row is None:
                dependencies = self.db.execute("SELECT id,packet FROM tasks WHERE recipient=? AND state='pending'",
                                               (role,)).fetchall()
                blocked = [item["id"] for item in dependencies
                           if self.dependency_status(json.loads(item["packet"])) == "blocked"]
                if blocked:
                    return {"status": "attention", "role": role, "blocked_dependencies": blocked}
                stale = self.db.execute("SELECT id FROM tasks WHERE recipient=? AND state='stale'", (role,)).fetchall()
                if stale:
                    return {"status": "attention", "role": role, "stale_tasks": [item["id"] for item in stale]}
                peer = self.db.execute("SELECT id,state,recipient FROM tasks WHERE recipient!=? "
                                       "AND state IN ('pending','running') ORDER BY created", (role,)).fetchall()
                if peer:
                    return {"status": "awaiting_peer", "role": role, "tasks": [dict(item) for item in peer]}
                if dependencies:
                    return {"status": "attention", "role": role,
                            "message": "依赖尚未完成，请检查依赖任务的负责人和回执"}
                return {"status": "idle", "role": role}
            packet = json.loads(row["packet"])
            try:
                self.check(packet)
            except (ValueError, OSError) as error:
                self.db.execute("UPDATE tasks SET state='stale' WHERE id=?", (row["id"],))
                self.event(row["id"], "stale", str(error))
                return {"status": "stale", "id": row["id"], "reason": str(error)}
            # Resume requires the previous receipt token, never silently steal it.
            if row["state"] == "running":
                return {"status": "claimed", "id": row["id"], "kind": row["kind"],
                        "message": "任务已领取；原会话使用领取令牌继续，新会话先检查 show/status。"}
            token = uuid.uuid4().hex
            self.db.execute("UPDATE tasks SET state='running',token=? WHERE id=?", (token, row["id"]))
            self.event(row["id"], "claimed", {"role": role})
            return {"status": "running", "id": row["id"], "token": token, "task": self.compact(packet),
                    "work_directory": str(self.directory / row["id"])}

    @staticmethod
    def compact(packet):
        value = dict(packet)
        baseline = value["baseline"]
        value["baseline"] = {"sha256": baseline["sha256"], "file_count": len(baseline["files"])}
        return value

    def owned(self, task, token):
        row = self.db.execute("SELECT * FROM tasks WHERE id=?", (task,)).fetchone()
        if row is None or row["token"] != token or row["state"] != "running":
            raise ValueError("任务不存在、令牌不匹配或任务已结束")
        return row

    def finish(self, task, token, response):
        response = dict(response)
        if "evidence_paths" in response:
            alternate = response.pop("evidence_paths")
            if "evidence" in response and response["evidence"] != alternate:
                raise ValueError("evidence 与 evidence_paths 不一致")
            response["evidence"] = alternate
        if not isinstance(response.get("evidence", []), list):
            raise ValueError("evidence 必须为项目内路径列表")
        if response.get("decision") not in ("go", "revise", "stop", "done", "blocked"):
            raise ValueError("decision 必须为 go/revise/stop/done/blocked")
        if not isinstance(response.get("summary"), str) or not response["summary"].strip():
            raise ValueError("缺少 summary")
        evidence = self.evidence(response.get("evidence", []))
        with self.transaction():
            row = self.owned(task, token)
            if self.db.execute("SELECT 1 FROM resources WHERE task=?", (task,)).fetchone():
                raise ValueError("任务仍持有计算锁")
            packet = json.loads(row["packet"])
            self.check(packet)
            result = {"response": response, "evidence_sha256": evidence}
            self.db.execute("UPDATE tasks SET state='done',result=? WHERE id=?", (encode(result), task))
            self.event(task, "completed", {"decision": response["decision"]})
            # Peer handoff is in the same transaction as completion.
            followup = None
            if response.get("handoff"):
                handoff = response["handoff"]
                if handoff.get("kind") not in KINDS or not isinstance(handoff.get("text"), str) or not handoff["text"].strip():
                    raise ValueError("handoff 需要有效 kind 和非空 text")
                followup = uuid.uuid4().hex[:16]
                target = row["sender"] if row["sender"] != row["recipient"] else next(role for role in ROLES if role != row["recipient"])
                new_packet = {"sender": row["recipient"], "recipient": target,
                              "kind": handoff["kind"], "text": handoff["text"], "parent": task,
                              "previous_result": result, "baseline": packet["baseline"], "evidence": evidence}
                self.db.execute("INSERT INTO tasks VALUES(?,?,?,?,?,?,?,?,?,?)",
                                (followup, None, "pending", row["recipient"], target, handoff["kind"],
                                 encode(new_packet), None, None, time.time()))
                self.event(followup, "sent", {"parent": task})
        if followup:
            (self.directory / followup).mkdir(exist_ok=True)
        return {"completed": task, "handoff": followup, "recipient": target if followup else None}

    def status(self):
        rows = self.db.execute("SELECT id,state,sender,recipient,kind,created FROM tasks ORDER BY created").fetchall()
        return {"tasks": [dict(row) for row in rows],
                "resources": [dict(row) for row in self.db.execute("SELECT name,task FROM resources")]}

    def show(self, task, full=False):
        row = self.db.execute("SELECT * FROM tasks WHERE id=?", (task,)).fetchone()
        if row is None:
            raise ValueError("任务不存在")
        value = dict(row)
        value["packet"] = json.loads(value["packet"])
        if not full:
            value["packet"] = self.compact(value["packet"])
        value["result"] = json.loads(value["result"]) if value["result"] else None
        return value

    def cancel(self, task, reason):
        with self.transaction():
            if self.db.execute("SELECT 1 FROM resources WHERE task=?", (task,)).fetchone():
                raise ValueError("计算进程仍持锁，请先等进程退出")
            changed = self.db.execute("UPDATE tasks SET state='cancelled' WHERE id=? AND state IN ('pending','running','stale')", (task,))
            if changed.rowcount != 1:
                raise ValueError("任务不存在或已结束")
            self.event(task, "cancelled", reason)
        return {"cancelled": task}

    def recover_compute(self, task, token, reason):
        if not reason.strip():
            raise ValueError("需要记录相关子进程已经退出的核查依据")
        with self.transaction():
            self.owned(task, token)
            deleted = self.db.execute("DELETE FROM resources WHERE task=? AND token=?", (task, token))
            if deleted.rowcount != 1:
                raise ValueError("没有匹配的遗留计算锁")
            self.event(task, "compute_lock_recovered", reason)
        return {"recovered": task, "reason": reason}

    @contextmanager
    def compute_lock(self, task, token):
        with self.transaction():
            row = self.owned(task, token)
            self.check(json.loads(row["packet"]))
            try:
                self.db.execute("INSERT INTO resources VALUES('native-compute',?,?)", (task, token))
            except sqlite3.IntegrityError:
                raise ValueError("另一个任务持有计算锁；编译、诊断和正式计时需要串行") from None
            self.event(task, "compute_started", {})
        try:
            yield
        finally:
            with self.transaction():
                self.db.execute("DELETE FROM resources WHERE name='native-compute' AND task=? AND token=?", (task, token))
                self.event(task, "compute_finished", {})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("doctor", "status"):
        sub.add_parser(name)
    send = sub.add_parser("send")
    send.add_argument("--from", dest="sender", choices=ROLES, required=True)
    send.add_argument("--to", dest="recipient", choices=ROLES, required=True)
    send.add_argument("--kind", choices=KINDS, required=True)
    send.add_argument("--text", required=True)
    send.add_argument("--attach", action="append", default=[])
    send.add_argument("--key")
    send.add_argument("--depends-on", action="append", default=[])
    send.add_argument("--priority", type=int, choices=range(10), default=0)
    receive = sub.add_parser("next")
    receive.add_argument("--role", choices=ROLES, required=True)
    receive.add_argument("--wait", type=int, choices=range(61), default=0, metavar="0..60")
    listen = sub.add_parser("listen")
    listen.add_argument("--role", choices=ROLES, required=True)
    listen.add_argument("--wait", type=int, choices=range(3601), default=1800, metavar="0..3600")
    listen.add_argument("--key", help="Only notify for this deduplication key, useful for correlated wake tests")
    for name in ("show", "cancel", "finish", "compute", "recover-compute", "prioritize"):
        command = sub.add_parser(name)
        command.add_argument("id")
        if name == "show":
            command.add_argument("--full", action="store_true")
        if name in ("finish", "compute", "recover-compute"):
            command.add_argument("--token", required=True)
        if name == "finish":
            command.add_argument("--file", required=True)
        if name in ("cancel", "recover-compute", "prioritize"):
            command.add_argument("--reason", required=True)
        if name == "prioritize":
            command.add_argument("--priority", type=int, choices=range(10), required=True)
        if name == "compute":
            command.add_argument("script")
            command.add_argument("args", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    broker = Broker()
    try:
        if args.command == "doctor":
            result = broker.doctor()
        elif args.command == "status":
            result = broker.status()
        elif args.command == "send":
            result = {"id": broker.send(args.sender, args.recipient, args.kind, args.text, args.attach, args.key,
                                         depends_on=args.depends_on, priority=args.priority)}
        elif args.command == "next":
            deadline = time.monotonic() + args.wait
            while True:
                result = broker.next(args.role)
                if result["status"] not in ("idle", "awaiting_peer") or time.monotonic() >= deadline:
                    break
                time.sleep(min(2, max(0, deadline - time.monotonic())))
        elif args.command == "listen":
            result = broker.listen(args.role, args.wait, key=args.key)
        elif args.command == "show":
            result = broker.show(args.id, args.full)
        elif args.command == "cancel":
            result = broker.cancel(args.id, args.reason)
        elif args.command == "prioritize":
            result = broker.prioritize(args.id, args.priority, args.reason)
        elif args.command == "recover-compute":
            result = broker.recover_compute(args.id, args.token, args.reason)
        elif args.command == "finish":
            response = json.loads(broker.relative(args.file).read_text(encoding="utf-8-sig"))
            result = broker.finish(args.id, args.token, response)
        else:
            script = broker.relative(args.script)
            launcher = broker.root / "output/_v1110/run_native_managed.py"
            if not script.is_file() or not launcher.is_file():
                raise ValueError("缺少实验脚本或受管启动器")
            with broker.compute_lock(args.id, args.token):
                completed = subprocess.run([sys.executable, str(launcher), str(script), *args.args], cwd=broker.root)
            result = {"returncode": completed.returncode}
            print(encode(result))
            return completed.returncode
        print(encode(result))
        return 0
    except (ValueError, OSError, KeyError, TypeError, sqlite3.Error) as error:
        print(encode({"error": str(error)}), file=sys.stderr)
        return 2
    finally:
        broker.close()


if __name__ == "__main__":
    raise SystemExit(main())
