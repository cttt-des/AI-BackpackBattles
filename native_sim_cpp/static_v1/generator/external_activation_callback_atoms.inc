// Include INSIDE Runtime. Requires the optional generated Event->void entry
// in external_activation_callback_atoms_contract.json. This is a fixed Source
// method call,not an activation/signal helper or a caller-self dispatch.
void rule_external_on_item_activated(EntityId receiver,EventId event) {
    // Source void call on Null:no body. Original arguments have already been
    // evaluated by the ordinary generated caller before this bridge is entered.
    if(receiver==no_entity)return;
    // Lookup is by ACTUAL receiver kind. The inherited callback's AST retains
    // its own virtual doCooldownEffect/activate/parent/RNG/FP evaluation order.
    // A missing known method returns Source Null,discarded by this void call.
    if(const auto method=generated::dispatch_onItemActivated_external<Runtime>[s.item(receiver).item_id])
        method(*this,receiver,event);
}
