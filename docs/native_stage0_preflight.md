# Stage 0 前置工作与执行边界

> 归档说明（2026-12-07）：下文记录2026-12-02的前置实验及当时命令，不是当前静态519执行入口。旧 Stage0 专用驱动／计时／统计原型已退休；共享输入投影和六阶段观察支持仍保留。当前入口见[模拟器工作流](native_simulator_workflow.md)与[工具清单](../tools/README.md)，清理路径及保留闭包见[静态519清理记录](validation/static519_cleanup.json)。原计划、原始输入和收据保持不变。

2026-12-02。依据 [12-02 Track 3 规划](C++模拟器Track3路径规划_2026-12-02.md)，本轮只准备独立原型的输入、基线、语义与验收条件。未实现静态战斗内核，未编译、采样或部署；不把前置检查解释成 Stage 0 决策门通过。源码核查来自当前 Codex 主代理与三个并行子代理，没有 Gemini 独立审查。

## 交付与复用入口

- [阵容选择及来源](validation/native_stage0_fixture_selection.json)：从已发布 v0.6.3 的 real200 缓存中精确摘取一场完整输入，附原始 lineup、RNG、fixtures 及机制来源。
- [静态直建和帧推进合同](native_stage0_semantics.md)：按实际 C++ 核实生命周期、时序、FP、两路 RNG、回调与容器身份，纠正规划中的简写。
- [prepare_native_stage0.py](../tools/prepare_native_stage0.py)：单一准备/只读复核入口。输出固定在本机 `output/_v1110/track3_stage0/`；已存在时拒绝覆盖，避免把新运行转写成旧收据。
- `receipt.json` 绑定工具/合同/输入、714 份源码、DLL/绑定/runtime、ABI、item_id 映射及输出哈希；每场文件保留完整 job、无进程指针的 PackedSide 投影、原始事件行、严格物品/宝石身份、400B BattleResult 以及每个 double 的位模式。

```powershell
python output/_v1110/run_native_managed.py tools/prepare_native_stage0.py prepare
python tools/prepare_native_stage0.py verify
```

prepare 为单线程、BelowNormal 的短基线诊断，每场录制回放重复两次；另以种子 42、20261202 运行 training batch 并重复。它不做计时，也不重跑 2,604/PGO。原型未修改当前 DLL，已有完整发布门禁按身份复用。

回放完整保留 `side_calls`、gem_lens、activation_order、options/replay_initial，不用单个 seed 代替双 RNG 与宿主观察状态。training 使用同一完整阵容几何和 gem_lens，移除注入终序，使用 make_options 的生产默认初始化加显式 seed/round/500000 事件上限/90 秒上限；不传 replay_initial 或固定 rng_state。两口径分别保存，不相互冒充。训练小检查仅证明这些输入在现运行库可复现。

runtime 的原始字节 SHA 是 `850d1467...`，按发布校验器同一 JSON 规范化方法得到的语义 SHA 为 `55bdd068...`；两者分别绑定，不将格式差异误判为运行数据不同。PackedSide 含指针，原始 96B 内存不能作为跨进程输入身份；可序列化的标量和全部 backing arrays 才是投影。

## 选择结果与原型预算

| 完整对局 | 顶层实例 | 物品及宝石种类 | 主要机制能力 |
|---|---:|---:|---|
| run1519_r11 | 54 | 19 | Death Scythe 耐力武器及 Sapphire 真镶嵌；Time Melting 的 Heat；Sapphire 的 Cold；Snake/Storage Coffin 中毒及 activated 链；King Goobert 触发链 |

合计 19 种、54 个顶层实例，继承类名单见选择清单。规划约 10–15 个物品的估计偏低；保留完整真实阵容优先，不能删物品后仍叫原对局。继承闭包不等于调用闭包，角色、事件、timer、Buff、宠物/Goobert、Djinn 阈值、几何和视觉/RNG 等公共调用闭包需随原型逐项实现并通过命中断言。预算先限上述一场，不扩成全库，不默默动态回退。

这是第 11 轮镜像阵容的小原型集，不代表终局 corpus、training300 或全部 519 物品；镜像不能代替非对称机制/角色顺序验证。静态出现不证明运行时命中；Heat/Cold 增层、毒 tick、耐力不足、宠物/Goobert 链、宝石回调都要在原型正确性阶段建立专用命中断言。没有找到原版 bleeding 机制，用中毒覆盖已有周期效果。训练300的完整阵容并集至少38种，不能声称本小集已覆盖真实训练分布。

