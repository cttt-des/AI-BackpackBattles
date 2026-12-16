# 原生模拟器维护与优化操作规范

当前结论见[C++优化经验总结](C++模拟器优化经验总结.md)；历史原文见[归档索引](archive/simulator/README.md)。本页只维护可复用的执行规则，旧规划不自动成为新任务。

**当前优化范围（2026-12-13）**　训练方法尚未定型。用户另行调整范围前，优化面向通用原生模拟器，保持候选提前拒绝关闭。可用冻结的批量输入核验内核表现，不依赖当前训练器的对手池、候选顺序、胜率阈值或调用模式设计快路，也不把少跑战斗计为内核提速。

**可选批量接口（2026-12-15）**　固定阵容重复换种子时，可在仓库内使用 [PreparedBatch](../native_sim_cpp/prepared_batch.py)。[适用范围和计时](r15_remaining.md)区分直接传字典和已打包句柄。输入改变后需重新构造。

## 入口与版本

| 目的 | 入口 |
|---|---|
| 当前静态C++源码 | `native_sim_cpp/static_v1/`；191文件清单与发布证据见`docs/validation/native_static519_release.json` |
| 历史动态Oracle源码 | `native_sim_cpp/versions/1.1.10/`与`docs/validation/native_1_1_10_source.json`保持原身份 |
| 历史动态普通构建 | `python tools/build_native_runtime.py --cxx D:/mingw64/bin/g++.exe`；输出到`dist/native_unverified/`，不覆盖稳定版、不冒充PGO发布 |
| 打包、发布包校验 | `tools/build_native_release.py`、`tools/verify_native_release.py`；打包从已暂存Git树导出 |
| 当前发布依赖 | 稳定DLL/绑定/runtime/manifest，以及经过验证的v0.6.1 wheel和对应验证JSON；旧wheel为继承旧扩展的输入，不能按版本号当废物删除 |
| 本机语料/剖析支持 | `output/_v1110`保留的支持模块与`native_storage_hook/`；清单见`tools/README.md` |
| 保留证据及整理清单 | `tools/repository_check.py list/show/hash/verify`，只读核验，不执行旧代码 |

1.1.10、1.1.9 Oracle、1.1.7生成链的输入不可互换。旧Python/Cython工具仍有用途，按[版本对齐](version_alignment.md)解释，不作为新版已验收的证据。

## 一轮候选的最小流程

1. **冻结问题与预算。** 写真实负载、基线DLL/源码/选项SHA、受保护文件、覆盖分母、可消除工作、新增守卫/适配/失败回退成本与停止条件。先排除生产已经完成的优化。
2. **机制核验。** 用实际优化机器码、受影响的定向真值和真实工厂对象确认命中。小机制先做小探针；预算小于测量能力且没有新的消除闭包时停止。
3. **匹配普通候选。** 有希望才完整新编译普通版，对同源普通基线；诊断与计时DLL分开。缓存输入准备，不缓存战斗结果。
4. **一致性与覆盖。** 结果/事件/状态/RNG/FP合同按变更范围验证，专用计数证明实际优化命中。调用者在验证exe中实例化时明确范围，不冒充DLL内部caller全覆盖。
5. **冻结A/A、A/B。** 新运行条件先做有限同DLL控制；失败按预先停止条件结束。沿用已校准的独立进程对、完整真实块镜像、固定热身和估计器；保留全部样本。净收益解释门槛在候选样本前冻结。
6. **最终发布候选。** 普通结果可信才进入新正式PGO；最终DLL执行一次启用优化的完整2604逐事件验收、必要定向/确定性检查及正式真实负载对照。未通过不替换生产。

每轮一个计划、一个结果目录；已有来源/输入/夹具/DLL/选项哈希证据在适用范围内复用。不要机械重复A/B前后全套、安装后同DLL全套，也不要把旧DLL收据转写成新DLL通过。

生成器接线采用分级门禁：作者先从实际 effective Source 的解析结果冻结库存（包括 `static func` 和已有 effective helper），主代理复用同一 Program 做 JSON 往返、真实 Compiler 构造和必要有限目标，再集中全类生成及原生编译。`F.walk` 的分支 tuple 路径与 Compiler 的 `.condition`/`.body` 路径分开固定；测试须使用独立写出的真实 Compiler 路径。`frozen_cpp` 填整文件 SHA，函数片段另用带 marker 的函数证据。只复跑变更项和原失败目标，未运行项保留 pending。

并行作者冻结各自草稿后再串行提交共享合同；未启用、未被 Main 引用的独立草稿从本轮批量刷新和序列化计划中排除，保留原字节。提交前核全部前像，冲突时先停止写入。若只是不相关草稿变化、活跃源码和已验证合同均未变，可保留既有验证结果，重新确认并排除该草稿后仅完成提交，不重放源码补丁或整套工厂。字段守卫分别接受冻结原始行和由该冻结行推导的唯一标准 `cpp` 展开形式；不得从待检实际行提取 `cpp` 来放行。

持久 Program 会话只用于节省重复加载，不是证据存储。中断后若会话失效，先核 exclusive 产物和共享源码是否已改，再仅重载一次；Source universe、registry 与适用输入身份相同的旧成功检查继续复用。测试结果和失败前像及时落盘，不把终端回显当已保存文件。策略源码变化后须显式 reload 对应模块，磁盘新 SHA 不代表进程里的旧 `_STATIC` 已更新；缓存误拒时只恢复未完成的工厂后缀，不重放源码补丁、行追加或已完成前缀。

