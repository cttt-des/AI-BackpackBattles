// Inside Runtime after descriptor helpers. The virtual table is generated
// from actual Core/Hogus Source via entry_points.canUseStamina,not a kind test.
bool rule_stamina_base_capable(EntityId self) {
    const auto descriptor=rule_item_descriptor(self);
    // Whole Source comparison:Null.staminaCost > Int0 is Boolfalse. No raw
    // nullable scalar is published. Actual table callers have nonnull self.
    if(descriptor.is_null())return false;
    const F64 cost=rule_descriptor_scalar<&catalog::ItemMetadata::stamina_cost>(descriptor,F64{0.0});
    return numeric::gt(cost,I64{0}); // descriptor raw value,not modified cost.
}

bool rule_spell_stamina_truth(EntityId receiver) {
    // Only Spell421.canAffect's exact Native-truth return consumer is opened:
    // Null.canUseStamina returns Null,then the ORIGINAL consumer uses false.
    if(receiver==no_entity)return false;
    return generated::dispatch_canUseStamina<Runtime>[s.item(receiver).item_id](*this,receiver);
}
