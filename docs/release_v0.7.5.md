# v0.7.5：DES 活跃冷却剪枝、回调指针表化与 `ItemState` 快照瘦身

游戏版本：1.1.10；平台：Windows x64，CPython 3.14 wheel；建议支持 AVX2 的 CPU。

本版在 v0.7.4（`8b2dfc0cf52eeb4e47073c63065e61812028914a6ba93380716f8b70fe8ba9c0`）基础上进一步完成单核热路径收尾优化，并保持 **StrictA 与 B1 全部 2,604 语料与 v0.7.4 逐比特一致（0 失配）**。最终发布 DLL SHA-256 为 `5fc0a25cdaba73a7f9a7e7c2b06d203f833ce79411e3d1f748851020eccc2886`（3-TU PGO+LTO 构建）：

- **`dispatch_callback` 319-case 函数指针表化**（`rules.hpp`）：将原 319 个 `case` 的 `switch(method)` 替换为编译期静态函数指针表 `kTable[319]`，消除长跳转表与 I-Cache 污染。
- **DES 活跃冷却列表与单物品 `ItemCooldown` 刷新快路径**（`core_des.inc`、`des_runtime.hpp`、`core_frame.inc`）：
  - `des_advance` 改用由 `set_cooldown_active` 失效重建的 `des_cooldown_items` 活跃子集（跳过背包、宝石与无冷却被动装，并在推进前快照 `side_stunned[2]`）。
  - `Scheduler::run` 对单物品冷却触发且无全局/他物脏标与附属规则计时器的常见场景走 `des_fast_cooldown_deadline` 直算快路径，跳过通用 `generation_++`、`Collector` 与 `remove_stale`。
- **B1 轻量事件裁剪、`rule_has_cooldown` 去虚化与 `ItemState` 680B 尾部瘦身**：
  - `activate` / `rule_activate` 与 `emit_stack_changed` 在 `!IsStrictA && !record_logged` 且无监听者时跳过 64B `EventPages` 写入或 `on_log` 回读。
  - `rule_has_cooldown` 对非镶嵌普通物品直接内联 `rule_base_has_cooldown`（仅 3 符文与 `MagicRing` 回退查表）。
  - 将 `item_metrics[80]` 与 `buff_label_timestamps[5]`（680B）移至 `ItemState` 末尾压缩热区布局，并在 `DesOpeningSnapshot::copy_item` 于 `record_per_item == 0` 时跳过该 680B 拷贝。
- **回归边界与一致性验收**：
  - **2,604/2,604 标准语料 vs v0.7.4**：Strict-A 回放 400B、Strict-A 批量 400B/事件摘要、B1 DES 批量 400B/事件摘要，以及 `n_threads = 1 vs 8` 400B 全部 **0 失配**。
  - **Zero-RNG**：`mismatches = 0`（`inc_vs_full_ok = true`）；**Gate 2（200 × 25 = 5,000 场）**：`win_diff_mean = -0.0102`、`max_dkw = 0.0122`，全通过。
- **Gate Tier 2 性能实测**（12 对独立进程 ABBA，对比 v0.7.4 `8b2dfc0c...`）：
  - **单核 200 组不同阵容（`st1_distinct200`）**：CPU 中位加速 **1.080×**（CI95 `[1.051×, 1.099×]`）、墙钟 **1.062×**、Cycles **1.059×**，吞吐中位 **1,983.2 场/秒**（最高 2,027.6 场/秒）。
  - **单核 10 阵容 × 20 种子（`st1_repeated10x20`）**：CPU 中位加速 **1.167×**（CI95 `[1.089×, 1.200×]`）、墙钟 **1.103×**、Cycles **1.100×**，吞吐中位 **8,504.2 场/秒**（最高 8,942.0 场/秒）。
  - **8 线程 200 组不同阵容（`mt8_distinct200`）**：墙钟中位加速 **1.089×**（CI95 `[1.061×, 1.214×]`），吞吐中位 **5,273.0 场/秒**（最高 5,474.5 场/秒）。
  - **8 线程 10 阵容 × 20 种子（`mt8_repeated10x20`）**：墙钟中位加速 **1.036×**（CI95 `[1.019×, 1.057×]`）、CPU ratio **1.320×**，吞吐中位 **11,919.8 场/秒**（最高 12,260.6 场/秒）。

完整收据见 [phase2c_v075](validation/phase2c_v075/)。历史发布说明见 [v0.7.4](release_v0.7.4.md)、[v0.7.3](release_v0.7.3.md)、[v0.7.2](release_v0.7.2.md)、[v0.7.1](release_v0.7.1.md) 与 [v0.7.0](release_v0.7.0.md)。
