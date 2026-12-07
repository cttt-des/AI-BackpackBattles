// Include inside Runtime after random_stack_atoms.inc. The sole production
// consumer is the authenticated Crow Lucky101/Int call, not a generic selector.
template<class N>
EventId rule_steal_stack(EntityId self,I64 source_type,N amount,EventId parent=no_event) {
    static_assert(std::is_same_v<N,I64>||std::is_same_v<N,F64>);
    const auto loser=rule_opponent(self);
    EventId removed=no_event;
    if(loser!=no_entity) {
        // CoreCharacter.loseStacks has an Int amount parameter. Its coercion
        // belongs after nullable receiver handling, not at stealStack entry.
        const I64 count=[&]() {
            if constexpr(std::is_same_v<N,F64>) {
                const volatile F64 original=amount;
                return numeric::as_int(original);
            } else return amount;
        }();
        const auto result=stacks.lose(*this,static_cast<std::uint8_t>(loser),
            static_cast<std::int32_t>(source_type),count,self,parent,false);
        if(!result)stop(Domain::buff,unsigned(result.status),self);
        removed=result.event;
    }
    // Loss emits synchronously before its label; those callbacks can change
    // this virtual receiver, power, resistance, logging mode and label/RNG state.
    const auto receiver=rule_character(self);
    return rule_random_stack_give(self,receiver,static_cast<std::int32_t>(source_type),amount,removed);
}