静态组件构建必须显式传 `--scope output/_v1110/static_v1/<wave>`；`--output` 不选择收据 wave。调用后先核实际 gate、源码归档、二进制和结果，再引用通过结论。若已在默认 wave 完成真实运行，保留原收据并明确引用，不能为了改收据位置重复运行或转写成另一轮实验。

## 测量合同

本机最新冻结协议的参考为历史免检核验bundle，详见[原报告](archive/simulator/C++模拟器纯tick免检机制核验_2026-11-30.md)。这是一份参考实例，不是可在新候选上直接继承的通过证明。

- 固定真实分层200场；准备缓存绑定400次pack_side、200组选项、绑定与runtime SHA。每worker重编码输入并检查实际输出。
- 12个独立进程对，两个时段各6对；创建顺序平衡。每对4pass×8个25场块，每个块恰好两次ABBA、两次BAAB。
- 每时段120秒预热；每worker再8轮完整200场；CPU6/兄弟7先核对拓扑及允许affinity，不能默用另一个核心。
- 外侧按真实中点log-linear插值；统计单位是进程对，保留会话内block2/3描述区间。目标约3%整场效果，不能因区间看起来窄就声称亚百分比能力。
- 原A/A门槛：合并CPU/墙钟绝对中位差≤1%；时段CPU≤1.5%、墙钟≤2%；两种区间含零；半宽CPU≤2%、墙钟≤2.5%。新协议需要新冻结依据，不能看过候选后改门槛。
- 不减A/A点估计，不删除极端/不利窗口，不以SMT忙碌度推测扣时。CPU和墙钟共同按冻结误差包络判断；周期计数为辅助。
- 一个pair每标签实际执行1600场；该插值宏和为800场等价成本。换算200场要除4，不能误除8。

## 构建、存储和资源

本地实验仍经以下原位保留的管理器运行：

```powershell
python output/_v1110/run_native_managed.py <实验或验证脚本> <参数>
```

编译、LTO、PGO、测试exe和临时DLL只放`D:/CodexNativeBuilds/work`，每个作用域成功/失败后清理。PGO插桩、训练和最终链接属于同一作用域，不能提前删第二阶段仍需的数据。最终DLL、源码、日志、选项、哈希与必要profile证据先导出，再清临时物；不用跨轮`.o`缓存。

最多3个计算worker，BelowNormal，按内存预留约2GiB进一步降并行；编译与LTO分别预算。采样期间不编译或并行跑原生诊断。已加载DLL在子进程退出后才清理；Windows短暂文件锁按受管清理器处理。

MinGW的objdump/nm等工具可能不接受中文路径：先复制到D盘ASCII工作目录并核对SHA。测试exe链接的DLL依赖名取PE内置名，GetModuleHandle也用该名；避免额外加载第二份模块造成计数器/registry分离。辅助失败在样本前修正并保留记录，不能因此重跑挑选正式样本。

冻结源码/manifest保持原字节；备份使用独立Git索引并按阶段批量归档，不动用户暂存区和本地HEAD。`git clean -fdx`会损坏本地录制、证据与发布依赖，不能用于本项目清理。

## 整理后的复核

```powershell
python tools/repository_check.py list
python tools/repository_check.py verify --require-local
python tools/repository_check.py show "docs/C++模拟器纯tick免检机制核验_2026-11-30.md"
python tools/repository_check.py hash "output/_v1110/time_callback_watch.py"
```

无复用价值的旧工具和文档已直接删除，临时归档ZIP也已移除；清单只留路径、SHA与删除依据。保留的原生Python支持/测量/验证代码与直接C++夹具在原路径；本轮精确清理与保留范围见`docs/validation/static519_cleanup.json`；18篇独立报告在历史索引下。新克隆没有本地证据/工具时，verify返回partial，`--require-local`拒绝完整通过。原始录制、冻结bundle、DLL、绑定与runtime目录均原位保留。

保留的代码中有些是测量/验证实现的审计依据，旧main仍可能受历史boundary约束，不是当前任务入口。新工作建立新的明确范围；不改写旧收据或放宽旧边界。已删除的包装器不再提供恢复功能，后续复查使用保留实现及原bundle中的完整源码/数据。历史文档内部路径按当时位置解释，统一查询入口只解析仍保留的记录。

## v0.7.0 发布边界（2026-12-07）

当前静态候选已完成最终2604严格验证。原A/A门槛失败后，用户明确授权继续A/B；发布保留此例外及全部样本，不能把描述性A/B改称校准通过。20%背景负载吞吐为模型外推。来源详见`docs/validation/native_static519_release.json`。

新克隆可用已生成静态源码做普通未验收构建：

```powershell
python output/_v1110/run_native_managed.py tools/build_native_runtime.py --static-library --scope output/_v1110/static_v1/new_candidate --cxx D:/mingw64/bin/g++.exe
```

此命令不重建已发布PGO二进制。PGO重放和完整原生验收还需清单标识的本机语料、Oracle和profiles；缺失时不得声称可复现完整验收。发布包直接使用已验证DLL，通过已暂存Git树打包，再做隔离wheel/EXE/ZIP校验。
