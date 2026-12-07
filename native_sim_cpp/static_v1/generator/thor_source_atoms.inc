// Runtime member fragment. Requires private thor_sources::Store thor_effect_sources
// and the shared rule_deal_effect_damage_source extracted from the old owned
// wrapper WITHOUT changing its original default-source guard or arithmetic.
thor_sources::Ref rule_thor_source_new(EntityId self) {
    const auto ref=thor_effect_sources.create(self);
    if(ref==thor_sources::null)stop(Domain::damage,unsigned(damage::Error::Capacity),self);
    return ref;
}

thor_sources::Ref rule_thor_source_init(thor_sources::Ref ref,EntityId origin,I64 type,I64 amount) {
    // Only the exact new().init(self,Effect2,effectDmg:Int12) producer enters.
    // Arguments are evaluated before new(), as in frozen shard15. No generic
    // init/default overload or Int-domain API is published by this fragment.
    if(ref==thor_sources::null)return ref; // failed construction already stopped
    auto& source=thor_effect_sources.assume_valid(ref);
    source.origin=origin;
    source.types[0]=static_cast<std::int32_t>(type);source.type_count=1;
    // The actual frozen descriptor dam is12, exactly representable in F64.
    // Do not add a double->Int->double setDamage roundtrip to the Int input.
    source.min_damage=source.max_damage=static_cast<F64>(amount);
    source.accuracy=100.0;source.initialized=true;
    // flags remain constructor All63, NOT setItem(effect)'s41; crit remains0.
    return ref;
}

DamageId rule_thor_deal_effect_damage(EntityId self,I64 amount,EventId parent,thor_sources::Ref ref) {
    // NonNull/lifetime are proved by the exact fresh-ready producer and the
    // canonical generated field. Null before ready is NOT a hot public domain.
    auto& source=thor_effect_sources.assume_valid(ref);
    return rule_deal_effect_damage_source(self,amount,parent,source);
}
