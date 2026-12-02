# 1.1.10 零类型化生成重放配方

本配方重建当前主分支 `v0.6.3`（Step 2.2b）源码树，不编译、不加载 DLL，也不把已有优化重新计作收益。它是文本重放与防篡改门禁入口，**不代表 Step 2.2b 类型化已经具备全自动转换闭包**。

## 输入与来源

- `recipe.json` 绑定仓库 `native_sim_cpp/gd_core/`、`gd_core_items/` 的全部 663 个文件 SHA，不能换成仓库根目录或本地实验树外层的同名目录。
- `gd/` 内 16 份补丁将上述输入适配为本地历史生成器实际读取的输入。每份补丁记录源文件与适配后 SHA；正常重放不依赖本地实验目录。
- 当前仓库生成器已包括限定于 CoreEventBus 当前监听器数组的活长度循环修复。`generator/math_rng.patch` 仅补齐全局 `seed/randi` 到 `math_rng` 的转换；适配前后生成器 SHA 均冻结。
- `builtin_syms.hpp` 及其余 19 份非生成支持文件（含 `gd_rt.hpp`、`gd_rt.cpp`、`engine_wrapper.cpp`、`native_inline_dispatch.hpp`、`native_resolved_dispatch.hpp`、`native_active_cooldowns.hpp` 等）从 `native_sim_cpp/versions/1.1.10/` 显式读取并校验 SHA。
- 目标是 `docs/validation/native_1_1_10_source.json` 所列的全部 714 文件；清单 SHA 为 `a8f01b877e0a546cd2e35f32b8b1b799eb312647d593966bbdda35de7aad8620`，关联已验收 DLL SHA 为 `3539cf4415f7f96053a3635417354801e5e9076b77a8cf67c92149bbc66920a5`。

## 重放范围与限制

隔离生成得到 674 类、2,879 个符号、694 份生成文件；`postgen/` 对 `CoreEvent.hpp`、`CoreEventBus.hpp`、`CoreItem.hpp` 及全部 16 份 shard 共 19 个目标文件记录可读的 unified diff，累计复原 `v0.6.3` 全部正确性与 Step 2.1/2.2b 优化补丁。另在 `output/_v1110/step2_2a_forward_port.py` 验证了机械生成 pass 前移后可将 `postgen/` 体积缩减约 75.4%（`6.88 MB -> 1.69 MB`，`1,906 -> 836` hunks）。

每份补丁必须同时通过完整前图像 SHA、固定行偏移、逐字节上下文/删除行及完整后图像 SHA。无搜索、fuzz、失败回退或整文件重置；全文件删除替换也被拒绝。补丁保留原始 LF/CRLF 和文件末尾换行合同。

`native_sim_cpp/.gitattributes` 禁止 Git 对哈希绑定的 GD、原生成器与配方转换换行；preflight 同时校验权威源树的完整文件集合，未列入清单的新增 shard、头文件或其他文件均会拒绝。

## 使用

在仓库根目录经现有 managed launcher 执行：

```powershell
python output/_v1110/run_native_managed.py native_sim_cpp/tools/rebuild_native_1110.py replay
python output/_v1110/run_native_managed.py native_sim_cpp/tools/rebuild_native_1110.py self-test
python -m unittest discover -s tools/tests -v
```
