// Actual effect_damage_atoms.inc + actual damage::take_damage. The recording
// Host follows stage0/damage_runtime_tests.cpp's interface;no damage algorithm
// is copied here. This is a mechanism fixture,not a DLL/full-battle oracle.
#include "../runtime/damage_runtime.hpp"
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
    enum class Domain {unsupported};
    battle::BattleState s;
    dr::RuntimeState<32> storage;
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
        for(std::uint8_t side=0;side<2;++side) {
            auto& c=s.characters[side];c.id=side;c.side=side;c.opponent=1-side;
            c.max_health=c.cur_health=1000.0;c.healing_efficiency=c.empower_damage=1.0;
            c.melee_spikes_limit=c.melee_vampirism_limit=1.0;
            c.accuracy_rng=c.crit_rng=c.crit_resistance_rng=BalancedRng::defaults();
        }
        for(EntityId id=2;id<4;++id) {
            auto& item=s.item(id);item.id=id;item.side=id-2;item.item_id=516;item.meta_index=516;
            item.bonus_damage_factor=1.0;item.crit_severity=2.0;
            item.damage_source=dr::source(id,dr::Type::Effect,dr::Blockable|dr::TriggerItems|dr::CanCrit,1.0);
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
        check(s.item(self).damage_source.origin==self,"origin write precedes virtual character lookup");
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
};

template<class H,class N> concept AcceptsAmount=requires(H& h,N value) {
    h.rule_deal_effect_damage_owned(EntityId{2},value,no_event);
};
template<class H> concept AcceptsThirdSource=requires(H& h) {
    h.rule_deal_effect_damage_owned(EntityId{2},F64{1},no_event,DamageId{2});
};
static_assert(AcceptsAmount<Host,I64>&&AcceptsAmount<Host,F64>);
static_assert(!AcceptsAmount<Host,bool>&&!AcceptsAmount<Host,numeric_value::Value>);
static_assert(!AcceptsThirdSource<Host>);

std::size_t count(const Host& h,Op op){std::size_t n=0;for(auto row:h.log)n+=row.op==op;return n;}
void check_no_attack_wrapper(const Host& h) {
    check(count(h,Op::AttackAnimation)==0,"dealEffectDamage adds no attacker animation");
    for(auto row:h.log)if(row.op==Op::Signal)
        check(row.detail!=int(dr::Signal::ItemAttacked),"dealEffectDamage adds no outer attacked signal");
}

void source_update_and_default_parent() {
    Host h;auto& source=h.s.item(2).damage_source;auto* alias=&source;
    source.origin=3;source.flags=dr::TriggerItems|dr::CanCrit;source.accuracy=17.25;
    h.s.characters[0].typed_damage_factors[2]=0.5;h.s.item(2).bonus_damage_factor=1.5;
    h.before_target=[&] {
        check(source.min_damage==7&&source.max_damage==7,"two multiplications then truncation occur BEFORE target lookup");
        check(source.flags==40&&source.accuracy==17.25&&source.types[0]==2,"updateEffect preserves flags/types/accuracy");
    };
    const auto id=h.rule_deal_effect_damage_owned(2,F64{3.5});
    check(h.valid&&id==0&&h.storage.results.count==1,"returns same allocated ResultId including valid0");
    const auto& r=h.storage.results.get(id);
    check(alias==&h.s.item(2).damage_source&&alias->min_damage==7,"owned Source is updated IN PLACE");
    check(&r.source!=alias&&r.source.origin==2&&r.source.min_damage==7,"Result has independent post-update source copy");
    check(r.damage==7&&r.health_damage==7,"unblocked effect result uses modified truncated damage");
    check(h.log[0].op==Op::Character&&h.log[1].op==Op::Opponent,"virtual character then opponent order");
    check(count(h,Op::Flip)==1&&count(h,Op::Integer)==1,"effect keeps zero-chance double-effect and equal-bound damage draws");
    for(auto row:h.log)if(row.op==Op::AttackEvent)check(row.parent==no_event,"omitted parent stays Null,not caller activation event");
    check_no_attack_wrapper(h);
}

