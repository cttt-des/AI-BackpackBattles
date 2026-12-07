// Optional source-bound common trait fragment;include INSIDE Runtime after
// descriptor_atoms.inc. No cached leaf flags,reflection or runtime tag cast.

bool rule_trait_require_item(EntityId item) {
    if(item!=no_entity)return true;
    // Source Null method call returns Null,not Boolfalse/Int0. These fixed
    // getter result domains reject actual Null;no forged-ID scan is added.
    stop(Domain::unsupported,805);return false;
}

bool rule_trait_descriptor_is_neutral(DescriptorRef descriptor) {
    return rule_descriptor_scalar<&catalog::ItemMetadata::classes>(descriptor,I64{0})==I64{127};
}
bool rule_trait_descriptor_is_ranged_weapon(DescriptorRef descriptor) {
    if(descriptor.is_null()) {stop(Domain::unsupported,806);return false;}
    if(!descriptor.full)return false; // new().fromDict(name/identifier):types=[]
    const auto& meta=catalog::item_meta(static_cast<catalog::ItemKind>(descriptor.key));
    return meta.has_type(20)&&meta.is_weapon;
}

bool rule_trait_base_can_modify_chance(EntityId self) const {
    // CoreItem.getBaseChance is descriptor.chance,not modified getChance().
    return numeric::gt(s.meta(self).chance,I64{0});
}
bool rule_trait_base_has_inventory_duration(EntityId self) const {
    // This is the BASE Item body. The catalog's derived query flag is false
    // for ElephantRune and cannot stand in for a source .super call.
    return catalog::has_param_group(static_cast<catalog::ItemKind>(s.item(self).descriptor_kind),catalog::ParamGroup::dur);
}
bool rule_trait_base_is_neutral(EntityId self) {
    return rule_trait_descriptor_is_neutral(rule_item_descriptor(self));
}
I64 rule_trait_base_gains_buffs(EntityId self) const {
    return I64(s.meta(self).gained_stacks)&I64{254};
}
I64 rule_trait_base_uses_buffs(EntityId self) const {
    return I64(s.meta(self).used_stacks)&I64{254};
}
I64 rule_trait_base_inflicts_debuffs(EntityId self) const {
    return I64(s.meta(self).gained_stacks)&I64{1792};
}

bool rule_trait_can_modify_chance(EntityId item) {
    if(!rule_trait_require_item(item))return false;
    return generated::dispatch_canModifyChance<Runtime>[s.item(item).item_id](*this,item);
}
bool rule_trait_has_inventory_duration(EntityId item) {
    if(!rule_trait_require_item(item))return false;
    return generated::dispatch_hasInventoryDuration<Runtime>[s.item(item).item_id](*this,item);
}
bool rule_trait_is_neutral(EntityId item) {
    if(!rule_trait_require_item(item))return false;
    return generated::dispatch_isNeutral<Runtime>[s.item(item).item_id](*this,item);
}
I64 rule_trait_gains_buffs(EntityId item) {
    if(!rule_trait_require_item(item))return I64{0};
    // MagicRing's raw Int field is LIVE. Never substitute readonly catalog
    // gained_stacks or convert its mask to Bool based on the GD annotation.
    return generated::dispatch_gainsBuffs<Runtime>[s.item(item).item_id](*this,item);
}
I64 rule_trait_uses_buffs(EntityId item) {
    if(!rule_trait_require_item(item))return I64{0};
    return generated::dispatch_usesBuffs<Runtime>[s.item(item).item_id](*this,item);
}
I64 rule_trait_inflicts_debuffs(EntityId item) {
    if(!rule_trait_require_item(item))return I64{0};
    return generated::dispatch_inflictsDebuffs<Runtime>[s.item(item).item_id](*this,item);
}
bool rule_trait_is_battle_rage_item(EntityId item) {
    if(!rule_trait_require_item(item))return false;
    // BadgerRune returns its actual GemMode==Armor,not the descriptor flag.
    return generated::dispatch_isBattleRageItem<Runtime>[s.item(item).item_id](*this,item);
}

void rule_trait_repeat_combat_start(EntityId item) {
    if(item==no_entity)return; // source void call on Null
    const auto kind=s.item(item).item_id;
    // EXACT common repeat body:onPre,behavior(onCombatStart),onPost. Calling
    // full preCombatStart/combatStart/postCombatStart would recurse gems,
    // reroll/reset cooldown and/or apply hasStartofBattle gates not in source.
    generated::dispatch_onPreCombatStart<Runtime>[kind](*this,item);
    if(const auto fn=generated::dispatch_onCombatStart<Runtime>[kind])fn(*this,item);
    generated::dispatch_onPostCombatStart<Runtime>[kind](*this,item);
}
