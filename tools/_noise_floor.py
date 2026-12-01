"""测「单点整场」测量的噪声地板：同配置重复 N 次，看 mean_ms 的散布。

这直接回答「阈值能不能调小」：若 mean 散布 < 1%，则 3% 级改动可测；
若散布 > 5%，任何 <5% 的收益都会被噪声淹没，只能靠交错 A/B 或微基准。
"""
import json
import os
import subprocess
import sys
import statistics
import time

PY = sys.executable
N = int(sys.argv[1]) if len(sys.argv) > 1 else 40
REPS = int(sys.argv[2]) if len(sys.argv) > 2 else 6

means, p50s, walls = [], [], []
for i in range(REPS):
    out = f"output/perf/_noise_{i}.json"
    cmd = [PY, "-X", "utf8", "tools/bench_sim.py", "--n", str(N),
           "--rounds", "1", "--cpu-time", "--no-evidence", "--json", out,
           "--label", f"noise{i}"]
    t0 = time.perf_counter()
    subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    walls.append(time.perf_counter() - t0)
    d = json.load(open(out, encoding="utf-8"))
    means.append(d["mean_ms"])
    p50s.append(d["p50_ms"])
    print(f"rep{i}: mean={d['mean_ms']:.2f} p50={d['p50_ms']:.1f} "
          f"fps_core={d['fights_per_s_core']:.3f}", flush=True)

def spread(xs):
    m = statistics.median(xs)
    return (max(xs) - min(xs)) / m * 100, statistics.stdev(xs) / m * 100, m

for name, xs in (("mean_ms", means), ("p50_ms", p50s)):
    rng, sd, med = spread(xs)
    sem = sd / (len(xs) ** 0.5)
    print(f"{name}: 中位 {med:.2f}  极差 {rng:.2f}%  stdev {sd:.2f}%  "
          f"SEM(1sigma均值) {sem:.2f}%  -> 3sigma 可辨 {3*sem:.2f}%")
json.dump({"means": means, "p50s": p50s, "walls": walls},
          open("output/perf/_noise_floor.json", "w", encoding="utf-8"), indent=2)
