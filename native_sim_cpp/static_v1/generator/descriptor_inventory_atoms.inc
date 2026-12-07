// Optional members inside Runtime. Root supplies empty ItemBookRef in
// services_ref.hpp;include after inventory_atoms.inc/context_atoms.inc.
// This singleton exists only in the authenticated after_setup Context domain.
const ItemBookRef rule_context_item_book(ContextRef) const noexcept {return {};}

template<class Visit>
bool rule_descriptor_inventory_each(bool opponent,Visit&& visit) {
    // Keep live Source Context availability,not the existence of a C++ slot.
    // player is installed before any admitted Item.setup;opponent may still
    // be Null while the player's ready/placement runs in reseed-after-player.
    const EntityId character=opponent?rule_context_opponent(ContextRef{}):
                                      rule_context_player(ContextRef{});
    if(character==no_entity)return true;
    const auto items=rule_inventory_items_and_gems(InventoryRef{opponent?I64{1}:I64{0}});
    // The view snapshots ALL tops first,then attached nonnull gem slots for
    // each top. Never query the complete Packed input or interleave top/gems.
    for(std::size_t n=0;n<items.size();++n)if(!visit(items[n]))return false;
    return true;
}
bool rule_descriptor_inventory_matches(EntityId id,DescriptorRef descriptor,
                                       bool opponent,bool placed_only) const {
    if(id==no_entity||!rule_descriptor_equal(rule_item_descriptor(id),descriptor))return false;
    if(opponent)return true; // Source opponent index has no owner/placed filter.
    const auto& item=s.item(id);
    if(item.owner_type==7)return true; // Socket:placement is not required.
    return item.owner_type==1&&(!placed_only||item.placed);
}
arrays::ItemArray rule_descriptor_inventory_get(DescriptorRef descriptor,bool opponent) {
    // _filter allocates `out=[]` BEFORE obtaining its side sequence. An empty
    // or not-yet-installed side must still return a FRESH nonnull Array header.
    const auto result=generated_item_arrays.make_empty();
    if(!result){rule_array_status(result.status);return {};}
    rule_descriptor_inventory_each(opponent,[&](EntityId id) {
        if(!rule_descriptor_inventory_matches(id,descriptor,opponent,false))return true;
        const auto status=arrays::append(result.value,id);
        if(status==arrays::Status::ok)return true;
        rule_array_status(status);return false;
    });
    return result.value;
}
I64 rule_descriptor_inventory_count(DescriptorRef descriptor,bool opponent,bool placed_only=false) {
    I64 count=0;
    rule_descriptor_inventory_each(opponent,[&](EntityId id) {
        if(rule_descriptor_inventory_matches(id,descriptor,opponent,placed_only))++count;
        return true;
    });
    // This result exposes no Array alias. Its Source _filter/size temporary
    // can be removed because matching has no callbacks,FP,RNG or mutations.
    return count;
}

arrays::ItemArray rule_item_all_descriptor_items(EntityId self,DescriptorRef descriptor) {
    return rule_descriptor_inventory_get(descriptor,rule_is_owned_by_opponent(self));
}
I64 rule_item_count_all_descriptor_items(EntityId self,DescriptorRef descriptor) {
    return rule_descriptor_inventory_count(descriptor,rule_is_owned_by_opponent(self));
}
I64 rule_item_count_placed_descriptor_items(EntityId self,DescriptorRef descriptor) {
    // CoreItem.countAllPlacedOfType treats the opponent exactly as the normal
    // opponent count. Only the player index applies the placed/Socket rule.
    return rule_descriptor_inventory_count(descriptor,rule_is_owned_by_opponent(self),true);
}
arrays::ItemArray rule_book_descriptor_items(ItemBookRef,DescriptorRef descriptor,bool opponent) {
    return rule_descriptor_inventory_get(descriptor,opponent);
}
I64 rule_book_descriptor_count(ItemBookRef,DescriptorRef descriptor,bool opponent) {
    return rule_descriptor_inventory_count(descriptor,opponent);
}
I64 rule_book_placed_descriptor_count(ItemBookRef,DescriptorRef descriptor) {
    // The direct Book API ALWAYS queries the player index,even for an
    // opponent MushroomFarm caller. It is not the Item-side-selecting wrapper.
    return rule_descriptor_inventory_count(descriptor,false,true);
}
