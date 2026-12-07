// Private114 Runtime members. Only exact Source-bound local/header/key callers.
// Math shuffle mutates the REAL IntArray header;never shuffle a value copy.
void rule_cupcake_shuffle(CoreRngRef,arrays::IntArray values) {
    if(values.is_null()||values.node->length<2)return;
    for(std::uint32_t i=values.node->length-1;i>0;--i) {
        const std::uint32_t j=s.rng.math.randi()%(i+1);
        std::swap(values.node->slots[i],values.node->slots[j]);
    }
}
EventId rule_cupcake_give_choice(EntityId self,EntityId target,I64Choice choice,I64 amount) {
    // Null-key coerces at real Core.giveStacks Int parameter,then absent power
    // -> Null product -> roundNull Float0 -> missing Buff,no event. Keep the
    // original positive amount guard and caller evaluation;do not early skip.
    return rule_random_stack_give(self,target,choice.present?
        static_cast<std::int32_t>(choice.value):rule_random_null_stack,amount,no_event);
}
