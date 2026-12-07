# Phase1 会话交接（2026-12-05，暂停现场）

本文由用户明确要求编写，用于把当前工作交给另一个会话。它是本次暂停的现场快照，不替代规划、计划或原始收据。**当前会话已暂停；不要把本文件当成授权当前会话继续优化。** 新会话在用户指示接续后，按下述顺序继续。

## 1. 用户授权、范围与停止位置

- 最新有效任务是：**仅完成 Phase1，按 Wave 实现和验收，然后进行比对测速并汇报中位数、最小值和最大值。** 不执行 Phase2A，不改训练端结构。
- 用户强调复用身份和适用范围一致的既有数据，避免反复全扫、重编、重跑旧矩阵；曾要求提高工作效率，但没有允许降低正确性或最终验收门槛。
- 本次最新指令是“暂停一下手中的工作，写一份交接文件，由我交给另一个会话继续”。本次只核实现场、暂停目标并编写交接，没有启动新的 Native 实验或改动实现。
- Goal API 的旧目标文字仍包含 Phase1+Phase2A，且已设为 `paused`。**这段旧文字不是当前范围授权。** `wave2/plan.json.execution_efficiency_policy.scope_authority` 已记录 Phase1 截止要求。新会话建立准确的新目标时，写成 Phase1＋最终比对测速，不能沿用旧范围自动进入 Phase2A。
- 暂停检查时，没有 `python/python3/g++/cc1plus/lto1` 实验进程；三个子代理均已完成，没有活动写入。不要尝试恢复旧会话的 exec session ID。

## 2. 先读哪些文件

工作目录：`D:\文件资料\学习\自动背包AI`，PowerShell。

1. 根目录 `AGENTS.md`／用户提供的项目规范。
2. `docs/native_simulator_workflow.md`。
3. `docs/C++模拟器优化经验总结.md`。
4. `docs/C++模拟器Track3修订路径规划_2026-12-03.md`，实际标题为 2026-12-04 Phase1/2 细化版，重点读 Phase1 与防偏约束。
5. 当前执行规则：`output/_v1110/static_v1/wave2/plan.json`。
6. 当前已验收事实：`output/_v1110/static_v1/wave2/gate.json::latest_candidate_semantics`。

Phase0/0.5 已有资产直接复用；不要从旧 Stage0 日报重新开始。Phase1 的完成条件仍包括全量 2604 严格逐事件验收、状态/RNG/FP 合同、独立反例审查，以及正式 PGO/LTO Tier2 对照。Wave 的目标物品数是规划分组，不等于当前局部生成统计已经完成了某个 Wave。

## 3. 最重要的三层状态

| 层次 | 暂停时事实 | 可以声称什么 |
|---|---|---|
| 最近已通过局部战斗验收 | **392 类规则，415 canonical＋28 directed**，同一个 392 DLL | 局部语义通过；不是全量2604或Phase1完成 |
| 后续冻结候选 | **402 类规则，542 eligible canonical**；DLL 编译成功 | 仅编译成功；**尚未开始该 DLL 的 canonical/directed 战斗验收** |
| 再下一包工作区源码 | Character 薄桥、三元表达式、角色 Inventory 别名等 | 部分纯测试和源码审查通过；**没有进入402 DLL，没有整包生成或 Native 验收** |

`gate.next_source_package` 暂停时仍写着“Source integration;not generated/native admitted”，落后于402已编译事实。**不要把更新台账当成重建候选的理由。** 先用本文件的 SHA 与构建收据核对，再更新该字段。`gate.current_batch.added_body_ids` 也保留了更早369包的增量列表，应看对应 generation/source acceptance 的实际集合，而非据此猜392新增内容。

## 4. 已验收的392候选：直接复用

目录前缀记为 `W=output/_v1110/static_v1/wave2`。

