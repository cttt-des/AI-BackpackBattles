# Initial four-kind integration

`compile_rules.py` compiles whole entry bodies and reachable own helpers with
actual leaf dispatch and lexical `.super` dispatch. `host_contract.json` selects
the four kinds required by `run1156_r1`: Leather Bag251, Sewing Case388,
Stone439 and Wooden Sword516. It emits98 leaf-specialized methods and full519
typed tables. These are executable bodies,not ninety covered item kinds.

The report separately records `body_closed_item_ids` and `closed_item_ids`.
The checked-in contract keeps `host_effects_closed=false`; therefore admission
stays empty until ROOT accepts the Host implementation and its integration.
Every source method records its effective/repository source identity and AST
digest. Native correctness,whole-case coverage and speed remain separate gates.

## Build seam

Generate `rules.hpp` next to this file,or reproduce the same `static_v1` tree in
the existing managed work directory. Its relative includes reference the sibling
`runtime` and `catalog` directories. Include it before defining
`kernel::Runtime`,then include `host_methods.inc` inside that class body.

Call `reset_generated_rules()` after `battle::begin` and before assembly on each
run. A single actual-entity index maps to a kind-local slot;Stone-family state
is sized only for actual kinds22/23/24/439 and SewingCase state only for388.
The one shared base SourceId field is sized by actual entity count,not1152.
Reset reads the already authenticated Packed views in constructor order rather
than uninitialized ItemState IDs. Overlapping state-owning source ancestors
are rejected by generation until a most-derived typed aggregate is provided.
It preserves no prior run result or assembled inventory. The base method
`Construction::rule` remains visible for the common port while typed overloads
provide generated states. No production dynamic object is introduced.

ROOT's cold entrance must reject unsupported kinds,gems and crafted effects
before any generated table access. `generated::body_closed` is a body linkage
table,not permission to bypass Host acceptance. Optional absent entries such as
`canApplyEffect` on a non-bag remain null and must never be invoked as bag hooks.

## Required Runtime routing

| Existing point | Generated Host route |
| --- | --- |
| ready callback,after source-ready RNG/visual registration | `rule_ready(id)` |
| can_affect(source,target,color) | `rule_can_affect(source,target,color)` |
| bag inside predicate | `rule_can_apply_inside(bag,target)` |
| initial placement affected callback | `rule_affected_added(source,target,color)` |
| inventory snapshot callback | `rule_item_added(source,target)` |
| full prepare | `rule_prepare(id)` |
| pre/start/post/end item passes | `rule_pre_combat_start`, `rule_combat_start`, `rule_post_combat_start`, `rule_combat_end` |
| actual cooldown effect body | `rule_cooldown(id)` |
| trigger ordering priority | `rule_trigger_priority(id)` |
| initial inventory-add tail | `rule_on_add_to_inventory(id)` |
| damage Behavior callback | `rule_behavior_damage(id,behavior,result)` |

The original inventory remains unchanged;only its callback dispatch changes.
The place-item inventory loop must dispatch each complete `onItemAdded` once.
Do not also run its former hand-ported four-color loop before the generated
callback. Keep the distinct initial `addToInventory` affected loop.

Do not invoke `startup_storage.prepare_common_item` in addition to generated
`prepare`: that would reset adapters and run child callbacks twice. Likewise
remove assembly's old eager `affected_inside_items` population. Actual
`Bag.prepare` builds that cache and then calls parent prepare exactly once.
The source appends to this cache on repeated prepare rather than clearing it.

## Source boundaries implemented in host_methods.inc

* Core ready (`gd_core/CoreItem.gd:766`) draws and delayed registration already
  execute in `lifecycle.create_item`;the bridge only adds Item's `has_method`
  flags (`gd_core_items/Item.gd:401`). Bag ready's extra branch is empty
  (`gd_core_items/Bag.gd:211`). No ready RNG is repeated.
* Bag prepare and inventory callbacks (`Bag.gd:117,148,160`) preserve inside
  order,leaf `canApplyEffect` dispatch and exactly one parent call. Sewing
  Case's actual predicate and speed/amplification loop are AST emitted.
* Core color callbacks (`CoreItem.gd:3273,3286`) query every color before any
  added callback,commit in color order,and preserve removal order. Explicit
  color-specific predicate entries and affected callbacks are in the closure.
* `CoreDamageSource.new().setItem(self)` (`CoreDamageSource.gd:74`) owns one
  embedded per-item source. This initial backend rejects factory escape,
  a different receiver,repeated factory expressions or use outside ready.
  SourceId maps to entity identity,not a DamageResult or event ID. Null is-1.
* Stamina (`CoreItem.gd:508`, `CoreCharacter.gd:956`) emits character pre-use,
  clamps,emits used signals,then updates item metrics;insufficient use logs
  before cooldown snapshot and owner-side count. The return is Int0/Int1.
* Damage (`CoreItem.gd:1479`) calls the common typed damage engine with null
  parent;its synchronous pre/dealt dispatch must forward to generated callbacks.
  Stone's `preHit`,ammunition decrement,consume and hit hook are AST emitted.
* Block removal (`CoreItem.gd:1413`) preserves opponent attribution,null parent,
  integer conversion,and damage counting from the returned negative stack event.
* Activation (`CoreItem.gd:970`) preserves the per-frame limit,event/null return,
  signal before metric,snapshot and sound/scene/character RNG sequence.
  Consume (`CoreItem.gd:2870`) keeps its DamageResult and consume flag,then marks
  consumed;after-effect (`CoreItem.gd:917`) only consumes when its Boolean allows.
* `character()` maps to `rule_character(self)`/`char_side(self)`,never the old
  `character(int side)` overload. Named/raw parameters stay F64;registry kind is
  obtained from `rule_kind`,not an unrelated legacy enum.
* Trigger priority (`CoreItem.gd:321`) is the base Int `Priority.Normal=0`
  (`CoreConst.gd:282`);the actual four source lineages own no override.
  `onAddToInventory` (`CoreItem.gd:3137`) is an explicit generated empty entry,
  rather than a runtime consumer omitted from the body manifest.

The first four classes own no signal connection through the separate
`combatConnections` list;common frame end disconnects the bus first. The current
bridge's end path relies on that bounded contract. It is not proof for future
signal-based classes or arbitrary live geometry mutation. Likewise the fixed
inside view is certified only for the current immutable preparation loop.

ROOT must still compile and run the complete fixture,event/RNG/state comparison
before enabling whole-item admission. No native code was run by this generator
subtask.

`compile_rules.py --scan-all` ignores the selected target IDs in memory only.
It scans all519 with the same Host atoms and reports candidate bodies and ranked
blocking mechanisms without modifying the formal contract or admitting kinds.
The current declared-entry candidates number9;the extra five are Box of Riches,
Coins,Customer Card,Puzzlebag S and Random Loadout Bag. This is not a claim that
the public Runtime's entire consumer surface or any new whole case has passed.
