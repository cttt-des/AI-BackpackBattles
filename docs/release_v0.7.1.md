# v0.7.1：Phase 2A DES 训练加速内核与无日志默认训练入口

游戏版本：1.1.10；平台：Windows x64，CPython 3.14 wheel；建议支持 AVX2 的 CPU。

本版在 v0.7.0 全 519 物品静态内核基础上合入 **Phase 2A（Route B1：`FrameGrid60Hz DES`）**，并将默认训练入口切换为不输出日志的 B1 模式，同时完整保留开启事件日志与 Strict A 逐字节对齐能力。最终发布 DLL SHA-256 为 `0666ca71a53cd8e33142cd8a274685a9e04093c159fa9b6b7d093557ae1b4595`（3-TU PGO+LTO 构建）。

- **默认训练入口与日志控制**：
  - `gd_sim_run_one_training` 与 `gd_sim_run_batch_training` 默认使用 **`mode=1`（B1 DES 无日志模式，`emit_events=0`）**，编译期剥离视觉存储与冷统计指标。
  - 保留开启日志能力：可通过 `stage0_run_batch(..., mode, emit_events=1)`、`gd_sim_set_dbg_events(1)` / `gd_sim_dbg_*` 启用紧凑事件日志与调试事件；非训练入口 `gd_sim_run_one` / `gd_sim_run_batch` 继续使用 `mode=0`（Strict A）。
- **正确性与统计等价验收**：
  - **Zero-RNG 确定性夹具**：`mismatches = 0`（`stamina_weapon_fatigue` 2131 ticks / 160 events，`heal_poison_timer_speed` 2011 ticks / 94 events，`inc_vs_full_ok: true`）。
  - **Gate 1（200 场真实对局）**：`strict_vs_v070_mismatch = 0/200`、`inc_vs_full_mismatch = 0/200`、`emit0_vs_emit1_mismatch = 0/200`、`log_validate_fail = 0/200`；随机触发对局因跨帧合并计算的 1 ULP 浮点边界导致少数 RNG 分叉（`lcs_median = 0.9815`，`win_match_rate = 0.95`）。
  - **Gate 2（5,000 场统计等价性，25 seeds/job）**：`passed: true`，`win_diff_mean = -0.0074`（CI95 `[-0.01914, +0.00434]`），`combat_time_mean_diff_s = +0.0105s`，`end_frame_mean_diff = +0.630`，`event_count_rel_mean_diff = +0.881%`，7 项核心 CDF 最大 KS 距离 `max_dkw = 0.0108 <= 0.05`。
- **性能与真实吞吐**（对比 v0.7.0 `9aa945f0...`，固定真实 200 场负载，`emit_events=0`）：
  - **Gate 3 Tier 2（12 对独立进程 ABBA，`cpu=2`）**：CPU 中位加速 **1.203×**（CI95 `[1.138×, 1.306×]`），墙钟中位加速 **1.181×**（CI95 `[1.130×, 1.366×]`），Cycles 中位加速 **1.189×**（CI95 `[1.160×, 1.308×]`）。
  - **单核真实吞吐**：Wall 中位 **810.20 场/秒**（极值 688.68 ~ 901.64 场/秒）；CPU 口径中位 **875.28 场/秒**（极值 752.94 ~ 1,003.92 场/秒）。
  - **多核并行真实吞吐（本机 4 物理核 / 8 逻辑线程）**：4 进程并行中位 **1,738.07 场/秒**（1,404.25 ~ 1,918.56 场/秒）；8 进程并行中位 **2,161.84 场/秒**（2,037.26 ~ 2,232.43 场/秒）。按整机满载 20% 换算约 **432.37 场/秒**（407.45 ~ 446.49 场/秒），按单核 20% 换算约 **162.04 场/秒**（Wall）。

完整收据清单见 [Phase 2A 发布证据](validation/native_phase2a_v071_release.json) 与 [门禁总账](validation/native_1_1_10_full_gate.json)。历史 v0.7.0 发布说明见 [v0.7.0 说明](release_v0.7.0.md)。