- DLL：`W/artifacts/kernel-a062a6c52fca541e-attempt1.dll`
- SHA256：`c15a0a98da18c6c595b68b8969ce7c3409cf22bbdc695b80d2a7a84213343c6c`
- 生成报告：`W/artifacts/scan_shared_predicates.json`，同名前缀 `.hpp/.inc`。
- 生成器源码包：`W/artifacts/generator_shared_predicates.sources.zip`
- 包 SHA256：`539b142f9edbaa5e0473f37646cf78999822b4e50125c7118c1229d3cfe97607`
- 当时主合同 SHA：`4bc355a02b6115629649813cfe39c3629ad151d681cb98e30bca83b15300a571`
- 输入 jobs：`W/artifacts/corpus392_jobs.json`，SHA `006bab73770a9dd3bef4fab14318705ba25e325607e2a470782f1be7c4597e1e`。

原始收据：

- `W/artifacts/canonical392_1/summary.json`：415/415（412非空＋3空），400B结果、严格物品/宝石归因、六阶段RNG/FP及共同装配观察通过；370参考缓存命中＋45新增。诊断流程墙钟1152.9126秒，逐case记录墙钟合计155.0474秒；**两者均不是正式内核测速**。
- `W/artifacts/directed392_1/summary.json`：旧25项通过，新3项因输入 activation_index 无效返回 `-123`。保留这份失败，不可改写成28全通过。
- `W/artifacts/directed392_order_fixed/summary.json`：修复输入准备后新3/3通过，同392 DLL。因此28通过由两份收据组合，不是旧失败报告单独通过。
- `W/artifacts/directed392_mechanism_hits.json`：Spin gainsStack 真/假与 Bow 双触发的实际命中证据；两个同 hit parent 的 usedSpike 事件证明 count2。私有 bonusDmg 没有直接观察，不能扩写。
- gate 中 `source392_acceptance/canonical392_acceptance/directed392_acceptance` 有接线。

392包新增相对369的23类：`[19,48,60,61,69,122,130,151,211,255,286,325,330,349,392,399,423,426,427,434,458,463,492]`；无旧类丢失。

其变更包含：原始 gainsStack 的数值/Bool标签保留、仅9个已证明 Native 真值消费者的独立 Bool 派发表；三种 Bow 的精确 Source 整数foreach；9个共享标量薄桥；已证明内部域的 EventBus/stack_metric 冗余删除，以及只供旧后端使用的参数槽迁移。相应纯检查与 runtime82/event_bus418/buff740 已通过；不重复做未变底座测试。

## 5. 402候选：现成DLL待验收，不要重编

暂停时重新计算的身份：

| 产物 | 路径 | SHA256 |
|---|---|---|
| DLL，52,133,387B | `W/artifacts/kernel-7cc74172902ffd6c-attempt1.dll` | `2e3cd1a65e6016e46c4bbe31c0a791bed48c075b0f5df8ebb2dfda101307524a` |
| Native构建源码闭包 | `W/artifacts/kernel-7cc74172902ffd6c-attempt1.sources.zip` | `aec8e662d6a6d42cb2f0470f7b4b70407bd09744ae5aece4b1dc38a84fe35b4b` |
| 生成器源码包，791,034B | `W/artifacts/generator_collections_preparation.sources.zip` | `21bd78547e18cba04e4b8d11935eb38be36cebca6d5bf0e160db866b7e78bd93` |
| 全类报告 | `W/artifacts/scan_collections_preparation.json` | `e0e8b51189e5f8ae4528d828d7b2440f85db836f752daa41e7c986174aae9fc3` |
| 已准备jobs | `W/artifacts/corpus402_jobs.json` | `c5067af020551c1a3fd129c119ffed79396fbead3dd7873d812b472fbf4ee904` |

报告同名前缀 `.hpp/.inc` 已在构建前复制到生成器 `rules.hpp/scalar_rules.inc`。报告当时主合同 SHA：`9ad38d49f7ccda1daaccbff0e3b08cb9cf2035cf4c05cf02581226b4fa990f8d`。402相对392新增 `[31,72,148,191,238,246,313,327,389,475]`，无392丢失；可完整运行原2604中的542场，比415多127场。原始 `run1519_r11` 的19类闭包至此首次可走本轮生成后端，关键是Toad补齐。

