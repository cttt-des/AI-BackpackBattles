# Stage 0 独立原型

> 归档说明（2026-12-07）：本页以下内容描述旧19物品实验，所列 Stage0 专用 CLI／原型已退休，不再作为当前命令。此目录现仅保留静态519直接复用的 Packed ABI、RNG、catalog 历史锚点、oracle 观察头及共享原语测试。当前维护入口见[工具清单](../../tools/README.md)，逐路径清理和保留记录见[static519_cleanup.json](../../docs/validation/static519_cleanup.json)。历史数据和原始收据未改动。

依据 [2026-12-02 Track 3 规划](../../docs/C++模拟器Track3路径规划_2026-12-02.md)，本目录实现 Phase 0 的完整 19 物品实验闭包：严格 60Hz A、FrameGrid60Hz DES B1、ContinuousTime DES B2，共享静态装配与物品/公共规则。**当前正确性前置已通过，正式计时和完整统计评估仍在进行，Phase 0 尚未完成。**

本轮按用户修订采用有限业务数合同，入口明确拒绝 NaN/Inf；不建立固定指令 FP 层。旧双 NaN 诊断与旧收据原样保留，不再作为有限业务域的准入否决。

当前参考为 v0.6.3：`3539cf4415f7f96053a3635417354801e5e9076b77a8cf67c92149bbc66920a5`。固定完整阵容是 `run1519_r11`，两侧各 27 个顶层实例，共 19 种物品/宝石；输入与合同见 [Stage 0 前置材料](../../docs/native_stage0_preflight.md)。不裁剪阵容、不动态回退、不缓存装配或战斗结果。

## 模块边界

- `packed_input.hpp`：保留 Win64 PackedSide/PackedItem/Options ABI，使用调用者提供的 backing 长度验证跨度，复制为 25,320B、无指针的 POD Scene。保留几何、分组、激活序、空宝石槽和所有输入位型。Scene 只是输入副本，没有执行 descriptor/setup/ready/addItem，也不包括单独的 ReplayInitial、ReplayEngineRng、HostDraw 或 Buff replay 状态。
- `packed_input_tests.cpp`：容量、未知物品、跨度、失败原子性、FP 位型及真实完整输入检查。fixture wire 格式只用于测试传输，不能称为可独立重放整场的输入格式。
- `rng.hpp` / `rng_finite_tests.cpp`：POD 双 PCG 流、BalancedRng 与显式有限数适配器。原 DLL 有限域矩阵通过 575,175 项检查及 112 项拒绝检查；生产 C API 另完成三模式、全部侧输入数值字段及选项的 180 项非有限入口拒绝检查。旧 `rng_tests.cpp` 的合成域外 NaN 结果保留作诊断历史。
- `battle_state.hpp` / `lifecycle.hpp` / `construction.hpp`：静态 metadata、角色/物品/宝石身份池、几何、邻接与装配，强类型 ID 连接同步规则。
- `core_runtime.hpp` 与 `core_lifecycle.inc`、`core_frame.inc`、`core_des.inc`：共同 Host、完整生命周期、严格帧阶段与两种事件调度桥接。`item_rules.hpp`、`damage_runtime.hpp`、`buff_runtime.hpp` 是三个模式共享的规则体；没有动态内核回退。
- `startup_runtime.hpp` / `visual_runtime.hpp`：实际原生排序、replay 安装、开战顺序与 A 所需的视觉 RNG 状态机。B1/B2 在装配前选定相同的视觉移除策略。
- `event_runtime.hpp` / `compact_events.hpp`：逻辑事件身份、同步监听与独立紧凑输出。关闭 compact 不关闭业务事件或累计计数；每场启用输出的完整字节都在 C API 内送入 CRC32C 消费端。CRC 仅防止未消费输出，语义验证使用全字段解码/重编码对比。
- `kernel_api.cpp`：隔离实验 DLL，逐局复制 PackedSide、重建 Runtime、执行 assemble/整场战斗并提取完整 400B 结果。复用工作区容量，不缓存已装配状态或结果。观察接口与计时入口分开。
- `oracle_snapshot.hpp`：只用于隔离的原内核副本。在装配后、replay 配置后、prepare 后、真正 activate 完成后、tick 循环结束及结果完成后采集两路底层 RNG、有限控制标量与完整 MXCSR。观察器不抽数、不调用反射 getter，也不主动 flushDeferred。它不是静态内核的一部分。
- `tools/native_stage0_oracle.py`：只认证、复制并向受管副本注入观察器，不修改权威树；生成的诊断 DLL 不能用于性能对照。
- `tools/run_native_stage0.py`：冻结本轮边界，串行安排构建与验证。已有结果拒绝覆盖；首个反例原样保留。

