# Stage 0 静态原型语义合同

2026-12-02。对应[Track 3 路径规划](C++模拟器Track3路径规划_2026-12-02.md)的前置源码核查。本文件记录实现约束与尚未解决的问题，不是原型正确性、统计等价或性能通过收据。

基线为规划指定的 `v0.6.3`，DLL SHA-256 为 `3539cf4415f7f96053a3635417354801e5e9076b77a8cf67c92149bbc66920a5`。以下源码事实来自 `native_sim_cpp/versions/1.1.10/` 的实际 C++，路径和行号按本轮核查时文件解释；真正的执行身份由前置清单的源码、DLL、选项与输入哈希绑定。历史 Godot/生成源可辅助理解，不能替代实际运行路径。

## 1. 范围与三种合同

| 配置 | 必须保持 | 允许改变与结论范围 |
|---|---|---|
| `0-A strict` | 60Hz、开局装配副作用、两路 RNG 状态和调用顺序、视觉状态机、FP 运算、完整事件/归因/终局 | 用 POD/定长数组替代动态表示；这是路线 A 的倍率准入对象。 |
| `0-A visual-stripped diagnostic` | 与 strict 共享物品规则、直建入口，明确记录删去的行为 | 独立诊断配置，语义已经改变；其速度不能用于宣布 strict A 达到 2.5×。 |
| `0-B1/B2` | 共享同一份静态物品规则、直建结构、输出与日志 schema | B1 为帧格 DES，B2 为连续时间 DES；均不继承 A 的固定种子 bit-exact 合同。差异须由确定性机制检查和预先冻结的统计检验评估。 |

Stage 0 仅实现所选 **完整** 对局的依赖闭包，包括所有物品、宝石、初始状态及其调用到的公共机制。不能裁掉长尾物品后仍称同一真实对局，也不能在未实现处回退动态内核后将其计为全静态吞吐。全量 519 物品/约 507 类 AST 降维与 2,604 门禁属于后续阶段；Stage 0 的小样本通过不证明这些工作已经完成。

## 2. PackedSide 静态直建必须覆盖的开局工作

源码事实及静态替代表达的要求：

- `engine_wrapper.cpp:1206–1229`：双方所有 descriptor 在放置任何物品前注册；先造玩家物品，再造对手物品。存在 `reseed_after_player_character` 的角色构造分支。冻结实际 options 后才可排除未命中的分支。
- `engine_wrapper.cpp:968–998`：依 PackedSide 顺序跳过 storage/无效 item，取 occupied/collision/affected-color 分组；调用 setup、ready，再施加 placement ring effects、addItem。**addItem 是有副作用的行为阶段，不是单纯填数组。** 静态直建应重现选中物品的邻接、放置、属性和监听器结果及可观察顺序。
- `engine_wrapper.cpp:906–939`：类默认字段构造、crafted 标记、setup、socket 长度、几何、owner、旋转、charge frame、`_readyInit` 的顺序明确。不能只复制 descriptor 的最终标量而忽略 ready/setup 写入或抽数。
- `engine_wrapper.cpp:1000–1018`：父物品放置后按 socket 顺序构造宝石并 setGem，然后加载 saved ring effects。宝石 owner 为 Socket。placement effects 与 saved effects 不是可交换操作。
- `engine_wrapper.cpp:1231–1248`：training_start 和 snapshot_stamina 决定最大耐力重算/恢复；base_max_stamina、snapshot_stamina 也属于直建输入。
- `engine_wrapper.cpp:1251–1256`：replay RNG state 的注入点在双侧装配完成之后、startBattle 的 prepare/activate 之前。不得提前注入后被装配抽数消耗，也不得延后漏掉首拍抽数。
- `engine_wrapper.cpp:1259–1280` 起还恢复 idle/flicker 等 replay 状态；其余 replay/engine/buff/order 数据须从所选输入的实际选项闭包纳入，不能只保留 lineup 与单个 seed。
- `gen/shards/shard_03.cpp:554–575`：非 preordered 路径对两侧分别 shuffle、sort 后拼接；preordered 分支直接使用给定序，并设置 RNG 链状态；接着 restoreEngineRng、resetCriticalShake、prepare hidden log、training delays、prepareItems。不要用录制终序绕过真正排序后宣称排序已验证。
- `gen/shards/shard_03.cpp:578–621,650–656`：prepare 包含角色 prepare 和每项 prepare；activate 先恢复 engine RNG、replay buffs 和可选 activation RNG。所选规则调用闭包必须包含这些生命周期入口。

端到端计时必须每场重建新 BattleState，包含上述静态直建、战斗和结果产出。可复用不可变输入准备，不可缓存开局计算结果或战斗结果；若另报纯循环时间，必须与端到端结果分开。

