// Optional source-bound fragment; include INSIDE kernel::Runtime after
// host_methods.inc. No copied leaf rules or dynamic-value fallback.
// See scalar_common_atoms_contract.json for receiver/argument domain and the
// deliberately unbound mixed-tag gainsStack dispatch and optional log forms.

F64 rule_scalar_relative_health(EntityId character) {
    // Calling a method on source Null yields Null, not Float zero. A fixed-F64
    // expression may only succeed for a real character; fail closed otherwise.
    if(character==no_entity) {stop(Domain::unsupported,961);return 0.0;}
    const auto& c=s.characters[character];
    return numeric::div(c.cur_health,numeric::add(c.max_health,c.temp_max_health));
}

F64 rule_scalar_item_relative_health(EntityId self) {
    if(self==no_entity) {stop(Domain::unsupported,962);return 0.0;}
    return rule_scalar_relative_health(rule_character(self));
}

template<class N>
void rule_scalar_change_damage_resistance(EntityId character,N amount) {
    static_assert(numeric::is_scalar<N>);
    // Null receiver skips the callee's annotated Float conversion entirely.
    if(character==no_entity)return;
    const F64 coerced=numeric::as_float(amount);
    auto& c=s.characters[character];
    c.damage_resistance=numeric::add(c.damage_resistance,coerced);
    // snapshotCharacterStat(DamageResistance=15) only forwards to the empty
    // frozen NativeHook (default withNextEvent=false is a Bool already).
    // This overload is ONLY the one-argument/default-item-Null source form.
}

template<class N>
void rule_scalar_reduce_speed(EntityId self,N amount) {
    static_assert(numeric::is_scalar<N>);
    if(self==no_entity)return;
    auto& item=s.item(self);
    item.speed_scale=numeric::sub(item.speed_scale,amount);
    des_dirty_entity(self);
    // The two default-player tooltip snapshots each resolve virtual character
    // AFTER mutation. Their remaining playerId/eventNum reads and empty hook
    // have no state, numeric operation, RNG or emitted event in this domain.
    (void)rule_character(self);
    (void)rule_character(self);
}

bool rule_scalar_base_can_block(EntityId self) {
    if(self==no_entity) {stop(Domain::unsupported,963);return false;}
    // No CoreItem-derived getBlock override exists in the frozen input. Block
    // is an Int32 registered descriptor value, exactly representable by F64.
    return numeric::gt(s.meta(self).block,I64{0});
}

bool rule_scalar_can_block(EntityId self) {
    if(self==no_entity) {stop(Domain::unsupported,964);return false;}
    // BurningCoal/LumpofCoal/Halberd/Stoned have real source overrides. This
    // must use their generated AST entry, never a base-only descriptor test.
    return generated::dispatch_canBlock<Runtime>[s.item(self).item_id](*this,self);
}

template<class N>
I64 rule_scalar_base_gains_stack(EntityId self,N mask) {
    static_assert(numeric::is_scalar<N>);
    if(self==no_entity) {stop(Domain::unsupported,965);return I64{0};}
    // Despite the GD bool annotation, frozen C++ returns raw gd_bitand Int.
    // CoreConst.Stack MASK is distinct from EventType's 100..110 buff keys.
    return static_cast<I64>(s.meta(self).gained_stacks)&numeric::as_int(mask);
}
bool rule_stack_truth(EntityId self,I64 mask) {
    if(self==no_entity)return false; // Native truth of a Null method result
    // Only certified Native truth consumers enter this separate table.
    // Ordinary self/qualified calls retain their original Int/Bool result.
    return generated::dispatch_gainsStack_truth<Runtime>[s.item(self).item_id](*this,self,mask);
}

template<class N>
void rule_scalar_give_buff_power(EntityId self,I64 type,N power) {
    static_assert(numeric::is_scalar<N>);
    if(self==no_entity)return;
    // Only the existing Int keys are proved. Other key tags/missing dictionary
    // slots have different source behavior and must not alias a known slot.
    if(type<100||type>110) {stop(Domain::unsupported,966,self);return;}
    auto& value=s.item(self).buff_power[static_cast<unsigned>(type-100)];
    value=numeric::add(value,power);
}
