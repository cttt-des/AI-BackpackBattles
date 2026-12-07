// Source-bound scalar Character modifiers. No new state or reset work.
template<auto Member,class N> void rule_character_add_int(EntityId target,N amount) {
    if(target==no_entity)return;
    auto& value=s.characters[target].*Member;
    value=numeric::as_int(numeric::add(value,amount));
}
template<auto Member,class N> void rule_character_add_float(EntityId target,N amount) {
    if(target==no_entity)return;
    auto& value=s.characters[target].*Member;
    value=numeric::as_float(numeric::add(value,amount));
}
template<auto Member,class N> void rule_character_change_buff_field(EntityId target,I64 type,N amount) {
    if(target==no_entity||type<100||type>110)return; // actual Null Buff void call
    auto& value=s.characters[target].buff[static_cast<unsigned>(type-100)].*Member;
    value=numeric::as_float(numeric::add(value,amount));
}
template<class N> void rule_character_reduce_unhealing(EntityId target,N amount) {
    if(target==no_entity)return;
    const F64 coerced=numeric::as_float(amount);
    auto& value=s.characters[target].unhealing_amount;
    value=numeric::max(F64{0.0},numeric::sub(value,coerced));
    // The installed snapshotCharacterStat(Unhealing) hook is empty.
}
template<class N> EventId rule_character_start_rage(EntityId target,EntityId origin,N duration,
        EventId parent=no_event,bool apply_bonus=true) {
    if(target==no_entity)return no_event;
    return start_battle_rage(static_cast<std::uint8_t>(target),origin,duration,parent,apply_bonus);
}
void rule_item_cooldown_effect(EntityId item) {
    if(item!=no_entity)rule_cooldown(item);
}