402主要机制及已完成的局部证据：

1. **DescriptorArray/Set**：独立不透明类型，复用数组存储编码descriptor，不暴露为IntArray/通用Map；保留Null、fresh header、共享别名、重复和顺序、full/placeholder差异。仅放行实际King246和Bagtacular31的Source字段/读写。组件1303项及6纯测试通过，同宿主独立源码审查无阻断。
2. **精确准备阶段裁剪**：`exact_preparation_projection.py` 仅绑定Shaman389、Echo148、Pest313的已核Source节点；保留实际随机洗牌、药水、两次活索引等业务。6纯测试通过；不是通用DCE或“视觉都删掉”。
3. **ItemArray.pop_back**：原有Null/空返回typed no_entity；非空减length后读tail，保持别名/捕获tail，不额外清物理尾槽。typed_arrays组件2126通过。
4. **ItemIndexDict/ItemBoolDict**：有序真实Entity键，Null与stack Int origin不能混同；`asIndexDict` 保留fresh对象、重复键末次index和首次key顺序。仅Source绑定的4字段、5类物品 `[72,191,238,327,475]` 及精确origin membership。typed_dicts3227、dict_runtime82、6项新纯测试通过。

重要语义：Toad使用全局 gained/used 计数，经 `event.origin` 成员资格判断后累积；**不是每origin计数Map**。Bagtacular.canAffect_global不是实际CABI外部热调用者，不要凭函数存在给引擎编造强制全局表。集合冷API `getRelatedItems` 仍未全面放行。

这些组件/纯测试不等于402实局通过。验收时仍需匹配新DLL检查受影响边界，不能把392旧收据转写给402。

## 6. 验证工作流优化：已落地，但有一个明确待修项

写入文件只有：`tools/_cpp_verify_events.py`、`tools/tests/test_cpp_verify_assembly.py`。原负责人review_track3已完成退出。

暂停时文件SHA：

- runner：`2bc2975d2cdfa73ec1059d7d63c3bedd1bbd1317c600462e51baab9d00c62c48`
- tests：`1b3a3331a0f043e9c8bf0ee27ab823307f6c2fa197d11834374f846c370effc9`

已做：同case复用 `validate_assembly_cache` 已验证的参考rows/差异/摘要，避免马上重复canonical和witness计算；候选仍新读并完整比较。不新增worker或框架。20纯测试通过，3份真实旧缓存（4038/24636/5220行）离线全验证通过，原字节未变，没有Native调用。

旧缓存兼容是**精确身份白名单**，不是忽略工具版本：

- `ASSEMBLY_PRIOR_COMPARISON_READER`：锁定旧6维reader身份，其中旧 comparison 是 `9cd7db8372149f5f2e08d35e1fe7f0fb880a8ba152e7db25d107504aa9324461`。
- `ASSEMBLY_LOCAL_REUSE_COMPARISON_SHA256`：当前写为 `96718963a519932326cccfcd76f79aea94757767ccc5893a4322845b5a23b7af`。
- `assembly_prior_comparison_binding` 仅在全部当前身份精确匹配时查确定性旧路径，再完整重验旧source/raw/certificate/witness；其他reader变化不能继承。

**尚未修复、应优先处理的具体问题**：root审查发现 `assembly_reader_identity()` 的comparison指纹包含上述helper函数AST，但没有包含该helper所读的 **`ASSEMBLY_PRIOR_COMPARISON_READER` 常量值AST**。暂停前曾请求补上，但现场确认runner仍是上述SHA，代码525–537行的 `cache_policy` 仍只选函数，故不能当已完成。

建议最小修复：把旧6维白名单赋值节点AST并入comparison/cache_policy身份；**不要把当前自身comparison stamp值放进去形成循环哈希**。重算当前comparison与stamp，保持旧9cd身份不变。补“改白名单常量会改变身份/不能继承兼容”的负向纯测试，运行该文件必要测试；选一份旧缓存重验即可，不必重验3份或重新Native生成参考。完成后冻结，再开始402 canonical，避免运行中改验证器。

