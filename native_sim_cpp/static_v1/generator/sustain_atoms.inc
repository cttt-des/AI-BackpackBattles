// Include INSIDE Runtime. Queries read the existing authoritative Character
// Buff fields;no shadow counters,container/Stats view,consumption or new pool.

template<class N> bool rule_sustain_check_mana(EntityId self,N amount) {
    static_assert(numeric::is_scalar<N>);
    if(self==no_entity) {stop(Domain::unsupported,818);return false;}
    const auto character=rule_character(self); // actual virtual dependency
    // Source Null.getMana yields Null;gd_ge uses gd_le_slow and returnsfalse,
    // including negative/zero amount. Never substitute numeric Mana0 here.
    if(character==no_entity)return false;
    return numeric::ge(s.characters[character].buff[5].amount,amount);
}
bool rule_sustain_check_mana_null(EntityId self) {
    if(self==no_entity) {stop(Domain::unsupported,818);return false;}
    // Required but explicitNull amount:the source still resolves character()
    // and reads getMana before gd_ge(...,Null)=false. The read has no effects.
    (void)rule_character(self);
    return false;
}

I64 rule_sustain_get_stacks(EntityId character,I64 type) {
    if(!rule_character_require_scalar_result(character))return I64{0};
    if(type<I64{100}||type>I64{110}) {
        // A missing dictionary key calls getStacks on Null,returning Null.
        // This fixed-I64 view must reject that result,not accept fabricated0.
        stop(Domain::unsupported,819,character);return I64{0};
    }
    return s.characters[character].buff[static_cast<unsigned>(type-100)].amount;
}
template<bool Debuffs> I64 rule_sustain_sum_stacks(EntityId character) {
    if(!rule_character_require_scalar_result(character))return I64{0};
    I64 count=0;
    constexpr unsigned begin=Debuffs?108:101;
    constexpr unsigned end=Debuffs?111:108;
    // getBuffs excludes Block100. Ordered Int additions never pass through a
    // Double accumulator or clamp individual/total stacks.
    for(unsigned type=begin;type<end;++type)
        count=numeric::add(count,s.characters[character].buff[type-100].amount);
    return count;
}
F64 rule_sustain_unhealing(EntityId character) {
    if(!rule_character_require_scalar_result(character))return F64{0.0};
    return s.characters[character].unhealing_amount;
}
F64 rule_sustain_stamina_regeneration(EntityId character) {
    if(!rule_character_require_scalar_result(character))return F64{0.0};
    return s.characters[character].stamina_regen;
}
F64 rule_sustain_missing_stamina(EntityId character) {
    if(!rule_character_require_scalar_result(character))return F64{0.0};
    const auto& value=s.characters[character];
    return numeric::sub(numeric::add(value.max_stamina,value.temp_max_stamina),value.cur_stamina);
}
bool rule_sustain_full_stamina(EntityId character) {
    if(!rule_character_require_scalar_result(character))return false;
    // Preserve max+temporary-current before comparison,not current>=max:
    // the subtraction's FP work and negative missing values are observable.
    return numeric::le(rule_sustain_missing_stamina(character),I64{0});
}