void amount_edges_and_target_lifetimes() {
    for(const auto amount:std::array<F64,4>{0.0,-2.9,0.75,3.9}) {
        Host h;const auto before=h.s.rng.core.pcg.state;
        const auto id=h.rule_deal_effect_damage_owned(2,amount,EventId{73});
        const auto expected=static_cast<I64>(amount);
        check(h.s.item(2).damage_source.min_damage==F64(expected)&&h.s.item(2).damage_source.max_damage==F64(expected),
              "zero/negative/fractional bounds use Int truncation without clamp");
        check(id!=no_damage&&h.s.rng.core.pcg.state!=before,"zero final damage still executes RNG/event pipeline");
        bool event=false;for(auto row:h.log)if(row.op==Op::AttackEvent){event=true;check(row.parent==73,"explicit parent preserved");}
        check(event,"zero and negative amount do not skip event");
    }
    Host integer;integer.opponent_value=no_entity;
    integer.s.characters[0].typed_damage_factors[2]=0.25;
    check(integer.rule_deal_effect_damage_owned(2,I64{3})==no_damage&&integer.s.item(2).damage_source.min_damage==3,
          "I64 input promotes at original Float multiplication then Int boundary");
    Host missing;missing.opponent_value=no_entity;missing.s.item(2).crit_chance_percent=123;
    const auto before=missing.s.rng.core.pcg.state;
    check(missing.rule_deal_effect_damage_owned(2,F64{4.9})==no_damage,"Null target returns Source Null Result");
    check(missing.s.item(2).damage_source.min_damage==4&&missing.s.item(2).damage_source.crit_chance==100,
          "Null target does not suppress prior bound/crit writes");
    check(missing.storage.results.count==0&&missing.s.rng.core.pcg.state==before,"Null target allocates/draws nothing");
    Host signed_zero;signed_zero.opponent_value=no_entity;signed_zero.s.item(2).crit_chance_percent=-0.0;
    check(signed_zero.rule_deal_effect_damage_owned(2,I64{0})==no_damage&&
          std::bit_cast<std::uint64_t>(signed_zero.s.item(2).damage_source.crit_chance)==0x8000000000000000ull,
          "source Float crit write retains negative zero when clamp returns live value");
    Host dead;dead.s.characters[1].is_dead=true;dead.s.item(2).crit_chance_percent=37;
    const auto dead_rng=dead.s.rng.core.pcg.state;
    const auto dead_id=dead.rule_deal_effect_damage_owned(2,F64{4.9});
    check(dead_id==0&&dead.storage.results.count==1,"already-dead target still returns newly allocated source-copy Result");
    check(dead.s.item(2).damage_source.min_damage==4&&dead.s.item(2).damage_source.crit_chance==37,
          "owned update happens before dead-target early return");
    check(dead.s.rng.core.pcg.state==dead_rng&&count(dead,Op::AttackEvent)==0,"dead target returns before RNG/event");
    Host no_character;no_character.character_value=no_entity;no_character.opponent_value=no_entity;
    no_character.s.item(2).bonus_damage_factor=1.5;
    const auto csr=_mm_getcsr();
    check(no_character.rule_deal_effect_damage_owned(2,F64{0.75})==no_damage&&
          no_character.s.item(2).damage_source.min_damage==0,"Null character follows Source Null products then Int0");
    check((_mm_getcsr()&~0x3fu)==(csr&~0x3fu),"bridge never changes FP control bits");
}

void reentry_and_result_event_order() {
    Host h;bool nested=false;
    h.on_signal=[&](EntityId,dr::Signal signal,DamageId id) {
        if(signal==dr::Signal::DealtPlaceholder||signal==dr::Signal::Dealt)
            check(h.storage.results.get(id).event==no_event,"dealt callbacks see Result.event STILL Null");
        if(!nested&&id==0&&signal==dr::Signal::DealtPlaceholder) {
            nested=true;const auto inner=h.rule_deal_effect_damage_owned(2,F64{9},EventId{81});
            check(inner==1,"nested call obtains a fresh stable ResultId");
            check(h.storage.results.get(0).source.min_damage==2&&h.storage.results.get(1).source.min_damage==9,
                  "nested owned update cannot mutate outer source copy");
        }
    };
    h.on_event=[&](DamageId id,EventId event){check(h.storage.results.get(id).event==event,"character_attacked sees assigned Result.event");};
    const auto outer=h.rule_deal_effect_damage_owned(2,I64{2},EventId{77});
    check(outer==0&&nested&&h.storage.results.count==2,"outer returns same ID after synchronous nested damage");
    check(h.s.item(2).damage_source.min_damage==9,"outer bridge does not overwrite nested source update after returning");
    check(h.storage.results.get(outer).event!=no_event,"outer final event preserved");
}

