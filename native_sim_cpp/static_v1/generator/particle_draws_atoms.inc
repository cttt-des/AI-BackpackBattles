// Include inside Runtime;requires particle_draws_runtime.hpp + existing arrays.
particle_draws::State particle_draw_state;
arrays::IntArray particle_mega_literal;
void rule_particle_status(particle_draws::Status status) {
    if(status!=particle_draws::Status::ok)stop(Domain::unsupported,970+unsigned(status));
}
void rule_particle_reset() {
    particle_draw_state.reset();particle_mega_literal={};
}
arrays::IntArray rule_context_mega_particle_schedule(ContextRef) {
    // Actual Source constant is immutable under the sealed caller proof. One
    // ordinary IntArray per battle retains alias identity between lookups.
    // reset occurs after generated_int_arrays.reset and before the only reader.
    if(particle_mega_literal.is_null())
        particle_mega_literal=rule_array_value(generated_int_arrays.make(particle_draws::mega_schedule));
    return particle_mega_literal;
}
void rule_schedule_particle_draws(ContextRef,arrays::IntArray schedule) {
    const auto values=schedule.is_null()?std::span<const I64>{}:
        std::span<const I64>{schedule.node->slots.data(),schedule.node->length};
    rule_particle_status(particle_draw_state.schedule(values,!schedule.is_null(),
        visuals.native_frame_rng,visuals.critical_after_idle));
}
void rule_particle_math_draws(I64 count) {
    // Private bounded particle stream. Keep every actual Math.randi and its
    // order while preserving the public visual interface's existing bound.
    while(count>visual::max_shakes) {
        checked_visual(visuals.math_draws(s,visual::max_shakes));
        count-=visual::max_shakes;
    }
    checked_visual(visuals.math_draws(s,count));
}
void rule_particle_begin() {
    particle_draw_state.begin([this](I64 count) {rule_particle_math_draws(count);});
}
void rule_particle_step() {
    rule_particle_status(particle_draw_state.step([this](I64 count) {rule_particle_math_draws(count);}));
}
