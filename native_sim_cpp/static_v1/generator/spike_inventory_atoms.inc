// Inside Runtime,after inventory_atoms.inc and item_modifier_more_atoms.inc.
// Only authenticated ThornElemental/Solaris Source calls reach these helpers.
template<class N> void rule_thorn_spike_crit(EntityId target,N amount) {
    static_assert(numeric::is_scalar<N>);
    if(target==no_entity)return; // caller receiver/argument ANF already ran
    auto& chance=s.characters[target].spike_source.crit_chance;
    // Keep the argument tag until the annotated Float field assignment.
    chance=numeric::as_float(numeric::add(chance,amount));
}

void rule_solaris_inventory_amp(InventoryRef inventory,I64 buff_type,F64 chance) {
    if(inventory.side<0)return; // Source Null void call does not enter CoreGrid
    // getItemsAndGems owns one NEW snapshot:all tops,then each top's gems.
    // Keep that same snapshot/length throughout;read/write each live item slot.
    const auto items=rule_inventory_items_and_gems(inventory);
    const auto length=items.size();
    for(std::size_t index=0;index<length;++index)
        rule_item_single_amplification(items[index],buff_type,chance);
}
