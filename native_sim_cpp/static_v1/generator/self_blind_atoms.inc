// Include INSIDE Runtime after random_stack_atoms.inc. CoreConst.EventType
// Blind is 109 (Poison is 108); this helper targets own virtual character.
template<class N> EventId rule_self_inflict_blind(EntityId self,N amount,EventId parent=no_event) {
    const auto target=rule_character(self); // before giveStacks' amount>0 guard
    // Existing giveStacks helper retains Float multiplication/round before
    // nullable Character handling, plus actual gain/reflect/log/emit semantics.
    return rule_random_stack_give(self,target,109,amount,parent);
}
