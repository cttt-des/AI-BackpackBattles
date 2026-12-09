# v0.7.3：Phase 2C 单核深度优化与完整 2604 差分回归收口

游戏版本：1.1.10；平台：Windows x64，CPython 3.14 wheel；建议支持 AVX2 的 CPU。

本版在 v0.7.2（Phase 2B 批内多线程与开局快照复用）基础上完成 **Phase 2C** 全部单核深度优化，并保持全部 Strict-A 与 B1 语料契约不变。最终发布 DLL SHA-256 为 `8e38322f579365667ac2bc245b5dccec5286ab32bf5fcac4f5d3b0ab741120de`（3-TU PGO+LTO 构建）：

- **Step 2C-1（`Scheduler::refresh` 堆去重与精密脏掩码）**：缓存 `controls()` 中的 `budget_id_` 与 `timeout_id_` 状态避免重复堆调整；无脏标记时跳过空刷 `refresh()`；将 `des_dispatch` 末尾全局标脏按是否推进时钟、电荷状态与 `ResourceBoundary` 精确缩窄为 `global_dirty_mask_` 子组，并按耐力（仅角色 + 武器）与速度（仅激活冷却物品）拆分 `des_dirty_side`。
- **Step 2C-2（快照强类型扁平还原与批内重复对阵校验去重）**：消除 `DesOpeningSnapshot` 中的 `std::function<void()>` 写回闭包与 `ItemState` 双重清零（`prepare_for_overwrite`）；`mode == 1` 下命中同一 `(player, opponent)` 快照时仅保留每场 `BattleOptions` 域界校验，跳过重复 `validate_c_api` 与 `select_rule_backend`。
- **Step 2C-3（`DesRuntime` 冷区剥离与战斗期内存复用）**：将仅回放使用的 `ReplayConfig`、`flicker_views` 与 `pending_views` 移入按需分配的 `ColdReplayBuffers`（缩减热布局 ~236 KB 并取消每场 117 KB 栈构造）；在 `DesRuntime` 内跨局持久化复用 `des::Scheduler` 与 `entities_` 容量；以 256 项固定页池 `EventPages` 替代 `std::deque<Event>` 消除战斗期事件容器反复分配/释放。
- **Step 2C-4（启动空事件剪枝与热点路径去虚化）**：DES 模式下跳过纯空 `Clash`（`1.0s`）并折叠 `Activate` 准备步长；`DesRuntime` 编译期折叠 `visual_rng_enabled()` 为 `false`；对 `dispatch_getCooldown`（519/519）直接内联调用，对 508/519 非自定义 `trigger` 直接内联 `rule_base_trigger`；无监听信号提前跳过 `EventArgs` 构造；拆分 `buffs::Runtime::gain` 永久正面 Buff 内联快路；并在 `rule_base_item_added` 先判非空 `cached_points` 以剪除空颜色虚表调用。
- **回归边界与确定性验收**：
  - 单元测试：`des_runtime_tests`（150,929 checks）、`startup_tests`（480,070 checks）、`temporary_stamina_int_tests`（149,989 checks）、`des_snapshot_tests`（779 checks / 50 fights）全通过。
  - **2,604/2,604 标准语料逐对差分 vs v0.7.2**：Strict-A 回放 400B、Strict-A 批量 400B/事件摘要、B1 DES 400B/事件摘要，以及 `n_threads = 1 vs 8` 400B 全部 **0 失配**；`directed_rainbow_stamina_geometry_fixture` 通过 `tools/_cpp_verify_events.py` 严格检查；Zero-RNG（0 失配）、`verify_phase2b --determinism`（`mt_mismatches = 0`, `repeated_pair_snapshot_mismatches = 0`）与 Gate 2（200 × 25 = 5,000 场，`max_dkw = 0.0108`）全通过。
- **Gate Tier 2 性能实测**（12 对独立进程 ABBA，对比 v0.7.2 `1488935e...`）：
  - **单核 200 组不同阵容（`st1_distinct200`）**：墙钟中位加速 **1.315×**（CI95 `[1.204×, 1.446×]`）、CPU **1.286×**，吞吐中位 **891.15 场/秒**（最高 963.72 场/秒）。
  - **单核 10 阵容 × 20 种子（`st1_repeated10x20`）**：墙钟中位加速 **1.389×**（CI95 `[1.356×, 1.425×]`）、CPU **1.423×**，吞吐中位 **3,806.85 场/秒**（最高 3,960.36 场/秒）。
  - **8 线程 200 组不同阵容（`mt8_distinct200`）**：墙钟中位加速 **1.339×**（CI95 `[1.219×, 1.443×]`），吞吐中位 **2,656.35 场/秒**（最高 3,001.80 场/秒）。
  - **8 线程 10 阵容 × 20 种子（`mt8_repeated10x20`）**：墙钟中位加速 **1.232×**（CI95 `[1.153×, 1.347×]`），吞吐中位 **6,008.17 场/秒**（最高 6,527.93 场/秒）。

完整收据见 [Phase 2C 发布证据](validation/native_phase2c_v073_release.json) 与 [门禁总账](validation/native_1_1_10_full_gate.json)。历史发布说明见 [v0.7.2](release_v0.7.2.md)、[v0.7.1](release_v0.7.1.md) 与 [v0.7.0](release_v0.7.0.md)。
