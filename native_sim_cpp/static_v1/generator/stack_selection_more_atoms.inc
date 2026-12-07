// Include INSIDE Runtime after array_atoms.inc and array_random_atoms.inc.
// This is only CoreItem.getMostStacks' fresh I64 Array result. The ordered
// dictionary algorithms and Null|Event Array return are deliberately unbound.
arrays::IntArray rule_get_most_stacks_array(EntityId target,arrays::IntArray available) {
    // Unlike the give/remove wrapper APIs, a Null availableStacks here does
    // NOT select CoreConst.getBuffs(): Source foreach(Null) has zero entries.
    // The shared snapshot captures length, reads live slots, overwrites a
    // duplicate without moving its first key, and preserves missing counts.
    std::vector<RuleCustomPrior> prior;
    if(!available.is_null())prior=rule_custom_stack_snapshot(target,available);

    // Source allocates this result after the complete target snapshot. It is
    // always a fresh nonnull Array, including empty input/Null target cases.
    auto most=rule_int_array_empty();
    I64 maximum=0;
    for(const auto entry:prior) {
        // Missing Buff/Null receiver produces Null, not a zero-valued stack.
        // Null==Int0 and Null>Int0 are both false in the frozen runtime.
        if(entry.count.missing)continue;
        if(numeric::eq(entry.count.value,maximum))rule_array_append(most,entry.key.value);
        else if(numeric::gt(entry.count.value,maximum)) {
            rule_array_clear(most);
            rule_array_append(most,entry.key.value);
            maximum=entry.count.value;
        }
    }
    return most;
}

arrays::IntArray rule_get_most_stacks_enum(EntityId target,I64EnumView available) {
    // Existing fresh-enum projection, not a second Array implementation.
    // Only authenticated CoreConst readonly I64 list producers enter this
    // overload. The temporary input copy cannot escape; the result is fresh.
    return rule_get_most_stacks_array(target,rule_array_copy_int_view(available));
}

arrays::IntArray rule_get_most_stacks_null(EntityId) {
    // Explicit literalNull input: preserve the fresh empty result, not ArrayNull.
    return rule_int_array_empty();
}
