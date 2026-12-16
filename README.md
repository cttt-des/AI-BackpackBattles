# Backpack Battles AI（背包乱斗 AI）

面向 Windows 的《背包乱斗》工具集：读取游戏状态、导出真实战报、记录对局、运行战斗模拟，以及研究摆盘搜索与训练。当前原生模拟器发布版本为 **v0.7.8**，战斗内核面向游戏 **1.1.10**。

## 原版解包源码在哪里

从 2026-11-24 起，**当前安装版 1.1.10 的解包源码统一放在根目录 `decompiled_full/`**。旧版本保留独立快照，生成器按版本读取，避免换目录时连带改变旧内核的输入。

| 路径 | 版本与用途 |
|---|---|
| `decompiled_full/` | 当前安装版 **1.1.10** 的解包工程；查阅新版源码和资源的入口 |
| `decompiled_legacy/1.1.7/` | 原根目录解包树的完整保留副本；旧 GDScript/Python 生成与审计工具固定读取这里 |
| `oracle/` | **1.1.9** 插桩工程；旧录制、资源提取与对照使用 |
| `output/_v1110/decompiled/` | 本机兼容目录链接，指向 `decompiled_full/`；沿用旧路径的 1.1.10 工具仍可运行 |
| `output/_v1110/oracle_project/` | 本机恢复的 1.1.10 录制工程，包含插桩；与解包快照分别维护 |
| `output/_v1110/sim_native/native_sim_cpp/` | 本机历史实验树，不进入 Git；当前静态源码见 `native_sim_cpp/static_v1/`，历史动态源码见 `native_sim_cpp/versions/1.1.10/` |

**来源边界：**1.1.10 快照来自本机已安装、带用户插件的游戏，Steam build 为 `26640819`。来源清单记录 `steam_depot_match=false`，因此不能将它称作经过 Steam depot 哈希认证的无插件原包。原 EXE/PCK 哈希、脚本解密数量和插件说明见 [1.1.10 来源清单](docs/decompiled_source_manifest_1.1.10.json)。这里的“当前”指本项目已核实的本地版本。

这次迁移完整移动本地解包树，保留二进制资源；Git 只收录脚本、场景、文本资源、配置与 CSV；旧 Oracle 同样排除二进制资源和 Godot 导入缓存。克隆仓库后可以查阅源码，但运行完整 Godot 工程、重新录制和重建贴图仍需本地资源。

### 迁移校验与旧路径兼容

[迁移清单](docs/decompiled_sources_20261124.json) 保存迁移前两棵树的文件数、总字节数和集合 SHA-256。集合哈希包含排序后的相对路径、文件大小及逐文件 SHA-256；源码快照按原始字节保存，避免 Git 换行转换影响校验。

```powershell
# 克隆后的文本快照校验
python -X utf8 tools/verify_decompiled_sources.py

# 本机完整树校验（还需全部本地游戏资源）
python -X utf8 tools/verify_decompiled_sources.py --full
```

目录链接只存在于本机，不进入 Git。如果新工作区需要运行仍使用旧路径的 1.1.10 历史工具，在仓库根目录执行：

```powershell
# 仅在该路径尚不存在时创建；已有目录需先核对内容
New-Item -ItemType Junction -Path output/_v1110/decompiled -Target (Resolve-Path decompiled_full).Path
```

旧版生成器已显式固定到 `decompiled_legacy/1.1.7/`；不要将旧源码目录再指向新版，也不要仅通过更换输入目录重建旧运行时。新版行为升级需要配套迁移逻辑、数据、绑定和录制基准。历史文档中的 `decompiled_full/` 按当时版本理解，旧管线的版本关系见 [版本对齐说明](docs/version_alignment.md)。

## 项目能力与当前进度

| 模块 | 入口 | 状态与适用范围 |
|---|---|---|
| 原生战斗模拟 | `backpack_native/`、`native_simulator.py` | v0.7.8，游戏 1.1.10。支持 Strict A 回放、B1 多线程批处理与跨批快照复用 |
| 自动游玩 | `launcher.py`、`core/`、`gui/` | 游戏状态读取、启发式操作与桌面面板；升级游戏后需复核内存布局 |
| 真实战报导出 | `combatlog_exporter.py` | 从运行中游戏读取事件和阵容，输出游戏格式战报与 JSON |
| 对局操作记录 | `core/recorder.py`、`core/store.py`、`tools/corpus_*.py` | 记录并折叠买卖、刷新、锁定、合成与开战状态 |
| 历史采集 | `gripper/`、`core/build_history.py` | 解码历史与排行榜缓存，建立对手池；真实存档与数据库留在本地 |
| 摆盘搜索与训练 | `trainer/` | 合法性检查、随机种子共用评估、搜索、学习预筛和分层实验，仍在研究阶段 |
| 旧模拟器 | `simulator/`、`gd_core*`、`native_sim_cpp/` | 保留旧 Python/GDScript/Cython 管线；与新版原生运行时各有版本和输入 |

