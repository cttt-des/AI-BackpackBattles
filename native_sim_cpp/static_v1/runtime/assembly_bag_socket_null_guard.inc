// Included inside gd::assembly_oracle after Binding/State/type declarations.
// This is ONLY a diagnostic shape exception at the ItemBagInside call site.
// Exact tags,integer identity and phase only:no getters,coercion,FP or RNG.
inline bool bag_socket_null_inside_allowed(const Binding& binding,
        const Gd__gd_core__CoreItem& source,const Gd__gd_core_items__Bag& bag,
        std::uint32_t phase) noexcept {
    return binding.bag &&
        binding.identity.domain==static_cast<std::int32_t>(schema::Domain::gem) &&
        binding.identity.slot>=0 && phase==3u &&
        source.f_placed.kind==GdVal::Kind::Bool && !source.f_placed.b &&
        source.f_inventory.kind==GdVal::Kind::Null &&
        bag.f_cachedInsideItems.kind==GdVal::Kind::Null;
}