## 3. 帧内时序：五阶段摘要不足以作为实现规格

`gen/shards/shard_03.cpp:733–766` 有 pending-deferred、fight-ended、尚未 activated、training_start 和开局倒计时分支。它们不能被“从 frame 0 直接开打”无条件替代。

战斗期实际顺序见 `gen/shards/shard_03.cpp:768–850`：

1. 按配置 beginCriticalShakeFrame；递增 timer_pass_epoch，设置 timer pass 标志，**先快照双侧 character timer mask**。
2. 对手 character timers → buff timers → item/gem timers；fatigue；玩家同样的 timers。子阶段次序见 `gen/shards/shard_03.cpp:1020–1025`。
3. 结束 timer pass；advancePhysicsFrame 更新 frame_counter 与 ctx.time。
4. 对手 physicsTickCharacter（stun 和耐力）→ 对手 active cooldown/items/gems。
5. **此时**推进 combat.combat_time，并写入 ctx.combat_time。
6. 玩家 physicsTickCharacter → 玩家 active cooldown/items/gems；结束 item pass。
7. hidden log defer；flushDeferred；flushIdleFrameCalls；replay host hook；stepCharacterIdle；flushDeferred。
8. 若战斗未结束，fires tick → timed callbacks → motion；之后检查超时。

`ctx.time` 在 `gen/shards/shard_07.cpp:901–907` 按 dt 累加；combat_time 在双方物品之间累加。它们不是同一观察时点，不能统一成 `frame * dt`。

DES 至少要定义同帧同阶段的稳定顺序、容器/物品/socket 顺序、同步嵌套调用、回调期间新事件的插入时点与失效规则。仅用 `(frame << 8) | phase` 不足以表达这些语义；coalescing 也不能重排相互观察或同步触发的工作。

## 4. 数值、耐力、冷却与周期效果

| 源码事实 | Stage 0 约束 |
|---|---|
| `gen/shards/shard_07.cpp:460` 的 dt 是 `0.01666666753590107`；`build_windows.py:29` 使用 `-ffp-contract=off` | A 保持逐次运算与 FP 环境；整数帧索引不构成浮点等价证明。 |
| `gen/shards/shard_02.cpp:2845–2864` 的 addStamina 使用 `maxStamina + temporaryMaxStamina` 并保留有序比较（含 NaN/负零）；`4736–4743` 先推进 stun，再恢复耐力 | A 保留逐帧乘加与 clamp；B 的解析更新属于待验假设。 |
| `gen/shards/shard_02.cpp:2875–2890` 先同步发出消耗前信号，回调返回后判断 `curStamina >= amount`，成功后减值/clamp/再发信号 | B 不能只安排 0/满耐力断点；还要覆盖攻击消耗门槛、stun、regen/max 变化、失败攻击重试时点与同步回调。 |
| `gen/shards/shard_00.cpp:2073–2107`：override、stun、blocked epoch 均可影响冷却；`bonus=speedScale+.02*(haste107-slow110)`，速度为非负 `1+bonus`、负值 `1/(1-bonus)`，clamp `[.1,10]` | 按实际当前状态计算；不能用仅有 haste 百分比的简化模型。 |
| `gen/shards/shard_00.cpp:2099–2107,2277–2281`：每帧 `triggerTime -= dt*speed`，到 `<=0` trigger；trigger 后加新 iterationCooldown，并保留负 overshoot | 剩余百分比/ceil 重调度不是已证明的等价变换。 |
| `gen/shards/shard_00.cpp:2311–2318`：advanceCooldownPercent 可同步 while 多次 trigger，且可能由效果停用 cooldown | 保持同步调用与失效后的停止位置。 |
| `gen/shards/shard_06.cpp:3233–3248,3274–3304`：CoreTimer 有 first-pass/member epoch，`left<0` 到期、one-shot/repeating、multi timestamp 的 `0.05` 合并规则 | 不能统一为 `<=0` 或一个 ceil 公式；需要边界定向夹具。 |
| `gen/shards/shard_00.cpp:7319–7331`：Buff timer 同样带 first-pass、`left<0`；`7163–7204` 按 temporary timeout 列表选择最早项，delay `<=.01` 同步递归处理 | 保留列表顺序、临时堆叠归因、重入和时间比较。 |
| `gen/shards/shard_02.cpp:1724–1742,4750–4755`：character tick 交替再生/中毒，tick timer `<0` 后加 1 | 用实际中毒机制覆盖周期效果；本轮在 gd_core/gd_core_items/sym_ids/assets 未找到 bleed/bleeding，不创建不存在的流血机制。 |
| `gen/shards/shard_03.cpp:865–900`：fatigue 逐帧减 dt 后 `<0`；到期设为 interval，不保存负 overshoot；伤害增长读取旧 combat_time | 与 cooldown 的余量规则不同，不能套同一个调度更新函数。 |

