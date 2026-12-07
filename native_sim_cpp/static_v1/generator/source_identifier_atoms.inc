// Include inside Runtime after DescriptorRef and rule_item_descriptor.
// Closed immutable registry/literal-name identities;no runtime String domain.
static bool rule_source_identifier_descriptor_dragon_nest(DescriptorRef descriptor) noexcept {
    if(descriptor.is_null())return false; // Null.getName()==String is false
    // Placeholder key is a NAME token,never a registered descriptor kind.
    // The projection validator binds this exact literal-name map separately.
    if(!descriptor.full)return descriptor.key==std::uint16_t{164};
    static constexpr auto matches=[] {
        std::array<bool,catalog::kItemCount> result{};
        for(std::size_t n=0;n<result.size();++n)
            result[n]=catalog::kItems[n].identifier=="Dragon Nest";
        return result;
    }();
    // Full DescriptorRef keys are sealed registered descriptors. This is not
    // an item_id/script-class test and does not scan/compare strings per call.
    return matches[descriptor.key];
}
bool rule_source_identifier_dragon_nest(EntityId receiver) const noexcept {
    return rule_source_identifier_descriptor_dragon_nest(rule_item_descriptor(receiver));
}
