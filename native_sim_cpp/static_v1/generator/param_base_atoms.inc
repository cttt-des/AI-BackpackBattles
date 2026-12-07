// The caller evaluates its full base expression before the receiver lookup.
// Only Float baseVal and the authenticated literal damblock key are exposed.
template<catalog::ParamKey P> F64 rule_get_param_modified_base(EntityId receiver,F64 base) {
    if(!rule_trait_require_item(receiver))return F64{0.0};
    return parameter_storage.modified_from_base<P>(receiver,base);
}
