// Include INSIDE Runtime after the common Host. No new geometry or object pool.
// Closed source/phase/query domains:item_query_atoms_contract.json.

EntityId rule_query_first_affected(EntityId self,I64 color=0) {
    // The real virtual getter chooses fresh ordered geometry before prepare,
    // then its cachedAffected Array afterwards. Never bypass that choice.
    // Source Null.empty() is Null (false),then Null[0] is Null. Both this
    // path and a genuine empty Array produce the same nullable Item result.
    return rule_array_value(arrays::at(rule_affected_items(self,color),I64{0}));
}

I64 rule_query_distinct_affected(EntityId self,I64 color=0) {
    const auto captured=rule_array_capture(rule_affected_items(self,color));
    std::vector<DescriptorRef> distinct;
    distinct.reserve(captured.length);
    for(std::uint32_t n=0;n<captured.length;++n) {
        const auto descriptor=rule_item_descriptor(arrays::captured_at_assume_in_range(captured,n));
        bool present=false;
        for(const auto prior:distinct)if(rule_descriptor_equal(prior,descriptor)) {present=true;break;}
        // Source Dictionary keys are Descriptor OBJECT identities,not leaf
        // script,display name or integer registry id. Null is a real key too.
        if(!present)distinct.push_back(descriptor);
    }
    return static_cast<I64>(distinct.size());
}

I64 rule_query_empty_affected(EntityId self,I64 color=0) {
    const auto& item=s.item(self);
    if(!item.placed) {
        // Fresh C ABI lifetime:inventory is still actual Null. Source's final
        // Null.getEmptyCellsInCells returns Null,not integer0. Do not invent a
        // successful scalar result. resetInventories/UI lifetime not admitted.
        stop(Domain::unsupported,790,self);return I64{0};
    }
    const auto& side=s.sides[item.side];
    const auto fresh=geometry::fresh_points(s,self,static_cast<std::uint8_t>(color));
    const auto points=fresh.view();
    I64 empty=0;
    // This is the fresh source point stream,including certified NoRotate
    // extensions,not currentAffectedItems or a de-duplicated entity list.
    // Four-color selection is an authenticated internal CoreConst enum domain.
    for(std::uint32_t n=0;n<points.count;++n) {
        const auto cell=points[n];
        bool bag=false;
        for(std::uint32_t k=0;k<side.bag_cells.count;++k)
            if(F64(side.bag_cells[k].cell.x)==cell.x&&F64(side.bag_cells[k].cell.y)==cell.y) {bag=true;break;}
        if(!bag)continue;
        bool filled=false;
        for(std::uint32_t k=0;k<side.filled_cells.count;++k)
            if(F64(side.filled_cells[k].cell.x)==cell.x&&F64(side.filled_cells[k].cell.y)==cell.y) {filled=true;break;}
        if(!filled)empty=numeric::add(empty,I64{1});
        // Duplicate input cells each count:source iterates the Array as-is.
    }
    return empty;
}

RuleItemView rule_query_gems_no_null(EntityId self) {
    if(self==no_entity) {
        // Actual Null return cannot be represented by an immutable Array view.
        stop(Domain::unsupported,791);return {};
    }
    RuleItemView view;view.owns=true;
    // rule_gems snapshots non-Null attached slots before the first callback.
    // Empty slots retain order;excess constructed-but-unattached gems are not
    // members of this Array and same-host alias slots are not deduplicated.
    rule_gems(self,[&](EntityId gem){view.owned.push_back(gem);});
    return view;
}

bool rule_query_is_a(EntityId self,DescriptorRef descriptor) {
    if(self==no_entity) {
        // Null.isA returns Null,not Boolfalse. Only nonnull receiver paths are
        // admitted for this fixed Bool getter;no fabricated numeric sentinel.
        stop(Domain::unsupported,792);return false;
    }
    return rule_descriptor_equal(rule_item_descriptor(self),descriptor);
}
