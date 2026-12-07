// Include INSIDE kernel::Runtime after the main Host. This fragment neither
// creates a Source nor changes the existing single-owned-factory restriction.
// See damage_source_atoms_contract.json for exact frozen source identities.

DamageId rule_result_source_handle(DamageId result) {
    if(result==no_damage)return no_damage; // get_prop(Null,damageSource) -> Null
    // Result IDs are authenticated internal pool handles,not foreign I32.
    // Pool IDs are nonnegative and bounded by8192. Widen BEFORE arithmetic.
    return static_cast<DamageId>(-I64{2}-I64(result));
}
damage::Source& rule_source_handle_state_assume_valid_nonnull(DamageId source) {
    // This is an internal typed domain:owned>=2 or result<=-2. Construction,
    // allocation and lifetime are proved once at the entrance/producer. No
    // per-getter foreign-ID/range/count validation belongs on this hot path.
    if(source>=2) {
        return s.item(static_cast<EntityId>(source)).damage_source;
    }
    const I64 index=-I64(source)-I64{2}; // widen before negation
    return damage_storage.results.get(static_cast<DamageId>(index)).source;
}
damage::Source* rule_source_handle_state(DamageId source) {
    // Actual Null is a separate source result domain. Fixed scalar getters
    // reject it;their failed-run return payload is never an accepted Source.
    if(source==no_damage) {stop(Domain::damage,unsigned(damage::Error::InvalidSource));return nullptr;}
    return &rule_source_handle_state_assume_valid_nonnull(source);
}
I64 rule_source_flags(DamageId source) {
    const auto* row=rule_source_handle_state(source);return row?I64(row->flags):I64{0};
}
F64 rule_source_accuracy(DamageId source) {
    const auto* row=rule_source_handle_state(source);return row?row->accuracy:0.0;
}
F64 rule_source_crit_chance(DamageId source) {
    const auto* row=rule_source_handle_state(source);return row?row->crit_chance:0.0;
}
F64 rule_source_get_crit_chance(DamageId source) {
    const auto* row=rule_source_handle_state(source);
    return row?numeric::clamp(row->crit_chance,F64{0.0},F64{100.0}):0.0;
}
template<class N> bool rule_source_has_type(DamageId source,N type) {
    const auto* row=rule_source_handle_state(source);if(!row)return false;
    const I64 wanted=numeric::as_int(type); // source parameter annotation Int
    // Do not narrow the query to the I32 enum:large I64 queries must not alias
    // small stored types after truncation (e.g.4294967296 must not match0).
    for(std::uint8_t index=0;index<row->type_count;++index)
        if(I64(row->types[index])==wanted)return true;
    return false;
}
I64 rule_source_flag(DamageId source,std::uint32_t mask) {
    const auto* row=rule_source_handle_state(source);
    return row?I64(row->flags&mask):I64{0};
}
bool rule_source_is_attack(DamageId source) {
    const auto* row=rule_source_handle_state(source);return row&&damage::is_attack(*row);
}
bool rule_source_is_effect(DamageId source) {
    const auto* row=rule_source_handle_state(source);
    return row&&(damage::has_type(*row,damage::Type::Effect)||damage::has_type(*row,damage::Type::Unhealing));
}
bool rule_source_is_attack_or_effect(DamageId source) {
    const auto* row=rule_source_handle_state(source);return row&&damage::attack_or_effect(*row);
}
bool rule_source_can_apply_lifesteal(DamageId source) {
    const auto* row=rule_source_handle_state(source);
    // Source excludes Unhealing here,unlike isAttackOrEffect.
    return row&&(damage::is_attack(*row)||damage::has_type(*row,damage::Type::Effect));
}
void rule_source_make_spectral(DamageId source) {
    if(source==no_damage)return; // source void call on Null is a no-op
    if(auto* row=rule_source_handle_state(source))damage::make_spectral(*row);
    // Actual makeSpectral/unsetFlag returns Null/void,NEVER self. Only the
    // resolved Source's Blockable bit is cleared;result copies stay independent.
}

// Gem.miniActivate,Item.playActivationAnimation_Scale and showCooldownSmooth
// remain AST methods. The latter preserves its annotated parameter coercions
// and source bool guard through ordinary typed scalar storage;no visual stub
// or extra draw is inserted by this fragment.
