// Include inside Runtime before combat_scalar_atoms.inc. One shared actual
// CoreCharacter.stun body;old Item and new direct Character wrappers delegate.
template<class N> void rule_stun_character_item(EntityId target,N duration,EntityId item,EventId parent=no_event) {
    static_assert(std::is_same_v<N,I64>||std::is_same_v<N,F64>,"Bool/Null duration tags are not opened");
    if(target==no_entity)return; // Null Character never enters the callee body
    auto& character=s.characters[target];
    const bool resisted=roll_percent(character.stun_resistance_rng,character.stun_resistance);
    if(resisted) {
        damage::resisted_label_position(*this);
        log_event(create_event(10,events::Origin::item(item),parent,target));
        return;
    }
    character.stunned_duration=numeric::as_float(numeric::max(character.stunned_duration,duration));
    [&](auto& h_){if constexpr(requires{h_.des_dirty_side(std::uint8_t{});})h_.des_dirty_side(static_cast<std::uint8_t>(target));}(*this);
    const auto event_id=create_event(9,events::Origin::item(item),parent,target);
    if(auto* row=event.events.get(event_id)) {
        if constexpr(std::is_same_v<N,I64>) {row->params=events::duration_int;row->integer=duration;}
        else {row->params=events::duration_float;row->real=duration;}
    }
    emit(target,static_cast<std::uint16_t>(catalog::signals::SignalKey::character_stunned),event_id);
    // Original duration and tag survive synchronous listeners. No forced flush.
    if(numeric::gt(duration,I64{0}))damage::resisted_label_position(*this);
    // Source NativeHooks.playStunAnimation is empty;the common frame owns expiry.
}
void rule_character_stun_direct(EntityId target,F64 duration,EntityId item,EventId parent=no_event) {
    // The exact generator policy authenticates the explicit source Item self.
    rule_stun_character_item(target,duration,item,parent);
}
