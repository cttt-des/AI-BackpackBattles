// Inside Runtime after context_atoms.inc;aliases execute generated Source.
void rule_thunder_charge_received(EntityId target,EntityId source) {
    if(target==no_entity)return;
    auto& item=s.item(target);
    item.num_charges=numeric::add(item.num_charges,I64{1});
    if(item.charge_received)
        generated::dispatch_onChargeReceived_item<Runtime>[item.item_id](*this,target,source);
}
void rule_thunder_charge_left(EntityId target,EntityId source) {
    if(target==no_entity)return;
    auto& item=s.item(target);
    item.num_charges=numeric::sub(item.num_charges,I64{1});
    if(item.charge_left)
        generated::dispatch_onChargeLeft_item<Runtime>[item.item_id](*this,target,source);
}
bool rule_thunder_charge_effect(EntityId target) {
    // Exact source foreach producer guarantees nonnull. Keep the fixed-Bool
    // failure payload distinct from a successful generic Null=false getter.
    if(target==no_entity){stop(Domain::unsupported,982);return false;}
    return s.item(target).charge_received;
}
void rule_thunder_zap_rng(CoreRngRef rng,F64 low,F64 high) {
    // The frozen ordinary CoreRng producer returns a real Float result even
    // when this exact caller discards it. Retain only that existing result;
    // do not add operations,duplicate draws or modify the shared RNG helper.
    const volatile F64 draw=rule_core_rng_randf_range(rng,low,high);
    (void)draw;
}
