// Inside Runtime after card_chain_atoms/services and the real Source tables.
// All prefix/selection/reveal business remains ordinary generated Source.
card_counts::Counts rule_card_counts_empty() const {return {};}
card_counts::Counts rule_card_counts_append(card_counts::Counts counts,DescriptorRef key) {
    if(!card_counts::add(counts,key))stop(Domain::unsupported,1040);
    return counts;
}
card_counts::Counts rule_card_counts_add(CoreUtilRef,card_counts::Counts counts,DescriptorRef key) {
    return rule_card_counts_append(counts,key);
}
I64 rule_card_counts_present(card_counts::Counts counts,DescriptorRef key) {
    const auto value=card_counts::find(counts,key);
    if(!value.present)stop(Domain::unsupported,1041);
    return value.value; // Null/missing never succeeds as an Int0 result.
}
I64 rule_card_counts_duplicates(CoreUtilRef,card_counts::Counts counts) const {
    return card_counts::duplicates(counts);
}
I64Choice rule_card_prefix_duplicates(EntityId deck,I64 until) {
    if(deck==no_entity)return I64Choice::none(); // Source Null call result stays Null.
    return I64Choice::some(generated::dispatch_cardCountDuplicates<Runtime>[s.item(deck).item_id](*this,deck,until));
}
void rule_card_reveal(EntityId card) {
    if(card==no_entity)return;
    generated::dispatch_cardRevealEffect<Runtime>[s.item(card).item_id](*this,card);
}
