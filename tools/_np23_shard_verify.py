# -*- coding: utf-8 -*-
"""np23 分片验证器（2026-10-29 起为薄封装）。

并行已下沉到 `tools/verify_oracle.py`（gd / py / compare 三腿全并行、
并行度按当时 CPU 与可用内存**自动**决定，上限 5），本脚本只负责：
  1. 可选先删主产物（--rerun）；
  2. 依次跑三腿 + 汇总落盘；
  3. 打印对齐数与红场清单。

用法：
  python -X utf8 tools/_np23_shard_verify.py                  # 全量三腿（自动并行）
  python -X utf8 tools/_np23_shard_verify.py --skip-gd        # 只 py + compare
  python -X utf8 tools/_np23_shard_verify.py --shards 5       # 强制 5 路（仍受上限约束）
  python -X utf8 tools/_np23_shard_verify.py --rerun <cid,...> # 先删这些场的产物强制重跑

详细说明见 docs/parallel_workflow.md。
"""
import argparse
import io
import json
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.chdir(ROOT)
import godot_headless as gh  # noqa: E402
import verify_oracle as V  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", type=int, default=0,
                    help="三腿并行度（0=按机器资源自动；上限 %d）" % V.PARALLEL_MAX_JOBS)
    ap.add_argument("--skip-gd", action="store_true")
    ap.add_argument("--skip-py", action="store_true")
    ap.add_argument("--rerun", default="", help="逗号分隔 case_id：先删主产物强制重跑")
    a = ap.parse_args()

    all_cases = V.select_cases(0)
    jobs = V.auto_jobs(len(all_cases), a.shards)
    print("[并行] 三腿 jobs=%d（CPU %d 核，可用内存 %.1f GB，上限 %d）" % (
        jobs, os.cpu_count() or 1, V._avail_mem_gb(), V.PARALLEL_MAX_JOBS))
    cases = [c["case_id"] for c in all_cases]

    if a.rerun:
        for cid in [x for x in a.rerun.split(",") if x]:
            for d in (V.GD_OUT, V.PY_OUT):
                shutil.rmtree(os.path.join(d, cid), ignore_errors=True)
            print("[rerun] 已删主产物:", cid)

    t0 = time.time()
    if not a.skip_gd:
        rc = V.run_godot_parallel(cases, jobs)
        print("[gd] 完成 %.1f 分钟（rc=%s）" % ((time.time() - t0) / 60, rc))

    if not a.skip_py:
        tp = time.time()
        fixture = {c["case_id"]: c for c in all_cases}
        V.run_py_parallel([fixture[c] for c in cases if c in fixture], jobs)
        print("[py] 完成 %.1f 分钟" % ((time.time() - tp) / 60))

    tc = time.time()
    # 走 verify_oracle 的 --compare-only：复用其报告组装 + 落盘 + 汇总口径
    subprocess.run([sys.executable, "-X", "utf8", "tools/verify_oracle.py",
                    "--compare-only", "--compare-jobs", str(jobs)], cwd=ROOT,
                   startupinfo=gh.worker_startupinfo())
    print("[compare] %.1f 分钟" % ((time.time() - tc) / 60))

    d = json.load(io.open(V.ALIGNMENT_JSON, encoding="utf-8"))
    red = [c["caseId"] for c in d["perCase"] if c["match"] != "三方一致"]
    print("ALIGNED %d/%d" % (d["aligned"], d["total"]))
    print("RED %s" % ";".join(red))
    print("总耗时 %.1f 分钟" % ((time.time() - t0) / 60))


if __name__ == "__main__":
    main()
