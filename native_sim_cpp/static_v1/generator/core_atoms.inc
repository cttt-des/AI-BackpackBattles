// Source-bound optional fragment, included INSIDE kernel::Runtime after
// host_methods.inc. Not included by the current closure until Root/T3 merge it.
// Authority: frozen shard_00.cpp:2818-2828,2922-2941,3993-4010,4163-4168;
// shard_02.cpp:3798-3807,3833-3840,4078-4081,4648-4655.
// Scalar input/range obligations are in core_atoms_contract.json. No Variant,
// dictionary lookup, generated leaf rule, label/RNG duplicate or hot finite guard.

template<std::int32_t Type,class N>
EventId rule_atom_inflict_stacks(EntityId self,N amount,EventId parent) {
    static_assert(Type==108||Type==109||Type==110,"three source debuffs only");
    static_assert(numeric::is_scalar<N>,"unproved amount type is unsupported");
    // The source evaluates opponent() before entering giveStacks' amount guard.
    // Keep its generated dispatch;never replace it by 1-char_side(self).
    const auto target=rule_opponent(self);
    if(!numeric::gt(amount,I64{0}))return no_event;
    // Preserve Source argument FP work even if the nullable receiver skips the callee.
    const volatile F64 rounded=numeric::round(numeric::mul(amount,s.item(self).buff_power[Type-100]));
    // Null receiver still evaluated the argument multiplication/round, but did
    // not enter CoreCharacter.gainStacks' Int coercion. No Null->zero fiction.
    if(target==no_entity)return no_event;
    if(target>1) {stop(Domain::unsupported,901,self);return no_event;}
    const I64 count=numeric::as_int(rounded);
    // Do not clamp a negative multiplier or skip a rounded-zero callee. The
    // shared CoreBuff primitive owns its source no-op guard,metrics,events,
    // amplification/resist/reflect rolls,and gain label BEFORE synchronous emit.
    const auto result=stacks.gain(*this,static_cast<std::uint8_t>(target),Type,count,-1.0,self,parent);
    if(!result)stop(Domain::buff,unsigned(result.status),self);
    return result.event;
}

template<class N> EventId rule_atom_inflict_poison(EntityId self,N amount,EventId parent=no_event) {
    return rule_atom_inflict_stacks<108>(self,amount,parent);
}
template<class N> EventId rule_atom_inflict_blind(EntityId self,N amount,EventId parent=no_event) {
    return rule_atom_inflict_stacks<109>(self,amount,parent);
}
template<class N> void rule_atom_inflict_cold(EntityId self,N amount,EventId parent=no_event) {
    // Frozen CoreItem.inflictCold discards giveStacks' Event and returns Null.
    // Unlike Poison/Blind it must not acquire an EventId result in typed IR.
    (void)rule_atom_inflict_stacks<110>(self,amount,parent);
}

template<class N> EventId rule_atom_try_use_mana(EntityId self,N amount,EventId parent=no_event) {
    static_assert(numeric::is_scalar<N>,"unproved amount type is unsupported");
    const auto first=rule_character(self);
    if(first!=no_entity) {
        if(first>1) {stop(Domain::unsupported,902,self);return no_event;}
        const I64 current=rule_character_stack(first,105);
        // Compare the ORIGINAL numeric amount. In particular do not truncate a
        // fractional mana cost before checking sufficiency or apply buff power.
        if(numeric::lt(current,amount))return no_event;
    }
    // If the first receiver was Null, getMana returned Null and gd_lt_slow
    // returned false (gd_rt.cpp:396-404). It was NOT a numeric zero comparison.
    // On the successful branch CoreItem.useMana resolves character() again;
    // the two virtual calls must not be cached or consolidated.
    const auto second=rule_character(self);
    if(second==no_entity)return no_event;
    if(second>1) {stop(Domain::unsupported,903,self);return no_event;}
    // CoreCharacter.useMana coerces Int only now,then useStacks does the same
    // already-Int coercion. Negative/zero values intentionally reach lose(used).
    const I64 count=numeric::as_int(amount);
    const auto result=stacks.use(*this,static_cast<std::uint8_t>(second),105,count,self,parent);
    if(!result)stop(Domain::buff,unsigned(result.status),self);
    return result.event;
}