必须忠实保留非直观的现有行为：`gen/shards/shard_00.cpp:2254–2257` 的 checkTriggerCount 实际比较 `util_time > triggersThisFrame`，而不是 lastTriggerTime。A 不得按变量名悄悄修正；若要修复，应成为独立正确性任务并换基线。

## 5. 事件、监听与容器身份

- `gen/shards/shard_12.cpp:590–598`：先 logEvent，再监听器派发；已结束时的日志/派发保护也属于行为。
- `gen/shards/shard_12.cpp:620–646,648–660`：捕获当前连接数组对象，但循环读取其**活长度**，同步调用监听器，每次先判断 fight_ended。新增/移除监听、disconnect 后旧数组身份、nested emit 的次序不能被快照批次替代。
- `native_targeted_timers.hpp:165–180`：回调可能失效索引或替换缓存；失效后继续原精确后缀，保留原 item/gems 对象与捕获 socket 数。POD 句柄也需要明确身份和存活期，不能随意重启遍历。
- `16–24B/event` 是规划目标，不是已验证无损格式。先冻结事件 type、origin、target、parent、数值表示、范围/溢出和额外参数 schema；选定输入需要的语义不能为了尺寸被截断。`emit_events` 开关不得改变战斗/RNG/结果计数，必要时逻辑事件与序列化输出分层。

## 6. 视觉 RNG 与 B 的统计边界

源码事实：

- `gen/shards/shard_02.cpp:1830–1854` 的 visual motion 清除 attack_moving_forward；`1867–1875` 的 idle animation 消耗 CoreRng 并 f32 舍入；不能简单去掉位置更新而保留一个固定抽数。
- `gen/shards/shard_02.cpp:1891–1902` 的 playAttackAnimation **先抽 distance 再判断 early-return**；未返回时还会抽 4 次，并可能再抽 sound 一次。“固定4次视觉 RNG”并不符合实际路径。
- `gen/shards/shard_08.cpp:398–413` 的 flicker 更新 f32 状态，到期抽 bare_randf_range 并排 delayed callback。
- `gen/shards/shard_07.cpp:1383–1401` 的 critical shake 根据状态消耗 math_rng；`gen/shards/shard_03.cpp:1036–1041` 明确 idle/flicker/critical shake 的顺序。两路 RNG 不可混成单个 seed。

**待测假设**：剥离表现层抽数后 B 的结果分布可满足训练容差。它不是已由源码证明的无偏变换：有限 PRNG、状态依赖抽数、调度/耐力解析与阈值分支均可能改变分布；“相当于另一组独立无偏种子”不能作为验收证明。

B 的前置统计规格应在样本前冻结 seed 列表/生成规则、阵容变体、指标、允许偏差、样本量及停止条件。至少包括胜率、战斗时长/结束帧、fatigue 启动、关键触发/伤害分布。CI 含零不等于等价；应评估差异区间是否处于预定容差内。200+ seed 是最低试验规模，不承诺能识别任意小偏移；不能看到结果后改门槛或追加到通过。禁随机机制夹具与统计检验分开，前者检查确定性规则，后者检查分布。

## 7. 原型实现前必须满足与后续验收

前置工作应交付：绑定实际身份的 baseline/input/options 清单、完整阵容的机制依赖表、上述 A/B 合同、事件 schema、固定种子/变体与统计/计时规格、预算与停止条件。尚无原型时保持“未实现/未测”，不创建通过字段代替证据。

原型完成后按顺序验证：

1. 静态直建状态、生命周期、顺序与 RNG 的定向对照；检查不支持物品/容量/溢出并拒绝，禁止默默丢项或动态回退。
2. A strict 对选中完整对局做事件/状态/归因/两路 RNG/FP/自然终局核验，重复确定性；不一致则停止解释性能结果。
3. B 先验证无随机机制与调度边界；未定义同帧稳定序或重入规则时不计时。B1/B2 共享规则，只比较预定差异。
4. 通过正确性后才经 managed launcher 串行实验；直建和结果产出纳入端到端成本。编译/诊断与正式计时互斥，最多 3 compute workers、BelowNormal、内存预留与临时目录规则按操作规范。
5. A 的 2.5×–3.0× 为规划准入目标，不是预期已获收益。B 的增量和统计容差不满足预先条件则停止/重评，不依工程投入继续扩建。

后续全量 AST、2,604 严格门禁、正式 PGO、发布替换与训练集成均不由本合同或小原型的通过自动授权/证明。
