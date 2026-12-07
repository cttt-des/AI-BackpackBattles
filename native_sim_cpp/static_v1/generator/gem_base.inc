// Source-bound common Gem adapters. Include INSIDE kernel::Runtime after the
// main host_methods.inc; see gem_base_contract.json for source hashes/merge
// obligations. No leaf prepare/start/end rule is handwritten here.

EntityId rule_gem_core_get_item(EntityId self) const { return self; }
bool rule_gem_core_is_placed(EntityId self) const { return s.item(self).placed; }
bool rule_gem_core_is_gem(EntityId) const { return false; }

EntityId rule_gem_item_get_item(EntityId object) {
    if(object==no_entity)return no_entity; // call(Null,"getItem") -> Null
    const auto fn=generated::dispatch_getItem<Runtime>[s.item(object).item_id];
    return fn(*this,object); // actual receiver leaf,including another Gem
}
EntityId rule_gem_get_item(EntityId self) {
    const auto socket=s.item(self).host;
    return socket==no_entity?no_entity:rule_gem_item_get_item(socket);
}
EntityId rule_gem_item_character(EntityId object) {
    if(object==no_entity)return no_entity; // nullable identity remains exact
    return rule_character(object);
}
bool rule_gem_item_is_owned_by_opponent(EntityId object) {
    // Source call(Null) returns Null,not Bool. Until nullable-Bool lowering is
    // authenticated,this fixed-result domain rejects that shape explicitly.
    if(object==no_entity) {stop(Domain::unsupported,723,object);return false;}
    return rule_is_owned_by_opponent(object);
}
bool rule_gem_item_is_placed(EntityId object) {
    if(object==no_entity) {stop(Domain::unsupported,724,object);return false;}
    const auto fn=generated::dispatch_isPlaced<Runtime>[s.item(object).item_id];
    return fn(*this,object);
}
I64 rule_gem_get_mode(EntityId self) {
    if(s.item(self).host!=no_entity) {
        // Gem.getItem is itself virtual;the socket/host may be a Gem. A null
        // result's isWeapon call is Null,whose TRUTH is false in this exact
        // source conditional. Do not reinterpret the socket as its getItem.
        const auto item=rule_gem_item_get_item(self);
        return item!=no_entity&&rule_is_weapon(item)?I64{0}:I64{1};
    }
    return s.item(self).placed?I64{2}:I64{3};
}

void rule_gem_base_ready(EntityId self) {
    rule_base_ready(self); // Item parent;common lifecycle already ran its RNG
    // Source sh10:1228 reads descriptor.gateItem BEFORE the Book lookup. The
    // lhs is a direct immutable Str/Null field (engine_wrapper:482),with no
    // getter/RNG/FP/callback;its unused payload load is eliminated by this
    // source-bound reduction. It is NEVER converted into a DescriptorRef.
    // Capture its receiver at the original point,then still evaluate the RHS.
    const auto descriptor=rule_item_descriptor(self);
    (void)descriptor;
    // Template IDs are source-bound to the active contract's known literal
    // table. Root must verify both before merging this fragment.
    const auto box=rule_book_descriptor<63,77>();
    (void)box;
    // Str/Null versus the nonnull Descriptor object is always false. Thus the
    // specificDragParticles.empty() branch is not executed. Scope excludes
    // writes to gateItem/descriptor registry and external hasDescriptor reads;
    // Book's existing stable lazy placeholder identity remains sufficient.
}

F64 rule_gem_item_get_power(EntityId object) {
    if(object==no_entity) {stop(Domain::unsupported,726,object);return 0.0;}
    const auto fn=generated::dispatch_getGemPower<Runtime>[s.item(object).item_id];
    if(!fn) {stop(Domain::unsupported,727,object);return 0.0;}
    return fn(*this,object); // source Gem.gemPower scalar state,not a live param
}
template<class N> void rule_gem_item_change_power(EntityId object,N amount) {
    if(object==no_entity)return; // source void call on Null
    const auto fn=generated::dispatch_changeGemPower<Runtime>[s.item(object).item_id];
    // A known class with no such method returns Null in source. This wrapper
    // is void,so known optional absence is a no-op,not a dynamic fallback.
    if(fn)fn(*this,object,numeric::as_float(amount));
}
template<class N> void rule_gem_item_add_speed(EntityId object,N amount) {
    if(object==no_entity)return;
    add_speed(object,numeric::as_float(amount));
}
template<class N> void rule_gem_character_change_stun_resistance(EntityId target,N amount) {
    if(target==no_entity)return; // no callee Float coercion for call(Null)
    const F64 coerced=numeric::as_float(amount);
    auto& state=s.characters[target];
    state.stun_resistance=numeric::add(state.stun_resistance,coerced);
}
template<class N> void rule_gem_character_change_crit_resistance(EntityId target,N amount) {
    if(target==no_entity)return;
    const F64 coerced=numeric::as_float(amount);
    auto& state=s.characters[target];
    state.crit_resistance=numeric::add(state.crit_resistance,coerced);
    // Source then snapshotCharacterStat(CritResistance12),which delegates to
    // the empty native CoreHooks method. No extra event,label,RNG or dispatch.
}
