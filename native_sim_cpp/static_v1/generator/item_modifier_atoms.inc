// Optional common Item modifiers/queries. Include INSIDE Runtime after
// descriptor_atoms.inc/services_atoms.inc. Leaf rules remain generated AST.

template<class N> void rule_modifier_add_damage_factor(EntityId self,N factor) {
    static_assert(numeric::is_scalar<N>);
    if(self==no_entity)return; // Source Null method call skips the whole body.
    auto& value=s.item(self).bonus_damage_factor;
    value=numeric::as_float(numeric::add(value,factor));
    // The installed snapshot hook is empty, but each factory evaluates the
    // actual virtual character() argument. Preserve both calls, in order.
    rule_log_snapshot_tooltip(CombatLogRef{},self,I64{0},true);
    rule_log_snapshot_tooltip(CombatLogRef{},self,I64{1},true);
}

template<class N> void rule_modifier_reduce_damage_factor(EntityId self,N factor) {
    static_assert(numeric::is_scalar<N>);
    if(self==no_entity)return;
    auto& value=s.item(self).bonus_damage_factor;
    value=numeric::as_float(numeric::sub(value,factor));
    rule_log_snapshot_tooltip(CombatLogRef{},self,I64{0},true);
    rule_log_snapshot_tooltip(CombatLogRef{},self,I64{1},true);
}

template<class N> void rule_modifier_add_accuracy(EntityId self,N amount) {
    static_assert(numeric::is_scalar<N>);
    if(self==no_entity)return;
    auto& value=s.item(self).bonus_accuracy;
    value=numeric::as_float(numeric::add(value,amount));
    // Unlike damage-factor changes, source addAccuracy has no snapshot call.
}

I64 rule_modifier_rarity(EntityId self) {
    return rule_descriptor_scalar<&catalog::ItemMetadata::rarity>(rule_item_descriptor(self),I64{0});
}
F64 rule_modifier_shop_chance(EntityId self) {
    return rule_descriptor_scalar<&catalog::ItemMetadata::shop_chance>(rule_item_descriptor(self),F64{0.0});
}
I64 rule_modifier_price(EntityId self) {
    return rule_descriptor_scalar<&catalog::ItemMetadata::price>(rule_item_descriptor(self),I64{0});
}

bool rule_modifier_can_heal_or_lifesteal(EntityId self) {
    const auto descriptor=rule_item_descriptor(self);
    if(descriptor.is_null()) {stop(Domain::unsupported,815,self);return false;}
    if(!descriptor.full)return false; // Real Book placeholder has no params.
    const auto kind=static_cast<catalog::ItemKind>(descriptor.key);
    // hasParam tests the per-descriptor BASE/group map, not raw named keys
    // nor the numeric values (a present heal=0 still passes).
    return catalog::has_param_group(kind,catalog::ParamGroup::heal)||
           catalog::has_param_group(kind,catalog::ParamGroup::lifesteal);
}

template<class N> I64 rule_modifier_has_tag(EntityId self,N mask) {
    static_assert(numeric::is_scalar<N>);
    const auto descriptor=rule_item_descriptor(self);
    const auto tags=rule_descriptor_scalar<&catalog::ItemMetadata::tags>(descriptor,I64{0});
    // Source gd_bitand returns raw Int, despite both GD bool annotations.
    // It reads descriptor tags, never the mutable ItemState.tags field.
    return tags&numeric::as_int(mask);
}

I64 rule_modifier_base_type_multiplicity(EntityId self,I64 type) {
    // The base source asks the ACTUAL virtual hasType; it does not count
    // descriptor entries and cannot bypass MagicRing's live override.
    return rule_has_type(self,type)?I64{1}:I64{0};
}
I64 rule_modifier_type_multiplicity(EntityId self,I64 type) {
    if(self==no_entity) {stop(Domain::unsupported,816);return I64{0};}
    // MoltenGreatsword/MoltenSpear2/Phoenix2 keep their leaf AST fire counter.
    return generated::dispatch_getTypeMultiplicity<Runtime>[s.item(self).item_id](*this,self,type);
}

// getAffectedGoldValue is deliberately NOT implemented here. The source uses
// getAffectedItems_nocache, whose dynamic points/noRotate/inventory fallback
// cannot be replaced by currentAffectedItems or the cached helper above.
