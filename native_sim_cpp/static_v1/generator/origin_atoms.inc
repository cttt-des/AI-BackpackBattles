// Optional kernel::Runtime members. No ordinary Origin method dispatch is
// admitted: IsExpr/narrowing and callback refinement need compiler proofs.

const OriginRef rule_event_origin(EventId id) const noexcept {
    const auto* value=event.events.get(id);
    // Null.getOrigin() and Null.origin both produce source Null.
    return value?static_v1::origin_normalize(value->origin):OriginRef::none();
}
bool rule_origin_truth(OriginRef origin) const noexcept {
    return static_v1::origin_truth(origin);
}
bool rule_origin_equal_item(OriginRef origin,EntityId item) const noexcept {
    return static_v1::origin_equal_entity(origin,item);
}
bool rule_origin_is(OriginRef origin,OriginClass cls) const noexcept {
    if(origin.kind!=events::OriginKind::entity || origin.entity==no_entity)return false;
    if(origin.entity<EntityId{2})return cls==OriginClass::core_character;
    return static_v1::origin_item_kind_is(
        static_cast<std::uint16_t>(s.item(origin.entity).item_id),cls);
}
EntityId rule_origin_as_item_assume_guard(OriginRef origin) const noexcept {
    return static_v1::origin_as_item_assume_guard(origin);
}
