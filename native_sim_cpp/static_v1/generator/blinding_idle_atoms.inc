// Private members inside Runtime. Only authenticated259/385 Source nodes
// reach these operations;no dynamic method/argument queue is represented.
std::uint8_t rule_blinding_idle_pending_mask=0;

void rule_blinding_idle_reset() {rule_blinding_idle_pending_mask=0;}

bool rule_blinding_light_active(EntityId target) {
    // A typed Bool result cannot represent Source Null property access.
    // The exact caller policy proves the setup-injected nonnull Character.
    if(target==no_entity) {stop(Domain::unsupported,2810,target);return false;}
    return s.characters[target].blinding_light_active;
}
void rule_start_blinding_light(EntityId target) {
    if(target==no_entity)return; // Native method call on Null is a void no-op.
    s.characters[target].blinding_light_active=true;
}
void rule_end_blinding_light(EntityId target) {
    if(target==no_entity)return;
    s.characters[target].blinding_light_active=false;
    // Source default event=null is ONE signal argument,not an allocated Event.
    event.bus.emit(*this,target,
        static_cast<std::uint16_t>(catalog::signals::SignalKey::blinding_light_ended),
        arguments(no_event));
}
void rule_queue_blinding_idle(EntityId target) {
    // The only registered method is endBlindingLight with implicit fresh [].
    // Null target would be skipped during Source flush;no observer can see the
    // private queue,so it need not occupy one of the two Character slots.
    if(target==no_entity)return;
    rule_blinding_idle_pending_mask|=std::uint8_t(1u<<target);
}
void rule_flush_blinding_idle_calls() {
    // CoreContext flush captures its batch BEFORE the terminal entry check.
    const auto batch=rule_blinding_idle_pending_mask;
    rule_blinding_idle_pending_mask=0;
    if(frames.context_fight_ended)return;
    // Patched frozen ObjectID/method order:Player then Opponent. Do NOT check
    // terminal again between callbacks. New enqueues survive for a later flush.
    if(batch&1u)rule_end_blinding_light(EntityId{0});
    if(batch&2u)rule_end_blinding_light(EntityId{1});
}
