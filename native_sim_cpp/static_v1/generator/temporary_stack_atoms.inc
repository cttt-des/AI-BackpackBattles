// Include INSIDE Runtime after common Host. All resistance/reflection/limits/
// temporary lists/timeouts stay in the existing shared Buff implementation.

template<bool Temporary,class Key,class Amount,class Duration>
EventId rule_item_stack_gain(EntityId self,EntityId target,Key raw_type,
        Amount amount,Duration duration,EventId parent=no_event) {
    static_assert(numeric::is_scalar<Key>&&numeric::is_scalar<Amount>&&numeric::is_scalar<Duration>);
    I64 key;
    if constexpr(std::is_same_v<Key,F64>) {
        // Keep the explicit Float->Int annotation before even a non-positive
        // amount return;the conversion can carry source FP flags.
        volatile I64 converted=numeric::as_int(raw_type);key=converted;
    } else key=numeric::as_int(raw_type);
    if(!numeric::gt(amount,I64{0}))return no_event;
    if(key<I64{100}||key>I64{110}) {
        // The closed source buffPowers dictionary has only these Int keys.
        // Missing power:amount*Null -> Null,round(Null) -> Float+0. Do NOT
        // multiply amount by numeric0 (different FP work). Missing target
        // Buff then returns Null;its duration annotation is never executed.
        (void)numeric::round(F64{0.0});
        return no_event;
    }
    const auto type=static_cast<std::int32_t>(key);
    volatile F64 evaluated_round=numeric::round(numeric::mul(amount,s.item(self).buff_power[type-100]));
    const F64 rounded=evaluated_round;
    // Source still computed multiplication/round above on a Null receiver.
    if(target==no_entity)return no_event;
    const I64 count=numeric::as_int(rounded); // Character.gainStacks[Temporary]
    F64 actual_duration=-1.0;
    if constexpr(Temporary) {
        // The valid Buff callee enters its Float annotation even count<=0.
        volatile F64 converted=numeric::as_float(duration);actual_duration=converted;
    }
    const auto result=stacks.gain(*this,static_cast<std::uint8_t>(target),type,count,actual_duration,self,parent);
    if(!result)stop(Domain::buff,unsigned(result.status),self);
    return result.event;
}

template<class Key,class Amount>
EventId rule_give_stacks(EntityId self,EntityId target,Key type,Amount amount,EventId parent=no_event) {
    return rule_item_stack_gain<false>(self,target,type,amount,F64{-1.0},parent);
}
template<class Key,class Amount,class Duration>
EventId rule_give_stacks_temporary(EntityId self,EntityId target,Key type,
        Amount amount,Duration duration,EventId parent=no_event) {
    return rule_item_stack_gain<true>(self,target,type,amount,duration,parent);
}
template<class Amount>
EventId rule_self_inflict_poison(EntityId self,Amount amount,EventId parent=no_event) {
    const auto target=rule_character(self); // source virtual call before giveStacks guard
    return rule_give_stacks(self,target,I64{108},amount,parent);
}

void rule_give_max_stamina_temporary(EntityId self,F64 amount,EventId parent=no_event,bool filled=true) {
    // Only F64 amount is opened:the source event stores raw "stamina" tag;
    // current Event transport has no staminaInt/staminaBool parameter bit.
    const auto target=rule_character(self);
    if(target==no_entity)return;
    if(numeric::eq(amount,I64{0}))return;
    auto& character=s.characters[target];
    character.temp_max_stamina=numeric::as_float(numeric::add(character.temp_max_stamina,amount));
    if(filled&&numeric::gt(amount,I64{0}))
        character.cur_stamina=numeric::as_float(numeric::add(character.cur_stamina,amount));
    des_dirty_side(static_cast<std::uint8_t>(target));
    // No immediate clamp for negative/overflowing current stamina. The source
    // shared physics consumer handles later clamping at its original phase.
    const auto event_id=create_event(20,events::Origin::item(self),parent);
    if(auto* row=event.events.get(event_id)) {row->params=events::stamina_float;row->real=amount;}
    // Factory snapshots resolve virtual item.character twice BEFORE logEvent.
    (void)rule_character(self);
    (void)rule_character(self);
    log_event(event_id);
    if(filled) {
        // staminaChanged(amount:Float,Added_Player:Int0):fixed metric index8,
        // but its character() argument is still evaluated before addMetric.
        (void)rule_character(self);
        if constexpr(IsStrictA)s.item(self).item_metrics[8]=numeric::add(s.item(self).item_metrics[8],amount);
        // snapshotItemMetric is the installed empty NativeHook.
    }
    // Negative amount and filled=false still get the source label slot2draws.
    if(retain_visual_rng)checked_visual(visuals.item_label(s,self));
    // Native spawnLabelOnItem/onMaxStaminaChangedUI add no state/RNG.
}

void rule_give_max_stamina_temporary(EntityId self,I64 amount,EventId parent=no_event,bool filled=true) {
    const auto target=rule_character(self);
    if(target==no_entity)return;
    if(numeric::eq(amount,I64{0}))return;
    auto& character=s.characters[target];
    character.temp_max_stamina=numeric::as_float(numeric::add(character.temp_max_stamina,amount));
    if(filled&&numeric::gt(amount,I64{0}))
        character.cur_stamina=numeric::as_float(numeric::add(character.cur_stamina,amount));
    des_dirty_side(static_cast<std::uint8_t>(target));
    const auto event_id=create_event(20,events::Origin::item(self),parent);
    if(auto* row=event.events.get(event_id)) {row->params=events::stamina_int;row->integer=amount;}
    (void)rule_character(self);
    (void)rule_character(self);
    log_event(event_id);
    if(filled) {
        // Source annotated staminaChanged entry BEFORE its character() arg.
        volatile F64 metric_amount=numeric::as_float(amount);
        (void)rule_character(self);
        if constexpr(IsStrictA)s.item(self).item_metrics[8]=numeric::add(s.item(self).item_metrics[8],F64(metric_amount));
    }
    if(retain_visual_rng)checked_visual(visuals.item_label(s,self));
}

template<class Health,class Block>
void rule_health_to_block(EntityId self,Health raw_health,Block block,EventId parent=no_event) {
    static_assert(numeric::is_scalar<Health>&&numeric::is_scalar<Block>);
    volatile F64 converted_health=numeric::as_float(raw_health);
    const F64 health=converted_health; // annotated CoreItem health entry,even later Null/no-op
    const auto first=rule_character(self);
    F64 clamped;
    if(first==no_entity) {
        // getCurrentHealth on Null -> Null;Null-Int1 stays Null. gd_min with
        // the Float health takes its as_float(Null)=+0 branch,not early return.
        clamped=numeric::min(health,F64{0.0});
    } else clamped=numeric::min(health,numeric::sub(s.characters[first].cur_health,I64{1}));
    if(!numeric::gt(clamped,I64{0}))return;
    const auto second=rule_character(self);
    if(second!=no_entity)
        (void)damage::lose_health(*this,static_cast<std::uint8_t>(second),clamped,damage::Origin::entity(self),parent);
    // The LoseHealth factory explicitly Int-coerces its event amount;the
    // shared primitive already preserves that boundary and synchronous emit.
    const F64 reward=numeric::ceil(numeric::mul(numeric::div(clamped,health),block));
    (void)rule_give_block(self,reward,true,parent); // ORIGINAL parent,not the loss event
}