## 原型的冻结顺序与停止条件

1. **实现边界**：只新增独立 Stage 0 源码/driver，不改 `versions/1.1.10`、generation、活动 DLL、发布包、旧收据、Git index/HEAD。每场 `PackedSide -> BattleState` 必须重新执行生命周期、几何、邻接、监听与 RNG 副作用；不能缓存开局结果。编译临时物仍放 managed 的 `D:/CodexNativeBuilds/work`，单轮成功/失败均清理，最多 3 compute workers并保留约 2GiB 内存。
2. **A strict**：先逐事件/参数位模式/父子顺序、物品与宝石归因、终局/状态、两路 RNG 与 FP 环境核验。当前 DLL 的公开 debug 接口没有完整最终 RNG/MXCSR 导出，所以现参考包不声称证明它们；原型阶段补受管、隔离的定向夹具，不能用胜负或事件 hash 代替这条门槛。任何差异先停止计时解释。
3. **A 计时准入**：在未见候选数据前将规划范围解释为：**2.5×为必要下限，3.0×为目标**。每场分别报告 CPU/墙钟端到端倍率及进程对区间，不能只报有利阵容/配置；保留视觉 RNG 的 strict A 才能用于此判断。任何一场两指标的保守区间不能支持 2.5×时，不进入全库 AST 工程。剥视觉诊断配置另列，不充当严格 A。
4. **测量实现**：复用现有 managed launcher、独立进程对/ABBA-BAAB worker 与估计器。新小阵容负载须先冻结批量、热身、CPU6/兄弟7拓扑、12 对/两个时段设计及有限同 DLL A/A；不能把 real200 的 25 场分块配置原样改名当成已校准。A/A 及最终协议冻结收据完成前，本轮 `timing_samples=0`，不填倍率或吞吐。
5. **B 结构准入**：B1/B2 同静态规则、直建、事件 schema；先明确定时器 `<0` 与冷却 `<=0`、负 overshoot、耐力武器消耗阈值、同帧稳定序、同步嵌套和动态失效。仅 frame/phase 堆键或零/满耐力断点不够。未闭合时不运行比较。
6. **B 统计准入**：200+ seed 是最低筛查规模，不是无偏证明。正式采样前另冻结完整 seed 列表、阵容变体、权重、胜率等价容差、时长/结束帧/疲劳/触发/伤害容差、区间算法、多重指标判断及功效/样本量预算。规划未给这些数值，当前前置收据明确保留为开放门槛；在这些规格完成前不能自动执行统计判定或宣称路线 B 通过。CI 含零和 seed=0 都不代表等价或禁用随机机制。

上述设计允许先实现小范围 A 的可证伪原型，不授权全库投资。若依赖闭包大于这场可控预算、出现未实现路径、自然终局失败、事件上限或容器截断，停止并报告差异；不删除输入、降低门槛或不断追加样本直到通过。

## 紧凑过程日志的前置格式

B 的第一版采用固定 **24B 主记录**：`frame:int32, type:uint16, origin:uint16, target:uint16, flags:uint16, parent:int32, value:double`，按此顺序的 Win64 默认布局为 24B，后续 C++ 以 `sizeof/offsetof` 静态断言；序号是缓冲区下标，parent=-1 为根。type/实体 ID 使用已冻结的映射；无实体为65535。非整数数值保留 f64，不强转 amount 为 int。frame/parent/ID 超界与 buffer 满时显式失败，不能环绕、覆盖或静默丢日志。

一个 double 不能表达现有所有 CoreEvent 参数。多参数事件使用 flags 标记扩展 payload，value 槽改为 uint64 payload index 的 union；payload 的参数名、类型、位模式、父子及严格身份按需保留。**24B 是主记录大小，不是含扩展 payload 后的总字节承诺**。实测 emit_events=true 必须计入 payload、缓冲区初始化、扩容/溢出处理；不能把不可省的逻辑事件/RNG/计数一起关掉制造开关收益。A strict 继续使用无损完整参考事件，不能以紧凑格式替代严格验收。

## 本轮结果入口

实际运行结果与剩余门槛记录于 [前置结果](validation/native_stage0_preflight_result.json)。本机可再运行 verify 核查身份。缺少本机输入/参考包的新克隆应报缺失，不重建未知默认输入，不伪造通过。