## 执行

在仓库根目录使用现有 managed launcher。第一批历史结果在 `output/_v1110/native_perf50/stage0_20261203/`；当前有限域完整实现证据在 `output/_v1110/native_perf50/stage0_impl_finite_20261203/`。所有结果拒绝覆盖。

```powershell
python output/_v1110/run_native_managed.py tools/run_native_stage0.py freeze
python output/_v1110/run_native_managed.py tools/run_native_stage0.py input-test
python output/_v1110/run_native_managed.py tools/run_native_stage0.py oracle-build
python output/_v1110/run_native_managed.py tools/run_native_stage0.py oracle-verify
python output/_v1110/run_native_managed.py tools/run_native_stage0.py rng-test
python tools/run_native_stage0.py check
python output/_v1110/run_native_managed.py tools/tests/test_native_stage0_driver.py
```

首次 RNG 失败保留在 `rng_test/`。为展开同一反例、保持候选算式/矩阵不变的诊断位于 `rng_test_attempt_2/`；该诊断普通执行发生访问异常，原 EXE 被保留。同一 EXE 的受管 `rng-debug` 取得了原位型反例（未复现访问异常）；调试器下结果不能当作通过或诊断崩溃已修复。原始输出、GDB 日志及候选哈希均保留，当前不再追加验收样本。

新作用域使用 `--work output/_v1110/native_perf50/<新目录>`。编译、诊断、统计采集与正式计时串行；正式计时中仅继续轻量文本审查。

完整 A 的三个六阶段参考（回放、42、20261202）及 768 个自然初始化样本已与已发布 DLL 对齐。完整阵容定向夹具实际命中 33 次耐力不足和 10 次 Djinn 增伤，结果/事件/归因及隔离观察的终态 RNG/FP 一致。另有固定 32 种子 × 3 完整变体的六阶段双重观察，共 384 个前置验证战斗；原库私有 RNG/FP 由源码和输入绑定的隔离观察库采集，不冒称已发布 C API 直接导出私有状态。

三模式 66 组日志开关配对的完整业务状态字节、400B 结果、指标、两路 RNG、MXCSR 及事件全部字段一致；紧凑日志实测平均 18.36B/条。此处“开关一致”仅是各模式内部一致，B 与 A 的跨模式分布等价仍须完整统计评估。

输入复制不需要加载原 DLL。RNG 夹具导入原 v0.6.3，绑定实际加载模块路径与 SHA。观察器按 O0 单独构建并对齐原 DLL 的完整 400B 结果与所有事件/归因，另保存重复快照和关闭观察时的结果；这只能证明已验证输入上的诊断非干扰性，不证明静态战斗等价、全部 RNG 调用轨迹或所有适配器/对象状态一致。

## 剩余决策门

1. `tools/stage0_benchmark.py`：新同候选 A/A，完整通过后才做 12 对、两个时段的 A/v0.6.3 端到端测量。2.5× 为必要下限、3× 为目标。
2. `tools/stage0_collect_statistics.py` / `stage0_statistics.py`：固定 32,768 种子 × 3 完整健康变体、四模式，共 393,216 个主样本；另有 1,536 个 B 日志开关检查及 384 个重复检查。阈值、功效、资源与停止条件均在采样前冻结，不以 CI 包含零判等价。
3. `tools/stage0_des_benchmark.py`：统计及日志等前置通过后，执行独立 B 条件 A/A 和五项正式比较。B 增量倍率下限 1.20×，日志开销上限 10%；全部包含每局装配、业务规则、结果与所请求的完整编码/消费成本。
4. 明确给出路线 A/B 的准入、否决或证据不足结论；不部署实验 DLL，不修改训练端结构、活动运行时或冻结生产源码。

未实现方法、未知物品、容量/日志溢出和首个状态/事件/RNG/FP 差异均须明确失败。不得用动态内核补做缺失规则，或把基础模块的通过写成 Phase 0 决策门通过。
