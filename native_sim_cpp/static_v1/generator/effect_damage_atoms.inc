// Optional Runtime member. Source CoreItem.dealEffectDamage with only its
// default/explicit-Null third source argument. No escaping/new Source factory.
template<class N> requires (std::is_same_v<std::remove_cvref_t<N>,I64> ||
                           std::is_same_v<std::remove_cvref_t<N>,F64>)
DamageId rule_deal_effect_damage_source(EntityId self,N amount,EventId parent,damage::Source& source) {
    // updateEffect stores origin BEFORE virtual character()/the arithmetic.
    // Retain all types,flags,accuracy and aliases to this owned backing row.
    source.origin=self;
    const auto character=rule_character(self);
    F64 modified=0.0;
    if(character!=no_entity) {
        const F64 factor=numeric::add(F64{1.0},s.characters[character].typed_damage_factors[2]);
        const F64 first=numeric::mul(amount,factor);
        modified=numeric::mul(first,s.item(self).bonus_damage_factor);
    }
    // Null character propagates Source Null through the products;setDamage's
    // Int field coercion yields0. On the numeric path this is truncation,NOT
    // ceil/round/clamp;max is copied from min because the optional max is Null.
    if(!damage::set_damage(*this,source,modified))return no_damage;
    source.crit_chance=numeric::as_float(numeric::clamp(s.item(self).crit_chance_percent,I64{0},I64{100}));
    // This SECOND virtual lookup occurs only after every updateEffect write.
    const auto target=rule_opponent(self);
    if(target==no_entity)return no_damage;
    // Existing engine owns the independent Result copy,all damage/visual/RNG
    // hooks,event parent and reentry. Do not add attack/vampirism/attacked or
    // activate here,and do not read/rewrite the owned source after callbacks.
    return damage::take_damage(*this,static_cast<std::uint8_t>(target),source,parent);
}

template<class N> requires (std::is_same_v<std::remove_cvref_t<N>,I64> ||
                           std::is_same_v<std::remove_cvref_t<N>,F64>)
DamageId rule_deal_effect_damage_owned(EntityId self,N amount,EventId parent=no_event) {
    // Read the REAL mutable Source-handle cell,not descriptor metadata or just
    // a preallocated backing row. This package admits only ready's initialized
    // self-owned Source. Missing/aliased/result/new third Sources stay outside.
    const auto handle=this->template field<Field::damage_source>(self);
    auto& source=s.item(self).damage_source;
    if(handle!=static_cast<DamageId>(self)||!source.initialized) {
        stop(Domain::unsupported,872,self);return no_damage;
    }
    return rule_deal_effect_damage_source(self,amount,parent,source);
}
