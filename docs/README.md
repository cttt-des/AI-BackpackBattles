# 文档导航

当前模拟器优化只从[C++优化经验总结](C++模拟器优化经验总结.md)与[下一步优化规划](C++模拟器下一步优化规划_2026-12-01.md)进入，执行规则见[原生维护与优化规范](native_simulator_workflow.md)。18篇既有原始报告及2026-12-01实验记录（共19篇）见[历史索引](archive/simulator/README.md)；重复规划和失效交接已删除，不继续维护多个“当前状态”。本地活动运行时与权威源码已收口至已验收的 **`v3_pgo`**（`d9dad837...`，详见[该实验记录](archive/simulator/C++模拟器结构减冗余与内联优化记录_2026-12-01.md)）；对外 GitHub Release 资产包仍为 v0.6.2 CEA，如需回退 CEA 可直接通过 Git 历史提交恢复。

| 主题 | 当前入口 |
|---|---|
| 稳定发布、源码身份与验收 | [v0.6.2](release_v0.6.2.md)、[源码清单](validation/native_1_1_10_source.json)、[2604总账](validation/native_1_1_10_full_gate.json) |
| 版本与来源 | [版本边界](version_alignment.md)、[1.1.10来源](decompiled_source_manifest_1.1.10.json)、[迁移记录](decompiled_sources_20261124.json) |
| 模拟器架构与格式 | [架构](simulator_architecture.md)、[语料格式](corpus_official_format.md)、[确定性重放](deterministic_replay_workflow.md) |
| 采集与记录 | [采集协议](capture_protocol.md)、[记录器](recorder_design.md) |
| 旧管线一致性与语义资料 | [一致性流程](consistency_workflow.md)、[旧Oracle流程](oracle_workflow.md)、[gd_core真值](gd_core_truth.md)、[RNG](rng_truth.md)；按当时1.1.7/1.1.9范围使用 |
| 训练 | [训练路径](训练路径规划.md)、[标尺采集任务](摆盘标尺样本采集_开发任务书.md)；不作为C++内核收益证据 |
| 历史修复 | [四方对齐记录](战斗触发与时序四方对齐计划.md)、[跨场状态泄漏](引擎跨场状态泄漏修复.md) |
| 工具与整理核验 | [工具入口](../tools/README.md)、[保留/删除清单](validation/repository_cleanup_20261130.json) |

早期对齐/性能规划、np台账和历史“下一步”记录属于证据背景。遇到旧版本号、暂停状态或尚待调查的方向，先看统一总结中的后续终态；不可仅凭旧文档首段启动工作。