静态内核覆盖 **519 种物品**。v0.7.8 的 PGO+LTO DLL 通过 **2,604/2,604** 场 Strict A 原始录制逐事件验证（914 基线、1,690 扩展），共 3,076,132 条事件。对照 v0.7.6 的 Strict A 回放和批量模式，400 字节结果、事件和导出随机流均一致。

`run_mc`、原生 GUI 的蒙特卡洛模拟和训练评估使用 B1。批量接口支持多线程，小批次可能使用较少线程。下列结论限于已核对的输入、种子和选项。

[v0.7.8 验收证据](docs/validation/native_phase3_v078_release.json) · [逐事件总账](docs/validation/native_1_1_10_full_gate.json) · [优化经验](docs/C++模拟器优化经验总结.md)

历史“1690 场三方对齐”指旧管线的 914 基线加 776 扩样；新版的 2604 场是 914 基线加 1690 扩展。

## v0.7.8 批量模拟与开局快照

B1 训练批量路径使用网格推进和两行任务块。换种子时，需要重新装配的开局会保留原快照，连续再次请求替换种子才捕获新快照。公开批量接口对 2,604 场的 1、3、8 线程结果与 v0.7.7 一致。另提供仓库内可选的 [PreparedBatch](native_sim_cpp/prepared_batch.py)，方便固定阵容重复换种。

[发布说明与本机吞吐](docs/release_v0.7.8.md) · [性能数据](docs/validation/native_v078_throughput.json) · [优化筛选记录](docs/r16_native_p0_p1.md)

## v0.7.7 修正 B1 事件顺序，增加 Phase 3 搜索复用选项

**升级后请隔离旧版 B1 缓存、训练标签和搜索轨迹。** 修复再生和中毒清零、同帧回调顺序与隐藏日志的随机流偏移后，2,604 场中有 1,727 场的结果字节相对旧版 B1 变化，其中 232 场胜负改变。新 B1 的 1、3、8 线程结果全部与 v0.7.6 去视觉逐帧参考（mode 2）一致。需要复现旧实验时，请固定使用对应旧版本。

