// Private Context Item->Float ledger;only the exact Rope Source nodes bind it.
F64 rule_rope_ledger_get(EntityId key,F64 fallback) {
    if(!rule_dict_ready())return F64{};
    const auto dict=rule_rope_ledger_ref();
    if(!rule_dict_ready())return F64{};
    return rule_dict_value(dicts::get_or(dict,key,fallback));
}
F64 rule_rope_ledger_add(EntityId key,F64 amount) {
    if(!rule_dict_ready())return F64{};
    const auto dict=rule_rope_ledger_ref();
    if(!rule_dict_ready())return F64{};
    const auto old=dicts::lookup(dict,key);
    if(!old&&old.status!=dicts::Status::missing_key){rule_dict_status(old.status);return F64{};}
    // Missing dictAdd base is Source Int0;present cells are actual Floats.
    // Materialize even when the Source ExprStmt discards this return value.
    const volatile F64 value=old?numeric::add(old.value,amount):numeric::add(I64{0},amount);
    rule_dict_status(dicts::set(dict,key,F64(value)));
    return value;
}
F64 rule_rope_ledger_sub(EntityId key,F64 amount) {
    if(!rule_dict_ready())return F64{};
    const auto dict=rule_rope_ledger_ref();
    if(!rule_dict_ready())return F64{};
    const auto old=dicts::lookup(dict,key);
    if(!old&&old.status!=dicts::Status::missing_key){rule_dict_status(old.status);return F64{};}
    const volatile F64 value=old?numeric::sub(old.value,amount):numeric::sub(I64{0},amount);
    if(numeric::le(F64(value),I64{0})) (void)rule_dict_value(dicts::erase(dict,key));
    else rule_dict_status(dicts::set(dict,key,F64(value)));
    // Frozen sf_dictSub returns the Float directly;no annotated Int cast.
    return value;
}
