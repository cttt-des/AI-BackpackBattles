# v0.6.2 — CEA 稳定内核与仓库清理

游戏版本 1.1.10，Windows x64 / AVX2；wheel 需要 CPython 3.14。

- 发布已验收的 CEA 内核：同帧事件/药水顺序修复及后续已接受的性能优化。
- 对相同 DLL 复用原版 914 + 1690 = 2604 场逐事件验收；本次重新检查 EXE、安装 wheel 和运行时 ZIP 的清单与自测。
- 不发布近期专用伤害状态原型：经过同 DLL 校准后，普通构建 CPU/墙钟耗时降低中位数为 −0.47% / +0.74%，区间跨零；没有可信净收益。
- 主分支移除历史实验输出、重复 DLL、Godot 导入缓存和二进制游戏资源，保留稳定源码、版本化文本输入和验证摘要。不重写历史；本地冻结语料与未验收修改保留。
- 打包改为从审核后的 Git 暂存树构建；旧 Cython 扩展继承已验证 v0.6.1 wheel，避免把本地旧管线实验混入发布。

## 下载

- `BackpackSimulator.exe`：独立 GUI。
- `backpack_battles_sim-0.6.2-cp314-cp314-win_amd64.whl`：Python 接口。
- `native-runtime-1.1.10-v0.6.2.zip`：DLL、绑定、运行数据和清单；源码运行时解压到 `dist/native_1_1_10/`。
- `SHA256SUMS.txt`：发布资产哈希。

DLL SHA-256：`cea3c1c81a9294e05f0aac3b609ee4e474aa7019a1bf766ad12c22d876fe4b52`。

未声明与 v0.6.1 相比的统一提速百分比；不同轮负载拟合不能作为代码收益。完整结果见 [发布包验证](https://github.com/cttt-des/BackpackBattles-Simulator/blob/v0.6.2/docs/release_v0.6.2_verification.json) 和 [内核逐事件验收](https://github.com/cttt-des/BackpackBattles-Simulator/blob/v0.6.2/docs/validation/native_1_1_10_full_gate.json)。
