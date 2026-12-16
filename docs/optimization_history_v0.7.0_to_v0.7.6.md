# 原生 C++ 模拟器优化全记录（v0.7.0 ～ v0.7.6）

本文整理自 `v0.7.0` 至 `v0.7.6` 历次正式版本的发布说明与验证收据，按版本顺序详细列出每一步优化解决的瓶颈、具体实现机制、语义边界与实测吞吐变化。

---

## 一、版本演进总览

| 版本 | 核心主题 | 关键技术 | 典型吞吐变化（实测中位值） | 发布 DLL SHA-256（前 12 位） |
|---|---|---|---|---|
| **v0.7.0** | 全 519 物品静态内核 | 类型化规则 + 静态状态内核 + PGO/LTO，取代旧动态管线 | 相比 v0.6.3 墙钟 **2.88×**（CPU **2.85×**） | `9aa945f02870` |
| **v0.7.1** | Phase 2A：事件驱动 DES | `FrameGrid60Hz DES`（跳过空帧）+ 无日志训练默认入口 | 相比 v0.7.0 单核 **1.181×**，单核 **810.2 场/秒** | `0666ca71a53c` |
| **v0.7.2** | Phase 2B：批内并发与开局快照 | `n_threads` 原生多线程 + 批内 `DesOpeningSnapshot` | 8 线程不同阵容 **1,570.2 场/秒**；8 线程重复阵容 **4,653.7 场/秒**（3.099×） | `1488935ee629` |
| **v0.7.3** | Phase 2C：单核深度瘦身与去虚化 | 精密脏掩码、快照扁平化、236KB 冷区剥离、`EventPages` 页池、去虚化 | 单核不同 **891.2 场/秒**（1.315×）；单核重复 **3,806.9 场/秒**；8 线程重复 **6,008.2 场/秒** | `8e38322f5793` |
| **v0.7.4** | Batch A + Batch B：冷装配与 RNG 剪枝 | `16×16 fast_grid`、128 位 `EventBus` 掩码、492 规则去虚化、B1 跳过 0% 空抽 | 单核不同 **1,596.4 场/秒**；单核重复 **6,590.7 场/秒**；8 线程重复 **9,658.8 场/秒** | `8b2dfc0cf52e` |
| **v0.7.5** | 单核热路径收尾 | 319-case 函数指针表、活跃冷却子集、单物品刷新快路、`ItemState` 680B 瘦身 | 单核不同 **1,983.2 场/秒**；单核重复 **8,504.2 场/秒**；8 线程重复 **11,919.8 场/秒** | `5fc0a25cdaba` |
| **v0.7.6** | MT-1 + MT-2：持久化线程池与跨批 LRU | 进程级持久化线程池 + 16 槽位内容哈希跨批 LRU 快照缓存 + 65536 上限 | 8 线程重复 **24,209.0 场/秒**（2.065×）；跨批小批次交替 **2.957×** | `48ebedbe7bc4` |

> 注：以上吞吐均来自各版本发布时在固定 200 场真实对局语料上完成的 12 对独立进程 ABBA（或专项对照）测试；从 `v0.7.1` 到 `v0.7.6`，8 线程重复阵容吞吐从约 2,162 场/秒（8 进程）提升至 **24,209 场/秒**（单进程 8 线程），单核不同阵容从 **810 场/秒** 提升至 **1,983 场/秒**。

---

## 二、分版本优化详解

### 1. v0.7.0：全 519 物品静态 C++ 内核

- **解决的问题**：旧版（v0.6.x）基于 Python/Cython 与动态运行时查找，对象分配、字符串/字典索引及跨语言调用开销大。
- **核心改动**：
  1. 将全部 **519 种物品** 的规则体在编译期静态闭合（191 个 C++ 构建输入逐文件冻结），将动态查找表替换为静态类型化状态内核。
  2. 采用 3-TU PGO（Profile-Guided Optimization）+ LTO（Link-Time Optimization）编译发布 DLL，成为 `NativeSimulator`、GUI 与训练后端的唯一运行时。
- **验证边界与性能**：
  - 完成 **2,604/2,604** 场严格逐事件验证（914 基线 + 1,690 扩展），逐项核对完整事件、物品/宝石归因、400B 结果、六阶段 RNG/FP 快照与自然终局。
  - 相对 v0.6.3，固定 200 场 A/B 实测 CPU 中位加速 **2.85×**（耗时降低 64.91%），墙钟中位加速 **2.88×**。

