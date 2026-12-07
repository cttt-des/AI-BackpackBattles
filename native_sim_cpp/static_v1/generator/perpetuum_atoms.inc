// Private whole Native-truth predicate for exact Perpetuum312.canAffect.
// No generic nullable isClassItem(index) overload is published.
bool rule_perpetuum_engineer_truth(EntityId receiver) {
    if(receiver==no_entity)return false;
    const auto first=rule_item_descriptor(receiver);
    if(first.is_null())return false; // Source Null method -> and truthfalse.
    const I64 classes=rule_descriptor_scalar<&catalog::ItemMetadata::classes>(first,I64{0});
    if(classes==I64{127}||classes==I64{0})return false;
    // Preserve the original second descriptor evaluation after the short circuit.
    const auto second=rule_item_descriptor(receiver);
    if(second.is_null())return false;
    const I64 available=rule_descriptor_scalar<&catalog::ItemMetadata::classes>(second,I64{0});
    return (available&I64{64})!=I64{0}; // Classes_Full.Engineer:Int6 -> 1<<6.
}
