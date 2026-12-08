// Source-bound stamina drain and chance2 atoms. Include INSIDE Runtime after
// host_methods.inc/descriptor_atoms.inc. No new state,allocation or RNG layer.
// The actual frozen Character method is drainStamina,not loseStamina.

template<class N>
EventId rule_character_drain_stamina(EntityId target,N amount,EntityId item,EventId parent=no_event) {
    static_assert(numeric::is_scalar<N>);
    // call_method(Null,...) returns Null before entering the callee. An EventId
    // uses its ordinary no_event identity;no numeric fallback is introduced.
    if(target==no_entity)return no_event;
    auto& character=s.characters[target];
    // curStamina is source Float. Keep amount's Int/Float/Bool tag until min;
    // its result is therefore Float even when an Int argument wins the tie.
    const F64 drained=numeric::min(character.cur_stamina,amount);
    character.cur_stamina=numeric::sub(character.cur_stamina,drained);
    des_dirty_side(static_cast<std::uint8_t>(target));
    const auto origin=item==no_entity?events::Origin::none():events::Origin::item(item);
    const auto result=create_event(14,origin,parent,static_cast<int>(target));
    if(auto* row=event.events.get(result)) {
        row->params=events::stamina_float;
        // Keep the source event-parameter FP expression as runtime work even
        // when an inlined caller exposes a constant parameter to the compiler.
        const volatile F64 event_amount=drained;
        row->real=numeric::div(numeric::floor(numeric::mul(event_amount,I64{10})),F64{10.0});
    }
    // Source logs BEFORE item.staminaChanged. This remains true for delayed
    // logging and fight-ended suppression. There is no zero/negative early out.
    log_event(result);
    if(item!=no_entity) {
        // staminaChanged(Float,Removed_Opponent=3,false) computes metric 8+3.
        // Its playerId expression still invokes the actual virtual getter even
        // though the public native snapshotItemMetric hook is empty.
        (void)rule_character(item);
        auto& metric=s.item(item).item_metrics[11];
        metric=numeric::add(metric,drained);
    }
    return result;
}

template<class N>
EventId rule_drain_stamina(EntityId self,N amount,EventId parent=no_event) {
    static_assert(numeric::is_scalar<N>);
    if(self==no_entity)return no_event;
    const auto target=rule_opponent(self); // source virtual dispatch,once
    return rule_character_drain_stamina(target,amount,self,parent);
}

F64 rule_get_base_chance2(EntityId self) {
    // Uses the existing descriptor setup/null/placeholder contract. A source
    // Null receiver/descriptor must fail the fixed-F64 domain,not return a
    // successful zero. Full descriptor chance2 keeps its original Float value.
    return this->template rule_descriptor_scalar<&catalog::ItemMetadata::chance2>(rule_item_descriptor(self),F64{0.0});
}
