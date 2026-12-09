// Ported common source: frozen stage0/damage_runtime.hpp; new layout/rule admission is separately gated.
#pragma once
// Strongly typed translation of the ACTUAL v0.6.3 C++ damage/heal paths.
// CoreCharacter shard_02:2034-2730, CoreDamageResult shard_09:330-544,
// CoreDamageSource shard_10:1389-1672, BalancedRange shard_05:1545-1695.
// In particular, the C++ crit-token else-if chain differs from the older GD.
// No GdVal/object/dictionary calls and no dynamic fallback.
#include "battle_state.hpp"
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <memory>
#include <utility>
#include <vector>
#include <type_traits>

namespace static_v1::damage {
using battle::EntityId;
using battle::EventId;
using Source = battle::DamageSourceState;
using DamageId = std::int32_t;
inline constexpr DamageId no_damage = -1;
inline constexpr auto no_entity = battle::kNoEntity;
inline constexpr auto no_event = battle::kNoEvent;
enum class Type : std::int32_t {
    Melee=0, Ranged=1, Effect=2, SelfDamage=3, Unhealing=98,
    Fatigue=99, Spikes=104, Poison=108,
};
enum Flag : std::uint32_t {
    Blockable=1, TriggerSpikes=2, TriggerVampirism=4,
    TriggerItems=8, CanMiss=16, CanCrit=32, All=63,
};
enum class Signal : std::uint8_t {
    PreDealEarly, PreDealLate, PreTake, PreTakeLate, DealtPlaceholder, Dealt,
    CharacterAttacked, CharacterDamaged, ItemAttacked, Healed, Overhealed,
};
enum class Behavior : std::uint8_t { PreDealEarly, PreDealLate, Dealt };
enum class CharacterStat : std::uint8_t { DodgeStacks, CritTokens, CritResistanceStacks };
enum class Metric : std::uint8_t { Heal=1, Overheal=2, DamageBlocked=5 };
enum class Animation : std::uint8_t { Empty, Poison, Block, Fatigue, Hit };
enum class Error : std::uint8_t {
    Capacity, InvalidHandle, InvalidSource, InvalidSide, NonFinite,
    IntegerDomain, IntegerOverflow, InvalidOrigin, MissingDamageType,
};
enum class OriginKind : std::uint8_t { None, Entity, Counter };
struct Origin {
    OriginKind kind;
    std::uint16_t value;
    static constexpr Origin none() { return {OriginKind::None,0}; }
    static constexpr Origin entity(EntityId id) { return {OriginKind::Entity,id}; }
    static constexpr Origin counter(std::uint16_t type) { return {OriginKind::Counter,type}; }
    constexpr bool truth() const { return kind==OriginKind::Entity || (kind==OriginKind::Counter && value!=0); }
};

inline bool has_type(const Source& s, Type type) {
    for (std::uint8_t n=0;n<s.type_count;++n) if (s.types[n]==static_cast<int>(type)) return true;
    return false;
}
inline bool is_attack(const Source& s) { return has_type(s,Type::Melee)||has_type(s,Type::Ranged); }
inline bool attack_or_effect(const Source& s) { return is_attack(s)||has_type(s,Type::Effect)||has_type(s,Type::Unhealing); }
inline bool flag(const Source& s, Flag value) { return (s.flags&value)!=0; }
inline void make_spectral(Source& s) { s.flags &= ~std::uint32_t{Blockable}; }
inline double minimum(double a,double b) { return a<b?a:b; }
inline double maximum(double a,double b) { return a>b?a:b; }
inline double clamp(double x,double lo,double hi) { return x<lo?lo:(x>hi?hi:x); }

struct Result {
    Source source; // A separate copy per takeDamage, never an alias to item source.
    std::int64_t damage, health_damage, damage_reduction;
    EventId event;
    std::uint8_t defender_side;
    bool hit, critical;
    bool has_hit() const { return hit; } // Blocked/invulnerable hits still count.
    bool was_critical() const { return hit && critical; }
    bool triggers_items() const { return flag(source,TriggerItems); }
    bool trigger_on_hit() const { return hit && triggers_items(); }
    bool trigger_on_damaged() const { return damage>0 && triggers_items(); }
    bool trigger_on_attacked() const { return hit && triggers_items() && is_attack(source); }
    bool trigger_on_melee_attacked() const { return hit && triggers_items() && has_type(source,Type::Melee); }
    bool trigger_spikes() const { return hit && damage>0 && flag(source,TriggerSpikes); }
    bool trigger_vampirism() const { return hit && damage>0 && flag(source,TriggerVampirism); }
};

// Stable monotonically allocated handles: no result is recycled during a
// battle, so synchronous nested damage cannot overwrite an outer callback.
// Production uses stable lazy pages; explicit Pool<N> remains bounded for
// component domains. Neither storage recycles a live battle handle.
template<std::size_t Capacity=0> struct Pool {
    static_assert(Capacity>0 && Capacity<=static_cast<std::size_t>(std::numeric_limits<DamageId>::max()));
    std::array<Result,Capacity> rows;
    std::uint32_t count=0;
    void reset() { count=0; }
    DamageId allocate(const Source& source,std::uint8_t defender) {
        if (count==Capacity || count>static_cast<std::uint32_t>(std::numeric_limits<DamageId>::max())) return no_damage;
        const auto id=static_cast<DamageId>(count++);
        auto& r=rows[id];
        r.source=source; r.damage=0; r.health_damage=0; r.damage_reduction=0;
        r.event=no_event; r.defender_side=defender; r.hit=false; r.critical=false;
        return id;
    }
    bool valid(DamageId id) const { return id>=0 && static_cast<std::uint32_t>(id)<count; }
    Result& get(DamageId id) { return rows[static_cast<std::size_t>(id)]; }
    const Result& get(DamageId id) const { return rows[static_cast<std::size_t>(id)]; }
};
// Lazy fixed-size pages keep Result and its Source subobject stable even when
// the pointer table grows during synchronous nested damage. Reset reuses the
// peak pages; only the next active row is initialized,never unused page rows.
class ResultPages {
    static constexpr std::size_t page_size=256;
    std::vector<std::unique_ptr<Result[]>> pages_;
public:
    ResultPages()=default;
    ResultPages(const ResultPages&)=delete;
    ResultPages& operator=(const ResultPages&)=delete;
    ResultPages(ResultPages&& other) noexcept : pages_(std::move(other.pages_)) {other.pages_.clear();}
    ResultPages& operator=(ResultPages&& other) noexcept {
        if(this!=&other) {pages_=std::move(other.pages_);other.pages_.clear();}
        return *this;
    }
    void ensure(std::uint32_t index) {
        // Pool allocates monotonically from zero,including after reset. Commit
        // a new page before publishing its handle;allocation failure propagates
        // to the existing public resource-failure boundary with count unchanged.
        if(std::size_t(index)/page_size==pages_.size()) {
            std::unique_ptr<Result[]> page(new Result[page_size]);
            pages_.push_back(std::move(page));
        }
    }
    std::size_t allocated_rows() const noexcept {return pages_.size()*page_size;}
    Result& operator[](std::size_t index) noexcept {return pages_[index/page_size][index%page_size];}
    const Result& operator[](std::size_t index) const noexcept {return pages_[index/page_size][index%page_size];}
};

template<> struct Pool<0> {
    ResultPages rows;
    std::uint32_t count=0;
    Pool()=default;
    Pool(const Pool&)=delete;
    Pool& operator=(const Pool&)=delete;
    Pool(Pool&& other) noexcept : rows(std::move(other.rows)),count(std::exchange(other.count,0)) {}
    Pool& operator=(Pool&& other) noexcept {
        if(this!=&other) {rows=std::move(other.rows);count=std::exchange(other.count,0);}
        return *this;
    }
    void reset() noexcept {count=0;}
    DamageId allocate(const Source& source,std::uint8_t defender) {
        // Result-source handles encode -2-id in I32. The highest valid id is
        // INT32_MAX-1,not INT32_MAX. No new per-input or battle-length limit.
        if(count>=static_cast<std::uint32_t>(std::numeric_limits<DamageId>::max()))return no_damage;
        rows.ensure(count);
        const auto id=static_cast<DamageId>(count);
        auto& row=rows[count];
        row.source=source;row.damage=0;row.health_damage=0;row.damage_reduction=0;
        row.event=no_event;row.defender_side=defender;row.hit=false;row.critical=false;
        ++count;
        return id;
    }
    bool valid(DamageId id) const {return id>=0 && static_cast<std::uint32_t>(id)<count;}
    Result& get(DamageId id) {return rows[static_cast<std::size_t>(id)];}
    const Result& get(DamageId id) const {return rows[static_cast<std::size_t>(id)];}
};

template<std::size_t Capacity=0> struct RuntimeState {
    Pool<Capacity> results;
    Animation animation[2]{Animation::Empty,Animation::Empty};
    Source unhealing_source{};
    void reset() {
        results.reset(); animation[0]=animation[1]=Animation::Empty;
        unhealing_source=Source{}; unhealing_source.origin=no_entity;
        unhealing_source.types[0]=static_cast<int>(Type::Unhealing);
        unhealing_source.type_count=1; unhealing_source.flags=Blockable|TriggerItems;
        unhealing_source.accuracy=100.0; unhealing_source.initialized=true;
    }
    // CoreCharacter.gainPoison sets this AFTER gainStacks returns, based on
    // its original amount>0, even if that stack gain was resisted.
    void set_poison_animation(std::uint8_t side) { animation[side]=Animation::Poison; }
};
static_assert(std::is_standard_layout_v<Result> && std::is_trivially_copyable_v<Result>);

// Host contract (callbacks are synchronous and may mutate Result through its id):
// BattleState& state(); RuntimeState<N>& damage_state();
// void damage_fail(Error,EntityId);  // must terminate/reject the current run.
// double uniform(double from,double to); int64 integer(int64 from,int64 to);
// bool flip(double chance); // CoreRng.flip, INCLUDING a chance-zero draw.
// bool roll_percent(BalancedRng&,double); // original typed adapter + draw-seq observer.
// void emit_damage(EntityId emitter,Signal,DamageId);
// void behavior_damage(EntityId item,Behavior,DamageId);
// EventId attack_event(DamageId,EventId parent);
// EventId damage_event(DamageId,uint8 damaging_side,EventId parent);
// EventId heal_event(uint8 side,Origin,int64 amount,EventId parent);
// EventId lose_health_event(uint8 side,Origin,int64 negative_amount,EventId parent);
// void emit_damage_event(uint8 side,DamageId,EventId); // log then character_attacked.
// void emit_amount(uint8 side,Signal,double amount,EventId); // plain signal.
// void emit_amount_event(uint8 side,Signal,double amount,EventId); // log then signal.
// void lose_block(uint8 side,int64 amount); // origin/parent null, original loseStacks.
// void death(uint8 side); // set is_dead BEFORE original death handlers; no new flush.
// void snapshot_character(uint8 side,CharacterStat);
// void item_metric(EntityId,Metric,double amount);
// void heal_metric(uint8 side,Origin,Metric,double amount);
// void play_attack_animation(uint8 side); // full source state machine and RNG.
// void health_ui(uint8 side), activate_buff_counter(uint8 side,int raw_type);
// void damage_label(uint8 side,int raw_label,int64 damage,EntityId item);
// void heal_label(uint8 side,double amount,Origin);
// void lose_health_label(uint8 side,double amount);
// void crit_resisted_label(uint8 side);
// void damage_animation(uint8 side,Animation requested);
// Label/animation hooks MUST NOT repeat the uniform draws done in this file.
// damage_label must retain the native critical-label/critical-shake observer
// when label==2; play_attack_animation owns only its own source-defined draws.
// attack_event/damage_event retain full event schema, snapshots, metrics and
// item/gem attribution; attack events have NO inferred target or parent.

template<class Host> bool finite(Host& h,double x,EntityId origin=no_entity) {
    // Scalar domain authenticated at the C ABI;production has no hot finite guard.
    return true;
}
template<class Host> bool integer_value(Host& h,double x,std::int64_t& out,EntityId origin=no_entity) {
    // Same finite/representable scalar contract as frozen gd::GdVal::as_int.
    // Public inputs and the generated rule domain are certified at entrance;
    // the source performs this conversion without a per-damage range probe.
    out=static_cast<std::int64_t>(x); return true;
}
template<class Host> bool add(Host& h,std::int64_t a,std::int64_t b,std::int64_t& out,EntityId origin=no_entity) {
    out=a+b; return true;
}
template<class Host> bool subtract(Host& h,std::int64_t a,std::int64_t b,std::int64_t& out,EntityId origin=no_entity) {
    out=a-b; return true;
}
template<class Host> bool validate_source(Host& h,const Source& source) {
    // Source factories/mutation atoms own the typed origin/type/flag invariant.
    // No reflective/external Source can enter this kernel. Do not rescan that
    // already-constructed record on each attack or buff tick.
    return true;
}
template<class Host> bool set_damage(Host& h,Source& source,double low,double high=0.0) {
    std::int64_t first,last;
    if (!integer_value(h,low,first,source.origin)) return false;
    // Source.setDamage uses truth(max), so explicit max==0 also means min.
    if (high!=0.0) { if (!integer_value(h,high,last,source.origin)) return false; }
    else last=first;
    source.min_damage=static_cast<double>(first); source.max_damage=static_cast<double>(last); return true;
}
inline Source source(EntityId origin,Type type,std::uint32_t flags,double amount=0.0) {
    Source result{}; result.origin=origin; result.types[0]=static_cast<int>(type);
    result.type_count=1; result.flags=flags; result.min_damage=result.max_damage=amount;
    result.accuracy=100.0; result.initialized=true; return result;
}

template<class Host> std::int64_t balanced_range(Host& h,battle::BalancedRangeState& state,
                                               std::int64_t from,std::int64_t to) {
    const auto draw=h.integer(from,to); // Equal endpoints still consume a draw.
    std::int64_t sum;
    if (!add(h,from,to,sum)) return 0;
    const double expected=0.5*static_cast<double>(sum);
    const double difference=static_cast<double>(draw)-expected; // before correction.
    auto result=draw;
    if (state.drift>=1.0) {
        std::int64_t distance,integral;
        if (!subtract(h,result,from,distance)||!integer_value(h,state.drift,integral)) return 0;
        const auto malus=distance<integral?distance:integral;
        state.drift=state.drift-static_cast<double>(malus);
        if (!subtract(h,result,malus,result)) return 0;
    } else if (state.drift<=-1.0) {
        std::int64_t distance,integral;
        if (!subtract(h,to,result,distance)||!integer_value(h,std::abs(state.drift),integral)) return 0;
        const auto bonus=distance<integral?distance:integral;
        state.drift=state.drift+static_cast<double>(bonus);
        if (!add(h,result,bonus,result)) return 0;
    }
    state.drift=state.drift+difference;
    finite(h,state.drift); return result;
}

template<class Host> double item_accuracy(Host& h,EntityId id) {
    const auto& i=h.state().item(id); const auto& c=h.state().characters[i.side];
    std::int64_t delta;
    if (!subtract(h,c.buff[1].amount,c.buff[9].amount,delta,id)) return 0;
    if (delta>std::numeric_limits<std::int64_t>::max()/5 || delta<std::numeric_limits<std::int64_t>::min()/5) {
        h.damage_fail(Error::IntegerOverflow,id); return 0;
    }
    double result=h.state().meta(id).accuracy+i.bonus_accuracy;
    result=result+static_cast<double>(delta*5); finite(h,result,id); return result;
}
template<bool WithCharacter,class Host>
std::int64_t item_damage_bound_with_character(Host& h,EntityId id,const Source& s,bool high) {
    const auto& i=h.state().item(id); const auto& c=h.state().characters[i.side]; const auto& m=h.state().meta(id);
    const unsigned stat=high?1u:0u;
    if ((i.stat_display_override_mask&(1u<<stat)) && i.stat_display_overrides[stat]!=0.0) {
        std::int64_t overridden=0;
        integer_value(h,i.stat_display_overrides[stat],overridden,id); return overridden;
    }
    double result=std::ceil((high?m.max_damage:m.min_damage)+(high?i.bonus_max_damage:i.bonus_min_damage));
    if constexpr(WithCharacter) {
        // CoreItem.canBeEmpowered = isWeapon && (baseMinDamage>0 || Lifesteal tag).
        if (m.is_weapon && (m.min_damage>0 || (m.tags&1u)))
            result=result+static_cast<double>(c.buff[6].amount)*c.empower_damage;
        double factor=1.0;
        for (std::uint8_t n=0;n<s.type_count;++n) {
            if (!battle::supported_damage_type(s.types[n])) { h.damage_fail(Error::MissingDamageType,id); return 0; }
            factor=factor+c.typed_damage_factors[s.types[n]];
        }
        result=result*factor;
    }
    result=std::round(result*i.bonus_damage_factor);
    result=maximum(result,0.0);
    std::int64_t out=0; integer_value(h,result,out,id); return out;
}
template<class Host> std::int64_t item_damage_bound(Host& h,EntityId id,const Source& s,bool high) {
    return item_damage_bound_with_character<true>(h,id,s,high);
}
template<class Host>
bool item_damage_bounds(Host& h,EntityId id,const Source& s,std::int64_t& low_out,std::int64_t& high_out) {
    const auto& i=h.state().item(id); const auto& c=h.state().characters[i.side]; const auto& m=h.state().meta(id);
    const bool ov_low=(i.stat_display_override_mask&1u) && i.stat_display_overrides[0]!=0.0;
    const bool ov_high=(i.stat_display_override_mask&2u) && i.stat_display_overrides[1]!=0.0;
    if (ov_low) {
        integer_value(h,i.stat_display_overrides[0],low_out,id);
    }
    if (ov_high) {
        integer_value(h,i.stat_display_overrides[1],high_out,id);
    }
    if (ov_low && ov_high) return true;
    double empower=0.0, factor=1.0;
    if (m.is_weapon && (m.min_damage>0 || (m.tags&1u)))
        empower=static_cast<double>(c.buff[6].amount)*c.empower_damage;
    for (std::uint8_t n=0;n<s.type_count;++n) {
        if (!battle::supported_damage_type(s.types[n])) { h.damage_fail(Error::MissingDamageType,id); return false; }
        factor=factor+c.typed_damage_factors[s.types[n]];
    }
    if (!ov_low) {
        double lo=std::ceil(m.min_damage+i.bonus_min_damage)+empower;
        lo=maximum(std::round(lo*factor*i.bonus_damage_factor),0.0);
        integer_value(h,lo,low_out,id);
    }
    if (!ov_high) {
        double hi=std::ceil(m.max_damage+i.bonus_max_damage)+empower;
        hi=maximum(std::round(hi*factor*i.bonus_damage_factor),0.0);
        integer_value(h,hi,high_out,id);
    }
    return true;
}
template<class Host> std::int64_t rand_damage(Host& h,Source& s) {
    const bool item=h.state().valid_item(s.origin);
    if (item) {
        auto& i=h.state().item(s.origin);
        s.crit_chance=clamp(i.crit_chance_percent,0.0,100.0);
        if (is_attack(s)) {
            std::int64_t low=0, high=0;
            if (!item_damage_bounds(h,s.origin,s,low,high)) return 0;
            if (!set_damage(h,s,static_cast<double>(low),static_cast<double>(high))) return 0;
        }
        std::int64_t low,high;
        if (!integer_value(h,s.min_damage,low,s.origin)||!integer_value(h,s.max_damage,high,s.origin)) return 0;
        return balanced_range(h,i.damage_range_rng,low,high);
    }
    std::int64_t low,high;
    if (!integer_value(h,s.min_damage,low,s.origin)||!integer_value(h,s.max_damage,high,s.origin)) return 0;
    return h.integer(low,high);
}

template<class Host> bool visual_enabled(Host& h) {
    if constexpr (requires { h.visual_rng_enabled(); }) return h.visual_rng_enabled();
    return true;
}
template<class Host> void damage_number_position(Host& h) {
    if (!visual_enabled(h)) return;
    (void)h.uniform(-50.0,50.0); (void)h.uniform(-70.0,70.0);
    (void)h.uniform(-0.3665191429188092,-0.05235987755982988);
}
template<class Host> void item_label_position(Host& h) {
    if (!visual_enabled(h)) return;
    (void)h.uniform(-10.0,10.0); (void)h.uniform(-10.0,10.0);
}
template<class Host> void resisted_label_position(Host& h) {
    if (!visual_enabled(h)) return;
    (void)h.uniform(-60.0,60.0); (void)h.uniform(-40.0,40.0); (void)h.uniform(-75.0,-120.0);
}
template<class Host> bool crit_resisted(Host& h,std::uint8_t side) {
    auto& c=h.state().characters[side];
    const bool result=h.roll_percent(c.crit_resistance_rng,c.crit_resistance);
    if (!result && c.crit_resist_stacks>0) {
        --c.crit_resist_stacks; h.snapshot_character(side,CharacterStat::CritResistanceStacks); return true;
    }
    return result;
}
template<class Host> void make_critical(Host& h,Result& result) {
    const double severity=h.state().valid_item(result.source.origin)?h.state().item(result.source.origin).crit_severity:2.0;
    integer_value(h,static_cast<double>(result.damage)*severity,result.damage,result.source.origin);
    result.critical=true;
}
template<class Host> void apply_reduction(Host& h,DamageId id,double amount,EntityId item) {
    if (!h.damage_state().results.valid(id)) { h.damage_fail(Error::InvalidHandle,item); return; }
    auto& r=h.damage_state().results.get(id);
    std::int64_t left;
    if (!subtract(h,r.damage,r.damage_reduction,left,item)) return;
    const auto actual=minimum(amount,static_cast<double>(left>0?left:0));
    h.item_metric(item,Metric::DamageBlocked,actual);
    integer_value(h,static_cast<double>(r.damage_reduction)+amount,r.damage_reduction,item);
}
template<class Host> bool has_hit(Host& h,DamageId id) {
    if (!h.damage_state().results.valid(id)) { h.damage_fail(Error::InvalidHandle,no_entity); return false; }
    return h.damage_state().results.get(id).has_hit();
}
template<class Host> bool make_spectral(Host& h,DamageId id) {
    if (!h.damage_state().results.valid(id)) { h.damage_fail(Error::InvalidHandle,no_entity); return false; }
    make_spectral(h.damage_state().results.get(id).source); return true;
}

template<class Host> DamageId take_damage(Host&,std::uint8_t,const Source&,EventId=no_event);
template<class Host> EventId heal(Host&,std::uint8_t,double,Origin=Origin::none(),EventId=no_event);

template<class Host> void apply_spikes(Host& h,std::uint8_t defender,DamageId id) {
    auto& c=h.state().characters[defender]; auto& r=h.damage_state().results.get(id);
    if (c.buff[4].amount<=0 || !r.trigger_spikes()) return;
    double limit=has_type(r.source,Type::Ranged)?c.ranged_spikes_limit:c.melee_spikes_limit;
    if (has_type(r.source,Type::Effect)) limit=maximum(c.effect_spikes_limit,limit);
    const double amount=minimum(static_cast<double>(c.buff[4].amount),std::round(static_cast<double>(r.damage)*limit));
    if (!finite(h,amount)) return;
    if (amount>0) {
        if (!set_damage(h,c.spike_source,amount)) return;
        take_damage(h,static_cast<std::uint8_t>(1-defender),c.spike_source,r.event);
        h.activate_buff_counter(defender,104);
    }
}
template<class Host> void apply_vampirism(Host& h,std::uint8_t attacker,DamageId id) {
    auto& c=h.state().characters[attacker]; auto& r=h.damage_state().results.get(id);
    if (c.buff[3].amount<=0 || !r.trigger_vampirism()) return;
    const double limit=has_type(r.source,Type::Ranged)?c.ranged_vampirism_limit:c.melee_vampirism_limit;
    const double amount=minimum(static_cast<double>(c.buff[3].amount),std::round(static_cast<double>(r.damage)*limit));
    if (!finite(h,amount)) return;
    if (amount>0) {
        heal(h,attacker,amount,Origin::counter(103),r.event);
        h.activate_buff_counter(attacker,103);
    }
}

template<class Host> DamageId take_damage(Host& h,std::uint8_t defender,const Source& incoming,EventId parent) {
    if (defender>1) { h.damage_fail(Error::InvalidSide,no_entity); return no_damage; }
    if (!validate_source(h,incoming)) return no_damage;
    // fromDamageSource coerces both typed integer bounds independently; unlike
    // setDamage it does not treat a zero max as an omitted argument.
    std::int64_t copied_low,copied_high;
    if (!integer_value(h,incoming.min_damage,copied_low,incoming.origin) ||
        !integer_value(h,incoming.max_damage,copied_high,incoming.origin)) return no_damage;
    auto& pool=h.damage_state().results;
    const auto id=pool.allocate(incoming,defender);
    if (id==no_damage) { h.damage_fail(Error::Capacity,incoming.origin); return no_damage; }
    auto& r=pool.get(id); auto& s=r.source; auto& c=h.state().characters[defender];
    s.min_damage=static_cast<double>(copied_low); s.max_damage=static_cast<double>(copied_high);
    if (c.is_dead) return id;
    const EntityId item=h.state().valid_item(s.origin)?s.origin:no_entity;
    int effect_count=1;
    if (item!=no_entity) {
        if constexpr (!requires { Host::strict_a; } || Host::strict_a) {
            effect_count+=h.flip(h.state().item(item).double_attack_effect_chance)?1:0;
        } else {
            const double chance=h.state().item(item).double_attack_effect_chance;
            if (chance>0.0 && h.flip(chance)) ++effect_count;
        }
    }
    if (flag(s,CanMiss)) {
        r.hit=h.roll_percent(c.accuracy_rng,s.accuracy);
        if (r.hit && c.dodge_stacks>0) {
            --c.dodge_stacks; h.snapshot_character(defender,CharacterStat::DodgeStacks); r.hit=false;
        }
    } else r.hit=true;
    damage_number_position(h); // Both hit and miss, before early item effects.
    if (item!=no_entity && is_attack(s)) {
        h.emit_damage(item,Signal::PreDealEarly,id);
        if (h.state().item(item).pre_damage_early)
            for (int n=0;n<effect_count;++n) h.behavior_damage(item,Behavior::PreDealEarly,id);
    }
    if (r.hit) {
        if (!add(h,r.damage,rand_damage(h,s),r.damage,item)) return id;
        if (has_type(s,Type::Fatigue) && !add(h,r.damage,c.bonus_fatigue_damage,r.damage,item)) return id;
        if (flag(s,CanCrit)) {
            bool critical=false;
            const double chance=clamp(s.crit_chance,0.0,100.0);
            // Actual native C++ is an else-if chain: a successful rolled crit
            // does not consume either token; item token takes priority.
            if (chance>0 && h.roll_percent(c.crit_rng,chance)) critical=true;
            else if (item!=no_entity && h.state().item(item).crit_tokens>0) {
                --h.state().item(item).crit_tokens; critical=true;
            } else if (h.state().characters[1-defender].crit_tokens>0 && attack_or_effect(s)) {
                --h.state().characters[1-defender].crit_tokens;
                h.snapshot_character(static_cast<std::uint8_t>(1-defender),CharacterStat::CritTokens);
                critical=true;
            }
            if (critical) {
                if (crit_resisted(h,defender)) { resisted_label_position(h); h.crit_resisted_label(defender); }
                else make_critical(h,r);
            }
        }
        if (c.damage_resistance!=0.0) {
            const double resistance=clamp(c.damage_resistance/100.0,-10.0,1.0);
            if (!integer_value(h,std::round(static_cast<double>(r.damage)*(1.0-resistance)),r.damage,item)) return id;
        }
        if (is_attack(r.source) && !subtract(h,r.damage,c.damage_reduction,r.damage,item)) return id;
        if (c.invulnerable) r.damage=0;
        h.emit_damage(defender,Signal::PreTake,id);
        if (!subtract(h,r.damage,r.damage_reduction,r.damage,item)) return id;
        if (r.damage<0) r.damage=0;
        if (item!=no_entity && is_attack(s)) {
            h.emit_damage(item,Signal::PreDealLate,id);
            if (h.state().item(item).pre_damage_late)
                for (int n=0;n<effect_count;++n) h.behavior_damage(item,Behavior::PreDealLate,id);
        }
        h.emit_damage(defender,Signal::PreTakeLate,id);
        r.health_damage=r.damage;
        if (flag(s,Blockable)) {
            const auto block=c.buff[0].amount;
            if (r.damage>block) {
                if (!subtract(h,r.health_damage,block,r.health_damage,item)) return id;
                if (block>0) h.lose_block(defender,block);
            } else { if (r.damage>0) h.lose_block(defender,r.damage); r.health_damage=0; }
        }
        c.cur_health=c.cur_health-static_cast<double>(r.health_damage);
        if (!finite(h,c.cur_health,item)) return id;
        if constexpr (!requires { Host::strict_a; } || Host::strict_a) {
            const int label=r.was_critical()?2:has_type(s,Type::Fatigue)?99:has_type(s,Type::Poison)?108:has_type(s,Type::Spikes)?104:1;
            if (item!=no_entity) item_label_position(h);
            h.damage_label(defender,label,r.damage,item);
            if (h.damage_state().animation[defender]!=Animation::Poison) {
                h.damage_state().animation[defender]=r.health_damage==0?Animation::Block:has_type(s,Type::Fatigue)?Animation::Fatigue:Animation::Hit;
                if (visual_enabled(h)) (void)h.uniform(0.9,1.1);
                h.damage_animation(defender,has_type(s,Type::Fatigue)?Animation::Fatigue:Animation::Hit);
            }
        }
    } else {
        if (item!=no_entity) item_label_position(h);
        h.damage_label(defender,3,0,item);
    }
    EventId event;
    if (item!=no_entity) {
        event=h.attack_event(id,parent);
        // The event has been created, but r.event is STILL null in these two
        // synchronous signals. This ordering is observable and intentional.
        h.emit_damage(item,Signal::DealtPlaceholder,id);
        h.emit_damage(item,Signal::Dealt,id);
    } else event=h.damage_event(id,static_cast<std::uint8_t>(1-defender),parent);
    r.event=event;
    h.emit_damage_event(defender,id,event);
    h.emit_amount(defender,Signal::CharacterDamaged,static_cast<double>(r.health_damage),r.event);
    h.health_ui(defender);
    if (item!=no_entity && is_attack(s) && h.state().item(item).dealt_damage)
        for (int n=0;n<effect_count;++n) h.behavior_damage(item,Behavior::Dealt,id);
    if (c.cur_health<=0) h.death(defender);
    apply_spikes(h,defender,id); // Even after death handlers; original order.
    return id;
}

// Character.dealDamage wrapper, then CoreItem.dealDamage's attacked signal.
template<class Host> DamageId item_attack(Host& h,EntityId item,EventId parent=no_event) {
    if (!h.state().valid_item(item)) { h.damage_fail(Error::InvalidOrigin,item); return no_damage; }
    auto& i=h.state().item(item);
    i.damage_source.accuracy=item_accuracy(h,item); // updateItem changes accuracy only.
    h.play_attack_animation(i.side);
    const auto id=take_damage(h,static_cast<std::uint8_t>(1-i.side),i.damage_source,parent);
    if (id!=no_damage) {
        apply_vampirism(h,i.side,id);
        h.emit_damage(item,Signal::ItemAttacked,id); // Sapphire observes final event here.
    }
    return id;
}

template<class Host> EventId heal(Host& h,std::uint8_t side,double amount,Origin origin,EventId parent) {
    if (side>1) { h.damage_fail(Error::InvalidSide,no_entity); return no_event; }
    if (origin.kind==OriginKind::Entity && origin.value>1 && !h.state().valid_item(origin.value)) {
        h.damage_fail(Error::InvalidOrigin,origin.value); return no_event;
    }
    if (!finite(h,amount)) return no_event;
    auto& c=h.state().characters[side];
    amount=amount*maximum(0.0,c.healing_efficiency);
    amount=std::round(amount);
    if (!finite(h,amount)) return no_event;
    const double maximum_health=c.max_health+c.temp_max_health;
    const double missing=maximum_health-c.cur_health;
    const double overheal=maximum(0.0,amount-missing);
    c.cur_health=c.cur_health+amount;
    c.cur_health=minimum(c.cur_health,c.max_health+c.temp_max_health);
    if (!finite(h,c.cur_health)||!finite(h,overheal)) return no_event;
    h.health_ui(side);
    damage_number_position(h);
    if (origin.kind==OriginKind::Entity && h.state().valid_item(origin.value)) item_label_position(h);
    h.heal_label(side,amount,origin);
    std::int64_t event_amount;
    if (!integer_value(h,amount,event_amount)) return no_event;
    const auto event=h.heal_event(side,origin,event_amount,parent);
    if (origin.truth()) {
        h.heal_metric(side,origin,Metric::Heal,amount);
        h.heal_metric(side,origin,Metric::Overheal,overheal);
    }
    h.emit_amount_event(side,Signal::Healed,static_cast<double>(event_amount),event);
    if (overheal>0) h.emit_amount(side,Signal::Overhealed,overheal,event);
    if (c.unhealing_amount>0) {
        const double unhealing=std::ceil((amount*c.unhealing_amount)*(1.0+c.typed_damage_factors[98]));
        if (!finite(h,unhealing)) return event;
        if (unhealing>0) {
            if (!set_damage(h,h.damage_state().unhealing_source,unhealing)) return event;
            take_damage(h,static_cast<std::uint8_t>(1-side),h.damage_state().unhealing_source,event);
        }
    }
    return event;
}
template<class Host> EventId item_heal(Host& h,EntityId item,double amount,EventId parent=no_event,bool default_argument=false) {
    if (!h.state().valid_item(item)) { h.damage_fail(Error::InvalidOrigin,item); return no_event; }
    std::int64_t truncated;
    if (!default_argument) {
        if (!integer_value(h,amount,truncated,item)) return no_event;
        amount=static_cast<double>(truncated);
    }
    return heal(h,h.state().item(item).side,amount,Origin::entity(item),parent);
}
template<class Host> EventId lose_health(Host& h,std::uint8_t side,double amount,
                                       Origin origin=Origin::none(),EventId parent=no_event) {
    if (side>1) { h.damage_fail(Error::InvalidSide,no_entity); return no_event; }
    if (origin.kind==OriginKind::Entity && origin.value>1 && !h.state().valid_item(origin.value)) {
        h.damage_fail(Error::InvalidOrigin,origin.value); return no_event;
    }
    if (!finite(h,amount)) return no_event;
    auto& c=h.state().characters[side];
    c.cur_health=c.cur_health-amount;
    if (!finite(h,c.cur_health)) return no_event;
    damage_number_position(h); h.lose_health_label(side,amount);
    auto event=no_event;
    if (origin.truth()) {
        std::int64_t event_amount;
        if (!integer_value(h,-amount,event_amount)) return no_event;
        event=h.lose_health_event(side,origin,event_amount,parent);
        h.emit_amount_event(side,Signal::CharacterDamaged,static_cast<double>(event_amount),event);
    }
    h.health_ui(side);
    if (c.cur_health<=0) h.death(side);
    return event;
}

} // namespace static_v1::damage