---

### 2. v0.7.1：Phase 2A —— 事件驱动 DES 与无日志默认训练入口

- **解决的问题**：Strict A（`mode=0`）忠实模拟游戏 60Hz 逐帧步进，大量没有任何事件发生的“空帧”仍在循环推进、检查状态；同时训练场景不需要生成和保留完整战斗事件日志与视觉表现数据。
- **核心改动**：
  1. **Route B1：`FrameGrid60Hz DES` 离散事件调度**：不再每 `1/60s` 空跑一帧，而是直接计算下一件待触发事件（物品冷却、Buff 跳数、疲劳、角色每秒 tick 等）的目标时间戳，一次性跨帧推进耐力、冷却与连续时间状态。
  2. **无日志默认训练入口**：`gd_sim_run_one_training` 与 `gd_sim_run_batch_training` 默认启用 `mode=1`（B1 DES + `emit_events=0`），编译期剥离视觉表现存储与冷统计指标；同时保留 `mode=0`（Strict A）与 `emit_events=1` 调试能力。
- **验证边界与性能**：
  - Strict A 模式 `strict_vs_v070_mismatch = 0/200`；Zero-RNG 确定性夹具 0 失配。
  - 5,000 场 Gate 2 统计等价性测试通过（`win_diff_mean = -0.0074`，最大 KS 距离 `max_dkw = 0.0108 <= 0.05`）。
  - 相对 v0.7.0：单核 CPU 中位加速 **1.203×**（墙钟 **1.181×**），单核吞吐 **810.20 场/秒**。

---

### 3. v0.7.2：Phase 2B —— 原生批内多线程并发与开局快照复用

- **解决的问题**：`batch()` 接口此前串行执行，训练/蒙特卡洛评估无法利用多核；且同阵容对多随机种子跑批时，每局都要重复做开局网格碰撞检测、相邻格扫描（星位/菱位）与物品规则注册。
- **核心改动**：
  1. **原生批内多线程并发**：正式启用 `gd_sim_run_batch` / `gd_sim_run_batch_training` 的 `n_threads` 参数。在无日志和调试观察开启时，通过 `WorkspaceBorrow` 池与原子动态任务窃取在 C++ 内并发执行，同时维持异常安全与最小失败索引契约。
  2. **批内确定性开局快照复用（`DesOpeningSnapshot`）**：在单次 `batch()` 内对重复出现的同一 `(player, opponent)` 对局（同指针或同字节内容），直接原位还原“开局装配完成后”的整套状态，并只重放 `BalancedRng` 种子初始化，彻底跳过网格碰撞与邻接扫描；若涉及 `MagicRing` 等随种子改变开局装配的物品则自动回退冷装配。
- **验证边界与性能**：
  - `des_snapshot_tests` 748 项校验通过；`n_threads = 2, 4, 8 vs 1` 及重复阵容快照复用均 **0 失配**。
  - 相对 v0.7.1：
    - 8 线程 200 组不同阵容：墙钟 **1.826×**，吞吐 **1,570.24 场/秒**；
    - 单线程 10 阵容 × 20 种子（快照复用）：墙钟 **1.784×**，吞吐 **2,672.42 场/秒**；
    - 8 线程 10 阵容 × 20 种子（多线程 + 快照）：墙钟 **3.099×**，吞吐 **4,653.65 场/秒**。

---

### 4. v0.7.3：Phase 2C —— 单核深度优化（调度、内存布局与热路径去虚化）

