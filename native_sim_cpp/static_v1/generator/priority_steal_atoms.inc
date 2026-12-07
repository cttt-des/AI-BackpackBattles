// Runtime member after random_stack_atoms.inc. The authenticated sole caller
// passes existing getBuffs() view and Regeneration102;no new list producer.
void rule_steal_random_buff_priority_enum(EntityId self,I64 number,EventId parent,
                                         I64EnumView available,I64 priority) {
    const auto snapshot_target=rule_opponent(self);
    buffs::Picked remaining{};
    for(std::size_t index=0;index<available.count;++index) {
        const auto type=static_cast<std::int32_t>(available[index]);
        if(snapshot_target==no_entity)continue;
        const I64 count=rule_character_stack(snapshot_target,type);
        if(numeric::gt(count,I64{0}))remaining.add(type,count);
    }
    buffs::Picked picked{};
    I64 priority_count=0;
    std::uint8_t priority_index=remaining.count;
    for(std::uint8_t index=0;index<remaining.count;++index)
        if(remaining.entries[index].type==priority) {
            priority_count=remaining.entries[index].amount;priority_index=index;break;
        }
    // Both are actual Ints. Frozen gd_min keeps its exact Int/Int branch.
    const I64 reserved=numeric::min(number,priority_count);
    if(numeric::gt(reserved,I64{0})) {
        picked.add(static_cast<std::int32_t>(priority),reserved);
        number=numeric::sub(number,reserved);
        auto& count=remaining.entries[priority_index].amount;
        count=numeric::sub(count,reserved);
        if(numeric::le(count,I64{0})) {
            // CoreUtil.dictSub erases and shifts,never swaps its last key.
            for(std::uint8_t next=priority_index+1;next<remaining.count;++next)
                remaining.entries[next-1]=remaining.entries[next];
            --remaining.count;
        }
    }
    const auto random=rule_random_pick_snapshot(remaining,number);
    for(std::uint8_t index=0;index<random.count;++index)
        picked.add(random.entries[index].type,random.entries[index].amount);
    // Always run the real delayed batch,including empty/Null target/number0.
    // All selection is complete before any mutation or queued callback.
    begin_delayed_logging();
    for(std::uint8_t index=0;index<picked.count;++index) {
        const auto entry=picked.entries[index];
        const auto loser=rule_opponent(self);
        if(loser!=no_entity) {
            const auto result=stacks.lose(*this,static_cast<std::uint8_t>(loser),entry.type,
                entry.amount,self,parent,false);
            if(!result)stop(Domain::buff,unsigned(result.status),self);
        }
        const auto receiver=rule_character(self);
        // Unlike stealStack,BOTH events retain the original parent. Protection
        // or a later live receiver cannot replace the original picked amount.
        (void)rule_random_stack_give(self,receiver,entry.type,entry.amount,parent);
    }
    flush_logging();
}
