// Private foreach-only projection. Canonical InventoryRef is {-1,0,1}.
// Source Null.getItems() -> Null -> zero iterations, not an empty Array API.
RuleItemView rule_inventory_iteration_items(InventoryRef inventory) {
    if(inventory.side<0)return {};
    const auto& items=s.sides[std::size_t(inventory.side)].inventory;
    return RuleItemView(std::span<const EntityId>(items.values,items.count));
}
