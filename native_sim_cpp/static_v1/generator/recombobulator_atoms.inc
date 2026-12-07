// Shared Source primitives only;the Recombobulator override remains AST.
bool rule_item_can_start_new_recipe(EntityId self) {
    // A method call on SourceNull returns Null,not an accepted Bool false.
    if(self==no_entity) {stop(Domain::unsupported,2600,self);return false;}
    return false;
}
EntityId rule_item_bonded_base_ref(EntityId) const noexcept { return no_entity; }

arrays::ItemArray rule_items_in_affected_cells_cached(EntityId self) {
    const auto& item=s.item(self);
    battle::ItemList candidates;candidates.count=0;
    // Before placement Source cached cell lookup is empty.
    if(item.placed&&!geometry::items_in_points(s,item.side,geometry::cached_points(s,self,0),candidates)) {
        stop(Domain::unsupported,2601,self);return {};
    }
    return rule_array_value(generated_item_arrays.make(
        std::span<const EntityId>{candidates.values,candidates.count}));
}
void rule_recomb_publish_primary(EntityId self,arrays::ItemArray values) {
    // This exact producer always returns a real fresh Array,including empty.
    if(values.is_null()) {stop(Domain::unsupported,2602,self);return;}
    const auto status=generated_affected_arrays.publish(self-2,0,{arrays::Status::ok,values});
    if(status!=arrays::Status::ok)rule_array_status(status);
}
