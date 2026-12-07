# 文档导航

当前模拟器发布为 **v0.7.0** 全519物品静态内核（`9aa945f0…`）。从[发布说明](release_v0.7.0.md)、[静态源码与验收证据](validation/native_static519_release.json)、[优化总结](C++模拟器优化经验总结.md)和[操作规范](native_simulator_workflow.md)进入。Track3规划、旧交接、Stage0与阶段结果按历史记录理解，不能把旧的待办当成当前任务。历史原文见[归档索引](archive/simulator/README.md)。

| 主题 | 当前入口 |
|---|---|
| 稳定发布、源码身份与验收 | [v0.7.0](release_v0.7.0.md)、[静态清单](validation/native_static519_release.json)、[2604总账](validation/native_1_1_10_full_gate.json)；[v0.6.3历史参照](release_v0.6.3.md) |
| 版本与来源 | [版本边界](version_alignment.md)、[1.1.10来源](decompiled_source_manifest_1.1.10.json)、[迁移记录](decompiled_sources_20261124.json) |
| 模拟器架构与格式 | [架构](simulator_architecture.md)、[语料格式](corpus_official_format.md)、[确定性重放](deterministic_replay_workflow.md) |
| 采集与记录 | [采集协议](capture_protocol.md)、[记录器](recorder_design.md) |
| 旧管线一致性与语义资料 | [一致性流程](consistency_workflow.md)、[旧Oracle流程](oracle_workflow.md)、[gd_core真值](gd_core_truth.md)、[RNG](rng_truth.md)；按当时1.1.7/1.1.9范围使用 |
| 训练 | [训练路径](训练路径规划.md)、[标尺采集任务](摆盘标尺样本采集_开发任务书.md)；不作为C++内核收益证据 |
| 历史修复 | [四方对齐记录](战斗触发与时序四方对齐计划.md)、[跨场状态泄漏](引擎跨场状态泄漏修复.md) |
| 工具与整理核验 | [工具入口](../tools/README.md)、[保留/删除清单](validation/repository_cleanup_20261130.json) |

早期对齐/性能规划、np台账和历史“下一步”记录属于证据背景。遇到旧版本号、暂停状态或尚待调查的方向，先看统一总结中的后续终态；不可仅凭旧文档首段启动工作。

当前静态内核发布：[v0.7.0](release_v0.7.0.md) · [源码与语义/性能证据](validation/native_static519_release.json) · [本轮清理](validation/static519_cleanup.json)。旧交接与Stage0规划按历史记录理解，不是待执行任务单。
