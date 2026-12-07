// Optional fragment included INSIDE Runtime after character_scalar_atoms.inc.
// Root supplies rule_use_stamina_cost(self,F64) by extracting the EXISTING
// rule_use_stamina chain after its default-cost read;this wrapper duplicates no
// pre-use/used/OOS/log/metric logic. Only an already-Float Source cost is open.
I64 rule_use_stamina_explicit(EntityId self,F64 amount) {
    return rule_use_stamina_cost(self,amount);
}

F64 rule_character_base_stamina_regen(EntityId character) {
    // Source Null property access is Null;the zero payload belongs only to a
    // rejected run,exactly like the existing fixed Character scalar getters.
    if(!rule_character_require_scalar_result(character))return F64{0.0};
    return s.characters[character].base_stamina_regen;
}
