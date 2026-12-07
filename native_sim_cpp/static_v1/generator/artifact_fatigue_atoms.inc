// Exact Artifact23 ctx.fatigueDamageSource.minDamage projection only.
// The Source field is Int. Read the exact last publication,not the frame
// counter (startFatigue can reset that without changing the Source) or F64.
I64 rule_artifact_fatigue_min() const {
    return published_fatigue_min_damage;
}

// Only the original23 RHS opponent().getBonusFatigueDamage(). Null is NOT 0.
I64 rule_artifact_bonus_fatigue(EntityId character) {
    if(!rule_character_require_scalar_result(character))return I64{0};
    return s.characters[character].bonus_fatigue_damage;
}
