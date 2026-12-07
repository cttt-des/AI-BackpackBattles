// Three exact Source-authorized Character consumers. No new state or queue.
void rule_character_change_dodge_stacks(EntityId target,I64 amount) {
    if(target==no_entity)return;
    auto& value=s.characters[target].dodge_stacks;
    value=numeric::as_int(numeric::max(I64{0},numeric::add(value,amount)));
    // CoreCombatLog.snapshotCharacterStat forwards to the installed empty
    // CoreHooks.snapshotCharacterStat. Its Source and frozen CPP are pinned.
}

// Private common body: the only callers below supply fixed108 or the original
// immutable getBuffs101..107 foreach key. No public arbitrary-key binding.
EventId rule_character_tail_loss(EntityId target,I64 type,I64 amount,EntityId item) {
    if(target==no_entity)return no_event;
    const auto result=stacks.lose(*this,static_cast<std::uint8_t>(target),
        static_cast<std::int32_t>(type),amount,item,no_event,false);
    if(!result)stop(Domain::buff,unsigned(result.status),item);
    return result.event;
}

EventId rule_character_lose_poison_tail(EntityId target,I64 amount,EntityId item) {
    return rule_character_tail_loss(target,I64{108},amount,item);
}

EventId rule_character_lose_buff_tail(EntityId target,I64 type,I64 amount,EntityId item) {
    return rule_character_tail_loss(target,type,amount,item);
}
