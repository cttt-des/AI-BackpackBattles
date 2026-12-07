// Placed, fixed PackedSide geometry only. Source always takes a FRESH query,
// including after prepare;currentAffectedItems is not this method's input.
I64 rule_query_affected_gold(EntityId self) {
    const auto& item=s.item(self);
    if(!item.placed) {
        // Source can use the player/empty grid when unplaced. That separate
        // UI lifetime is unsupported here,not reinterpreted as source Null.
        stop(Domain::unsupported,818,self);return I64{0};
    }
    battle::ItemList candidates;candidates.count=0;
    const auto fresh=geometry::fresh_points(s,self,0);
    if(!geometry::items_in_points(s,item.side,fresh.view(),candidates)) {
        stop(Domain::capacity,819,self);return I64{0};
    }
    // Both source loops are snapshots. Finish every canAffect call BEFORE
    // entering the getPrice loop;never interleave filtering and accumulation.
    battle::ItemList accepted;accepted.count=0;
    for(const auto target:candidates) {
        if(rule_can_affect(self,target,0)&&!accepted.push(target)) {
            stop(Domain::capacity,820,self);return I64{0};
        }
    }
    I64 gold=0;
    for(const auto target:accepted)gold=numeric::add(gold,rule_modifier_price(target));
    return gold;
}
