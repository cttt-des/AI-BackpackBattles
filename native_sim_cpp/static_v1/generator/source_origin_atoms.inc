// Existing owned/result-copy Source handles;the getter preserves Character0/1
// and Null identities. It must never read Event.origin instead of Source.origin.
OriginRef rule_source_origin_ref(DamageId source) {
    if(source==no_damage)return OriginRef::none();
    return static_v1::origin_normalize(OriginRef::item(
        rule_source_handle_state_assume_valid_nonnull(source).origin));
}
bool rule_source_origin_in_items(arrays::ItemArray values,OriginRef origin) {
    if(values.is_null())return false;
    for(std::uint32_t index=0;index<values.node->length;++index)
        if(static_v1::origin_equal_entity(origin,values.node->slots[index]))return true;
    return false;
}
void rule_source_origin_remove_block_item_signal(OriginRef origin,I64 amount) {
    // The exact Piercing callback is delivered on the source Item's own
    // pre_deal_damage_late signal. Source policy proves this is an Item;
    // do not add a general Origin method dispatch or a redundant hot class test.
    rule_external_remove_block_more(origin.entity,amount,no_event);
}
