# Codex 与 Antigravity 可见会话协作

本机制通过项目文件传递任务。Codex 在用户可见的 Codex 会话中工作，Gemini 在用户可见的 Antigravity 项目会话中工作。任务状态持久化于 `output/_v1110/native_collaboration/board.sqlite3`，与窗口、会话上下文和模型上下文长度无关。入口是 `tools/native_collab.py`，仅使用 Python 标准库。

用户于 2026-12-01 授权双方合作优化 C++ 模拟器，并要求会话可见、通过文件通信、换会话后可复用。首次在两个应用中各启动一次当前协作，之后运行中的双方领取、完成、交接任务。程序本身不调用模型、创建隐藏 CLI 会话、控制桌面或发送外部消息。

## 首次启动与换会话

在 Antigravity 的项目会话中发送以下文字即可。Codex 新会话同样可以使用这段文字，将角色改为 codex。

> 参与本项目的 C++ 模拟器优化协作。你的角色是 gemini。先阅读 AGENTS.md 和 docs/native_collaboration.md，再运行 python tools/native_collab.py next --role gemini。按队列处理任务，在这个可见会话展示你的发现与交接摘要，完成后通过 finish 回传，继续领取属于自己的任务。候选范围覆盖整个 C++ 模拟器，以实际源码和证据确定优先级。

每个新会话先读取 `AGENTS.md`、本页及 `status`。已有 running 任务时，先确认旧会话已停止处理该任务，再使用 `show ID` 取得原领取令牌继续。旧会话仍在运行时等待它交接。任务不会因超时自动被另一会话抢走。只读查看 status/show 不占用任务。

用户启动双方的持续协作后，每方执行“领取 → 完成工作 → finish 交接 → 分段等待对方 → 领取回执”的循环。每次等待最多 60 秒，便于保持会话响应。收到 awaiting_peer 表示对方有 pending/running 任务，持续等待，并在需要时向用户报告实质进展；单次超时不能作为结束会话的理由。finish 后不要求用户转贴结果或通知另一方读取文件。只有本轮闭环完成且队列没有后续任务、确需用户决策、用户停止或应用限额时结束。任务 stop/blocked 的具体原因通过回执交给对方，能够独立解决的问题继续处理。

`next` 的状态包括 running（新领取成功）、claimed（已有会话领取，需要核对原会话）、awaiting_peer（等对方处理）、stale/attention（基线或证据需重新核对）、idle（队列无活动任务）。接收方持续等待时会自动读取新回执；对方会话未启动时，需要先完成首次启动。程序不模拟模型的在线状态，awaiting_peer 只描述队列状态。

接收方的应用会话结束后，文件队列可以保留任务，但不能自行唤醒该应用的模型。重新发送“继续项目协作，角色是 gemini/codex”即可接续。该边界适用于当前接入方式。没有声称实现关闭应用后的无人值守双向唤醒。

## 工作顺序与职责

任何一方均可提出候选，初始由 Gemini 结合最新源码与剖面独立发现机会，Codex 交叉复核。一轮候选指定一个实现负责人，另一方负责审查。下一轮可以互换职责。

建议循环为 discovery → plan/review → implementation/review → verification/measurement → decision。任务类型用于描述工作，自动完成任务不等于优化获得采纳。双方通过 `handoff` 自动生成下一条交给对方的任务。队列不执行模型回复中建议的命令。

发现范围包括装配与初始化、数据布局与容器、动态值与代码生成、事件与日志、派发与回调、逐帧计算、RNG、编译器优化及多线程执行。允许提出新方向。训练供给层成本单独标注分母。历史失败方向可以在新基线、新的可消除工作或更完整的消费者方案下重新审查。

立项材料写清实际负载、源码/DLL/输入/编译选项身份、现有机制、可删除工作、新增成本、语义边界、验证方法与停止条件。无测量依据的收益数字标为假设。先做小探针和实际覆盖核验，可信候选再进入普通构建、正式 PGO 和最终发布验收。以 `docs/native_simulator_workflow.md` 的现行规则执行。

