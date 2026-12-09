// Optional member fragment. Include after stack_atoms.inc. No damage/stack
// transition is copied:the existing source-bound helper owns opponent lookup,
// Character Int coercion,protection/RNG,temporary lists,events and callbacks.
template<class N> void rule_remove_block_more(EntityId self,N amount,EventId parent=no_event) {
    static_assert(std::is_same_v<std::remove_cvref_t<N>,I64> ||
                  std::is_same_v<std::remove_cvref_t<N>,F64>);
    const EventId changed=rule_stack_atom_change<100,false,true>(self,amount,parent);
    if(changed==no_event)return;
    // Source observes the returned Event AFTER synchronous changed callbacks.
    // Count actual event amount,not the requested loss or a before/after Buff
    // delta. Integer negation precedes the common metric Float projection.
    if constexpr(IsStrictA) {
        const I64 damage=numeric::neg(event.events.get(changed)->integer);
        auto& metric=s.item(self).item_metrics[0];
        metric=numeric::as_float(numeric::add(metric,damage));
    }
    // addMetric's installed snapshotItemMetric NativeHook is empty.
}

template<class N> void rule_external_remove_block_more(EntityId receiver,N amount,EventId parent=no_event) {
    // Ordinary AST ANF has already evaluated all caller operands. Source Null
    // void method does not enter Character's Int-coercion boundary.
    if(receiver==no_entity)return;
    rule_remove_block_more(receiver,amount,parent);
}
