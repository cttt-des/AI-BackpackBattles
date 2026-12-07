// Private Thor Store/new/init/transport + actual shared effect body/take_damage.
// Exterior actor getters/signals/events are recording spies. Not whole469,
// Mana/stun/temporaryBlind/Session, nor a DLL/reference oracle.
#include "../runtime/damage_runtime.hpp"
#include "../generator/owned_effect_source_store.hpp"
#include "../runtime/numeric.hpp"
#include "../runtime/numeric_value.hpp"
#include <array>
#include <bit>
#include <cstdio>
#include <functional>
#include <immintrin.h>
#include <span>
#include <stdexcept>
#include <vector>

// The production generated Field enum/trait is deliberately not included:
// this thin Host supplies only the SAME owned-handle-cell interface.
namespace static_v1 {enum class Field : std::uint16_t {damage_source};}
namespace {
using namespace static_v1;
namespace dr=static_v1::damage;
unsigned checks=0;
void check(bool value,const char* message){++checks;if(!value)throw std::runtime_error(message);}
enum class Op {Character,Opponent,Uniform,Integer,Flip,Roll,Signal,Behavior,AttackEvent,
    DamageEvent,DamageEmit,Amount,UI,Death,AttackAnimation};
struct Record {Op op;int detail=0;DamageId result=no_damage;EventId parent=no_event;};

struct Host {
    enum class Domain {unsupported,damage};
    battle::BattleState s;
    dr::RuntimeState<32> storage;
    thor_sources::Store thor_effect_sources;
    std::function<void()> before_character;
    std::array<DamageId,2> handles={2,no_damage};
    EntityId character_value=0,opponent_value=1;
    bool valid=true;
    unsigned error=0;
    std::vector<Record> log;
    EventId next_event=100;
    std::function<void(EntityId,dr::Signal,DamageId)> on_signal;
    std::function<void(DamageId,EventId)> on_event;
    std::function<void()> before_target;
    Host() {
        check(s.reset(2),"actual active ItemState prefix");s.item_count=2;
        s.rng.core=RngStream::core_initialized(42);s.rng.math=RngStream::seeded(42);
        storage.reset();
        check(thor_effect_sources.begin_battle(2),"reserve actual two Thor ready instances");
        for(std::uint8_t side=0;side<2;++side) {
            auto& c=s.characters[side];c.id=side;c.side=side;c.opponent=1-side;
            c.max_health=c.cur_health=1000.0;c.healing_efficiency=c.empower_damage=1.0;
            c.melee_spikes_limit=c.melee_vampirism_limit=1.0;
            c.accuracy_rng=c.crit_rng=c.crit_resistance_rng=BalancedRng::defaults();
        }
        for(EntityId id=2;id<4;++id) {
            auto& item=s.item(id);item.id=id;item.side=id-2;item.item_id=469;item.meta_index=469;
            item.bonus_damage_factor=1.0;item.crit_severity=2.0;
            item.damage_source=dr::source(id,dr::Type::Melee,dr::All,1.0);
        }
    }
    template<Field F> DamageId& field(EntityId self) {
        static_assert(F==Field::damage_source);return handles[self-2];
    }
    void stop(Domain,unsigned value,EntityId){valid=false;error=value;}
    battle::BattleState& state(){return s;}
    dr::RuntimeState<32>& damage_state(){return storage;}
    [[noreturn]] void damage_fail(dr::Error,EntityId){throw std::runtime_error("unexpected engine failure");}
    EntityId rule_character(EntityId self) {
        if(before_character)before_character();
        log.push_back({Op::Character});return character_value;
    }
    EntityId rule_opponent(EntityId) {
        log.push_back({Op::Opponent});if(before_target)before_target();return opponent_value;
    }
    double uniform(double from,double to){log.push_back({Op::Uniform});return s.rng.core.randf_range(from,to);}
    I64 integer(I64 from,I64 to){
        log.push_back({Op::Integer});I64 value=0;
        check(s.rng.core.randi_range(from,to,value),"native integer draw domain");return value;
    }
    bool flip(double chance){log.push_back({Op::Flip});return s.rng.core.flip(chance);}
    bool roll_percent(BalancedRng& rng,double chance){log.push_back({Op::Roll});return rng.roll_percent(s.rng.core,chance);}
    void emit_damage(EntityId who,dr::Signal signal,DamageId result) {
        log.push_back({Op::Signal,int(signal),result});if(on_signal)on_signal(who,signal,result);
    }
    void behavior_damage(EntityId,dr::Behavior behavior,DamageId result){log.push_back({Op::Behavior,int(behavior),result});}
    EventId attack_event(DamageId result,EventId parent){
        const auto id=next_event++;log.push_back({Op::AttackEvent,id,result,parent});return id;
    }
    EventId damage_event(DamageId result,std::uint8_t,EventId parent){
        const auto id=next_event++;log.push_back({Op::DamageEvent,id,result,parent});return id;
    }
    EventId heal_event(std::uint8_t,dr::Origin,I64,EventId){throw std::runtime_error("unexpected heal/vampirism wrapper");}
    EventId lose_health_event(std::uint8_t,dr::Origin,I64,EventId){throw std::runtime_error("unexpected lose-health wrapper");}
    void emit_damage_event(std::uint8_t,DamageId result,EventId event){
        log.push_back({Op::DamageEmit,0,result,event});if(on_event)on_event(result,event);
    }
    void emit_amount(std::uint8_t,dr::Signal signal,double,EventId event){log.push_back({Op::Amount,int(signal),no_damage,event});}
    void emit_amount_event(std::uint8_t,dr::Signal,double,EventId){throw std::runtime_error("unexpected heal event");}
    void lose_block(std::uint8_t side,I64 amount){s.characters[side].buff[0].amount-=amount;}
    void death(std::uint8_t side){s.characters[side].is_dead=true;s.fight_ended=true;log.push_back({Op::Death});}
    void snapshot_character(std::uint8_t,dr::CharacterStat){}
    void item_metric(EntityId,dr::Metric,double){}
    void heal_metric(std::uint8_t,dr::Origin,dr::Metric,double){}
    void play_attack_animation(std::uint8_t){log.push_back({Op::AttackAnimation});}
    void health_ui(std::uint8_t){log.push_back({Op::UI});}
    void activate_buff_counter(std::uint8_t,int){}
    void damage_label(std::uint8_t,int,I64,EntityId){}
    void heal_label(std::uint8_t,double,dr::Origin){}
    void lose_health_label(std::uint8_t,double){}
    void crit_resisted_label(std::uint8_t){}
    void damage_animation(std::uint8_t,dr::Animation){}
#include "../generator/effect_damage_atoms.inc"
#include "../generator/thor_source_atoms.inc"
};


#if defined(__GNUC__)
#define THOR_NOINLINE __attribute__((noinline,noipa))
#else
#define THOR_NOINLINE __declspec(noinline)
#endif
THOR_NOINLINE DamageId actual_effect(Host& h,I64 amount,EventId parent,thor_sources::Ref ref) {
    return h.rule_thor_deal_effect_damage(2,amount,parent,ref);
}
THOR_NOINLINE DamageId direct_effect(Host& h,I64 amount,EventId parent,dr::Source& source) {
    return h.rule_deal_effect_damage_source(2,amount,parent,source);
}
thor_sources::Ref ready_source(Host& h,EntityId item) {
    const auto ref=h.rule_thor_source_new(item);
    return h.rule_thor_source_init(ref,item,I64{2},I64{12});
}
void same_source(const dr::Source& a,const dr::Source& b,const char* message) {
    check(a.origin==b.origin&&a.type_count==b.type_count&&a.flags==b.flags&&
      a.min_damage==b.min_damage&&a.max_damage==b.max_damage&&a.accuracy==b.accuracy&&
      a.crit_chance==b.crit_chance&&a.initialized==b.initialized,message);
    for(unsigned n=0;n<a.type_count;++n)check(a.types[n]==b.types[n],message);
}
void sparse_store_lifetime() {
    thor_sources::Store store;
    check(store.rows.values==nullptr&&store.rows.count==0,"no per-item/all-battle allocation at Store construction");
    check(store.begin_battle(128)&&store.rows.count==0,"reserve does not publish/init logical Source rows");
    std::vector<thor_sources::Ref> refs;
    dr::Source* first=nullptr;
    for(EntityId n=0;n<128;++n) {
        const auto ref=store.create(EntityId(n+2));refs.push_back(ref);
        check(ref!=thor_sources::null&&ref.index==n,"fresh stable identity including valid index0");
        if(!n)first=&store.assume_valid(ref);
        check(&store.assume_valid(refs[0])==first,"ready append never reallocates reserved backing");
        const auto& row=store.assume_valid(ref);
        check(row.origin==no_entity&&row.type_count==0&&row.flags==63&&row.accuracy==100.0&&
          row.min_damage==0&&row.max_damage==0&&row.crit_chance==0&&!row.initialized,"actual new constructor defaults");
    }
    check(store.create(200)==thor_sources::null,"one factory beyond certified ready count is refused");
    const auto capacity=store.rows.capacity();thor_sources::Store moved=std::move(store);
    check(moved.rows.count==128&&store.rows.count==0&&store.rows.values==nullptr&&store.ready_limit==0,"owning move without shallow copy");
    check(store.create(2)==thor_sources::null&&store.rows.values==nullptr,"moved-from Store cannot allocate without a new ready reservation");
    check(&moved.assume_valid(refs[0])==first,"index/pointer remains valid across owner move");
    moved.reset();check(moved.rows.count==0&&moved.rows.capacity()==capacity,"reset active prefix,retain allocation");
    // Old refs are out of domain after reset. No stale-ref dereference here.
    check(moved.begin_battle(1)&&moved.create(2)!=thor_sources::null&&moved.create(3)==thor_sources::null,
      "smaller new battle uses actual limit rather than retained spare capacity");
    check(moved.begin_battle(0)&&moved.rows.count==0,"empty battle retains no logical Source");
}
void independent_primary_secondary_and_result_copy() {
    Host h;const auto primary=h.s.item(2).damage_source;
    thor_sources::Ref field=thor_sources::null;
    check(field==thor_sources::null,"canonical generated field starts Null,not prepublished Source");
    field=ready_source(h,2);auto* alias=&h.thor_effect_sources.assume_valid(field);
    const auto second=ready_source(h,3);
    check(field!=second&&alias!=&h.thor_effect_sources.assume_valid(second),"two Thor instances never share a Source");
    check(alias->origin==2&&alias->types[0]==2&&alias->type_count==1&&alias->flags==63&&
      alias->min_damage==12&&alias->max_damage==12&&alias->accuracy==100.0&&alias->crit_chance==0&&alias->initialized,
      "original init:self,Effect2,Int12,maxNull,accuracy100;constructor flags63 not41");
    same_source(primary,h.s.item(2).damage_source,"second factory does not reset or alias primary Melee");
    h.before_character=[&]{check(alias->origin==2,"origin write precedes actual character getter");};
    const auto result=actual_effect(h,12,EventId{73},field);
    check(result!=no_damage&&&h.storage.results.get(result).source!=alias,"actual take_damage creates independent Result Source");
    const auto old=h.storage.results.get(result).source;
    h.s.characters[0].typed_damage_factors[2]=1.0;
    const auto next=actual_effect(h,12,EventId{74},field);
    check(next!=result&&alias->min_damage==24&&h.storage.results.get(result).source.min_damage==old.min_damage,
      "owned alias observes future update;old Result copy remains independent");
    same_source(primary,h.s.item(2).damage_source,"effect calls leave primary untouched");
    check(h.thor_effect_sources.assume_valid(second).min_damage==12,"other Thor's source stays independent");
    for(const auto& row:h.log)if(row.op==Op::Behavior)check(false,"Effect2 does not call direct attack leaf hooks");
    bool parent=false;for(const auto& row:h.log)if(row.op==Op::AttackEvent&&row.parent==73)parent=true;
    check(parent,"actual damage engine receives original mana parent");
}
void nested_damage_and_live_actors() {
    Host h;const auto ref=ready_source(h,2);bool nested=false;DamageId inner=no_damage;
    h.on_signal=[&](EntityId,dr::Signal signal,DamageId id) {
        if(signal==dr::Signal::PreTake&&!nested) {
            nested=true;check(id==0,"outer result allocated before synchronous listener");
            h.s.characters[0].typed_damage_factors[2]=1.0;
            inner=h.rule_thor_deal_effect_damage(2,12,EventId{81},ref);
        }
    };
    const auto outer=h.rule_thor_deal_effect_damage(2,12,EventId{80},ref);
    check(nested&&outer==0&&inner==1&&h.storage.results.count==2,"Bus exterior spy can synchronously nest real engine");
    check(h.storage.results.get(outer).source.min_damage==12&&h.storage.results.get(inner).source.min_damage==24&&
      h.thor_effect_sources.assume_valid(ref).min_damage==24,"nested owned update cannot overwrite outer Result source");
    Host live;const auto live_ref=ready_source(live,2);
    live.before_target=[&]{live.opponent_value=0;};
    live.rule_thor_deal_effect_damage(2,12,no_event,live_ref);
    check(live.storage.results.get(0).defender_side==0,"second virtual actor lookup is live after Source updates");
    Host nulls;const auto nr=ready_source(nulls,2);nulls.character_value=no_entity;nulls.opponent_value=no_entity;
    const auto rng=nulls.s.rng.core.get_state();
    check(nulls.rule_thor_deal_effect_damage(2,12,no_event,nr)==no_damage,"Null target skips actual take_damage");
    check(nulls.thor_effect_sources.assume_valid(nr).min_damage==0&&nulls.storage.results.count==0&&
      nulls.log.size()==2&&nulls.log[0].op==Op::Character&&nulls.log[1].op==Op::Opponent&&
      nulls.s.rng.core.get_state()==rng,"Null character writes source Int0 before separate Null target,no draw");
}
unsigned control(unsigned saved,unsigned mode) {
    return(saved&~(0x6000u|0x8000u|0x40u|0x3fu))|((mode&3u)<<13)|
      ((mode&4u)?0x8000u:0u)|((mode&8u)?0x40u:0u);
}
void transport_16csr_real_engine() {
    const auto saved=_mm_getcsr();
    for(unsigned mode=0;mode<16;++mode)for(unsigned scenario=0;scenario<4;++scenario) {
        Host actual,reference;const auto ref=ready_source(actual,2);
        auto source=dr::source(2,dr::Type::Effect,dr::All,12.0);
        for(auto* h:{&actual,&reference}) {
            h->s.characters[0].typed_damage_factors[2]=scenario==3?0x1p-1022:0.25;
            h->s.item(2).bonus_damage_factor=1.5;
            h->s.item(2).crit_chance_percent=scenario==2?100:0;
            h->s.characters[1].dodge_stacks=scenario==1?1:0;
            h->s.characters[1].crit_resist_stacks=scenario==2?1:0;
            h->s.characters[1].buff[4].amount=scenario==3?1:0;
            h->s.characters[1].effect_spikes_limit=1.0;
        }
        volatile I64 input=12;volatile EventId parent=90;
        _mm_setcsr(control(saved,mode));const auto a=actual_effect(actual,input,parent,ref);const auto ac=_mm_getcsr();
        _mm_setcsr(control(saved,mode));const auto b=direct_effect(reference,input,parent,source);const auto bc=_mm_getcsr();
        check(ac==bc,"complete MXCSR private transport equals same real shared body,16 independent controls");
        check(a==b&&actual.storage.results.count==reference.storage.results.count,"result handles/count equality");
        for(unsigned n=0;n<actual.storage.results.count;++n) {
            const auto& x=actual.storage.results.get(n);const auto& y=reference.storage.results.get(n);
            same_source(x.source,y.source,"real engine Source/flags/types equality");
            check(x.damage==y.damage&&x.health_damage==y.health_damage&&x.damage_reduction==y.damage_reduction&&
              x.hit==y.hit&&x.critical==y.critical&&x.event==y.event&&x.defender_side==y.defender_side,"actual result values/event parity");
        }
        check(actual.s.rng.core.get_state()==reference.s.rng.core.get_state()&&actual.s.rng.math.get_state()==reference.s.rng.math.get_state(),
          "full Core/Math RNG parity including flags63 miss/dodge/resist/spikes");
        check(actual.log.size()==reference.log.size(),"same complete exterior call sequence length");
        for(unsigned n=0;n<actual.log.size();++n) {
            const auto& x=actual.log[n];const auto& y=reference.log[n];
            check(x.op==y.op&&x.detail==y.detail&&x.result==y.result&&x.parent==y.parent,"same actual exterior call order/parent");
        }
        for(unsigned side=0;side<2;++side)check(actual.s.characters[side].cur_health==reference.s.characters[side].cur_health&&
          actual.s.characters[side].dodge_stacks==reference.s.characters[side].dodge_stacks&&
          actual.s.characters[side].crit_resist_stacks==reference.s.characters[side].crit_resist_stacks,"live health/token parity");
    }
    Host sticky;const auto ref=ready_source(sticky,2);
    _mm_setcsr(control(saved,0)|0x20u);actual_effect(sticky,12,no_event,ref);
    check((_mm_getcsr()&0x20u)!=0,"existing precision sticky survives;separate from independent control matrix");
    _mm_setcsr(saved);
}
void capacity_failure_and_old_guard_unchanged() {
    Host empty;check(empty.thor_effect_sources.begin_battle(0),"empty exact reserve");
    check(empty.rule_thor_source_new(2)==thor_sources::null&&!empty.valid&&
      empty.error==unsigned(dr::Error::Capacity),"uncertified extra factory fails,not fallback to primary");
    Host missing;missing.handles[0]=no_damage;
    check(missing.rule_deal_effect_damage_owned(2,I64{12},no_event)==no_damage&&!missing.valid&&missing.error==872,
      "old common-source missing-handle guard remains before shared body");
    check(missing.log.empty()&&missing.storage.results.count==0,"old failure does not dispatch/draw");
}
void packed_ready_count_before_assembly() {
    battle::BattleState state;
    abi::PackedItem player[3]{},opponent[1]{};
    player[0].item_id=469;player[0].n_gems=3;player[0].n_sockets=1;
    player[0].gems[0]=469;player[0].gems[1]=-1;player[0].gems[2]=469;
    player[1].item_id=469;player[1].storage=1;player[1].n_gems=1;player[1].gems[0]=469;
    player[2].item_id=516;player[2].n_gems=1;player[2].gems[0]=469;
    opponent[0].item_id=469;
    state.sides[0].input.items={player,3};state.sides[1].input.items={opponent,1};
    check(state.items.size()==0,"count is valid before any ItemState initialization");
    check(thor_sources::count_ready(state)==5,"nonstorage tops and all valid gems including excess;both sides");
    thor_sources::Store store;
    check(store.begin_battle(thor_sources::count_ready(state)),"reserve actual packed ready count");
    for(unsigned n=0;n<5;++n)check(store.create(static_cast<EntityId>(n+2))!=thor_sources::null,"one logical Source per real ready");
    check(store.create(9)==thor_sources::null,"no sixth construction or implicit ready growth");
    state.sides[0].input.items={};state.sides[1].input.items={};
    check(thor_sources::count_ready(state)==0&&store.begin_battle(0)&&store.rows.count==0,"next empty scene resets active prefix");
}
} // namespace
int main() {
    try {
        packed_ready_count_before_assembly();sparse_store_lifetime();independent_primary_secondary_and_result_copy();
        nested_damage_and_live_actors();transport_16csr_real_engine();capacity_failure_and_old_guard_unchanged();
        std::printf("{\"passed\":true,\"checks\":%u,\"mxcsr_modes\":16,\"scope\":\"private Store/init/transport;real shared damage/RNG;exterior event spies;not whole469\"}\n",checks);
        return 0;
    }catch(const std::exception& e){std::fprintf(stderr,"thor_source: %s (checks=%u)\n",e.what(),checks);return 1;}
}
