// Include INSIDE Runtime after Context/CoreUtil refs and scalar_views.hpp.
// Exact source identity and required static-class guard:contract JSON.

I64EnumView rule_core_const_buffs() const {return scalar_views::buffs();}
I64EnumView rule_core_const_debuffs() const {return scalar_views::debuffs();}
I64EnumView rule_core_const_stacks() const {return scalar_views::stacks();}
I64 rule_core_const_num_stack_types() const {return scalar_views::stacks().size();}

I64 rule_scalar_view_core_pick(CoreRngRef,I64EnumView list) {
    // Source size/subtraction are Int,then CoreRng.randi_range always draws,
    // including singleton0..0 and empty0..-1. The installed stream is Core.
    const I64 index=integer(I64{0},numeric::sub(list.size(),I64{1}));
    if(list.empty()) {
        // Array.get_idx on an empty Array yields actual Null after that draw.
        // No NullableNumber is opened:fail this fixed-I64 result domain.
        stop(Domain::unsupported,810);return I64{0};
    }
    return list[static_cast<std::size_t>(index)];
}
I64 rule_scalar_view_util_pick(CoreUtilRef,I64EnumView list) {
    // Installed CoreUtil.rng is this battle's same CoreRng,not Math/Engine or
    // an independent Balanced adapter. The wrapper adds no draw/conversion.
    return rule_scalar_view_core_pick(CoreRngRef{},list);
}
