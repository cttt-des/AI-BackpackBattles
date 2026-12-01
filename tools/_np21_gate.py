#!/usr/bin/env python3
"""np21 守门：定向场 gd 腿（Godot scratch）+ py 腿（run_py scratch）对语料双判据比对。

用法：
  python -X utf8 tools/_np21_gate.py --cases run570_r18,run702_r18 [--tag np21_gate] [--skip-py]

- gd 腿：ORACLE_ALIGN_OUT 重定向 output/oracle/align/<tag>_gd（不动主产物），目标场
  先删后跑（幂等跳过绕过）。
- py 腿：run_py 落 output/oracle/align/<tag>_py，同样先删后跑；激活顺序取自同 tag
  的 gd 产物（run_py 的 GD_OUT 联动）。
- 判据与 verify_oracle 完全一致：canonical 事件元组 + 渲染行，两口径全过才算 PASS。
- 退出码：0=全绿；1=有红（逐场列出 ev/ln 首分歧位）；2=腿运行失败。
"""
import argparse
import io
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import verify_oracle as V  # noqa: E402


def _cmp(cid, path, et):
    """语料 vs 指定腿产物：双判据。返回 (ok, ev_idx, ln_idx)。"""
    o = V.canonical_stream(os.path.join(V.FIGHTS_DIR, cid, "events.json"), et)
    g = V.canonical_stream(path, et)
    ev = V.first_divergence([V._tuple_of(e) for e in o], [V._tuple_of(e) for e in g],
                            "corpus", "leg")
    ln = V.first_divergence(V.render_lines(o), V.render_lines(g), "corpus", "leg")
    return (ev["kind"] is None and ln["kind"] is None,
            ev.get("index"), ln.get("index"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", required=True, help="逗号分隔 case_id")
    ap.add_argument("--tag", default="np21_gate", help="scratch 标签")
    ap.add_argument("--skip-py", action="store_true", help="只跑 gd 腿")
    a = ap.parse_args()
    ids = [c for c in a.cases.split(",") if c]
    gd_dir = os.path.join(V.ALIGN_DIR, a.tag + "_gd")
    py_dir = os.path.join(V.ALIGN_DIR, a.tag + "_py")
    for cid in ids:
        shutil.rmtree(os.path.join(gd_dir, cid), ignore_errors=True)
        shutil.rmtree(os.path.join(py_dir, cid), ignore_errors=True)

    V.GD_OUT = gd_dir
    # ★ 限场：run_godot 只透传 ORACLE_ALIGN_OUT/CHUNK——不设 CASES 会让 Godot
    #   把全 914 场灌进 scratch（30 分钟级浪费 + 内存爬升）。此处显式限场。
    os.environ["ORACLE_ALIGN_CASES"] = ",".join(ids)
    rc = V.run_godot(case_ids=ids, chunk=0)
    del os.environ["ORACLE_ALIGN_CASES"]
    if rc != 0:
        print("[gate] gd 腿运行失败 rc=%d" % rc)
        return 2
    et = V._et_names()
    bad = []
    for cid in ids:
        ok, ev_i, ln_i = _cmp(cid, os.path.join(gd_dir, cid, "events.json"), et)
        print("[gate][gd] %s %s%s" % (cid, "PASS" if ok else "RED",
                                      "" if ok else " ev@%s ln@%s" % (ev_i, ln_i)))
        if not ok:
            bad.append("gd:" + cid)

    if not a.skip_py:
        fixture = {c["case_id"]: c for c in
                   json.load(io.open(V.CASES_JSON, encoding="utf-8"))["cases"]}
        V.PY_OUT = py_dir
        prc = V.run_py([fixture[c] for c in ids if c in fixture])
        if prc != 0:
            print("[gate] py 腿运行失败 rc=%d" % prc)
            return 2
        for cid in ids:
            ppath = os.path.join(py_dir, cid, "events.json")
            if not os.path.exists(ppath) or V._event_count(ppath) <= 0:
                print("[gate][py] %s RED 缺产物" % cid)
                bad.append("py:" + cid)
                continue
            ok, ev_i, ln_i = _cmp(cid, ppath, et)
            print("[gate][py] %s %s%s" % (cid, "PASS" if ok else "RED",
                                          "" if ok else " ev@%s ln@%s" % (ev_i, ln_i)))
            if not ok:
                bad.append("py:" + cid)

    if bad:
        print("[gate] RED LIST: %s" % ",".join(bad))
        return 1
    print("[gate] ALL PASS (%d 场，gd%s 腿)" % (len(ids), "" if a.skip_py else "+py"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
