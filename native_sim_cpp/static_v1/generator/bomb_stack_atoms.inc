// Source-bound Bomb52 Character.useStacks call only. The original Source
// owns the loop, requested-count sum, mode changes, open flush and effect tail.
// No new queue, selector, Source object, numeric coercion or finite-key guard.
EventId rule_bomb_use_stacks(EntityId receiver,I64 key,I64 amount,EntityId item) {
    if(receiver==no_entity)return no_event;
    const auto result=stacks.use(*this,static_cast<std::uint8_t>(receiver),
        static_cast<std::int32_t>(key),amount,item,no_event);
    if(!result)stop(Domain::buff,unsigned(result.status),item);
    return result.event;
}
