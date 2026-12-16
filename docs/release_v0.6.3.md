# v0.6.3 — 1.1.10 原生模拟器 v3_pgo + Step 2.2 性能优化版

游戏版本 1.1.10，Windows x64 / AVX2；wheel 需要 CPython 3.14。

- 将经严格验收的 `v3_pgo` 与 Step 2.2（非 FP 降阶、无 TLS 常量回退、去 RTTI `meta()`/指针判定、AST 非覆写自调用去虚化、静态枚举折叠、`CoreEvent` 按需参数物化、受逃逸保护的 `CoreEventBus` 信号缓存、`CoreCharacter` Buff 直索引、`CoreItem::fn_getGemsNoNull` 直接扫描及无害 `CoreHooks` 早退剪枝）正式合并至主分支。
- **完整严格验收**：
  - `real200`：200 场结果全一致，**174,920/174,920** 规范事件逐条匹配；
  - `training600`：600 场训练对抗全一致；
  - **2,604/2,604 逐事件严格门禁全通过**（基准 `914/914` + 扩展 `1,690/1,690`，`winner_mismatch=0`，含严格宝石/道具归因与棱镜站位校验）；
  - **714/714 源码生成重放与负向拒绝自检**全部通过；
  - **独立代码审查（`codex-worker`）**：初审识别的 P1/P2 问题（含 `CoreEventBus::set_prop(signalIDs)` 外部别名逃逸）已全部修复并重编复验。
- **校准性能对比（12 对独立进程 ABBA/BAAB，固定分层真实 200 场回放）**：
  - 对比前一本地基线 `v3_pgo`（`d9dad837`）：CPU 中位耗时降低 **+13.27%**（95% 区间 `[12.66%, 14.11%]`），墙钟降低 **+12.58%**，周期降低 **+12.28%**（`credible_common_improvement=true`）；配对回放速率 CPU 中位 **263.73 场/秒**（极值 190.51 ~ 316.49），同轮 `v3_pgo` 中位 231.07 场/秒（此前 `v3_pgo` 相对 v0.6.2 CEA 已累计 CPU 降低 **+20.52%**）。

## 下载

- `BackpackSimulator.exe`：独立 GUI。
- `backpack_battles_sim-0.6.3-cp314-cp314-win_amd64.whl`：Python 接口（保留经验证的 v0.6.1 旧版 `.pyd` Cython 扩展）。
- `native-runtime-1.1.10-v0.6.3.zip`：DLL、绑定、运行数据和清单；源码运行时解压到 `dist/native_1_1_10/`。
- `SHA256SUMS.txt`：发布资产哈希。

DLL SHA-256：`3539cf4415f7f96053a3635417354801e5e9076b77a8cf67c92149bbc66920a5`。

完整结果见 [发布包验证](https://github.com/cttt-des/BackpackBattles-Simulator/blob/v0.6.3/docs/release_v0.6.3_verification.json) 和 [内核逐事件验收](https://github.com/cttt-des/BackpackBattles-Simulator/blob/v0.6.3/docs/validation/native_1_1_10_full_gate.json)。