默认三项原始fixture producer `prepare_cpp_fixture/fixture_options/run_cpp_fixture` 没有为了此复用改写；继续保持已有输入缓存身份，不要把415份参考变成无必要原生重跑。

### storage定向输入修复已完成

`apply_directed_packed_overrides` 在storage改变placed集合后，以原placed输入身份把原compact activation_order过滤/映射到新compact indices，保留顺序、部分/重复项和另一侧；保持ctypes数组生命周期。新两项纯测试已通过，旧25夹具没有storage override，默认路径未变。Native入口校验没有降低。

- 旧28夹具：`W/artifacts/directed_wave2_shared_predicates.json`，SHA `5755669303d4e7ac659e2e32198cda7cf15155444b09ea4a79734857a4b0f8ee`，保留失败证据。
- 正确新3夹具：`W/artifacts/directed_wave2_shared_predicates_valid_order.json`。
- 旧25夹具：`W/artifacts/directed_wave2_context_fedora_egg.json`。

下一DLL可用修复后的同一准备逻辑构造组合28项；先核actual packed身份，不要仅凭描述相同声称输入相同。不要重复392已经通过的25项只为了刷新状态。

## 7. 402之后的未冻结源码包

源码目录记为 `G=native_sim_cpp/static_v1/generator`。这些修改在402构建源码封存之后发生，当前工作区不等于402的源码身份。

### 7.1 三元表达式

- `G/typed_pass.py` SHA `57041a19a1e126545d51853e0a903988e6e8f2075a59ec4380c7c237d029eb27`。
- `G/test_ternary_lowering.py` 新增7纯测试通过。
- 仅两支同一numeric类型或已明确identity类型；先求条件，只执行被选分支的ANF，保留raw tag；Origin事实合取。混合int/float/bool、Null join、容器、String、Origin/Num、InventoryRef仍拒绝，不利用C++ `?:` 偷做promotion。
- root在 `state_layout.py::prove_ready.expression` 增加三元分支assigned交集/listeners并集处理；该文件SHA `44aed1cd39077782fe8effc72a8934ff7c772aec436ff711064377e66e7b8ca6`。
- root合跑4共享薄桥＋7ternary共11纯项通过。472的声音方法已闭合，395/472整类尚有接口/容器等阻断，没有声称整体闭合。

### 7.2 Character薄桥

文件：`G/shared_scalar_tail_atoms.inc` 与同名前缀 `_contract.json`，同步合入 `G/host_contract.json`。

- `changeEffectDamageFactor`：原amount依Source顺序作用Float槽2、98；保留每次as_float。
- `changeAllDebuffsReflectChance`：108..110依序加原tag。
- qualified `CoreItem.giveCritTokens`：先实际虚派发character，再在实际Character Int字段赋值边界转换，不能提前Int(amount)。
- `loseSpikes/loseEmpower`：复用实际shared Buff lose，保留item/event/parent；Null character先返回，再按Character.loseStacks注解转Int；不是伪造事件。
- 同宿主独立审查发现emits_signals前缀缺失，会漏ready同步回调检查。root已在Main和fragment修为 **`character_spikes_changed` / `character_empower_changed`**，尚未进Native包。审查其余Source/CPP顺序无阻断。
- 快照循环省略基于当前封闭域中实际CoreCombatLog、CoreHooks、CoreItem/Gem.character、DamageSource.hasType的调用闭包；依赖Source绑定已写入合同。Gem.character在sh10，CoreConst.getDebuffs实际sf_getDebuffs在sh06，不能凭记忆猜shard。

旧定向生成报告 `W/artifacts/target_character_scalar_tail.json` 选择 `[139,235,269,272,410,440]`，当时闭合 `[139,235,269,410]`；之后才补loseEmpower。下一次用新文件名核当前状态，不覆盖旧报告。272仍有multiplyBuffsLimit等阻断，440可能已解除或暴露下一个阻断。

### 7.3 最后一次已落盘的Inventory别名/冷却getter

暂停核实Main与fragment中确实存在：

