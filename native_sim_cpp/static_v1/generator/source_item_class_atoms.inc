// Include INSIDE Runtime;global source_item_classes.hpp is Source-authenticated.
// Typed Item producers are live registered objects or no_entity. Wire kind is
// known before own init_fields;descriptor/setup readiness is not required.
template<source_item_classes::Class Which>
bool rule_source_item_is(EntityId receiver) const noexcept {
    if(receiver==no_entity)return false;
    return source_item_classes::matches(static_cast<std::uint16_t>(s.item(receiver).item_id),Which);
}