void physical_source_keeps_its_pipeline() {
    Host h,reference;auto& item=h.s.item(2);auto& source=item.damage_source;
    source.types[0]=int(dr::Type::Melee);source.flags=dr::TriggerItems;
    item.pre_damage_early=item.pre_damage_late=item.dealt_damage=true;
    auto& ref_item=reference.s.item(2);auto& ref_source=ref_item.damage_source;
    ref_source.types[0]=int(dr::Type::Melee);ref_source.flags=dr::TriggerItems;
    ref_item.pre_damage_early=ref_item.pre_damage_late=ref_item.dealt_damage=true;
    // Frozen Source.randDamage re-evaluates physical weapon bounds on the
    // Result's independent Source copy. updateEffect's owned bounds remain2.
    h.before_target=[&] {
        check(source.min_damage==2&&source.max_damage==2,
              "owned updateEffect Int truncation precedes physical target lookup");
    };
    ref_source.min_damage=ref_source.max_damage=2;
    const auto expected_low=dr::item_damage_bound(reference,2,ref_source,false);
    const auto expected_high=dr::item_damage_bound(reference,2,ref_source,true);
    const auto ref_id=dr::take_damage(reference,1,ref_source,no_event);
    const auto id=h.rule_deal_effect_damage_owned(2,F64{2.9});
    check(id==0&&source.types[0]==int(dr::Type::Melee)&&source.flags==dr::TriggerItems,
          "method name does not replace real physical Source with Effect");
    check(source.min_damage==2&&source.max_damage==2,
          "physical Result-source recomputation does not overwrite owned updateEffect bounds");
    check(count(h,Op::Behavior)==3,"physical source retains all three existing engine behavior hooks");
    const auto& result=h.storage.results.get(id);const auto& direct=reference.storage.results.get(ref_id);
    check(result.source.min_damage==F64(expected_low)&&result.source.max_damage==F64(expected_high),
          "physical Result bounds use actual origin metadata/factors,not effect amount");
    check(result.source.min_damage==direct.source.min_damage&&result.source.max_damage==direct.source.max_damage&&
          result.damage==direct.damage&&result.health_damage==direct.health_damage&&result.event==direct.event,
          "physical Result bounds/roll/damage/event equal direct existing take_damage pipeline");
    check(h.s.rng.core.pcg.state==reference.s.rng.core.pcg.state&&
          item.damage_range_rng.drift==ref_item.damage_range_rng.drift,
          "physical effect wrapper adds no draw or balanced-range drift change");
    check(h.log.size()==reference.log.size()+2,"only character/opponent lookups precede direct physical pipeline");
    for(std::size_t index=0;index<reference.log.size();++index) {
        const auto& actual=h.log[index+2];const auto& expected=reference.log[index];
        check(actual.op==expected.op&&actual.detail==expected.detail&&actual.result==expected.result&&actual.parent==expected.parent,
              "physical synchronous callbacks/RNG/events preserve direct pipeline order");
    }
    check_no_attack_wrapper(h);
}

void unsupported_sources_fail_closed() {
    Host missing;missing.handles[0]=no_damage;
    check(missing.rule_deal_effect_damage_owned(2,F64{1})==no_damage&&!missing.valid&&missing.error==872,
          "Null real handle is not a synthesized Effect source");
    check(missing.log.empty()&&missing.storage.results.count==0,"missing source fails before getters and pipeline");
    Host alias;alias.handles[0]=3;
    check(alias.rule_deal_effect_damage_owned(2,F64{1})==no_damage&&!alias.valid,"non-self handle is not silently redirected to self backing");
    Host unready;unready.s.item(2).damage_source.initialized=false;
    check(unready.rule_deal_effect_damage_owned(2,I64{1})==no_damage&&!unready.valid,"uninitialized source remains unsupported");
}
} // namespace

int main() {
    try {
        source_update_and_default_parent();amount_edges_and_target_lifetimes();
        reentry_and_result_event_order();physical_source_keeps_its_pipeline();unsupported_sources_fail_closed();
        std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"owned_effect_damage_bridge\",\"battles\":0,\"dll_differential\":false}\n",checks);
        return 0;
    } catch(const std::exception& error) {
        std::fprintf(stderr,"effect_damage: %s (checks=%u)\n",error.what(),checks);return 1;
    }
}