- `character::inventory` 与 `character::INVENTORY`，都是真实CoreCharacter对象字段alias；`_init` 建Grid并令INVENTORY=inventory，**不是枚举常量**。
- 新C++ `rule_character_inventory_ref(target)`，以side标识真实单Grid，Null为−1。
- `item::isCooldownActive` →真实item的cooldown_active，Source只有CoreItem定义，无override；Null仍由实际require拒绝。

InventoryRef定义在 `services_ref.hpp`，本来只承载side；普通 `rule_item_inventory` 对未placed/socketGem可返回Null。**尚未批准或实现InventoryRef三元合流。** 若下一步为395的 `inventory if placed else ctx.player.INVENTORY` 放行，应只允许同类型copy transport，不能顺带开放通用identity/equality、Null join或其他view；先核实际Source和表示合同。

暂停时当前文件SHA：

| 文件 | SHA256 |
|---|---|
| `G/host_contract.json` | `9a77aa3dbbd836b62eceb16b36a7486ceaa3526b1745108e71693c9cd7f7c787` |
| `G/shared_scalar_tail_atoms.inc` | `a53d88fe0cd59c36de43e4f4f15364ea8f95d2c4193612cda95a110c4578ef4f` |
| `G/shared_scalar_tail_atoms_contract.json` | `c308d7ae78d600effc055090797bd057e89eb4f82f8efe104c79f0e4abf42959` |
| `G/compile_rules.py` | `50b5aa21fc10c9b0f42a895863a3dc31b5bce80575ef9beb42879048358bc051` |

以上最后两helper只有落盘和Source绑定确认，还没有新整包生成、编译、Native或新增专项测试证据。

## 8. 已完成的后续调查：不要重复从头查

### MagicRing（273/459）

review_track2只读完成，尚未实现。两类同Source，2/3effects、不同scale元数据。

- 非display owner1/3/7的ready RNG必须保留。每effect依次randi_range(0,3)、randi_range(101,110)，共4/6draw；即使随后saved覆盖，也不能省ready随机。
- wrapper placementEffects → addItem → gemready/setGem → savedEffects；n_effects>0才调用savedsetter，0保留随机。不能额外限定placement/saved等长或固定2/3条。
- sort清outermap、建立fresh buckets、顺序去重ringTypes，并在已placed时通知当前top items的onItemTypeChanged；不能只写最终effects。
- 建议最小表示：稳定effect record identity、共享effect-ref array、4bucket map存在位；clear后的旧bucket别名仍活，不跨callback保留易失element引用。
- 动态字符串栈键/scale键可在冷入口严格域验证后降为有限ParamKey；保留getP→Float乘→round顺序，不做热循环clamp。
- Block100没有stackToTypes项，返回Null不能当type0。stackToColor只声明未读；symbols/stones需精确Source证明，不是任意删容器许可。
- 原2604已有189场、341枚Ring（253Magic＋88Superior）、770 saved rows、10placement/26rows，域为trigger0..3/stack101..110，无Ring作gem。强夹具run948_r18：Superior idx17 saved `[(3,104),(1,101),(1,101)]`，placement `[(0,105),(1,105),(1,105)]`；Magic idx20 saved `[(0,101),(1,107)]`，placement `[(1,106),(3,102)]`。
- 对齐输入：`output/_v1110/native_hot_verify_host_phases_observed_base_current/align/lineups/oracle_run948_r18_player.json`，SHA `f4679afdb3db315b9d80cd764c9426107ae93797a13e636a7b419f6afe3b8ffe`。
- select_rule_backend仍拒绝未实现的Ring savedEffects消费，闭合前不要打开。MagicRing不是可随意归入极冷门白名单的项。

### 未读字段裁剪候选

只读调查发现Speak.petDescriptors、ChessBoard.blackPieces/whitePieces、Ring.symbols/stones有窄闭包机会；**没有实现通用dead-store框架**。Speak的49次Book lookup、Chess的12次lookup仍应保留，live chessMasterDescr不能删。Chess各子类的 `"White" in name` 仍写live pieceColor，不能当无效String。现有used_fields混读写，prove_ready不是不可观察性证明。不要为四个字段建设泛化反射/容器框架。

