# Phase0已有结论与停止记录（2026-12-03）

**状态：按用户要求停止全部测速，整理已有结论后结束本次工作。Phase0尚未完成性能验收，不标记为整体通过。** 本文记录已有实现、正确性、固定场景统计和测量停止依据；不代表性能通过、发布批准或活动运行时替换。不再补测，不重新采集已有统计。

## 当前结论

- 完整`run1519_r11`场景的19类物品/宝石、54个顶层实例及2个已占用宝石槽，已实现A逐帧、B1帧网格DES、B2连续时间三模式。未删减库存、几何、物品顺序或socket。这里的“已实现”仅指该闭合场景，不能写成全游戏支持。
- 最终有效统计包含三个**真实物理健康输入**：170/170、136/204、204/136。每层32768固定种子、四个backend，共393216个主cell；1536个emit审计、384个重复证明完成。
- 新B1通过本固定实验统计前置：318个区间全部`equivalent`。原B2未准入：280个等价、20个`outside_tolerance`、18个`inconclusive`。总体`statistical_equivalence=false`由B2未通过引起，不能把整份报告改称全部通过。
- A/v063、A/B1、日志开销及视觉成本没有取得合格的完整收益证据。统计采集的CPU/wall是资源消耗，包含观察、桥接、写入、核验与监督，**不能拿来计算算法加速比**。
- 现有证据不支持进入路线A的全量AST建设，也不支持部署B1；当前B2因统计门禁未通过不准入。A/B1的性能仍属未判定，不能把测量停止写成算法性能否决。训练端、活动DLL和发布产物未替换。

依据：[源码准入收据](../output/_v1110/native_perf50/stage0_impl_finite_20261203/root_source_acceptance.json)、[原三模式收据](../output/_v1110/native_perf50/stage0_impl_finite_20261203/full_modes_v1/receipt.json)、[最终统计审计](../output/_v1110/native_perf50/stage0_impl_finite_20261203/statistics_transport_v2/final_audit.json)、[完整区间报告](../output/_v1110/native_perf50/stage0_impl_finite_20261203/statistics_transport_v2/statistical_analysis.json)。

## 实际backend身份

不能把本轮称作“同一个新DLL的三模式对照”。本轮按backend分别绑定实际DLL与mode：

| Backend | Mode | 实际DLL SHA256 | 用途 |
| --- | ---: | --- | --- |
| v063 | 原公开C API | `3539cf4415f7f96053a3635417354801e5e9076b77a8cf67c92149bbc66920a5` | 原库参考，启用辅助debug事件观察 |
| A | 0 | `97e097cb9776cd914fad8f10539e950d5b4437b3a4cf979185e19e5b119b95ac` | 原97e逐帧实现 |
| B1 | 1 | `97dbaa2cb2ce844f7bcfd219df128ed46685fef472afe4150fb9bc8115e044ef` | 隔离overlay，修复FrameGrid业务Activate准备时钟 |
| B2 | 2 | `97e097cb9776cd914fad8f10539e950d5b4437b3a4cf979185e19e5b119b95ac` | 原97e连续时间比较器 |

实际加载路径、模块哈希和门禁引用分别见[backend模块](../output/_v1110/native_perf50/stage0_impl_finite_20261203/statistics_transport_v2/backend_modules.json)、[原库/桥接模块](../output/_v1110/native_perf50/stage0_impl_finite_20261203/statistics_transport_v2/loaded_modules.json)、[候选门禁清单](../output/_v1110/native_perf50/stage0_impl_finite_20261203/transport_round_candidate_gates.json)。实验候选均为隔离产物；训练端与活动DLL保持不变。

## 有限业务数合同与可观察边界

用户修订后的Phase0合同是受支持范围内的有限业务数。入口拒绝NaN/Inf、超出支持范围的参数及坏状态；拒绝路径不继续抽数，不用近似或NaN回退掩盖差异。不是任意IEEE输入、所有Variant类型或所有公开setter的通用移植。

RNG适配层的明确范围包括scalar绝对值不超过`1e6`、bias绝对值不超过1、BalancedRng状态的有限幅值/计数约束及最小balancedness。具体入口约束以[rng.hpp](../native_sim_cpp/stage0/rng.hpp)为准；不能把“有限数”理解为支持所有有限double。边界内一次运算可略越状态入口上限，下一次受检调用会显式拒绝。

