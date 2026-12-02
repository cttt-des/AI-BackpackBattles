# Codex 与 Antigravity 可见会话协作

当前状态：用户于 2026-12-01 要求停用本协作机制。Codex 会话自动续接已停用，项目协作 hook 定义已清空，AGENTS.md 已改为直接执行用户任务。现有队列与验收证据保留；下文为历史机制记录，不再作为自动启动、领取、派发或持续等待的指令。重新启用须有用户新的明确要求。

本机制通过项目文件传递任务。Codex 在用户可见的 Codex 会话中工作，Gemini 在用户可见的 Antigravity 项目会话中工作。任务状态持久化于 `output/_v1110/native_collaboration/board.sqlite3`，与窗口、会话上下文和模型上下文长度无关。入口是 `tools/native_collab.py`，仅使用 Python 标准库。

用户于 2026-12-01 授权双方合作优化 C++ 模拟器，并要求会话可见、通过文件通信、换会话后可复用。首次在两个应用中各启动一次当前协作，之后运行中的双方领取、完成、交接任务。程序本身不调用模型、创建隐藏 CLI 会话、控制桌面或发送外部消息。

## 首次启动与换会话

在 Antigravity 的项目会话中发送以下文字即可。Codex 新会话同样可以使用这段文字，将角色改为 codex。

> 参与本项目的 C++ 模拟器优化协作。你的角色是 gemini。先阅读 AGENTS.md 和 docs/native_collaboration.md，再运行 python tools/native_collab.py next --role gemini。按队列处理任务，在这个可见会话展示你的发现与交接摘要，完成后通过 finish 回传，继续领取属于自己的任务。候选范围覆盖整个 C++ 模拟器，以实际源码和证据确定优先级。

每个新会话先读取 `AGENTS.md`、本页及 `status`。已有 running 任务时，先确认旧会话已停止处理该任务，再使用 `show ID` 取得原领取令牌继续。旧会话仍在运行时等待它交接。任务不会因超时自动被另一会话抢走。只读查看 status/show 不占用任务。

用户启动双方的持续协作后，每方执行“领取 → 完成工作 → finish 交接 → 处理独立待办 → 接收回执”的循环。优先检查就绪审查，随后推进无需等待对方的工作。hook 尚未接通时，每次工具等待最多 60 秒。接通后，没有就绪工作时写阶段结论，交由 Stop hook 本地等事件，减少模型空转。finish 后不要求用户转贴结果或通知另一方读取文件。任务 stop/blocked 的具体原因通过回执交给对方，能够独立解决的问题继续处理。

`next` 的状态包括 running（新领取成功）、claimed（已有会话领取，需要核对原会话）、awaiting_peer（等对方处理）、stale/attention（基线或证据需重新核对）、idle（队列无活动任务）。接收方持续等待时会自动读取新回执；对方会话未启动时，需要先完成首次启动。程序不模拟模型的在线状态，awaiting_peer 只描述队列状态。

接收方的应用会话结束后，文件队列可以保留任务，但不能自行唤醒该应用的模型。重新发送“继续项目协作，角色是 gemini/codex”即可接续。该边界适用于当前接入方式。没有声称实现关闭应用后的无人值守双向唤醒。

## 同一可见会话的事件续接

