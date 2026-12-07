// Ported common source: frozen stage0/item_rules.hpp; new layout/rule admission is separately gated.
#pragma once
// Selected run1519_r11 rule bodies. No runtime object, Variant or dictionary.
// Reference: v0.6.3/3539, versions/1.1.10/gen/shards. The host owns common
// character/buff/damage/event/frame mechanics. This header never calls the
// dynamic simulator or supplies a fallback for an unimplemented path.
// Compile with -ffp-contract=off and the finite-number Stage 0 contract.
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <initializer_list>
#include <limits>
#include <span>
#include <type_traits>

namespace static_v1::item_rules {

using EntityId = std::uint16_t;
using EventId = std::int32_t;
using DamageId = std::int32_t;
inline constexpr EntityId no_entity = 65535;
inline constexpr EventId no_event = -1;
inline constexpr DamageId no_damage = -1;

// These are frozen runtime IDs, not positions in an alphabetic table.
enum class Kind : std::int32_t {
    Fortune = 10, Wild = 14, Blueberries = 51, Sapphire = 94,
    CustomerCard = 119, DeathScythe = 128, Djinn = 135, FannyPack = 168,
    FlyAgaric = 186, GoldArmor = 204, KingGoobert = 245, LeatherBag = 251,
    Piggybank = 319, Snake = 407, StaminaSack = 435, StorageCoffin = 448,
    TimeMelting = 473, Toad = 475, Whetstone = 499,
};
inline constexpr std::array<Kind, 19> selected_kinds = {
    Kind::Fortune, Kind::Wild, Kind::Blueberries, Kind::Sapphire,
    Kind::CustomerCard, Kind::DeathScythe, Kind::Djinn, Kind::FannyPack,
    Kind::FlyAgaric, Kind::GoldArmor, Kind::KingGoobert, Kind::LeatherBag,
    Kind::Piggybank, Kind::Snake, Kind::StaminaSack, Kind::StorageCoffin,
    Kind::TimeMelting, Kind::Toad, Kind::Whetstone,
};
constexpr bool known(Kind kind) {
    for (auto value : selected_kinds) if (value == kind) return true;
    return false;
}

// CoreConst.EventType, distinct from the CoreConst.Stack bit mask.
enum class Buff : std::uint16_t {
    Block = 100, Lucky = 101, Regeneration = 102, Vampirism = 103,
    Spikes = 104, Mana = 105, Empower = 106, Heat = 107,
    Poison = 108, Blind = 109, Cold = 110,
};
enum class Type : std::uint8_t { Bag = 0, Food = 2, Pet = 3, Weapon = 4, Holy = 22 };
enum class Signal : std::uint8_t {
    Activated, PreDealDamageLate, Attacked, BlockChanged, LuckyChanged,
    RegenerationChanged, VampirismChanged, SpikesChanged, ManaChanged,
    EmpowerChanged, HeatChanged, PoisonChanged, Damaged, Healed,
};
enum class Callback : std::uint8_t {
    CoffinActivated, GoobertActivated, ToadBuffChanged, ScythePoisonChanged,
    SnakeLuckyChanged, DjinnCheck, SapphirePreAttack, SapphireAttack,
    SapphireManaChanged, KingBuffEnded,
};
enum class Error : std::uint8_t {
    UnknownKind, InvalidCallback, UnsupportedCooldown, InvalidThreshold,
    IdentityCapacity, IntegerDomain, NonFinite, MissingDamage,
    UnsupportedBagtacular, EmptyMostBuffs, InvalidRandomIndex,
};
enum class GemMode : std::uint8_t { Weapon, Armor, Inventory, Inactive };
enum class CrownState : std::uint8_t { Inactive, Active, Used };
enum class Param : std::uint8_t { Heal, MaxHealth, InvulnerabilityDuration };

struct Notification {
    EventId event = no_event;       // Actual triggering event, never inferred parent.
    EntityId origin = no_entity;   // event.getOrigin(), not the signal emitter.
    double amount = 0;
    DamageId damage = no_damage;
};

struct RuleState {
    // Cached subclass _readyInit fields, with explicit per-kind use below.
    double cached[8]{};
    std::int64_t gained_buffs = 0, used_buffs = 0, activations = 0;
    std::int64_t invulnerability_charges = 0;
    bool crit_bonus_active = false, spectral = false, djinn_activated = false;
    CrownState crown = CrownState::Inactive;
    EntityId affected_weapon = no_entity;
    // Toad creates an identity dictionary in onPrepare. Subsequent geometry
    // changes do not change this membership; duplicates collapse by identity.
    std::array<EntityId, 64> affected_identity{};
    std::uint16_t identity_count = 0;
    // Sapphire armor counter starts as Int. Its callbacks receive stack deltas
    // as Int in the selected runtime; keep integer division and modulo.
    std::int64_t mana_counter = 0;
    double gem_power = 1.0;
    // Legacy-only parameter groups. Actual active RuleState construction
    // initializes them;generated battles do not create this storage at all.
    // Keep these AFTER ready fields so ready preserves existing modifiers.
    double param_mult[12]{1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0};
    double param_add[12]{};
};
static_assert(std::is_standard_layout_v<RuleState> && std::is_trivially_copyable_v<RuleState>);
inline void reset_ready_state(RuleState& state) noexcept {
    // The original ready assignment reset only these subclass fields. Moving
    // modifiers out of ItemState must not make ready reset their values too.
    const RuleState defaults{};
    std::memcpy(&state,&defaults,offsetof(RuleState,param_mult));
}

// Host interface (all common mechanics must preserve synchronous dispatch):
//   Kind kind(id); RuleState& rule(id); double p(id, zero_based_index);
//   double modified_param(id, Param); double chance(id), block(id),
//          double_activation_chance(id), buff(side,Buff), health(side);
//   int char_side(id), opposite(side), owner_type(id); EntityId character(side),
//       socket_host(id); GemMode gem_mode(id);
//   span<EntityId> affected(id), inside(id), inventory(side), gems(id);
//   bool has_type(id,Type), can_activate(id), can_be_empowered(id),
//        has_inventory_duration(id), has_start_of_battle(id), has_cooldown(id),
//        gains_poison(id), gains_buffs(id), uses_buffs(id), has_bagtacular(side);
//   double base_chance(id); bool roll_chance(id), flip(probability);
//   size_t random_index(count); // CoreRng.randi_range, ALSO when count == 1.
//   void connect(emitter,Signal,receiver,Callback), fail(Error,id);
//   gain(id,Buff,amount,parent), use(id,Buff,amount,parent);
//      gain dispatches friendly buffs/enemy debuffs with original buff power.
//   gain_mana_capped(id,amount,cap,parent) -> double overflow;
//   gain_block(id,amount,can_trigger_effects,parent) preserves giveBlock's
//       SECOND bool parameter (it is not a parent event parameter).
//   heal(id,amount,parent), change_max_health(id,amount,parent),
//   lose_health(id,amount,parent), change_buff_protect(side,amount),
//   bool vulnerable(side), check_mana(id,amount);
//   make_invulnerable(id,duration,parent)->EventId;
//   create_item_timer(id,Callback), start_item_timer(id,duration), stop_item_timer(id);
//   add_speed(id,amount), add_bonus_chance(id,amount), add_bonus_damage(id,amount),
//       add_bonus_chance changes bonusChancePercent_mult, not an additive chance.
//   give_buff_power(id,Buff,amount), change_crit_chance_percent(id,amount),
//   change_protection_chance(side,Buff,amount), change_spikes_limit(side,ranged,amount),
//   modify_duration(id,amount), recalculate_stamina_later(side);
//   activate(id) / consume(id) own activation limits, logging, live listeners,
//      sounds/animation RNG. Neither derives event parent from callback stack.
//   mini_activate(id), deactivate_cooldown(id), show_cooldown(id,ratio,trigger),
//   snapshot_state(id,int32,with_next_event), snapshot_cooldown(id,parent),
//   set_trigger_time(id,amount), set_iteration_cooldown(id,amount);
//   cleanse_random_debuffs(id,count,parent), debuff_stacks(side);
//   begin_delayed_logging(), log_damage_buff(id,target,amount,parent), flush_logging();
//   weapon_attack(id,parent) includes useStamina -> attack -> activate(result),
//      including insufficient/stunned paths (no activation on failed stamina).
//   damage_has_hit(DamageId), make_spectral(DamageId);
//   sound_range(from,to) uses CoreRng randf_range, preserving FP32 steps.
// The host must reject non-finite inputs/intermediates under the current domain
// contract, and enforce its own fixed capacities. No silent truncation is valid.

template<class Host> bool finite(Host& h, EntityId id, double value) {
    if (!std::isfinite(value)) { h.fail(Error::NonFinite, id); return false; }
    return true;
}
template<class Host> bool to_integer(Host& h, EntityId id, double value, std::int64_t& out) {
    if (!finite(h, id, value)) return false;
    // INT64_MAX rounds to 2^63 as double; using <= INT64_MAX would be wrong.
    if (value < -0x1p63 || value >= 0x1p63) {
        h.fail(Error::IntegerDomain, id); return false;
    }
    out = static_cast<std::int64_t>(value); return true;
}
template<class Host> bool add_integer(Host& h, EntityId id, std::int64_t& value, std::int64_t delta) {
    if ((delta > 0 && value > std::numeric_limits<std::int64_t>::max() - delta) ||
        (delta < 0 && value < std::numeric_limits<std::int64_t>::min() - delta)) {
        h.fail(Error::IntegerDomain, id); return false;
    }
    value += delta; return true;
}
inline double minimum(double a, double b) { return a < b ? a : b; }
inline bool identity_contains(const RuleState& r, EntityId id) {
    for (std::uint16_t i = 0; i < r.identity_count; ++i)
        if (r.affected_identity[i] == id) return true;
    return false;
}

// Predicate overrides used by the geometric placement pass. Affected lists
// themselves remain the host's ordered geometry result, not sorted IDs.
template<class Host> bool can_affect(Host& h, EntityId source, EntityId target) {
    switch (h.kind(source)) {
        case Kind::Fortune: return h.kind(target) != Kind::Sapphire && h.base_chance(target) > 0;
        case Kind::Wild: case Kind::Snake: return h.has_type(target, Type::Pet);
        case Kind::Blueberries: case Kind::FlyAgaric:
            return h.has_type(target, Type::Food) && h.kind(target) != h.kind(source);
        case Kind::DeathScythe: return h.gains_poison(target);
        case Kind::Djinn: case Kind::Whetstone: return h.can_be_empowered(target);
        case Kind::GoldArmor: return h.has_type(target, Type::Holy);
        case Kind::KingGoobert: return h.can_activate(target);
        case Kind::Piggybank: return h.has_start_of_battle(target);
        case Kind::TimeMelting: return h.has_inventory_duration(target);
        case Kind::Toad: return h.gains_buffs(target) || h.uses_buffs(target);
        case Kind::CustomerCard: case Kind::LeatherBag: case Kind::StaminaSack:
        case Kind::FannyPack: case Kind::StorageCoffin: case Kind::Sapphire: return false;
    }
    h.fail(Error::UnknownKind, source); return false;
}
template<class Host> bool can_apply_bag_effect(Host& h, EntityId bag, EntityId target) {
    switch (h.kind(bag)) {
        case Kind::FannyPack: return h.has_cooldown(target) && !h.has_type(target, Type::Bag);
        case Kind::StorageCoffin: return h.can_activate(target) && !h.has_type(target, Type::Bag);
        case Kind::LeatherBag: case Kind::StaminaSack: return false;
        default: h.fail(Error::UnknownKind, bag); return false;
    }
}
constexpr int priority(Kind kind) {
    return kind == Kind::Fortune ? 1005 : kind == Kind::TimeMelting ? 1100 : 0;
}

// Invoke AFTER the common Item/Weapon/Gem _readyInit at its source-defined point.
// Named-parameter values below are p[] indices verified against the frozen
// runtime descriptors, not invented default values.
template<class Host> void ready(Host& h, EntityId id) {
    auto& r = h.rule(id);
    reset_ready_state(r);
    const auto k = h.kind(id);
    if (!known(k)) { h.fail(Error::UnknownKind, id); return; }
    for (unsigned n = 0; n < 8; ++n) {
        r.cached[n] = h.p(id, n);
        if (!finite(h, id, r.cached[n])) return;
    }
    if (k == Kind::FannyPack) r.cached[0] = r.cached[0] / 100.0;
    if (k == Kind::TimeMelting) r.cached[1] = r.cached[1] / 100.0;
    if (k == Kind::GoldArmor) r.cached[4] = r.cached[4] / 100.0;
    const auto cache_integer = [&](unsigned n) {
        std::int64_t value;
        if (!to_integer(h, id, r.cached[n], value)) return false;
        r.cached[n] = static_cast<double>(value); return true;
    };
    if (k == Kind::Fortune && !cache_integer(1)) return;
    if (k == Kind::DeathScythe && !cache_integer(0)) return;
    if (k == Kind::Sapphire && !cache_integer(1)) return;
    if (k == Kind::TimeMelting && !cache_integer(0)) return;
    if (k == Kind::GoldArmor)
        for (auto n : {0u, 1u, 2u}) if (!cache_integer(n)) return;
    if (k == Kind::Toad) {
        // gained, used, luck, mana, luck2, mana2 are cached Int fields.
        for (auto n : {0u, 2u, 3u, 4u, 5u, 6u}) {
            std::int64_t value;
            if (!to_integer(h, id, r.cached[n], value)) return;
            r.cached[n] = static_cast<double>(value);
        }
        if (r.cached[0] <= 0 || r.cached[2] <= 0) h.fail(Error::InvalidThreshold, id);
    }
    if (k == Kind::Sapphire && r.cached[1] <= 0) h.fail(Error::InvalidThreshold, id);
    if (k == Kind::Djinn && (r.cached[0] <= 0 || r.cached[1] <= 0)) h.fail(Error::InvalidThreshold, id);
    if (k == Kind::KingGoobert) {
        if (r.cached[0] <= 0) { h.fail(Error::InvalidThreshold, id); return; }
        h.create_item_timer(id, Callback::KingBuffEnded); // separate from character invulnerability timer.
    }
}

template<class Host> void added_to_inventory(Host& h, EntityId id) {
    // Native StaminaSack.addToInventory checks effective owner == PlayerInventory.
    if (h.kind(id) == Kind::StaminaSack && h.owner_type(id) == 1)
        h.recalculate_stamina_later(h.char_side(id));
}
template<class Host> void removed_from_inventory(Host& h, EntityId id) {
    if (h.kind(id) == Kind::StaminaSack && h.owner_type(id) != 10)
        h.recalculate_stamina_later(h.char_side(id));
}

// Wrapper order: before_prepare -> common Item.prepare (cache affected lists,
// reset chance/damage adapters, prepare each gem, on_prepare) -> after_prepare.
// The host invokes those three hooks around its actual base implementation.
template<class Host> void before_prepare(Host& h, EntityId id) {
    if (h.kind(id) != Kind::KingGoobert) return;
    auto& r = h.rule(id);
    const double gem_bonus = h.p(id, 6) / 100.0;
    for (auto gem : h.gems(id)) if (gem != no_entity)
        h.rule(gem).gem_power = h.rule(gem).gem_power + gem_bonus;
    if (!to_integer(h, id, h.p(id, 5), r.invulnerability_charges)) return;
    r.crown = CrownState::Inactive;
    h.snapshot_state(id, 0, false);
    r.activations = 0;
    h.set_iteration_cooldown(id, r.cached[0]);
    h.set_trigger_time(id, r.cached[0]);
    h.snapshot_cooldown(id, no_event);
    // Goobert registers BEFORE common Item.prepare (which prepares the gems).
    for (auto item : h.affected(id))
        h.connect(item, Signal::Activated, id, Callback::GoobertActivated);
}

template<class Host> void on_prepare(Host& h, EntityId id) {
    auto& r = h.rule(id);
    const int side = h.char_side(id);
    const auto ch = h.character(side);
    switch (h.kind(id)) {
        case Kind::Fortune:
            for (auto item : h.affected(id)) h.add_bonus_chance(item, r.cached[0]);
            return;
        case Kind::Wild: {
            const double limit = h.p(id, 1) / 100.0;
            h.change_spikes_limit(side, true, limit);
            h.change_spikes_limit(side, false, limit);
            return;
        }
        case Kind::DeathScythe:
            r.crit_bonus_active = false; h.snapshot_state(id, 0, false);
            h.connect(h.character(h.opposite(side)), Signal::PoisonChanged, id, Callback::ScythePoisonChanged);
            for (auto item : h.affected(id)) h.give_buff_power(item, Buff::Poison, 1.0);
            return;
        case Kind::Djinn:
            r.djinn_activated = false; r.affected_weapon = no_entity;
            if (!h.affected(id).empty()) {
                r.affected_weapon = h.affected(id)[0];
                for (auto signal : {Signal::BlockChanged, Signal::SpikesChanged, Signal::ManaChanged,
                                    Signal::LuckyChanged, Signal::Damaged, Signal::Healed})
                    h.connect(ch, signal, id, Callback::DjinnCheck);
            }
            return;
        case Kind::GoldArmor:
            for (auto item : h.inventory(side)) if (h.has_type(item, Type::Weapon))
                h.add_speed(item, -r.cached[4]); // reduceSpeed is addSpeed(-amount).
            return;
        case Kind::Snake:
            h.connect(ch, Signal::LuckyChanged, id, Callback::SnakeLuckyChanged); return;
        case Kind::StaminaSack:
            // Bagtacular is outside the selected 19-kind domain, never silently ignore it.
            if (h.has_bagtacular(side)) h.fail(Error::UnsupportedBagtacular, id);
            return;
        case Kind::StorageCoffin:
            // The source subscribes ALL inside items here, not only canApplyEffect.
            for (auto item : h.inside(id)) h.connect(item, Signal::Activated, id, Callback::CoffinActivated);
            return;
        case Kind::TimeMelting:
            for (auto item : h.affected(id)) h.modify_duration(item, r.cached[1]);
            return;
        case Kind::Toad:
            r.identity_count = 0;
            for (auto item : h.affected(id)) {
                if (identity_contains(r, item)) continue;
                if (r.identity_count == r.affected_identity.size()) { h.fail(Error::IdentityCapacity, id); return; }
                r.affected_identity[r.identity_count++] = item;
            }
            // CoreConst.getBuffs is Lucky..Heat; Block is deliberately absent.
            for (auto signal : {Signal::LuckyChanged, Signal::RegenerationChanged, Signal::VampirismChanged,
                                Signal::SpikesChanged, Signal::ManaChanged, Signal::EmpowerChanged, Signal::HeatChanged})
                h.connect(ch, signal, id, Callback::ToadBuffChanged);
            r.gained_buffs = 0; r.used_buffs = 0;
            return;
        case Kind::Sapphire:
            switch (h.gem_mode(id)) {
                case GemMode::Weapon:
                    r.spectral = false;
                    h.connect(h.socket_host(id), Signal::PreDealDamageLate, id, Callback::SapphirePreAttack);
                    h.connect(h.socket_host(id), Signal::Attacked, id, Callback::SapphireAttack); return;
                case GemMode::Armor:
                    r.mana_counter = 0;
                    h.connect(ch, Signal::ManaChanged, id, Callback::SapphireManaChanged); return;
                case GemMode::Inventory: case GemMode::Inactive: return;
            }
            return;
        case Kind::Blueberries: case Kind::FlyAgaric: case Kind::FannyPack:
        case Kind::KingGoobert: case Kind::LeatherBag: case Kind::CustomerCard:
        case Kind::Piggybank: case Kind::Whetstone: return;
    }
    h.fail(Error::UnknownKind, id);
}
template<class Host> void after_prepare(Host& h, EntityId id) {
    if (h.kind(id) == Kind::Blueberries || h.kind(id) == Kind::FlyAgaric)
        h.add_speed(id, static_cast<double>(h.affected(id).size()) * 0.1);
}

template<class Host> void combat_start(Host& h, EntityId id) {
    auto& r = h.rule(id);
    const int side = h.char_side(id);
    switch (h.kind(id)) {
        case Kind::FannyPack: {
            if (h.has_bagtacular(side)) { h.fail(Error::UnsupportedBagtacular, id); return; }
            bool active = false;
            for (auto item : h.inside(id)) if (can_apply_bag_effect(h, id, item)) {
                h.add_speed(item, r.cached[0]); active = true;
            }
            if (active) h.activate(id); // Bag activation itself does not emit Activated.
            return;
        }
        case Kind::GoldArmor:
            h.gain(id, Buff::Regeneration, static_cast<double>(h.affected(id).size()) * r.cached[1], no_event);
            h.gain_block(id, h.block(id), true, no_event);
            h.activate(id); return;
        case Kind::Piggybank:
            h.change_max_health(id, h.modified_param(id, Param::MaxHealth) * static_cast<double>(h.affected(id).size()), no_event);
            h.consume(id); return;
        case Kind::Snake: {
            const double pets = static_cast<double>(h.affected(id).size());
            h.gain(id, Buff::Lucky, pets * r.cached[0], no_event);
            h.change_max_health(id, pets * h.modified_param(id, Param::MaxHealth), no_event);
            h.activate(id); return;
        }
        case Kind::TimeMelting:
            h.gain(id, Buff::Heat, r.cached[0], no_event); h.activate(id); return;
        case Kind::Whetstone:
            for (auto item : h.affected(id)) h.add_bonus_damage(item, r.cached[0]);
            h.activate(id); return;
        case Kind::Fortune: case Kind::Wild: case Kind::Blueberries: case Kind::Sapphire:
        case Kind::CustomerCard: case Kind::DeathScythe: case Kind::Djinn: case Kind::FlyAgaric:
        case Kind::KingGoobert: case Kind::LeatherBag: case Kind::StaminaSack:
        case Kind::StorageCoffin: case Kind::Toad: return;
    }
    h.fail(Error::UnknownKind, id);
}

template<class Host> void finish_consumable(Host& h, EntityId id) {
    h.deactivate_cooldown(id);
    h.show_cooldown(id, 0.0, true);
    h.consume(id);
}
template<class Host> void give_most_buffs(Host& h, EntityId id, double amount, EventId parent = no_event) {
    std::array<Buff, 7> choices{};
    std::size_t count = 0;
    double maximum = 0.0;
    for (unsigned n = 101; n <= 107; ++n) {
        const auto buff = static_cast<Buff>(n);
        const double stacks = h.buff(h.char_side(id), buff);
        if (!finite(h, id, stacks)) return;
        if (stacks == maximum) choices[count++] = buff;
        else if (stacks > maximum) { count = 1; choices[0] = buff; maximum = stacks; }
    }
    if (!count) { h.fail(Error::EmptyMostBuffs, id); return; }
    const auto selected = h.random_index(count); // Do not optimize away singleton draws.
    if (selected >= count) { h.fail(Error::InvalidRandomIndex, id); return; }
    h.gain(id, choices[selected], amount, parent);
}

template<class Host> void cooldown(Host& h, EntityId id) {
    auto& r = h.rule(id);
    const int side = h.char_side(id);
    switch (h.kind(id)) {
        case Kind::Fortune:
            give_most_buffs(h, id, r.cached[1]); finish_consumable(h, id); return;
        case Kind::Wild:
            h.gain(id, Buff::Spikes, h.p(id, 0), no_event);
            // Direct doCooldownEffect: no trigger/reset/stamina wrapper on pets.
            for (auto pet : h.affected(id)) cooldown(h, pet);
            finish_consumable(h, id); return;
        case Kind::Blueberries:
            if (h.gain_mana_capped(id, h.p(id, 0), h.p(id, 1), no_event) > 0)
                h.gain(id, Buff::Lucky, h.p(id, 2), no_event);
            h.activate(id); return;
        case Kind::DeathScythe:
            h.weapon_attack(id, no_event); return;
        case Kind::Djinn: {
            const double lucky = h.buff(side, Buff::Lucky);
            const double spikes = h.buff(side, Buff::Spikes);
            const double mana = h.buff(side, Buff::Mana);
            // Deliberate source tie-break: equal stacks select Mana.
            if (lucky < spikes) {
                if (lucky < mana) h.gain(id, Buff::Lucky, 1, no_event);
                else h.gain(id, Buff::Mana, 1, no_event);
            } else {
                if (spikes < mana) h.gain(id, Buff::Spikes, 1, no_event);
                else h.gain(id, Buff::Mana, 1, no_event);
            }
            h.activate(id); return;
        }
        case Kind::FlyAgaric:
            h.gain(id, Buff::Poison, h.p(id, 0), no_event); h.activate(id); return;
        case Kind::GoldArmor:
            h.cleanse_random_debuffs(id, r.cached[2], no_event);
            if (h.debuff_stacks(side) == 0) h.gain_block(id, r.cached[3], true, no_event);
            h.activate(id); return;
        case Kind::KingGoobert:
            h.change_buff_protect(side, r.cached[2]);
            h.heal(id, h.modified_param(id, Param::Heal), no_event);
            if (r.invulnerability_charges > 0 && h.vulnerable(side) && h.check_mana(id, r.cached[3])) {
                --r.invulnerability_charges;
                r.crown = CrownState::Active; h.snapshot_state(id, 1, true);
                const double duration = h.modified_param(id, Param::InvulnerabilityDuration);
                const auto event = h.make_invulnerable(id, duration, no_event);
                h.start_item_timer(id, duration);
                h.use(id, Buff::Mana, r.cached[3], event);
            }
            // Goobert.onItemActivated calls activate after this returns. Wild
            // calls this effect without an extra King activation.
            return;
        case Kind::Snake:
            h.gain(id, Buff::Poison, r.cached[1], no_event); h.activate(id); return;
        case Kind::Toad:
            h.gain(id, Buff::Lucky, r.cached[5], no_event);
            h.gain(id, Buff::Mana, r.cached[6], no_event);
            h.activate(id); return;
        case Kind::Sapphire:
            h.gain(id, Buff::Cold, h.p(id, 4), no_event); finish_consumable(h, id); return;
        default: h.fail(known(h.kind(id)) ? Error::UnsupportedCooldown : Error::UnknownKind, id); return;
    }
}

template<class Host> void goobert_activated(Host& h, EntityId id, EventId trigger) {
    auto& r = h.rule(id);
    if (!add_integer(h, id, r.activations, 1)) return;
    if (static_cast<double>(r.activations) == h.p(id, 0)) {
        r.activations = 0;
        cooldown(h, id); h.activate(id);
        const double chance = h.double_activation_chance(id);
        if (chance > 0 && h.flip(chance)) { cooldown(h, id); h.activate(id); }
        h.show_cooldown(id, static_cast<double>(r.activations) / r.cached[0], true);
    } else h.show_cooldown(id, static_cast<double>(r.activations) / r.cached[0], false);
    h.set_trigger_time(id, r.cached[0] - static_cast<double>(r.activations));
    h.snapshot_cooldown(id, trigger);
}

template<class Host> void toad_buff_changed(Host& h, EntityId id, const Notification& n) {
    auto& r = h.rule(id);
    if (!identity_contains(r, n.origin)) return;
    if (!finite(h, id, n.amount)) return;
    std::int64_t threshold, increment;
    if (n.amount > 0) {
        if (!to_integer(h, id, r.cached[0], threshold) || threshold <= 0) { h.fail(Error::InvalidThreshold, id); return; }
        // += Float is converted to Int AFTER addition in the generated source.
        if (!to_integer(h, id, static_cast<double>(r.gained_buffs) + n.amount, increment)) return;
        r.gained_buffs = increment;
        const auto ticks = r.gained_buffs / threshold;
        if (ticks > 0) {
            h.heal(id, static_cast<double>(ticks) * h.modified_param(id, Param::Heal), n.event);
            h.mini_activate(id);
            // Re-read after synchronous callbacks. Never write modulo early.
            r.gained_buffs %= threshold;
        }
    } else {
        if (!to_integer(h, id, r.cached[2], threshold) || threshold <= 0) { h.fail(Error::InvalidThreshold, id); return; }
        if (!to_integer(h, id, std::abs(n.amount), increment) || !add_integer(h, id, r.used_buffs, increment)) return;
        const auto ticks = r.used_buffs / threshold;
        if (ticks > 0) {
            h.gain(id, Buff::Lucky, static_cast<double>(ticks) * r.cached[3], n.event);
            h.gain(id, Buff::Mana, static_cast<double>(ticks) * r.cached[4], n.event);
            h.mini_activate(id);
            r.used_buffs %= threshold;
        }
    }
}

template<class Host> void djinn_check(Host& h, EntityId id, const Notification& n) {
    auto& r = h.rule(id);
    if (r.djinn_activated) return;
    const int side = h.char_side(id);
    const double stacks = r.cached[0], hp = r.cached[1];
    double progress = 0.0;
    progress = progress + minimum(h.buff(side, Buff::Block), stacks) / stacks;
    progress = progress + minimum(h.buff(side, Buff::Spikes), stacks) / stacks;
    progress = progress + minimum(h.buff(side, Buff::Mana), stacks) / stacks;
    progress = progress + minimum(h.buff(side, Buff::Lucky), stacks) / stacks;
    progress = progress + minimum(h.health(side) - 1.0, hp) / hp;
    progress = progress / 5.0;
    if (!finite(h, id, progress)) return;
    if (n.amount > 0 && progress >= 0.9999) {
        if (r.affected_weapon == no_entity) { h.fail(Error::InvalidCallback, id); return; }
        r.djinn_activated = true; // BEFORE all synchronous use callbacks.
        h.begin_delayed_logging();
        h.use(id, Buff::Block, stacks, n.event);
        h.use(id, Buff::Spikes, stacks, n.event);
        h.use(id, Buff::Mana, stacks, n.event);
        h.use(id, Buff::Lucky, stacks, n.event);
        h.lose_health(id, hp, n.event);
        const double bonus = h.p(id, 2);
        h.add_bonus_damage(r.affected_weapon, bonus);
        h.log_damage_buff(id, r.affected_weapon, bonus, n.event);
        h.flush_logging();
        h.activate(id); // root activation, not child of n.event.
    }
}

template<class Host> void notify(Host& h, EntityId id, Callback callback, const Notification& n = {}) {
    auto& r = h.rule(id);
    const auto kind = h.kind(id);
    const int side = h.char_side(id);
    switch (callback) {
        case Callback::CoffinActivated:
            if (kind != Kind::StorageCoffin) break;
            if (h.roll_chance(id)) {
                h.gain(id, Buff::Poison, 1, no_event); h.activate(id);
            }
            return;
        case Callback::GoobertActivated:
            if (kind != Kind::KingGoobert) break;
            goobert_activated(h, id, n.event); return;
        case Callback::ToadBuffChanged:
            if (kind != Kind::Toad) break;
            toad_buff_changed(h, id, n); return;
        case Callback::ScythePoisonChanged:
            if (kind != Kind::DeathScythe) break;
            if (!r.crit_bonus_active && h.buff(h.opposite(side), Buff::Poison) >= r.cached[0]) {
                r.crit_bonus_active = true;
                h.snapshot_state(id, 1, false);
                h.change_crit_chance_percent(id, h.chance(id));
            }
            return;
        case Callback::SnakeLuckyChanged:
            if (kind != Kind::Snake) break;
            h.change_protection_chance(h.opposite(side), Buff::Poison, n.amount * h.chance(id)); return;
        case Callback::DjinnCheck:
            if (kind != Kind::Djinn) break;
            djinn_check(h, id, n); return;
        case Callback::SapphirePreAttack:
            if (kind != Kind::Sapphire) break;
            if (n.damage == no_damage) { h.fail(Error::MissingDamage, id); return; }
            r.spectral = h.roll_chance(id);
            if (r.spectral) h.make_spectral(n.damage);
            return;
        case Callback::SapphireAttack:
            if (kind != Kind::Sapphire) break;
            if (n.damage == no_damage) { h.fail(Error::MissingDamage, id); return; }
            if (r.spectral && h.damage_has_hit(n.damage)) {
                h.gain(id, Buff::Mana, h.p(id, 0), n.event);
                h.gain(id, Buff::Cold, h.p(id, 3), n.event);
                h.mini_activate(id);
            }
            return;
        case Callback::SapphireManaChanged: {
            if (kind != Kind::Sapphire) break;
            if (n.amount <= 0) return;
            std::int64_t amount, threshold;
            if (!to_integer(h, id, n.amount, amount) || n.amount != static_cast<double>(amount)) {
                h.fail(Error::IntegerDomain, id); return;
            }
            if (!to_integer(h, id, r.cached[1], threshold) || threshold <= 0) { h.fail(Error::InvalidThreshold, id); return; }
            if (!add_integer(h, id, r.mana_counter, amount)) return;
            const auto relative_mana = r.mana_counter / threshold;
            const double block = static_cast<double>(relative_mana) * h.p(id, 2);
            r.mana_counter %= threshold; // Armor source writes modulo BEFORE gainBlock.
            if (block > 0) {
                // Source passes giveBlock(amount,event), whose second argument
                // is canTriggerEffects. The actual parent stays null.
                h.gain_block(id, (r.gem_power > 0 ? r.gem_power : 0.0) * block,
                             n.event != no_event, no_event);
                h.mini_activate(id);
                h.show_cooldown(id, static_cast<double>(relative_mana), true);
            } else h.show_cooldown(id, static_cast<double>(relative_mana), false);
            return;
        }
        case Callback::KingBuffEnded:
            if (kind != Kind::KingGoobert) break;
            r.crown = r.invulnerability_charges > 0 ? CrownState::Inactive : CrownState::Used;
            h.snapshot_state(id, static_cast<int>(r.crown), true); return;
    }
    h.fail(Error::InvalidCallback, id);
}

template<class Host> void combat_end(Host& h, EntityId id) {
    if (h.kind(id) == Kind::KingGoobert) h.stop_item_timer(id);
}
template<class Host> void play_drop_sound(Host& h, EntityId /*id*/) {
    // CoreItem, Snake and Toad all consume this argument before the sound hook.
    (void)h.sound_range(0.9, 1.1);
}
template<class Host> void play_pickup_sound(Host& h, EntityId id) {
    if (h.kind(id) == Kind::Snake || h.kind(id) == Kind::Toad)
        (void)h.sound_range(0.9, 1.1);
}

// This is character prepare behavior, provided here so item-host integration
// cannot accidentally treat mirror sides as symmetric. Call after resetting
// accuracy/crit adapters, once per character, before preparing its items.
template<class Balanced> void apply_below_master_bias(Balanced& accuracy, Balanced& critical,
                                                     int player_id, bool below_master, bool lobbies_mode) {
    if (below_master || lobbies_mode) {
        const double bias = player_id == 0 ? -0.2 : 0.2;
        accuracy.set_bias(bias); critical.set_bias(bias);
    }
}

} // namespace static_v1::item_rules
