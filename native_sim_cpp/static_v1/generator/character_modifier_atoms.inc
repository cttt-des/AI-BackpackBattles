// Source-bound Character operations on existing state. Include inside Runtime.
// Numeric amount tags survive until the original annotated field assignment.
template<class N> void rule_character_add_fatigue_damage(EntityId target,N amount) {
    if(target==no_entity)return;
    rule_character_add_int<&battle::CharacterState::bonus_fatigue_damage>(target,amount);
    event.bus.emit(*this,target,101,{}); // fatigue_damage_changed, after assignment
}
template<class N> void rule_character_change_max_health_gain(EntityId target,N amount) {
    rule_character_add_float<&battle::CharacterState::temp_max_health_gain>(target,amount);
    // snapshotCharacterStat's installed NativeHooks body is empty.
}
template<bool Debuffs,class N> void rule_character_change_nullify_chances(EntityId target,N chance) {
    if(target==no_entity)return;
    constexpr unsigned begin=Debuffs?108:101;
    constexpr unsigned end=Debuffs?111:108;
    for(unsigned type=begin;type<end;++type)
        rule_character_change_resist_chance(target,I64(type),chance);
}
template<class N> void rule_character_change_debuff_protection(EntityId target,N chance) {
    if(target==no_entity)return;
    for(unsigned type=108;type<=110;++type) {
        auto& value=s.characters[target].buff[type-100].cleanse_protection_chance_percent;
        value=numeric::as_float(numeric::add(value,chance));
    }
}
bool rule_character_is_vulnerable(EntityId target) {
    if(!rule_character_require_scalar_result(target))return false;
    return !s.characters[target].invulnerable;
}

template<class N> void rule_character_change_poison_crit(EntityId target,N amount) {
    static_assert(numeric::is_scalar<N>);
    if(target==no_entity)return;
    // CoreCharacter forwards to its own live poisonDamageSource,whose
    // addCritChancePercent performs this addition without clamping/hooks.
    auto& chance=s.characters[target].poison_source.crit_chance;
    chance=numeric::as_float(numeric::add(chance,amount));
}
template<class N> EventId rule_character_lose_health(EntityId target,N amount,
        EntityId item=no_entity,EventId parent=no_event) {
    static_assert(numeric::is_scalar<N>);
    if(target==no_entity)return no_event;
    auto& character=s.characters[target];
    character.cur_health=numeric::as_float(numeric::sub(character.cur_health,amount));
    damage::damage_number_position(*this);
    // spawnNumberLabel is the installed empty hook;do not convert its unused
    // unannotated amount argument merely to fit a native helper signature.
    EventId id=no_event;
    if(item!=no_entity) {
        const I64 event_amount=numeric::as_int(numeric::neg(amount));
        id=lose_health_event(static_cast<std::uint8_t>(target),damage::Origin::entity(item),event_amount,parent);
        event.emit(*this,target,damage_signal(damage::Signal::CharacterDamaged),id,integer_arguments(id,event_amount));
        if(event.error!=events::Error::none)stop(Domain::event,unsigned(event.error),target);
    }
    health_ui(static_cast<std::uint8_t>(target));
    if(numeric::le(character.cur_health,I64{0}))death(static_cast<std::uint8_t>(target));
    return id;
}
