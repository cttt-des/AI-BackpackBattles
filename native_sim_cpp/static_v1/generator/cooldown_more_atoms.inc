// Include INSIDE Runtime after services_atoms.inc and the existing common
// cooldown helpers. This is only the seven Source methods,not another frame loop.
// Source getBaseCooldown is the LIVE instance base override,not descriptor.cd
// and not getCooldown's display override. Getter performs no FP/RNG operation.
F64 rule_cooldown_more_get_base(EntityId self) const noexcept {
    return s.item(self).base_cooldown_override;
}
F64 rule_external_cooldown_more_get_base(EntityId receiver) {
    // Source Null.getBaseCooldown returns Null;fixed F64 cannot accept zero.
    if(receiver==no_entity) {stop(Domain::unsupported,989);return F64{0.0};}
    return rule_cooldown_more_get_base(receiver);
}

void rule_cooldown_more_snapshot(EntityId self,I64 stat) {
    rule_log_snapshot_tooltip(CombatLogRef{},self,stat,true);
}

void rule_cooldown_more_update_base(EntityId self) {
    auto& item=s.item(self);
    // Float/Float division is unconditional,including Source 0/0. Materialize
    // before the adjustment RNG call;never invent a zero/finite ratio guard.
    const volatile F64 progress=numeric::div(item.trigger_time,item.iteration_cooldown);
    item.iteration_cooldown=rule_adjust_cooldown(self);
    item.trigger_time=numeric::mul(F64(progress),item.iteration_cooldown);
    des_dirty_entity(self);
    rule_cooldown_more_snapshot(self,I64{9});
    rule_cooldown_more_snapshot(self,I64{4});
}

template<class N> void rule_cooldown_more_set_base(EntityId self,N value) {
    static_assert(std::is_same_v<std::remove_cvref_t<N>,I64> ||
                  std::is_same_v<std::remove_cvref_t<N>,F64>);
    // newBaseCd is unannotated,but its destination VarDecl is Float.
    s.item(self).base_cooldown_override=numeric::as_float(value);
    rule_cooldown_more_update_base(self);
}

void rule_cooldown_more_reset_base(EntityId self) {
    rule_cooldown_more_set_base(self,F64{s.meta(self).cooldown});
}

void rule_cooldown_more_activate(EntityId self) {
    // Retain existing native active-membership/blocked-epoch semantics.
    activate_cooldown(self);
}

F64 rule_cooldown_more_advance_speed(EntityId self) const {
    const auto& item=s.item(self);
    const F64 display=item.stat_display_overrides[3];
    if((item.stat_display_override_mask&8)&&numeric::truth(display))return display;
    // Source hasCharacter=placed&&character_!=Null. Every actual CABI object
    // receives character_ during setup;attached gems are not placed.
    if(!item.placed)return F64{1.0};
    return get_speed(self);
}

template<bool Percent,class N> void rule_cooldown_more_advance(EntityId self,N amount) {
    static_assert(std::is_same_v<std::remove_cvref_t<N>,I64> ||
                  std::is_same_v<std::remove_cvref_t<N>,F64>);
    auto& item=s.item(self);
    if(!item.cooldown_active)return;
    if constexpr(Percent) {
        const volatile F64 relative=numeric::div(amount,F64{100.0});
        const volatile F64 reduction=numeric::mul(F64(relative),item.iteration_cooldown);
        item.trigger_time=numeric::sub(item.trigger_time,F64(reduction));
    } else {
        const F64 speed=rule_cooldown_more_advance_speed(self);
        const volatile F64 reduction=numeric::mul(amount,speed);
        item.trigger_time=numeric::sub(item.trigger_time,F64(reduction));
    }
    des_dirty_entity(self);
    while(numeric::le(item.trigger_time,I64{0})) {
        trigger(self); // actual leaf entry,including Card/Hogus/Laboratory/Sloth
        if(!good())return; // sticky failure only;never a new business loop cap
        if(!item.cooldown_active)return; // source re-read after each callback
    }
    if(retain_visual_rng)checked_visual(visuals.item_label(s,self));
    rule_cooldown_more_snapshot(self,I64{9});
}

template<class N> void rule_external_cooldown_more_set_base(EntityId receiver,N value) {
    if(receiver==no_entity)return;
    rule_cooldown_more_set_base(receiver,value);
}
void rule_external_cooldown_more_update_base(EntityId receiver) {
    if(receiver!=no_entity)rule_cooldown_more_update_base(receiver);
}
void rule_external_cooldown_more_reset_base(EntityId receiver) {
    if(receiver!=no_entity)rule_cooldown_more_reset_base(receiver);
}
void rule_external_cooldown_more_activate(EntityId receiver) {
    if(receiver!=no_entity)rule_cooldown_more_activate(receiver);
}
template<bool Percent,class N> void rule_external_cooldown_more_advance(EntityId receiver,N amount) {
    if(receiver==no_entity)return;
    rule_cooldown_more_advance<Percent>(receiver,amount);
}
