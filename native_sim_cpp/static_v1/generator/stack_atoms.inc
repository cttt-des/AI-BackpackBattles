// Optional source-bound CoreItem member fragment. Include INSIDE
// kernel::Runtime after host_methods.inc; not automatically admitted/merged.
// Frozen authority and scalar/default/FP contracts: stack_atoms_contract.json.
// No GdVal, dictionaries, leaf rule, wrapper log/RNG, or hot finite guard.

template<std::int32_t Type,bool Used,bool Opponent,class N>
EventId rule_stack_atom_change(EntityId self,N amount,EventId parent) {
    static_assert(Type>=100&&Type<=110,"source stack type only");
    static_assert(numeric::is_scalar<N>,"unproved amount type is unsupported");
    // Resolve the virtual receiver BEFORE entering the character's Int
    // annotation boundary. A Null receiver never coerces a Float amount.
    const auto target=[&]() {
        if constexpr(Opponent)return rule_opponent(self);
        else return rule_character(self);
    }();
    if(target==no_entity)return no_event;
    if(target>1) {stop(Domain::unsupported,911,self);return no_event;}
    const I64 count=numeric::as_int(amount);
    // No positive guard, buff-power scaling, manual metric, or extra event.
    // The shared Buff transition owns zero/negative/protected/temporary paths,
    // original label draws, parent/origin, and synchronous changed listeners.
    if constexpr(Used) {
        const auto result=stacks.use(*this,static_cast<std::uint8_t>(target),Type,count,self,parent);
        if(!result)stop(Domain::buff,unsigned(result.status),self);
        return result.event;
    } else {
        const auto result=stacks.lose(*this,static_cast<std::uint8_t>(target),Type,count,self,parent,false);
        if(!result)stop(Domain::buff,unsigned(result.status),self);
        return result.event;
    }
}

template<class N> EventId rule_stack_use_block(EntityId self,N amount,EventId parent=no_event) {
    return rule_stack_atom_change<100,true,false>(self,amount,parent);
}
template<class N> EventId rule_stack_use_lucky(EntityId self,N amount,EventId parent=no_event) {
    return rule_stack_atom_change<101,true,false>(self,amount,parent);
}
template<class N> EventId rule_stack_use_regeneration(EntityId self,N amount,EventId parent=no_event) {
    return rule_stack_atom_change<102,true,false>(self,amount,parent);
}
template<class N> EventId rule_stack_use_vampirism(EntityId self,N amount,EventId parent=no_event) {
    return rule_stack_atom_change<103,true,false>(self,amount,parent);
}
template<class N> EventId rule_stack_use_spikes(EntityId self,N amount,EventId parent=no_event) {
    return rule_stack_atom_change<104,true,false>(self,amount,parent);
}
template<class N> EventId rule_stack_use_mana(EntityId self,N amount,EventId parent=no_event) {
    // CoreCharacter.useMana first coerces Int,then forwards to useStacks.
    return rule_stack_atom_change<105,true,false>(self,amount,parent);
}
template<class N> EventId rule_stack_use_heat(EntityId self,N amount,EventId parent=no_event) {
    return rule_stack_atom_change<107,true,false>(self,amount,parent);
}

template<class N> void rule_stack_lose_block(EntityId self,N amount,EventId parent=no_event) {
    (void)rule_stack_atom_change<100,false,false>(self,amount,parent);
}
template<class N> void rule_stack_lose_lucky(EntityId self,N amount,EventId parent=no_event) {
    (void)rule_stack_atom_change<101,false,false>(self,amount,parent);
}
template<class N> void rule_stack_lose_spikes(EntityId self,N amount,EventId parent=no_event) {
    (void)rule_stack_atom_change<104,false,false>(self,amount,parent);
}
template<class N> void rule_stack_lose_vampirism(EntityId self,N amount,EventId parent=no_event) {
    (void)rule_stack_atom_change<103,false,false>(self,amount,parent);
}
template<class N> void rule_stack_lose_heat(EntityId self,N amount,EventId parent=no_event) {
    (void)rule_stack_atom_change<107,false,false>(self,amount,parent);
}
template<class N> void rule_stack_lose_empower(EntityId self,N amount,EventId parent=no_event) {
    (void)rule_stack_atom_change<106,false,false>(self,amount,parent);
}

