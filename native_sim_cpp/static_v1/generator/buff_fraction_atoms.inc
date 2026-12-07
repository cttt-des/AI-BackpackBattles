// Include INSIDE Runtime after random_stack_atoms.inc. Only multiplyBuffsLimit's
// two-argument/default getBuffs() domain is bound;no Dictionary escapes here.
// startup_runtime.hpp already includes the frozen Godot 3.6 SortArray template.
struct RuleDefaultBuffFraction {
    bool is_null=true;
    I64 amounts[7]{}; // Dictionary insertion order is exactly101..107.
};

RuleDefaultBuffFraction rule_default_buff_fraction(EntityId target,F64 fraction,I64 limit) {
    RuleDefaultBuffFraction result;
    if(target==no_entity) {
        // Seven Null getStacks products/additions remain Null before sum's
        // Float assignment converts each to+0;only round(+0) does FP work.
        (void)numeric::round(F64{0.0});
        return result;
    }
    F64 unlimited[7]{};
    F64 sum=0.0;
    for(std::int32_t type=101;type<=107;++type) {
        const I64 prior=rule_character_stack(target,type);
        const F64 with_bonus=numeric::mul(prior,fraction);
        unlimited[type-101]=with_bonus;
        sum=numeric::as_float(numeric::add(sum,with_bonus));
    }
    const F64 sum_rounded=numeric::round(sum);
    if(numeric::eq(sum_rounded,I64{0}))return result;
    const F64 total_to_give=numeric::as_float(numeric::min(limit,sum_rounded));
    const F64 limit_factor=numeric::div(total_to_give,sum_rounded);
    F64 overflow[7]{};
    I64 total_given=0;
    for(std::uint32_t index=0;index<7;++index) {
        const F64 limited=numeric::mul(unlimited[index],limit_factor);
        const I64 guaranteed=numeric::as_int(limited);
        result.amounts[index]=guaranteed;
        overflow[index]=numeric::sub(limited,guaranteed);
        total_given=numeric::as_int(numeric::add(total_given,guaranteed));
    }
    I64 overflow_buffs=numeric::as_int(numeric::sub(total_to_give,total_given));
    I64 sorted[7]{101,102,103,104,105,106,107};
    // The actual Array.shuffle is reverse Fisher-Yates with six Math-chain
    // modulo draws. Do it even when overflow_buffs==0;never touch Core RNG.
    for(std::uint32_t index=6;index>0;--index) {
        const std::uint32_t chosen=s.rng.math.randi()%(index+1);
        std::swap(sorted[index],sorted[chosen]);
    }
    struct CompareOverflow {
        const F64* overflow;
        bool operator()(I64 left,I64 right) const noexcept {
            return numeric::gt(overflow[std::size_t(left-101)],overflow[std::size_t(right-101)]);
        }
    };
    gd::godot36::SortArray<I64,CompareOverflow> sorter;
    sorter.compare={overflow};
    sorter.sort(sorted,7);
    for(const I64 type:sorted) {
        if(numeric::eq(overflow_buffs,I64{0}))break;
        auto& amount=result.amounts[std::size_t(type-101)];
        amount=numeric::add(amount,I64{1});
        overflow_buffs=numeric::as_int(numeric::sub(overflow_buffs,I64{1}));
    }
    result.is_null=false;
    return result;
}

void rule_multiply_buffs_limit_default(EntityId self,F64 bonus,I64 limit) {
    // Both admitted argument tags already match Source's Float/Int annotations.
    // Complete the private selection before any synchronous stack callback.
    const auto target=rule_character(self);
    const auto picked=rule_default_buff_fraction(target,bonus,limit);
    if(picked.is_null)return; // Source does not set/flush delayed logging here.
    begin_delayed_logging();
    for(std::int32_t type=101;type<=107;++type) {
        const auto receiver=rule_character(self); // Re-resolve AFTER prior callbacks.
        const I64 amount=picked.amounts[type-101]; // Copy;never retain a live buff reference.
        (void)rule_random_stack_give(self,receiver,type,amount,no_event);
    }
    flush_logging(); // Including a nonNull all-zero result from limit==0.
}
