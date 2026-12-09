// Include inside Runtime. Only the source's synchronous scalar reduction body.
template<class N> void rule_damage_apply_reduction(DamageId result,N amount,EntityId item) {
    static_assert(numeric::is_scalar<N>);
    if(result==no_damage)return; // actual void call on Null
    auto& row=damage_storage.results.get(result); // sealed stable Result handle
    if constexpr(IsStrictA) {
        const I64 left=numeric::max(I64{0},numeric::sub(row.damage,row.damage_reduction));
        const auto actual=numeric::min(amount,left);
        if(item!=no_entity) {
            auto& metric=s.item(item).item_metrics[5];
            metric=numeric::as_float(numeric::add(metric,actual));
            // CoreItem.addMetric calls the installed empty NativeHooks directly.
        }
    }
    row.damage_reduction=numeric::as_int(numeric::add(row.damage_reduction,amount));
}
