#pragma once
#include "geometry_runtime.hpp"
#include <new>
#include <stdexcept>

// Source RangerCollar.prepare's exact Primary=group8;cacheAffectedCells pair.
// No generic cell Dictionary,mutable Array handle or maximum-sized state pool.
namespace static_v1::geometry {
struct RangerGroup8 {
    input::CellView cells{};
    bool present=false;
};
inline RangerGroup8 ranger_group8(const battle::BattleState& s,EntityId self) noexcept {
    const auto& item=s.item(self);
    // The factory for an item in a Gem slot constructs a fresh PackedItem with
    // no affected groups,even if its script is NOT a Gem subclass. input_index
    // still names the top host,so never borrow that host's group8 here.
    if(item.owner_type==7)return {};
    const auto& view=s.sides[item.side].input;
    const auto& packed=view.items[std::size_t(item.input_index)];
    RangerGroup8 result;
    for(const auto& group:view.affected(packed))if(group.color==8)
        result={view.cells(group.offset,group.count),true}; // Dictionary last assignment wins,including empty.
    return result;
}
inline bool ranger_has_group8(const battle::BattleState& s,EntityId self) noexcept {
    return ranger_group8(s,self).present;
}
enum class RangerExtensionStatus : std::uint8_t {ok,allocation_failure,capacity};
inline RangerExtensionStatus ranger_apply_group8_and_cache(battle::BattleState& s,EntityId self) {
    // Caller is the certified Source branch:positive Ace count && has(group8).
    // Every admitted Ranger script has NoRotateRecipe::None. Cold policy owns
    // that fact;no repeat kind/type guard or fallback is inserted here.
    const auto selected=ranger_group8(s,self);
    auto& item=s.item(self);auto& pool=s.sides[item.side].computed_geometry;
    try {
        battle::ComputedGeometry next;
        for(std::uint8_t color=0;color<4;++color) {
            auto& points=next.cached_points[color];
            if(color==0) {
                points.reserve(selected.cells.count);
                for(std::size_t n=0;n<selected.cells.count;++n) {
                    const auto cell=selected.cells[n];points.push_back({F64(cell.x),F64(cell.y)});
                }
            } else {
                const auto previous_owner=fresh_points(s,self,color);
                const auto previous=previous_owner.view();
                points.reserve(previous.count);
                for(std::size_t n=0;n<previous.count;++n)points.push_back(previous[n]);
            }
        }
        next.cache_materialized=true;
        if(item.computed_geometry_slot)pool[item.computed_geometry_slot-1]=std::move(next);
        else {
            pool.push_back(std::move(next));
            item.computed_geometry_slot=static_cast<std::uint32_t>(pool.size());
        }
        // Repeated prepare replaces the same sparse record. Placement/current
        // affected-item sets and published cachedAffectedItems are untouched.
        return RangerExtensionStatus::ok;
    } catch(const std::bad_alloc&) {return RangerExtensionStatus::allocation_failure;}
      catch(const std::length_error&) {return RangerExtensionStatus::capacity;}
}
} // namespace static_v1::geometry
