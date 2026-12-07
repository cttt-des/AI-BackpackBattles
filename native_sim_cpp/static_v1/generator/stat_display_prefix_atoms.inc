// Optional members inside Runtime. Only the exact Source-bound Greatsword
// cached-slot guard-return prefix is opened;this is NOT a generic Array field.
// Admission domain:fresh CABI,all Source display overrides remain Null. Source
// setStat/alias/reflection writers and externally injected Int/Bool/Float tags
// remain unbound. The unreachable true branch is not evidence that arbitrary
// nonnull Source override values have Float type.
template<unsigned Slot> bool rule_stat_display_truth(EntityId self) const {
    static_assert(Slot==2);
    const auto& item=s.item(self);
    // Null truth must not execute an F64 compare or numeric conversion. Both
    // reads in the generated guard/return pair are pure,with no callback/write
    // between them,so the Source's single cached local remains stable.
    if(!(item.stat_display_override_mask&(1u<<Slot)))return false;
    return item.stat_display_overrides[Slot]!=0.0;
}
template<unsigned Slot> F64 rule_stat_display_f64_assume_truth(EntityId self) const {
    static_assert(Slot==2);
    // Generated only under the immediately enclosing truth guard. No default,
    // cast,FP arithmetic,RNG,logging,or mutation is performed here.
    return s.item(self).stat_display_overrides[Slot];
}
