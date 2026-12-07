# Phase 0 首批实现与验证（2026-12-03）

按 [12-02 Track 3 规划](C++模拟器Track3路径规划_2026-12-02.md) 开始 Phase 0，复用已有 [输入准备](native_stage0_preflight.md) 和 [语义合同](native_stage0_semantics.md)。**Phase 0 仍在进行中，strict A 的完整战斗规则和 A/B 调度器尚未实现，决策门未评估，计时样本为零。** 本记录不是路线 A 的性能否决，也不是 Phase 0 完成报告。

## 实际基线与修改边界

当前活动基线为 v0.6.3，DLL SHA-256：`3539cf4415f7f96053a3635417354801e5e9076b77a8cf67c92149bbc66920a5`。本次重新认证完整 714 文件集合及逐文件哈希，而非沿用 12 月 1 日旧 DLL；当前源码清单 SHA 为 `a8f01b877e0a546cd2e35f32b8b1b799eb312647d593966bbdda35de7aad8620`。

新代码位于 [native_sim_cpp/stage0](../native_sim_cpp/stage0/README.md)，执行入口为 [run_native_stage0.py](../tools/run_native_stage0.py)，隔离观察工具为 [native_stage0_oracle.py](../tools/native_stage0_oracle.py)。本轮计划与原始收据在 `output/_v1110/native_perf50/stage0_20261203/`。旧规划、前置材料、原始参考包和旧收据均未改写；活动 DLL、权威源码、训练端结构、Git HEAD/暂存区保持保护。

固定完整输入仍为 `run1519_r11`：两侧各 27 个顶层实例、19 种物品/宝石、两枚实际镶嵌 Sapphire。没有删减物品、用动态内核补做静态规则或缓存装配结果。

## 已实现并验证

### 无指针的静态输入层

保留 PackedSide 96B、PackedItem 96B、BattleOptions 80B 的全部 Win64 字段偏移与布局，用独立 backing 长度认证所有 span 后复制为 25,320B POD Scene。每侧上限为 64 物品、1,024 对坐标、256 affected groups、64 激活序索引。未知物品、storage、非法跨度/索引/容量明确拒绝；失败清空整个输出，不发布部分场景。

经 managed launcher 验证 **160 项合成检查 + 90 项完整输入检查**：包含 FP 原始位型、空宝石槽、`n_gems != n_sockets`、无激活序 dummy 缓冲、分组/几何顺序、容量边界、失败原子性，以及输入所有缓冲被改写后 Scene 仍保持原样。

这只是输入运输层，**没有执行 descriptor/setup/ready/addItem**。独立 replay 的 EngineRng、Initial、Buff、HostDraw 上下文仍绑定在参考包，不在本 Scene 的复制范围内。不能将本层通过写成静态 BattleState 直建完成。

### 六阶段隔离观察接口

仅在 managed 的完整源码副本中修改 `engine_wrapper.cpp` 和 `shard_03.cpp` 并加入观察头，构建 O0 诊断 DLL：`1208d1069874574f796ce900fe6751d2ed79cc828bc64db36ca01c646330e480`。原源码和活动运行库均未替换，O0 诊断库不作为性能基线。

记录装配后、replay 配置后、prepare 后、实际 activateItems 完成后、tick 循环结束、结果完成六阶段；480B 定长快照包含两条底层 GdRng 的 `pcg.state/inc/current_seed/inc/randomized_flag`、有限时间/控制/终局标量和完整 MXCSR。只读字段，不新增 RNG 抽取、反射 getter、序列化浮点运算或终局 flushDeferred。

| 对照输入 | ticks | 验证结果 |
|---|---:|---|
| 原始录制回放，seed 12028974 | 1,710 | 400B 结果及全部 594 条事件/物品与宝石归因与原 DLL/参考包一致 |
| 原生无日志结算，seed 42 | 1,667 | 400B 结果与原 DLL/参考包一致 |
| 原生无日志结算，seed 20261202 | 1,664 | 400B 结果与原 DLL/参考包一致 |

每种输入均观察到六阶段、两次快照在排除仅用于记录的 run_id 后逐项一致；各阶段 MXCSR 观察前后相同。关闭观察再次运行，结果/事件仍一致；读取时核对实际映射 DLL 路径和 SHA。入口 MXCSR 没有被另行强制设置，重复检查保留了完整入口及阶段位型；本次实际一致，不将其扩展为任意环境覆盖。

**范围仍有限：** 这些记录不包含全部 BalancedRng/BalancedRange 适配器、物品/角色/容器状态，也不证明完整 RNG 调用序列。诊断副本的一致性不是尚未实现的静态内核等价证明。

## RNG 候选在准入阶段发现反例

