# Static v1 catalog

This directory owns the permanent, deterministic metadata exporter. It never
loads a simulator DLL, compiles code, runs a battle, or changes the frozen
`stage0/`, `generation/`, or `versions/` trees.

`generate_catalog.py` reads the exact release runtime (`backpack_native/`
`gd_core_runtime.json`, raw SHA `850d1467…`, canonical JSON SHA `55bdd068…`),
and the bound registration code (`sim.py`, SHA `6fa822d0…`). The519 kind IDs are
the JSON insertion order used by `NativeSimulator._register_runtime`; the492
script IDs describe aliases, not a replacement item ID scheme.

Regenerate with `python -B native_sim_cpp/static_v1/catalog/generate_catalog.py
--corpus`; append `--check` for a byte comparison without writes. These are
source/data operations only. `catalog.json` records source files, exact f64
parameter bits, aliases, fields, and geometry. `corpus_inventory.json` uses the
actual `reference_index(host_observed_plan)`914+1690 roots and hashes each
original `lineups.json`, preserving the existing receipts. It does not query
the unrelated1.1.9 `database/corpus.sqlite` or hash/replay all event streams.

The header API is in `static_v1::catalog`:

- `ItemKind`: exact external registry ID; `ScriptKind`: leaf script identity.
- `item_meta(kind)`: shared `const ItemMetadata&`. `types` is the original
  type mask; `raw_types` retains iteration order. `p` has the exact10 production
  f64 slots. Extra cooldowns, recipes, rotations, cells, and affected groups
  are ordered spans into shared constexpr arrays.
  `item_id` is the external registry ID; `item_index` is the descriptor's
  `getIndex()` field (zero in the current registered runtime), not that ID.
  The real per-battle item book preregisters only descriptors used by both
  placed inventories and their valid gem IDs. Looking up a not-yet-registered
  name creates an identity placeholder with `CoreItemData.fromDict` defaults;
  access to the full global catalog alone must not imply battle registration.
- `ParamKey` (`ParamId` alias): runtime named keys plus literal script keys.
  `params(kind).dam` and `param<ParamKey::dam>(kind)` are typed direct f64 loads;
  the non-template `param(kind,key)` is also O(1) via a member-offset table.
  Missing raw names have f64 positive zero, matching `namedParams.get(key,0.0)`.
- `ParamGroup`: parameter base names. `param_group(kind,key)` returns the
  per-descriptor base, or `None` when that full name is absent. It must not
  replace a missing key by the global first-underscore base.
  `full_param_for_group` keeps the last-inserted full name;
  `has_param_group` implements `hasParam(base)`, distinct from raw name
  presence. Both original and the exact `begins_with` insertion-derived
  `sortedParamNames` orders are retained.
  `param_group_slot` maps the global group ID to a kind-local mutable slot;
  `param_modifier_slot` also preserves the absent-full-key case. Neither is an
  index into the old19-rule12-slot arrays. No-slot is65535. The runtime owns
  spans and any observable absent-group writes; this catalog never drops them.
- `getP_m` remains a runtime operation: `(raw+current_add(default Int0)) *
  current_mult(default Float1)`, using the per-kind parameter group. Cached
  subclass `_readyInit` fields keep their original snapshot points. Do not
  replace them with later live metadata reads.

The accessors expect the caller-certified item/key/positional slot. `None`
sentinels are never valid indices; no repeated finite/index/string checks are
added to hot paths. Field names and script names are cold audit/entry data.
No metadata table belongs in a `BattleState`; states retain a kind/reference.
`has_type(int)` is a descriptor mask query. It does not include an instance's
dynamic/ring types or changed tags. `is_weapon` mirrors descriptor.isWeapon;
`is_bag/is_gem` come from actual inherited method facts. Damage/charge callback
flags preserve method existence even for an empty callback. Source-derived
query owners and full native ancestor chains are recorded in the JSON.
`Magic Ring` and `Superior Ring` have a live `hasStartofBattle` override:
their readonly initial flag isfalse and `start_of_battle_dynamic` istrue;
the Host must dispatch that generated query. Gem/TigerRune chance and
ElephantRune duration overrides are also reflected, not guessed from19 kinds.
Critical0/2 are initial CoreItem defaults, not post-ready snapshots;
block_chance0/flicker_speed1 are compatibility defaults and do not replace
Shield's chanceRng or a sampled flicker velocity. `extra_cooldown(meta,index)`
reads the shared span in O(1), and `kCharacterDefaults` contains all7 registered
class defaults plusvalid; callers retain actual negative-sentinel fallbacks.

One mapping distinction is explicit: raw `animSpeedMin/Max` are not registered
by the public binding. CoreItem's actual ready RNG uses fixed0.8/1.2.
The compatibility fields export that behavior; the JSON retains the unused
scene values separately (`Onion Cutter` is0.7/1.05). Subclass body lowering is
still responsible for its own draws. Runtime rotations describe the binding
input source; assembly must use actual PackedSide cells/charge-frame values,
not overwrite them with a newly reconstructed geometry order.

Metadata availability is not rule support. The inventory currently contains512
of519 items; the7 absent items and3 empty-inventory cases are explicit. The
old19-rule implementation has exactly one nonempty whole-case anchor,
`run1519_r11`; its old proof is not a new static-v1 pass.

For a generated Wave selection, `--support-map PATH` requires a rule-owner JSON
with `closed_item_ids`, `host_effects_closed=true`, and
`body_methods_closed=true`. IDs must close inherited behavior and all reachable
callbacks/common host operations. The selector admits a case only when every
item and gem belongs to that closure; empty inventories are listed separately.
Zero nonempty cases is an error, never a vacuous pass. `wave_selection.json`
always says `native_passed:0` until ROOT executes the actual strict gate.
