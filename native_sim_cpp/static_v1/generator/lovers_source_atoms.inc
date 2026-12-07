// Private exact462 Context projections only;no public Context attributes/calls.
bool rule_lovers_native_frame_rng(ContextRef) const {return visuals.native_frame_rng;}
bool rule_lovers_after_idle(ContextRef) const {return visuals.critical_after_idle;}
I64 rule_lovers_particle_frame(ContextRef) const {return particle_draw_state.frame;}
I64 rule_lovers_restart(ContextRef,I64 previous_frame,I64 previous_phase,bool visible) {
    return lovers_particles::restart(particle_draw_state,previous_frame,previous_phase,
                                    visible,visuals.critical_after_idle);
}
