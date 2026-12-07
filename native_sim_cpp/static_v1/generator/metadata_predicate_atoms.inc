// Fixed public-CABI readonly descriptor metadata. No Source Item override.
bool rule_base_is_treasure(EntityId self) {
    return rule_descriptor_scalar<&catalog::ItemMetadata::random_unique_pool>(rule_item_descriptor(self),false);
}
bool rule_item_is_treasure(EntityId item) {
    // Source Null.isTreasure returns Null,not a successful fixed Bool false.
    if(!rule_trait_require_item(item))return false;
    return rule_base_is_treasure(item);
}
