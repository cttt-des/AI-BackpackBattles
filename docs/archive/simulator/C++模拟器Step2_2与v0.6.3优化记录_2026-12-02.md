# C++ 模拟器 Step 2.2 与 v0.6.3 优化记录（2026-12-02）

## 1. 范围与基线

本轮继续围绕 `1.1.10` 原生 C++ 模拟器本身（不改动上层训练端或 Python 跨批缓存），承接 `2026-12-01` 已验证实验基线 **`v3_pgo`**（`d9dad837c0c9731a41b19368c4e7a269bb0c8cccb7488603cd91b408b8b11906`）执行 Step 2.2a（机械生成 pass 前移对账）与 Step 2.2b（保持 IEEE-754/NaN 合同与全部公开/容器语义的非 FP 清洁降阶），并将最终经全量门禁与独立审查的成果晋升至主分支发布 **`v0.6.3`**（`libgdcore.dll` SHA-256：`3539cf4415f7f96053a3635417354801e5e9076b77a8cf67c92149bbc66920a5`）。

---

## 2. Step 2.2a：机械代码生成前移（`step2_2a_forward_port.py`）

- 在隔离受管工作区前移实现：`native_inline_call`、基类直接调用（`super.` 去虚化）、`native_scalar_truth` / `native_scalar_eq` / `native_scalar_ne`、`battle_string_literals[]`、静态枚举折叠、`native_inline_get_prop`、`native_array_index` / `set_index`、`native_inline_is_type` 与 `native_resolved_seed`。
- 对照结果（基于当时 `v3_pgo` 生成树 `694` 个生成文件）：**`677/694` 字节级完全一致**，`sym_ids.hpp`/`sym_ids.cpp` 0-diff，`postgen/` 体积由 `6,876,553` 字节（`1,906` hunks）缩减至 `1,690,891` 字节（`836` hunks，其中 `502` hunks 仅为 dead-string 索引偏移，仅 `331` hunks 为非机械改动 + `CoreItem.hpp`），`714/714` 重放输出全数匹配。
- 主分支 `native_sim_cpp/generation/1.1.10/` 已同步更新至对应 `v0.6.3`（`3539cf44...`）的 714 文件重放配方，并通过 `replay`（`714/714`）与 `self-test`（全负向拒绝）。

---

## 3. Step 2.2b：非 FP 降阶方案与独立审查闭环

针对 `cand1b_pgo`（Step 2.1）在 `real200` 回放与 `training` 结算下的双剖析热点（`__emutls_get_address`、`__dynamic_cast`/`typeid`、`call_method`、事件参数/信号表字典热查、`fn_getStacks`、`fn_getGemsNoNull`、无副作用 `CoreHooks` 空转）：

1. **去 TLS / 去 RTTI / 轻量栈常量 Arena（`B1`）**：
   - 将 `GdEnum` 缓存槽迁入 `BattleCtx`（按场生命周期管理），替换 `gd_rt.cpp` `thread_local` 槽；
   - 新增 `BattleArena(uint8_t* stack_buf, size_t stack_bytes)` 与 `eval_static_prop_fallback(...)`，替换全部 shard 中 `674` 处 `static thread_local s_const_ctx`；
   - `native_active_cooldowns.hpp` 与 `engine_wrapper.cpp` 中的 `dynamic_cast` / `&typeid(...)` 替换为 `meta()` / `is_subclass_of()` 与 `ctx.native_hooks_ptr` 指针身份判断（保留非原生/自定义 hooks 回退）。
2. **AST 安全自调用去虚化与静态枚举折叠（`B2`）**：
   - 解析 674 类继承树后仅对零子类覆写（且排除 `NativeBattleHooks::logEvent` 及 `GdObj` 内建方法）的 `this->fn_<m>(...)` 去虚化（共 **`6,300`** 处），并折叠 **`90`** 处 `<Cls>.<Enum>.<Member>` 静态枚举访问。
