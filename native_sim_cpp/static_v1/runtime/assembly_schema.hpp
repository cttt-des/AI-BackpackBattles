#pragma once
// Diagnostic projection ABI only. No simulator object, allocation or FP work.
#include <cstddef>
#include <cstdint>
#include <type_traits>

// Third argument is the existing typed candidate member. These macros are also
// the exact Source/candidate field map; they do not enumerate private objects.
#define STATIC_ASSEMBLY_CHARACTER_FIELDS(X) \
 X(CharPlayerId,playerId,id) X(CharDead,isDead,is_dead) \
 X(CharMaxHealth,maxHealth,max_health) X(CharHealth,curHealth,cur_health) \
 X(CharTemporaryHealth,temporaryMaxHealth,temp_max_health) \
 X(CharTemporaryHealthGain,temporaryMaxHealthGain,temp_max_health_gain) \
 X(CharBaseMaxStamina,baseMaxStamina,base_max_stamina) \
 X(CharMaxStamina,maxStamina,max_stamina) X(CharStamina,curStamina,cur_stamina) \
 X(CharTemporaryStamina,temporaryMaxStamina,temp_max_stamina) \
 X(CharBaseRegen,baseStaminaRegen,base_stamina_regen) X(CharRegen,staminaRegen,stamina_regen) \
 X(CharOverflow,allowStaminaOverflow,allow_stamina_overflow) \
 X(CharStaminaQueued,staminaUpdateQueued,stamina_update_queued) \
 X(CharDamageResistance,damageResistance,damage_resistance) \
 X(CharDamageReduction,damageReduction,damage_reduction) X(CharInvulnerable,invulnerable,invulnerable) \
 X(CharDodge,dodgeStacks,dodge_stacks) X(CharCritResistance,critResistance,crit_resistance) \
 X(CharCritResistStacks,critResistStacks,crit_resist_stacks) X(CharCritTokens,critTokens,crit_tokens) \
 X(CharStunResistance,stunResistance,stun_resistance) X(CharUnhealing,unhealingAmount,unhealing_amount) \
 X(CharHealingEfficiency,healingEfficiency,healing_efficiency) X(CharCritTokensUsed,critTokensUsed,crit_tokens_used) \
 X(CharDebuffResist,debuffResistStacks,debuff_resist_stacks) X(CharDebuffReflect,debuffReflectStacks,debuff_reflect_stacks) \
 X(CharBuffProtect,buffProtectStacks,buff_protect_stacks) X(CharBonusFatigue,bonusFatigueDamage,bonus_fatigue_damage) \
 X(CharEmpower,empowerDamage,empower_damage) X(CharBlinding,blindingLightActive,blinding_light_active) \
 X(CharStunned,stunnedDuration,stunned_duration) X(CharTickCounter,tickCounter,tick_counter) \
 X(CharMeleeSpikes,meleeSpikesLimit,melee_spikes_limit) X(CharRangedSpikes,rangedSpikesLimit,ranged_spikes_limit) \
 X(CharEffectSpikes,effectSpikesLimit,effect_spikes_limit) X(CharMeleeVampirism,meleeVampirismLimit,melee_vampirism_limit) \
 X(CharRangedVampirism,rangedVampirismLimit,ranged_vampirism_limit) X(CharRageBonus,battleRageBonusDur,battle_rage_bonus_duration)

#define STATIC_ASSEMBLY_ITEM_FIELDS(X) \
 X(ItemPlaced,placed,placed) X(ItemOwner,ownerType,owner_type) X(ItemPlacedByPlayer,placedByPlayer,placed_by_player) \
 X(ItemSpeed,speedScale,speed_scale) X(ItemBonusMax,bonusMaxDam,bonus_max_damage) X(ItemBonusMin,bonusMinDam,bonus_min_damage) \
 X(ItemRemovable,removableDam,removable_damage) X(ItemDamageFactor,bonusDamageFactor,bonus_damage_factor) \
 X(ItemStaminaFactor,staminaFactor,stamina_factor) X(ItemCritChance,critChancePercent,crit_chance_percent) \
 X(ItemCritTokens,critTokens,crit_tokens) X(ItemCritSeverity,critSeverity,crit_severity) \
 X(ItemChanceMult,bonusChancePercent_mult,bonus_chance_mult) \
 X(ItemChanceAdd1,bonusChancePercent_additive1,bonus_chance_additive1) \
 X(ItemChanceAdd2,bonusChancePercent_additive2,bonus_chance_additive2) \
 X(ItemAccuracy,bonusAccuracy,bonus_accuracy) X(ItemDoubleActivation,doubleActivationChance,double_activation_chance) \
 X(ItemDoubleAttack,doubleAttackEffectChance,double_attack_effect_chance) X(ItemCharges,numCharges,num_charges) \
 X(ItemBaseCooldown,baseCooldownOverride,base_cooldown_override) X(ItemTriggerTime,triggerTime,trigger_time) \
 X(ItemIterationCooldown,iterationCooldown,iteration_cooldown) X(ItemConsumed,consumed,consumed) \
 X(ItemFace,faceDirection,face_direction) X(ItemRotation,rotation,rotation)

