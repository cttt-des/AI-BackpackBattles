// Include INSIDE Runtime after services_atoms.inc. Only the explicit
// (Float amount1, Int amount2) form is bound; omitted/Null is a different path.
void rule_item_additive_chance_float_int(EntityId receiver,F64 amount1,I64 amount2) {
    if(receiver==no_entity)return; // caller operands were already evaluated
    auto& first=s.item(receiver).bonus_chance_additive1;
    first=numeric::as_float(numeric::add(first,amount1));
    auto& second=s.item(receiver).bonus_chance_additive2;
    second=numeric::as_float(numeric::add(second,amount2));
    // Even Int0 is added: skipping that store can change negative zero/FP.
    // Both writes precede snapshots; each snapshot resolves character anew.
    rule_log_snapshot_tooltip(CombatLogRef{},receiver,I64{7},true);
    if(!numeric::eq(amount2,I64{0}))
        rule_log_snapshot_tooltip(CombatLogRef{},receiver,I64{8},true);
}
