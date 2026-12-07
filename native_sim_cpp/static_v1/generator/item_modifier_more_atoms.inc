// Include INSIDE Runtime. This package adds only the two Source scalar
// methods;leaf Bag/item rules remain generated from their original AST.
void rule_item_single_amplification(EntityId receiver,I64 buff_type,F64 chance) {
    // Ordinary call ANF already evaluated the receiver/arguments. Null void
    // calls never enter the Source body or its dictionary addition.
    if(receiver==no_entity)return;
    if(buff_type<I64{100}||buff_type>I64{110}) {
        // Setup creates only 100..110. Source missing[key]+Float is Null and
        // stores Null at this foreign key. In the certified no-enumeration,
        // no-reflective-write domain it cannot affect a real buff slot or FP.
        return;
    }
    auto& slot=s.item(receiver).buff_amplification[std::size_t(buff_type-I64{100})];
    slot=numeric::add(slot,chance);
}

void rule_item_change_heal_amp(EntityId receiver,F64 amount) {
    if(receiver==no_entity)return;
    // Source changeHealAmp itself is unannotated. This overload opens only
    // actual Float producers;each modifyParam callee's Float coercion is an
    // identity. Keep both live modifier updates and their exact source order.
    // Existing sparse storage retains even absent-group rounded additions.
    modify_param<catalog::ParamGroup::heal>(receiver,amount);
    modify_param<catalog::ParamGroup::lifesteal>(receiver,amount);
}
