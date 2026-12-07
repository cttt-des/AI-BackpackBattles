// Optional Runtime members after random_stack_atoms.inc. Exact I64 amount,
// Event parent,nullable IntArray list,default Null priority only.
void rule_steal_random_buff_selected(EntityId self,I64 number,EventId parent,
                                     arrays::IntArray available) {
    const auto snapshot_target=rule_opponent(self);
    buffs::Picked remaining{};
    // Source replaces possibleBuffs==Null with getBuffs(),but a real empty
    // list stays empty. Capture length once and re-read each live element.
    const std::uint32_t length=available.is_null()?7u:available.node->length;
    const arrays::Capture<I64> captured{available,length};
    for(std::uint32_t i=0;i<length;++i) {
        const I64 type=available.is_null()?I64{101}+I64{i}:
            arrays::captured_at_assume_in_range(captured,i);
        // Source target.getStacks(unknown/Null target) returns Null;Null>0 is
        // false without a numeric conversion. Int -1 is not a Null key.
        if(snapshot_target==no_entity||type<I64{100}||type>I64{110})continue;
        const I64 count=rule_character_stack(snapshot_target,static_cast<std::int32_t>(type));
        if(!numeric::gt(count,I64{0}))continue;
        bool found=false;
        for(std::uint8_t n=0;n<remaining.count;++n)
            if(remaining.entries[n].type==type) {
                // Source Dictionary assignment overwrites,never accumulates a
                // duplicate input key and never changes its first position.
                remaining.entries[n].amount=count;found=true;break;
            }
        if(!found)remaining.add(static_cast<std::int32_t>(type),count);
    }
    // This amount is already I64. Source range() happens AFTER the snapshot;
    // no early nonpositive return may skip the reads/comparisons or flush.
    const auto picked=rule_random_pick_snapshot(remaining,number);
    begin_delayed_logging();
    for(std::uint8_t n=0;n<picked.count;++n) {
        const auto entry=picked.entries[n];
        const auto loser=rule_opponent(self);
        if(loser!=no_entity) {
            const auto result=stacks.lose(*this,static_cast<std::uint8_t>(loser),entry.type,
                                          entry.amount,self,parent,false);
            if(!result)stop(Domain::buff,unsigned(result.status),self);
        }
        // Resolve AFTER synchronous loss callbacks. Protection/removal result
        // does not reduce the original selected gain;both parents stay original.
        const auto receiver=rule_character(self);
        (void)rule_random_stack_give(self,receiver,entry.type,entry.amount,parent);
    }
    flush_logging();
}
