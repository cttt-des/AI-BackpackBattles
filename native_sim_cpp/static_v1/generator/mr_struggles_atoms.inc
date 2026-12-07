// Include INSIDE Runtime, after the existing Character modifier/fatigue atoms.
// Only the original discarded Mr295 Int field call is compiler-authorized.
void rule_item_inflict_fatigue(EntityId self,I64 increment) {
    rule_character_add_fatigue_damage(rule_opponent(self),increment);
    // addFatigueDamage synchronously emits101. Resolve the virtual opponent
    // again AFTER that fanout, then take the CURRENT shared Source.
    rule_character_take_fatigue(rule_opponent(self),self);
}

// Exact registered Mr295 callback params.get("duration",Int-1). No conversion
// occurs here; the original temporary Buff annotation is the Float boundary.
numeric_value::Value rule_mr_duration_param_minus_one(EventId id) {
    const auto* row=event.events.get(id);
    if(!row) {stop(Domain::unsupported,927);return numeric_value::Value::from_int(I64{-1});}
    if(row->params&events::duration_int)return numeric_value::Value::from_int(row->integer);
    if(row->params&events::duration_float)return numeric_value::Value::from_float(row->real);
    return numeric_value::Value::from_int(I64{-1});
}
