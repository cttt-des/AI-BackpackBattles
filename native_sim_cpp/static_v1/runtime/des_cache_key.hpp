#pragma once
#include "abi.hpp"
#include <algorithm>
#include <bit>
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace static_v1::kernel_runner::des_snapshot_detail {
// Stack-only, valid for one immutable input borrow in run_in_workspace.
// No workspace retains the caller's pointer pair through this token.
struct Lookup {
    const void* cache = nullptr;
    const abi::PackedSide* player = nullptr;
    const abi::PackedSide* opponent = nullptr;
    std::size_t slot = 0;
    std::uint64_t stamp = 0;
};

struct SideExtent {
    std::size_t cell_pairs = 0;
    std::size_t affected_groups = 0;
    std::uint64_t digest = 0;
};

inline void mix_bytes(std::uint64_t& h, const void* ptr, std::size_t bytes) noexcept {
    const auto* p = static_cast<const unsigned char*>(ptr);
    for (std::size_t off = 0; off + 8 <= bytes; off += 8) {
        std::uint64_t v;
        std::memcpy(&v, p + off, 8);
        h ^= v + 0x9e3779b97f4a7c15ULL + (h << 6) + (h >> 2);
    }
    for (std::size_t off = (bytes & ~std::size_t(7)); off < bytes; ++off) {
        h ^= std::uint64_t(p[off]) + 0x9e3779b97f4a7c15ULL + (h << 6) + (h >> 2);
    }
}

template<class T>
inline void mix_val(std::uint64_t& h, const T& val) noexcept {
    mix_bytes(h, &val, sizeof(T));
}

inline bool compute_side_extent(const abi::PackedSide& side, SideExtent& out) noexcept {
    if (side.n_items < 0 || static_cast<std::uint32_t>(side.n_items) > stage0::packed_input::kMaxItems) return false;
    if (side.n_activation_order < 0 ||
        static_cast<std::uint32_t>(side.n_activation_order) > stage0::packed_input::kMaxActivationOrder) return false;
    if (side.n_items > 0 && !side.items) return false;
    if (side.n_activation_order > 0 && !side.activation_order) return false;

    // Hash and store dense prefixes only. A discontiguous or out-of-order
    // backing is a cache miss, not an input rejection. Never infer a read
    // from a dead offset or interpret an unreferenced group in a gap.
    std::size_t max_cell_pairs = 0, max_groups = 0;
    const auto extend_cells = [&](std::size_t offset, std::size_t count) noexcept {
        if (!count) return true;
        if (!side.cells_xy || offset > max_cell_pairs ||
            offset + count > stage0::packed_input::kMaxCellPairs) return false;
        max_cell_pairs = std::max(max_cell_pairs, offset + count);
        return true;
    };
    for (std::int32_t i = 0; i < side.n_items; ++i) {
        const auto& item = side.items[i];
        if (item.storage) continue;
        if (!extend_cells(item.occupied_off, item.n_occupied) ||
            !extend_cells(item.collision_off, item.n_collision)) return false;
        if (!item.n_affected_groups) continue;
        const std::size_t start = item.affected_group_off;
        const std::size_t end = start + item.n_affected_groups;
        if (!side.affected_groups || start > max_groups ||
            end > stage0::packed_input::kMaxAffectedGroups) return false;
        // Earlier groups in an overlapping range have already been checked.
        for (std::size_t j = max_groups; j < end; ++j) {
            const auto& group = side.affected_groups[j];
            if (!extend_cells(group.offset, group.count)) return false;
        }
        max_groups = std::max(max_groups, end);
    }

    std::uint64_t h = 0x517cc1b727220a95ULL;
    mix_val(h, side.char_class);
    mix_val(h, std::bit_cast<std::uint64_t>(side.health));
    mix_val(h, std::bit_cast<std::uint64_t>(side.stamina));
    mix_val(h, std::bit_cast<std::uint64_t>(side.base_max_stamina));
    mix_val(h, std::bit_cast<std::uint64_t>(side.regen));
    mix_val(h, std::bit_cast<std::uint64_t>(side.snapshot_stamina));
    mix_val(h, side.n_items);
    mix_val(h, side.n_activation_order);
    if (side.n_items > 0)
        mix_bytes(h, side.items, static_cast<std::size_t>(side.n_items) * sizeof(abi::PackedItem));
    if (max_cell_pairs > 0)
        mix_bytes(h, side.cells_xy, max_cell_pairs * 2 * sizeof(std::int16_t));
    if (max_groups > 0)
        mix_bytes(h, side.affected_groups, max_groups * sizeof(abi::PackedAffectedGroup));
    if (side.n_activation_order > 0)
        mix_bytes(h, side.activation_order, static_cast<std::size_t>(side.n_activation_order) * sizeof(std::int32_t));

    out.cell_pairs = max_cell_pairs;
    out.affected_groups = max_groups;
    out.digest = h;
    return true;
}

// Owned by the dispatching pool. No borrowed pointers survive in this table.
// A non-dense side still groups under digest zero, but must use the normal
// validation path. A valid digest may itself be zero.
struct PairExtent {
    SideExtent player, opponent;
    static constexpr std::size_t invalid = stage0::packed_input::kMaxCellPairs + 1;

    bool valid() const noexcept {
        return player.cell_pairs != invalid && opponent.cell_pairs != invalid;
    }

    static SideExtent prepare(const abi::PackedSide* rows, std::size_t i,
                              const SideExtent* previous) noexcept {
        // Includes backing pointers, lengths, class and exact scalar bits.
        // Different padding can only cause an extra hash. The caller owns
        // immutable backing for this batch, never reuse row 0 across calls.
        if (i && previous && std::memcmp(rows + i, rows + i - 1, sizeof(*rows)) == 0)
            return *previous;
        SideExtent extent;
        if (!compute_side_extent(rows[i], extent)) extent.cell_pairs = invalid;
        return extent;
    }
};

inline std::uint64_t combine_digest(std::uint64_t a, std::uint64_t b) noexcept {
    return a ^ (b + 0x9e3779b97f4a7c15ULL + (a << 6) + (a >> 2));
}

inline bool read_extents(const abi::PackedSide& player, const abi::PackedSide& opponent,
                         const PairExtent* prepared, SideExtent& p, SideExtent& o) noexcept {
    if (!prepared) return compute_side_extent(player, p) && compute_side_extent(opponent, o);
    p = prepared->player;
    o = prepared->opponent;
    return prepared->valid();
}
} // namespace static_v1::kernel_runner::des_snapshot_detail
