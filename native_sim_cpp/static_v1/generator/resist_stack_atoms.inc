// Include INSIDE Runtime. CoreCharacter dictionary lookup forwards the
// original unannotated amount to CoreBuff.changeResistStacks. No event,
// snapshot, probability, RNG, or extra finite/positive guard belongs here.
template<class N>
void rule_character_change_resist_stacks(EntityId character,I64 type,N amount) {
    static_assert(numeric::is_scalar<N>);
    if(character==no_entity||type<I64{100}||type>I64{110})return;
    auto& value=s.characters[character].buff[static_cast<unsigned>(type-100)].resist_stacks;
    // Source: Int(max(Int0,add(oldInt,original amount))). In particular a
    // Float amount is not truncated before addition or the max comparison.
    value=numeric::as_int(numeric::max(I64{0},numeric::add(value,amount)));
}
