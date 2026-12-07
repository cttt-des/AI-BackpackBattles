// Private Source496 projections only. Include inside Runtime after the actual
// shared stack-selection/nullable-choice helpers;no Wand business body here.
wand_source::Buffs rule_wand_buffs(I64 mana,I64 lucky,I64 regeneration) const noexcept {
    return {mana,lucky,regeneration};
}
I64EnumView rule_wand_keys(wand_source::Buffs) const noexcept {
    return wand_source::keys();
}
I64Choice rule_wand_buff_at(wand_source::Buffs values,I64Choice key) const noexcept {
    return wand_source::at(values,key);
}
EventId rule_wand_give(EntityId self,EntityId target,I64Choice key,I64Choice amount,EventId parent) {
    // The caller evaluated character(),key,amount,parent in Source order.
    // The original type formal's Null->Int0 coercion has no FP/dispatch.
    // Missing amount is SourceNull and exits before power/multiply/round/gain.
    if(!amount.present)return no_event;
    return rule_random_stack_give(self,target,key.present?
        static_cast<std::int32_t>(key.value):rule_random_null_stack,amount.value,parent);
}
