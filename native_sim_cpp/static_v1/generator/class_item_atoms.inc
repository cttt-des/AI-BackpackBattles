// Optional readonly Source-bound CoreItem/CoreItemData isClassItem family.
// Include INSIDE Runtime after descriptor_atoms.inc and item_trait_atoms.inc.
// Only default/literal-Null classIndex is opened. Nonnull class ordinals are
// deliberately not silently shifted/coerced by this fragment.

bool rule_descriptor_is_class_item(DescriptorRef descriptor) {
    // new().fromDict(name/identifier) has classes:Int0,NOT Neutral127.
    // A Null descriptor is rejected by the existing fixed-scalar accessor;
    // its zero failure payload is never an accepted Bool result.
    const I64 classes=rule_descriptor_scalar<&catalog::ItemMetadata::classes>(descriptor,I64{0});
    return classes!=I64{127}&&classes!=I64{0};
}
bool rule_base_is_class_item(EntityId self) {
    // CoreItem's omitted and explicit literalNull classIndex take this SAME
    // direct descriptor call. No Character lookup,virtual character override,
    // class-bit operation,FP conversion,RNG,signal,or logging is performed.
    return rule_descriptor_is_class_item(rule_item_descriptor(self));
}
bool rule_item_is_class_item(EntityId item) {
    // Ordinary Null receiver returns Source Null,not Boolfalse. Reuse the
    // already authenticated fixed-Bool failure boundary;no valid-item scan.
    if(!rule_trait_require_item(item))return false;
    // The frozen663 source inventory has no CoreItem-derived override of
    // isClassItem. This fixed family is not an arbitrary virtual fallback.
    return rule_base_is_class_item(item);
}