- **解决的问题**：性能采样发现单核仍被四类隐藏开销拖慢——调度器每事件都要全量重建/扫脏、开局快照存在闭包与双重清零、`DesRuntime` 结构过大导致缓存未命中且战斗期频繁堆分配、以及大量虚函数调用与空事件构造。
- **核心改动**：
  1. **Step 2C-1（调度器 `refresh` 去重与精密脏掩码）**：
     - 缓存 `budget_id_` 与 `timeout_id_` 状态，避免控制源在堆中无意义调整；无脏标记时直接跳过 `refresh()`。
     - 将 `des_dispatch` 末尾全局标脏细化为 `global_dirty_mask_` 子组，并把 `des_dirty_side` 拆分为耐力（仅角色 + 武器）与速度（仅激活冷却物品），减少无关物品重算。
  2. **Step 2C-2（快照扁平还原与校验去重）**：
     - 取消 `DesOpeningSnapshot` 中 `std::function<void()>` 写回闭包与 `ItemState` 双重清零（`prepare_for_overwrite`）。
     - 命中同 `(player, opponent)` 快照时仅校验每场变化的 `BattleOptions` 域界，跳过重复 `validate_c_api` 与 `select_rule_backend`。
  3. **Step 2C-3（`DesRuntime` 冷区剥离与零堆分配页池）**：
     - 将仅回放使用的 `ReplayConfig`、`flicker_views` 与 `pending_views` 移入按需分配的 `ColdReplayBuffers`，热区布局缩减约 **236 KB**，并消除每局 **117 KB** 的栈构造开销。
     - 跨局持久化复用 `des::Scheduler` 与 `entities_` 容量，用 256 项固定页池 `EventPages` 替代 `std::deque<Event>`。
  4. **Step 2C-4（空事件剪枝与热点去虚化）**：
     - DES 下跳过无动作的空 `Clash`（`1.0s`）并折叠 `Activate` 准备步长；编译期将 `visual_rng_enabled()` 折叠为 `false`。
     - 全部 519/519 物品的 `dispatch_getCooldown` 与 508/519 非自定义 `trigger` 直接内联去虚化；无监听信号提前跳过 `EventArgs` 构造；拆分 `buffs::Runtime::gain` 永久正面 Buff 内联快路；`rule_base_item_added` 先判非空 `cached_points` 再调用虚表。
- **验证边界与性能**：
  - 2,604/2,604 语料 vs v0.7.2 在 Strict-A 与 B1 下全部 **0 失配**；4 项 C++ 单元测试与 Gate 2 全通过。
  - 相对 v0.7.2：单核不同阵容 **1.315×**（**891.15 场/秒**）；单核重复阵容 **1.389×**（**3,806.85 场/秒**）；8 线程不同 **1.339×**（**2,656.35 场/秒**）；8 线程重复 **1.232×**（**6,008.17 场/秒**）。

---

### 5. v0.7.4：Batch A + Batch B —— 冷装配空间索引、稀疏快照与 B1 空抽跳过

- **解决的问题**：200 组互异阵容（冷装配路径）中背包扫格仍是 $O(N^2)$ 级别；快照每次复制 78 KB 稀疏表；大量 492 个默认空规则仍在走虚表；以及 B1 模式下大量角色只有 `0%` 双击/反弹率却仍在每击抽一次 RNG。
- **核心改动**：
  1. **Batch A（O(1) 装配、稀疏快照、位图事件总线与批量去虚化）**：
     - 在 `SideState` 新增 `16×16 fast_grid` 空间索引，将 `rule_bag_contains`（`!inside_cached`）改为直接 `cell_intersection`，大幅减少冷装配扫格与临时 `ItemArray` 分配。
     - `DesOpeningSnapshot` 改为仅捕获/还原非空标量池，并修复 `count == 1` 误建快照；`EventBus` 新增 128 位双字信号掩码并用 `active_entries_` 增量还原（避免拷贝 78 KB 稀疏表）。
     - 批量去虚化 492/492 透传表（`opponent`、`isWeapon`、`canActivate`、`canBeEmpowered`、`postCombatStart`）及非宝石/非 `MagicRing` 快路；去掉 `rule_base_trigger` 中残留的 `volatile trace_speed` 与阻塞 `gain_cold` 内联的 `[[gnu::noinline]]`；合并 `item_damage_bounds` 并消除 `Result` 双重清零；仅在 `gd_sim_*_training` 关闭 `logged.push_back`；PGO 补齐 `repeated10x20` 训练负载并启用 `-fno-math-errno -fno-trapping-math`。
  2. **Batch B（DES 调度器瘦身 + B1 跳过 0% 空抽 RNG）**：
     - `Scheduler::identify` 为 `ItemCooldown` 增加 `cooldown_id` $O(1)$ 直取槽位；`quantize` 改用乘法快取并新增同 tick `Inclusive` 快路径。
     - 删除无用的武器 `ResourceBoundary` 收集与全侧武器耐力标脏；`Callback`/`Deferred`/`Fatigue` 精细标脏；`CharacterSecondTick` 在无 `Regen`/`Poison` 时惰性按需激活。
     - 通过 `if constexpr (!Host::strict_a)` 仅在 B1 训练路径跳过 `0%` 的 `double_attack_effect_chance` 与 `reflect_chance_percent` 空抽 RNG，**StrictA 保持 100% 原始 RNG 序列不变**。
