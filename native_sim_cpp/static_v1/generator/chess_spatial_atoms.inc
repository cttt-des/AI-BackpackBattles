// INSIDE Runtime. Requires chess_cells_types.hpp, services_ref.hpp and the
// existing battle::SideState/lifecycle::spatial_set. Exact Chess Source only:
// CoreGrid is NOT generally opened by these methods. No occupied/state mirror.

chess_cells::CellChoice rule_chess_occupied_first(EntityId actor) const noexcept {
    if(actor==no_entity)return {}; // Source Null.occupiedCells[0] is true Null.
    const auto& item=s.item(actor);
    if(!item.occupied.count)return {};
    const auto point=s.sides[item.side].cells[item.occupied.offset];
    return chess_cells::CellChoice::from_xy(F64(point.x),F64(point.y));
}

static I64 rule_chess_map_find(const battle::SpatialList& map,
                              chess_cells::CellChoice point) noexcept {
    if(point.is_null())return I64{-1}; // Canonical maps have no Null key.
    // Actual CoreGrid get/has invokes gd_val_hash before its search. Preserve
    // those existing zero comparisons even for empty maps/nonfinite queries;
    // an unused-result hash must not be optimized out of the FP observation.
    const volatile std::uint64_t source_hash=chess_cells::hash(point);
    (void)source_hash;
    for(std::uint32_t n=0;n<map.count;++n) {
        const auto& row=map[n];
        if(F64(row.cell.x)==point.vector.x&&F64(row.cell.y)==point.vector.y)
            return static_cast<I64>(n);
    }
    return I64{-1};
}

EntityId rule_chess_grid_item(InventoryRef grid,chess_cells::CellChoice point) const noexcept {
    if(grid.side==I64{-1})return no_entity; // actual object-or-Null result
    const auto& map=s.sides[std::size_t(grid.side)].filled_cells;
    const auto n=rule_chess_map_find(map,point);
    return n<0?no_entity:map[std::size_t(n)].entity;
}
bool rule_chess_grid_empty_truth(InventoryRef grid,chess_cells::CellChoice point) const noexcept {
    // Null inventory.isCellEmpty is Null, consumed ONLY by the original if.
    // Do not use this Bool quotient as a general source scalar getter.
    if(grid.side==I64{-1})return false;
    const auto& side=s.sides[std::size_t(grid.side)];
    if(rule_chess_map_find(side.bag_cells,point)<0)return false;
    return rule_chess_map_find(side.filled_cells,point)<0;
}

void rule_chess_grid_clear(InventoryRef grid,EntityId actor) noexcept {
    if(grid.side==I64{-1}||actor==no_entity)return; // Null void / Null foreach
    // All twelve Source classes inherit Core.isBag's literal false. Actor
    // lookup/spans are authenticated;there is no repeated hot class/range gate.
    const auto occupied=s.item(actor).occupied; // Source captured old Array len
    const auto& source_side=s.sides[s.item(actor).side];
    auto& grid_side=s.sides[std::size_t(grid.side)];
    auto& map=grid_side.filled_cells;
    for(std::uint32_t c=0;c<occupied.count;++c) {
        const auto point=source_side.cells[occupied.offset+c];
        for(std::uint32_t n=0;n<map.count;++n) {
            if(map[n].cell==point) {
                if(map[n].entity==actor) {
                    // Dictionary.erase shifts later entries;it does not clear
                    // item.occupied or delete keys now owned by another actor.
                    for(std::uint32_t k=n+1;k<map.count;++k)map[k-1]=map[k];
                    --map.count;
                    if(grid_side.fast_grid_count&&static_cast<std::uint16_t>(point.x)<16u&&static_cast<std::uint16_t>(point.y)<16u)
                        grid_side.fast_grid[static_cast<std::size_t>(point.y)*16u+static_cast<std::size_t>(point.x)]=battle::kNoEntity;
                }
                break;
            }
        }
    }
    if(grid_side.fast_grid_count)grid_side.fast_grid_count=map.count;
}

void rule_chess_grid_move_one(InventoryRef grid,EntityId actor,
                              chess_cells::CellChoice destination) {
    if(grid.side==I64{-1})return; // all original arguments already evaluated
    // Producer is ONLY ChessPiece.repositionPiece(self,[toCell]), after the
    // original typeof(state)==TYPE_VECTOR2 branch. Nonnull actor,Vec2 tag and
    // exact Int16-valued coordinates are Source-induction obligations, not
    // generic runtime coercions. Only canonical occupied storage quotients
    // +/-0;all query/offset/round/division temporaries remain actual F64.
    auto& item=s.item(actor);
    auto& storage=s.sides[item.side];
    if(storage.cells.size()>=std::numeric_limits<std::uint32_t>::max()) {
        stop(Domain::capacity,1110,actor);return;
    }
    const battle::Cell point{static_cast<std::int16_t>(destination.vector.x),
                             static_cast<std::int16_t>(destination.vector.y)};
    rule_chess_grid_clear(grid,actor);
    if(!battle::spatial_set_filled(s.sides[std::size_t(grid.side)],point,actor)) {
        stop(Domain::capacity,1111,actor);return;
    }
    const auto offset=static_cast<std::uint32_t>(storage.cells.size());
    try {storage.cells.push_back(point);}
    catch(const std::bad_alloc&) {stop(Domain::capacity,1112,actor);return;}
    catch(const std::length_error&) {stop(Domain::capacity,1113,actor);return;}
    storage.cell_count=static_cast<std::uint32_t>(storage.cells.size());
    item.occupied={offset,1}; // original clear -> add -> occupied assignment
}
