#pragma once
// Strict common-state migration from the frozen Stage0 field contract. Storage
// ownership changes here; lifecycle defaults and rule execution belong to Host.
#include "types.hpp"
#include "rng.hpp"
#include "active_storage.hpp"
#include "growing_list.hpp"
#include "input_view.hpp"
#include "../catalog/catalog.hpp"
#include "../generator/charge_ref.hpp" // Shared CellF64/CellView; no charge state is embedded here.
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <array>
#include <limits>
#include <type_traits>
#include <vector>

namespace static_v1 {
namespace packed_input = stage0::packed_input; // ABI/constants only, no validators.
}
namespace static_v1::battle {
using static_v1::EntityId;
using static_v1::EventId;
inline constexpr EntityId kNoEntity = no_entity;
inline constexpr EventId kNoEvent = no_event;
// Valid Item EntityIds are 2..no_entity-1. This is an identity bound,not an
// allocation/initialization size and not the former64-top-level packet bound.
inline constexpr std::size_t kMaxItems = std::size_t(no_entity)-2;
inline constexpr std::size_t kMaxMetadata = catalog::kItemCount;
inline constexpr std::size_t kMaxParams = 32;
inline constexpr std::size_t kMaxTimers = 16;
inline constexpr std::size_t kStackCount = 11;
inline constexpr std::size_t kItemMetricCount = 80;
inline constexpr std::size_t kItemStatCount = 10;
inline constexpr std::size_t kDamageTypeSlots = 109;
constexpr bool supported_damage_type(std::int32_t value) noexcept {
    return (value >= 0 && value <= 3) || value == 98 || value == 99 || value == 104 || value == 108;
}
enum class Phase : std::uint8_t {
    Empty, Input, Context, Character, Descriptor, Setup, Ready, Placement,
    Gems, AfterAssembly, ReplayInstall, Prepare, Activate, Frame, Finalize
};
enum class Error : std::uint16_t {
    Ok, InputNotCommitted, InputCapacity, UnknownItem, MetadataCapacity,
    DuplicateMetadata, MissingMetadata, InvalidMetadata, EntityCapacity,
    GeometryCapacity, AffectedCapacity, InvalidGeometrySpan, InvalidSocket,
    UnsupportedCraftedEffects, UnsupportedExtensionGeometry, HookRejected,
    UnsupportedCharacterDefault, InvalidActivationOrder, InvalidLifecycle, NonFinite
};
struct Result {
    Error error;
    Phase phase;
    EntityId entity;
    std::int16_t side;
    std::int32_t input_index;
    explicit operator bool() const noexcept { return error == Error::Ok; }
};
inline constexpr Result success(Phase phase = Phase::AfterAssembly) noexcept {
    return {Error::Ok, phase, kNoEntity, -1, -1};
}

template<class T, std::size_t Capacity> struct FixedList {
    static_assert(Capacity > 0);
    T values[Capacity];
    std::uint32_t count;
    // User-provided constructor intentionally leaves spare array elements alone.
    FixedList() noexcept : count(0) {}
    void clear() noexcept { count = 0; }
    void copy_active_from(const FixedList& other) noexcept {
        static_assert(std::is_trivially_copyable_v<T>);
        if(this==&other)return;
        std::memcpy(values,other.values,std::size_t(other.count)*sizeof(T));
        count=other.count;
    }
    std::size_t size() const noexcept { return count; }
    bool push(T value) noexcept {
        if (count >= Capacity) return false;
        values[count++] = value; return true;
    }
    bool contains(T value) const noexcept {
        for (std::uint32_t i = 0; i < count; ++i) if (values[i] == value) return true;
        return false;
    }
    bool push_unique(T value) noexcept { return contains(value) || push(value); }
    T* begin() noexcept { return values; }
    T* end() noexcept { return values + count; }
    const T* begin() const noexcept { return values; }
    const T* end() const noexcept { return values + count; }
    T& operator[](std::size_t index) noexcept { return values[index]; }
    const T& operator[](std::size_t index) const noexcept { return values[index]; }
};
using ItemList = GrowingList<EntityId>;
struct Cell { std::int16_t x, y; };
inline bool operator==(Cell a, Cell b) noexcept { return a.x == b.x && a.y == b.y; }
// Input offsets/counts are uint16 independently; their end and appended gem
// geometry need not fit uint16. This internal type does not change Packed ABI.
struct Span { std::uint32_t offset, count; };
using Metadata = catalog::ItemMetadata;
using ItemMetadata = Metadata;

struct BalancedRangeState { double drift; };
struct TimerState {
    double time_left, wait_time;
    bool active, paused, one_shot;
    EntityId target;
    std::uint16_t callback;
};
struct BuffState {
    std::int64_t amount, permanent_stacks, resist_stacks;
    std::int64_t gained, used, removed;
    double resist_chance_percent, reflect_chance_percent, cleanse_protection_chance_percent;
    std::int64_t max_stacks, timer_first_pass, timer_member_epoch;
    double temporary_amount, temporary_timeout;
    EntityId origin;
    TimerState timer;
};
struct DamageSourceState {
    EntityId origin;
    std::int32_t types[4];
    std::uint8_t type_count;
    std::uint32_t flags;
    double min_damage, max_damage, accuracy, crit_chance;
    bool initialized;
};
struct CharacterState {
    EntityId id, opponent, invulnerability_item, auto_rage_item;
    std::uint8_t side;
    std::int32_t char_class;
    BuffState buff[kStackCount];
    double max_health, temp_max_health, cur_health, temp_max_health_gain;
    double base_max_stamina, max_stamina, cur_stamina, temp_max_stamina;
    double base_stamina_regen, stamina_regen;
    double damage_resistance, crit_resistance, stun_resistance;
    double unhealing_amount, healing_efficiency, empower_damage, stunned_duration;
    std::int64_t damage_reduction, dodge_stacks, crit_resist_stacks, crit_tokens;
    std::int64_t crit_tokens_used, debuff_resist_stacks, debuff_reflect_stacks;
    std::int64_t buff_protect_stacks, bonus_fatigue_damage, tick_counter;
    double typed_damage_factors[kDamageTypeSlots];
    double melee_spikes_limit, ranged_spikes_limit, effect_spikes_limit;
    double melee_vampirism_limit, ranged_vampirism_limit, battle_rage_bonus_duration;
    BalancedRng accuracy_rng, crit_rng, crit_resistance_rng, stun_resistance_rng;
    DamageSourceState poison_source, spike_source;
    bool invulnerable, is_dead, allow_stamina_overflow, stamina_update_queued;
    bool blinding_light_active, attack_moving_forward;
    double invul_left, rage_left, auto_rage_left, tick_timer_left;
    bool invul_active, rage_active, auto_rage_active, tick_timer_active;
    double rage_wait, invul_wait, idle_animation_left, attack_sound_ready_time;
    double visual_x, visual_y, visual_from_x, visual_from_y, visual_to_x, visual_to_y;
    double visual_forward, visual_back, visual_elapsed;
    std::int64_t visual_kind, visual_stage, visual_generation, physics_timer_mask;
};
struct ItemState {
    EntityId id, host;
    std::int32_t item_id, input_index;
    std::uint16_t meta_index; // Native registry/wire kind, never a per-battle slot.
    std::uint16_t descriptor_kind; // Null until CoreItem.setup assigns its descriptor.
    std::uint8_t side, owner_type, socket_index, socket_count;
    std::int8_t crafted;
    std::uint64_t types, tags; // Instance mutations (including ring effects) live here.
    bool placed, placed_by_player, consumed, cooldown_active, replacement_pending;
    bool pre_damage_early, pre_damage_late, dealt_damage, charge_received, charge_left;
    std::int32_t face_direction;
    double rotation;
    Cell charge_frame[4];
    Span occupied, collision, affected_cells[4];
    // Zero means the original compact Packed-cell path. Only actual special
    // NoRotate objects own a one-based entry in SideState::computed_geometry.
    std::uint32_t computed_geometry_slot;
    EntityId gems[8];
    ItemList affected[4], inside_items, affected_inside_items;
    bool affected_cached, inside_cached;
    double speed_scale, bonus_max_damage, bonus_min_damage, removable_damage;
    double bonus_damage_factor, stamina_factor, crit_chance_percent, crit_severity;
    std::int64_t crit_tokens;
    double bonus_chance_mult, bonus_chance_additive1, bonus_chance_additive2;
    double bonus_accuracy, buff_power[kStackCount], buff_amplification[kStackCount];
    double double_activation_chance, double_attack_effect_chance;
    std::int64_t num_charges;
    double base_cooldown_override, cooldown_progress, cooldown_duration, cooldown_speed;
    double damage_min, damage_max, accuracy, critical_chance, critical_multiplier;
    double stamina_cost, block, block_chance;
    BalancedRng chance_rng;
    BalancedRangeState damage_range_rng;
    DamageSourceState damage_source;
    double last_activation_time, last_trigger_time, trigger_time, iteration_cooldown;
    std::int64_t activations_this_frame, triggers_this_frame, trigger_count;
    double stat_display_overrides[kItemStatCount];
    std::uint16_t stat_display_override_mask;
    std::int64_t cooldown_changed_epoch, cooldown_blocked_epoch;
    TimerState timers[kMaxTimers];
    std::uint8_t timer_count;
    bool flicker_pending;
    double flicker_delay;
    std::uint32_t deferred_flags;
    double item_metrics[kItemMetricCount], buff_label_timestamps[5];
    // List members own storage. Only the disjoint POD regions are zeroed;
    // inactive timer slots remain untouched and list capacities survive reuse.
    ItemState() noexcept { reset_for_reuse(); }
    ItemState(const ItemState&)=delete;
    ItemState& operator=(const ItemState&)=delete;
    ItemState(ItemState&& other) noexcept { move_from(other); }
    ItemState& operator=(ItemState&& other) noexcept {
        if(this!=&other)move_from(other);
        return *this;
    }
    void reset_for_reuse() noexcept {
        for(auto& list:affected)list.clear();
        inside_items.clear();affected_inside_items.clear();
        static_assert(std::is_trivially_copyable_v<TimerState>);
        std::memset(static_cast<void*>(this),0,offsetof(ItemState,affected));
        auto* bytes=reinterpret_cast<unsigned char*>(this);
        std::memset(bytes+offsetof(ItemState,affected_cached),0,
                    offsetof(ItemState,timers)-offsetof(ItemState,affected_cached));
        std::memset(bytes+offsetof(ItemState,timer_count),0,
                    sizeof(ItemState)-offsetof(ItemState,timer_count));
    }
    void move_from(ItemState& other) noexcept {
        // A default memberwise move would READ uncreated TimerState bool/
        // double slots. Copy their trivial object representations as bytes,
        // never the owning list headers;move those members individually.
        std::memcpy(static_cast<void*>(this),static_cast<const void*>(&other),
                    offsetof(ItemState,affected));
        for(std::size_t i=0;i<4;++i)affected[i]=std::move(other.affected[i]);
        inside_items=std::move(other.inside_items);
        affected_inside_items=std::move(other.affected_inside_items);
        auto* destination=reinterpret_cast<unsigned char*>(this);
        const auto* source=reinterpret_cast<const unsigned char*>(&other);
        std::memcpy(destination+offsetof(ItemState,affected_cached),
                    source+offsetof(ItemState,affected_cached),
                    sizeof(ItemState)-offsetof(ItemState,affected_cached));
    }
};
struct SpatialEntry { Cell cell; EntityId entity; };
using SpatialList = GrowingList<SpatialEntry>;
struct ComputedGeometry {
    std::array<std::vector<CellF64>,4> cached_points;
    bool cache_materialized=false;
};
struct SideState {
    static constexpr std::int16_t fast_grid_dim = 16;
    input::SideView input;
    ItemList inventory, ordered;
    SpatialList filled_cells, bag_cells;
    // Actual referenced input prefix plus constructed gem-local geometry. The
    // immutable Packed arrays stay borrowed; mutable business geometry is owned.
    std::vector<Cell> cells;
    std::vector<ComputedGeometry> computed_geometry;
    std::uint32_t cell_count = 0;
    std::array<EntityId, 256> fast_grid{};
    std::uint32_t fast_grid_count = 0;
    SideState() noexcept { fast_grid.fill(kNoEntity); }
    void reset() noexcept {
        input = {};
        if (fast_grid_count) {
            for (std::uint32_t i = 0; i < filled_cells.count; ++i) {
                const auto c = filled_cells[i].cell;
                if (static_cast<std::uint16_t>(c.x) < 16u && static_cast<std::uint16_t>(c.y) < 16u) {
                    fast_grid[static_cast<std::size_t>(c.y) * 16u + static_cast<std::size_t>(c.x)] = kNoEntity;
                }
            }
            fast_grid_count = 0;
        }
        inventory.clear(); ordered.clear(); filled_cells.clear(); bag_cells.clear();
        cells.clear(); cell_count = 0; computed_geometry.clear();
    }
};
struct BattleState {
    std::uint32_t schema_version;
    Phase phase;
    abi::BattleOptions options;
    bool training_start;
    RngStreams rng;
    CharacterState characters[2];
    // Readonly compatibility count, not a copied metadata array.
    static constexpr std::size_t metadata_count = catalog::kItemCount;
    OwnedActiveStorage<ItemState> items;
    std::uint32_t item_count; // Already constructed prefix, <= items.size().
    SideState sides[2];
    ItemList ordered_items[2];
    double time, combat_time, max_time, fatigue_counter, fatigue_damage;
    std::int64_t frame_counter, tick_count, timer_pass_epoch;
    bool activated, fight_ended, global_chain_open;
    std::int32_t winner;
    // ItemBook membership is a battle-local fact, separate from global catalog
    // availability. Only actually registered IDs receive the new epoch.
    std::array<std::uint64_t,catalog::kItemCount> descriptor_epochs{};
    std::uint64_t descriptor_epoch=0;

