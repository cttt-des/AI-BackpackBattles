#pragma once
#include "abi.hpp"
#include "types.hpp"
#include <algorithm>
#include <bit>
#include <cstddef>
#include <cstdint>
#include <initializer_list>
#include <limits>
#include <span>

namespace static_v1::input {
inline constexpr std::size_t registry_size = 519;
inline constexpr std::int32_t character_count = 7; // Runtime850d class IDs 0..6.

// Explicit implementation capacities, not claims about production's pointer ABI.
// Only referenced prefixes/ranges consume these limits; unused supplied backing
// is neither scanned nor required to fit them. Counts can be configured by owner.
struct Limits {
    std::size_t items_per_side = std::size_t(std::numeric_limits<std::int32_t>::max());
    std::size_t cell_pairs = 131070; // maximum uint16 offset + uint16 count
    std::size_t affected_groups = 131070;
    std::size_t activation_order = std::size_t(std::numeric_limits<std::int32_t>::max());
    std::size_t sockets_per_item = 8;
    std::size_t entities = std::size_t(no_entity);
};
struct CatalogView {
    std::span<const bool> supported_kind;
    std::span<const std::int32_t> default_sockets;
};
struct BackingSizes {
    std::size_t items = 0, cell_pairs = 0, affected_groups = 0, activation_order = 0;
};
struct SourceSide { const abi::PackedSide* side = nullptr; BackingSizes backing; };
struct Cell { std::int16_t x, y; };
struct CellView {
    const std::int16_t* xy = nullptr;
    std::size_t count = 0;
    Cell operator[](std::size_t i) const noexcept { return {xy[2 * i], xy[2 * i + 1]}; }
};
struct SideView {
    const abi::PackedSide* source = nullptr;
    std::span<const abi::PackedItem> items;
    const std::int16_t* cells_xy = nullptr;
    const abi::PackedAffectedGroup* affected_groups = nullptr;
    std::span<const std::int32_t> activation_order;
    BackingSizes referenced; // Highest referenced ends, NOT copied/owned arrays.
    std::size_t placed_count = 0, created_gems = 0, attached_gems = 0;
    CellView cells(std::size_t offset, std::size_t count) const noexcept {
        return count ? CellView{cells_xy + 2 * offset, count} : CellView{};
    }
    CellView occupied(const abi::PackedItem& item) const noexcept { return cells(item.occupied_off, item.n_occupied); }
    CellView collision(const abi::PackedItem& item) const noexcept { return cells(item.collision_off, item.n_collision); }
    std::span<const abi::PackedAffectedGroup> affected(const abi::PackedItem& item) const noexcept {
        return item.n_affected_groups ? std::span<const abi::PackedAffectedGroup>{affected_groups + item.affected_group_off, item.n_affected_groups}
                                      : std::span<const abi::PackedAffectedGroup>{};
    }
};
struct SceneView {
    SideView sides[2];
    const abi::BattleOptions* options = nullptr;
    std::size_t entity_count = 0; // Characters + constructed items, including unattached gems.
    bool validated = false;
};
enum class Error : std::uint16_t {
    ok, null_side, null_options, character, non_finite, item_count, item_backing,
    null_items, unknown_kind, unsupported_kind, catalog_sockets, socket_capacity,
    gem_capacity, effect_capacity, cell_capacity, cell_backing, null_cells,
    group_capacity, group_backing, null_groups, activation_count,
    activation_backing, null_activation, activation_index, entity_capacity
};
struct Result {
    Error error = Error::ok;
    std::int32_t side = -1, item = -1, index = -1;
    explicit constexpr operator bool() const noexcept { return error == Error::ok; }
};
inline constexpr Result failure(Error error, std::int32_t side = -1,
                                std::int32_t item = -1, std::int32_t index = -1) noexcept {
    return {error, side, item, index};
}
inline bool finite(double value) noexcept {
    return (std::bit_cast<std::uint64_t>(value) & 0x7fffffffffffffffULL) < 0x7ff0000000000000ULL;
}
inline bool in_range(std::size_t offset, std::size_t count, std::size_t available) noexcept {
    return offset <= available && count <= available - offset;
}
inline std::int32_t effective_sockets(const abi::PackedItem& item, CatalogView catalog) noexcept {
    return item.n_sockets >= 0 ? item.n_sockets : catalog.default_sockets[std::size_t(item.item_id)];
}

namespace detail {
inline Error kind(std::int32_t id, CatalogView catalog) noexcept {
    if (id < 0 || std::size_t(id) >= registry_size) return Error::unknown_kind;
    if (std::size_t(id) >= catalog.supported_kind.size() || !catalog.supported_kind[std::size_t(id)])
        return Error::unsupported_kind;
    return Error::ok;
}
inline Result validate_side(SourceSide input, std::int32_t side_index,
                            CatalogView catalog, const Limits& limits, SideView& out) noexcept {
    if (!input.side) return failure(Error::null_side, side_index);
    const auto& side = *input.side;
    if (side.char_class < 0 || side.char_class >= character_count) return failure(Error::character, side_index);
    for (double value : {side.health, side.stamina, side.base_max_stamina, side.regen, side.snapshot_stamina})
        if (!finite(value)) return failure(Error::non_finite, side_index);
    if (side.n_items < 0 || std::size_t(side.n_items) > limits.items_per_side)
        return failure(Error::item_count, side_index);
    const auto count = std::size_t(side.n_items);
    if (count > input.backing.items) return failure(Error::item_backing, side_index);
    if (count && !side.items) return failure(Error::null_items, side_index);
    out.source = input.side;
    out.items = {side.items, count};
    out.cells_xy = side.cells_xy; out.affected_groups = side.affected_groups;
    out.referenced.items = count;
    const auto cells = [&](std::size_t offset, std::size_t size, std::int32_t item) -> Result {
        if (!size) return {}; // No pointer arithmetic/read for an empty source array.
        if (!in_range(offset, size, limits.cell_pairs)) return failure(Error::cell_capacity, side_index, item);
        if (!in_range(offset, size, input.backing.cell_pairs)) return failure(Error::cell_backing, side_index, item);
        if (!side.cells_xy) return failure(Error::null_cells, side_index, item);
        out.referenced.cell_pairs = std::max(out.referenced.cell_pairs, offset + size);
        return {};
    };
    for (std::size_t n = 0; n < count; ++n) {
        const auto& item = side.items[n];
        // Storage is retained in the view, but production skips its construction,
        // geometry, sockets and effects. No dead fields/backing are inspected.
        if (item.storage) continue;
        if (const auto error = kind(item.item_id, catalog); error != Error::ok)
            return failure(error, side_index, std::int32_t(n));
        ++out.placed_count;
        if (item.n_gems > 8) return failure(Error::gem_capacity, side_index, std::int32_t(n));
        if (std::size_t(item.n_effects) + item.n_placement_effects > 8)
            return failure(Error::effect_capacity, side_index, std::int32_t(n));
        if (item.n_sockets < 0 && std::size_t(item.item_id) >= catalog.default_sockets.size())
            return failure(Error::catalog_sockets, side_index, std::int32_t(n));
        const auto sockets = effective_sockets(item, catalog);
        if (sockets < 0 || std::size_t(sockets) > limits.sockets_per_item)
            return failure(Error::socket_capacity, side_index, std::int32_t(n));
        for (std::size_t slot = 0; slot < item.n_gems; ++slot) {
            const auto gem = item.gems[slot];
            if (gem < 0) continue; // Every negative ID is skipped by the bridge.
            if (const auto error = kind(gem, catalog); error != Error::ok)
                return failure(error, side_index, std::int32_t(n), std::int32_t(slot));
            ++out.created_gems;
            if (slot < std::size_t(sockets)) ++out.attached_gems;
        }
        if (const auto r = cells(item.occupied_off, item.n_occupied, std::int32_t(n)); !r) return r;
        if (const auto r = cells(item.collision_off, item.n_collision, std::int32_t(n)); !r) return r;
        if (item.n_affected_groups) {
            if (!in_range(item.affected_group_off, item.n_affected_groups, limits.affected_groups))
                return failure(Error::group_capacity, side_index, std::int32_t(n));
            if (!in_range(item.affected_group_off, item.n_affected_groups, input.backing.affected_groups))
                return failure(Error::group_backing, side_index, std::int32_t(n));
            if (!side.affected_groups) return failure(Error::null_groups, side_index, std::int32_t(n));
            const auto end = std::size_t(item.affected_group_off) + item.n_affected_groups;
            out.referenced.affected_groups = std::max(out.referenced.affected_groups, end);
            for (std::size_t i = item.affected_group_off; i < end; ++i) {
                const auto& group = side.affected_groups[i];
                if (const auto r = cells(group.offset, group.count, std::int32_t(n)); !r) return r;
            }
        }
    }
    if (side.n_activation_order < 0 || std::size_t(side.n_activation_order) > limits.activation_order)
        return failure(Error::activation_count, side_index);
    const auto order_count = std::size_t(side.n_activation_order);
    if (order_count > input.backing.activation_order) return failure(Error::activation_backing, side_index);
    if (order_count && !side.activation_order) return failure(Error::null_activation, side_index);
    // Production indexes the compact placed-items array. Partial/duplicate orders
    // are not silently strengthened into a complete permutation requirement.
    for (std::size_t i = 0; i < order_count; ++i)
        if (side.activation_order[i] < 0 || std::size_t(side.activation_order[i]) >= out.placed_count)
            return failure(Error::activation_index, side_index, -1, std::int32_t(i));
    out.activation_order = {side.activation_order, order_count};
    out.referenced.activation_order = order_count;
    return {};
}
} // namespace detail

// All buffers must remain aligned/readable and immutable through the API call.
// Lengths here are caller-authenticated sizes; arbitrary non-null addresses are
// not probed. The returned object borrows, never copies, any item/geometry array.
inline Result validate_scene(SourceSide player, SourceSide opponent,
    const abi::BattleOptions* options, CatalogView catalog, const Limits& limits, SceneView& out) noexcept {
    out = {};
    if (!options) return failure(Error::null_options);
    if (!finite(options->custom_health_multiplier) || !finite(options->max_time)) return failure(Error::non_finite);
    SceneView result{};
    if (const auto r = detail::validate_side(player, 0, catalog, limits, result.sides[0]); !r) return r;
    if (const auto r = detail::validate_side(opponent, 1, catalog, limits, result.sides[1]); !r) return r;
    std::size_t entities = 2;
    const auto maximum = std::min(limits.entities, std::size_t(no_entity));
    if (maximum < entities) return failure(Error::entity_capacity);
    for (const auto& side : result.sides) {
        if (side.placed_count > maximum - entities) return failure(Error::entity_capacity);
        entities += side.placed_count;
        if (side.created_gems > maximum - entities) return failure(Error::entity_capacity);
        entities += side.created_gems;
    }
    result.options = options; result.entity_count = entities; result.validated = true;
    out = result;
    return {};
}

// Unsized public C ABI has no backing lengths. As in production, its caller
// guarantees readable storage for every declared referenced span. Limits are
// validation ceilings, NOT measurements of accessible addresses. This single
// validation pass records the true referenced ends in SceneView; callers with
// independently known lengths should use validate_scene instead.
inline Result validate_c_api(const abi::PackedSide* player, const abi::PackedSide* opponent,
    const abi::BattleOptions* options, CatalogView catalog, const Limits& limits, SceneView& out) noexcept {
    const BackingSizes declared{limits.items_per_side, limits.cell_pairs, limits.affected_groups, limits.activation_order};
    return validate_scene({player, declared}, {opponent, declared}, options, catalog, limits, out);
}
} // namespace static_v1::input