[finite RNG实际收据](../output/_v1110/native_perf50/stage0_impl_finite_20261203/finite_rng_fault/receipt.json)记录575175次有限数比较和112次拒绝检查通过，范围为默认FP控制、关闭trace的RNG夹具，**不是完整战斗或全IEEE等价证明**。[finite入口收据](../output/_v1110/native_perf50/stage0_impl_finite_20261203/finite_entry/receipt.json)另行保留。早期NaN payload反例与夹具异常未被删除或改成通过，见[原执行](../output/_v1110/native_perf50/stage0_20261203/rng_test/execution.json)、[原反例边界核验](../output/_v1110/native_perf50/stage0_20261203/rng_test_safety_repair/failure_boundary_verified.json)。

观察合同须保持以下区分：

- 主统计的`events_enabled=false`指候选compact输出关闭。原3539库为取得逻辑指标而开启debug事件及item/gem origin观察，不能宣称原库无辅助观察开销。
- 原3539公开C API不导出每局私有RNG/FP终态。指定前缀的独立隔离诊断覆盖32个种子×3健康层、96case/384验证battle，比较公开400B/事件及诊断twin六阶段RNG/FP、A终态；其范围见[独立诊断收据](../output/_v1110/native_perf50/stage0_impl_finite_20261203/oracle_state_repeat/receipt.json)。它不是全N原库私有状态证明，也不等于公开API导出了这些状态。
- 候选A/B观察结构保存27项原始f64指标、两流状态及MXCSR等字段。主数据中候选逻辑digest是非加密u64，不应冒称每局完整事件SHA256；指定prefix/emit审计另保存真实完整流证明。
- 原库保存全部400B原文。复用的旧A镜像结果SHA可与原库400B及原逐局memcmp门禁核对；旧B2的prefix之外只有已认证producer的400B结果SHA、216B指标与暴露状态，不能宣称重新构造并重验了所有B2完整400B原文。
- 全N的A/v063门禁核对400B结果与27项指标；完整事件和私有状态对照仍按前置夹具/指定prefix的实际覆盖范围报告，不扩成全N事件或私有状态等价。

## 两项修正与证据链

### 健康输入运输

旧`variant_jobs`只在lineup写`health_override`，而原`sim.pack_side`消费`health`/角色stats。旧统计的两个非镜像标签实际也是170/170，因此它们的**全部模式**均标为`invalid_input_transport`，不按结果好坏挑选，不作136/204、204/136或额外独立样本。

修正适配器在真实`PackedSide`上写入健康值，逐位断言仅8个health字节改变，item/cell/group/order backing bytes保持不变，并核对ROOT原训练packed描述的其余字段。实际输入及三个不同物理SHA见[physical_inputs.json](../output/_v1110/native_perf50/stage0_impl_finite_20261203/statistics_transport_v2/physical_inputs.json)。原权威健康/种子对照见[A长调用512门禁](../output/_v1110/native_perf50/stage0_impl_finite_20261203/A_longcall_correctness/receipt.json)及其[输入计划](../output/_v1110/native_perf50/stage0_impl_finite_20261203/A_longcall_correctness/plan.json)；本轮首256局与对应完整400B blob校验，不增加MonteCarlo种子。

旧完整报告仍保留：[旧最终审计](../output/_v1110/native_perf50/stage0_impl_finite_20261203/statistics_completion_v2/final_audit.json)、[旧区间](../output/_v1110/native_perf50/stage0_impl_finite_20261203/statistics_completion_v2/statistical_analysis.json)。其真实170/170镜像可按backend身份复用；旧B1镜像失败不充作新B1结果，原B2镜像负面结果继续保留并复用。

### B1准备151帧

原A的业务Activate延迟每帧执行f32减法，以严格`left < 0`到期。旧B1把它改成绝对deadline的inclusive量化，准备阶段150帧，A/v063为151帧。原B1结束帧CDF失败是真实旧候选结果，不能通过结果端加1、删除指标或放宽0.05容差消解。

新隔离overlay恢复FrameGrid训练Activate的原f32递减/strict-negative准备合同；没有修改统计阈值。证据分层为[195项原队列对照](../output/_v1110/native_perf50/stage0_impl_finite_20261203/kernel_startup151_v1/startup_fixture.json)、[132实际模式/on-off验证](../output/_v1110/native_perf50/stage0_impl_finite_20261203/startup151_modes_v1/receipt.json)、[6144真实局前置核验](../output/_v1110/native_perf50/stage0_impl_finite_20261203/startup151_preflight/receipt.json)。实际DLL、overlay与所有额外raw/plan引用均由本轮候选门禁清单绑定。

