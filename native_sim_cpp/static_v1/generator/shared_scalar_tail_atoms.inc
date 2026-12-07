// Source-bound bridges to existing state; no new storage or reset work.
I64 rule_roll_double_attack_effect(EntityId self) {
    return numeric::as_int(rule_core_rng_flip(CoreRngRef{},s.item(self).double_attack_effect_chance));
}

template<class N> void rule_give_double_activation_chance(EntityId receiver,N chance) {
    if(receiver==no_entity)return; // Source Null method call does not enter body.
    auto& value=s.item(receiver).double_activation_chance;
    value=numeric::as_float(numeric::add(value,numeric::div(chance,F64{100.0})));
}

template<class N> void rule_character_give_unhealing(EntityId receiver,N amount) {
    if(receiver==no_entity)return;
    const F64 coerced=numeric::as_float(amount); // annotated argument, before add
    auto& value=s.characters[receiver].unhealing_amount;
    value=numeric::as_float(numeric::add(value,coerced));
    // snapshotCharacterStat(Unhealing) is the frozen empty NativeHook.
}

template<class N> void rule_character_change_buff_protection(EntityId receiver,N chance) {
    if(receiver==no_entity)return;
    // CoreConst.getBuffs(): Lucky through Heat, in Source order.
    for(unsigned type=101;type<=107;++type) {
        auto& value=s.characters[receiver].buff[type-100].cleanse_protection_chance_percent;
        value=numeric::as_float(numeric::add(value,chance));
    }
}

void rule_item_change_amplification_all_debuffs(EntityId receiver,F64 chance) {
    if(receiver==no_entity)return;
    for(unsigned type=108;type<=110;++type)
        rule_item_single_amplification(receiver,I64(type),chance);
}

bool rule_descriptor_is_melee_weapon(DescriptorRef descriptor) {
    if(descriptor.is_null()) {stop(Domain::unsupported,1072);return false;}
    if(!descriptor.full)return false; // named placeholder: types=[]
    const auto& meta=catalog::item_meta(static_cast<catalog::ItemKind>(descriptor.key));
    return meta.has_type(19)&&meta.is_weapon;
}

void rule_source_unset_flag(DamageId source,I64 flag) {
    if(source==no_damage)return;
    // All source flag writers create only the six low flag bits. An arbitrary
    // I64 mask may clear them, but must never alias a low flag through a cast.
    auto& row=rule_source_handle_state_assume_valid_nonnull(source);
    row.flags=static_cast<std::uint32_t>(std::uint64_t(row.flags)&~std::uint64_t(flag));
}

template<class N> void rule_character_change_effect_damage_factor(EntityId target,N amount) {
    if(target==no_entity)return;
    auto& c=s.characters[target];
    c.typed_damage_factors[2]=numeric::as_float(numeric::add(c.typed_damage_factors[2],amount));
    c.typed_damage_factors[98]=numeric::as_float(numeric::add(c.typed_damage_factors[98],amount));
    // The remaining Source loop reads source types/character identity only,
    // forwarding to installed empty tooltip/Character NativeHooks. These
    // sealed getters consume no FP/RNG and do not mutate or dispatch effects.
}

template<class N> void rule_character_change_all_debuff_reflect(EntityId target,N amount) {
    if(target==no_entity)return;
    for(unsigned type=108;type<=110;++type) {
        auto& value=s.characters[target].buff[type-100].reflect_chance_percent;
        value=numeric::as_float(numeric::add(value,amount));
    }
}

template<class N> void rule_give_crit_tokens(EntityId self,N amount) {
    const auto target=rule_character(self);
    rule_character_add_int<&battle::CharacterState::crit_tokens>(target,amount);
}

template<std::int32_t Type,class N> EventId rule_character_lose_stack(EntityId target,N amount,
        EntityId item=no_entity,EventId parent=no_event) {
    static_assert(Type==104||Type==106);
    if(target==no_entity)return no_event;
    const I64 count=numeric::as_int(amount); // Character.loseStacks Int parameter
    const auto result=stacks.lose(*this,static_cast<std::uint8_t>(target),Type,count,item,parent,false);
    if(!result)stop(Domain::buff,unsigned(result.status),item);
    return result.event;
}

InventoryRef rule_character_inventory_ref(EntityId target) const noexcept {
    // CoreCharacter._init creates one Grid and assigns both spelling aliases.
    return {target==no_entity?I64{-1}:I64(target)};
}

bool rule_external_is_cooldown_active(EntityId item) {
    if(!rule_trait_require_item(item))return false;
    return s.item(item).cooldown_active;
}

bool rule_external_is_gem(EntityId item) {
    if(!rule_trait_require_item(item))return false;
    return generated::dispatch_isGem<Runtime>[s.item(item).item_id](*this,item);
}

F64 rule_external_get_modified_cooldown(EntityId item) {
    if(!rule_trait_require_item(item))return F64{0.0};
    // Source evaluates the actual getCooldown override before getSpeed.
    const F64 cooldown=rule_get_cooldown(item);
    const F64 speed=rule_cooldown_more_advance_speed(item);
    return numeric::as_float(numeric::div(cooldown,speed));
}
