#pragma once
// Source-certified NoRotate geometry. Packed tiles stay Int16;only actual
// special items materialize F64 cached arrays. No general GUI/Vector2 API.
#include "battle_state.hpp"
#include <utility>

namespace static_v1::geometry {
using Recipe=catalog::NoRotateRecipe;

struct Points {
    const battle::Cell* packed=nullptr;
    const CellF64* computed=nullptr;
    std::size_t count=0;
    CellF64 operator[](std::size_t n) const noexcept {
        return packed?CellF64{F64(packed[n].x),F64(packed[n].y)}:computed[n];
    }
};
struct FreshPoints {
    Points borrowed;
    std::vector<CellF64> computed;
    bool owns=false;
    Points view() const noexcept {
        return owns?Points{nullptr,computed.data(),computed.size()}:borrowed;
    }
};
inline bool contains(CellView cells,CellF64 point) noexcept {
    for(std::size_t n=0;n<cells.count;++n)
        if(cells[n].x==point.x&&cells[n].y==point.y)return true;
    return false;
}
inline std::vector<CellF64> line(CellView cells,CellF64 direction,I64 distance) {
    std::vector<CellF64> result;
    const auto count=cells.count;
    for(std::size_t n=0;n<count;++n)for(I64 offset=1;offset<=distance;++offset) {
        const F64 amount=static_cast<F64>(offset);
        const CellF64 neighbor{cells[n].x+direction.x*amount,cells[n].y+direction.y*amount};
        if(!contains(cells,neighbor)&&!contains({result.data(),result.size()},neighbor))result.push_back(neighbor);
    }
    return result;
}
inline CellF64 up_point(CellF64 selected) noexcept {
    return {selected.x+F64{0.0},selected.y+F64{-1.0}};
}
inline bool shape_supported(Recipe recipe,std::size_t collision_count,I64 face) noexcept {
    switch(recipe) {
        case Recipe::None:case Recipe::LineUpOne:return true;
        case Recipe::SelectUpDown:return collision_count>(face==2?1u:0u);
        case Recipe::SelectUpLeft:return collision_count>(face==3?1u:0u);
        default:return false;
    }
}
inline battle::Result validate(const input::SceneView& scene) noexcept {
    // Cold whole-input gate. Missing Source Array index gives [Null],which a
    // CellF64 view cannot represent. No setup/RNG/hook has run at this point.
    for(std::uint8_t side=0;side<2;++side) {
        const auto& view=scene.sides[side];
        for(std::size_t n=0;n<view.items.size();++n) {
            const auto& item=view.items[n];if(item.storage)continue;
            const auto recipe=catalog::kNoRotateRecipes[std::size_t(item.item_id)];
            const I64 face=((item.rotation/90)%4+4)%4;
            if(!shape_supported(recipe,view.collision(item).count,face))
                return {battle::Error::UnsupportedExtensionGeometry,battle::Phase::Input,no_entity,side,std::int32_t(n)};
            for(std::size_t slot=0;slot<item.n_gems;++slot)if(item.gems[slot]>=0) {
                // build_single(gem) supplies one local collision cell and face0,
                // even when setGem will later reject an excess socket index.
                const auto gem_recipe=catalog::kNoRotateRecipes[std::size_t(item.gems[slot])];
                if(!shape_supported(gem_recipe,1,0))
                    return {battle::Error::UnsupportedExtensionGeometry,battle::Phase::Input,no_entity,side,std::int32_t(n)};
            }
        }
    }
    return battle::success(battle::Phase::Input);
}
inline void initialize_item(battle::BattleState& s,EntityId id) {
    auto& item=s.item(id);
    if(catalog::kNoRotateRecipes[std::size_t(item.item_id)]==Recipe::None)return;
    auto& pool=s.sides[item.side].computed_geometry;
    pool.emplace_back();item.computed_geometry_slot=static_cast<std::uint32_t>(pool.size());
}
inline Points packed_points(const battle::BattleState& s,EntityId id,std::uint8_t color) noexcept {
    const auto& item=s.item(id);const auto span=item.affected_cells[color];
    const auto& cells=s.sides[item.side].cells;
    return {span.count?cells.data()+span.offset:nullptr,nullptr,span.count};
}
inline FreshPoints fresh_points(const battle::BattleState& s,EntityId id,std::uint8_t color) {
    const auto& item=s.item(id);const auto recipe=catalog::kNoRotateRecipes[std::size_t(item.item_id)];
    FreshPoints result;result.borrowed=packed_points(s,id,color);
    if(recipe==Recipe::None) {
        // Only the Source-locked Ranger group8 assignment creates a sparse
        // None-recipe record. Its adjacent cacheAffectedCells has no observer
        // between assignment/publication;the effective raw/cache points agree.
        if(item.computed_geometry_slot) {
            const auto& record=s.sides[item.side].computed_geometry[item.computed_geometry_slot-1];
            const auto& points=record.cached_points[color];
            result.borrowed={nullptr,points.data(),points.size()};
        }
        return result;
    }
    result.owns=true;
    for(std::size_t n=0;n<result.borrowed.count;++n)result.computed.push_back(result.borrowed[n]);
    if(color!=0)return result; // Authenticated base secondary/router2/3 are empty.
    const auto& cells=s.sides[item.side].cells;
    if(recipe==Recipe::LineUpOne) {
        std::vector<CellF64> collision;collision.reserve(item.collision.count);
        for(std::uint32_t n=0;n<item.collision.count;++n) {
            const auto cell=cells[item.collision.offset+n];collision.push_back({F64(cell.x),F64(cell.y)});
        }
        const auto extension=line({collision.data(),collision.size()},{0.0,-1.0},I64{1});
        result.computed.insert(result.computed.end(),extension.begin(),extension.end());
    } else {
        // Cold validate() certified the required index. No foreign-ID/range
        // fallback or repeat shape check on this internal recipe path.
        const I64 second_face=recipe==Recipe::SelectUpDown?I64{2}:I64{3};
        const auto selected=cells[item.collision.offset+(item.face_direction==second_face?1u:0u)];
        result.computed.push_back(up_point({F64(selected.x),F64(selected.y)}));
    }
    return result;
}
inline void cache_affected_cells(battle::BattleState& s,EntityId id) {
    auto& item=s.item(id);if(!item.computed_geometry_slot)return;
    // A None record is already the fused Ranger assignment/cache publication.
    // Do not turn its borrowed effective points into empty computed vectors.
    if(catalog::kNoRotateRecipes[std::size_t(item.item_id)]==Recipe::None)return;
    auto& record=s.sides[item.side].computed_geometry[item.computed_geometry_slot-1];
    // Source cacheAffectedCells runs at placement,not at construction/ready or
    // on first read. Never answer a cached query by lazily computing fresh data.
    for(std::uint8_t color=0;color<4;++color) {
        auto points=fresh_points(s,id,color);record.cached_points[color]=std::move(points.computed);
    }
    record.cache_materialized=true;
}
inline Points cached_points(const battle::BattleState& s,EntityId id,std::uint8_t color) noexcept {
    const auto& item=s.item(id);
    if(!item.computed_geometry_slot)return item.placed?packed_points(s,id,color):Points{};
    const auto& record=s.sides[item.side].computed_geometry[item.computed_geometry_slot-1];
    if(!record.cache_materialized)return {};
    const auto& points=record.cached_points[color];return {nullptr,points.data(),points.size()};
}
inline EntityId spatial_lookup(const battle::SideState& side,CellF64 cell) noexcept {
    if(side.fast_grid_count==side.filled_cells.count&&side.filled_cells.count>0) {
        if(cell.x>=0.0&&cell.x<16.0&&cell.y>=0.0&&cell.y<16.0) {
            const int ix=static_cast<int>(cell.x),iy=static_cast<int>(cell.y);
            if(F64(ix)==cell.x&&F64(iy)==cell.y)return side.fast_grid[static_cast<std::size_t>(iy)*16u+static_cast<std::size_t>(ix)];
        }
    }
    for(std::uint32_t n=0;n<side.filled_cells.count;++n) {
        const auto& row=side.filled_cells[n];
        if(F64(row.cell.x)==cell.x&&F64(row.cell.y)==cell.y)return row.entity;
    }
    return no_entity;
}
inline battle::Result items_in_points(const battle::BattleState& s,std::uint8_t side_index,Points cells,battle::ItemList& out) noexcept {
    out.clear();const auto& side=s.sides[side_index];
    for(std::size_t n=0;n<cells.count;++n) {
        const auto id=spatial_lookup(side,cells[n]);
        if(id!=no_entity&&s.item(id).placed&&!out.push_unique(id))
            return {battle::Error::AffectedCapacity,battle::Phase::Placement,id,side_index,s.item(id).input_index};
    }
    return battle::success(battle::Phase::Placement);
}
inline bool intersects(Points points,const battle::SideState& side,battle::Span occupied) noexcept {
    for(std::size_t n=0;n<points.count;++n)for(std::uint32_t k=0;k<occupied.count;++k) {
        const auto cell=side.cells[occupied.offset+k];const auto point=points[n];
        if(point.x==F64(cell.x)&&point.y==F64(cell.y))return true;
    }
    return false;
}
} // namespace static_v1::geometry
