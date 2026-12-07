// Include inside Runtime after rule_affected_items and typed Array wrappers.
// External zero-arg getter preserves ACTUAL receiver-kind dispatch. Both Source
// declarations default to Primary Int0;the fragment binds their complete ASTs.
arrays::ItemArray rule_item_affected_items_default(EntityId receiver) {
    if(receiver==no_entity)return {}; // Null.getAffectedItems() is Null,not []
    return rule_affected_items(receiver,I64{0});
}
bool rule_item_array_membership(arrays::ItemArray array,EntityId needle) {
    // gd_in(Item/Null,Null) is Boolfalse. This narrow operator projection does
    // not make NullArray.has/size/empty into successful generic calls.
    if(array.is_null())return false;
    return rule_array_value(arrays::contains(array,needle));
}