template<class N> void rule_stack_remove_mana(EntityId self,N amount,EventId parent=no_event) {
    (void)rule_stack_atom_change<105,false,true>(self,amount,parent);
}
template<class N> void rule_stack_remove_lucky(EntityId self,N amount,EventId parent=no_event) {
    (void)rule_stack_atom_change<101,false,true>(self,amount,parent);
}
template<class N> void rule_stack_remove_spikes(EntityId self,N amount,EventId parent=no_event) {
    (void)rule_stack_atom_change<104,false,true>(self,amount,parent);
}
template<class N> void rule_stack_remove_vampirism(EntityId self,N amount,EventId parent=no_event) {
    (void)rule_stack_atom_change<103,false,true>(self,amount,parent);
}
template<class N> EventId rule_stack_remove_regeneration(EntityId self,N amount,EventId parent=no_event) {
    // This particular remove wrapper returns the character's Event/null.
    return rule_stack_atom_change<102,false,true>(self,amount,parent);
}

template<class N> bool rule_stack_try_use_lucky(EntityId self,N amount,EventId parent=no_event) {
    static_assert(numeric::is_scalar<N>,"unproved amount type is unsupported");
    const auto first=rule_character(self);
    // gd_ge(Null,numeric) is false;it is not numeric zero >= amount.
    if(first==no_entity)return false;
    if(first>1) {stop(Domain::unsupported,912,self);return false;}
    const I64 current=rule_character_stack(first,101);
    if(!numeric::ge(current,amount))return false;
    // Compare the ORIGINAL scalar amount,then resolve character AGAIN on the
    // useLucky path. Neither a positive guard nor an Event truth test exists.
    (void)rule_stack_use_lucky(self,amount,parent);
    return true;
}

template<std::int32_t Type,class N>
I64 rule_stack_atom_cleanse(EntityId self,N amount,EventId parent) {
    static_assert(Type==108||Type==109||Type==110,"three source debuffs only");
    static_assert(numeric::is_scalar<N>,"unproved amount type is unsupported");
    // These three SOURCE parameters are annotated Int:coerce before even the
    // first virtual character()/getter call,including the current==0 path.
    I64 requested=numeric::as_int(amount);
    const auto first=rule_character(self);
    if(first==no_entity) {
        // Null != Int0,so the source does not early-return. gd_min(Null,Int)
        // takes its FLOAT branch:as_float(Null)=+0,as_float(Int)=double(Int),
        // af<bf?af:bf,then the annotated assignment coerces back to Int.
        // Preserve that conversion/FP work;an integer min(0,requested) differs
        // for large negative Ints and can lose the source exception flags.
        requested=numeric::as_int(numeric::min(F64{0.0},requested));
    } else {
        if(first>1) {stop(Domain::unsupported,913,self);return I64{0};}
        const I64 current=rule_character_stack(first,Type);
        if(current==I64{0})return I64{0};
        // Both source operands are Int here:gd_min selects its integer path.
        requested=numeric::as_int(numeric::min(current,requested));
    }
    const auto second=rule_character(self);
    if(second==no_entity)return requested;
    if(second>1) {stop(Domain::unsupported,913,self);return requested;}
    const auto result=stacks.lose(*this,static_cast<std::uint8_t>(second),Type,requested,self,parent,false);
    if(!result)stop(Domain::buff,unsigned(result.status),self);
    // Return the requested min,not the observed current delta/Event amount.
    // Protection,negative inputs or synchronous callbacks may change net loss.
    return requested;
}

template<class N> I64 rule_stack_cleanse_poison(EntityId self,N amount,EventId parent=no_event) {
    return rule_stack_atom_cleanse<108>(self,amount,parent);
}
template<class N> I64 rule_stack_cleanse_blind(EntityId self,N amount,EventId parent=no_event) {
    return rule_stack_atom_cleanse<109>(self,amount,parent);
}
template<class N> I64 rule_stack_cleanse_cold(EntityId self,N amount,EventId parent=no_event) {
    return rule_stack_atom_cleanse<110>(self,amount,parent);
}
