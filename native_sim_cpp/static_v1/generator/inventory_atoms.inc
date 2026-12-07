// Read-only inventory access. Grid mutation and mutable arrays are not bound.
InventoryRef rule_item_inventory(EntityId self) const {
    const auto& item=s.item(self);
    // In the closed C ABI lifecycle the sole write installs the same side's
    // grid together with placed=true. Attached/excess Gems remain Null here.
    return {item.placed?I64(item.side):I64{-1}};
}
I64 rule_item_face_direction(EntityId self) const {return I64(s.item(self).face_direction);}
RuleItemView rule_inventory_items(InventoryRef inventory) {
    if(inventory.side<0) {stop(Domain::unsupported,750);return {};}
    const auto& items=s.sides[std::size_t(inventory.side)].inventory;
    return RuleItemView(std::span<const EntityId>(items.values,items.count));
}
RuleItemView rule_inventory_items_and_gems(InventoryRef inventory) {
    auto view=rule_inventory_items(inventory);
    RuleItemView result;result.owns=true;
    result.owned.assign(view.borrowed.begin(),view.borrowed.end());
    // CoreGrid starts with items.duplicate(),then appends each top's gems.
    for(std::size_t index=0;index<view.size();++index)
        rule_gems(view[index],[&](EntityId gem){result.owned.push_back(gem);});
    return result;
}
I64 rule_inventory_count_gems(InventoryRef inventory) {
    const auto view=rule_inventory_items(inventory);
    I64 count=0;
    for(std::size_t index=0;index<view.size();++index)
        rule_gems(view[index],[&](EntityId){++count;});
    return count;
}
