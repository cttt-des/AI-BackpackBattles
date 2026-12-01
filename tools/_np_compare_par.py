# -*- coding: utf-8 -*-
"""并行比对器：把 verify_oracle 的逐场 compare 并行化（保序、结果逐字节可比）。

背景（2026-10-29）：
  compare 阶段是**纯 CPU** 的逐场独立计算（各读语料/gdcore/py 三份 events.json →
  canonical_stream → render_lines → first_divergence），无共享状态、无写盘；
  914 场单进程跑约 10 分钟，长战（run906_r18 25026 事件 / 8MB）是热点。
  故按 case 分片并行即可，唯一约束是**结果顺序必须还原**（alignment.json 的
  perCase 顺序一直被当作可比基线）。

设计要点：
  1. worker 为模块顶层函数（Windows spawn 不能 pickle 闭包），入参 (case_id, et_names)；
  2. 主进程按原 cases 顺序回收，localize / build_fixplan / 落盘全部留在主进程；
  3. 并发度上限 5（与 gd 分片对齐；单场大 JSON 解析内存峰值按并发数放大）；
  4. 单场异常兜底成 "比对异常" 记录，不让整个 pool 崩（同 verify_oracle 口径）。

用法：
  python -X utf8 tools/_np_compare_par.py                    # 默认 5 路，写 alignment.json
  python -X utf8 tools/_np_compare_par.py --jobs 5 --out output/oracle/alignment_par.json
  python -X utf8 tools/_np_compare_par.py --jobs 1 --out output/oracle/alignment_seq.json
  # 自检：两份 JSON 逐字节相同才算并行结果可信

  python -X utf8 tools/_np_compare_par.py --selftest          # 自动跑 1 路 vs 5 路并比对
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys
import time
from typing import Any, Dict, List, Tuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)

import godot_headless as gh  # noqa: E402
import verify_oracle as V  # noqa: E402

MAX_JOBS = 5


def _worker(args: Tuple[str, Dict[int, str]]) -> Dict[str, Any]:
    """单场比对（顶层函数，spawn 可 pickle）。

    与 verify_oracle.main 里的 except 分支保持完全相同的兜底形状，
    保证并行产物与串行产物逐字节可比。
    """
    case_id, et_names = args
    try:
        return V.compare_case(case_id, et_names)
    except Exception as exc:  # noqa: BLE001
        return {"caseId": case_id, "match": "比对异常",
                "error": "%s: %s" % (type(exc).__name__, exc),
                "firstDivergence": None}


def compare_all(cases: List[Dict[str, Any]], et_names: Dict[int, str],
                jobs: int, quiet: bool = False) -> List[Dict[str, Any]]:
    """按 cases 原顺序返回 perCase 列表；jobs<=1 时走单进程（用于自检对照）。"""
    order = [c["case_id"] for c in cases]
    jobs = max(1, min(int(jobs), MAX_JOBS, len(order) or 1))
    t0 = time.time()
    if jobs == 1:
        out = []
        for i, cid in enumerate(order, 1):
            out.append(_worker((cid, et_names)))
            if not quiet and (i % 20 == 0 or i == len(order)):
                print("  [compare] %d/%d" % (i, len(order)))
        return out

    # ★ 沙箱禁止命名管道（WinError 5），ProcessPoolExecutor 的 Pipe 建不起来。
    #   改用「独立子进程 + 真实文件交换」：每个子进程跑一个 case 分片，
    #   把 {case_id: result} 写成 <out>.shardN.json，父进程读回后按 order 还原。
    import subprocess
    import tempfile
    # ★ 分桶按「语料 events.json 文件大小」做 LPT（最长优先装箱），
    #   避免 i::jobs 轮转把长战都塞进同一片（实测最慢片占比 383/343s，负载不均）。
    weight = {}
    for cid in order:
        try:
            weight[cid] = os.path.getsize(os.path.join(V.FIGHTS_DIR, cid, "events.json"))
        except OSError:
            weight[cid] = 1
    buckets: List[List[str]] = [[] for _ in range(jobs)]
    load = [0] * jobs
    for cid in sorted(order, key=lambda c: -weight[c]):
        k = load.index(min(load))
        buckets[k].append(cid)
        load[k] += weight[cid]
    shards = buckets
    if not quiet:
        print("  [compare] 分桶负载（MB）：%s" % ", ".join(
            "%.0f" % (x / 1048576.0) for x in load))
    tmpdir = os.path.join(ROOT, "output", "_recovery", "cmp_shards")
    os.makedirs(tmpdir, exist_ok=True)
    procs = []
    for i, shard in enumerate(shards):
        if not shard:
            continue
        list_path = os.path.join(tmpdir, "shard_%d.in.json" % i)
        out_path = os.path.join(tmpdir, "shard_%d.out.json" % i)
        with io.open(list_path, "w", encoding="utf-8") as fh:
            json.dump(shard, fh)
        if os.path.exists(out_path):
            os.remove(out_path)
        # ★ worker 也要落隐藏桌面（IME 注入会往每个宿进程弹框）
        procs.append((i, len(shard), gh.py_popen(
            [sys.executable, "-X", "utf8", os.path.abspath(__file__),
             "--worker", list_path, out_path],
            cwd=ROOT,
            stdout=(subprocess.DEVNULL if quiet else None),
            stderr=(subprocess.DEVNULL if quiet else None))))
    out_by_id: Dict[str, Dict[str, Any]] = {}
    for i, n, proc in procs:
        proc.wait()
        out_path = os.path.join(tmpdir, "shard_%d.out.json" % i)
        if proc.returncode != 0 or not os.path.exists(out_path):
            raise RuntimeError("compare 分片 %d 失败（rc=%s，%d 场）" % (i, proc.returncode, n))
        with io.open(out_path, encoding="utf-8") as fh:
            part = json.load(fh)
        out_by_id.update(part)
        if not quiet:
            print("  [compare] 分片 %d 完成（%d 场，累计 %.1fs）" % (
                i, n, time.time() - t0))
    missing = [c for c in order if c not in out_by_id]
    if missing:
        raise RuntimeError("分片结果缺 %d 场（首例 %s）" % (len(missing), missing[0]))
    # ★ 保序：perCase 顺序必须与 cases 完全一致，否则 alignment.json 不可比
    return [out_by_id[cid] for cid in order]


def build_and_write(cases: List[Dict[str, Any]], per_case: List[Dict[str, Any]],
                    out_path: str) -> Dict[str, Any]:
    """复刻 verify_oracle.main 的报告组装段（保持逐字节同构）。

    同步点：tools/verify_oracle.py 的「汇总 localization / fixPlan」段。
    若上游改了 convention / 字段名，这里必须同步，否则自检会失败。
    """
    localization: Dict[str, List[Dict[str, Any]]] = {}
    for r in per_case:
        if "match" not in r:
            continue
        loc = V.localize(r)
        r["localization"] = loc["category"]
        r["localizationEvidence"] = loc["evidence"]
        if loc["category"] != "aligned":
            localization.setdefault(loc["category"], []).append(
                {"caseId": r["caseId"], "evidence": loc["evidence"]})
    aligned = sum(1 for r in per_case if r.get("match") == "三方一致")
    match_dist: Dict[str, int] = {}
    for r in per_case:
        match_dist[r.get("match", "?")] = match_dist.get(r.get("match", "?"), 0) + 1

    report = {
        "aligned": aligned,
        "total": len(per_case),
        "match_distribution": match_dist,
        "convention": {
            "seed": "两侧 gd_core 在任何物品实例创建前以 CoreContext(seed) 注入"
                    "（≙ oracle_fight.gd:536-537 的 Util.rng.seed=S）",
            "below_master": "false（np24 簇B：新语料族A 全 +1 tick 实证录制时"
                            " isBelowLeague(Master)=假，对手冷却掷 (0.95,1.05)；"
                            "旧 rng_log 0.975 实证属旧语料，不再适用）",
            "activation_order": "原版开战 shuffle 走引擎全局链（docs/rng_truth.md §1.4-2）；"
                                "OracleAlignBattle.gd 用真 Godot seed(S)+shuffle×2+"
                                "sort_TriggerPriority 复刻终序并直通内核（startBattle preordered）",
            "judgement": "主判据=engine/log_text.py 渲染战报逐行比对；辅判据=事件 canonical"
                         "（t 按 1/60s tick 取整、type/side/origin/params/parent-depth 全等）；"
                         "两者都一致才算通过",
        },
        "perCase": per_case,
        "localization": {k: v for k, v in localization.items()},
        "fixPlan": V.build_fixplan(localization),
    }
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with io.open(out_path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    return report


def _summary(report: Dict[str, Any], out_path: str, secs: float) -> None:
    print("")
    print("=== 三方对齐结果：%d/%d 场逐行一致（%.1fs）===" % (
        report["aligned"], report["total"], secs))
    for m, n in sorted(report["match_distribution"].items(), key=lambda kv: -kv[1]):
        print("  %-24s %d" % (m, n))
    for cat, items in report["localization"].items():
        print("  [%s] %d 场（首例 %s）" % (cat, len(items), items[0]["caseId"]))
    print("alignment → %s" % out_path)


def _byte_equal(p1: str, p2: str) -> bool:
    a = io.open(p1, encoding="utf-8", newline="").read()
    b = io.open(p2, encoding="utf-8", newline="").read()
    return a == b


def _worker_main(list_path: str, out_path: str) -> int:
    """子进程入口：读 case 清单 → 逐场比对 → 写 {case_id: result} JSON。"""
    with io.open(list_path, encoding="utf-8") as fh:
        case_ids = json.load(fh)
    et_names = V._et_names()
    result: Dict[str, Any] = {}
    for cid in case_ids:
        result[cid] = _worker((cid, et_names))
    tmp = out_path + ".tmp"
    with io.open(tmp, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False)
    os.replace(tmp, out_path)
    return 0


def main() -> int:
    if "--worker" in sys.argv:
        wp = argparse.ArgumentParser(description="并行比对器 worker（内部用）")
        wp.add_argument("--worker", action="store_true")
        wp.add_argument("list_path")
        wp.add_argument("out_path")
        wa = wp.parse_args()
        return _worker_main(wa.list_path, wa.out_path)

    ap = argparse.ArgumentParser(description="并行比对器（verify_oracle compare 的并行版）")
    ap.add_argument("--jobs", type=int, default=MAX_JOBS,
                    help="并发进程数（上限 %d）" % MAX_JOBS)
    ap.add_argument("--out", default=V.ALIGNMENT_JSON, help="输出 JSON 路径")
    ap.add_argument("--cases", default="", help="逗号分隔 case_id：只比对指定场（自检用）")
    ap.add_argument("--selftest", action="store_true",
                    help="跑 jobs=1 与 jobs=N 两份并逐字节比对，通过才返回 0")
    args = ap.parse_args()

    jobs = max(1, min(args.jobs, MAX_JOBS))
    cases = V.select_cases(0)
    if args.cases:
        want = [c.strip() for c in args.cases.split(",") if c.strip()]
        known = {c["case_id"] for c in cases}
        unknown = [c for c in want if c not in known]
        if unknown:
            print("未知 case_id：%s" % ",".join(unknown), file=sys.stderr)
            return 2
        cases = [c for c in cases if c["case_id"] in set(want)]
    et_names = V._et_names()
    print("[par] %d 场，jobs=%d，et_names=%d" % (len(cases), jobs, len(et_names)))

    if args.selftest:
        seq_path = os.path.join(ROOT, "output", "_recovery", "align_seq.json")
        par_path = args.out if args.out != V.ALIGNMENT_JSON else \
            os.path.join(ROOT, "output", "_recovery", "align_par.json")
        t0 = time.time()
        seq = compare_all(cases, et_names, 1, quiet=True)
        rep_s = build_and_write(cases, seq, seq_path)
        t_seq = time.time() - t0
        t0 = time.time()
        par = compare_all(cases, et_names, jobs, quiet=False)
        rep_p = build_and_write(cases, par, par_path)
        t_par = time.time() - t0
        print("")
        print("[selftest] seq %.1fs（%d/%d） vs par %.1fs（%d/%d） 加速 %.2fx" % (
            t_seq, rep_s["aligned"], rep_s["total"],
            t_par, rep_p["aligned"], rep_p["total"],
            (t_seq / t_par) if t_par > 0 else 0.0))
        same = _byte_equal(seq_path, par_path)
        print("[selftest] 逐字节一致：%s" % ("PASS" if same else "FAIL"))
        if not same:
            # 给出首个差异行，方便定位
            a = io.open(seq_path, encoding="utf-8").read().splitlines()
            b = io.open(par_path, encoding="utf-8").read().splitlines()
            for i, (x, y) in enumerate(zip(a, b)):
                if x != y:
                    print("  首个差异行 %d:\n    seq: %s\n    par: %s" % (i + 1, x[:160], y[:160]))
                    break
            print("  seq=%s\n  par=%s" % (seq_path, par_path))
            return 1
        return 0

    t0 = time.time()
    per_case = compare_all(cases, et_names, jobs)
    report = build_and_write(cases, per_case, args.out)
    _summary(report, args.out, time.time() - t0)
    return 0 if report["aligned"] == report["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
