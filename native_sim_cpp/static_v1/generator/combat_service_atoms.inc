// Include inside Runtime. Delegate to the existing authenticated frame
// implementation;do not copy its fatigue timer or scheduling logic.
CombatServiceRef rule_context_combat_ref(ContextRef) const noexcept { return {}; }
bool rule_combat_has_fatigue(CombatServiceRef) const noexcept {
    return frame::has_fatigue_started(frames); // counter>0,not fatigue_started
}
void rule_combat_advance_time(CombatServiceRef,F64 amount) {
    frame::advance_time(*this,amount);
}
