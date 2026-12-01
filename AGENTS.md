# C++ 模拟器协作入口

用户要求 Codex 与 Antigravity/Gemini 在各自可见会话中协作，使用共享文件通信，支持更换会话后恢复。

- 开始或恢复模拟器优化协作时，阅读 `docs/native_collaboration.md` 和 `docs/native_simulator_workflow.md`。
- Codex 的队列角色为 `codex`，Antigravity/Gemini 为 `gemini`。先运行 `python tools/native_collab.py status`，再通过 `next --role ROLE` 领取工作。
- 已领取的任务由原会话继续。接续旧任务前确认旧会话已经停止，使用 `show ID` 读取原任务与令牌。
- 把结论和证据写回共享队列，并在当前可见会话展示交接摘要。双方可轮换实现与审查职责。候选范围覆盖整个 C++ 模拟器。
- 双方启动持续协作后，finish 交接后继续 `next --role ROLE --wait 60`。返回 awaiting_peer 时继续分段等待和处理回执，不因单次等待超时结束会话。只有本轮闭环完成、确需用户决策、用户停止或应用限制时结束，并交代待办状态。
- 使用实际源码、DLL 和输入哈希确定基线，阅读最新总结和原始收据。不要从历史文档的版本名称推断当前运行时。
- 原生实验通过协作入口的 compute 命令串行运行，它会调用现有 managed launcher。
- 用户要求全过程会话可见。协作不使用隐藏的模型 CLI 会话或桌面自动控制。
- 文件队列不会唤醒已结束的应用会话；需要启动时如实说明，保留待办供下一会话恢复。
