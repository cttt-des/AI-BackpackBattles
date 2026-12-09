#pragma once
// The assembly portion of engine_wrapper.cpp:1126-1248, using static state.
// Child rule callbacks are mandatory explicit hooks; there is no production
// no-op overload or dynamic fallback. Replay install/prepare/activate belong to
// later phases and must not be inferred from an AfterAssembly result.
#include "battle_state.hpp"
#include "geometry_runtime.hpp"
#include <cmath>
#include <span>

namespace static_v1::battle {

inline Result failure(Error error, Phase phase, EntityId entity = kNoEntity,
                      std::int16_t side = -1, std::int32_t index = -1) noexcept {
    return {error, phase, entity, side, index};
}
inline Result item_failure(const BattleState& s, Error error, Phase phase,
                           EntityId id) noexcept {
    if (!s.valid_item(id)) return failure(error, phase, id);
    const auto& i = s.item(id);
    return failure(error, phase, id, i.side, i.input_index);
}
inline bool has_type(const BattleState& s, EntityId id, std::int32_t type) noexcept {
    return type >= 0 && type < 64 && (s.item(id).types & (std::uint64_t{1} << type));
}
inline bool can_be_empowered(const BattleState& s, EntityId id) noexcept {
    const auto& m = s.meta(id);
    return has_type(s,id,4) && (m.min_damage > 0.0 || (s.item(id).tags & 1));
}
inline bool can_affect(const BattleState& s, EntityId source, EntityId target,
                       std::uint8_t color = 0) noexcept {
    if (color != 0) return false; // No selected class overrides colors 1..3.
    const auto& a = s.item(source);
    const auto& b = s.item(target);
    const auto& m = s.meta(target);
    switch (a.item_id) {
        case 10: return m.can_modify_chance;
        case 14: case 407: return m.has_type(3);
        case 51: case 186: return m.has_type(2) && a.item_id != b.item_id;
        case 128: return (m.gained_stacks & 256) != 0;
        case 135: case 499: return can_be_empowered(s, target);
        case 204: return m.has_type(22);
        case 245: return m.can_activate; // inherited Goobert.canAffect
        case 319: return m.has_start_of_battle;
        case 473: return m.has_inventory_duration;
        case 475: return ((m.gained_stacks | m.used_stacks) & 254) != 0;
        default: return false;
    }
}
inline bool can_apply_inside(const BattleState& s, EntityId bag, EntityId target) noexcept {
    const auto& m = s.meta(target);
    if (s.item(bag).item_id == 168) return m.cooldown != 0.0 && !m.is_bag;
    if (s.item(bag).item_id == 448) return m.can_activate && !m.is_bag;
    return false;
}

inline EntityId spatial_lookup(const SideState& side, Cell cell) noexcept {
    if (side.fast_grid_count == side.filled_cells.count && side.filled_cells.count > 0) {
        if (static_cast<std::uint16_t>(cell.x) < 16u && static_cast<std::uint16_t>(cell.y) < 16u)
            return side.fast_grid[static_cast<std::size_t>(cell.y) * 16u + static_cast<std::size_t>(cell.x)];
    }
    for (std::uint32_t i = 0; i < side.filled_cells.count; ++i)
        if (side.filled_cells[i].cell == cell) return side.filled_cells[i].entity;
    return kNoEntity;
}
inline bool spatial_set(GrowingList<SpatialEntry>& map,
                        Cell cell, EntityId id) noexcept {
    for (std::uint32_t i = 0; i < map.count; ++i) {
        if (map[i].cell == cell) { map[i].entity = id; return true; }
    }
    return map.push({cell, id});
}
inline bool spatial_set_filled(SideState& side, Cell cell, EntityId id) noexcept {
    if (!spatial_set(side.filled_cells, cell, id)) return false;
    if (static_cast<std::uint16_t>(cell.x) < 16u && static_cast<std::uint16_t>(cell.y) < 16u)
        side.fast_grid[static_cast<std::size_t>(cell.y) * 16u + static_cast<std::size_t>(cell.x)] = id;
    side.fast_grid_count = side.filled_cells.count;
    return true;
}
inline Result items_in_cells(const BattleState& s, std::uint8_t side_index,
                             Span cells, ItemList& out) noexcept {
    out.count = 0;
    const auto& side = s.sides[side_index];
    if (std::size_t(cells.offset) + cells.count > side.cell_count)
        return failure(Error::InvalidGeometrySpan, Phase::Placement, kNoEntity, side_index);
    for (std::uint32_t c = 0; c < cells.count; ++c) {
        const EntityId id = spatial_lookup(side, side.cells[cells.offset + c]);
        if (id != kNoEntity && s.item(id).placed && !out.push_unique(id))
            return item_failure(s, Error::AffectedCapacity, Phase::Placement, id);
    }
    return success(Phase::Placement);
}
inline bool cell_intersection(const SideState& side, Span a, Span b) noexcept {
    for (std::uint32_t i = 0; i < a.count; ++i)
        for (std::uint32_t j = 0; j < b.count; ++j)
            if (side.cells[a.offset + i] == side.cells[b.offset + j]) return true;
    return false;
}
inline std::int32_t metadata_index(const BattleState&,std::int32_t id) noexcept { return id; }

inline void initialize_character(BattleState& s, std::uint8_t side_index) noexcept {
    auto& c = s.characters[side_index];
    const auto& input = *s.sides[side_index].input.source;
    const auto& defaults = catalog::kCharacterDefaults[std::size_t(input.char_class)];
    c.id = side_index;
    c.opponent = kNoEntity;
    c.invulnerability_item = c.auto_rage_item = kNoEntity;
    c.side = side_index;
    c.char_class = input.char_class;
    // CoreCharacter._init creates these four adapters in this exact order.
    c.accuracy_rng = BalancedRng::defaults();
    c.accuracy_rng.initialize(&s.rng.core);
    c.crit_rng = BalancedRng::defaults();
    c.crit_rng.initialize(&s.rng.core);
    c.crit_resistance_rng = BalancedRng::defaults();
    c.crit_resistance_rng.initialize(&s.rng.core);
    c.stun_resistance_rng = BalancedRng::defaults();
    c.stun_resistance_rng.initialize(&s.rng.core);
    c.max_health = c.cur_health = input.health >= 0.0 ? input.health : defaults.health;
    c.temp_max_health_gain = 1.0;
    const double stamina = input.stamina >= 0.0 ? input.stamina : defaults.stamina;
    c.base_max_stamina = input.base_max_stamina >= 0.0 ? input.base_max_stamina : stamina;
    c.max_stamina = c.cur_stamina = stamina;
    c.base_stamina_regen = c.stamina_regen = input.regen >= 0.0 ? input.regen : defaults.regen;
    c.healing_efficiency = c.empower_damage = 1.0;
    c.melee_spikes_limit = c.melee_vampirism_limit = 1.0;
    c.rage_wait = c.invul_wait = c.idle_animation_left = 1.0;
    c.attack_sound_ready_time = -1.0;
    for (std::size_t b = 0; b < kStackCount; ++b) {
        c.buff[b].origin = kNoEntity;
        c.buff[b].timer.time_left = -1.0;
        c.buff[b].timer.wait_time = 1.0;
        c.buff[b].timer.target = side_index;
        c.buff[b].max_stacks = b == 0 ? 100000 : 10000;
        c.buff[b].timer_member_epoch = -1;
    }
    c.spike_source.origin = c.poison_source.origin = side_index;
    c.spike_source.types[0] = 104; c.poison_source.types[0] = 108;
    c.spike_source.type_count = c.poison_source.type_count = 1;
    c.spike_source.min_damage = c.spike_source.max_damage = 1.0;
    c.poison_source.min_damage = c.poison_source.max_damage = 1.0;
    c.spike_source.accuracy = c.poison_source.accuracy = 100.0;
    c.spike_source.flags = c.poison_source.flags = 33;
    c.spike_source.initialized = c.poison_source.initialized = true;
}

inline void initialize_item_defaults(ItemState& i, EntityId id) noexcept {
    i.id = id; i.host = kNoEntity; i.socket_index = 255;
    i.descriptor_kind=65535;
    i.crafted = -1; i.owner_type = 13;
    i.bonus_damage_factor = i.stamina_factor = i.cooldown_speed = 1.0;
    i.crit_severity = 2.0;
    i.cooldown_changed_epoch = i.cooldown_blocked_epoch = -1;
    i.damage_source.origin = kNoEntity;
    for (std::size_t n = 0; n < 8; ++n) i.gems[n] = kNoEntity;
    for (std::size_t n = 0; n < kStackCount; ++n) i.buff_power[n] = 1.0;
}

inline void initialize_weapon_source(BattleState& s, EntityId id) noexcept {
    auto& i = s.item(id);
    const auto& m = s.meta(id);
    if (!m.is_weapon) return;
    auto& d = i.damage_source;
    d.origin = id;
    // CoreDamageSource.setItem checks Ranged, then Melee, then Effect.
    if (m.has_type(20)) d.types[d.type_count++] = 1;
    if (m.has_type(19)) d.types[d.type_count++] = 0;
    if (m.has_type(21)) d.types[d.type_count++] = 2;
    if (!d.type_count) d.types[d.type_count++] = 2;
    bool physical = false;
    for (std::uint8_t n = 0; n < d.type_count; ++n)
        if (d.types[n] == 0 || d.types[n] == 1) physical = true;
    d.flags = physical ? 63 : 41;
    // At weapon ready the item is not placed, bonuses are zero and factor one:
    // getMin/MaxDamage still perform ceil -> round -> max(0) before setDamage.
    const double low = std::round(std::ceil(i.damage_min));
    const double high = std::round(std::ceil(i.damage_max));
    d.min_damage = low > 0.0 ? low : 0.0;
    d.max_damage = high > 0.0 ? high : 0.0;
    d.accuracy = i.accuracy; d.initialized = true;
}

// Hooks contract: Result ready(state,id), added(state,id),
// affected_added(state,source,target,color). ready executes the selected child
// _readyInit body after its parent ready. added executes onAddToInventory and
// the StaminaSack addToInventory tail (which queues, rather than flushes, work).
// A hook must not silently accept unsupported behavior.
template<class Hooks> Result create_item(BattleState& s, std::uint8_t side,
    std::int32_t input_index, const packed_input::PackedItem& packed,
    bool gem, Hooks& hooks, EntityId& result) {
    const auto mi = metadata_index(s, packed.item_id);
    if (mi < 0) return failure(Error::MissingMetadata, Phase::Descriptor,
                               kNoEntity, side, input_index);
    if (s.item_count >= s.items.size()) return failure(Error::EntityCapacity,
        Phase::Setup, kNoEntity, side, input_index);
    const EntityId id = static_cast<EntityId>(s.item_count++ + 2);
    result = id;
    auto& i = s.item(id);
    const auto& m = catalog::kItems[std::size_t(mi)];
    initialize_item_defaults(i, id);
    // The internal wire kind selects the source declaring class;it is not a
    // GDScript descriptor value. Own init_fields runs after the common base
    // defaults and before setup copies descriptor/crafted/side/RNG values.
    i.item_id=packed.item_id;i.meta_index=static_cast<std::uint16_t>(mi);
    if constexpr(requires { hooks.initialize_rule_fields(id); })hooks.initialize_rule_fields(id);
    // CoreItem.setup,shard_00:1437: descriptor is assigned before the
    // chance adapter is constructed. Own init_fields above still sees null.
    i.descriptor_kind=static_cast<std::uint16_t>(packed.item_id);
    i.side = side; i.types = m.types; i.tags = m.tags;
    i.input_index = input_index;
    if (packed.crafted >= 0) i.crafted = packed.crafted;
    s.phase = Phase::Setup;
    i.chance_rng = BalancedRng::defaults();
    i.chance_rng.initialize(&s.rng.core);
    // BalancedRange construction does not draw; setup then replaces chanceRng
    // sceneDepth-1 times. Each replaced adapter's constructor still draws.
    for (std::int32_t n = 1; n < m.scene_depth; ++n) {
        i.chance_rng = BalancedRng::defaults();
        i.chance_rng.initialize(&s.rng.core);
    }
    i.base_cooldown_override = m.cooldown;
    i.cooldown_duration = m.cooldown;
    i.damage_min = m.min_damage; i.damage_max = m.max_damage;
    i.accuracy = m.accuracy; i.critical_chance = m.critical_chance;
    i.critical_multiplier = m.critical_multiplier;
    i.stamina_cost = m.stamina_cost; i.block = m.block; i.block_chance = m.block_chance;
    const auto sockets = packed.n_sockets >= 0 ? packed.n_sockets : m.sockets;
    if (sockets < 0 || sockets > 8)
        return item_failure(s, Error::InvalidSocket, Phase::Setup, id);
    i.socket_count = static_cast<std::uint8_t>(sockets);
    i.owner_type = gem ? 7 : (side == 0 ? 1 : 3);
    i.face_direction = ((packed.rotation / 90) % 4 + 4) % 4;
    i.rotation = static_cast<double>(i.face_direction) * 3.14159265358979323846 * 0.5;
    for (std::size_t n = 0; n < 4; ++n)
        i.charge_frame[n] = {packed.charge_frame_x, packed.charge_frame_y};
    auto& storage = s.sides[side];
    const auto append_cells = [&](input::CellView cells) -> Span {
        const auto first = static_cast<std::uint32_t>(storage.cells.size());
        for (std::size_t n=0;n<cells.count;++n) {
            const auto c=cells[n];storage.cells.push_back({c.x,c.y});
        }
        storage.cell_count=static_cast<std::uint32_t>(storage.cells.size());
        return {first,static_cast<std::uint32_t>(cells.count)};
    };
    if (gem) {
        const auto first=static_cast<std::uint32_t>(storage.cells.size());
        storage.cells.push_back({0,0});storage.cell_count=static_cast<std::uint32_t>(storage.cells.size());
        i.occupied={first,1};i.collision={first,1};
    } else {
        const auto& view=storage.input;
        i.occupied=append_cells(view.occupied(packed));
        i.collision=append_cells(view.collision(packed));
        // The bridge dictionary replaces duplicate colour entries. Colours
        // outside the four common queries remain in the borrowed raw view.
        for (const auto& group:view.affected(packed))
            if(group.color>=0&&group.color<4)
                i.affected_cells[group.color]=append_cells(view.cells(group.offset,group.count));
    }
    geometry::initialize_item(s,id);
    s.phase = Phase::Ready;
    bool visual_rng = true;
    if constexpr (requires { hooks.visual_rng_enabled(); }) visual_rng = hooks.visual_rng_enabled();
    if (visual_rng && m.flicker_ani) {
        i.flicker_delay = s.rng.core.randf_range(m.flicker_min_dist, m.flicker_max_dist);
        i.flicker_pending = true;
    }
    if (visual_rng && m.connector_ready_roll) (void)s.rng.core.randf_range(0.9, 1.1);
    if (visual_rng && m.gem_roll) (void)s.rng.core.randf_range(0.0, 10.0);
    i.pre_damage_early = m.pre_damage_early; i.pre_damage_late = m.pre_damage_late;
    i.dealt_damage = m.dealt_damage; i.charge_received = m.charge_received;
    i.charge_left = m.charge_left;
    initialize_weapon_source(s, id);
    auto r = hooks.ready(s, id);
    if (!r) return r;
    return success(Phase::Ready);
}

template<class Hooks> Result place_item(BattleState& s, EntityId id, Hooks& hooks) {
    s.phase = Phase::Placement;
    auto& item = s.item(id);
    auto& side = s.sides[item.side];
    const bool bag = s.meta(id).is_bag;
    for (std::uint32_t n = 0; n < item.occupied.count; ++n) {
        const auto cell = side.cells[item.occupied.offset + n];
        if (bag ? !spatial_set(side.bag_cells, cell, id) : !spatial_set_filled(side, cell, id))
            return item_failure(s, Error::GeometryCapacity, Phase::Placement, id);
    }
    if (!side.inventory.push(id)) return item_failure(s, Error::EntityCapacity, Phase::Placement, id);
    item.placed = true; item.placed_by_player = false;
    geometry::cache_affected_cells(s,id);
    // CoreItem.addToInventory queries colors sequentially. Affected queries use
    // cell order, deduplicate by entity identity, and exclude bags via filledCells.
    for (std::uint8_t color = 0; color < 4; ++color) {
        ItemList candidates{};
        auto r = geometry::items_in_points(s,item.side,geometry::cached_points(s,id,color),candidates);
        if (!r) return r;
        for (const EntityId target : candidates) if (hooks.can_affect(id, target, color)) {
            if (!item.affected[color].push_unique(target))
                return item_failure(s, Error::AffectedCapacity, Phase::Placement, id);
            r = hooks.affected_added(s, id, target, color);
            if (!r) return r;
        }
    }
    auto r = hooks.added(s, id);
    if (!r) return r;
    // CoreGrid.addItem snapshots only length, including the new item itself.
    // All selected callbacks retain the list; values are still read live here.
    const std::uint32_t length = side.inventory.count;
    for (std::uint32_t n=0;n<length;++n)hooks.item_added(side.inventory[n],id);
    return success(Phase::Placement);
}

inline void recalculate_max_stamina(BattleState& s, std::uint8_t side) noexcept {
    auto& c = s.character(side);
    c.stamina_update_queued = false;
    c.max_stamina = c.base_max_stamina;
    for (const EntityId id : s.sides[side].inventory)
        if (s.item(id).item_id == 435) c.max_stamina = c.max_stamina + 1.0;
    c.cur_stamina = c.max_stamina;
}

// Called once after input authentication and before Host.reset(). No metadata
// or geometry is expanded into an intermediate maximum-sized Scene object.
inline Result begin(const input::SceneView& scene,BattleState& out,bool training_start=true) {
    if(!scene.validated||!scene.options)return failure(Error::InputNotCommitted,Phase::Input);
    if(const auto checked=geometry::validate(scene);!checked)return checked;
    if(!out.reset(scene.entity_count-2))return failure(Error::EntityCapacity,Phase::Input);
    out.options=*scene.options;out.training_start=training_start;
    out.max_time=out.options.max_time>0.0?out.options.max_time:180.0;
    for(std::uint8_t side=0;side<2;++side)out.sides[side].input=scene.sides[side];
    // Both inventories register descriptors before the first ready/placement.
    for(const auto& side:scene.sides)for(const auto& packed:side.items) {
        if(packed.storage)continue;
        out.register_descriptor(std::size_t(packed.item_id));
        for(std::size_t g=0;g<packed.n_gems;++g)
            if(packed.gems[g]>=0)out.register_descriptor(std::size_t(packed.gems[g]));
    }
    out.phase=Phase::Input;return success(Phase::Input);
}

template<class Hooks> Result assemble(const input::SceneView& scene,BattleState& out,Hooks& hooks) {
    // begin() and the public entrance own validation/reset. Internal IDs/spans
    // have been certified; this path executes source lifecycle operations.
    // The closed C ABI creates every inventory member here;combat exposes only
    // readonly inventory views. Reserve the certified actual count before any
    // ready/add callback can borrow a captured-length view of its live slots.
    for(std::uint8_t side=0;side<2;++side)
        if(!out.sides[side].inventory.reserve(scene.sides[side].placed_count))
            return failure(Error::InputCapacity,Phase::Input,kNoEntity,side);
    out.phase=Phase::Context;
    out.rng.core=RngStream::core_initialized(static_cast<std::int64_t>(out.options.seed));
    out.rng.math=RngStream::seeded(out.options.seed);
    out.phase=Phase::Character;initialize_character(out,0);
    if(out.options.reseed_after_player_character)out.rng.core.set_seed(out.options.seed);
    else {
        initialize_character(out,1);
        out.characters[0].opponent=1;out.characters[1].opponent=0;
    }
    for(std::uint8_t side=0;side<2;++side) {
        if(side==1&&out.options.reseed_after_player_character) {
            out.phase=Phase::Character;initialize_character(out,1);
            out.characters[0].opponent=1;out.characters[1].opponent=0;
        }
        const auto& view=scene.sides[side];
        for(std::size_t n=0;n<view.items.size();++n) {
            const auto& packed=view.items[n];if(packed.storage)continue;
            EntityId id=kNoEntity;
            auto r=create_item(out,side,static_cast<std::int32_t>(n),packed,false,hooks,id);
            if(!r)return r;
            if(packed.n_placement_effects)
                hooks.crafted_effects(id,{packed.effects+packed.n_effects,packed.n_placement_effects});
            r=place_item(out,id,hooks);if(!r)return r;
            for(std::uint8_t slot=0;slot<packed.n_gems;++slot) {
                if(packed.gems[slot]<0)continue;
                abi::PackedItem pi{};pi.item_id=packed.gems[slot];pi.crafted=-1;pi.n_sockets=-1;
                EntityId gem=kNoEntity;
                r=create_item(out,side,static_cast<std::int32_t>(n),pi,true,hooks,gem);if(!r)return r;
                // Every valid gem is constructed/readied even beyond the host's
                // effective socket count. setGem simply does not attach it.
                if(slot>=out.item(id).socket_count)continue;
                auto& g=out.item(gem);g.owner_type=7;g.host=id;g.socket_index=slot;
                g.occupied.count=0;out.item(id).gems[slot]=gem;
                hooks.gem_attached(id,slot,gem);
            }
            if(packed.n_effects)hooks.crafted_effects(id,{packed.effects,packed.n_effects});
            if(!hooks.good())return item_failure(out,Error::HookRejected,Phase::Placement,id);
        }
        auto& order=out.sides[side].ordered;
        if(!view.activation_order.empty()) {
            for(const auto index:view.activation_order)
                if(!order.push(out.sides[side].inventory[std::size_t(index)]))
                    return failure(Error::InputCapacity,Phase::Placement,kNoEntity,side);
        } else if(!order.copy_active_from(out.sides[side].inventory))
            return failure(Error::InputCapacity,Phase::Placement,kNoEntity,side);
    }
    for(std::uint8_t side=0;side<2;++side) {
        auto& c=out.characters[side];const auto& in=*scene.sides[side].source;
        if(out.training_start&&in.snapshot_stamina<0.0)recalculate_max_stamina(out,side);
        if(in.snapshot_stamina>=0.0) {
            c.base_max_stamina=in.base_max_stamina>=0.0?in.base_max_stamina:5.0;
            c.max_stamina=c.cur_stamina=in.snapshot_stamina;
        }

    }
    out.phase=Phase::AfterAssembly;out.schema_version=1;return success();
}
} // namespace static_v1::battle

