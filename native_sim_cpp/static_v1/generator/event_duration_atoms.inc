// Include INSIDE Runtime. Read the original payload tag, not a numeric default
// collapsed into Float. ExtraAngy's annotated field performs that conversion.
numeric_value::Value rule_event_duration_param_zero(EventId id) {
    const auto* row=event.events.get(id);
    if(!row) {stop(Domain::unsupported,878);return numeric_value::Value::from_int(I64{0});}
    if(row->params&events::duration_int)return numeric_value::Value::from_int(row->integer);
    if(row->params&events::duration_float)return numeric_value::Value::from_float(row->real);
    return numeric_value::Value::from_int(I64{0}); // Source params.get(key,Int0).
}