项目提供 `.codex/hooks.json` 和 `tools/native_collab_hook.py`，Codex 接入依据是 [Stop hook](https://learn.chatgpt.com/docs/hooks)。Antigravity 最终选择其实际可用的后台命令完成通知，未确认的 `.agents/hooks.json` 备选配置已移除。模拟事件测试通过不能代替宿主加载、人工信任与真实续接测试。

2026-12-01 用户已完成 Codex hook 信任，但安装的 Antigravity 2.36.0 在 Customizations 下没有 Hooks 入口。因此不再要求用户寻找该菜单，使用已实测的后台完成通知。联调期间观察到部分 Gemini hook 事件，但角色未绑定，没有采用其控制续接；备选配置已移除，避免与已确认通道混用。

后续核验已确认 Antigravity 的实际 `run_command` 非 daemon 后台命令完成通知。会话 `e195449a-4810-4506-8c45-1b98af4f39ac` 的 task-280 在可见回复结束后，用 SYSTEM_MESSAGE 自动续接同一会话。协调方独立核对了原始 transcript 中的后台任务返回、回复/通知顺序以及 task-280.log，日志 SHA 为 `74e81a43016532b376e7f505697277e437e7534dd8938a39a222fe3ee8f0287b`。记录在 `output/_v1110/native_collaboration/6b4d1ab7c2e64fb3/`。

完整队列整合任务 `2305a62fef3b4ffa` 也已通过。监听后台 task-403 之后，可见回复于 08:52:55 UTC 结束；协调程序于 08:53:58 UTC 投递 `a0fe1562fbde4eba`，08:53:59 UTC 的宿主完成通知返回该 ready ID，Gemini 随后领取并完成。中间没有新的模型请求记录。两份任务回执、原始宿主通知及队列事件索引见 `output/_v1110/native_collaboration/wake_setup/acceptance.json`，task-403.log SHA 为 `c9e7268cd415a07ebc89e4483c36ae78e12fde5e8f17911d252d1f7224cfc34b`。这是短时真实整合验证，30 分钟等待、额外中间提醒和应用退出后的宿主行为仍待单独核验。

Codex 方面，官方 app-server 的只读 hooks/list 检查已返回项目 UserPromptSubmit/Stop 定义 enabled、trusted，项目 `.codex/config.toml` 显式启用 hooks。既有桌面协作会话三轮正常结束均未产生本地回调记录；新可见会话 `01a23101-7e80-7b52-a096-b331f935419d` 已在模型执行任何工具前收到宿主 UserPromptSubmit，队列事件 77/78 记录真实回调和自动绑定。随后首测 `05da4a7b550c4939` 通过：事件 82/83/84/85 为 Stop、stop_hook_entered、hook_continuation、claimed；实际桌面 transcript 保存了同一会话的 harness hook_prompt（provenance.hook=true），当前模型在该提示后继续工作，没有人工新消息或隐藏模型调用。验收证据在 `output/_v1110/native_collaboration/05da4a7b550c4939/acceptance.json`。

等待期新事件测试 `1af1a3d0fb464ff8` 也已通过：前一条可见 final 于 09:56:43.669 UTC 写入，真实 Stop 于 09:56:44.801 UTC 进入本地等待；普通协调进程确认 codex 没有 ready 任务后，于 09:56:57.424 UTC 投递新任务。09:56:58.826 UTC 的 hook_continuation 和 09:56:58.889 UTC 的原始 harness hook_prompt 续接同一会话，随后模型通过 next 领取。队列事件 91–95、原始 transcript 截取范围及其 SHA、协调进程源码和输出的 SHA 见 `output/_v1110/native_collaboration/1af1a3d0fb464ff8/acceptance.json`。等待由本地程序完成，没有使用模型 CLI、隐藏对话、桌面自动控制或手工模拟 hook。现可在已加载、信任且绑定的运行中可见会话使用此通道。两次均为短时测试；30 分钟超时、应用退出、取消/额度/错误的真实宿主边界仍未完整验收，不能扩写为跨应用退出唤醒。

两者都在会话准备正常结束时调用本地程序。程序每两秒查队列，有新的就绪任务才返回一次续接指令，Codex 使用 `decision=block`，Antigravity 使用 `decision=continue`。同一任务对同一会话只通知一次，领取仍由代理执行。默认最多等 30 分钟，hook 配置超时为 1810 秒。等待期没有模型请求。时间到仍无任务时正常结束，后续需要重新激活。它不重启关闭的应用，也不绕过额度或用户取消。

Codex 首次需在输入框的 Review hooks 或 Settings → Hooks 审查并信任本项目 hook。官方要求对非托管定义人工信任，配置变更后可能需要再次审查。已有会话如未加载新配置，使用新会话或应用提供的重载入口。Antigravity 按后文的后台任务通知步骤接入。

现有 `listen` 命令作为 Antigravity 后台命令监听器，它不领取任务，在检测到就绪任务时输出 task ID 并结束，由宿主完成通知续接同一可见会话。单独运行此程序不代表宿主接入成功。

```powershell
python tools/native_collab.py listen --role gemini --wait 1800
```

Antigravity 采用已声明的 run_command 参数，`WaitMsBeforeAsync=500`、`IsDaemon=false`，将 `NotificationTimeoutSeconds` 显式设为略大于监听时间，减少中间超时提醒。挂载前检查并复用当前会话已有监听任务，避免重复监听。工具转后台后结束模型回合，后台命令退出通知到达后再通过 next 领取任务。`listen --key KEY` 可仅观察指定去重键，用于有其他待办时的受控联调。超时后的通知与重挂也会产生一次模型请求，长时行为仍需实测。

在选定的协作会话发送 `[native-collab:start] 继续项目协作，以 codex/gemini 角色处理队列`。Codex UserPromptSubmit hook 根据宿主传入的真实会话 ID 绑定角色，Antigravity 的后台任务直接属于发起它的可见会话，无需 hook 绑定。每个角色只有一个实际处理会话，新会话应在旧会话停止后接管。

```powershell
python tools/native_collab_hook.py --role codex --status
python tools/native_collab_hook.py --role codex --bind ACTUAL_CONVERSATION_ID
python tools/native_collab_hook.py --role codex --park
```

Codex hook 绑定和唤醒去重持久化在同一数据库，只对已绑定的对应会话生效。Interrupt 会关闭该角色当前会话的自动续接，应用错误和额度限制也不强制继续。Antigravity 取消或迁移时通过实际宿主任务管理结束/复用原监听，避免旧会话重挂。停止期间不自动释放尚在运行的实验锁。配置中的绝对脚本路径对应本项目，移动项目后需要重新生成路径并审查定义。

低成本联调步骤为先信任并绑定两个目标会话，再让一方在 hook 中等待，另一方通过 send 投递一条只读小任务。确认原可见会话自动续接、队列留下 hook_continuation 和 claimed 记录。调试用任务完成后关闭交接链。还需核对宿主实际回调事件记录，不能把手工调用脚本获得的 JSON 当作应用已唤醒。

## 并行调度

每方维护少量可独立推进的待办。审查与验证优先于探索；一方做候选实现时，另一方可以核查别名/回调边界、准备定向夹具或研究下个候选的成本。每项都有明确产物和停止条件，避免只为占满两个模型而增加工作。

`send` 支持 `--depends-on TASK_ID`，可多次指定。只有依赖任务完成且 decision 为 go/done 才可领取；依赖失败或被取消时保留 attention 状态。未就绪的依赖任务不会挡住独立待办。允许给自己安排 discovery/plan/implementation 等任务，但 review/decision 必须交给另一方，自分配任务的 handoff 也会发给对方。

默认同优先级按审查、验证、其余任务排序。明确阻塞协作的接入任务可使用 `--priority 9`，或通过 `prioritize TASK_ID --priority 9 --reason "具体阻塞依据"` 提升尚未领取任务的优先级，避免被连续普通评审饿死。调整会留事件记录，不抢占已经领取的工作。

```powershell
python tools/native_collab.py send --from codex --to codex --kind discovery --text "独立核查下一候选的公开写入口，输出源码位置与待验证边界"
python tools/native_collab.py send --from codex --to gemini --kind implementation --depends-on REVIEW_TASK_ID --text "按已审查方案实现隔离原型"
```

每个角色同一时间处理一项已领取任务，下一项优先取就绪 review/verification。两个角色可以同时只读分析或在各自目录准备独立产物。原生编译、诊断、计时仍由全项目计算锁串行协调，正式计时期间暂停另一方会污染测量的原生工作，继续纯文本审查即可。任务不会自行从模型回复提取命令执行。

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

`decision` 支持 go、revise、stop、done、blocked。完成记录和对方待办在同一事务内提交，重复 finish 会拒绝，防止重复派发。省略 handoff 表示该条协作结束。handoff 的 evidence 会重新计算 SHA，兼容 evidence_paths 字段并统一保存为 evidence；两字段冲突时拒绝提交。结果绑定原任务基线，发现源码、运行时或冻结证据变化时拒绝完成。检查差异后取消旧任务并用新基线重新发起，保留旧记录。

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