- **验证边界与性能**：
  - Strict-A 回放/批量与 v0.7.3 **0 失配**，B1 8 线程 vs 单线程 **0 失配**；B1 与 v0.7.3 的统计分布已通过 5,000 场 Gate 2（`win_diff_mean = -0.0102`，`max_dkw = 0.0122`）。
  - 相对 v0.7.3：单核不同 **1.389×**（**1,596.4 场/秒**）；单核重复 **1.465×**（**6,590.7 场/秒**）；8 线程不同 **1.364×**（**3,849.3 场/秒**）；8 线程重复 **1.499×**（**9,658.8 场/秒**）。

---

### 6. v0.7.5：单核热路径收尾（指针表、活跃冷却列表与 `ItemState` 瘦身）

- **解决的问题**：剖析热点显示 `dispatch_callback` 的 319 分支 `switch` 存在跳转表与 I-Cache 开销；`des_advance` 每次推进都会遍历没有冷却的背包/宝石；最常见的单物品冷却触发还要走通用调度重算；且 `ItemState` 末尾 680B 的统计字段拖慢了 B1 快照拷贝。
- **核心改动**：
  1. **`dispatch_callback` 静态函数指针表**：将 `rules.hpp` 中 319 个 `case` 的 `switch(method)` 替换为编译期静态函数指针表 `kTable[319]`，直接查表跳转。
  2. **活跃冷却列表与单物品冷却快路径**：
     - `des_advance` 改用由 `set_cooldown_active` 维护的 `des_cooldown_items` 活跃子集（自动跳过背包、宝石和无冷却被动装），并在推进前快照 `side_stunned[2]`。
     - `Scheduler::run` 对单物品冷却触发且无全局/他物脏标及附属计时器的常见场景走 `des_fast_cooldown_deadline` 直算快路，跳过通用 `generation_++`、`Collector` 与 `remove_stale`。
  3. **B1 事件裁剪、`rule_has_cooldown` 去虚化与 `ItemState` 680B 瘦身**：
     - `activate` / `rule_activate` 与 `emit_stack_changed` 在 B1 无记录无监听下跳过 64B `EventPages` 写入与 `on_log` 回读。
     - `rule_has_cooldown` 对非镶嵌普通物品内联 `rule_base_has_cooldown`（仅 3 符文与 `MagicRing` 回退查表）。
     - 将 `item_metrics[80]` 与 `buff_label_timestamps[5]`（共 680B）移至 `ItemState` 末尾，在 B1 快照拷贝 `record_per_item == 0` 时直接跳过该 680B。
- **验证边界与性能**：
  - 2,604/2,604 语料 vs v0.7.4 在 Strict-A 与 B1 下全部 **0 失配**。
  - 相对 v0.7.4：单核不同 **1.080×** CPU / **1.062×** 墙钟（**1,983.2 场/秒**）；单核重复 **1.167×** CPU / **1.103×** 墙钟（**8,504.2 场/秒**）；8 线程不同 **1.089×**（**5,273.0 场/秒**）；8 线程重复 **1.036×**（**11,919.8 场/秒**）。

---

### 7. v0.7.6：MT-1 + MT-2 —— 持久化线程池与跨批 16 槽位 LRU 快照缓存

