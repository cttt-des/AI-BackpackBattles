// Optional Runtime members. EventId is a closed, current-battle handle from
// the shared EventStore. Null cannot enter a successful fixed scalar result.
I64 rule_event_type(EventId id) {
    const auto* row=event.events.get(id);
    if(!row){stop(Domain::unsupported,875);return I64{0};}
    return static_cast<I64>(row->type);
}
bool rule_event_used_param(EventId id) {
    const auto* row=event.events.get(id);
    if(!row){stop(Domain::unsupported,876);return false;}
    // Source getParam("used",false): test presence independently of the
    // stored Bool. No other String key,default or mutable params is admitted.
    return (row->params&events::used)!=0 && row->was_used;
}
