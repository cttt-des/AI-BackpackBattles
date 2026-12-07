// Include INSIDE Runtime after services_atoms.inc/numeric/visual services.
// Only the exact Source callers certified by combat_tail_policy may reach this.
void rule_combat_tail_ranged_factor(EntityId target,I64 /*source_type*/,F64 amount) {
    if(target==no_entity)return; // Source Null void call,after caller ANF.
    auto& value=s.characters[target].typed_damage_factors[1];
    value=numeric::as_float(numeric::add(value,amount));
    // Same sealed readonly snapshot closure as changeEffectDamageFactor:
    // source.hasType/character lookups and installed empty NativeHooks have
    // no FP/RNG/signals/writes. The complete dependencies are bound by policy.
    // The source_type argument is still evaluated;the actual AST fixes Int1.
}

void rule_combat_tail_purge_damage(EntityId receiver,F64 amount) {
    if(receiver==no_entity)return;
    auto& item=s.item(receiver);
    const F64 purgable=numeric::min(amount,item.removable_damage);
    if(numeric::gt(purgable,I64{0})) {
        // Original Source order,not reduceBonusDamage's different write order.
        item.removable_damage=numeric::as_float(numeric::sub(item.removable_damage,purgable));
        item.bonus_min_damage=numeric::as_float(numeric::sub(item.bonus_min_damage,purgable));
        item.bonus_max_damage=numeric::as_float(numeric::sub(item.bonus_max_damage,purgable));
        rule_log_snapshot_tooltip(CombatLogRef{},receiver,I64{0},true);
        rule_log_snapshot_tooltip(CombatLogRef{},receiver,I64{1},true);
        (void)numeric::neg(purgable); // Original unannotated spawnLabel argument.
        if(retain_visual_rng) {
            visual::Point label_point{};
            const auto status=visuals.next_item_label_position(s,receiver,label_point);
            // Frozen Source calls the out-of-line CoreRng Float-return path
            // even though getNextFreeLabelPosition discards the result. Keep
            // that FP work when this atom/visual code is fully inlined:plain
            // Point ignored permits the optimizer to keep only PCG advances.
            volatile F64 label_x=label_point.x,label_y=label_point.y;
            (void)label_x;(void)label_y;
            checked_visual(status);
        }
        // Installed NativeHooks.spawnLabelOnItem is empty,after visual work.
    }
}
