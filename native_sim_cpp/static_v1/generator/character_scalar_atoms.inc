// Optional source-bound Character scalar atoms; include INSIDE Runtime.
// No new state/pool/reset. See character_scalar_atoms_contract.json for the
// actual frozen C++ semantics and the deliberately closed scalar result domain.

template<class N>
void rule_character_change_resist_chance(EntityId character,I64 type,N chance) {
    static_assert(numeric::is_scalar<N>);
    if(character==no_entity)return;
    // Int keys outside the existing dictionary address a Null Buff receiver;
    // its void call is a no-op,including NO chance arithmetic/coercion.
    if(type<I64{100}||type>I64{110})return;
    auto& value=s.characters[character].buff[static_cast<unsigned>(type-100)].resist_chance_percent;
    // chance is unannotated. Preserve its original scalar promotion;the Float
    // field assignment is after addition,not an eager Int truncation/clamp.
    value=numeric::as_float(numeric::add(value,chance));
}

template<bool Add,class N>
void rule_character_healing_efficiency(EntityId character,N amount) {
    static_assert(numeric::is_scalar<N>);
    if(character==no_entity)return; // skip the callee's Float conversion too
    const F64 coerced=numeric::as_float(amount); // annotation at callee entry
    auto& value=s.characters[character].healing_efficiency;
    if constexpr(Add)value=numeric::add(value,coerced);
    else value=numeric::sub(value,coerced);
    // snapshotCharacterStat(HealEfficiency=14) forwards only pure defaults to
    // the frozen empty NativeHook. No event,label,RNG or clamping occurs here.
    // The actual heal consumer applies max(0.0,healing_efficiency) later.
}

bool rule_character_require_scalar_result(EntityId character) {
    if(character!=no_entity)return true;
    // A method on source Null returns Null. Fixed F64/I64/Bool getters cannot
    // silently accept it as zero/false;these payloads belong to a rejected run.
    stop(Domain::unsupported,968);
    return false;
}

F64 rule_character_current_stamina(EntityId character) {
    if(!rule_character_require_scalar_result(character))return 0.0;
    return s.characters[character].cur_stamina;
}
F64 rule_character_max_stamina(EntityId character) {
    if(!rule_character_require_scalar_result(character))return 0.0;
    const auto& c=s.characters[character];
    return numeric::add(c.max_stamina,c.temp_max_stamina);
}
bool rule_character_is_battle_raging(EntityId character) {
    if(!rule_character_require_scalar_result(character))return false;
    const auto& c=s.characters[character];
    // Frozen CPP/effective adaptation differs from the raw repository GD:
    // active alone is insufficient. Preserve short-circuit and strict >0.
    return c.rage_active&&numeric::gt(c.rage_left,F64{0.0});
}
F64 rule_character_current_health(EntityId character) {
    if(!rule_character_require_scalar_result(character))return 0.0;
    return s.characters[character].cur_health;
}
F64 rule_character_max_health(EntityId character) {
    if(!rule_character_require_scalar_result(character))return 0.0;
    const auto& c=s.characters[character];
    return numeric::add(c.max_health,c.temp_max_health);
}
I64 rule_character_missing_health(EntityId character) {
    if(!rule_character_require_scalar_result(character))return I64{0};
    const auto& c=s.characters[character];
    // Source is Int(ceil((maxHealth+temporaryMaxHealth)-curHealth)),without a
    // zero clamp. Preserve both FP operations and the final Int boundary.
    return numeric::as_int(numeric::ceil(numeric::sub(
        numeric::add(c.max_health,c.temp_max_health),c.cur_health)));
}
