// Runtime members, after random_stack_atoms.inc/character_tail_atoms.inc.
// Only fixed positive Int snapshots enter the existing ordered selector.
buffs::Picked rule_pick_positive_stacks_enum(I64EnumView available,I64 number,EntityId target) {
    buffs::Picked remaining{};
    for(std::size_t i=0;i<available.count;++i) {
        // Source Null.getStacks() is Null and Null>Int0 is false. Do not enter
        // the ordinary nonnullable Int getter for this private filtered case.
        if(target==no_entity)continue;
        const auto type=static_cast<std::int32_t>(available[i]);
        const I64 count=rule_character_stack(target,type);
        if(numeric::gt(count,I64{0}))remaining.add(type,count);
    }
    return rule_random_pick_snapshot(remaining,number);
}

I64 rule_stack_picks_amount(const buffs::Picked& picked,I64 key) {
    // The only key is this same immutable value's Source foreach key.
    for(std::uint8_t i=0;i<picked.count;++i)
        if(picked.entries[i].type==key)return picked.entries[i].amount;
    stop(Domain::unsupported,885);return I64{0}; // failure,not missing-key Int0
}

I64 rule_stack_loss_event_amount(EventId id) {
    // Actual 103 truth-guarded ordinary loss -> Stack factory amount:Int.
    // Policy freezes every Source params writer; no Float cast/tag projection.
    const auto* row=event.events.get(id);
    if(!row){stop(Domain::unsupported,886);return I64{0};}
    return row->integer;
}

random_stacks::UseOneBuffResult rule_use_one_random_buff(EntityId self,I64 number) {
    // Source defaults availableBuffs to getBuffs before resolving character.
    const auto available=rule_core_const_buffs();
    const auto target=rule_character(self);
    const auto picked=rule_pick_positive_stacks_enum(available,number,target);
    if(picked.count==0)return {}; // no mode change/flush,including old queue

    // Literal Int1 is certified at generation. Keep outer Array presence even
    // if a live nullable actor yields a Null element. No shared scratch/alias.
    random_stacks::UseOneBuffResult result{true,no_event};
    begin_delayed_logging();
    const auto receiver=rule_character(self);
    if(receiver!=no_entity) {
        const auto& row=picked.entries[0];
        const auto used=stacks.use(*this,static_cast<std::uint8_t>(receiver),
            row.type,row.amount,self,no_event);
        if(!used)stop(Domain::buff,unsigned(used.status),self);
        result.first=used.event;
    }
    // Append-before-flush is represented by result.first above. Flush can
    // emit arbitrary old records and reenter; EventId/local result stay valid.
    flush_logging();
    return result;
}
