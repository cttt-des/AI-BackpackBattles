# v0.7.4：Batch A + Batch B 单核与调度器深度优化（StrictA 零偏移）

游戏版本：1.1.10；平台：Windows x64，CPython 3.14 wheel；建议支持 AVX2 的 CPU。

本版在 v0.7.3（`8e38322f579365667ac2bc245b5dccec5286ab32bf5fcac4f5d3b0ab741120de`）基础上合入 **Batch A（冷装配 / 快照 / 规则去虚化 / B1 裁剪）** 与 **Batch B（DES 调度器瘦身 / B1 0% 空抽 RNG 跳过）** 全部优化，并保持 **StrictA（`mode=0`）100% 原始语义与 2,604 语料逐比特对齐**。最终发布 DLL SHA-256 为 `8b2dfc0cf52eeb4e47073c63065e61812028914a6ba93380716f8b70fe8ba9c0`（3-TU PGO+LTO 构建）：

- **Batch A（O(1) 装配、稀疏快照、位图事件总线与规则去虚化）**：
  - 在 `SideState` 新增 `16×16` `fast_grid` 空间索引并将 `rule_bag_contains`（`!inside_cached`）改为直接 `cell_intersection`，大幅消减冷装配期背包扫格与临时 `ItemArray` 分配。
  - `DesOpeningSnapshot` 仅捕获/还原非空标量池并修复 `count == 1` 误建快照；`EventBus` 新增 128 位双字信号掩码拦截无监听信号并改用 `active_entries_` 增量还原（避免拷贝 78 KB 稀疏表）。
  - 批量去虚化 492/492 透传表（`opponent`、`isWeapon`、`canActivate`、`canBeEmpowered`、`postCombatStart`）及非宝石/非 `MagicRing` 快速分支；去除 `rule_base_trigger` 的 `volatile trace_speed` 与 `gain_cold` 阻塞性 `[[gnu::noinline]]`；合并 `item_damage_bounds` 并消除 `Result` 双重清零；仅对 `gd_sim_*_training` 关闭 `logged.push_back`；PGO 补齐 `repeated10x20` 训练负载并启用 `-fno-math-errno -fno-trapping-math`。
- **Batch B（DES 调度器瘦身与仅对 B1 生效的 0% 空抽 RNG 跳过）**：
  - `Scheduler::identify` 对 `ItemCooldown` 增加 `cooldown_id` $O(1)$ 直取槽位；`quantize` 改用乘法快取并增加同 tick `Inclusive` 快路径。
  - 删除无用的武器 `ResourceBoundary` 事件收集与全侧武器耐力标脏；`Callback` / `Deferred` / `Fatigue` 改为按实际变更精细标脏；`CharacterSecondTick` 在无 `Regen`/`Poison` 时惰性按需激活。
  - 通过 `if constexpr (!Host::strict_a)` 仅在 B1 训练路径跳过 `0%` 的 `double_attack_effect_chance` 与 `reflect_chance_percent` 空抽 RNG，**StrictA 保持 100% 原始 RNG 序列**。
- **回归边界与一致性验收**：
  - **2,604/2,604 标准语料 vs v0.7.3**：Strict-A 回放 400B、Strict-A 批量 400B/事件摘要、B1 8 线程 vs 单线程 400B 全部 **0 失配**；B1 单场按预期因跳过 0% 空抽 RNG 存在随机序列差异（`b1_batch_400B_mismatch = 2,597`），分布等价已通过 **Gate 2（200 × 25 = 5,000 场，`win_diff_mean = -0.0102`、`max_dkw = 0.0122`）** 验收。
  - **Zero-RNG**：`mismatches = 0`（`inc_vs_full_ok = true`）；8 项 `-O1` C++ 单元测试全部通过。
- **Gate Tier 2 性能实测**（12 对独立进程 ABBA，对比 v0.7.3 `8e38322f...`）：
  - **单核 200 组不同阵容（`st1_distinct200`）**：墙钟中位加速 **1.389×**（CI95 `[1.297×, 1.425×]`）、CPU **1.388×**，吞吐中位 **1,596.4 场/秒**（最高 1,683.3 场/秒）。
  - **单核 10 阵容 × 20 种子（`st1_repeated10x20`）**：墙钟中位加速 **1.465×**（CI95 `[1.272×, 1.637×]`）、CPU **1.438×**、Cycles **1.488×**，吞吐中位 **6,590.7 场/秒**（最高 6,961.6 场/秒）。
  - **8 线程 200 组不同阵容（`mt8_distinct200`）**：墙钟中位加速 **1.364×**（CI95 `[1.307×, 1.561×]`），吞吐中位 **3,849.3 场/秒**（最高 4,253.9 场/秒）。
  - **8 线程 10 阵容 × 20 种子（`mt8_repeated10x20`）**：墙钟中位加速 **1.499×**（CI95 `[1.440×, 1.580×]`），吞吐中位 **9,658.8 场/秒**（最高 10,882.3 场/秒）。

完整收据见 [phase2c_v074](validation/phase2c_v074/)。历史发布说明见 [v0.7.3](release_v0.7.3.md)、[v0.7.2](release_v0.7.2.md)、[v0.7.1](release_v0.7.1.md) 与 [v0.7.0](release_v0.7.0.md)。
