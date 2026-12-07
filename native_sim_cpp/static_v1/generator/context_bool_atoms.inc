// Members inside Runtime. Only the Source-locked singleton Context field.
bool rule_context_sandbag_active(ContextRef) const noexcept { return generated_sandbag_active; }
void rule_set_context_sandbag_active(ContextRef,bool value) noexcept { generated_sandbag_active=value; }

// Exact CoreUtil.changeTimer(timer,t:float) in the nonnull owned-Timer domain.
void rule_context_change_timer(CoreUtilRef,rule_timers::TimerId timer,F64 duration) {
    const F64 time_left=rule_timer_get_time_left(timer);
    rule_timer_start(timer,numeric::add(duration,time_left));
}