- **解决的问题**：此前每次调用 `batch()` 都要新建/销毁工作线程和独立 `Workspace`（及 `DesRuntime`）、频繁分配调度缓冲区，且 `DesOpeningSnapshot` 仅限单次 `batch()` 内单槽位生效——一旦在强化学习/搜索中采用 `[A,B,A,B]` 交替或小批次高频调用 `batch()`，快照就会反复失效重建；此外训练接口单批被限制在 `1024` 场。
- **核心改动**：
  1. **MT-1 持久化线程池与亲和调度**：
     - 引入进程级 `PersistentPool` 与持久化每工作线程 `Workspace`（2,000 次 `_mm_pause` 自旋 + `condition_variable` 唤醒），彻底消除跨 `batch()` 的线程和工作区重建开销，并复用调度排序/分块缓冲区。
     - 按 `(player, opponent)` 哈希分组并结合 `w_cur_` / `w_end_` 分块任务窃取，兼顾各核缓存亲和与负载均衡。
  2. **MT-2 `Workspace` 级 16 槽位深层内容 LRU 快照缓存（`DesSnapshotCache`）**：
     - 为每个 `Workspace` 配备 16 槽位 LRU 快照缓存，新增 `DesOpeningSnapshot::restore_cached`（同时保留原 `DesOpeningSnapshot::matches` 语义）。
     - 使用 `PackedSideContentKey` 对 `PackedSide` 标量以及 `items`、`cells_xy`、`affected_groups`、`activation_order` 全部底层数组内容进行哈希与逐字节比对（而非比较指针），确保即使 Python 复用堆地址也不会误命中，同时让单/多线程 `batch()` 均可在批内交替与跨 `batch()` 调用间复用快照。
  3. **小批次自适应并发与 65536 训练上限**：
     - 升级 `hash_packed_pair` 为深层内容哈希 `hash_packed_side_content`；通过 `GetLogicalProcessorInformationEx` 检测物理核并限制小批次（`count <= 16`）并发度（`max(1, count / 4)`）。
     - 将 `gd_sim_run_batch_training` 的单批上限从 `1024` 提升至 `65536`（`stage0_run_batch` 与 `gd_sim_run_batch` 保持 `1024`）。
- **验证边界与性能**：
  - 2,604/2,604 语料 vs v0.7.5 在 Strict-A 与 B1 下全部 **0 失配**；同地址原地篡改测试与 `gd_sim_run_batch_training(2000)` 均 **0 失配**。
  - 相对 v0.7.5：
    - 8 线程重复阵容（`mt8_repeated10x20`）：墙钟中位加速 **2.065×**，吞吐中位 **24,209.0 场/秒**（最高 **25,352.1 场/秒**）；
    - 8 线程不同阵容（`mt8_distinct200`）：墙钟中位加速 **1.110×**，吞吐中位 **5,426.5 场/秒**；
    - 跨 `batch` 小批次交替 `[A,B,C,D,A,B,C,D]`（`n=8` × 200 轮）：1 线程加速 **2.356×**、8 线程加速 **2.957×**。

---

## 三、核心演进脉络小结

1. **执行模型**：从 Python/Cython 动态管线 → 静态 C++ 519 物品内核（`v0.7.0`）→ 60Hz 事件驱动 DES 跳过空帧（`v0.7.1`）→ 活跃冷却子集 + 单物品刷新快路（`v0.7.5`）。
2. **开局复用**：从每局全量网格碰撞+装配 → 批内单槽位 `DesOpeningSnapshot`（`v0.7.2`）→ 扁平化免验证还原（`v0.7.3`）→ 稀疏池+增量总线+`fast_grid`（`v0.7.4`）→ `Workspace` 级 16 槽位内容哈希跨批 LRU 缓存（`v0.7.6`）。
3. **分发与多态开销**：逐阶段将高频规则虚函数（`dispatch_getCooldown`、`trigger`、492 个空透传接口、`hasCooldown`）与 `dispatch_callback` 319-case `switch` 全部静态去虚化或转为编译期函数指针表（`v0.7.3` ～ `v0.7.5`）。
4. **内存布局与分配**：剥离 236 KB 冷回放区、`EventPages` 固定页池取代 `deque`、128 位事件掩码、裁剪 `ItemState` 680B 统计区及关闭 B1 无效日志记录，消除战斗期堆分配与大块拷贝（`v0.7.3` ～ `v0.7.5`）。
5. **多核扩展性**：从单批临时 `WorkspaceBorrow` 并发（`v0.7.2`）演进为进程级持久化线程池、内容哈希分组与小批次自适应并发（`v0.7.6`），在反复评估/搜索负载下把 8 线程吞吐推高至 **2.4 万+ 场/秒**。
