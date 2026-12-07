// Include inside Runtime. See services_atoms_contract.json for frozen source.
CombatLogRef rule_context_log(ContextRef) const { return {}; }
CoreUtilRef rule_context_util(ContextRef) const { return {}; }
CoreBusRef rule_context_bus(ContextRef) const { return {}; }
LoggingModeRef rule_bus_logging_mode(CoreBusRef) const { return {}; }
I64 rule_character_player_id(EntityId target) {
    // A scalar getter on source Null has a different return domain.
    if(target==no_entity) {stop(Domain::unsupported,740);return 0;}
    return I64(target);
}
void rule_log_snapshot_tooltip(CombatLogRef,EntityId item,I64,
        bool default_player=true) {
    // snapshotItemTooltipStat calls the actual virtual character() when its
    // optional playerId is Null. Other work is read-only Int/identity locals
    // and the installed empty NativeHooks.snapshotItemTooltipStat body.
    if(default_player&&item!=no_entity)(void)rule_character(item);
}
template<class N> EventId rule_log_create_damage_buff(CombatLogRef,EntityId item,
        EntityId buffed,N amount,I64 player,EventId parent=no_event) {
    const auto id=create_event(16,item==no_entity?events::Origin::none():events::Origin::item(item),
        parent,static_cast<int>(player));
    auto* row=event.events.get(id);
    if(!row)return id; // Event capacity failure already recorded by producer.
    row->params=events::item_name;
    if constexpr(std::is_same_v<N,F64>) {row->params|=events::damage_float;row->real=amount;}
    else if constexpr(std::is_same_v<N,I64>) {row->params|=events::damage_int;row->integer=amount;}
    else static_assert(std::is_same_v<N,I64>||std::is_same_v<N,F64>);
    row->parameter_item=buffed;
    return id; // Factory never logs; source callers choose bus.logEvent.
}
template<class N> F64 rule_util_roll(CoreUtilRef,N value) {return rule_core_rng_roll(CoreRngRef{},value);}
template<class N> bool rule_util_flip(CoreUtilRef,N value) {return rule_core_rng_flip(CoreRngRef{},value);}
template<class N> bool rule_util_flip_percent(CoreUtilRef,N value) {return rule_core_rng_flip_percent(CoreRngRef{},value);}
template<class N> I64 rule_util_flip_round(CoreUtilRef,N value) {return rule_core_rng_flip_round(CoreRngRef{},value);}
void rule_bus_log(CoreBusRef,EventId event_id) {log_event(event_id);}
template<class N> void rule_bus_set_logging_mode(CoreBusRef,N value) {
    event.mode=static_cast<events::Logging>(numeric::as_int(value));
}
I64 rule_bus_get_logging_mode(CoreBusRef) const {return I64(event.mode);}
void rule_bus_flush(CoreBusRef) {flush_logging();}
