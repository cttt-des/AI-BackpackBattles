// Whole Source comparison only: Null.type == Mana is false. NonNull IDs keep
// the existing opaque,current-battle EventStore producer/lifetime invariant.
// Arbitrary integers are NOT an input domain of this helper or the getter.
bool rule_water_event_is_mana(EventId id) {
    return id!=no_event && rule_event_type(id)==I64{105};
}
