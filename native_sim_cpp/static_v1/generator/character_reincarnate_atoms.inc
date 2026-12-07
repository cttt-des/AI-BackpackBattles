// Include inside Runtime. Only the three authenticated Source leaf callers
// with their own Item origin may reach this bridge;this is not ordinary heal.
template<class Amount>
EventId rule_character_reincarnate(EntityId target,Amount raw_amount,bool is_heal,
                                  EntityId item,EventId parent) {
    static_assert(std::is_same_v<Amount,I64>||std::is_same_v<Amount,F64>);
    if(target==no_entity)return no_event; // no callee annotation on Null
    if(target>1) {stop(Domain::unsupported,2700,target);return no_event;}
    I64 amount;
    if constexpr(std::is_same_v<Amount,F64>) {
        volatile I64 converted=numeric::as_int(raw_amount);amount=converted;
    } else amount=raw_amount;
    (void)is_heal; // actual Bool parameter is unused in Source
    auto& character=s.characters[target];
    character.cur_health=F64{0.0};
    // Both health UI callbacks are authenticated empty Native hooks. Preserve
    // the Float max,source mixed min and SECOND annotated Int assignment.
    const F64 maximum=numeric::add(character.max_health,character.temp_max_health);
    amount=numeric::as_int(numeric::min(maximum,amount));
    character.cur_health=numeric::as_float(amount);
    const auto id=create_event(23,events::Origin::item(item),parent);
    if(auto* row=event.events.get(id)) {row->params=events::health_int;row->integer=amount;}
    // Reincarnate's factory snapshots item.character() once after its health
    // parameter. The hook itself is empty;the actual virtual lookup remains.
    (void)rule_character(item);
    // The exact caller policy proves Heal1 remains an unobserved Int-only
    // counter for these three origins. Do not add a Float shadow update here:
    // it would introduce FP work absent from Source's discarded Int addition.
    emit(target,static_cast<std::uint16_t>(catalog::signals::SignalKey::reincarnated),id);
    return id; // synchronous listeners may allocate newer events
}
