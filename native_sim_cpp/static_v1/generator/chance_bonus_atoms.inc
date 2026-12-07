// Include INSIDE Runtime after services_atoms.inc. Only actual Float amount
// producers are admitted;no new finite/positive guard or percentage rescaling.
void rule_item_add_bonus_chance(EntityId receiver,F64 amount) {
    if(receiver==no_entity)return; // caller operands were already evaluated
    auto& value=s.item(receiver).bonus_chance_mult;
    value=numeric::as_float(numeric::add(value,amount));
    // Keep separate Source calls and their default-player virtual character()
    // reads. Installed Native snapshot hooks are empty;do not replace this
    // with a direct empty helper or cache the first character resolution.
    rule_log_snapshot_tooltip(CombatLogRef{},receiver,I64{7},true);
    rule_log_snapshot_tooltip(CombatLogRef{},receiver,I64{8},true);
}