## 9. 建议接续顺序与可直接使用的命令

1. 用户授权接续后，建立Phase1截止的新目标，先读本文及当前计划；只核关键SHA，不复查全部旧历史。
2. 修复第6节明确的缓存常量指纹遗漏，纯测试并核旧缓存精确兼容。冻结验证器。
3. 核402 DLL/已准备jobs，补gate编译状态，然后**直接验证现成402 DLL**。不要为了补台账重编。
4. 402验证期间可并行做轻量Source工作和下包定向审查；原生实验始终串行。为新增机制准备有实际命中的必要定向夹具，不能用未命中/空fixture冒充覆盖。
5. 收口下一包现有薄桥/ternary/Inventory阻断，定向检查→统一冻结→一次全类生成→一次受管编译→匹配范围验收，避免每个方法都全扫。
6. 按剩余canonical缺失kind集合及机制复用价值排序，而非按出现次数猜覆盖增量；继续到Phase1全量及最终测量。不要启动Phase2A。

402 canonical命令（PowerShell；输出目录若已存在先检查它是否新会话已经执行，不能覆盖旧收据）：

```powershell
python output/_v1110/run_native_managed.py tools/_cpp_verify_events.py --native-only `
  --prepared-corpus-jobs output/_v1110/static_v1/wave2/artifacts/corpus402_jobs.json `
  --dll output/_v1110/static_v1/wave2/artifacts/kernel-7cc74172902ffd6c-attempt1.dll `
  --runtime-data backpack_native/gd_core_runtime.json `
  --reference-dll backpack_native/libgdcore.dll `
  --oracle-dll output/_v1110/native_perf50/stage0_20261203/oracle_build/diagnostic.dll `
  --assembly-reference-dll output/_v1110/static_v1/wave1/artifacts/assembly-oracle-34a94869dcf57808-attempt1.dll `
  --reference-cache output/_v1110/static_v1/references `
  --out output/_v1110/static_v1/wave2/artifacts/canonical402_1 `
  --strict-gem-origins --strict-item-origins --timeout 300
