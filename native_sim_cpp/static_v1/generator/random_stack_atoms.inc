// Optional CoreItem common-body fragment. Include INSIDE kernel::Runtime.
// Authority, default-list domain and source hashes:random_stack_atoms_contract.json.
// No leaf body, Variant, dynamic fallback, extra RNG or foreign-ID guard.

// These keys are the source-generated Dictionary keys for the closed default
// lists only. -1 represents its real Null key (not stack type Int -1).
// The latter is reachable from getLeastStacks' literal 10000 sentinel and
// empty getMostStacks,so it must not silently become a valid Buff index.
static constexpr std::int32_t rule_random_null_stack=-1;

template<class N>
EventId rule_random_stack_give(EntityId self,EntityId target,std::int32_t type,N amount,EventId parent) {
    static_assert(numeric::is_scalar<N>);
    if(!numeric::gt(amount,I64{0}))return no_event;
    if(type==rule_random_null_stack) {
        // giveStacks coerces its Null key to Int0;buffPowers[0] is absent.
        // numeric*Null is Null,and round(Null) is Float+0. The target's
        // gainStacks(0,0,...) has a Null buff receiver and returns Null.
        (void)numeric::round(F64{0.0});
        return no_event;
    }
    // Preserve Source argument FP work even if the nullable receiver skips the callee.
    const volatile F64 rounded=numeric::round(numeric::mul(amount,s.item(self).buff_power[type-100]));
    // Argument multiplication/round happens even when the receiver is Null.
    // Int coercion belongs to CoreCharacter.gainStacks and happens only now.
    if(target==no_entity)return no_event;
    const I64 count=numeric::as_int(rounded);
    const auto result=stacks.gain(*this,static_cast<std::uint8_t>(target),type,count,-1.0,self,parent);
    if(!result)stop(Domain::buff,unsigned(result.status),self);
    return result.event;
}

buffs::Picked rule_random_pick_to_give(std::int32_t first,std::int32_t last,I64 number) {
    buffs::Picked picked{};
    for(I64 draw=0;draw<number;++draw) {
        // CoreRng.pickRandomElement -> randi_range(0,size-1),including size1.
        const auto type=first+static_cast<std::int32_t>(integer(0,I64(last-first)));
        picked.add(type,I64{1}); // first selection determines Dictionary order
    }
    return picked;
}

template<class N> void rule_cleanse_random_debuffs(EntityId self,N amount,EventId parent=no_event) {
    static_assert(numeric::is_scalar<N>);
    const auto target=rule_character(self);
    // The source snapshots current stacks BEFORE range() coerces numDebuffs.
    // A source-null target has no positive entries and still does that cast.
    buffs::Picked remaining{};
    if(target!=no_entity)for(std::int32_t type=108;type<=110;++type) {
        const I64 count=rule_character_stack(target,type);
        if(numeric::gt(count,I64{0}))remaining.add(type,count);
    }
    const I64 number=numeric::as_int(amount);
    auto picked=rule_random_pick_snapshot(remaining,number);
    begin_delayed_logging();
    for(std::uint8_t n=0;n<picked.count;++n) {
        const auto receiver=rule_character(self); // source re-resolves each row
        if(receiver!=no_entity) {
            const auto result=stacks.lose(*this,static_cast<std::uint8_t>(receiver),picked.entries[n].type,picked.entries[n].amount,self,parent,false);
            if(!result)stop(Domain::buff,unsigned(result.status),self);
        }
    }
    flush_logging();
}

buffs::Picked rule_random_pick_snapshot(buffs::Picked remaining,I64 number) {
    buffs::Picked picked{};
    // GdDict::erase shifts later entries;never swap with the last key.
    // Exhaustion suppresses further draws,not count==1.
    for(I64 draw=0;draw<number;++draw)if(remaining.count) {
        const auto index=static_cast<std::uint8_t>(integer(0,I64(remaining.count)-I64{1}));
        picked.add(remaining.entries[index].type,I64{1});
        auto& count=remaining.entries[index].amount;
        count=numeric::sub(count,I64{1});
        if(numeric::le(count,I64{0})) {
            for(std::uint8_t k=index+1;k<remaining.count;++k)remaining.entries[k-1]=remaining.entries[k];
            --remaining.count;
        }
    }
    return picked;
}

template<class N> void rule_remove_random_buffs(EntityId self,N amount,EventId parent=no_event) {
    static_assert(numeric::is_scalar<N>);
    const auto target=rule_opponent(self);
    buffs::Picked remaining{};
    if(target!=no_entity)for(std::int32_t type=101;type<=107;++type) {
        const I64 count=rule_character_stack(target,type);
        if(numeric::gt(count,I64{0}))remaining.add(type,count);
    }
    const auto picked=rule_random_pick_snapshot(remaining,numeric::as_int(amount));
    begin_delayed_logging();
    for(std::uint8_t n=0;n<picked.count;++n) {
        const auto receiver=rule_opponent(self);
        if(receiver!=no_entity) {
            const auto result=stacks.lose(*this,static_cast<std::uint8_t>(receiver),picked.entries[n].type,picked.entries[n].amount,self,parent,false);
            if(!result)stop(Domain::buff,unsigned(result.status),self);
        }
    }
    flush_logging();
}