双方各自会话里展示任务 ID、实际基线、结论和交接对象。以源码、机器码和原始收据解决分歧，保留未知项。需要修订时说明具体缺口，避免仅凭两种模型同意就认定性能结论。

## 命令

所有命令在项目根目录执行，可从任何应用的代理工具运行。源码、运行时和证据均在本机读取，程序不会上传它们。

```powershell
python tools/native_collab.py doctor
python tools/native_collab.py status
python tools/native_collab.py next --role gemini
python tools/native_collab.py next --role codex --wait 60
python tools/native_collab.py show TASK_ID
```

`doctor` 检查实际源码及两处活动运行时与清单一致，并输出实际 DLL SHA。首次发任务时自动调用。`next` 原子领取，返回任务、令牌、证据哈希和专属工作目录。基线默认只输出总摘要，逐文件哈希用 `show TASK_ID --full` 查看，减少会话上下文消耗。`--wait` 最多等待 60 秒，返回 idle 后，运行中的会话可再次等待。队列有待处理的对方任务时，先确认对方会话正在运行；若对方需要启动，在可见会话告知用户。

发送新任务时，证据文件使用项目内路径，命令可以重复使用去重键。

```powershell
python tools/native_collab.py send --from codex --to gemini --kind discovery --text "核对实际基线，独立发现下一批 C++ 优化候选，给出源码依据和待测成本。" --attach docs/native_simulator_workflow.md --key discovery-round-1
```

在 `next` 返回的专属目录中写 `response.json`，按实际内容替换示例。命令行参数必须使用真实任务 ID 和令牌。

```json
{
  "decision": "done",
  "summary": "已完成的工作、结论及仍待核验的事项",
  "evidence": ["output/_v1110/native_collaboration/TASK_ID/findings.md"],
  "handoff": {
    "kind": "review",
    "text": "请独立核对证据与当前源码，审查候选的可消除工作、新增成本和语义边界，给出继续或停止的判断。"
  }
}
```

```powershell
python tools/native_collab.py finish TASK_ID --token TOKEN --file output/_v1110/native_collaboration/TASK_ID/response.json
```

`decision` 支持 go、revise、stop、done、blocked。完成记录和对方待办在同一事务内提交，重复 finish 会拒绝，防止重复派发。省略 handoff 表示该条协作结束。handoff 的 evidence 会重新计算 SHA。结果绑定原任务基线，发现源码、运行时或冻结证据变化时拒绝完成。检查差异后取消旧任务并用新基线重新发起，保留旧记录。

```powershell
python tools/native_collab.py cancel TASK_ID --reason "旧会话已停止；活动基线更新，重新立项"
```

## 实验互斥与恢复

双方所有新的编译、原生诊断和计时任务通过以下入口运行。该入口持有全项目唯一计算锁，再调用既有 managed launcher，保持中间产物路径、清理和资源预算约束。

```powershell
python tools/native_collab.py compute TASK_ID --token TOKEN path/to/probe.py --probe-option value
```

普通异常或中断会释放计算锁。进程被强制终止时可能保留锁。此时先检查并等待相关 managed/编译/计时子进程退出，再由接续会话执行以下恢复命令，在 reason 中记录核查依据。该命令只清理已确认遗留的队列锁，不会终止进程。队列锁只协调遵循此协议的任务，既有独立实验需要先收口或停止后再接入。

```powershell
python tools/native_collab.py recover-compute TASK_ID --token TOKEN --reason "已检查相关进程退出，记录核查结果"
```

候选源码和收据放在任务工作目录或现有单轮证据目录。受管编译中间物继续使用 `D:/CodexNativeBuilds/work`。双方不同时修改同一实现。当前队列不自动改生产 DLL、Git 暂存区或发布包；后续应用候选按照用户届时授权和现有发布规范执行。

新会话恢复时先审查已有结果和 SHA，在相同适用范围内复用收据。若任务无需继续，写 stop 或 blocked 及理由。任务及事件保留在同一数据库中，不为每轮复制一套代理脚本。
