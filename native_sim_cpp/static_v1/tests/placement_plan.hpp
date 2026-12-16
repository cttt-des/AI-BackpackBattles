#pragma once
// Historical dispatch model for callback-order and collision tests only.
#include "../runtime/battle_state.hpp"
#include "placement_routes.hpp"
#include <bit>

namespace static_v1::placement {

// One placement pass over one side. ItemState and SideState own all geometry.
// No spans, lists or pointers into growing storage are retained. Inventory
// membership only grows at place_item, before notify. The generated hooks
// cannot replace inventory slots, rewrite item_id, move placed cells or
// prepare the bag cache here. Chess moves and Ranger geometry updates occur
// after assembly. Never use this plan for those later notifications.
struct Plan {
    enum : unsigned { Geometry = 1, Dispatch = 2 };
    using Mask = std::uint64_t;
    static constexpr unsigned capacity = 64;
    static_assert(routes.size() == catalog::kItemCount);

    struct Entry {
        EntityId id;
        Route route;
        std::uint8_t colors;
    };
    Entry entries[capacity];
    Mask bags[capacity];
    Mask always, non_bag_targets;
    unsigned options, count;

    void begin(unsigned flags) noexcept {
        options = flags;
        count = 0;
        always = non_bag_targets = 0;
        if (flags & Geometry) for (auto& bucket : bags) bucket = 0;
    }
    static unsigned bucket(battle::Cell cell) noexcept {
        // Equal cells always share a bucket, including negative coordinates.
        // Collisions only cause extra visits to the exact intersection test.
        return (unsigned(cell.x) & 7u) | ((unsigned(cell.y) & 7u) << 3);
    }

    template<class Host>
    void notify(battle::BattleState& state, Host& host, EntityId target) {
        const auto& item = state.item(target);
        const auto& side = state.sides[item.side];
        const auto route = routes[item.item_id];
        const Mask bit = Mask{1} << count;
        std::uint8_t colors = 0;
        for (unsigned c = 0; c < 4; ++c)
            if (item.affected_cells[c].count) colors |= 1u << c;
        // Computed points can differ from the packed groups. Leave those
        // and every nontrivial override on the original live call path.
        const auto path = item.computed_geometry_slot ? Route::Custom : route;
        entries[count++] = {target, path, colors};
        Mask visit;
        if (options & Geometry) {
            if (path == Route::Custom || (path == Route::Bag && item.inside_cached)) {
                always |= bit;
            } else if (path == Route::Bag && !colors) {
                for (std::uint32_t n = 0; n < item.occupied.count; ++n)
                    bags[bucket(side.cells[item.occupied.offset + n])] |= bit;
            } else if (colors) {
                non_bag_targets |= bit;
            }
            // Without colors the base method has no consumers. A bag with
            // no colors can only notify an overlapping non-bag target.
            visit = always;
            if (!state.meta(target).is_bag) {
                visit |= non_bag_targets;
                for (std::uint32_t n = 0; n < item.occupied.count; ++n)
                    visit |= bags[bucket(side.cells[item.occupied.offset + n])];
            }
        } else {
            visit = bit | (bit - 1);
        }
        // Include the just-added source. Ascending bits preserve inventory
        // order. No predictions about live types, effect eligibility, event
        // subscribers, callback results or RNG are stored.
        for (; visit; visit &= visit - 1) {
            const auto e = entries[std::countr_zero(visit)];
            if (!(options & Dispatch) || e.route == Route::Custom) {
                host.item_added(e.id, target);
            } else if (e.route == Route::Bag) {
                host.rule_bag_item_added(e.id, target);
            } else if (std::has_single_bit(e.colors)) {
                host.placement_single(e.id, target, std::countr_zero(e.colors));
            } else if (e.colors) {
                // All live eligibility queries precede the first callback.
                host.rule_base_item_added(e.id, target);
            }
        }
    }
};
} // namespace static_v1::placement