新增 POD 双 PCG 流和 BalancedRng 候选，并用原 v0.6.3 DLL 的实际导出调用逐结果位型、底层状态、适配器状态与 MXCSR 对照。原矩阵覆盖 seed 零初始化、CLZ/首抽为零、整数范围、FP32 随机区间、BalancedRng 多方法及 NaN 长链；测试为默认 nearest、masked exceptions、FTZ/DAZ 关闭，不宣称覆盖任意 FP 环境。

首次执行通过 **95,400 项检查后**，在 BalancedRng 的 `expectedWins` 写回发现不等价。底层流检查贡献其中 95,328 项；这只是已完成的通过前缀，整个 RNG 候选没有通过。

同一候选算式及原矩阵的增强诊断记录了如下反例：

| 字段 | 原 DLL | 强类型候选 |
|---|---|---|
| 操作 | seed=0、bias=-0.2、repeat=0、target index=17、Balanced `roll`，第 73 个适配器操作 | 相同 |
| 写回前 expectedWins | `0x7ff8000000001234` | 相同 |
| 本次 target | `0xfff8000000004321` | 相同 |
| 写回后 expectedWins | `0x7ff8000000001234` | `0xfff8000000004321` |
| 操作后 MXCSR | `8097` (`0x1fa1`) | 相同 |
| 操作后底层 PCG state | `16205001874368767067` | 相同 |

两个不同 NaN 的加法选择了不同的符号/payload；不能用胜负相同、同一随机流或“NaN 都一样”放行。也不能用逐例 reset 消除这条已发现的长链反例。该结果仅否决当前普通 C++ 算式候选，不证明所有类型化方案不可行。

首次失败保留在 `rng_test/`，增强诊断在 `rng_test_attempt_2/`。增强诊断普通执行曾发生 `0xC0000005`，与候选位型反例分开记录；其保留 EXE 经 managed GDB 正常退出 2 并展开了上述同一反例，原访问异常原因未查明。另对诊断读取增加前后指针/backing 检查及无缓冲输出；安全检查的结果单独保存，不当作候选通过，也不宣称已找到原访问异常根因。所有算式、矩阵和原始门槛保持不变，没有追加性能样本。

当前 **BalancedRng 不准接入 strict A**。可维护的替代方向需要先绑定原内核相关算术的机器操作数合同，例如独立的固定指令/操作数标量 FP 层，并对全部运算重新做共同门禁；只交换一行加法或依靠 C++ 寄存器分配不足以形成合同。本轮没有未经验证地加入这项新架构。

最终交叉审查另补了驱动证据边界：先固化原始输出、退出码与失败 EXE，再解析可能被崩溃截断的 JSON；诊断专用运行即使意外成功也不得接受候选。针对半条 JSON、旧证据不可覆盖及诊断成功不可放行的 **3 项单元检查通过**，没有为这项日志修复重复原生矩阵。

## 规则闭包核查与下一实现批次

当前 19 种规则不能写成 19 个互不依赖的 cooldown 回调，已确认的关键依赖包括：

- Amulet of the Wild 同步调用 Pet 的 `doCooldownEffect`，不重置 Pet 冷却。原事件 111→112→113 是 Wild Spikes→King 治疗→Wild activation，King 治疗 parent 仍为 -1；不能按调用栈自动生成 parent。
- Toad 按 `event.origin` 身份累积，在同步增/用层回调后才做模余写回；提前写回会改变嵌套行为。
- King Goobert 需要角色无敌 timer 与自身 BuffTimer 两套机制，不能合并。
- `below_master=true` 对双方 accuracy/crit BalancedRng 施加相反 ±0.2 偏置，镜像不是角色交换对称性证明。
- 伤害/治疗数字、无敌音高等路径也消耗 RNG，strict A 不能只保留攻击/idle 动画的抽数。
- 原回放及两个无日志参考的耐力不足均为零；Djinn 成功阈值的 DamageBuff 尚未观察。须补独立定向夹具，不能把出现这两件物品当作分支已覆盖。

下一批次应先解决 strict 算术/适配器合同，再实现 descriptor、生命周期、几何/邻接/socket、监听顺序和开局状态；随后接 Buff、伤害/治疗、timer、精确帧阶段与全部 19 类同步规则。完整自然终局、逐事件/状态/RNG/FP 对拍通过前，**strict A 的端到端倍率、B1/B2 DES、200+ seed 统计判断及全库 AST 投资全部保持未准入**。

主代理负责实际实验与收口；当前宿主三位子代理分别实现输入、观察器、RNG 并交叉审查，没有 Gemini 应用审查。最终边界、原始日志及新文件哈希以本轮 `final_boundary.json` 和 [执行状态](validation/native_stage0_execution_20261203.json) 为准。