## 最终有效统计与复用计数

统计规格、固定种子、27指标、容差、功效解释、多重指标分配及原`evaluate`均未修改，见[原科学计划](validation/native_stage0_statistical_plan_20261203.json)。均值/win区间采用原声明的大样本近似；CDF采用原DKW合同；固定SHA种子表不构成IID或无偏性的数学证明。区间必须严格落在容差内，含零但跨容差不算等价。

| 项目 | 数量/结论 |
| --- | --- |
| 三真实健康层×四backend×32768种子 | 393216个主cell |
| 导入主cell | 142516＝98304有效旧镜像＋44212正确健康v063前缀 |
| v2新增主cell | 250700 |
| emit审计 | 1536＝256复用＋1280新增 |
| 重复证明 | 384＝160导入（96＋64）＋224新增 |
| 唯一逻辑证据总量 | 395136＝主cell＋审计＋重复；证明不是额外MonteCarlo样本 |
| 修正轮已确认原生调用 | 296480；其中v2新增252204次 |
| 修正轮物理调用上界 | 296481，含v1中止时最多1次未确认串行调用 |
| B1 mode1，新97dbaa | 318/318区间等价，统计前置通过 |
| B2 mode2，原97e | 280等价、20超界、18不确定，统计未准入 |
| 机制覆盖 | `coverage_complete=true`，`unhit_required_mechanisms=[]`；仅限本固定库存与指标 |

依据：[导入区间与来源](../output/_v1110/native_perf50/stage0_impl_finite_20261203/statistics_transport_v2/import_manifest.json)、[完成计数](../output/_v1110/native_perf50/stage0_impl_finite_20261203/statistics_transport_v2/worker_complete.json)、[最终统计审计](../output/_v1110/native_perf50/stage0_impl_finite_20261203/statistics_transport_v2/final_audit.json)。

本修正轮累计采集CPU **686.46875秒**、wall **672.0778045秒**，包含v1及freeze；独立分析CPU **49.6875秒**、wall **49.2193375秒**。采集1500秒、分析180秒门禁均完成，无resource stop。所有保留统计scope合计约1.873GB，未超过2.5GiB合同。这些数字仅用于资源核验，不是速度收益。见[采集执行](../output/_v1110/native_perf50/stage0_impl_finite_20261203/statistics_transport_v2/completion_execution.json)、[分析执行](../output/_v1110/native_perf50/stage0_impl_finite_20261203/statistics_transport_v2/analysis_execution.json)。

## 保留的失败历史

| 原scope/事件 | 保留证据与解释 |
| --- | --- |
| 原900秒统计资源停止 | [execution](../output/_v1110/native_perf50/stage0_impl_finite_20261203/statistics_fixed_v2/collection_execution.json)。当时参考矩阵未完成，无B统计/CI；不能写成算法否决或原900秒通过。 |
| completion v1 guard读取协议失败 | [execution](../output/_v1110/native_perf50/stage0_impl_finite_20261203/statistics_completion_v1/completion_execution.json)。零新原生调用/主行；后续独立版本修协议，旧文件不改。 |
| 旧健康标签错误、旧B1失败 | 旧完整报告继续保留。错误两层不算有效健康覆盖；真实旧B1镜像失败仍有效，新候选须重新准入。 |
| transport v1未来未定义名缺陷 | ROOT在A/B采集前停止identified worker，见[外部停止收据](../output/_v1110/native_perf50/stage0_impl_finite_20261203/transport_v1_known_producer_bug_stop.json)。正确健康参考前缀逐行核验后续采，未重跑已成功cell；v2增加真实成对文件读取测试与全文件F821检查。 |
| A_timing的A/A门禁失败 | [receipt](../output/_v1110/native_perf50/stage0_impl_finite_20261203/A_timing/receipt.json)，`stopped_AA_envelope`。 |
| A_longcall_timing的A/A门禁失败 | [receipt](../output/_v1110/native_perf50/stage0_impl_finite_20261203/A_longcall_timing/receipt.json)，`stopped_AA_envelope`。 |
| A_strict_timing的A/A门禁失败 | [receipt](../output/_v1110/native_perf50/stage0_impl_finite_20261203/A_strict_timing/receipt.json)，`stopped_AA_envelope`。 |
| A_native_timer执行中断 | [receipt](../output/_v1110/native_perf50/stage0_impl_finite_20261203/A_native_timer/receipt.json)，`aborted_incomplete_calibration`；82个完整计时arm，无AB。一次17.142秒的工具测试违反正式计时隔离，ROOT停止已识别的自有worker，未把中断写成校准通过。 |

