// Include INSIDE Runtime after descriptor/services helpers. Source scalar
// fields are owned by the existing common lifecycle;no extra state or pool.

template<class N> void rule_more_reduce_bonus_damage(EntityId self,N amount,
        bool show_label=true,bool removable=true) {
    static_assert(numeric::is_scalar<N>);
    if(self==no_entity)return;
    auto& item=s.item(self);
    item.bonus_min_damage=numeric::as_float(numeric::sub(item.bonus_min_damage,amount));
    item.bonus_max_damage=numeric::as_float(numeric::sub(item.bonus_max_damage,amount));
    if(removable)item.removable_damage=numeric::as_float(numeric::sub(item.removable_damage,amount));
    // There is deliberately NO amount!=0 guard. Both snapshots and the
    // optional label occur even for zero;showLabel is independent of removable.
    rule_log_snapshot_tooltip(CombatLogRef{},self,I64{0},true);
    rule_log_snapshot_tooltip(CombatLogRef{},self,I64{1},true);
    if(show_label) {
        (void)numeric::neg(amount); // original spawnLabel unannotated argument
        if(retain_visual_rng)checked_visual(visuals.item_label(s,self));
        // Installed NativeHooks.spawnLabelOnItem is empty.
    }
}

template<bool Minimum,class N> void rule_more_reduce_damage_bound(EntityId self,N amount) {
    static_assert(numeric::is_scalar<N>);
    if(self==no_entity)return;
    auto& value=Minimum?s.item(self).bonus_min_damage:s.item(self).bonus_max_damage;
    value=numeric::as_float(numeric::sub(value,amount));
    rule_log_snapshot_tooltip(CombatLogRef{},self,Minimum?I64{0}:I64{1},true);
}

template<class N> void rule_more_add_crit_severity(EntityId self,N amount) {
    static_assert(numeric::is_scalar<N>);
    if(self==no_entity)return;
    auto& value=s.item(self).crit_severity;
    value=numeric::as_float(numeric::add(value,amount));
}

template<bool Add,class N> void rule_more_change_crit_chance(EntityId self,N amount) {
    static_assert(numeric::is_scalar<N>);
    if(self==no_entity)return;
    auto& value=s.item(self).crit_chance_percent;
    if constexpr(Add)value=numeric::as_float(numeric::add(value,amount));
    else value=numeric::as_float(numeric::sub(value,amount));
    rule_log_snapshot_tooltip(CombatLogRef{},self,I64{6},true);
    // No clamping here:only getCritChancePercent clamps its returned value.
}

template<class N> void rule_more_add_crit_tokens(EntityId self,N amount) {
    static_assert(numeric::is_scalar<N>);
    if(self==no_entity)return;
    auto& value=s.item(self).crit_tokens;
    value=numeric::as_int(numeric::add(value,amount));
}
void rule_more_use_crit_token(EntityId self) {
    if(self!=no_entity)s.item(self).crit_tokens=numeric::sub(s.item(self).crit_tokens,I64{1});
}

bool rule_more_require_scalar_item(EntityId self) {
    if(self!=no_entity)return true;
    stop(Domain::unsupported,817);return false; // Null is not accepted Int0.
}
I64 rule_more_crit_tokens(EntityId self) {
    return rule_more_require_scalar_item(self)?s.item(self).crit_tokens:I64{0};
}
F64 rule_more_crit_severity(EntityId self) {
    return rule_more_require_scalar_item(self)?s.item(self).crit_severity:F64{0.0};
}
F64 rule_more_crit_chance(EntityId self) {
    if(!rule_more_require_scalar_item(self))return F64{0.0};
    return numeric::clamp(s.item(self).crit_chance_percent,I64{0},I64{100});
}
template<bool Minimum> I64 rule_more_base_damage(EntityId self) {
    const auto descriptor=rule_item_descriptor(self);
    if constexpr(Minimum)
        return rule_descriptor_scalar<&catalog::ItemMetadata::min_damage>(descriptor,I64{0});
    else return rule_descriptor_scalar<&catalog::ItemMetadata::max_damage>(descriptor,I64{0});
}

template<class N> void rule_more_change_stamina_factor(EntityId self,N amount) {
    // The common body is already source-bound in combat_scalar_atoms.inc.
    // This external-item alias adds only source Null's void-call semantics.
    if(self!=no_entity)rule_change_stamina_factor(self,amount);
}
F64 rule_more_base_chance(EntityId self) {
    // Base descriptor chance,not live applyBonusChance/getChance/ready cache.
    return rule_descriptor_scalar<&catalog::ItemMetadata::chance>(rule_item_descriptor(self),F64{0.0});
}