#define STATIC_ASSEMBLY_BUFF_FIELDS(X) \
 X(BuffType,type,type) X(BuffCurrent,current,amount) X(BuffPermanent,permanentStacks,permanent_stacks) \
 X(BuffResistChance,resistChancePercent,resist_chance_percent) X(BuffResistStacks,resistStacks,resist_stacks) \
 X(BuffReflectChance,reflectChancePercent,reflect_chance_percent) \
 X(BuffCleanseProtection,cleanseProtectionChancePercent,cleanse_protection_chance_percent) \
 X(BuffMax,MAX_STACKS,max_stacks) X(BuffNextTemporary,nextTemporaryTimeout,next_timeout) \
 X(BuffTimerLeft,_timer_left,time_left) X(BuffTimerActive,_timer_active,active) \
 X(BuffTimerWait,_timer_wait,wait_time) X(BuffTimerFirst,_timer_first_pass,timer_first_pass) \
 X(BuffTimerMember,_timer_member_epoch,timer_member_epoch)

namespace static_v1::assembly {
inline constexpr std::uint32_t version=1, expected_phase_mask=7;
enum class Phase : std::uint32_t { post_assembly=1,post_replay_injection=2,post_prepare=3 };
enum class Domain : std::int32_t { none,character,top,gem,descriptor,inventory,buff };
struct Identity { std::int32_t domain,side,top,slot; };
inline constexpr Identity none(){return {0,-1,-1,-1};}
inline constexpr Identity character(std::int32_t side){return {1,side,-1,-1};}
inline constexpr Identity item(std::int32_t side,std::int32_t top,std::int32_t slot=-1){return {slot<0?2:3,side,top,slot};}
inline constexpr Identity descriptor(std::int32_t wire){return {4,-1,wire,-1};}
inline constexpr Identity inventory(std::int32_t side){return {5,side,-1,-1};}
inline constexpr Identity buff(std::int32_t side,std::int32_t type){return {6,side,type,-1};}
// Same numeric Kind values as frozen GdVal. No pointer payload is serialized.
enum class Kind : std::uint32_t { Null=0,Bool=1,Int=2,Float=3,Vec2=4,Str=6,Arr=7,Dict=8,Obj=9 };
struct Value {
    std::uint32_t kind,flags;
    std::uint64_t payload[2];
    Identity identity;
    std::uint64_t reserved;
};
enum class Field : std::uint32_t {
    Invalid,
#define STATIC_ASSEMBLY_ENUM(name,source,candidate) name,
    STATIC_ASSEMBLY_CHARACTER_FIELDS(STATIC_ASSEMBLY_ENUM)
    STATIC_ASSEMBLY_ITEM_FIELDS(STATIC_ASSEMBLY_ENUM)
    STATIC_ASSEMBLY_BUFF_FIELDS(STATIC_ASSEMBLY_ENUM)
#undef STATIC_ASSEMBLY_ENUM
    CharOpponent,CharInventory,CharInvulnerabilityItem,CharAutoRageItem,
    BuffOrder,BuffCharacter,BuffTemporary,BuffTemporaryAmount,BuffTemporaryTimeout,BuffTemporaryItem,
    ItemDescriptor,ItemCharacter,ItemInventory,ItemGemHost,ItemGems,
    ItemOccupied,ItemCollision,ItemAffectedCells,ItemCurrentAffected,ItemCachedAffected,
    ItemBagInside,ItemBagAffectedInside,ItemBuffPower,ItemBuffAmplification,
    Count
};
struct Row {
    std::uint32_t phase,field;
    Identity owner;
    std::int32_t index,subindex;
    Value key,value;
};
// Containers: root index/subindex=-1 has Kind+len. An array element has index
// i/subindex=-1. Dict entry index preserves actual insertion order; key is raw
// Int and value is Arr+len; its child uses the same index and subindex j.
// ItemCurrentAffected is explicitly an ordered keys() projection:Source inner
// Dict<Item,bool> becomes Arr<Item> without calling keys()/allocating a GdArr.
// Its outer color Dict retains actual insertion order. Other fields retain Kind.
// Buff owner=(buff,side,rawtype,-1); temporary elements use index i.
// ItemBuffPower/Amplification are default-aware exact Int-key projections100..
// 110 (Float1/Float0 on absent key),not raw Dict layout/presence equivalence.
// Excluded: paramMult/Add raw dictionaries,effective getP_m arithmetic,private
// generated leaf state,adapter RNG state,timer callback objects,UI fields.
enum Status : std::uint32_t {
    unsupported_kind=1,unknown_object=2,invalid_shape=4,allocation_failure=8,
    observer_changed_mxcsr=16,duplicate_phase=32,capacity=64,invalid_registration=128
};
static_assert(sizeof(Identity)==16&&sizeof(Value)==48&&sizeof(Row)==128);
static_assert(offsetof(Row,key)==32&&offsetof(Row,value)==80);
static_assert(std::is_trivially_copyable_v<Row>&&std::is_standard_layout_v<Row>);
} // namespace static_v1::assembly
