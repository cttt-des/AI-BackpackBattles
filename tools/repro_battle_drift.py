# -*- coding: utf-8 -*-
"""repro_battle_drift.py —— 检查引擎同进程跨场状态泄漏

使用 backpack_native/selftest_case.json 的固定 v3 阵容和旧脚本的种子。
阵容已从历史库抽样改为仓库自带样例，指纹不能与旧报告直接比较。

用法:
    python tools/repro_battle_drift.py            # 两组同进程对照
    python tools/repro_battle_drift.py --once     # 只跑一场（供外部循环）

可设置 GD_PURE_PY=1 验证纯 Python 版本。预期各组与独立进程的 --once 结果一致。
"""
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

if os.environ.get("GD_PURE_PY") == "1":
    import tools._purepy_arm  # noqa: F401

from simulator.gd_core_engine import GDCoreEngine  # noqa: E402
import gd_core_py._rt as RT  # noqa: E402

SEED = 12354


def _pair():
    case = json.loads((ROOT / "backpack_native/selftest_case.json").read_bytes())
    return case["player"], case["opponent"], SEED


def _fp(p, o, seed):
    e = GDCoreEngine(p, o, seed=seed)
    e.run()
    evs = [(round(getattr(ev, "t", 0), 6), str(getattr(ev, "origin", None)),
            str(getattr(ev, "params", None))[:50]) for ev in e.log.events]
    h = hashlib.sha256(json.dumps(evs, default=str).encode()).hexdigest()[:12]
    return h, int(e._ticks), len(evs)


def main(argv):
    p, o, seed = _pair()
    if "--once" in argv:
        h, t, n = _fp(p, o, seed)
        print(h, t, n)
        return 0

    print("A 原样连跑 4 次:")
    for _ in range(4):
        print("   ", _fp(p, o, seed))

    print("B 每场前手动 _bind_battle(seed):")
    for _ in range(4):
        RT._bind_battle(seed)
        print("   ", _fp(p, o, seed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
