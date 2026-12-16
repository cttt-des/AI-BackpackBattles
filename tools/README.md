# 工具入口

当前维护命令按用途选择，参数用各入口的 `--help` 核对。

`output/_v1110/install_ordering_correctness.py` 是保留原始哈希的历史安装脚本。其校验步骤依赖已移除的旧评估器，只适用于当时的环境。当前运行时检查请使用下表的 `verify_native_api.py`。

| 用途 | 维护入口 |
|---|---|
| 稳定原生源码普通构建 | `build_native_runtime.py` |
| 1.1.10 零类型化源码重放与拒绝门禁 | `native_sim_cpp/tools/rebuild_native_1110.py`；经 `output/_v1110/run_native_managed.py` 执行，范围与限制见配方 README |
| 静态内核严格验证与诊断参考 | `_cpp_verify_events.py`；保留 `prepare_native_stage0.py` 的 Packed 输入投影、`native_stage0_oracle.py` 的六阶段读取和隔离观察器构建，旧名不代表可删除 |
| Python 源码未定义全局名检查 | `python_source_checks.py`；纯源码分析，不加载 DLL |
| 发布打包与校验 | `build_native_release.py`、`verify_native_release.py`。用 `python output/_v1110/run_native_managed.py tools/verify_native_api.py` 对比包内与解压后的运行时，结果输出到终端 |
| 解包快照校验 | `verify_decompiled_sources.py` |
| 采集/记录语料 | `corpus_fold.py`、`corpus_check.py`、`corpus_stats.py`、`corpus_recover.py` |
| 旧Python/Cython生成及一致性 | `gd_to_py.py`、`build_cython.py`、`verify_oracle.py`、`canonical_events.py`、`compare_events.py`等；版本见`docs/version_alignment.md` |
| 整理清单与证据核验 | `repository_check.py`：list、verify、show、hash；只读，不运行旧代码 |

## 本机1.1.10支持模块

`output/_v1110` 的 managed 存储、Windows 计数、真实语料 worker、估计器及必要 import 闭包继续保留。当前静态519清理清单见 [static519_cleanup.json](../docs/validation/static519_cleanup.json)，其中区分源码构建、严格验证、测量复现支持和仅本地保留的证据；原2026-11-30清单仍描述当时的历史整理，不作为当前数量声明。部分旧命名模块仍被当前入口导入，不能仅按名称删除或运行其历史 main。

v0.7.0 选择性保留30份 source-only 支持源码：16份正式入口、13份实际 helper import 闭包及1份 storage hook，精确清单见 [static519_support.json](../docs/validation/static519_support.json)。它们支持新克隆的普通未验收构建；不包含数据、缓存或历史运行时，不能据此承诺裸克隆可重放完整 PGO／2604 语料。相关输入和历史证据仍是完整复现的本机前置。

Stage0 的19物品实验驱动、计时／统计包装器及其专用原型已退休，不再是当前命令。共享 Packed ABI、RNG、catalog 历史锚点及 oracle 观察头仍保留；原始录制、失败／通过收据、源码快照、PGO profiles、AA失败与AB完整／partial样本不清理。`prepare_native_stage0.py` 保留作输入／观察验证支持，不代表恢复旧 Stage0 实验任务。

其余无复用价值的旧包装器、探针和顶层日志直接删除，临时归档ZIP也已移除；只留删除清单，不留旧文件副本。原始录制、运行时、实验bundle、DLL、数据JSON与固定源快照保留。

```powershell
python tools/repository_check.py list
python tools/repository_check.py verify --require-local
python tools/repository_check.py show "docs/C++模拟器纯tick免检机制核验_2026-11-30.md"
python tools/repository_check.py hash "output/_v1110/verify_callback_watch.py"
```

新克隆缺少本地证据时verify返回partial；严格本地验收使用`--require-local`。保留报告仍可按整理前的路径查询，已删除文件明确标记deleted，不提供恢复。新实验需新计划与边界，不能改旧收据来绕过保护。

旧`oneoff/`与`typed_loop_probe/`已删除：语法/调用点调查由`survey_gd_syntax.py`、`count_api_usage.py`等维护入口承接，RNG与颜色由现行验证/生成工具承接。保留`output/godot_src/`色表来源和`gd_core_py/_colors.py`。必要的11份旧命名辅助工具已从忽略规则中排除，其中`_purepy_arm.py`仍被基准工具导入。

未来实验复用公共worker、估计器、语料与存储接口，差异写入计划，避免按日期复制工具。没有剩余职责的一次性代码删除，只把结论与必要证据留在单一结果目录。
