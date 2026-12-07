// Include INSIDE Runtime after random_stack_atoms.inc. Only the default
// 101..107 possible list and Null priority are certified by this fragment.
template<class N> void rule_steal_random_buff_default(EntityId self,N amount,EventId parent=no_event) {
    static_assert(numeric::is_scalar<N>||std::is_same_v<N,std::nullptr_t>);
    const auto snapshot_target=rule_opponent(self);
    buffs::Picked remaining{};
    if(snapshot_target!=no_entity)for(std::int32_t type=101;type<=107;++type) {
        const I64 count=rule_character_stack(snapshot_target,type);
        if(numeric::gt(count,I64{0}))remaining.add(type,count);
    }
    // The source parameter is unannotated. Its range() Int conversion occurs
    // AFTER the live opponent stack snapshot,not at wrapper entry.
    const I64 number=[&]() {
        if constexpr(std::is_same_v<N,std::nullptr_t>)return I64{0};
        else if constexpr(std::is_same_v<N,F64>) {
            const volatile F64 source_amount=amount;
            return numeric::as_int(source_amount); // preserve the runtime cast/FP work
        }
        else return numeric::as_int(amount);
    }();
    const auto picked=rule_random_pick_snapshot(remaining,number);
    begin_delayed_logging();
    for(std::uint8_t n=0;n<picked.count;++n) {
        const auto entry=picked.entries[n]; // no element reference across callbacks
        const auto loser=rule_opponent(self);
        if(loser!=no_entity) {
            const auto result=stacks.lose(*this,static_cast<std::uint8_t>(loser),entry.type,entry.amount,self,parent,false);
            if(!result)stop(Domain::buff,unsigned(result.status),self);
        }
        // Source ignores the removal result/protection and gives the original
        // picked count. It re-resolves character AFTER synchronous loss callbacks.
        // Both events use the ORIGINAL parent;stealStack's removeEvent parent
        // convention is intentionally different and is not used here.
        const auto receiver=rule_character(self);
        (void)rule_random_stack_give(self,receiver,entry.type,entry.amount,parent);
    }
    flush_logging(); // even no positive source stacks/nonpositive range length
}
