// Members INSIDE Runtime after type_count_atoms/random_stack_atoms and the
// existing chance helpers. No replacement leaf or new runtime storage pool.
bewitchment::Counts rule_bewitchment_counts(EntityId self,arrays::ItemArray items) {
    return bewitchment::project(rule_count_types_snapshot(self,items));
}

bewitchment::Picks rule_bewitchment_least(I64 number,EntityId target,I64EnumView available) {
    bewitchment::Picks prior{},picked{};
    std::uint16_t null_values=0;
    // Only the exact nonempty CoreConst.getDebuffs() producer enters here.
    // Snapshot even when number<=0, and never default Null target to self.
    for(std::size_t n=0;n<available.count;++n) {
        const auto key=I64Choice::some(available[n]);
        prior.set(key,target==no_entity?I64{0}:rule_character_stack(target,static_cast<std::int32_t>(key.value)));
        if(target==no_entity)null_values|=std::uint16_t(1u<<bewitchment::Picks::slot(key));
    }
    while(numeric::gt(number,I64{0})) {
        I64 least=10000;std::array<I64Choice,12> candidates{};std::size_t length=0;
        for(std::size_t n=0;n<prior.size();++n) {
            const auto key=prior[n];const auto slot=bewitchment::Picks::slot(key);
            if(null_values&(1u<<slot))continue; // Null<10000 and Null==10000 are false.
            const auto count=prior.at(key);
            if(numeric::lt(count,least)) {least=count;length=0;candidates[length++]=key;}
            else if(numeric::eq(count,least))candidates[length++]=key;
        }
        const I64 index=integer(I64{0},numeric::sub(static_cast<I64>(length),I64{1}));
        // Still draw for zero and one candidates. Empty Array indexing isNull.
        const auto key=length?candidates[static_cast<std::size_t>(index)]:I64Choice::none();
        picked.add(key,I64{1});prior.add(key,I64{1});
        number=numeric::sub(number,I64{1});
    }
    return picked; // Snapshot only: no gain/application/delayed logging.
}

bewitchment::Picks rule_bewitchment_add(bewitchment::Picks value,I64 key,I64 amount) {
    return bewitchment::copy_add(value,key,amount);
}
I64 rule_bewitchment_at(const bewitchment::Picks& value,I64Choice key) const {
    return value.at(key); // Exact original foreach key proves presence.
}

template<std::size_t Slot>
bool rule_bewitchment_roll(EntityId self,F64 original_chance,bewitchment::Counts counts) {
    static_assert(Slot<3);
    // In the Null branch the original getChance result feeds gd_mul(...,Null)
    // and is discarded only AFTER its Source FP work. One narrow materialized
    // result prevents that actual argument evaluation being optimized away.
    if(!counts.present) {
        const volatile F64 evaluated_chance=original_chance;
        (void)evaluated_chance;
        return rule_roll_chance(self); // raw getBaseChance fallback.
    }
    return rule_roll_chance(self,numeric::mul(original_chance,counts.values[Slot]));
}

EventId rule_bewitchment_give(EntityId self,EntityId target,I64Choice key,I64 amount,EventId parent) {
    // The caller has already evaluated opponent/key/dict lookup/event in Source
    // order. None maps to the private Null-key chain: type:int->0, missing power
    // ->Null product, round(Null)->Float+0, missing Buff receiver; no amplification.
    // The shared helper retains positive guard/round and the real valid-key path.
    return rule_random_stack_give(self,target,key.present?static_cast<std::int32_t>(key.value):rule_random_null_stack,amount,parent);
}
