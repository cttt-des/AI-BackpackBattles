#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""_np25_u_align.py — oracle rng_log ↔ gd rng_trace 的 PCG u 流对位。

原理：同一条 PCG32 流，randf_range(a,b)=a+(b-a)*u —— 从值反解 u，得到两侧
「原始 u 序列」。链位错位在 u 序列上表现为纯插/删块（值集合逐位对齐），
比按 (tag,args) 对位鲁棒（标签/参数差不影响 u）。

用法：python -X utf8 tools/_np25_u_align.py <oracle_log> <gd_trace> [--start-gd N]
"""
import argparse
import difflib
import io


def rows(p, is_oracle):
    out = []
    for ln in io.open(p, encoding="utf-8", errors="replace"):
        parts = ln.split()
        if len(parts) < 3:
            continue
        tag = parts[1]
        if tag in ("SRC", "LABEL", "ANIM", "BUS", "BUSL", "BUSD", "BALROLL", "ROLLW",
                   "SPD+", "SPD", "ESHUF", "GACT", "CDX", "INVU", "BLND", "CHRG", "TRIG"):
            continue
        if tag == "EVENT":
            out.append(("EVENT:" + parts[2], None, None))
            continue
        if "=>" not in ln:
            continue
        val = float(ln.split("=>")[1].split("@t")[0].split("|")[0].strip())
        args = parts[2:parts.index("=>")]
        try:
            a, b = float(args[0]), float(args[1])
        except (ValueError, IndexError):
            continue
        if tag.startswith("randInBox") or tag == "randf_range" or tag == "randf":
            u = val if b == a else (val - a) / (b - a)
            if -0.01 <= u <= 1.01:
                out.append((round(u, 6), tag, tuple(args)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("oracle_log")
    ap.add_argument("gd_trace")
    ap.add_argument("--start-gd", type=int, default=156)
    ap.add_argument("--window", type=int, default=80,
                    help="分歧点前后展示行数")
    args = ap.parse_args()

    o = rows(args.oracle_log, True)
    k = rows(args.gd_trace, False)[args.start_gd:]

    # 找最后同值锚（从前 40 对逐位同开始已验证）——这里直接从 0 对位到第一错位
    n = 0
    for a, b in zip(o, k):
        if a[0] != b[0]:
            break
        n += 1
    print("u 流前缀同位：%d 对" % n)
    lo, hi = max(0, n - args.window), min(len(o), n + args.window)
    # 值级 diff（把 u 当行文本）
    od = ["%s u=%s" % (t, u) for (u, t, _) in o[lo:hi]]
    kd = ["%s u=%s" % (t, u) for (u, t, _) in k[lo:hi]]
    for line in difflib.unified_diff(od, kd, "oracle", "gd", lineterm="", n=3):
        print(line)


if __name__ == "__main__":
    main()
