// Include INSIDE Runtime after context_atoms.inc,array_atoms.inc and the
// existing RuleItemView definition. Only nullable Item results are added.
EntityId rule_core_random_item(CoreRngRef rng,const RuleItemView& values) {
    const I64 length=static_cast<I64>(values.size());
    // Frozen CoreRng.pickRandomElement has NO empty/singleton shortcut.
    // Its exact bounded primitive draws once even for 0..-1 and 0..0.
    const I64 index=rule_core_rng_randi_range(rng,I64{0},numeric::sub(length,I64{1}));
    return rule_item_view_index(values,index);
}

EntityId rule_core_random_item(CoreRngRef rng,arrays::ItemArray values) {
    // An Array annotation does not coerce Null to a fresh empty array in the
    // frozen emitter. Null.size()-Int1 is Null;the randi_range Int parameter
    // then becomes0. A real empty array instead supplies Int-1.
    const I64 high=values.is_null()?I64{0}:
        numeric::sub(static_cast<I64>(values.node->length),I64{1});
    const I64 index=rule_core_rng_randi_range(rng,I64{0},high);
    // Read the actual live Array slot after the range call. Item-null is
    // representable,including empty arrays and an explicit Null element.
    return rule_array_at(values,index);
}

EntityId rule_core_random_item_null(CoreRngRef rng) {
    (void)rule_core_rng_randi_range(rng,I64{0},I64{0});
    return no_entity;
}

EntityId rule_util_random_item(CoreUtilRef,const RuleItemView& values) {
    // CoreContext installs CoreUtil.rng as the SAME CoreRng object. The exact
    // CoreUtil body forwards once;there is no independent modulo/pick policy.
    return rule_core_random_item(CoreRngRef{},values);
}
EntityId rule_util_random_item(CoreUtilRef,arrays::ItemArray values) {
    return rule_core_random_item(CoreRngRef{},values);
}
EntityId rule_util_random_item_null(CoreUtilRef) {
    return rule_core_random_item_null(CoreRngRef{});
}
