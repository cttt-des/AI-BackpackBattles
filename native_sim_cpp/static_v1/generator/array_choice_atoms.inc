// Include INSIDE Runtime after context_atoms.inc,array_atoms.inc. Global
// nullable_i64.hpp is authenticated/included by the explicit choice contract.
I64Choice rule_core_random_i64_choice(CoreRngRef rng,arrays::IntArray values) {
    const I64 high=values.is_null()?I64{0}:
        numeric::sub(static_cast<I64>(values.node->length),I64{1});
    const I64 index=rule_core_rng_randi_range(rng,I64{0},high);
    // Preserve the real post-draw Array indexing,including Null on empty/Null
    // arrays. No nonempty class invariant or successful Int0 substitution.
    return i64_choice::at(values,index);
}
I64Choice rule_util_random_i64_choice(CoreUtilRef,arrays::IntArray values) {
    return rule_core_random_i64_choice(CoreRngRef{},values);
}
void rule_int_array_erase_choice(arrays::IntArray values,I64Choice choice) {
    rule_array_status(i64_choice::erase(values,choice));
}
