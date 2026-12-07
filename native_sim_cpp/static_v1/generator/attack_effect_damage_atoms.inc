// Optional Runtime members. Source scalar field/ready flags remain owned by
// common lifecycle;derived hasAttackEffect bodies remain generated AST code.
void rule_bound_add_max_damage(EntityId self,I64 damage) {
    auto& value=s.item(self).bonus_max_damage;
    value=numeric::as_float(numeric::add(value,damage));
    // No amount!=0 shortcut,negation/reduce rewrite,label or removable update.
    rule_log_snapshot_tooltip(CombatLogRef{},self,I64{1},true);
}
bool rule_base_has_attack_effect(EntityId self) const {
    const auto& item=s.item(self);
    return item.pre_damage_early||item.pre_damage_late||item.dealt_damage;
}
bool rule_external_has_attack_effect(EntityId receiver) {
    // Null.hasAttackEffect() is Null,not a successful fixed Boolfalse. The
    // admitted EnchantedWeapons geometry candidate is nonnull and ready.
    if(receiver==no_entity) {stop(Domain::unsupported,1071);return false;}
    return generated::dispatch_hasAttackEffect<Runtime>[s.item(receiver).item_id](*this,receiver);
}
void rule_external_give_double_attack_effect_chance(EntityId receiver,F64 chance) {
    // Caller has already evaluated getChance(). Null suppresses the CALLEE
    // body,including division;it does not suppress argument evaluation.
    if(receiver==no_entity)return;
    const F64 delta=numeric::div(chance,F64{100.0});
    auto& value=s.item(receiver).double_attack_effect_chance;
    value=numeric::as_float(numeric::add(value,delta));
}
