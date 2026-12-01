# -*- coding: utf-8 -*-
"""扫描内核与驱动：是否存在按 case_id / run_id 特判的代码。"""
import io, os, re, sys
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAT = re.compile(r'(case_id|run_id|case\s*==|case_id\s*in|"run\d+)', re.I)
SKIP_DIRS = {"output", "node_modules", "__pycache__", "decompile", "oracle", "archive", "docs", "native_sim_cpp"}
HITS = []
for root, dirs, files in os.walk(_ROOT):
    dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
    for fn in files:
        if not fn.endswith(".py"): continue
        p = os.path.join(root, fn)
        rel = os.path.relpath(p, _ROOT)
        if rel.startswith("tools" + os.sep + "_"): continue
        try:
            txt = io.open(p, encoding="utf-8", errors="ignore").read()
        except Exception: continue
        for i, line in enumerate(txt.split("\n"), 1):
            if PAT.search(line) and ("run" in line.lower() or "case_id" in line):
                HITS.append((rel, i, line.strip()[:120]))
print(f"命中 {len(HITS)} 处")
from collections import Counter
c = Counter(h[0] for h in HITS)
for f, n in c.most_common(20):
    print(f"   {f:56s} {n} 处")
print()
print("=== 内核目录（gd_core_py）里的命中 ===")
for f, i, l in HITS:
    if "gd_core_py" in f:
        print(f"   {f}:{i}: {l}")
