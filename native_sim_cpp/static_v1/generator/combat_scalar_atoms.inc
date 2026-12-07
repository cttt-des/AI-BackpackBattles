// Include INSIDE Runtime after services_atoms.inc. This is common source code,
// never a concrete leaf. Authority/domains:combat_scalar_atoms_contract.json.

template<class N> void rule_change_varying_damage(EntityId self,N amount) {
    static_assert(numeric::is_scalar<N>);
    if(numeric::eq(amount,I64{0}))return;
    auto& item=s.item(self);
    item.bonus_min_damage=numeric::as_float(numeric::add(item.bonus_min_damage,amount));
    item.bonus_max_damage=numeric::as_float(numeric::add(item.bonus_max_damage,amount));
    // addBonusDamage(amount,false):snapshots still evaluate character(),but
    // removableDam/label are untouched. The installed NativeHook is empty.
    rule_log_snapshot_tooltip(CombatLogRef{},self,I64{0},true);
    rule_log_snapshot_tooltip(CombatLogRef{},self,I64{1},true);
}

template<class N> void rule_give_reflect_stacks(EntityId self,N amount) {
    static_assert(numeric::is_scalar<N>);
    const auto target=rule_character(self);
    if(target==no_entity)return; // void call on Null never coerces/adds amount
    auto& current=s.characters[target].debuff_reflect_stacks;
    // The parameter is UNANNOTATED. Int(current)+Float/Bool may become Float;
    // only the annotated FIELD assignment truncates. Never pre-truncate amount.
    current=numeric::as_int(numeric::add(current,amount));
    // snapshotCharacterStat(self,ReflectStacks) delegates to an empty native
    // hook and has only pure argument reads;no character virtual/RNG/FP work.
}

template<class N> void rule_change_stamina_factor(EntityId self,N amount) {
    static_assert(numeric::is_scalar<N>);
    auto& value=s.item(self).stamina_factor;
    value=numeric::as_float(numeric::add(value,numeric::div(amount,F64{100.0})));
    // Keep argument order and mixed-number branch;std::max(0.,value) changes
    // the source's selected signed-zero operand when they compare equal.
    value=numeric::as_float(numeric::max(I64{0},value));
    rule_log_snapshot_tooltip(CombatLogRef{},self,I64{2},true);
}

template<class N> F64 rule_get_base_cooldown_index(EntityId self,N raw_index) {
    static_assert(numeric::is_scalar<N>);
    const I64 index=numeric::as_int(raw_index); // source parameter annotation
    const auto& meta=s.meta(self); // authenticated after actual descriptor setup
    if(index==I64{0})return meta.cooldown;
    I64 slot=numeric::sub(index,I64{1});
    const I64 size=I64(meta.extra_cooldown_count);
    if(slot<I64{0})slot=numeric::add(slot,size); // native Array negative index
    if(slot<I64{0}||slot>=size) {
        // Source result is actual Null,not Float0. This fixed-F64 return domain
        // is deliberately unsupported;the failed-run value is not a result.
        stop(Domain::unsupported,780,self);return F64{0.0};
    }
    return catalog::extra_cooldown(meta,static_cast<std::size_t>(slot));
}

template<class N> void rule_combat_stun(EntityId self,N duration,EventId parent=no_event) {
    static_assert(std::is_same_v<N,I64>||std::is_same_v<N,F64>,"Bool/Null duration tags are not opened");
    const auto target=rule_opponent(self);
    rule_stun_character_item(target,duration,self,parent);
}

template<class N,class Factor>
DamageId rule_combat_steal_life(EntityId self,N amount,Factor raw_factor,EventId parent=no_event) {
    static_assert(numeric::is_scalar<N>&&numeric::is_scalar<Factor>);
    const F64 factor=numeric::as_float(raw_factor); // annotated before any body work
    auto source=damage::source(self,damage::Type::Effect,damage::Blockable|damage::TriggerItems|damage::CanCrit);
    // The context's shared Effect Source cannot escape/mutate flags/types in
    // this admitted API. takeDamage copies it immediately. A call-local value
    // preserves that fixed source plus reentrant calls without a new handle,
    // pool/allocation,RNG or per-fight mutable state/reset obligation.
    const auto character=rule_character(self);
    I64 integer_damage=0;
    if(character!=no_entity) {
        const F64 factor_sum=numeric::add(F64{1.0},s.characters[character].typed_damage_factors[2]);
        const F64 first=numeric::mul(amount,factor_sum);
        const F64 modified=numeric::mul(first,s.item(self).bonus_damage_factor);
        integer_damage=numeric::as_int(modified); // Source.setDamage annotation
    }
    // Null character makes getModifiedEffectDamage return Null;setDamage's
    // explicit Int annotation yields0 without doing the missing numeric ops.
    source.min_damage=source.max_damage=numeric::as_float(integer_damage);
    source.crit_chance=numeric::clamp(s.item(self).crit_chance_percent,I64{0},I64{100});
    const auto target=rule_opponent(self);
    if(target==no_entity) {
        // Null.takeDamage returns Null;Null.damage*factor stays Null. CoreItem
        // heal(Null) deliberately reads live getP_m("heal"),not explicit0.
        rule_heal_default(self,no_event);
        return no_damage;
    }
    const auto id=damage::take_damage(*this,static_cast<std::uint8_t>(target),source,parent);
    if(id==no_damage)return no_damage; // failed resource domain,never success
    const auto& result=damage_storage.results.get(id); // internal stable pool ID
    const F64 healing=numeric::mul(result.damage,factor);
    const EventId damage_event=result.event;
    rule_heal(self,healing,damage_event); // explicit amount truncates at Item.heal
    return id;
}