- **确定性**　Gate 1 固定 200 场事件序列和胜负全部匹配。Gate 2 的 5,000 场中，B1 相对保留视觉随机过程的 Strict A 胜率低 1.54 个百分点，95% 区间为 [−2.746, −0.334] 个百分点，满足原定 ±3 个百分点门槛。单个阵容仍可能有更大差异。
- **P2 搜索**　[三项复用](#采集记录与训练)默认关闭。开启后，6 条轨迹共提交 20,800 场，原路径为 29,400 场，搜索决策和 B/C 验证结果完全一致。同一 DLL、固定一条轨迹的 12 对独立进程对比中，墙钟耗时中位数减少 **52.47%**（约 **2.10 倍**），CPU 时间减少 **36.50%**。该数据衡量整条搜索，不能外推为单场战斗或版本间的提速。
- **原生开局**　三个实验开关均默认关闭。S200 相同代码对照的第二时段 CPU 偏差为 1.93%，超过 1.5% 上限，停止该组性能对比。

[发布说明与复核范围](docs/release_v0.7.7.md) · [Gate 1 分歧定位](docs/validation/gate1_grid/README.md) · [标量优化规划](docs/C++模拟器v0.7.6后标量优化规划_2026-12-12.md)

## v0.7.6 多线程持久化线程池与 `Workspace` 16 槽位跨批 LRU 快照缓存（MT-1 + MT-2）

本版在 v0.7.5（`5fc0a25cdaba73a7f9a7e7c2b06d203f833ce79411e3d1f748851020eccc2886`）基础上完成 **MT-1** 与 **MT-2** 多线程及跨批复用优化，DLL SHA-256 为 `48ebedbe7bc4e29984a62bd8f7df10ed4858a9b1a641406240f1bd113b8b4a3b`（3-TU PGO+LTO 构建）：

- **MT-1 持久化线程池与任务窃取调度**：新增进程级 `PersistentPool` 与持久化工作 `Workspace`（2,000 次 `_mm_pause` 自旋 + 条件变量唤醒），结合 `(player, opponent)` 哈希分组与分块任务窃取消除每批线程重建与缓冲区重分配开销。
- **MT-2 `Workspace` 16 槽位深层内容 LRU 快照缓存**：新增 `DesOpeningSnapshot::restore_cached` 与 `DesSnapshotCache`（基于 `PackedSideContentKey` 深层内容哈希与逐字节校验，避免堆地址复用误命中），支持批内交替与跨 `batch()` 复用；增加小批次（`count <= 16`）并发自适应控制与 `GetLogicalProcessorInformationEx` 物理核上限，并将 `gd_sim_run_batch_training` 批量上限提升至 `65536`。
- **回归与一致性保障**：2,604/2,604 语料 vs v0.7.5 在 Strict-A 回放、Strict-A 批量、B1 批量（400B 与事件摘要）及 B1 8 线程 vs 单线程下 **0 失配**；同地址原地篡改测试与 `gd_sim_run_batch_training(2000)` 均 **0 失配**。
- **实测性能（对比 v0.7.5）**：
  - 8 线程 10 阵容 × 20 种子（`mt8_repeated10x20`）：墙钟中位加速 **2.065×**，吞吐中位 **24,209.0 场/秒**（最高 25,352.1 场/秒）；
  - 8 线程 200 组不同阵容（`mt8_distinct200`）：墙钟中位加速 **1.110×**，吞吐中位 **5,426.5 场/秒**；
  - 跨 `batch` 交替 `[A,B,C,D,A,B,C,D]`（`n=8` × 200 轮）：1 线程加速 **2.356×**、8 线程加速 **2.957×**。

详情见 [v0.7.6 发布说明](docs/release_v0.7.6.md)。

## v0.7.5 DES 活跃冷却剪枝、回调指针表化与 `ItemState` 快照瘦身

本版在 v0.7.4（`8b2dfc0cf52eeb4e47073c63065e61812028914a6ba93380716f8b70fe8ba9c0`）基础上完成单核热路径收尾优化，DLL SHA-256 为 `5fc0a25cdaba73a7f9a7e7c2b06d203f833ce79411e3d1f748851020eccc2886`（3-TU PGO+LTO 构建）：

- **关键优化**：`dispatch_callback` 319-case `switch` 改静态函数指针表；`des_advance` 改用 `des_cooldown_items` 活跃冷却列表；`Scheduler::run` 新增单物品 `ItemCooldown` 刷新快路径；`rule_has_cooldown` 去虚化；`activate` / `emit_stack_changed` 在 B1 无监听下跳过 64B `EventPages` 写入/回读；`ItemState` 680B 统计区移至末尾并在 B1 快照拷贝中跳过。
- **回归与一致性保障**：2,604/2,604 语料 vs v0.7.4 在 Strict-A 回放、Strict-A 批量、B1 批量（400B 与事件摘要）及 B1 8 线程 vs 单线程下 **0 失配**；Zero-RNG（0 失配）、8 项核心 C++ 单元测试与 5,000 场 Gate 2（`win_diff_mean = -0.0102`、`max_dkw = 0.0122`）全通过。
- **Gate Tier 2 实测吞吐（12 对独立进程 ABBA，对比 v0.7.4）**：
  - 单核 200 组不同阵容（`n_threads=1`）：CPU 中位加速 **1.080×**（墙钟 **1.062×**），吞吐中位 **1,983.2 场/秒**（最高 2,027.6 场/秒）；
  - 单核 10 阵容 × 20 种子（`n_threads=1`）：CPU 中位加速 **1.167×**（墙钟 **1.103×**、Cycles **1.100×**），吞吐中位 **8,504.2 场/秒**（最高 8,942.0 场/秒）；
  - 8 线程 200 组不同阵容（`n_threads=8`）：墙钟中位加速 **1.089×**，吞吐中位 **5,273.0 场/秒**（最高 5,474.5 场/秒）；
  - 8 线程 10 阵容 × 20 种子（`n_threads=8`）：墙钟中位加速 **1.036×**（CPU ratio **1.320×**），吞吐中位 **11,919.8 场/秒**（最高 12,260.6 场/秒）。

详情见 [v0.7.5 发布说明](docs/release_v0.7.5.md) 与 [v0.7.5 验证收据](docs/validation/phase2c_v075/)。

## v0.7.4 Batch A + Batch B 单核与调度器深度优化（StrictA 零偏移）

本版在 v0.7.3（`8e38322f579365667ac2bc245b5dccec5286ab32bf5fcac4f5d3b0ab741120de`）基础上合入 **Batch A** 与 **Batch B** 全部优化，DLL SHA-256 为 `8b2dfc0cf52eeb4e47073c63065e61812028914a6ba93380716f8b70fe8ba9c0`（3-TU PGO+LTO 构建）：

- **Batch A（冷装配 / 快照 / 事件总线 / 规则去虚化）**：`SideState` 新增 16×16 `fast_grid` 空间索引与 `rule_bag_contains` 直接求交；`DesOpeningSnapshot` 稀疏池还原及 `count > 1` 守卫；`EventBus` 128 位掩码与增量快照还原；批量去虚化 492/492 透传表并解除 `gain_cold` 内联阻塞；B1 移除 `volatile trace_speed`、死指标写入与 `logged.push_back`；合并 `item_damage_bounds` 并补齐 `repeated10x20` PGO 剖面。
- **Batch B（DES 调度器瘦身 + B1 跳过 0% 空抽 RNG）**：`Scheduler::identify` `cooldown_id` $O(1)$ 槽位化、`quantize` 乘法快取；移除无用武器 `ResourceBoundary`；`Callback`/`Deferred`/`Fatigue` 精细脏标与 `CharacterSecondTick` 惰性激活；仅在 B1（`!strict_a`）跳过 `0%` `double_attack_effect_chance` 与 `reflect_chance_percent` 空抽。
- **回归与一致性保障**：2,604/2,604 语料 vs v0.7.3 在 Strict-A 回放、Strict-A 批量及 B1 8 线程 vs 单线程下 **0 失配**；Zero-RNG（0 失配）、8 项核心 C++ 单元测试与 5,000 场 Gate 2（`win_diff_mean = -0.0102`、`max_dkw = 0.0122`）全通过。
- **Gate Tier 2 实测吞吐（12 对独立进程 ABBA，对比 v0.7.3）**：
  - 单核 200 组不同阵容（`n_threads=1`）：墙钟中位加速 **1.389×**（CPU **1.388×**），吞吐中位 **1,596.4 场/秒**（最高 1,683.3 场/秒）；
  - 单核 10 阵容 × 20 种子（`n_threads=1`）：墙钟中位加速 **1.465×**（CPU **1.438×**、Cycles **1.488×**），吞吐中位 **6,590.7 场/秒**（最高 6,961.6 场/秒）；
  - 8 线程 200 组不同阵容（`n_threads=8`）：墙钟中位加速 **1.364×**，吞吐中位 **3,849.3 场/秒**（最高 4,253.9 场/秒）；
  - 8 线程 10 阵容 × 20 种子（`n_threads=8`）：墙钟中位加速 **1.499×**，吞吐中位 **9,658.8 场/秒**（最高 10,882.3 场/秒）。

详情见 [v0.7.4 发布说明](docs/release_v0.7.4.md) 与 [v0.7.4 验证收据](docs/validation/phase2c_v074/)。

## v0.7.3 Phase 2C 单核深度优化与完整 2604 差分回归收口

本版在 v0.7.2（`1488935ee6293ffcfdaa0032402be8660ce1b1ca49ba2b39e5793d37c1543aca`）基础上合入 **Phase 2C** 全部单核深度优化，DLL SHA-256 为 `8e38322f579365667ac2bc245b5dccec5286ab32bf5fcac4f5d3b0ab741120de`（3-TU PGO+LTO 构建）：

- **调度与内存布局优化**：`Scheduler::refresh` 控制源去重、空刷跳过及精密脏掩码（全局 `global_dirty_mask_` 子组 + `des_dirty_side` 按耐力/冷却拆分）；`DesOpeningSnapshot` 改用强类型扁平还原并取消 `ItemState` 双重清零；`DesRuntime` 剥离 236 KB 冷回放区并取消每局 117 KB 栈构造，跨局持久化复用 `des::Scheduler` 与 256 项页池 `EventPages`。
- **热路径去虚化与剪枝**：跳过 DES 空 `Clash` 启动回调；编译期折叠 `visual_rng_enabled()`；去虚化 `dispatch_getCooldown`（519/519）与 `trigger`（508/519）；无监听事件提前跳过参数构造；拆分 `buffs::Runtime::gain` 永久正面 Buff 快速路径，并在 `rule_base_item_added` 先判非空影响几何点位。
- **回归与一致性保障**：2,604/2,604 标准语料 vs v0.7.2 在 Strict-A 回放、Strict-A 批量（400B 与事件摘要）、B1 DES 批量（400B 与事件摘要）及 `n_threads=1 vs 8` 下 **0 失配**；4 项核心 C++ 单元测试、Zero-RNG、`--determinism` 与 5,000 场 Gate 2（`max_dkw=0.0108`）全通过。
- **Gate Tier 2 实测吞吐（12 对独立进程 ABBA，对比 v0.7.2）**：
  - 单核 200 组不同阵容（`n_threads=1`）：墙钟中位加速 **1.315×**（CPU **1.286×**），吞吐中位 **891.15 场/秒**（最高 963.72 场/秒）；
  - 单核 10 阵容 × 20 种子（`n_threads=1`）：墙钟中位加速 **1.389×**（CPU **1.423×**），吞吐中位 **3,806.85 场/秒**（最高 3,960.36 场/秒）；
  - 8 线程 200 组不同阵容（`n_threads=8`）：墙钟中位加速 **1.339×**，吞吐中位 **2,656.35 场/秒**（最高 3,001.80 场/秒）；
  - 8 线程 10 阵容 × 20 种子（`n_threads=8`）：墙钟中位加速 **1.232×**，吞吐中位 **6,008.17 场/秒**（最高 6,527.93 场/秒）。

详情见 [v0.7.3 发布说明](docs/release_v0.7.3.md) 与 [Phase 2C 发布证据](docs/validation/native_phase2c_v073_release.json)（历史说明见 [v0.7.2](docs/release_v0.7.2.md) / [v0.7.1](docs/release_v0.7.1.md) / [v0.7.0](docs/release_v0.7.0.md)）。源码、可复用构建与验证工具和紧凑证据进入 Git；本机原始录制、PGO profiles、原始日志与过程构建目录保留在忽略目录中，不随源码克隆。

## 下载与运行

独立 EXE 无需安装 Python。历史发布包见 [GitHub Releases](https://github.com/cttt-des/AI-BackpackBattles/releases)。

| 组件 | 下载与用途 |
|---|---|
| **v0.7.8 原生模拟器** | [EXE](https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.7.8/BackpackSimulator.exe) · [wheel](https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.7.8/backpack_battles_sim-0.7.8-cp314-cp314-win_amd64.whl) · [源码运行时 ZIP](https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.7.8/native-runtime-1.1.10-v0.7.8.zip) |
| v0.7.7 原生模拟器 | [EXE](https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.7.7/BackpackSimulator.exe) · [wheel](https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.7.7/backpack_battles_sim-0.7.7-cp314-cp314-win_amd64.whl) · [源码运行时 ZIP](https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.7.7/native-runtime-1.1.10-v0.7.7.zip) |
| v0.7.6 原生模拟器 | [EXE](https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.7.6/BackpackSimulator.exe) · [wheel](https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.7.6/backpack_battles_sim-0.7.6-cp314-cp314-win_amd64.whl)；1.1.10 C++ 内核（MT-1 持久化线程池 + MT-2 16 槽位跨批 LRU 快照缓存） |
| v0.7.5 原生模拟器 | [EXE](https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.7.5/BackpackSimulator.exe) · [wheel](https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.7.5/backpack_battles_sim-0.7.5-cp314-cp314-win_amd64.whl)；1.1.10 C++ 内核（DES 活跃冷却剪枝、回调指针表化与 `ItemState` 快照瘦身） |
| v0.7.4 原生模拟器 | [EXE](https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.7.4/BackpackSimulator.exe) · [wheel](https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.7.4/backpack_battles_sim-0.7.4-cp314-cp314-win_amd64.whl)；1.1.10 C++ 内核（Batch A+B 单核与调度器深度优化，StrictA 零偏移） |
| v0.7.3 原生模拟器 | [EXE](https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.7.3/BackpackSimulator.exe) · [wheel](https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.7.3/backpack_battles_sim-0.7.3-cp314-cp314-win_amd64.whl)；1.1.10 C++ 内核（含 Phase 2C 单核深度优化与多线程/快照复用） |
| v0.7.2 原生模拟器 | [EXE](https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.7.2/BackpackSimulator.exe) · [wheel](https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.7.2/backpack_battles_sim-0.7.2-cp314-cp314-win_amd64.whl)；Phase 2B 批内多线程与开局快照复用 |
| v0.7.1 原生模拟器 | [EXE](https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.7.1/BackpackSimulator.exe) · [wheel](https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.7.1/backpack_battles_sim-0.7.1-cp314-cp314-win_amd64.whl)；Phase 2A B1 DES 训练加速 |
| v0.7.0 原生模拟器 | [EXE](https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.7.0/BackpackSimulator.exe) · [wheel](https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.7.0/backpack_battles_sim-0.7.0-cp314-cp314-win_amd64.whl)；Phase 1 静态内核 |
| v0.5.4 旧模拟器 | [EXE](https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.5.4/BackpackSimulator.exe) · [wheel](https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.5.4/backpack_battles_sim-0.5.4-cp314-cp314-win_amd64.whl)；旧 Python/Cython 内核及游戏格式战报 |
| v0.4.0 自动游玩 | [EXE](https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.4.0/BackpackAI.exe)；历史 GUI 发布包 |
| v0.3.1 战报导出器 | [EXE](https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.3.1/BackpackCombatLog_v0.3.1.exe)；真实战斗日志与阵容导出 |

v0.7.8 wheel 适用于 **CPython 3.14、Windows x64**，DLL 使用本机 skylake 编译选项，建议使用支持 AVX2 的处理器。自动游玩和导出器的历史包需另外验证当前游戏兼容性。

打开原生模拟器 EXE，选择双方 v3/v4 阵容 JSON、起始种子与场数，即可计算胜率并保存逐场结果。Python 调用方式：

```powershell
pip install "https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.7.8/backpack_battles_sim-0.7.8-cp314-cp314-win_amd64.whl"
```

```python
import json
from pathlib import Path
from backpack_native import run_mc

player = json.loads(Path("player.json").read_text("utf-8-sig"))
opponent = json.loads(Path("opponent.json").read_text("utf-8-sig"))
result = run_mc(player, opponent, seed=42, runs=200, workers=1)
print(result["win_rate"])
print(result["results"][0])
```

结果包括胜率、胜场数及逐种子的胜负、时长、事件数和超时标记。wheel 中的 `simulator` 接口仍使用旧内核语义；1.1.10 C++ API 入口为 `backpack_native`。

源码工作区的常用入口如下，按对应模块安装依赖并准备本地资源：

```powershell
python launcher.py                 # 自动游玩 GUI，连接运行中的游戏
python combatlog_exporter.py       # 真实战报导出至 output/combat_logs/
python native_simulator.py         # 原生模拟器 GUI，需要匹配的 DLL
python battle_simulator.py         # 旧版模拟器 GUI
python -m simulator.simulate player.json opponent.json --seed 42
python -m simulator.simulate player.json opponent.json --runs 100
```

旧内核支持事件 JSON、中英文游戏格式战报、`run_mc_pool` 和 `run_mc_mem`；构建见 [Cython 用法](docs/build_cython_用法.md)。

从源码运行时，先下载 [原生运行时 ZIP](https://github.com/cttt-des/AI-BackpackBattles/releases/download/v0.7.8/native-runtime-1.1.10-v0.7.8.zip)，解压到 `dist/native_1_1_10/`，再将其中四个文件一并复制到 `backpack_native/`。训练后端默认从前一目录加载，原生 GUI 从后一目录加载；二者必须与清单哈希一致。DLL 不再作为 Git 源码提交。

## 采集、记录与训练

主程序 GUI 可开始或停止对局记录，跟随真人或 AI，按买卖、刷新、合成、开战等决策点折叠，过滤摆放或锁定中的净零变化。配置在 `config.yaml` 的 `recorder:` 段。

| 路径（相对于 `output/records/<run_id>/`） | 内容 |
|---|---|
| `raw/` | 按回合分片的原始事件及压缩归档 |
| `corpus/decisions.jsonl` | 状态、净动作、下一状态与标签 |
| `corpus/lineups.jsonl` | 开战瞬时 v4 阵容与结果 |
| `corpus/traces.jsonl` | 可选摆盘轨迹，通过 `--traces` 导出 |

```powershell
python -X utf8 tools/corpus_fold.py output/records/<run_id>
python -X utf8 tools/corpus_check.py output/records/<run_id>
python -X utf8 tools/corpus_stats.py output/records/<run_id>
```

`gripper/` 处理本地 `runs_steam.cache`，`core/build_history.py` 处理游戏历史与回合阵容；筛选对手池时应核对职业、回合、段位和记录版本。[采集说明](gripper/README_fixed.md) 介绍数据库字段与 Windows 操作。`history/`、`database/` 和真人语料不进入 Git。

摆盘训练以**当前持有物品（含包）**为输入，搜索上场子集、包布局、位置和朝向，以给定回合及对手分布下的胜率评价。`trainer/` 已有 P0 合法性、P1 共用随机种子评估、P2 搜索、P3 学习预筛及 P4/P5 分层与换包实验。早期绝对胜率需结合回合、基础生命及职业映射修订阅读。

```powershell
python -X utf8 trainer/bench.py --n 200 --workers 1 --json output/perf/trainer_bench.json
python -X utf8 trainer/p2_search.py --workers 1
# P2 组合复用，去掉三个选项即可恢复默认评估方式
python -X utf8 trainer/p2_search.py --workers 8 --reuse-trials --merge-duplicates --reuse-opponents
```

训练依赖本地数据库与运行时。`trainer/native_backend.py` 默认使用 `dist/native_1_1_10`，可通过 `BACKPACK_TRAINER_BACKEND` 选择后端；切换时核对 DLL、绑定、数据及清单。旧 `ai/` 是本地历史实验，当前研究入口以 `trainer/` 为准。

`--reuse-trials` 保留已接受候选的试验结果，`--merge-duplicates` 合并同轮同种子族的完全重复请求，`--reuse-opponents` 在固定对手池内复用打包输入。生成 P3 数据时也可给 `trainer/p3_dataset.py` 添加 `--reuse-opponents`。复用期间应保持评估选项、运行时和对手池不变。

## 数据与目录约定

阵容采用 v4 平铺格式，兼容 v3 嵌套格式；`in` 指向承载袋的数组下标，`gems` 保存镶嵌宝石，`r`/`rotation` 为 0/90/180/270 度，位置对应旋转后占格左上角。字段见 [模拟器架构](docs/simulator_architecture.md) 与 `core/lineup.py`。

`assets/` 保存运行时数据、索引、翻译与贴图。旧资源提取器 `tools/extract_sprites.py` 继续读取 1.1.9 Oracle，缺失场景回退到 1.1.7 快照；本次源码迁移不会自动重建这些资源。内存布局、物品索引、贴图和内核数据需分别核对版本。

```text
decompiled_full/             当前安装版 1.1.10 解包源码与本地完整资源
decompiled_legacy/1.1.7/     旧生成链固定使用的源码快照
oracle/                      1.1.9 插桩录制与旧资源提取工程
backpack_native/             原生绑定、版本化数据、校验清单与 GUI
core/、gui/                  游戏读取、操作、记录与自动游玩界面
simulator/、gd_core*/         旧模拟器、转写与验证管线
native_sim_cpp/              当前静态内核、历史动态 Oracle 与生成链
trainer/、gripper/            摆盘研究与历史采集
assets/、lineups/             运行时资源与示例阵容
tools/、docs/                 当前工具和文档入口分别见各自 README
docs/archive/simulator/      必要原始证据报告与历史总台账
output/_v1110/               30份受版本控制的支持源码；大体积录制/实验仍仅本地
native_sim_cpp/static_v1/     v0.7.8 静态内核、生成器、契约与组件测试
native_sim_cpp/versions/1.1.10/  v0.6.3动态参照源码快照
dist/                        本机发布包及训练运行时
_archive/20261119/           本机历史工程与旧包归档
```

## 构建与维护

原生发布包需要版本匹配的 DLL、绑定和运行数据。构建前，从已验收的 `dist/native_1_1_10` 同步至 `backpack_native/` 并核对 `manifest.json` 的 SHA-256；当前 C++ 源码保存在 `native_sim_cpp/static_v1/`，逐文件哈希见[静态发布清单](docs/validation/native_phase3_v078_release.json)。普通重建与正式 PGO 发布二进制的哈希不保证相同，新 DLL 需要重新验收。

```powershell
# 需要 setuptools、wheel、PyInstaller 和对应本地运行时
python output/_v1110/run_native_managed.py tools/build_native_release.py --legacy-wheel dist/backpack_battles_sim-0.6.1-cp314-cp314-win_amd64.whl
python output/_v1110/run_native_managed.py tools/verify_native_release.py
# 上述校验器已在隔离目录运行 EXE 与 wheel 自测
```

其他组件历史入口为 `build_exe.py`、`build_combatlog_exporter_exe.py` 和 `build_simulator_exe.py`。其中旧模拟器构建也写入 `dist/BackpackSimulator.exe`，请按所需版本选择入口。

机制修复按用例定位、逐事件对照、全量语料回归推进；性能实验保留语义核验，并记录固定负载的墙钟、CPU 与内存。旧验证工具如 `tools/verify_oracle.py`、`tools/verify_cooldowns_gd.py` 继续采用各自的旧版输入，不能用于宣称新版内核已验收。

本地冻结录制、完整游戏资源与数据库需要单独保管。历史归档映射见 [归档清单](docs/workspace_archive_20261119.json)；恢复旧工具时需同时恢复它依赖的输入。

模拟器优化文档现统一为[经验总结](docs/C++模拟器优化经验总结.md)与[操作规范](docs/native_simulator_workflow.md)。重复规划、失效交接、一次性包装器和旧探针直接删除；保留2026-11-30既有18篇独立证据报告（连同2026-12-01新增实验记录共19篇）及必要的支持/测量/验证代码，不保留垃圾归档。逐文件SHA、删除依据与替代入口见[整理清单](docs/validation/repository_cleanup_20261130.json)。使用`python tools/repository_check.py list`查询，`verify --require-local`校验，`show`查保留原文；不会执行旧代码。稳定源码、原始录制、冻结bundle、运行时及旧wheel发布依赖原位保留。完整导航见[文档入口](docs/README.md)和[工具入口](tools/README.md)。

发布构建从**已暂存的 Git 树**导出输入，避免夹带本地旧内核修改。旧 Cython 扩展从经过 SHA-256 校验的 v0.6.1 官方 wheel 原样继承；请先下载该文件。所有打包与校验中间文件位于 `D:/CodexNativeBuilds/work`，结束后清理。原始录制及实验 DLL 只保留在本机 `output/`，不要用 `git clean -fdx` 删除这些输入。

## 文档导航

| 主题 | 文档 |
|---|---|
| 源码迁移与来源 | [迁移清单](docs/decompiled_sources_20261124.json)、[1.1.10 来源](docs/decompiled_source_manifest_1.1.10.json)、[旧版对齐](docs/version_alignment.md) |
| 战斗修复与性能 | [四方对齐计划](docs/战斗触发与时序四方对齐计划.md)、[优化总结](docs/C++模拟器优化经验总结.md)、[操作规范](docs/native_simulator_workflow.md)、[历史索引](docs/archive/simulator/README.md) |
| 训练与样本 | [训练路径](docs/训练路径规划.md)、[初步报告](trainer/训练初步报告.md)、[标尺任务](docs/摆盘标尺样本采集_开发任务书.md) |
| 格式与记录器 | [架构](docs/simulator_architecture.md)、[语料格式](docs/corpus_official_format.md)、[记录器](docs/recorder_design.md) |
| 机制与历史验证 | [gd_core 真值](docs/gd_core_truth.md)、[机制真值](docs/engine_truth.md)、[RNG](docs/rng_truth.md)、[np24](docs/np24_fix.md) |
| 构建与发布 | [v0.7.8](docs/release_v0.7.8.md)、[v0.7.8 包校验](docs/release_v0.7.8_verification.json)、[v0.7.7](docs/release_v0.7.7.md)、[v0.7.6](docs/release_v0.7.6.md)、[v0.7.3](docs/release_v0.7.3.md)、[v0.7.2](docs/release_v0.7.2.md)、[v0.7.0](docs/release_v0.7.0.md)、[v0.7.0 验收](docs/release_v0.7.0_verification.json)、[v0.6.2](docs/release_v0.6.2.md)、[Cython](docs/build_cython_用法.md) |

历史文档保留当时的版本和结论。本项目用于学习研究。
