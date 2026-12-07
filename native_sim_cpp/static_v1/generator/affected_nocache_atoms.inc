// Shared CoreItem.getAffectedItems_nocache; business consumers stay generated.
arrays::ItemArray rule_affected_items_nocache(EntityId self,I64 color=0) {
    // Only Int CoreConst colors cross this Source-certified boundary. Null,
    // Bool,Float and arbitrary Dictionary keys are not coerced into this API.
    if(color<0||color>=4){stop(Domain::unsupported,2820,self);return {};}
    // Source allocates the result BEFORE its fresh geometry/candidate query.
    auto fresh=generated_item_arrays.make_empty();
    if(!fresh)return rule_array_value(fresh);
    const auto& item=s.item(self);
    // Both C ABI entry modes install ctx.player before item construction.
    // An unplaced Socket/nonGem script queries the PLAYER grid,not its owner
    // side,an empty cached result,its parent grid or a nullable Character.
    const auto grid_side=item.placed?item.side:std::uint8_t{0};
    const auto points=geometry::fresh_points(s,self,static_cast<std::uint8_t>(color));
    battle::ItemList candidates;candidates.count=0;
    if(!geometry::items_in_points(s,grid_side,points.view(),candidates)) {
        stop(Domain::capacity,2821,self);return {};
    }
    // Finish the entire deduplicated candidate snapshot before first callback.
    // Predicates run live in first-cell order; result arrays never touch the
    // cachedAffectedItems dictionary or currentAffectedItems membership.
    for(const auto target:candidates) {
        if(rule_can_affect(self,target,static_cast<std::uint8_t>(color))) {
            const auto status=arrays::append(fresh.value,target);
            if(status!=arrays::Status::ok){rule_array_status(status);return {};}
        }
    }
    return fresh.value;
}