```

之后确有新包才构建：

```powershell
python output/_v1110/run_native_managed.py tools/build_native_runtime.py --cxx D:/mingw64/bin/g++.exe --static-library --scope output/_v1110/static_v1/wave2
```

生成入口 `G/compile_rules.py` 参数有 `--contract --report --header --scalar-host --scan-all`。先看现有命令/合同再执行；不要把当前未冻结Main当成402来源。构建器会写gate，构建运行期间不要同时编辑gate。

准备输入必须复用：`wave1/artifacts/all_prepared_jobs.json` 原10jobs；`wave1/artifacts/corpus39_selection.json`（24MB）已有2604的required_item_ids/job_index。按原始job编号过滤完整case，不能用过滤后的jobs列表位置当原始index，不能重新pack伪造同源。402jobs已做完，无需再准备。

## 10. 最终测速与质量边界

- 当前全量2604、Wave、Phase1、all_mutable_state、performance_acceptance均为false；本轮尚无正式性能样本。不要将415/542子集、生成耗时或验证墙钟当性能验收。
- 用户后来要求把比对测速集中到Phase1语义收口后；执行策略已写入plan。此前Wave短窗未做的项目应标“推迟”，不能标通过。
- 正式真实200 jobs：`output/_v1110/native_perf50/damage_domain_consumers_20261129/cached_real200_jobs.json`，SHA `a28563936c5f912c1d375843457362568941cd91d8c42020d785dd9dc19f1539`，binding `6fa822d05c75aa04da7269c349e0d257857fb786f7c6f3e82aa9fa58f407e5ca`。
- 按既有冻结协议12进程对、2时段各6、平衡ABBA/BAAB与创建顺序；先核CPU6/兄弟7拓扑及affinity，保留全部CPU/Wall/Cycles/吞吐样本、中位数、极值、样本数和不确定性。正式测量时暂停编译/原生诊断/其他重负载。
- 不恢复旧2.5×/3×一票否决；最终判断可信正净收益，lower CI>1并核CPU/Wall/Cycles。Phase0.5的倍率不能乘起来冒称本候选直接测得收益。
- 全静态519或规划许可的极少数极冷整局入口路由须如实区分；不能热路径动态回退，也不能用常见Ring绕过未实现工作。
- 没有可信净收益时如实报告，不以工程投入为部署依据。最终PGO/LTO DLL有自己的全量验收，普通DLL通过不能替代。

## 11. 基线、资源与保护清单

- HEAD：`240df3609112fa60152a41b350708ddc2ac3c441`（接续前只读核对）。
- 活动 `backpack_native/libgdcore.dll`：`3539cf4415f7f96053a3635417354801e5e9076b77a8cf67c92149bbc66920a5`。
- runtime raw：`850d14676efdc5b17f2fc0d8bcac2c1e4a7cf9b40c456ff48c6d9d082adfda4e`；normalized：`55bdd068cf3308547de78b45abbed4bf4f57e8253fbec82313a99578defa00ae`。
- 冻结714源码manifest：`docs/validation/native_1_1_10_source.json`，SHA `a8f01b877e0a546cd2e35f32b8b1b799eb312647d593966bbdda35de7aad8620`。
- 原2604门禁：`docs/validation/native_1_1_10_full_gate.json`，SHA `9c18052e945d2347219f7ee57554d5323a102aac6a764f2cd5c8577f38da82e4`。
- recipe SHA：`a86b0a56e25929e07fd42bf6f25a3b899dc7b446e079c8592c3227a66de71003`；parser：`fdc56fd699aca95d38eed5f7b959c3201e8da122b43bf0ec2b34895b708e8b04`。
- 事件oracle DLL：`output/_v1110/native_perf50/stage0_20261203/oracle_build/diagnostic.dll`，SHA `1208d1069874574f796ce900fe6751d2ed79cc828bc64db36ca01c646330e480`。
- 装配oracle DLL：`wave1/artifacts/assembly-oracle-34a94869dcf57808-attempt1.dll`，SHA `e6b55540392fd85137e52e672a4940ecef3a9730996b2b56f7b6f1188e3e7856`。
- Native均经managed launcher；临时编译/LTO/PGO在 `D:/CodexNativeBuilds/work`，BelowNormal；编译1、计算最多3、保留约2GiB内存。原生实验集中串行，子代理不可各自启动争资源的Native任务。
- 当前Git有大量既有修改和未跟踪目录，包括整个 `native_sim_cpp/static_v1/`、Stage0及多份文档/工具。**未跟踪不等于可删除。** 不reset/clean，不动用户暂存区、HEAD、活动DLL、发布依赖、冻结生产源码、旧收据。
- 不调用 `build_native_release.py` 来试验，它涉及暂存树/发布边界。最终PGO的managed同scope流程尚待按现有能力收口，不应声称已实现。
- 子代理审查来自同宿主Codex，未使用Gemini，不假称独立异模型背书。当前规范允许有收益的分离任务主动派发，但同文件只能一个写入负责人；共用合同、活动产物及最终集成由主代理负责。

## 12. 减少接续浪费

不要重复运行未变RNG575175＋112、已验收底座组件、原始输入准备、714生成链重放或Stage0/0.5测量。对新DLL补匹配范围验收，对真实失败再扩检查即可。

只维护plan规则、gate当前接受指针及原始收据；本文是一次性用户要求的交接快照，不继续往里叠“最新进展”。遇到本文与更新收据冲突，按实际SHA/输入/代码和新原始收据裁决。

工具习惯：`rg directory --glob '*.inc'`，不要在Windows拼 `path/*.inc`；读取中文JSON用UTF8，控制GBK终端输出；只打印gate/receipt必要字段，不dump几十MB报告。独立轻量读取可并行，编辑/依赖操作和Native实验顺序执行。不要长时间空转推理或为已证明边界重复讲解，完成一个具体步骤就记录证据并推进。
