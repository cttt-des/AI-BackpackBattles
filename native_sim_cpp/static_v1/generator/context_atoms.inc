// Optional members INSIDE kernel::Runtime. Includes/context/source-domain
// requirements live in context_atoms_contract.json;not automatically admitted.

// A const class prvalue also prevents accidental assignment to the readonly
// base-field expression. Local/derived fields named ctx are separate bindings.
const ContextRef rule_item_context(EntityId) const noexcept { return {}; }
F64 rule_context_time(ContextRef) const noexcept { return s.time; }
F64 rule_context_combat_time(ContextRef) const noexcept { return s.combat_time; }
I64 rule_context_frame_counter(ContextRef) const noexcept { return s.frame_counter; }
I64 rule_context_round(ContextRef) const noexcept { return static_cast<I64>(s.options.round_id); }
EntityId rule_context_player(ContextRef) const noexcept { return EntityId{0}; }
EntityId rule_context_opponent(ContextRef) const noexcept {
    // During reseed-after-player-character assembly,opponent is still Null
    // throughout player items' setup/ready. Never return literal Entity1 here.
    return s.characters[0].opponent;
}
const CoreRngRef rule_context_rng(ContextRef) const noexcept { return {}; }

template<class A,class B>
F64 rule_core_rng_randf_range(CoreRngRef,A from,B to) {
    static_assert(numeric::is_scalar<A>&&numeric::is_scalar<B>);
    // Source parameters are annotated float:from first,then to,before drawing.
    const F64 low=numeric::as_float(from);
    const F64 high=numeric::as_float(to);
    return uniform(low,high);
}
template<class A,class B>
I64 rule_core_rng_randi_range(CoreRngRef,A from,B to) {
    static_assert(numeric::is_scalar<A>&&numeric::is_scalar<B>);
    // Source parameters are annotated int. Reversed/equal bounds still draw.
    const I64 low=numeric::as_int(from);
    const I64 high=numeric::as_int(to);
    I64 result=0;
    // Reuse the existing stream/range implementation without reseeding. Its
    // false status denotes the frozen source's signed-subtraction UB domain;
    // fail explicitly rather than silently substituting integer()'s initial0.
    if(!s.rng.core.randi_range(low,high,result))stop(Domain::numeric,921);
    return result;
}
F64 rule_core_rng_bare_randf(CoreRngRef) { return s.rng.core.randf(); }
template<class N> bool rule_core_rng_flip(CoreRngRef,N probability) {
    static_assert(numeric::is_scalar<N>);
    const F64 chance=numeric::as_float(probability);
    // Source draws unconditionally,including0,negative,and>=1 probabilities;
    // its inclusive <= test is owned by the unchanged core primitive.
    return flip(chance);
}
template<class N> F64 rule_core_rng_roll(CoreRngRef,N maximum) {
    static_assert(numeric::is_scalar<N>);
    const F64 high=numeric::as_float(maximum);
    return uniform(F64{0.0},high);
}
template<class N> bool rule_core_rng_flip_percent(CoreRngRef ref,N probability) {
    static_assert(numeric::is_scalar<N>);
    const F64 chance=numeric::as_float(probability);
    // CoreRng.flipPercent is roll(100)<=chance,NOT flip(chance/100).
    // The float-range FP32 arithmetic is part of the source observation.
    return numeric::le(rule_core_rng_roll(ref,F64{100.0}),chance);
}
template<class N> I64 rule_core_rng_flip_round(CoreRngRef ref,N probability) {
    static_assert(numeric::is_scalar<N>);
    const F64 chance=numeric::as_float(probability);
    // Keep the source nested expression:floor Float plus Int(flip(fmod)),
    // promoted back to Float then annotated return Int. No fast integer case.
    return numeric::as_int(numeric::add(numeric::floor(chance),
        numeric::as_int(rule_core_rng_flip(ref,std::fmod(chance,F64{1.0})))));
}
