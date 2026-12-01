# 原生模拟器维护与优化操作规范

当前结论见[C++优化经验总结](C++模拟器优化经验总结.md)；历史原文见[归档索引](archive/simulator/README.md)。本页只维护可复用的执行规则，旧规划不自动成为新任务。

## 入口与版本

| 目的 | 入口 |
|---|---|
| 当前稳定C++源码 | `native_sim_cpp/versions/1.1.10/`，逐文件校验使用`docs/validation/native_1_1_10_source.json` |
| 普通源码构建 | `python tools/build_native_runtime.py --cxx D:/mingw64/bin/g++.exe`；输出到`dist/native_unverified/`，不覆盖稳定版、不冒充PGO发布 |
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

无复用价值的旧工具和文档已直接删除，临时归档ZIP也已移除；清单只留路径、SHA与删除依据。保留的40份原生Python支持/测量/验证代码和4份直接C++夹具在原路径；18篇独立报告在历史索引下。新克隆没有本地证据/工具时，verify返回partial，`--require-local`拒绝完整通过。原始录制、冻结bundle、DLL、绑定与runtime目录均原位保留。

保留的代码中有些是测量/验证实现的审计依据，旧main仍可能受历史boundary约束，不是当前任务入口。新工作建立新的明确范围；不改写旧收据或放宽旧边界。已删除的包装器不再提供恢复功能，后续复查使用保留实现及原bundle中的完整源码/数据。历史文档内部路径按当时位置解释，统一查询入口只解析仍保留的记录。
