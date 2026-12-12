# v0.7.6：多线程持久化线程池与 `Workspace` 16 槽位跨批 LRU 快照缓存（MT-1 + MT-2）

游戏版本：1.1.10；平台：Windows x64，CPython 3.14 wheel；建议支持 AVX2 的 CPU。

本版在 v0.7.5（`5fc0a25cdaba73a7f9a7e7c2b06d203f833ce79411e3d1f748851020eccc2886`）基础上完成 **MT-1** 与 **MT-2** 多线程与跨批复用优化，并保持 **StrictA 与 B1 全部 2,604 语料与 v0.7.5 逐比特一致（0 失配）**。最终发布 DLL SHA-256 为 `48ebedbe7bc4e29984a62bd8f7df10ed4858a9b1a641406240f1bd113b8b4a3b`（3-TU PGO+LTO 构建）：

- **MT-1 持久化线程池与任务窃取调度**（`kernel_api.cpp`）：
  - 引入进程级 `PersistentPool` 与持久化工作 `Workspace`，使用 2,000 次 `_mm_pause` 自旋 + 条件变量同步，消除每批重建线程与重分配 `Workspace` / 调度缓冲区的开销。
  - 按 `(player, opponent)` 哈希分组并结合 `w_cur_` / `w_end_` 分块任务窃取，兼顾缓存亲和性与多核负载均衡。
- **MT-2 `Workspace` 级 16 槽位深层内容 LRU 快照缓存**（`des_snapshot.hpp`、`host_runner.hpp`、`kernel_api.cpp`）：
  - 新增 `DesOpeningSnapshot::restore_cached` 与每工作线程 `Workspace` 持有的 16 槽位 `DesSnapshotCache`，支持批内交替（如 `[A,B,A,B]`）与跨 `batch()` 调用复用开局快照。
  - 使用 `PackedSideContentKey` 对 `PackedSide` 标量及 `items`、`cells_xy`、`affected_groups`、`activation_order` 全部数组内容哈希并逐字节校验，避免堆地址复用导致误命中。
- **小批次自适应并发与训练批量上限提升**（`kernel_api.cpp`）：
  - `hash_packed_pair` 升级为深层内容哈希；增加 `GetLogicalProcessorInformationEx` 物理核检测与小批次（`count <= 16`）线程数自适应上限。
  - 将 `gd_sim_run_batch_training` 的单批上限由 `1024` 提升至 `65536`（`stage0_run_batch` 与 `gd_sim_run_batch` 保持 `1024`）。
- **回归与一致性验收（对比 v0.7.5）**：
  - **2,604/2,604 标准语料**：Strict-A 回放 400B、Strict-A 批量 400B/事件摘要、B1 批量 400B/事件摘要及 `n_threads = 1 vs 8` 400B 全部 **0 失配**。
  - **8 线程 ABBA 基准（`verify_mt_tier2.py`）**：`mt8_repeated10x20` 墙钟中位加速 **2.065×**（`24,209.0` vs `11,735.2` 场/秒，峰值 `25,352.1` 场/秒）；`mt8_distinct200` 墙钟中位加速 **1.110×**（`5,426.5` vs `4,940.7` 场/秒，CI95 `[0.998×, 1.145×]`）。
  - **MT-2 专项验证**：跨 `batch` 交替 `[A,B,C,D,A,B,C,D]`（`n=8` × 200 轮）1 线程加速 **2.356×**、8 线程加速 **2.957×**（0 失配）；同地址原地篡改测试 0 失配；`gd_sim_run_batch_training(2000)` 与两次 1000 场拆分 0 失配（`8,031.6` 场/秒）。

历史发布说明见 [v0.7.5](release_v0.7.5.md)、[v0.7.4](release_v0.7.4.md)、[v0.7.3](release_v0.7.3.md)、[v0.7.2](release_v0.7.2.md)、[v0.7.1](release_v0.7.1.md) 与 [v0.7.0](release_v0.7.0.md)。