三个已完成A/A的scope是测量自校准未过，不能把其样本合并、挑选为可信A/B收益，也不能据此宣称算法已被否决。全部旧收据和原始结果保留。

按用户复用已有证据的要求，中断的原生计时按客观暴露时间筛分：[复用审计](../output/_v1110/native_perf50/stage0_impl_finite_20261203/A_native_timer_reuse_audit.json)绑定宿主原始命令时间戳。前两个完整进程对的48个arm均在测试开始前结束，可保留196608局实际计量；第三对可能受干扰、第四对不完整，不纳入验收。筛分先于成本/区间审查，不按性能结果选择。旧scope保持中断状态，新的续接须保留原阈值、补足12个进程对并增加对中断间隔的检查；此时仍未得出A/A或A/B结论。

随后先冻结[续接执行计划](../output/_v1110/native_perf50/stage0_impl_finite_20261203/A_native_timer_resume_plan.json)，再由ROOT首次分析这两对成本。[续接准入检查](../output/_v1110/native_perf50/stage0_impl_finite_20261203/A_native32x128_resume_v1_precheck.json)未通过预先固定的逐对CPU1.5%/wall2%条件：204/136第一对偏差CPU约-7.03%、wall约-10.30%。因此按固定AND条件提前停止，不补后10对的983040局；未产生新原生调用或AB样本。它不是完成的12对AA，也不是A的算法性能否决。两对原数据仍保留，未选掉坏点后继续采样；原消费928.046875秒CPU/1064.0192277秒wall及预检消费均单列记录。

B1正式范围已在首次查看旧成本前预先规定：优先整块复用合格的完整Aoff控制；没有合格控制时只能显式选择一次独立的B1控制，不能静默回退或反复重试。当前显式选择`--fresh-aoff-b1-only`，仅服务Aoff/B1日志对照，不用于挽救A/v063门禁或翻转任何旧scope结论。B2继续因统计未准入而不采收益样本。

B1独立计时先运行Aoff参考控制。第一会话6对/144个正式窗口完成后，[固定必要条件检查](../output/_v1110/native_perf50/stage0_impl_finite_20261203/B1_fixed_session_screen_result_v2.json)复用原计划的会话中位偏差上限（CPU1.5%、wall2%）：170/170为CPU-2.1710%、wall-5.2691%，204/136为CPU-1.7241%、wall-7.5328%，已有4个必要条件失败。后半会话不能修复这个AND条件，因此停止无效采样，见[已核身份的停止记录](../output/_v1110/native_perf50/stage0_impl_finite_20261203/B1_fixed_session_futility_stop.json)。原[执行收据](../output/_v1110/native_perf50/stage0_impl_finite_20261203/B1_native_timer/receipt.json)保持`incomplete`，14个已登记worker全部退休、活动数0，CPU2048.53125秒、wall3133.6359356秒。没有把半组写成完整12对AA，也没有进入B1off/on或AB收益采样；这不是B1算法性能否决。检查只用既有原始数据，不增加原生调用、不放宽原门槛。旧检查脚本在任何成本计算前因参照字段名错误退出，修正版使用实际权威摘要；旧脚本/计划均保留。

该scope已验证5352次真实128局公开调用、685056场战斗（42个worker预热窗口、18个全局预热窗口、144个正式Aoff控制窗口）。唯一在途窗口最多另含4096场，单列为未验证工作，物理调用上界对应689152场；不计为有效样本。B1off/on正式校准及AB均为0。独立复核确认CPU分项、进程退休、原始行和停止记录闭合。

## 性能与视觉成本：已停止，未完成验收

以下项目**未完成，按用户要求不再补测**。原有门槛、失败记录及未完成状态保留，不用事件数、少跑帧数、预热时钟或统计采集耗时换算收益。没有可靠数据的项目明确记为未判定。

已停止的A测量依据[原生计时计划](../output/_v1110/native_perf50/stage0_impl_finite_20261203/A_native_timer_plan.json)：每窗口在C ABI机械层中真实调用32次128局公开接口，保留4096个完整结果；没有把生产接口改为单次4096局，也没有缓存装配或战斗结果。[24576局实际验证](../output/_v1110/native_perf50/stage0_impl_finite_20261203/A_aggregate_correctness/receipt.json)已对所有输出逐字节核对，且不计为收益样本。长窗口降低15.625ms观测阶梯的相对占比，仍须独立通过原A/A包络；周期负偏或外部噪声不能据此解释掉。原计划统计单位为12个进程对，每标签/变体/进程对实际16384局，插值宏和为8192局等价成本；未完成的执行不冒称具有12对区间。

