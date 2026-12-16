// Ported common source: frozen stage0/core_runtime.hpp; new layout/rule admission is separately gated.
#pragma once
#include <bit>
#if defined(__SSE__) || defined(_M_X64)
#include <xmmintrin.h>
#endif
#include "construction.hpp"
#include "event_runtime.hpp"
#include "damage_runtime.hpp"
#include "buff_runtime.hpp"
#include "startup_runtime.hpp"
#include "replay_input.hpp"
#include "frame_runtime.hpp"
#include "des_runtime.hpp"
#include "rule_timers.hpp"
#include "param_runtime.hpp"
#include "../generator/typed_arrays.hpp"
#include "../generator/typed_dicts.hpp"
#include "../generator/descriptor_collections.hpp"
#include "../generator/ring_effects.hpp"
#include "../generator/ring_type_table.hpp"
#include "dynamic_type_ledger.hpp"
#include "item_array_cache.hpp"
#include "affected_array_cache.hpp"
#include "../catalog/signals.hpp"
#include "../generator/owned_effect_source_store.hpp"
#include "../generator/chess_cells_types.hpp"
#include "../generator/chess_protocol_types.hpp"
#include "../generator/rules.hpp"
#include "../generator/card_chain_types.hpp"

#include <memory>
#include <span>
#include <algorithm>

