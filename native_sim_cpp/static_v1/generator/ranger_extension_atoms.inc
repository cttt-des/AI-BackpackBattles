// Include INSIDE Runtime. Free storage helpers are in ranger_extension_geometry.hpp.
bool rule_ranger_has_group8(EntityId self) const noexcept {
    return geometry::ranger_has_group8(s,self);
}
void rule_ranger_apply_group8_and_cache(EntityId self) {
    const auto status=geometry::ranger_apply_group8_and_cache(s,self);
    if(status!=geometry::RangerExtensionStatus::ok)stop(Domain::capacity,930+unsigned(status),self);
}