template<class N> void rule_give_random_buffs(EntityId self,N amount,EventId parent=no_event,EntityId target=no_entity) {
    static_assert(numeric::is_scalar<N>);
    // Unlike the other six entry parameters,numBuffs has an Int annotation.
    const I64 number=numeric::as_int(amount);
    if(target==no_entity)target=rule_character(self);
    const auto picked=rule_random_pick_to_give(101,107,number);
    begin_delayed_logging();
    for(std::uint8_t n=0;n<picked.count;++n)
        (void)rule_random_stack_give(self,target,picked.entries[n].type,picked.entries[n].amount,parent);
    flush_logging();
}

template<class N> void rule_inflict_random_debuffs(EntityId self,N amount,EventId parent=no_event) {
    static_assert(numeric::is_scalar<N>);
    const auto picked=rule_random_pick_to_give(108,110,numeric::as_int(amount));
    begin_delayed_logging();
    for(std::uint8_t n=0;n<picked.count;++n) {
        const auto target=rule_opponent(self);
        (void)rule_random_stack_give(self,target,picked.entries[n].type,picked.entries[n].amount,parent);
    }
    flush_logging();
}

template<class N> void rule_give_most_buffs(EntityId self,N amount,EventId parent=no_event) {
    static_assert(numeric::is_scalar<N>);
    const auto target=rule_character(self);
    I64 current_values[7]{};
    if(target!=no_entity)for(std::int32_t type=101;type<=107;++type)
        current_values[type-101]=rule_character_stack(target,type);
    I64 maximum=0;std::int32_t candidates[7]{};std::uint8_t count=0;
    if(target!=no_entity)for(std::int32_t type=101;type<=107;++type) {
        const I64 current=current_values[type-101];
        if(numeric::eq(current,maximum))candidates[count++]=type;
        else if(numeric::gt(current,maximum)) {count=0;candidates[count++]=type;maximum=current;}
    }
    // Empty candidates still draw randi_range(0,-1);array access yields Null.
    const I64 index=integer(0,I64(count)-I64{1});
    const auto type=count?candidates[static_cast<std::uint8_t>(index)]:rule_random_null_stack;
    const auto receiver=rule_character(self);
    (void)rule_random_stack_give(self,receiver,type,amount,parent);
}

template<class N> void rule_give_least_buffs(EntityId self,N amount,EntityId target=no_entity,EventId parent=no_event) {
    static_assert(numeric::is_scalar<N>);
    if(target==no_entity)target=rule_character(self);
    struct Prior {std::int32_t type;I64 amount;bool null_value;};
    Prior prior[8]{};std::uint8_t prior_count=7;
    for(std::uint8_t n=0;n<7;++n) {
        const auto type=std::int32_t(101+n);
        prior[n]={type,target==no_entity?I64{0}:rule_character_stack(target,type),target==no_entity};
    }
    buffs::Picked picked{};
    // Bool's first subtraction produces Float;0/1 -> double is exact and has
    // no effects,so the typed counter can use that result type from the start.
    using Counter=decltype(numeric::sub(amount,I64{1}));
    Counter left=amount;
    while(numeric::gt(left,I64{0})) {
        I64 least=10000;std::int32_t candidates[8]{};std::uint8_t count=0;
        for(std::uint8_t n=0;n<prior_count;++n) {
            const auto& row=prior[n];
            // Source Null<integer and Null==integer are both false.
            if(row.null_value)continue;
            if(numeric::lt(row.amount,least)) {least=row.amount;count=0;candidates[count++]=row.type;}
            else if(numeric::eq(row.amount,least))candidates[count++]=row.type;
        }
        const I64 index=integer(0,I64(count)-I64{1});
        const auto type=count?candidates[static_cast<std::uint8_t>(index)]:rule_random_null_stack;
        picked.add(type,I64{1});
        std::uint8_t slot=0;while(slot<prior_count&&prior[slot].type!=type)++slot;
        if(slot==prior_count)prior[prior_count++]={type,I64{1},false};
        else {prior[slot].amount=numeric::add(prior[slot].amount,I64{1});prior[slot].null_value=false;}
        left=numeric::sub(left,I64{1});
    }
    // This wrapper uses Immediate logging;do not introduce delayed mode.
    for(std::uint8_t n=0;n<picked.count;++n)
        (void)rule_random_stack_give(self,target,picked.entries[n].type,picked.entries[n].amount,parent);
}

template<class N> void rule_give_all_buffs(EntityId self,N amount=I64{1},EventId parent=no_event) {
    static_assert(numeric::is_scalar<N>);
    (void)parent; // Source accepts/evaluates it but DOES NOT forward it.
    for(std::int32_t type=101;type<=107;++type) {
        const auto target=rule_character(self);
        (void)rule_random_stack_give(self,target,type,amount,no_event);
    }
}
