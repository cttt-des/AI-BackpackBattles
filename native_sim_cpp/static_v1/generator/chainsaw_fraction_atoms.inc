// Include inside Runtime after the unchanged buff_fraction and steal_stack
// primitives. Only the two certified default-list Chainsaw calls bind these.
void rule_remove_buffs_fraction_default(EntityId self,F64 fraction,I64 limit,
                                        EventId parent=no_event) {
    const auto snapshot_target=rule_opponent(self);
    const auto picked=rule_default_buff_fraction(snapshot_target,fraction,limit);
    if(picked.is_null)return; // Do not touch mode or an older delayed queue.
    begin_delayed_logging();
    for(std::int32_t type=101;type<=107;++type) {
        const I64 amount=picked.amounts[std::size_t(type-101)];
        const auto loser=rule_opponent(self); // Live on every row,including0.
        if(loser!=no_entity) {
            const auto result=stacks.lose(*this,static_cast<std::uint8_t>(loser),
                type,amount,self,parent,false);
            if(!result)stop(Domain::buff,unsigned(result.status),self);
        }
    }
    flush_logging(); // All7 rows,even limit0,and any older queued event.
}

void rule_steal_buffs_fraction_default(EntityId self,F64 fraction,I64 limit,
                                       EventId parent=no_event) {
    const auto snapshot_target=rule_opponent(self);
    const auto picked=rule_default_buff_fraction(snapshot_target,fraction,limit);
    if(picked.is_null)return;
    begin_delayed_logging();
    for(std::int32_t type=101;type<=107;++type) {
        const I64 amount=picked.amounts[std::size_t(type-101)];
        // Keep original requested amount. The shared helper re-resolves loss
        // then gain receiver and gives the removal Event as gain's parent.
        (void)rule_steal_stack(self,I64{type},amount,parent);
    }
    flush_logging();
}