3. **热对象/容器降本（`B3`）**：
   - `CoreEvent` 增加内联 `native_amount_val_` / `native_damage_val_` 槽及 `native_param_order_` 首次插入顺序标记；禁用 `native_resolved_dispatch.hpp` slot-62 快速直读，仅在 `get_prop(params)` 或插入非 `amount`/`damage` 参数时按真实插入序物化 `f_params`（使用精确 `fnv1a_32` 哈希 `4152741449u` 与 `1508461632u`）；
   - `CoreCharacter::fn_getStacks` / `fn_setStacks` 在按键有序且精确匹配 `CoreBuff` 元数据时直接索引 `entries[buffType - 100]`，否则安全回退；
   - `CoreEventBus` 增加 64 槽信号 ID 缓存及 `native_sig_escaped_` 别名逃逸保护。
4. **宝石直扫与无害 Hook 早退（`B4`）**：
   - `CoreItem::fn_getGemsNoNull` 直接扫描 `f_gems` 计数并预分配结果数组；
   - `native_inline_call` 与 `gd_native_event_hooks_call` 对 `NativeBattleHooks` 的空操作方法（要求 `recv.obj->has_own_method(method) && method != logEvent`）直接早退，完整保留内建函数分派；
   - `CoreItem::fn_addMetric` 与 `CoreCombatLog::fn_createEvent_{Attack,Damage,Heal,LoseHealth,Stack}` 沿用 `v3_pgo` `fn_createEvent` 模式，以 `!gd_native_character_snapshots_are_noop(ctx)` 护栏跳过无用 UI 快照前置循环（基于使用 `NativeBattleHooks` 时内建 `CoreItem` 子类 `isWeapon`/`canBeEmpowered`/`hasCooldown` 无外部副作用的前提）。

**独立审查闭环（`codex-worker` `gpt-6.1-sol` 只读审查）**：
- 初审与复审共识别并逐项关闭：
  - `native_inline_call` 早退补充 `has_own_method(method)` 校验（避免拦截 `get_instance_id`/`has_method` 等内建方法）；
  - `CoreEvent` 补齐 `native_param_order_` 及追加其余键前物化逻辑（完整保留 `params.keys()` 插入序）；
  - `CoreEventBus::set_prop(SYM_GEN_signalIDs_1587)` 补设为 `native_sig_escaped_ = true`（堵住外部保留别名后同长度原地覆写问题），并基于修复后的最终源码重建 `step22b_pgo.dll`（`3539cf44...`）重新全量验收。

---

## 4. 最终版本（`v0.6.3` / `3539cf44...`）实测结果

1. **`200+600` 严格一致性**：
   - `real200`：`200/200` 场结果完全一致（`2e74b45caa87f7ee...`），**`174,920/174,920`** 规范事件流 100% 匹配；
   - `training600`：`600/600` 训练对抗结果全匹配。
2. **`2,604/2,604` 逐事件严格门禁**（[native_1_1_10_full_gate.json](../../validation/native_1_1_10_full_gate.json)）：
   - `base`：`914/914` 通过；`expand`：`1,690/1,690` 通过；`winner_mismatch=0`（逐事件流、`strict_gem_origins`、`strict_item_origins`、自然终局与棱镜站位全通过）。
3. **12 对独立进程校准 ABBA/BAAB（对比已合入的 `v3_pgo` `d9dad837...`，固定真实 200 场）**：
   - **CPU 耗时中位降低**：**+13.27%**（block2 95% 区间 `[12.66%, 14.11%]`，Session 1 `+13.61%` / Session 2 `+13.27%`）；
   - **Wall 耗时中位降低**：**+12.58%**（block2 95% 区间 `[9.83%, 15.43%]`）；
   - **Cycles 中位降低**：**+12.28%**（block2 95% 区间 `[11.73%, 13.05%]`）；
   - `credible_common_improvement = true`（全部零包络检查通过）；
   - 配对 `场/秒`（每臂等效 800 场 × 12 对）：`v0.6.3` CPU 中位 **263.73 场/s**（极值 190.51 ~ 316.49），Wall 中位 **222.47 场/s**（极值 144.85 ~ 303.10）；同批 `v3_pgo` CPU 中位 231.07 场/s（168.57 ~ 270.76），Wall 中位 201.52 场/s（129.61 ~ 256.86）。
   - （参考：此前修补前同系列候选 `7ff8f2ec...` 在更高频率窗口曾相对 `cand1b_pgo` CPU 降低 +10.47% / 相对 `v3_pgo` +11.76%，实测训练局吞吐 335.10 场/s vs `v3_pgo` 305.33 场/s；最终发布包全部正式门禁与 ABBA 均绑定 `3539cf44...`。）
