# 版本化稳定内核

`1.1.10/` 是 CEA 发布 DLL 对应的冻结源码快照，714 个文件与 `docs/validation/native_1_1_10_source.json` 逐文件绑定。它与根目录旧 C++ 管线分别维护。不要修改该快照来保存实验，也不要提交编译产物。

普通重建（MinGW g++、Python、psutil）：

```powershell
python tools/build_native_runtime.py --cxx D:/mingw64/bin/g++.exe
```

脚本始终新编译、最多两路 BelowNormal、预留约 2 GiB 内存，中间文件只在 `D:/CodexNativeBuilds/work`，成功或失败均清理。输出默认到 `dist/native_unverified/`，不会覆盖稳定运行时。

普通重建不复现历史 PGO 配置和 profile，不能冒用 CEA 的 DLL 哈希或验收证明。要使用已经验收的发行二进制，请下载 v0.6.2 的原生运行时 ZIP；新 DLL 需要独立验证。
