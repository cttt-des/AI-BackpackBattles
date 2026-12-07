// Runtime member fragment. ONLY the authenticated Serpent387 Array projection.
// The canonical generated field is I64; Source declaration/metadata stays Array.
// No event ownership, new pool, callback, RNG, FP, cap or public Array API.
I64 rule_serpent_mana_clear(I64) const noexcept { return I64{0}; }
bool rule_serpent_mana_empty(I64 depth) const noexcept { return depth == 0; }
I64 rule_serpent_mana_push(EventId evaluated_event, I64 depth) const noexcept {
    // Original argument is evaluated before the receiver field is read. It is
    // the guarded, immutable local from this invocation's fresh mana event.
    // Accepted depth <= total created events <= events::max_events (500000).
    (void)evaluated_event;
    return depth + I64{1};
}
I64 rule_serpent_mana_pop(I64 depth) const noexcept {
    // Re-read AFTER inflictPoison fanout. A nested callback can empty the stack;
    // the original discarded pop on an empty Array returns Null without change.
    return depth > 0 ? depth - I64{1} : I64{0};
}
