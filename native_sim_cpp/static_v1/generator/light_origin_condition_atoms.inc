// Optional Runtime member. The compiler authenticates ONLY Light's complete
// Boolean condition;this does not add an ordinary Origin method or Item cast.
bool rule_light_origin_has_holy(OriginRef value) {
    // Source call(Null/Int,"hasType") returns Null;Character has no such
    // method. gd_truth of each result is false. In particular no_event.origin
    // reaches this branch and the original Light ELSE still executes.
    if(value.kind!=events::OriginKind::entity || value.entity==no_entity ||
       value.entity<EntityId{2})return false;
    // Evaluate here,after preceding synchronous listeners. A descriptor flag
    // cached at event creation would lose the live MagicRing override.
    return rule_has_type(value.entity,I64{22});
}
