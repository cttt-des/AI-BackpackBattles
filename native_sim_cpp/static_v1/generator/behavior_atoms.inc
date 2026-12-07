// Source-bound existence queries; immutable registry,real leaf dispatch.
bool rule_base_has_start_of_battle(EntityId self) const {
    // Core asks whether the behavior method exists. This stays true for a
    // MagicRing whose LIVE hasStartofBattle override currently returns false.
    return generated::dispatch_onCombatStart<Runtime>[s.item(self).item_id]!=nullptr;
}
bool rule_has_start_of_battle(EntityId self) {
    if(self==no_entity) {stop(Domain::unsupported,790);return false;}
    return generated::dispatch_hasStartofBattle<Runtime>[s.item(self).item_id](*this,self);
}
bool rule_reacts_to_charges(EntityId self) {
    if(self==no_entity) {stop(Domain::unsupported,791);return false;}
    const auto& item=s.item(self);
    return item.charge_received||item.charge_left;
}
