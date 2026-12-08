# v0.7.2：Phase 2B 原生批内多线程并发与开局快照复用

游戏版本：1.1.10；平台：Windows x64，CPython 3.14 wheel；建议支持 AVX2 的 CPU。

本版在 v0.7.1（Phase 2A B1 DES 训练加速内核）基础上合入 **Phase 2B** 两项纯 C++ 批量接口优化，最终发布 DLL SHA-256 为 `1488935ee6293ffcfdaa0032402be8660ce1b1ca49ba2b39e5793d37c1543aca`（3-TU PGO+LTO 构建）：

- **C++ 原生批内多线程并发**：`gd_sim_run_batch` 与 `gd_sim_run_batch_training` 现正式启用 `n_threads` 参数，在无事件日志/调试观察开启时通过 `WorkspaceBorrow` 池与原子动态任务窃取并发执行批内对局，并保持异常安全与最小失败索引契约。
- **批内确定性开局快照复用（`DesOpeningSnapshot`）**：在单次 `batch()` 生命周期内对重复出现的同一 `PackedSide` 对（同指针或同字节内容）原位恢复开局装配状态并仅重放 `BalancedRng` 种子初始化，跳过重复格网碰撞、邻接扫描与规则注册；批结束立即销毁，不跨批常驻；含 `MagicRing` 等种子相关开局时自动回退冷装配。
- **确定性与等价性验收**：
  - `des_snapshot_tests` 748 项校验通过（50 场冷建/恢复对拍 400B 结果与全量 `RngImage` 逐比特一致）。
  - 多线程（`n_threads = 2, 4, 8` vs `1`）在 Strict A 与 B1 模式下 200 场 400B 逐字节失配 `mt_mismatches = 0`。
  - 批内重复阵容（10 组 × 20 种子，交替 `reseed_after_player_character = 0/1`，1/4 线程）vs 冷建：`repeated_pair_snapshot_mismatches = 0`。
- **Gate Tier 2 性能实测**（12 对独立进程 ABBA，对比 v0.7.1 `0666ca71...`）：
  - **200 组不同阵容（`n_threads=8`）**：墙钟中位加速 **1.826×**（CI95 `[1.684×, 2.132×]`），吞吐中位 **1,570.24 场/秒**（1,305.65 ~ 1,796.03 场/秒）。
  - **10 阵容 × 20 种子（单线程快照复用）**：墙钟中位加速 **1.784×**（CI95 `[1.633×, 1.908×]`），吞吐中位 **2,672.42 场/秒**（2,072.50 ~ 2,818.52 场/秒）。
  - **10 阵容 × 20 种子（8 线程 + 快照复用）**：墙钟中位加速 **3.099×**（CI95 `[2.920×, 3.233×]`），吞吐中位 **4,653.65 场/秒**（3,901.38 ~ 4,880.77 场/秒）。

完整收据见 [Phase 2B 发布证据](validation/native_phase2b_v072_release.json) 与 [门禁总账](validation/native_1_1_10_full_gate.json)。历史发布说明见 [v0.7.1](release_v0.7.1.md) 与 [v0.7.0](release_v0.7.0.md)。
