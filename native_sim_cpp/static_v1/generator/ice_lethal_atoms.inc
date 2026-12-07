// Only original419's if-condition and Cold-loss expression are admitted.
// Null method result is projected to false ONLY in that original if context;
// Null Character yields Null+Null,then gd_le_slow(Null,Int)=false with no FP.
bool rule_ice_will_be_lethal(DamageId result,EntityId character) {
    if(result==no_damage||character==no_entity)return false;
    const I64 damage=rule_damage_result_damage(result);
    const F64 health=rule_character_current_health(character);
    const I64 block=rule_character_stack(character,100);
    const F64 total=numeric::add(health,block);
    // gd_ge(damage,total) is gd_le(total,damage),including Int->F64 and NaN.
    return numeric::ge(damage,total);
}

EventId rule_ice_lose_cold(EntityId target,I64 amount,EntityId item,EventId parent) {
    if(target==no_entity)return no_event;
    const auto result=stacks.lose(*this,static_cast<std::uint8_t>(target),110,
        amount,item,parent,false);
    if(!result)stop(Domain::buff,unsigned(result.status),item);
    return result.event;
}
