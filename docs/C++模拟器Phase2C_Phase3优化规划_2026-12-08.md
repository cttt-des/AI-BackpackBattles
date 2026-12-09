# C++ 模拟器 Phase 2C（单核深度优化）→ Phase 3（多线程架构优化）执行规划

> **制定日期**：2026-12-08  
> **基线版本**：`v0.7.2`（[libgdcore.dll](file:///d:/文件资料/学习/自动背包AI/backpack_native/libgdcore.dll)，SHA-256 `1488935ee6293ffcfdaa0032402be8660ce1b1ca49ba2b39e5793d37c1543aca`）  
> **核心指导原则**：**先榨干单核确定性优化（Phase 2C），再重构多线程调度架构（Phase 3）**。先降低单核单场纯 CPU 耗时，才能消除多线程并发下的放大损耗，并避免把未优化的单核缺陷带入线程池。

---

## 一、实测基线与热点依据（来自 `v0.7.2` 真实测量）

### 1.1 单核 B1 训练路径原生热点（1,998 栈样本，`25 对手 × 8 种子`）

| 热点符号 / 模块 | Inclusive 样本（占比） | Leaf 样本（占比） | 对应源码位置 |
|---|---:|---:|---|
| `des::Scheduler::refresh` | **457 (22.9%)** | **386 (19.3%)** | `native_sim_cpp/static_v1/runtime/des_runtime.hpp`、`core_des.inc` |
| `rule_base_trigger` | **440 (22.0%)** | — | `native_sim_cpp/static_v1/runtime/core_runtime.hpp` |
| `des::Scheduler::run`（主循环自身） | 1,627 (81.4%) | **261 (13.1%)** | `native_sim_cpp/static_v1/runtime/des_runtime.hpp` |
| `dispatch_callback`（`EventBus`） | **226 (11.3%)** | **51 (2.6%)** | `native_sim_cpp/static_v1/runtime/event_bus.hpp` |
| `battle::assemble` | 202 (10.1%) | 31 (1.6%) | `native_sim_cpp/static_v1/runtime/lifecycle.hpp` |
| `damage::item_attack` | 198 (9.9%) | — | `native_sim_cpp/static_v1/runtime/damage_runtime.hpp` |
| `des_begin` → `frame::start` | 196 (9.8%) | — | `native_sim_cpp/static_v1/runtime/frame_runtime.hpp`、`core_des.inc` |
| `frame::activate` | 142 (7.1%) | — | `native_sim_cpp/static_v1/runtime/frame_runtime.hpp` |
| `buffs::Runtime::gain` | — | **73 (3.7%)** | `native_sim_cpp/static_v1/runtime/buff_runtime.hpp` |
| `damage::take_damage` | — | **46 (2.3%)** | `native_sim_cpp/static_v1/runtime/damage_runtime.hpp` |
| `des::Scheduler::add` | — | **31 (1.6%)** | `native_sim_cpp/static_v1/runtime/des_runtime.hpp` |
| `des_snapshot_detail::Image::pool`（`std::function`） | — | **29 (1.5%)** | `native_sim_cpp/static_v1/runtime/des_snapshot.hpp` |
| `run_in_workspace` 外壳（入参校验/恢复） | ~135 (6.8%) | — | `native_sim_cpp/static_v1/kernel_api.cpp` |

### 1.2 多线程实测现状（4 物理核 / 8 逻辑线程，每组 800 场）

- **`distinct200`**：1 线程 `564.32` 场/秒（`cpu=1.359s`）→ 4 线程 `1,179.90`（`2.09×`，`cpu=2.234s`）→ 6 线程 `1,413.80`（`2.51×`，`cpu=2.555s`）→ 8 线程 `1,431.95`（`2.54×`，`cpu=2.758s`）。
- **`repeated10x20`**：1 线程 `2,332.78` 场/秒（`cpu=0.344s`）→ 4 线程 `3,128.09`（`1.34×`，`cpu=0.852s`）→ 8 线程 `3,311.71`（`1.42×`，`cpu=1.266s`，**总 CPU 暴涨 3.68 倍**）。

---

## 二、Phase 2C：单核深度优化（按步骤逐一执行与验收）

> **通用开发与验收约束**：
> - 所有编译、测试与基准均通过 `python output/_v1110/run_native_managed.py ...` 执行；
> - 每完成一个 Step，先在当前单步做 **PGO+LTO（或固定构建配置）单核 Tier 1/2 对照 + 逐字节/Gate 2 校验**，确认净收益 > 噪声包络且语义 0 回退后，再推进下一步；若某步实测无净收益，立即回退该步代码并记录原因。

---

### Step 2C-1：消除 `Scheduler::refresh` 冗余堆操作与全局重扫（目标热点：`22.9%`）

- **现状与可删除工作**：
  1. `des_runtime.hpp:363` `refresh()` 末尾**每次都无条件调用 `controls(host.des_combat_origin())`**，进而每次都对 `budget_id_`（整个战斗期间永不变化）和 `timeout_id_`（仅在 `des_activated` 从 `false → true` 时变化一次）执行 `heap_.upsert()`，白白多出 2 次堆调整。
  2. `des_runtime.hpp:436` 每次 `des_dispatch()` 后**无条件调用 `refresh(host, full_refresh_mode)`**，即使本轮既无 `dirty_entities_` 也无 `global_dirty_` 也要自增 `generation_`、调 `sync_entities` 和 `controls()`。
  3. `core_des.inc` 中凡触发 `BuffTimer`、`Fatigue`、`Callback`、`EndDeferred`、`ContextDeferred` 均调用 `des_dirty_global()`，导致 `des_collect_global` 每次把所有全局源（`RuleTimer`、`ChargeStep`、`CharacterRage`、`CharacterAutoRage`、`BuffTimer`、`ResourceBoundary`、`Fatigue`、`Callback`、`EndDeferred`、`ContextDeferred`）全量重算并 upsert 一遍。
- **具体执行步骤**：
  1. 在 `Scheduler`（`des_runtime.hpp`）中为 `budget_id_` 设置一次初始化标记，在 `controls()` 中仅当 `origin` 状态或 `timeout_dispatched_` 发生变化时才更新 `timeout_id_`。
  2. 在 `Scheduler::run()` 每次事件分发后，仅当 `!dirty_entities_.empty() || !pending_entities_.empty() || global_dirty_ || host.state().item_count + 2 != entity_count_` 时才进入 `refresh()`；同 `tick` 连续弹窗事件若无任何脏标记则直接弹出下一事件。
  3. 将 `global_dirty_` 细分为位掩码 `global_dirty_mask`（按需拆为 `Timers/Charge/Rage/Buffs/Resource/Fatigue/Deferred` 等子组），`des_collect_global` 仅重算与 `remove_stale` 对应脏子组的 `SourceId` 子集。
- **新增成本与风险**：增加位掩码维护与几个 `if (mask & bit)` 分支；风险在于漏标某个全局子组导致调度器丢失触发。
- **最小验证门禁**：
  - `des_runtime_tests` 全绿；
  - `verify_phase2a.py --zero-rng`（0 失配）、`--gate1`（`inc_vs_full_mismatch == 0`，验证细分脏掩码与 `full_refresh` 逐字节一致）；
  - 单核对比 `v0.7.2`（`distinct200` 与 `repeated10x20`，`n_threads=1`）确认 CPU/Wall 净下降。
- **停止条件**：若全量对比 `inc_vs_full` 出现任何 1 场失配且无法通过补齐脏位掩码修复，回退子组拆分、保留控制源去重与空刷跳过。

---

### Step 2C-2：消除 `DesOpeningSnapshot` 的 `std::function` 间接调用 + 批内入参校验去重（目标热点：`1.5% + ~6.8%`）

- **现状与可删除工作**：
  1. `des_snapshot.hpp` 使用 `std::vector<std::function<void()>> writes` 存储 492 个 `ScalarStorage` 池与各动态数组/字典的写回闭包，每次 `restore()` 都要循环执行数百次间接函数调用（占 29 个叶子样本）。
  2. `kernel_api.cpp:run_in_workspace()` 对同一批中重复出现的相同 `PackedSide` 对，每次都要重跑一遍 `input::validate_c_api(...)` 与 `select_rule_backend(...)`（逐格扫描 `cells_xy`、物品 ID、宝石槽位与 `admitted_kinds`）。
- **具体执行步骤**：
  1. 在 `des_snapshot.hpp` 中把 `std::vector<std::function<void()>>` 替换为显式强类型还原函数 `Image::restore_to(BattleState&, DesRuntime&)`，直接按 `active_` 索引循环写回各 `Store`（492 个 `ScalarStorage` 池直接按 `for (size_t k = 0; k < 492; ++k)` 扁平循环恢复），消除全部 `std::function` 堆分配与间接跳转。
  2. 在 `HostRunArgs` / `DesOpeningSnapshot` 中记录已通过 `validate_c_api` + `business_domain` + `select_rule_backend` 的 `(player, opponent)` 键及 `generated_backend` 结果（注意：`BattleOptions` 中的 `max_time` / `seed` / `custom_health_multiplier` 仍需每场检查 `business_domain` 的 `options` 部分，仅跳过对未变 `PackedSide` 网格/物品/几何的重复扫描）。
- **新增成本与风险**：增加约几十行类型化还原代码；`BattleOptions` 域界校验必须保留每场独立检查，不能一并跳过。
- **最小验证门禁**：
  - `des_snapshot_tests` 全绿（含 `NaN/Inf` 异常 `BattleOptions` 负向测试用例）；
  - `verify_phase2b.py --determinism`（`repeated_pair_snapshot_mismatches == 0`）；
  - 单核对比 Step 2C-1 测 `st1_repeated10x20` 吞吐提升。

---

### Step 2C-3：零战斗期堆分配 + 拆出 `DesRuntime` 冷回放字段（目标：缩小 L1/L2 工作集 + 为后续多线程去锁铺路）

- **现状与可删除工作**：
  1. `RuntimeImpl<false>`（`DesRuntime`）单实例内联高达 ~160 KB，其中 `startup_storage`（`ReplayConfig` + `flicker_views[256]` + `pending_views[4096]`）只在回放入口使用，普通训练从未写入却一直占据热缓存邻近页。
  2. `BattleState::items`、`EventStore`、`GrowingList`、`DesRuntime` 部分小容器在冷启动及战斗中存在跨容量重分配与 UCRT 堆操作。
- **具体执行步骤**：
  1. 将 `startup_storage`（以及仅在 `replay::Request != nullptr` 时需要的视图缓冲区）从 `RuntimeImpl<false>` 热布局改为按需分配成员（或置于 `Workspace` 独立冷区，普通 `mode=1` 不构造/不碰触）。
  2. 测量 `sizeof(DesRuntime)` 前后变化，并把 `RuleTimers`、`dirty_entities_`、`pending_entities_` 等高频向量在 `Workspace` 初建时做一次 `reserve`，确保普通战斗期间零 `malloc/free`。
  3. 对 `492` 个 `ScalarStorage` 与 `DesRuntime::reset()` 做“活跃规则种类（`active_kinds`）稀疏复位”评估：若当前 `reset()` 清零了未出场的大量规则槽位，改为只复位本局出现过的 `item_id` 对应槽位。
- **新增成本与风险**：冷区指针空检查极低；需注意 `DesRuntime::reset()` 和 `DesOpeningSnapshot` 对冷区字段的访问路径一致性（普通 B1 不应解引用空回放指针）。
- **最小验证门禁**：
  - `verify_phase2a.py --zero-rng`、`--gate1`（包含 `mode=0` Strict A 与 `mode=1` B1）、`--gate2`；
  - 单核对比 Step 2C-2，核对 `distinct200` 与 `repeated10x20` 的 Cycles 与 L1/Cache 收益。

---

### Step 2C-4：`frame::start` / `frame::activate` 快照边界延伸与 `EventBus` 位掩码快剪（目标热点：`16.9% + 11.3%`）

- **现状与可删除工作**：
  1. **开战准备期快照（16.9% 热点）**：采样显示 `frame::start`（9.8%）+ `frame::activate`（7.1%）在有开局快照下仍占 **16.9%**。只要先确认某场开局满足“确定性开局条件”（`options.has_rng_state == 0`、`!request`、无开战前抽随机数的特殊机制），`DesOpeningSnapshot` 可以探索直接把快照延伸到 `frame::start + activate` 之后（仅重新注入开局后续 `rng`），或对 151 帧准备期无事件空帧做解析加速。
  2. **`EventBus::dispatch_callback`（11.3% 热点）**：在 `EventBus` 维护按 `signal_id` 索引的紧凑位掩码（`uint64_t` 数组），`emit` 时无订阅者直接 1 条位测试跳过，避免函数调用和空列表分支。
  3. **`buffs::Runtime::gain`（3.7% 叶子）**：为最常见的“无临时超时 + 无特殊拦截”静态 Buff 抽离扁平内联快路。
- **未知项（实施前先小探针核验）**：`frame::start` + `frame::activate` 期间有多少物品会消费 `rng.core`/`rng.math` 或读取 `custom_health_multiplier`；若大量物品在 `onBattleStart` 抽 RNG，则快照不能跨过 `activate`，只能针对 151 帧 `frame::start` 空步做剪枝。
- **最小验证门禁**：
  - 与冷建逐局 400B 逐字节 0 失配（`--determinism` + `--gate1` + `--gate2`）；
  - 每次只合入一个子项并测单核 Tier 2，无净收益即止损。

---

## 三、Phase 3：多线程架构重构（在 Phase 2C 全部收口后执行）

> **前提条件**：Phase 2C 全部单核优化已完成并冻结，单核 `distinct200` 与 `repeated10x20` 基线已重新测准。

---

### Step 3-1：常驻线程池替换每批 `CreateThread / join`

- **现状与可删除工作**：`v0.7.2` 每次 `batch()` 现建现毁最多 `min(n_threads, count, 64) - 1` 个 OS 线程，在 `repeated10x20`（单批 ~40ms）下造成显著唤醒延迟与 3.68× CPU 暴涨。
- **具体执行步骤**：
  1. 在 `kernel_api.cpp` 引入轻量级常驻线程池（固定 `N` 个 worker，通过条件变量等待新批次，线程内独占一个预热好的 `Workspace` 与局部快照槽，彻底消除跨批线程启停与反复初始化）。
  2. **Windows DLL 卸载安全契约（关键防死锁）**：禁止在 `DllMain` / 全局 `static` 析构函数里直接 `join` 常驻线程（会触发 Windows Loader Lock / `ExitProcess` 死锁）；改为提供显式生命周期接口 `gd_sim_shutdown_pool()`，并在 Python `atexit` 钩子或带闲置超时的按需 worker 回收中安全退出。
  3. 并发度默认上限：暴露物理核友好默认策略（例如在 4 物理核 CPU 上默认上限收敛到物理核数或由 `n_threads` 精确控制，避免 8 线程超线程反超损耗）。
- **最小验证门禁**：反复调用 `batch()` 1,000 次无崩溃/无句柄泄漏；进程退出（包括未显式调用 shutdown 的 `ctypes` 正常退出）0 死锁、0 `0xC0000374`；`n_threads = 1, 2, 4, 8` 400B 逐字节一致。

---

### Step 3-2：批内按 `(player, opponent)` 亲和分组派发 + 多槽 LRU 快照

- **现状与可删除工作**：当前动态 `next_idx.fetch_add(1)` 会让相同阵容组被多个线程重复冷建，且交错阵容 `[A, B, A, B]` 会使 1-slot 快照 100% 失配。
- **具体执行步骤**：
  1. 在 `batch()` 入口（仅当 `count > 1 && use_snap`）对下标 `0..count-1` 按 `(PackedSide 内容哈希 / 指针)` 做一次轻量桶分组（`O(count)`，不移动用户输入数组，只生成有序任务切片）。
  2. 每个常驻 worker 每次领取一整组同阵容切片执行，使每组唯一阵容在整批内只做 **1 次**冷装配，随后连续命中 `DesOpeningSnapshot`；若分组数少于线程数（例如只有 1–2 套阵容跑 200 个种子），则把同组切分给各 worker 后仍可保证每 worker 最多冷建 1 次。
  3. 将单 worker 的批内快照从 1 槽扩展为 2–4 槽小型数组（按指针/`memcmp` 查找），兼容小规模交替阵容。
  4. 放宽 `batch()` 的 `count <= 1024` 硬上限（例如支持到 `65536` 或取消硬上限改为按页分块写结果）。
- **最小验证门禁**：
  - 交错阵容 `[A, B, A, B, ...]` 与分组阵容 `repeated10x20` 下与单线程冷建 400B 逐字节 0 失配；
  - 12 对独立进程 ABBA Tier 2 测试 `n_threads = 4` 与 `n_threads = 8` 相对 `Phase 2C` 单核基线，核对扩展效率与总 CPU 开销比（目标显著压低 3.68× CPU 浪费）。

---

### Step 3-3（按需扩展）：固定己方 `side 0` 前缀局部快照

- **适用前提**：仅当上层后续训练确定存在大量“固定己方 `side 0` 评估不同对手 `side 1`”或“微调少量物品”时实施。
- **实施方法**：基于 `EntityId` 前缀不变性（`side 0` 固定占用 `EntityId 0` 与连续物品前缀），只恢复 `side 0` 快照前缀后仅装配 `side 1`，无需整场冷装配。
- **门禁**：与整场冷建 400B 逐字节 0 失配 + 真实混合对手负载 Tier 2 净提速。

---

## 四、总执行路线图（Checklist）

1. **Step 2C-1**：`Scheduler::refresh` 去重 `controls()`、跳过空刷、细分子组 `global_dirty_mask` → 单核门禁 & 测速
2. **Step 2C-2**：干掉 `DesOpeningSnapshot` 的 `std::function` + 批内 `validate_c_api` 去重 → 单核门禁 & 测速
3. **Step 2C-3**：`DesRuntime` 拆出冷回放区 + 战斗期零 `malloc` + 评估稀疏 `reset()` → 单核门禁 & 测速
4. **Step 2C-4**：`EventBus` 信号位掩码快剪 + 151 帧准备期/`activate` 快照边界探针 → 单核门禁 & 测速
5. **Phase 2C 收口**：PGO 重训 + 单核全量 Gate 1/2/3 验证
6. **Step 3-1**：常驻线程池（含 Windows DLL 安全退出契约）→ 多线程稳定性与吞吐测速
7. **Step 3-2**：批内按阵容哈希亲和分组派发 + 多槽快照 + 放宽 `count` 上限 → 多线程 Tier 2 验收与总 CPU 开销复核
8. **Phase 3 收口**：最终 PGO+LTO 构建、全量验收与版本发布
