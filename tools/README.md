# 工具入口

当前维护命令按用途选择；参数用各入口`--help`核对。不要从逐轮脚本名称推断哪个是当前版本。

| 用途 | 维护入口 |
|---|---|
| 稳定原生源码普通构建 | `build_native_runtime.py` |
| 1.1.10 零类型化源码重放与拒绝门禁 | `native_sim_cpp/tools/rebuild_native_1110.py`；经 `output/_v1110/run_native_managed.py` 执行，范围与限制见配方 README |
| 发布打包与校验 | `build_native_release.py`、`verify_native_release.py` |
| 解包快照校验 | `verify_decompiled_sources.py` |
| 采集/记录语料 | `corpus_fold.py`、`corpus_check.py`、`corpus_stats.py`、`corpus_recover.py` |
| 旧Python/Cython生成及一致性 | `gd_to_py.py`、`build_cython.py`、`verify_oracle.py`、`canonical_events.py`、`compare_events.py`等；版本见`docs/version_alignment.md` |
| 整理清单与证据核验 | `repository_check.py`：list、verify、show、hash；只读，不运行旧代码 |

## 本机1.1.10支持模块

`output/_v1110`保留40份Python，包括managed存储、并行预算、备份索引、Windows计数/采样、真实语料入口，以及最终worker/估计器、验证/分析与必要import闭包，另保留4份直接C++夹具。精确路径和用途在整理清单的`retained`。部分旧命名模块是被动import或测量实现的审计依据；其main仍可能因旧boundary拒绝运行，不能当作新任务入口。

其余无复用价值的旧包装器、探针和顶层日志直接删除，临时归档ZIP也已移除；只留删除清单，不留旧文件副本。原始录制、运行时、实验bundle、DLL、数据JSON与固定源快照保留。

```powershell
python tools/repository_check.py list
python tools/repository_check.py verify --require-local
python tools/repository_check.py show "docs/C++模拟器纯tick免检机制核验_2026-11-30.md"
python tools/repository_check.py hash "output/_v1110/verify_callback_watch.py"
```

新克隆缺少本地证据时verify返回partial；严格本地验收使用`--require-local`。保留报告仍可按整理前的路径查询，已删除文件明确标记deleted，不提供恢复。新实验需新计划与边界，不能改旧收据来绕过保护。

旧`oneoff/`与`typed_loop_probe/`已删除：语法/调用点调查由`survey_gd_syntax.py`、`count_api_usage.py`等维护入口承接，RNG与颜色由现行验证/生成工具承接。保留`output/godot_src/`色表来源和`gd_core_py/_colors.py`。必要的11份旧命名辅助工具已从忽略规则中排除，尤其`_purepy_arm.py`仍被基准与训练评估器实际导入。

未来实验复用公共worker、估计器、语料与存储接口，差异写入计划，避免按日期复制工具。没有剩余职责的一次性代码删除，只把结论与必要证据留在单一结果目录。
