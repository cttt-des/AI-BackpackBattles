// Include INSIDE Runtime. Source:CoreCharacter.takeFatigueDamage,sh02:3302.
// The optional item is read by the source callee but never used. Caller ANF
// still evaluates a supplied expression;it must not become origin or parent.
void rule_character_take_fatigue(EntityId target,EntityId /*ignored_item*/=no_entity) {
    if(target==no_entity)return; // Source Null method receiver has no body.
    // Always take the CURRENT shared source,including damage0 before ordinary
    // fatigue starts. take_damage owns the result copy,bonusFatigueDamage,
    // block,visual/Core RNG,event/log/callback/death sequence. Do not precheck
    // is_dead or mutate/reset the shared source around this call.
    (void)damage::take_damage(*this,static_cast<std::uint8_t>(target),fatigue_source,no_event);
}