    BattleState() noexcept { reset_header(); }
    void reset_header() noexcept {
        schema_version = 0; phase = Phase::Empty; options = {}; training_start = false; rng = {};
        for (auto& character : characters) character = {};
        item_count = 0;
        for (auto& side : sides) side.reset();
        for (auto& ordered : ordered_items) ordered.clear();
        time = combat_time = max_time = fatigue_counter = fatigue_damage = 0.0;
        frame_counter = tick_count = timer_pass_epoch = 0;
        activated = fight_ended = global_chain_open = false; winner = -1;
    }
    // Entrance-only. No defaults/RNG draws/ready hooks are implemented here.
    // Lifecycle must initialize those in production order and commit schema last.
    bool reset(std::size_t actual_items) {
        reset_header();
        if (actual_items > std::size_t(kNoEntity) - 2) return false;
        if (descriptor_epoch==std::numeric_limits<std::uint64_t>::max()) return false;
        ++descriptor_epoch;
        return items.reset(actual_items);
    }
    void register_descriptor(std::size_t kind) noexcept { descriptor_epochs[kind]=descriptor_epoch; }
    bool descriptor_registered(std::size_t kind) const noexcept { return descriptor_epochs[kind]==descriptor_epoch; }
    ItemState& item(EntityId id) noexcept { return items[std::size_t(id) - 2]; }
    const ItemState& item(EntityId id) const noexcept { return items[std::size_t(id) - 2]; }
    CharacterState& character(std::uint8_t side) noexcept { return characters[side]; }
    const CharacterState& character(std::uint8_t side) const noexcept { return characters[side]; }
    const Metadata& meta(EntityId id) const noexcept { return catalog::kItems[item(id).meta_index]; }
    bool valid_item(EntityId id) const noexcept { return id >= 2 && std::size_t(id) - 2 < item_count; }
};
static_assert(kMaxItems==65533 && kMaxItems+2==kNoEntity);
static_assert(std::is_trivially_copyable_v<Metadata>);
static_assert(!std::is_trivially_copyable_v<ItemState> && !std::is_copy_constructible_v<ItemState>);
static_assert(std::is_nothrow_move_constructible_v<ItemState> && std::is_nothrow_destructible_v<ItemState>);
static_assert(std::is_standard_layout_v<ItemState>);
static_assert(std::is_standard_layout_v<ItemList> && std::is_standard_layout_v<SpatialList>);
static_assert(offsetof(ItemState,inside_items)==offsetof(ItemState,affected)+4*sizeof(ItemList));
static_assert(offsetof(ItemState,affected_inside_items)==offsetof(ItemState,inside_items)+sizeof(ItemList));
static_assert(offsetof(ItemState,affected_cached)>=offsetof(ItemState,affected_inside_items)+sizeof(ItemList));
static_assert(offsetof(ItemState,computed_geometry_slot)<offsetof(ItemState,affected),
              "Zero sentinel must remain inside the initialized common prefix");
static_assert(std::is_trivially_copyable_v<CharacterState> && std::is_standard_layout_v<CharacterState>);
static_assert(!std::is_trivially_copyable_v<BattleState>);
static_assert(std::is_move_constructible_v<BattleState>);
} // namespace static_v1::battle