namespace static_v1::kernel {
using battle::EntityId;
using battle::EventId;
using item_rules::Buff;
using item_rules::Kind;
using item_rules::Signal;
using item_rules::Callback;
inline constexpr auto no_entity = battle::kNoEntity;
inline constexpr auto no_event = battle::kNoEvent;
enum class Domain : std::uint8_t { none, numeric, event, visual, damage, buff, capacity, unsupported, rule, startup, frame };
struct Failure { Domain domain = Domain::none; unsigned code = 0; EntityId entity = no_entity; std::int64_t frame = -1; };
struct Score {
    double damage[2]{}, healing[2]{};
    std::int32_t crits[2]{}, misses[2]{};
    std::int32_t out_of_stamina = 0;
};
struct TimerEpoch { std::int64_t first = 0, member = -1; };

inline constexpr auto admitted_kinds=[] {
    auto result=generated::body_closed;
    for(auto kind:item_rules::selected_kinds)result[std::size_t(kind)]=true;
    return result;
}();
inline constexpr auto hidden_log_kinds=[] {
    std::array<bool,catalog::kItemCount> result{};
    for(std::size_t i=0;i<result.size();++i)result[i]=catalog::kItems[i].identifier=="Mananana";
    return result;
}();
inline bool select_rule_backend(const input::SceneView& scene,bool& generated_backend) {
    bool all_generated=true,all_anchor=true;
    for(const auto& side:scene.sides)for(const auto& item:side.items) {
        if(item.storage)continue;
        // Only MagicRing consumes the two cold packed-effect lists. Its typed
        // finite record/key domain is checked once before any construction.
        // Unknown methods on other kinds preserve their original no-op path.
        const bool effect_consumer=catalog::kItems[std::size_t(item.item_id)].script==
            catalog::ScriptKind::gd_core_items_Exclusive_MagicRing;
        bool effects_valid=true;
        if(effect_consumer)for(std::size_t n=0;n<std::size_t(item.n_effects)+item.n_placement_effects;++n) {
            const auto effect=item.effects[n];
            effects_valid=effects_valid&&effect.trigger_type>=0&&effect.trigger_type<=3&&
                effect.stack_type>=101&&effect.stack_type<=110;
        }
        all_generated=all_generated&&generated::body_closed[std::size_t(item.item_id)]&&effects_valid;
        all_anchor=all_anchor&&item_rules::known(static_cast<Kind>(item.item_id));
        for(std::size_t g=0;g<item.n_gems;++g)if(item.gems[g]>=0) {
            // Attached and excess-slot gems are both constructed/readied.
            // They require the same leaf closure as tops,even when an excess
            // slot prevents attachment and any later combat traversal.
            all_generated=all_generated&&generated::body_closed[std::size_t(item.gems[g])];
            // A placed Gem can itself be a socket host in the public packed
            // format. Its child can observe a nullable character through that
            // host; the common prepare chain for this shape is not closed yet.
            // Excess slots still construct/ready and are intentionally allowed.
            const auto sockets=item.n_sockets>=0?item.n_sockets:
                catalog::kItems[std::size_t(item.item_id)].sockets;
            if(catalog::kItems[std::size_t(item.item_id)].is_gem&&g<std::size_t(sockets))
                all_generated=false;
            all_anchor=all_anchor&&item.gems[g]==static_cast<int>(Kind::Sapphire);
        }
    }
    generated_backend=all_generated;
    return all_generated||all_anchor;
}

template<bool IsStrictA>
struct RuntimeImpl : ConstructionBase<std::conditional_t<IsStrictA, visual::Runtime, visual::NullRuntime>> {
    using Runtime = RuntimeImpl<IsStrictA>;
    using VisualStorage = std::conditional_t<IsStrictA, visual::Runtime, visual::NullRuntime>;
    using Base = ConstructionBase<VisualStorage>;
    using Construction = Base;
    using Base::s; using Base::rules; using Base::visuals; using Base::valid;
    using Base::rule_error; using Base::failed_entity; using Base::retain_visual_rng;
    using Base::kind; using Base::p; using Base::owner_type;
    using Base::char_side; using Base::fail; using Base::create_item_timer;
    using Base::recalculate_stamina_later; using Base::can_affect; using Base::can_apply_inside;
    using Base::item_added;
    using ObserverHook=void(*)(const Runtime&,std::uint32_t,std::int64_t);
    ObserverHook observer_hook=nullptr;
    bool generated_backend=false;
    ActiveStorage<item_rules::RuleState> rule_storage;
    parameters::Runtime parameter_storage;
    VisualStorage visual_storage;
    events::Runtime event;
    buffs::Runtime stacks;
    damage::RuntimeState<> damage_storage;
    thor_sources::Store thor_effect_sources;
    startup::Runtime startup_storage;
    frame::FrameState frames;
    card_chain::Starts card_deferred_starts;
    rule_timers::Runtime generated_timers;
    arrays::Store<EntityId> generated_item_arrays;
    arrays::Store<I64> generated_int_arrays;
    arrays::Store<chess_cells::CellChoice> generated_chess_cells;
    descriptor_collections::Store generated_descriptor_collections;
    dicts::ItemStore generated_item_dicts;
    dicts::FloatStore generated_float_dicts;
    dicts::ItemIndexStore generated_item_index_dicts;
    dicts::ItemBoolStore generated_item_bool_dicts;
    dicts::ItemFloatStore generated_rope_float_dicts;
    dicts::Status generated_dict_status=dicts::Status::ok;
    dicts::ItemDict context_cube_advanced{};
    dicts::ItemFloatDict context_rope_speedups{};
    dynamic_types::Runtime generated_dynamic_types;
    bool generated_sandbag_active=false;
    item_array_cache::Runtime generated_bag_arrays;
    affected_array_cache::Runtime generated_affected_arrays;
    damage::Source fatigue_source{};
    I64 published_fatigue_min_damage=0;
    double replay_util_time = 0;
    ActiveStorage<std::array<TimerEpoch,battle::kMaxTimers>> item_epochs;
    Failure failure;
    Score score;
    bool in_timer = false;
    bool pending_end = false;
    bool hidden_log_pending=false;
    I64 hidden_written=0,hidden_previous=0,hidden_rendered=0;
    std::size_t hidden_next=0;
    std::vector<I64> hidden_rows;
    std::span<const replay_input::HostDraw> replay_host_draws;
    std::size_t replay_host_next=0;
    bool replay_host_invalid=false;
    static constexpr bool des_host_manages_global_dirty = true;
    constexpr bool visual_rng_enabled() const noexcept { return IsStrictA && retain_visual_rng; }
    [[no_unique_address]] std::conditional_t<!IsStrictA, des::Scheduler, des::EmptyScheduler> des_scheduler_storage{};
    std::int64_t event_limit = 500000;
    explicit RuntimeImpl(battle::BattleState& state,bool generated=false) : Base{state,nullptr,visual_storage} { reset(generated); }
    void reset(bool generated=false) {
        valid=true;rule_error={};failed_entity=no_entity;retain_visual_rng=IsStrictA;generated_backend=generated;
        des_scheduler=nullptr;
        observer_hook=nullptr;
        failure={};score={};frames={};fatigue_source={};in_timer=pending_end=false;replay_util_time=0;
        published_fatigue_min_damage=0;
        rule_blinding_idle_reset();
        card_deferred_starts.reset();
        hidden_log_pending=false;hidden_written=hidden_previous=hidden_rendered=0;hidden_next=0;hidden_rows.clear();
        replay_host_draws={};replay_host_next=0;replay_host_invalid=false;
        generated_sandbag_active=false; // Fresh CoreContext init_fields,not a prepare/tick reset.
        // The old nineteen-kind bridge is a separate whole-fight regression
        // backend. Generated fights must not initialize its unused per-item
        // RuleState/timer arrays;the bridge likewise skips generated modifiers.
        if(generated) {
            rule_storage.clear();rules=nullptr;item_epochs.clear();
            parameter_storage.reset(s.sides,s.items.size());reset_generated_rules();
        } else {
            rule_storage.reset(s.items.size());rules=rule_storage.data();item_epochs.reset(s.items.size());
            parameter_storage.clear();generated_source_handles.clear();
        }
        event.reset(s.items.size()+2);stacks.reset();damage_storage.reset();startup_storage.reset();
        if(!thor_effect_sources.begin_battle(generated?thor_sources::count_ready(s):0))
            stop(Domain::damage,unsigned(damage::Error::Capacity));
        if(generated_timers.reset(generated?s.items.size()+2:0)!=rule_timers::Status::ok)stop(Domain::capacity,4);
        generated_item_arrays.reset();generated_int_arrays.reset();generated_chess_cells.reset();
        generated_descriptor_collections.reset();
        rule_ring_effects_reset();
        const auto dynamic_status=generated_dynamic_types.reset(generated?s.items.size():0);
        if(dynamic_status!=dynamic_types::Status::ok)stop(Domain::capacity,888+unsigned(dynamic_status));
        // Context init_fields owns one fresh cube_advanced header,before any
        // item ready/placement or generated field initialization. Prior refs
        // expire here;reset visits only the Stores' old active prefixes.
        reset_generated_dict_runtime();
        if(!generated_bag_arrays.reset(generated?s.items.size():0))stop(Domain::capacity,238);
        if(!generated_affected_arrays.reset(generated?s.items.size():0))stop(Domain::capacity,239);
        reset_charge_runtime();
        visuals.initialize(true,false,0);
        fatigue_source.origin=no_entity;fatigue_source.types[0]=99;fatigue_source.type_count=1;
        fatigue_source.flags=damage::Blockable;fatigue_source.accuracy=100;fatigue_source.initialized=true;
    }
#include "../generator/scalar_rules.inc"
#include "../generator/host_methods.inc"
    void initialize_rule_fields(EntityId self) {
        if(generated_backend)initialize_generated_scalar_rules(self);
    }
    void crafted_effects(EntityId self,std::span<const abi::PackedEffect> values) {
        if(!generated_backend)return;
        // The original lifecycle invokes this after ready/before placement,
        // then after placement+gems for saved effects. Keep both call sites.
        const auto setter=generated::dispatch_setCraftedEffects<Runtime>[s.item(self).item_id];
        if(setter)setter(*this,self,values);
    }
    template<catalog::ParamKey P> F64 modified_param(EntityId self) const {
        return parameter_storage.modified<P>(self);
    }
    template<catalog::ParamGroup G> void modify_param(EntityId self,F64 amount) {
        parameter_storage.change<G,false>(self,amount);
        des_dirty_entity(self);
    }
    template<catalog::ParamGroup G> void modify_param_add(EntityId self,F64 amount) {
        parameter_storage.change<G,true>(self,amount);
    }
    template<catalog::ParamGroup G,class N> void rule_modify_param(EntityId receiver,N amount) {
        // Literal-key lowering evaluates the original amount expression first.
        // Source Null skips the callee's Float annotation and dictionary write.
        if(receiver==no_entity)return;
        parameter_storage.change<G,false>(receiver,numeric::as_float(amount));
    }
    template<catalog::ParamGroup G,class N> void rule_modify_param_add(EntityId receiver,N amount) {
        if(receiver==no_entity)return;
        parameter_storage.change<G,true>(receiver,numeric::as_float(amount));
    }
    bool can_affect(EntityId source,EntityId target,std::uint8_t color) {
        return generated_backend?rule_can_affect(source,target,color):Construction::can_affect(source,target,color);
    }
    bool can_apply_inside(EntityId source,EntityId target) {
        return generated_backend?rule_can_apply_inside(source,target):Construction::can_apply_inside(source,target);
    }
    void item_added(EntityId source,EntityId target) {
        if(generated_backend)rule_item_added(source,target);else Construction::item_added(source,target);
    }
    battle::Result ready(battle::BattleState& state,EntityId id) {
        if(!generated_backend)return Construction::ready(state,id);
        if(visual_rng_enabled()&&visuals.accept_item_flicker(s,id)!=visual::Status::ok)
            return battle::item_failure(s,battle::Error::HookRejected,battle::Phase::Ready,id);
        rule_ready(id);
        return good()?battle::success(battle::Phase::Ready):battle::item_failure(s,battle::Error::HookRejected,battle::Phase::Ready,id);
    }
    battle::Result added(battle::BattleState& state,EntityId id) {
        if(!generated_backend)return Construction::added(state,id);
        generated::dispatch_onAddToInventory<Runtime>[s.item(id).item_id](*this,id);
        if(const auto tail=generated::dispatch_placement_tail<Runtime>[s.item(id).item_id])tail(*this,id);
        return good()?battle::success(battle::Phase::Placement):battle::item_failure(s,battle::Error::HookRejected,battle::Phase::Placement,id);
    }
    battle::Result affected_added(battle::BattleState& state,EntityId source,EntityId target,std::uint8_t color) {
        if(!generated_backend)return Construction::affected_added(state,source,target,color);
        rule_affected_added(source,target,color);
        return good()?battle::success(battle::Phase::Placement):battle::item_failure(s,battle::Error::HookRejected,battle::Phase::Placement,source);
    }
    battle::BattleState& state() { return s; }
    void observe_tick() const { if(observer_hook)observer_hook(*this,0,frames.driver_ticks); }
    void observe_activation() const { if(observer_hook)observer_hook(*this,4,frames.driver_ticks); }
    damage::RuntimeState<>& damage_state() { return damage_storage; }
    bool good() const { return valid && failure.domain == Domain::none && visuals.good(); }
    bool fight_ended() const { return s.fight_ended || !good(); }
    void stop(Domain domain, unsigned code, EntityId id = no_entity) {
        if (failure.domain == Domain::none) failure = {domain, code, id, s.tick_count};
        valid = false;
    }
    void fail(item_rules::Error error, EntityId id) { stop(Domain::rule, unsigned(error), id); }
    void damage_fail(damage::Error error, EntityId id) { stop(Domain::damage, unsigned(error), id); }
    bool finite(double,EntityId=no_entity) const { return true; } // certified finite business domain
    void checked_visual(visual::Status status) {
        if constexpr (IsStrictA) {
            if(status!=visual::Status::ok)stop(Domain::visual,unsigned(status),visuals.failure.entity);
        } else { (void)status; }
    }
    double uniform(double lo,double hi) { return s.rng.core.randf_range(lo,hi); }
    double sound_range(double lo,double hi) { return retain_visual_rng?uniform(lo,hi):lo; }
    std::int64_t integer(std::int64_t lo,std::int64_t hi) {
        std::int64_t out=0;s.rng.core.randi_range(lo,hi,out);return out;
    }
    std::int64_t round_sound(std::int64_t count) { return retain_visual_rng ? integer(0, count - 1) : 0; }
    bool flip(double probability) { return s.rng.core.flip(probability); }
    bool flip_percent(double percent) { return flip(percent/100.0); }
    bool roll_percent(BalancedRng& adapter,double percent) { return adapter.roll_percent(s.rng.core,percent); }
    std::size_t random_index(std::size_t count) {
        if (!count) { stop(Domain::numeric, 2); return 0; }
        return static_cast<std::size_t>(integer(0, static_cast<std::int64_t>(count) - 1));
    }
    int opposite(int side) const { return 1 - side; }
    EntityId character(int side) const { return static_cast<EntityId>(side); }
    EntityId socket_host(EntityId id) const { return s.item(id).host; }
    int item_side(EntityId id) const { return char_side(id); }
    item_rules::GemMode gem_mode(EntityId id) const {
        const auto host = socket_host(id);
        if (host == no_entity) return item_rules::GemMode::Inventory;
        if (s.meta(host).is_weapon) return item_rules::GemMode::Weapon;
        if (s.meta(host).has_type(6)) return item_rules::GemMode::Armor;
        return item_rules::GemMode::Inactive;
    }
    std::span<const EntityId> affected(EntityId id) const { return {s.item(id).affected[0].values, s.item(id).affected[0].count}; }
    std::span<const EntityId> inside(EntityId id) const { return {s.item(id).inside_items.values, s.item(id).inside_items.count}; }
    std::span<const EntityId> inventory(int side) const { return {s.sides[side].inventory.values, s.sides[side].inventory.count}; }
    std::span<const EntityId> gems(EntityId id) const { return {s.item(id).gems, s.item(id).socket_count}; }
    bool has_type(EntityId id, item_rules::Type type) {
        return generated_backend?rule_has_type(id,I64(type)):battle::has_type(s,id,int(type));
    }
    bool can_activate(EntityId id) { return generated_backend?rule_can_activate(id):s.meta(id).can_activate; }
    bool can_be_empowered(EntityId id) { return generated_backend?rule_can_be_empowered(id):battle::can_be_empowered(s,id); }
    bool has_inventory_duration(EntityId id) const { return s.meta(id).has_inventory_duration; }
    bool has_start_of_battle(EntityId id) const { return s.meta(id).has_start_of_battle; }
    bool has_cooldown(EntityId id) {
        if(generated_backend)return rule_has_cooldown(id);
        return s.meta(id).cooldown != 0.0 && !(s.item(id).owner_type == 7 &&
            (gem_mode(id) == item_rules::GemMode::Weapon || gem_mode(id) == item_rules::GemMode::Armor));
    }
    bool gains_poison(EntityId id) const { return s.meta(id).gained_stacks & 256; }
    bool gains_buffs(EntityId id) const { return s.meta(id).gained_stacks & 254; }
    bool uses_buffs(EntityId id) const { return s.meta(id).used_stacks & 254; }
    bool has_bagtacular(int) const { return false; } // Legacy19-only bridge; generated rules never use this shortcut.
    double base_chance(EntityId id) const { return s.meta(id).chance; }
    double chance(EntityId id) const {
        const auto& i = s.item(id);
        return std::clamp((s.meta(id).chance + i.bonus_chance_additive1) * ((100.0 + i.bonus_chance_mult) / 100.0), 0.0, 100.0);
    }
    bool roll_chance(EntityId id) {
        const auto& i = s.item(id);
        return roll_percent(s.item(id).chance_rng, (base_chance(id) + i.bonus_chance_additive1) * ((100.0 + i.bonus_chance_mult) / 100.0));
    }
    double block(EntityId id) const { return s.item(id).block; }
    double double_activation_chance(EntityId id) const { return s.item(id).double_activation_chance; }
    double buff(int side, Buff type) const { return double(s.characters[side].buff[unsigned(type) - 100].amount); }
    double health(int side) const { return s.characters[side].cur_health; }
    double max_health(int side) const { return s.characters[side].max_health + s.characters[side].temp_max_health; }
    template<class N> EventId start_battle_rage_full(std::uint8_t side,EntityId item,N full_duration,EventId parent) {
        static_assert(std::is_same_v<N,I64>||std::is_same_v<N,F64>,"source duration scalar domain must be certified");
        auto& c=s.characters[side];
        if(numeric::gt(full_duration,F64{0.0}))c.rage_wait=visual::f32(numeric::as_float(full_duration));
        c.rage_left=c.rage_wait;c.rage_active=true;
        des_dirty_entity(side);
        const auto ev=create_event(21,item==no_entity?events::Origin::none():events::Origin::item(item),parent);
        if(auto* row=event.events.get(ev)) {
            if constexpr(std::is_same_v<N,I64>) {row->params=events::duration_int;row->integer=full_duration;}
            else {row->params=events::duration_float;row->real=numeric::as_float(full_duration);}
        }
        emit(side,unsigned(catalog::signals::Key::battle_rage_started),ev);
        // snapshotCharacterStat and native playBattleRageAnimation are empty
        // under the registered native hooks;neither consumes an RNG draw.
        return ev;
    }
    template<class N> EventId start_battle_rage(std::uint8_t side,EntityId item,N duration,
                                              EventId parent=no_event,bool apply_bonus=true) {
        if(apply_bonus)return start_battle_rage_full(side,item,numeric::add(duration,s.characters[side].battle_rage_bonus_duration),parent);
        return start_battle_rage_full(side,item,duration,parent);
    }
    void end_battle_rage(std::uint8_t side) {
        s.characters[side].rage_active=false;
        des_dirty_entity(side);
        const auto ev=create_event(22,events::Origin::buff(22),no_event,side);
        emit(side,unsigned(catalog::signals::Key::battle_rage_ended),ev);
    }
    double modified_param(EntityId id, item_rules::Param param) const {
        unsigned group = 0, index = 0;
        if (param == item_rules::Param::InvulnerabilityDuration) { group = 0; index = 4; }
        else if (param == item_rules::Param::Heal) { group = 1; index = 1; }
        else { group = 2; index = kind(id) == Kind::Snake ? 2 : 1; }
        const auto& i = rules[id - 2]; // legacy-only overload;generated uses parameter_storage
        return (p(id, index) + i.param_add[group]) * i.param_mult[group];
    }
    void add_speed(EntityId id, double amount) { if (finite(amount, id)) { s.item(id).speed_scale += amount; des_dirty_entity(id); } }
    void add_bonus_chance(EntityId id, double amount) { if (finite(amount, id)) s.item(id).bonus_chance_mult += amount; }
    void add_bonus_damage(EntityId id, double amount) {
        if (!finite(amount, id) || amount == 0) return;
        auto& i = s.item(id); i.bonus_min_damage += amount; i.bonus_max_damage += amount; i.removable_damage += amount;
        if (visual_rng_enabled()) checked_visual(visuals.item_label(s, id));
    }
    void give_buff_power(EntityId id, Buff type, double amount) { s.item(id).buff_power[unsigned(type) - 100] += amount; }
    void change_crit_chance_percent(EntityId id, double amount) { s.item(id).crit_chance_percent += amount; }
    void change_protection_chance(int side, Buff type, double amount) { s.characters[side].buff[unsigned(type) - 100].cleanse_protection_chance_percent += amount; }
    void change_spikes_limit(int side, bool ranged, double amount) {
        if (ranged) s.characters[side].ranged_spikes_limit += amount;
        else s.characters[side].melee_spikes_limit += amount;
    }
    void modify_duration(EntityId id, double amount) { rules[id - 2].param_mult[0] += amount; }
    void change_buff_protect(int side, double amount) { s.characters[side].buff_protect_stacks += static_cast<std::int64_t>(amount); }
    bool vulnerable(int side) const { return !s.characters[side].invulnerable; }
    bool check_mana(EntityId id, double amount) const { return buff(char_side(id), Buff::Mana) >= amount; }
    void connect(EntityId emitter, Signal signal, EntityId receiver, Callback method) {
        if (!event.bus.connect(emitter, unsigned(signal), receiver, unsigned(method))) stop(Domain::event, unsigned(event.bus.error), receiver);
    }
    void dispatch(EntityId receiver, std::uint16_t method, const events::Arguments& args) {
        des_dirty_entity(receiver);
        if(generated_backend) {
            if(!generated::dispatch_callback(*this,receiver,method,args))stop(Domain::unsupported,222,receiver);
            return;
        }
        item_rules::notify(*this, receiver, static_cast<Callback>(method),
            {args.event, args.origin, args.amount, args.damage});
    }
    rule_timers::Context timer_context() const {
        return {s.timer_pass_epoch,frames.in_timer_pass,s.time};
    }
    void dispatch_timer(EntityId receiver,MethodId method) { dispatch(receiver,method,{}); }
    events::Arguments arguments(EventId id, double amount = 0, int damage_id = -1) const {
        const auto* record = event.events.get(id);
        return {id, record && record->origin.kind == events::OriginKind::entity ? record->origin.entity : no_entity,
            amount, 0, false, damage_id};
    }
    events::Arguments integer_arguments(EventId id,I64 value) const {
        auto payload=arguments(id,static_cast<F64>(value));payload.integer=value;return payload;
    }
    void emit(EntityId emitter, std::uint16_t signal, EventId id, double amount = 0, int damage_id = -1) {
        if (event.mode == events::Logging::instant && !event.bus.has_listeners(emitter, signal)) {
            if (id != no_event && !fight_ended()) {
                event.events.log(id);
                on_log(*event.events.get(id));
            }
            return;
        }
        event.emit(*this, emitter, signal, id, arguments(id, amount, damage_id));
        if (event.error != events::Error::none) stop(Domain::event, unsigned(event.error), emitter);
    }
    EventId create_event(int type, events::Origin origin, EventId parent = no_event, int target = -999) {
        const auto id = event.events.create(s.combat_time, type, origin, parent, target);
        if (id == no_event) stop(Domain::event, unsigned(event.events.error), origin.entity);
        return id;
    }
    void on_log(const events::Event& e) {
        if (event.events.logged_count > event_limit) { stop(Domain::capacity, 1); return; }
        if(frames.track_hidden_log) {
            ++hidden_written;
            if(e.origin.kind==events::OriginKind::entity&&s.valid_item(e.origin.entity)&&
               hidden_log_kinds[s.item(e.origin.entity).item_id])hidden_rows.push_back(hidden_written);
        }
        int side = e.target;
        if (side == -999 && e.origin.kind == events::OriginKind::entity) side = char_side(e.origin.entity);
        if ((e.type == 1 || e.type == 2) && side >= 0 && side < 2) {
            score.damage[side] += double(e.integer); if (e.type == 2) ++score.crits[side];
        } else if (e.type == 3 && side >= 0 && side < 2) ++score.misses[side];
        else if (e.type == 12 && side >= 0 && side < 2) score.healing[side] += double(e.integer);
    }
    void begin_delayed_logging() { event.mode = events::Logging::delayed; }
    void flush_logging() { event.flush(*this); }
    void log_event(EventId id) { emit(no_entity, events::no_signal, id); }
    void log_damage_buff(EntityId id, EntityId buffed, double amount, EventId parent) {
        auto ev = create_event(16, events::Origin::item(id), parent, char_side(id));
        if (auto* row = event.events.get(ev)) { row->params = events::damage_float | events::item_name; row->real = amount; row->parameter_item = buffed; }
        log_event(ev);
    }
    void set_trigger_time(EntityId id, double value) { s.item(id).trigger_time = value; des_dirty_entity(id); }
    void set_iteration_cooldown(EntityId id, double value) { s.item(id).iteration_cooldown = value; des_dirty_entity(id); }
    void show_cooldown(EntityId, double, bool) {} // NativeHooks snapshots do not consume game state/RNG in this fixture.
    void snapshot_cooldown(EntityId, EventId) {}
    void snapshot_state(EntityId, int, bool) {}
    void snapshot_character(std::uint8_t, damage::CharacterStat) {}
    void health_ui(std::uint8_t) {}
    void activate_buff_counter(std::uint8_t, int) {}
    void buff_counter(int, int) {}
    bool in_timer_pass() const { return frames.in_timer_pass; }
    bool native_frame_rng() const { return visuals.native_frame_rng; }
    double amplification_chance(EntityId id, int type) const { return id == no_entity ? 0.0 : s.item(id).buff_amplification[type - 100]; }
    void item_metric(EntityId id, damage::Metric metric, double amount) {
        if constexpr (IsStrictA) s.item(id).item_metrics[unsigned(metric)] += amount;
        else { (void)id; (void)metric; (void)amount; }
    }
    void heal_metric(std::uint8_t, damage::Origin origin, damage::Metric metric, double amount) {
        if constexpr (IsStrictA) {
            if (origin.kind == damage::OriginKind::Entity && s.valid_item(origin.value)) item_metric(origin.value, metric, amount);
        } else { (void)origin; (void)metric; (void)amount; }
    }
    void stack_metric(EntityId id, int type, std::int64_t amount, bool on_player, buffs::Change change) {
        if constexpr (IsStrictA) {
            // Shared Buff producers have already excluded Source Null and supply
            // a typed Item identity,type100..110 and Added/Removed/Used. Those
            // closed domains make the existing metric expression exactly14..79.
            const unsigned change_type = change == buffs::Change::Added ? 0 : change == buffs::Change::Removed ? 2 : 4;
            const unsigned index = 14 + (change_type + (on_player ? 0 : 1)) * 11 + unsigned(type - 100);
            s.item(id).item_metrics[index] += std::abs(double(amount));
        } else { (void)id; (void)type; (void)amount; (void)on_player; (void)change; }
    }
    void begin_timer_epoch() { ++s.timer_pass_epoch; in_timer = true; }
    void end_timer_epoch() { in_timer = false; }
    void change_max_health(EntityId id, double amount, EventId parent) {
        if (!finite(amount, id)) return;
        amount = std::round(amount * s.characters[char_side(id)].temp_max_health_gain);
        if (amount <= 0) return;
        if constexpr (IsStrictA) s.item(id).item_metrics[6] += amount;
        auto& c = s.characters[char_side(id)]; c.temp_max_health += amount; c.cur_health += amount;
        const auto ev = create_event(19, events::Origin::item(id), parent);
        if (auto* row = event.events.get(ev)) { row->params = events::amount_float; row->real = amount; }
        emit(static_cast<EntityId>(char_side(id)),105,ev);
        if (visual_rng_enabled()) checked_visual(visuals.item_label(s, id));
    }
    EventId gain(EntityId id, Buff type, double amount, EventId parent = no_event) {
        if (!finite(amount, id) || amount <= 0) return no_event;
        const int side = unsigned(type) >= 108 ? opposite(char_side(id)) : char_side(id);
        const auto count = static_cast<std::int64_t>(std::round(amount * s.item(id).buff_power[unsigned(type) - 100]));
        auto result = stacks.gain(*this, side, unsigned(type), count, -1.0, id, parent);
        if (result.status != buffs::Status::ok) stop(Domain::buff, unsigned(result.status), id);
        return result.event;
    }
    void gain_block(EntityId id, double amount, bool can_trigger, EventId parent) {
        const auto ev = gain(id, Buff::Block, amount, parent);
        if (!can_trigger && ev != no_event) log_event(ev);
    }
    void use(EntityId id, Buff type, double amount, EventId parent = no_event) {
        if (!finite(amount, id)) return;
        const auto result = stacks.lose(*this, char_side(id), unsigned(type), static_cast<std::int64_t>(amount), id, parent, true);
        if (result.status != buffs::Status::ok) stop(Domain::buff, unsigned(result.status), id);
    }
    void lose_block(std::uint8_t side, std::int64_t amount) {
        const auto result = stacks.lose(*this, side, 100, amount, no_entity, no_event, false);
        if (result.status != buffs::Status::ok) stop(Domain::buff, unsigned(result.status));
    }
    double gain_mana_capped(EntityId id, double amount, double cap, EventId parent) {
        amount = std::round(amount * s.item(id).buff_power[5]);
        const double current = buff(char_side(id), Buff::Mana);
        const auto overflow = std::clamp(current + amount - cap, 0.0, amount);
        const auto count = static_cast<std::int64_t>(amount - overflow);
        if (count > 0) {
            const auto r = stacks.gain(*this, char_side(id), 105, count, -1, id, parent);
            if (!r) stop(Domain::buff, unsigned(r.status), id);
        }
        return overflow;
    }
    std::int64_t debuff_stacks(int side) const {
        return s.characters[side].buff[8].amount + s.characters[side].buff[9].amount + s.characters[side].buff[10].amount;
    }
    void cleanse_random_debuffs(EntityId id, double count, EventId parent) {
        const auto result = stacks.cleanse_random_debuffs(*this, char_side(id), static_cast<std::int64_t>(count), id, parent);
        if (result.status != buffs::Status::ok) stop(Domain::buff, unsigned(result.status), id);
    }
    void deactivate_cooldown(EntityId id) { set_cooldown_active(id, false); }
    void mini_activate(EntityId) {} // Native hook only; no Item.activate() event or RNG.
    void activate(EntityId id, int damage_id = -1) {
        auto& i = s.item(id);
        if (s.time > i.last_activation_time) { i.activations_this_frame = 1; i.last_activation_time = s.time; }
        else if (++i.activations_this_frame > 3) return;
        if (!s.fight_ended && !s.meta(id).is_bag) {
            if constexpr (!IsStrictA) {
                if (!event.events.record_logged && !event.bus.has_listeners(id, unsigned(Signal::Activated))) {
                    if (++event.events.logged_count > event_limit) stop(Domain::capacity, 1);
                } else {
                    const auto ev = create_event(0, events::Origin::item(id));
                    emit(id, unsigned(Signal::Activated), ev);
                }
                if (s.options.record_per_item) i.item_metrics[4] += 1;
            } else {
                const auto ev = create_event(0, events::Origin::item(id));
                emit(id, unsigned(Signal::Activated), ev);
                i.item_metrics[4] += 1;
            }
        }
        if (visual_rng_enabled()) {
            checked_visual(visuals.drop_sound(s));
            if (s.meta(id).animation_scene) checked_visual(visuals.item_activation_scene(s));
            if (damage_id >= 0) checked_visual(visuals.play_activate(s, char_side(id)));
        }
    }
    void consume(EntityId id) { activate(id); s.item(id).consumed = true; }
    void heal(EntityId id, double amount, EventId parent) {
        damage::item_heal(*this, id, amount, parent, kind(id) == Kind::KingGoobert);
    }
    void lose_health(EntityId id, double amount, EventId parent) {
        damage::lose_health(*this, char_side(id), amount, damage::Origin::entity(id), parent);
    }
    bool damage_has_hit(int id) { return damage::has_hit(*this, id); }
    void make_spectral(int id) {
        if (!damage_storage.results.valid(id)) { stop(Domain::damage, 1); return; }
        damage::make_spectral(damage_storage.results.get(id).source);
    }
    void play_attack_animation(std::uint8_t side) { if (visual_rng_enabled()) checked_visual(visuals.play_attack(s, side)); }
    void damage_animation(std::uint8_t, damage::Animation) {} // RNG draw/state is done by damage module; hook is empty.
    void damage_label(std::uint8_t, int label, std::int64_t, EntityId id) {
        if (visuals.native_frame_rng && label == 2) checked_visual(visuals.collect_critical_labels(id != no_entity));
    }
    void heal_label(std::uint8_t, double, damage::Origin) {}
    void lose_health_label(std::uint8_t, double) {}
    void crit_resisted_label(std::uint8_t) {}
    EventId create_stack_event(const buffs::StackEvent& value) {
        const auto id = create_event(value.type, value.item == no_entity ? events::Origin::none() : events::Origin::item(value.item), value.parent, value.side);
        auto* e = event.events.get(id); if (!e) return no_event;
        e->params = events::amount_int | events::reflected | events::used;
        e->integer = value.amount; e->was_reflected = value.reflected; e->was_used = value.used;
        if (value.kind == buffs::EventKind::Protect) { e->params |= events::protected_stack; e->was_protected = true; }
        if (value.kind == buffs::EventKind::Resist) { e->params |= events::resisted; e->was_resisted = true; }
        if (value.kind == buffs::EventKind::Timeout) e->params |= events::timeout;
        if (value.kind == buffs::EventKind::Temporary) { e->params |= events::duration_float; e->real = value.duration; }
        return id;
    }
    void log_stack_event(EventId id) { log_event(id); }
    void emit_stack_changed(std::uint8_t side, int type, std::int64_t delta, EventId id) {
        std::uint16_t signal = events::no_signal;
        switch (type) {
            case 100: signal = unsigned(Signal::BlockChanged); break;
            case 101: signal = unsigned(Signal::LuckyChanged); break;
            case 102: signal = unsigned(Signal::RegenerationChanged); break;
            case 103: signal = unsigned(Signal::VampirismChanged); break;
            case 104: signal = unsigned(Signal::SpikesChanged); break;
            case 105: signal = unsigned(Signal::ManaChanged); break;
            case 106: signal = unsigned(Signal::EmpowerChanged); break;
            case 107: signal = unsigned(Signal::HeatChanged); break;
            case 108: signal = unsigned(Signal::PoisonChanged); break;
            case 109: signal = unsigned(catalog::signals::Key::character_blind_changed); break;
            case 110: signal = unsigned(catalog::signals::Key::character_cold_changed); break;
        }
        if (signal == events::no_signal || (event.mode == events::Logging::instant && !event.bus.has_listeners(side, signal))) {
            if (id != no_event && !fight_ended()) {
                if constexpr (!IsStrictA) {
                    if (!event.events.record_logged) {
                        if (++event.events.logged_count > event_limit) stop(Domain::capacity, 1);
                        return;
                    }
                }
                event.events.log(id);
                on_log(*event.events.get(id));
            }
            return;
        }
        auto payload=integer_arguments(id,delta);
        event.emit(*this,side,signal,id,payload);
        if(event.error!=events::Error::none)stop(Domain::event,unsigned(event.error),side);
    }
    void buff_label(const buffs::Label& value) {
        if (!visual_rng_enabled()) return;
        if (value.kind == buffs::LabelKind::Item) checked_visual(visuals.item_label(s, value.item));
        else {
            visual::Point ignored{}; checked_visual(visuals.buff_label_position(s, ignored));
            (void)visuals.buff_label_direction(s);
        }
    }
    events::Origin origin(damage::Origin value) const {
        if (value.kind == damage::OriginKind::Entity) return events::Origin::item(value.value);
        if (value.kind == damage::OriginKind::Counter) return events::Origin::buff(value.value);
        return events::Origin::none();
    }
    EventId attack_event(int damage_id, EventId parent) {
        const auto& result = damage_storage.results.get(damage_id);
        const auto id = create_event(result.hit ? result.critical ? 2 : 1 : 3, events::Origin::item(result.source.origin), parent);
        if (result.hit) if (auto* e = event.events.get(id)) { e->params = events::damage_int; e->integer = result.damage; }
        return id;
    }
    EventId damage_event(int damage_id, std::uint8_t damaging_side, EventId parent) {
        const auto& result = damage_storage.results.get(damage_id);
        const auto id = create_event(result.critical ? 2 : 1, events::Origin::buff(result.source.types[0]), parent, damaging_side);
        if (auto* e = event.events.get(id)) { e->params = events::damage_int; e->integer = result.damage; }
        return id;
    }
    EventId heal_event(std::uint8_t side, damage::Origin from, std::int64_t amount, EventId parent) {
        const auto id = create_event(12, origin(from), parent, side);
        if (auto* e = event.events.get(id)) { e->params = events::amount_int; e->integer = amount; }
        return id;
    }
    EventId lose_health_event(std::uint8_t side, damage::Origin from, std::int64_t amount, EventId parent) {
        const auto id = create_event(5, origin(from), parent, side);
        if (auto* e = event.events.get(id)) { e->params = events::amount_int; e->integer = amount; }
        return id;
    }
    std::uint16_t damage_signal(damage::Signal signal) const {
        switch (signal) {
            case damage::Signal::PreDealLate: return unsigned(Signal::PreDealDamageLate);
            case damage::Signal::ItemAttacked: return unsigned(Signal::Attacked);
            case damage::Signal::CharacterDamaged: return unsigned(Signal::Damaged);
            case damage::Signal::Healed: return unsigned(Signal::Healed);
            default: return 32 + unsigned(signal);
        }
    }
    void emit_damage(EntityId emitter, damage::Signal signal, int id) {
        const auto sig = damage_signal(signal);
        if (!event.bus.has_listeners(emitter, sig)) return;
        const auto ev = damage_storage.results.get(id).event;
        event.bus.emit(*this, emitter, sig, arguments(ev, 0, id));
    }
    void emit_damage_event(std::uint8_t side, int id, EventId ev) {
        emit(side, damage_signal(damage::Signal::CharacterAttacked), ev, 0, id);
    }
    void emit_amount(std::uint8_t side, damage::Signal signal, double amount, EventId ev) {
        const auto sig = damage_signal(signal);
        if (!event.bus.has_listeners(side, sig)) return;
        const auto payload=signal==damage::Signal::Overhealed?arguments(ev,amount):integer_arguments(ev,static_cast<I64>(amount));
        event.bus.emit(*this, side, sig, payload);
    }
    void emit_amount_event(std::uint8_t side, damage::Signal signal, double amount, EventId ev) {
        const auto sig = damage_signal(signal);
        if (event.mode == events::Logging::instant && !event.bus.has_listeners(side, sig)) {
            if (ev != no_event && !fight_ended()) {
                event.events.log(ev);
                on_log(*event.events.get(ev));
            }
            return;
        }
        const auto payload=signal==damage::Signal::Overhealed?arguments(ev,amount):integer_arguments(ev,static_cast<I64>(amount));
        event.emit(*this,side,sig,ev,payload);
        if(event.error!=events::Error::none)stop(Domain::event,unsigned(event.error),side);
    }
    void behavior_damage(EntityId id, damage::Behavior behavior, int result) {
        if(generated_backend){rule_behavior_damage(id,behavior,result);return;}
        // The selected rule bodies have no onPreDeal*/onDealtDamage overrides;
        // Sapphire's real preAttack/onAttack are connected signal listeners.
        if (s.item(id).pre_damage_early || s.item(id).pre_damage_late || s.item(id).dealt_damage)
            stop(Domain::unsupported, 1, id);
    }
    void death(std::uint8_t side) {
        s.characters[side].is_dead = true;
        frame::end_combat(*this);
    }
    template<class N> EventId make_invulnerable_for(std::uint8_t side,EntityId item,N duration,EventId parent=no_event) {
        static_assert(std::is_same_v<N,I64>||std::is_same_v<N,F64>);
        auto& c=s.characters[side];c.invulnerability_item=item;
        // CoreCharacter._startInvulnerability coerces only its private input
        // to Float. The combat-log duration keeps the caller's original tag.
        const auto start=[&](F64 value) {
            if(value>0.0)c.invul_wait=visual::f32(value);
            c.invul_left=c.invul_wait;c.invul_active=true;
        };
        if(!c.invulnerable) {
            start(numeric::as_float(duration));c.invulnerable=true;
            if(visual_rng_enabled())(void)uniform(.9,1.1);
        } else start(numeric::add(duration,visual::f32(std::max(0.0,c.invul_left))));
        const auto ev=create_event(7,item==no_entity?events::Origin::none():events::Origin::item(item),parent,side);
        if(auto* e=event.events.get(ev)) {
            if constexpr(std::is_same_v<N,I64>){e->params=events::duration_int;e->integer=duration;}
            else {e->params=events::duration_float;e->real=duration;}
        }
        emit(side,unsigned(catalog::signals::Key::character_invulnerable_start),ev);
        return ev;
    }
    EventId make_invulnerable(EntityId id,double duration,EventId parent) {
        return make_invulnerable_for(static_cast<std::uint8_t>(char_side(id)),id,duration,parent);
    }
    void start_item_timer(EntityId id, double duration) {
        auto& i = s.item(id);
        if (!i.timer_count) { stop(Domain::unsupported, 2, id); return; }
        auto& timer = i.timers[0]; auto& epoch = item_epochs[id - 2][0];
        if (duration > 0) timer.wait_time = visual::f32(duration);
        timer.time_left = timer.wait_time;
        if (!timer.active) epoch.first = frames.in_timer_pass && epoch.member == s.timer_pass_epoch ? s.timer_pass_epoch : s.timer_pass_epoch + 1;
        timer.active = true;
        des_dirty_entity(id);
    }
    void stop_item_timer(EntityId id) {
        auto& i = s.item(id);
        if (!i.timer_count) { stop(Domain::unsupported, 3, id); return; }
        auto& timer = i.timers[0]; auto& epoch = item_epochs[id - 2][0];
        epoch.member = frames.in_timer_pass && timer.active && epoch.first <= s.timer_pass_epoch ? s.timer_pass_epoch : -1;
        timer.active = false; timer.time_left = -1;
        des_dirty_entity(id);
    }
    static constexpr bool strict_a = IsStrictA;
    void weapon_attack(EntityId id, EventId parent) {
        auto& i = s.item(id); auto& c = s.characters[i.side];
        const double cost = (i.stat_display_override_mask & 4) && i.stat_display_overrides[2] != 0
            ? i.stat_display_overrides[2] : s.meta(id).stamina_cost * i.stamina_factor;
        if (event.bus.has_listeners(i.side, 96)) {
            c.allow_stamina_overflow = true;
            event.bus.emit(*this, i.side, 96, arguments(no_event, cost));
            c.allow_stamina_overflow = false;
        }
        const bool sufficient = c.cur_stamina >= cost;
        if (sufficient) c.cur_stamina = std::max(c.cur_stamina - cost, 0.0);
        c.cur_stamina = std::clamp(c.cur_stamina, 0.0, c.max_stamina + c.temp_max_stamina);
        des_dirty_side_stamina(i.side);
        if (!sufficient) {
            if constexpr (IsStrictA) i.item_metrics[7] += 1;
            log_event(create_event(15, events::Origin::item(id), no_event, i.side));
            if (i.owner_type == 1) ++score.out_of_stamina;
            return;
        }
        if (event.bus.has_listeners(i.side, 97)) event.bus.emit(*this, i.side, 97, arguments(no_event, cost));
        if (event.bus.has_listeners(id, 98)) event.bus.emit(*this, id, 98, arguments(no_event, cost));
        if constexpr (IsStrictA) i.item_metrics[12] += cost;
        const auto result = damage::item_attack(*this, id, parent);
        if (result >= 0) activate(id, result);
    }
#include "core_lifecycle.inc"
#include "core_frame.inc"
#include "core_des.inc"

};
using Runtime = RuntimeImpl<true>;
using DesRuntime = RuntimeImpl<false>;
}
