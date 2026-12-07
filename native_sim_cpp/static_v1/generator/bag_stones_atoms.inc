// Include INSIDE Runtime. Requires the new optional generated entry described
// by bag_stones_atoms_contract.json. The Stone body/state write stays AST code.
void rule_external_set_bag_of_stones(EntityId receiver) {
    if(receiver==no_entity)return;
    // Fixed known method name,ACTUAL receiver kind,not the Bag caller kind.
    // Absent method is the frozen Source Null result discarded by this call.
    if(const auto method=generated::dispatch_setBagOfStones<Runtime>[s.item(receiver).item_id])
        method(*this,receiver);
}
