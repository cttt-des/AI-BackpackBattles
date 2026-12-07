// Include INSIDE Runtime after the existing ResultPool bridge. Same nonnull
// Result handle domain as rule_set_damage_value; no Source or Result copy.
template<class N> void rule_set_damage_hit(DamageId result,N value) {
    static_assert(numeric::is_scalar<N>);
    if(!damage_storage.results.valid(result)) {
        stop(Domain::damage,unsigned(damage::Error::InvalidHandle));return;
    }
    // CoreDamageResult.hit is annotated Bool. Coerce at its live setter after
    // all caller RHS work, then publish to the very same callback-visible row.
    damage_storage.results.get(result).hit=numeric::truth(value);
}
