#pragma once
// Phase 0 input transport only: no descriptors, lifecycle, RNG, or battle state.
// ABI source: versions/1.1.10/engine_wrapper.cpp and track3_stage0/abi.json.
// Frozen fixture: run1519_r11.json SHA-256
// 0378b8b248abb5751f6052e6b42859ea4e50a1fe9fca90a4b76254dbdee67f48.
// Item IDs are the 19-name union in native_stage0_fixture_selection.json,
// resolved against that frozen abi.json, not inferred from an ID interval.
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <type_traits>

namespace stage0::packed_input {

struct PackedEffect { std::int16_t trigger_type, stack_type; };
struct PackedAffectedGroup {
    std::int32_t color;
    std::uint16_t count, offset; // offset counts (x,y) pairs, not int16 values.
};
struct PackedItem {
    std::int32_t item_id, rotation;
    std::int8_t crafted, storage;
    std::int16_t charge_frame_x, charge_frame_y;
    std::uint16_t n_occupied, occupied_off, n_collision, collision_off;
    std::uint16_t n_affected_groups, affected_group_off;
    std::uint8_t n_gems, n_effects;
    std::int16_t n_sockets;
    std::uint16_t n_placement_effects;
    std::int32_t gems[8];
    PackedEffect effects[8];
};
struct PackedSide {
    std::int32_t char_class;
    double health, stamina, base_max_stamina, regen, snapshot_stamina;
    std::int32_t n_items;
    const PackedItem* items;
    const std::int16_t* cells_xy;
    const PackedAffectedGroup* affected_groups;
    std::int32_t n_activation_order;
    const std::int32_t* activation_order;
};
struct BattleOptions {
    std::uint64_t seed;
    std::int32_t round_id, below_master;
    double custom_health_multiplier;
    std::int32_t label_rng_enabled, native_activation_order;
    std::int32_t reseed_after_player_character, formal_ev_gate, max_ticks;
    double max_time;
    std::int32_t record_per_item;
    std::uint64_t rng_state;
    std::int32_t has_rng_state;
};

static_assert(sizeof(void*) == 8 && sizeof(double) == 8);
static_assert(std::numeric_limits<double>::is_iec559);
static_assert(sizeof(PackedEffect) == 4 && alignof(PackedEffect) == 2);
static_assert(offsetof(PackedEffect, trigger_type) == 0 && offsetof(PackedEffect, stack_type) == 2);
static_assert(sizeof(PackedAffectedGroup) == 8 && alignof(PackedAffectedGroup) == 4);
static_assert(offsetof(PackedAffectedGroup, color) == 0);
static_assert(offsetof(PackedAffectedGroup, count) == 4 && offsetof(PackedAffectedGroup, offset) == 6);
static_assert(sizeof(PackedItem) == 96 && alignof(PackedItem) == 4);
static_assert(offsetof(PackedItem, item_id) == 0 && offsetof(PackedItem, rotation) == 4);
static_assert(offsetof(PackedItem, crafted) == 8 && offsetof(PackedItem, storage) == 9);
static_assert(offsetof(PackedItem, charge_frame_x) == 10 && offsetof(PackedItem, charge_frame_y) == 12);
static_assert(offsetof(PackedItem, n_occupied) == 14 && offsetof(PackedItem, occupied_off) == 16);
static_assert(offsetof(PackedItem, n_collision) == 18 && offsetof(PackedItem, collision_off) == 20);
static_assert(offsetof(PackedItem, n_affected_groups) == 22 && offsetof(PackedItem, affected_group_off) == 24);
static_assert(offsetof(PackedItem, n_gems) == 26 && offsetof(PackedItem, n_effects) == 27);
static_assert(offsetof(PackedItem, n_sockets) == 28 && offsetof(PackedItem, n_placement_effects) == 30);
static_assert(offsetof(PackedItem, gems) == 32 && offsetof(PackedItem, effects) == 64);
static_assert(sizeof(PackedSide) == 96 && alignof(PackedSide) == 8);
static_assert(offsetof(PackedSide, char_class) == 0 && offsetof(PackedSide, health) == 8);
static_assert(offsetof(PackedSide, stamina) == 16 && offsetof(PackedSide, base_max_stamina) == 24);
static_assert(offsetof(PackedSide, regen) == 32 && offsetof(PackedSide, snapshot_stamina) == 40);
static_assert(offsetof(PackedSide, n_items) == 48 && offsetof(PackedSide, items) == 56);
static_assert(offsetof(PackedSide, cells_xy) == 64 && offsetof(PackedSide, affected_groups) == 72);
static_assert(offsetof(PackedSide, n_activation_order) == 80 && offsetof(PackedSide, activation_order) == 88);
static_assert(sizeof(BattleOptions) == 80 && alignof(BattleOptions) == 8);
static_assert(offsetof(BattleOptions, seed) == 0 && offsetof(BattleOptions, round_id) == 8);
static_assert(offsetof(BattleOptions, below_master) == 12 && offsetof(BattleOptions, custom_health_multiplier) == 16);
static_assert(offsetof(BattleOptions, label_rng_enabled) == 24 && offsetof(BattleOptions, native_activation_order) == 28);
static_assert(offsetof(BattleOptions, reseed_after_player_character) == 32 && offsetof(BattleOptions, formal_ev_gate) == 36);
static_assert(offsetof(BattleOptions, max_ticks) == 40 && offsetof(BattleOptions, max_time) == 48);
static_assert(offsetof(BattleOptions, record_per_item) == 56 && offsetof(BattleOptions, rng_state) == 64);
static_assert(offsetof(BattleOptions, has_rng_state) == 72);
static_assert(std::is_trivial_v<PackedItem> && std::is_standard_layout_v<PackedItem>);
static_assert(std::is_trivial_v<PackedSide> && std::is_standard_layout_v<PackedSide>);
static_assert(std::is_trivial_v<BattleOptions> && std::is_standard_layout_v<BattleOptions>);

inline constexpr std::uint32_t kMaxItems = 64;
inline constexpr std::uint32_t kMaxCellPairs = 1024;
inline constexpr std::uint32_t kMaxAffectedGroups = 256;
inline constexpr std::uint32_t kMaxActivationOrder = 64;
inline constexpr std::int32_t kReaperClass = 1;
inline constexpr std::int32_t kEmptyGem = -1;
inline constexpr std::int32_t kChippedSapphire = 94;
inline constexpr std::int32_t kKnownItemIds[] = {
    10, 14, 51, 94, 119, 128, 135, 168, 186, 204,
    245, 251, 319, 407, 435, 448, 473, 475, 499,
};

constexpr bool is_known_item(std::int32_t id) noexcept {
    for (const auto known : kKnownItemIds) if (known == id) return true;
    return false;
}

// PackedSide itself has no lengths for its backing arrays. The caller must
// supply independently known available lengths and readable storage. This
// layer checks all ranges before dereferencing, but cannot authenticate an
// arbitrary non-null machine pointer. cell_pairs is half the int16 count.
struct BackingSizes {
    std::uint32_t items, cell_pairs, affected_groups, activation_order;
};
static_assert(sizeof(BackingSizes) == 16 && std::is_trivial_v<BackingSizes>);
struct InputView { const PackedSide* side; BackingSizes backing; };

// Pointer-free owned input, not initialized gameplay state. Even unused but
// explicitly supplied backing entries are copied. Logical counts remain
// separate: in particular n_gems != n_sockets, and n_activation_order==0
// retains the absent-order contract even if its ctypes buffer has a dummy row.
struct SideInput {
    std::int32_t char_class;
    double health, stamina, base_max_stamina, regen, snapshot_stamina;
    std::int32_t n_items, n_activation_order;
    BackingSizes backing;
    PackedItem items[kMaxItems];
    std::int16_t cells_xy[2 * kMaxCellPairs];
    PackedAffectedGroup affected_groups[kMaxAffectedGroups];
    std::int32_t activation_order[kMaxActivationOrder];
};
struct Scene {
    std::uint32_t schema_version; // 1 on a committed copy, 0 after failure.
    SideInput sides[2];
    BattleOptions options;
};
static_assert(std::is_trivial_v<SideInput> && std::is_standard_layout_v<SideInput>);
static_assert(std::is_trivial_v<Scene> && std::is_standard_layout_v<Scene>);

enum class Error : std::uint16_t {
    Ok, NullSide, NullOptions, UnsupportedCharacter, NegativeItemCount,
    ItemsCapacity, ItemBackingTooSmall, NullItems, GeometryCapacity, NullCells,
    GroupsCapacity, NullGroups, NegativeActivationCount, ActivationCapacity,
    ActivationBackingTooSmall, NullActivation, InvalidActivationCount,
    ActivationIndexOutOfRange, ActivationDuplicate, UnknownItem,
    InvalidStorageFlag, UnsupportedStorage, InvalidRotation, InvalidCrafted,
    TooManyGems, InvalidSocketCount, GemSocketMismatch, UnknownGem,
    UnsupportedGemRole, InactiveGemSlotNotEmpty, TooManyEffects,
    PlacementEffectMismatch, OccupiedSpan, CollisionSpan, AffectedGroupSpan,
    AffectedCellSpan, InvalidAffectedColor,
};
struct Result {
    Error error;
    std::int32_t side, item, index; // -1 when not applicable.
    explicit constexpr operator bool() const noexcept { return error == Error::Ok; }
};

inline const char* error_name(Error error) noexcept {
#define STAGE0_INPUT_ERROR(name) case Error::name: return #name
    switch (error) {
        STAGE0_INPUT_ERROR(Ok); STAGE0_INPUT_ERROR(NullSide); STAGE0_INPUT_ERROR(NullOptions);
        STAGE0_INPUT_ERROR(UnsupportedCharacter); STAGE0_INPUT_ERROR(NegativeItemCount);
        STAGE0_INPUT_ERROR(ItemsCapacity); STAGE0_INPUT_ERROR(ItemBackingTooSmall);
        STAGE0_INPUT_ERROR(NullItems); STAGE0_INPUT_ERROR(GeometryCapacity); STAGE0_INPUT_ERROR(NullCells);
        STAGE0_INPUT_ERROR(GroupsCapacity); STAGE0_INPUT_ERROR(NullGroups);
        STAGE0_INPUT_ERROR(NegativeActivationCount); STAGE0_INPUT_ERROR(ActivationCapacity);
        STAGE0_INPUT_ERROR(ActivationBackingTooSmall); STAGE0_INPUT_ERROR(NullActivation);
        STAGE0_INPUT_ERROR(InvalidActivationCount); STAGE0_INPUT_ERROR(ActivationIndexOutOfRange);
        STAGE0_INPUT_ERROR(ActivationDuplicate); STAGE0_INPUT_ERROR(UnknownItem);
        STAGE0_INPUT_ERROR(InvalidStorageFlag); STAGE0_INPUT_ERROR(UnsupportedStorage);
        STAGE0_INPUT_ERROR(InvalidRotation); STAGE0_INPUT_ERROR(InvalidCrafted);
        STAGE0_INPUT_ERROR(TooManyGems); STAGE0_INPUT_ERROR(InvalidSocketCount);
        STAGE0_INPUT_ERROR(GemSocketMismatch); STAGE0_INPUT_ERROR(UnknownGem);
        STAGE0_INPUT_ERROR(UnsupportedGemRole); STAGE0_INPUT_ERROR(InactiveGemSlotNotEmpty);
        STAGE0_INPUT_ERROR(TooManyEffects); STAGE0_INPUT_ERROR(PlacementEffectMismatch);
        STAGE0_INPUT_ERROR(OccupiedSpan); STAGE0_INPUT_ERROR(CollisionSpan);
        STAGE0_INPUT_ERROR(AffectedGroupSpan); STAGE0_INPUT_ERROR(AffectedCellSpan);
        STAGE0_INPUT_ERROR(InvalidAffectedColor);
    }
#undef STAGE0_INPUT_ERROR
    return "UnknownError";
}

constexpr bool in_range(std::uint32_t offset, std::uint32_t count, std::uint32_t available) noexcept {
    return offset <= available && count <= available - offset;
}

namespace detail {
inline Result fail(Error error, std::int32_t side, std::int32_t item = -1,
                   std::int32_t index = -1) noexcept { return {error, side, item, index}; }

inline Result copy_side(const InputView& input, std::int32_t side_index, SideInput& out) noexcept {
    if (!input.side) return fail(Error::NullSide, side_index);
    const auto& side = *input.side;
    const auto sizes = input.backing;
    if (side.char_class != kReaperClass) return fail(Error::UnsupportedCharacter, side_index);
    if (side.n_items < 0) return fail(Error::NegativeItemCount, side_index);
    if (static_cast<std::uint32_t>(side.n_items) > kMaxItems || sizes.items > kMaxItems)
        return fail(Error::ItemsCapacity, side_index);
    if (static_cast<std::uint32_t>(side.n_items) > sizes.items) return fail(Error::ItemBackingTooSmall, side_index);
    if (sizes.items && !side.items) return fail(Error::NullItems, side_index);
    if (sizes.cell_pairs > kMaxCellPairs) return fail(Error::GeometryCapacity, side_index);
    if (sizes.cell_pairs && !side.cells_xy) return fail(Error::NullCells, side_index);
    if (sizes.affected_groups > kMaxAffectedGroups) return fail(Error::GroupsCapacity, side_index);
    if (sizes.affected_groups && !side.affected_groups) return fail(Error::NullGroups, side_index);
    if (side.n_activation_order < 0) return fail(Error::NegativeActivationCount, side_index);
    if (static_cast<std::uint32_t>(side.n_activation_order) > kMaxActivationOrder ||
            sizes.activation_order > kMaxActivationOrder) return fail(Error::ActivationCapacity, side_index);
    if (static_cast<std::uint32_t>(side.n_activation_order) > sizes.activation_order)
        return fail(Error::ActivationBackingTooSmall, side_index);
    if (sizes.activation_order && !side.activation_order) return fail(Error::NullActivation, side_index);
    if (side.n_activation_order != 0 && side.n_activation_order != side.n_items)
        return fail(Error::InvalidActivationCount, side_index);

    bool seen[kMaxItems]{};
    for (std::int32_t index = 0; index < side.n_activation_order; ++index) {
        const auto value = side.activation_order[index];
        if (value < 0 || value >= side.n_items) return fail(Error::ActivationIndexOutOfRange, side_index, -1, index);
        if (seen[value]) return fail(Error::ActivationDuplicate, side_index, -1, index);
        seen[value] = true;
    }
    for (std::int32_t index = 0; index < side.n_items; ++index) {
        const auto& item = side.items[index];
        if (!is_known_item(item.item_id)) return fail(Error::UnknownItem, side_index, index);
        if (item.storage != 0 && item.storage != 1) return fail(Error::InvalidStorageFlag, side_index, index);
        if (item.storage) return fail(Error::UnsupportedStorage, side_index, index);
        if (item.rotation != 0 && item.rotation != 90 && item.rotation != 180 && item.rotation != 270)
            return fail(Error::InvalidRotation, side_index, index);
        if (item.crafted < -1 || item.crafted > 1) return fail(Error::InvalidCrafted, side_index, index);
        if (item.n_gems > 8) return fail(Error::TooManyGems, side_index, index);
        if (item.n_sockets < -1 || item.n_sockets > 8) return fail(Error::InvalidSocketCount, side_index, index);
        if (item.n_sockets >= 0 && item.n_gems > item.n_sockets) return fail(Error::GemSocketMismatch, side_index, index);
        for (std::int32_t slot = 0; slot < 8; ++slot) {
            const auto gem = item.gems[slot];
            if (slot >= item.n_gems) {
                if (gem != kEmptyGem) return fail(Error::InactiveGemSlotNotEmpty, side_index, index, slot);
            } else if (gem != kEmptyGem) {
                if (!is_known_item(gem)) return fail(Error::UnknownGem, side_index, index, slot);
                if (gem != kChippedSapphire) return fail(Error::UnsupportedGemRole, side_index, index, slot);
            }
        }
        if (static_cast<std::uint32_t>(item.n_effects) + item.n_placement_effects > 8)
            return fail(Error::TooManyEffects, side_index, index);
        if (item.n_placement_effects && item.n_placement_effects != item.n_effects)
            return fail(Error::PlacementEffectMismatch, side_index, index);
        if (!in_range(item.occupied_off, item.n_occupied, sizes.cell_pairs)) return fail(Error::OccupiedSpan, side_index, index);
        if (!in_range(item.collision_off, item.n_collision, sizes.cell_pairs)) return fail(Error::CollisionSpan, side_index, index);
        if (!in_range(item.affected_group_off, item.n_affected_groups, sizes.affected_groups))
            return fail(Error::AffectedGroupSpan, side_index, index);
        for (std::uint32_t row = 0; row < item.n_affected_groups; ++row) {
            const auto group_index = static_cast<std::uint32_t>(item.affected_group_off) + row;
            const auto& group = side.affected_groups[group_index];
            if (group.color < 0 || group.color > 3) return fail(Error::InvalidAffectedColor, side_index, index, group_index);
            if (!in_range(group.offset, group.count, sizes.cell_pairs))
                return fail(Error::AffectedCellSpan, side_index, index, group_index);
        }
    }
    out.char_class = side.char_class;
    // Transport preserves NaN payloads and signed zero without doing FP work.
    std::memcpy(&out.health, &side.health, sizeof(double));
    std::memcpy(&out.stamina, &side.stamina, sizeof(double));
    std::memcpy(&out.base_max_stamina, &side.base_max_stamina, sizeof(double));
    std::memcpy(&out.regen, &side.regen, sizeof(double));
    std::memcpy(&out.snapshot_stamina, &side.snapshot_stamina, sizeof(double));
    out.n_items = side.n_items;
    out.n_activation_order = side.n_activation_order;
    out.backing = sizes;
    if (sizes.items) std::memcpy(out.items, side.items, sizes.items * sizeof(PackedItem));
    if (sizes.cell_pairs) std::memcpy(out.cells_xy, side.cells_xy, 2 * sizes.cell_pairs * sizeof(std::int16_t));
    if (sizes.affected_groups) std::memcpy(out.affected_groups, side.affected_groups, sizes.affected_groups * sizeof(PackedAffectedGroup));
    if (sizes.activation_order) std::memcpy(out.activation_order, side.activation_order, sizes.activation_order * sizeof(std::int32_t));
    return {Error::Ok, -1, -1, -1};
}
} // namespace detail

// All-or-nothing publication. Every failure clears the entire destination;
// no prefix of a failed opponent copy remains usable as a valid scene.
inline Result copy_scene(const InputView& player, const InputView& opponent,
                         const BattleOptions* options, Scene& out) noexcept {
    Scene staged{};
    Result result{Error::NullOptions, -1, -1, -1};
    if (options) {
        result = detail::copy_side(player, 0, staged.sides[0]);
        if (result) result = detail::copy_side(opponent, 1, staged.sides[1]);
        if (result) {
            std::memcpy(&staged.options, options, sizeof(BattleOptions));
            staged.schema_version = 1;
            std::memcpy(&out, &staged, sizeof(Scene));
            return result;
        }
    }
    std::memset(&out, 0, sizeof(Scene));
    return result;
}

} // namespace stage0::packed_input
