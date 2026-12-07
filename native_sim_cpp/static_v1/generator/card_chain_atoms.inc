// Inside Runtime. The three field tables MUST be emitted from the same
// canonical ScalarStorage binding used by ordinary Source reads/writes. No
// Card/Deck field mirror is permitted. Root supplies card_deferred_starts.
EntityId rule_card_deck(EntityId item) {
    if(item==no_entity)return no_entity;
    return generated::dispatch_cardFieldDeck<Runtime>[s.item(item).item_id](*this,item);
}
I64 rule_card_position(EntityId item) {
    // Exact producers are real Card actors. Null/missing Source property is
    // not an I64 zero. Such callers are not admitted to this private getter.
    return generated::dispatch_cardFieldPosition<Runtime>[s.item(item).item_id](*this,item);
}
arrays::ItemArray rule_deck_cards(EntityId deck) {
    if(deck==no_entity)return {}; // Source Null.cards is Null;foreach is empty.
    return generated::dispatch_deckFieldCards<Runtime>[s.item(deck).item_id](*this,deck);
}
void rule_card_notify(EntityId item,EntityId deck,I64 position,I64 length) {
    if(item==no_entity)return; // All three arguments already evaluated.
    generated::dispatch_cardNotifyChainPosition<Runtime>[s.item(item).item_id](*this,item,deck,position,length);
}
EntityId rule_card_next(EntityId item) {
    if(item==no_entity)return no_entity;
    return generated::dispatch_cardGetNext<Runtime>[s.item(item).item_id](*this,item);
}
void rule_card_start(EntityId item) {
    if(item==no_entity)return;
    generated::dispatch_cardStartActivation<Runtime>[s.item(item).item_id](*this,item);
}
void rule_card_defer_start(ContextRef,EntityId item) {
    if(!card_deferred_starts.enqueue(item))stop(Domain::capacity,1036,item);
}
void rule_card_flush_starts() {
    card_deferred_starts.flush([this](EntityId item){rule_card_start(item);});
}
EntityId rule_card_activated_origin(EventId event_id) const {
    // Only Heart218's callback registered on actual Card.activated emitters.
    // Preserve Item/Gem entity identity,not host identity or Character0/1.
    return rule_event_origin(event_id).entity;
}