| 项目 | 170/170 | 136/204 | 204/136 | 原始收据/最终结论 |
| --- | --- | --- | --- | --- |
| A/v063正式A/A校准 | 未完成 | 未完成 | 未完成 | 原生计时中断，续接准入检查停止；不补采无可能通过固定条件的后10对 |
| A/v063正式端到端CPU倍率与CI | 无合格AB | 无合格AB | 无合格AB | 不评估2.5×或3×，不能用正确性/统计采集耗时替代 |
| A/v063正式wall倍率与CI | 无合格AB | 无合格AB | 无合格AB | 不据测量失败否定算法，亦不据此准入路线A |
| A/B1日志开启的CPU/wall倍率与CI | 无合格AB | 无合格AB | 无合格AB | Aoff参考控制的原必要条件失败，停止采样；未评估原最低增量收益1.20 |
| B1日志on/off成本及区间 | 未采收益 | 未采收益 | 未采收益 | 前置参考控制未通过，未评估原开销上界10%；语义损耗容差仍为0 |
| 视觉/视觉RNG分项正式成本 | 未判定 | 未判定 | 未判定 | 用户要求停止时仍在预热，正式窗口为0，无视觉成本结论 |
| B2正式性能 | 统计未准入 | 统计未准入 | 统计未准入 | 当前B2不据此进入收益验收 |

视觉路径的功能性夹具见[visual probe正确性](../output/_v1110/native_perf50/stage0_impl_finite_20261203/visual_probe_correctness/receipt.json)、[aggregate正确性](../output/_v1110/native_perf50/stage0_impl_finite_20261203/visual_aggregate_correctness/receipt.json)。它们不证明视觉成本或加速收益，也不能不核对身份就替代当前A/B1正式计量。

B1的[实际aggregate正确性门禁](../output/_v1110/native_perf50/stage0_impl_finite_20261203/B1_aggregate_correctness_v2/receipt.json)另完成三健康层×`A_off/B1_off/B1_on`共9窗口、36864局、288次真实128局公开调用：所有400B结果逐字节匹配既有样本，每窗口32次日志摘要/字节数/事件数一致，关闭日志归零。参考字节与compact流直接复用已认证统计prefix，未重跑统计。此检查CPU119.734375秒、wall180.8671953秒仅为资源记录，ROI样本为0。旧v1检查工具因报告schema不匹配在任何新原生调用前退出，新v2直接核验实际统计格式，没有改写旧工具或统计报告。

视觉计时在用户要求停止时仍处于第一对进程预热，正式AA/AB窗口均为0，见[用户停止记录](../output/_v1110/native_perf50/stage0_impl_finite_20261203/visual_user_requested_stop.json)。原[收据](../output/_v1110/native_perf50/stage0_impl_finite_20261203/visual_native_timer/receipt.json)保持`aborted_incomplete_calibration`：12个请求、11个已验证回复，2个worker已退休、活动数0，CPU72.9375秒、wall88.6175664秒。停止原因是用户指令，不是视觉AA失败；预热和正确性时钟均不转成视觉收益证据。

## 验收边界

实现与最终验收由Codex主代理负责。源码、统计边界和计时工具由当前宿主的Codex子代理按互不重叠职责复核，主代理另行阅读关键实现并统一执行所有原生实验；本轮没有Gemini独立审查，不以另一模型已经复核作背书。正式B1/视觉计时前，所有子代理已停止，期间仅保留主代理的轻量文本工作和进度读取。

本轮支持的结论是：**指定完整19类库存、三真实健康层、固定32768种子与原统计假设下，新B1满足冻结统计前置，当前B2不满足。** 不是519物品支持、500阵容覆盖、任意几何/宠物/重入输入覆盖、全N私有状态证明或无偏性证明。

最终保留`phase0_accepted=false`、`timing_gate_evaluated=false`。本次按用户要求结束，缺失的性能结论不再补测；原Phase0目标不记为达成。实现和证据可保留供后续明确授权的工作复用，不能据此宣称整体Phase0通过。旧失败、旧规划、统计门槛、发布依赖及全部原始收据保持原样。
