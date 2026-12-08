// Private exact Thunder470 producer and complete speed-call consumers.
// Include after dict_atoms.inc,gem_base.inc,scalar_common_atoms.inc.
dicts::ItemIndexDict rule_thunder_count(EntityId self) {
    auto result=rule_item_index_dict_empty();
    if(!rule_dict_ready())return {};
    const auto& item=s.item(self);
    // Source unplaced actors fall back to player (or an empty pre-setup grid).
    // Thunder's None recipe has no unplaced cached cells;the result is still
    // a NEW empty header. Never query fresh geometry or the deduplicated set.
    const auto points=geometry::cached_points(s,self,3);
    const auto& side=s.sides[item.placed?item.side:0];
    for(std::size_t n=0;n<points.count;++n) {
        const EntityId key=geometry::spatial_lookup(side,points[n]);
        if(key==no_entity)continue; // CABI spatial values are constructed Items.
        const auto old=dicts::lookup(result,key);
        const I64 count=old?numeric::add(old.value,I64{1}):I64{1};
        rule_dict_set(result,key,count);
        if(!rule_dict_ready())return {}; // never publish a partial success
    }
    return result;
}

template<bool Reduce>
void rule_thunder_count_speed(F64 scale,dicts::ItemIndexDict counts,
                             EntityId key,EntityId receiver) {
    const auto count=dicts::lookup(counts,key);
    if(count) {
        // This is the original argument product,not an extra FP operation.
        // Its Source _ca[] evaluation precedes even a Null void receiver.
        volatile F64 evaluated=numeric::mul(scale,count.value);
        const F64 amount=evaluated;
        if(receiver==no_entity)return;
        if constexpr(Reduce)rule_scalar_reduce_speed(receiver,amount);
        else {
            rule_gem_item_add_speed(receiver,amount);
            // Existing add_speed omits these empty-hook snapshots. Preserve
            // both live virtual character evaluations in this exact bridge.
            (void)rule_character(receiver);
            (void)rule_character(receiver);
        }
    } else {
        // Source missing/Null Dict index -> Null;Float*Null -> Null;
        // speedScale +/- Null -> Null;annotated Float assignment -> +0.
        // Do NOT multiply by0,add/subtract0,filter the target,or report error.
        if(receiver==no_entity)return;
        s.item(receiver).speed_scale=F64{0.0};
        [&](auto& h_){if constexpr(requires{h_.des_dirty_entity(EntityId{});})h_.des_dirty_entity(receiver);}(*this);
        (void)rule_character(receiver);
        (void)rule_character(receiver);
    }
}
