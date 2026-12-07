// Mechanism fixture: actual damage/Buff/EventStore/Bus and production atoms.
// Mock endpoints record callbacks/visual hooks. This is not a whole Mr leaf.
#include "../runtime/damage_runtime.hpp"
#include "../runtime/buff_runtime.hpp"
#include "../runtime/event_runtime.hpp"
#include "../runtime/visual_runtime.hpp"
#include "../runtime/numeric_value.hpp"
#include "../runtime/item_rules.hpp"
#include <array>
#include <bit>
#include <cstdio>
#include <functional>
#include <immintrin.h>
#include <limits>
#include <stdexcept>
#include <vector>

namespace {
using namespace static_v1;
using Signal=static_v1::item_rules::Signal;
namespace dr=static_v1::damage;
unsigned checks=0;
void check(bool v,const char* why){++checks;if(!v)throw std::runtime_error(why);}
bool bits(F64 a,F64 b){return std::bit_cast<std::uint64_t>(a)==std::bit_cast<std::uint64_t>(b);}
bool rng_equal(const RngStream& a,const RngStream& b){
    return a.pcg.state==b.pcg.state&&a.pcg.inc==b.pcg.inc&&a.current_seed==b.current_seed&&
        a.inc==b.inc&&a.randomized_flag==b.randomized_flag;
}
constexpr std::array<SignalKey,3> debuff_signals{
    SignalKey(catalog::signals::Key::character_poison_changed),
    SignalKey(catalog::signals::Key::character_blind_changed),
    SignalKey(catalog::signals::Key::character_cold_changed)};

struct Host {
    enum class Domain{unsupported,event,buff};
    battle::BattleState s;
    dr::RuntimeState<32> storage;
    dr::Source fatigue_source{};
    events::Runtime event;
    buffs::Runtime stacks;
    visual::Runtime visuals;
    EntityId live_opponent=1;
    F64 replay_util_time=0;
    bool valid=true;
    unsigned actor_calls=0;
    std::vector<int> order;
    std::vector<EventId> delivered;
    std::function<void(MethodId,const EventArgs&)> listener;
    Host(){
        check(s.reset(1),"actual ItemState storage");s.item_count=1;
        s.rng.core=RngStream::core_initialized(42);s.rng.math=RngStream::seeded(12345);
        storage.reset();event.reset(3);stacks.reset();visuals.initialize(true,false);
        s.item(2).id=2;s.item(2).side=0;s.item(2).item_id=s.item(2).meta_index=295;
        for(auto& v:s.item(2).buff_power)v=1.0;
        for(unsigned side=0;side<2;++side){
            auto& c=s.characters[side];c.id=side;c.side=side;c.opponent=1-side;
            c.max_health=c.cur_health=1000;c.healing_efficiency=c.empower_damage=1.0;
            c.accuracy_rng=c.crit_rng=c.crit_resistance_rng=BalancedRng::defaults();
            for(auto& b:c.buff){b.max_stacks=10000;b.timer.wait_time=1;b.timer.time_left=-1;b.timer_member_epoch=-1;}
        }
        fatigue_source.origin=no_entity;fatigue_source.types[0]=99;fatigue_source.type_count=1;
        fatigue_source.flags=dr::Blockable;fatigue_source.accuracy=100;fatigue_source.initialized=true;
    }
    void stop(Domain,unsigned,EntityId=no_entity){valid=false;}
    bool fight_ended()const{return !valid||s.fight_ended;}
    battle::BattleState& state(){return s;}
    dr::RuntimeState<32>& damage_state(){return storage;}
    [[noreturn]]void damage_fail(dr::Error,EntityId){throw std::runtime_error("damage failure");}
    EntityId rule_opponent(EntityId){++actor_calls;order.push_back(1);return live_opponent;}
    double uniform(double a,double b){return s.rng.core.randf_range(a,b);}
    I64 integer(I64 a,I64 b){I64 result=0;check(s.rng.core.randi_range(a,b,result),"actual integer draw");return result;}
    bool flip(double chance){return s.rng.core.flip(chance);}
    bool flip_percent(F64 chance){return s.rng.core.flip(chance/100.0);}
    bool roll_percent(BalancedRng& rng,double chance){return rng.roll_percent(s.rng.core,chance);}
    void emit_damage(EntityId,dr::Signal,DamageId){}
    void behavior_damage(EntityId,dr::Behavior,DamageId){throw std::runtime_error("fatigue is not Item damage");}
    EventId attack_event(DamageId,EventId){throw std::runtime_error("fatigue is not Item Attack");}
    EventId damage_event(DamageId id,std::uint8_t target,EventId parent){
        const auto& r=storage.results.get(id);check(r.source.origin==no_entity,"shared Source has no Item origin");
        const auto ev=event.events.create(s.time,1,events::Origin::buff(99),parent,target);
        auto* row=event.events.get(ev);row->params=events::damage_int;row->integer=r.damage;
        order.push_back(4);return ev;
    }
    EventId heal_event(std::uint8_t,dr::Origin,I64,EventId){throw std::runtime_error("unexpected heal");}
    EventId lose_health_event(std::uint8_t,dr::Origin,I64,EventId){throw std::runtime_error("unexpected lose health");}
    void emit_damage_event(std::uint8_t,DamageId,EventId){}
    void emit_amount(std::uint8_t,dr::Signal,double,EventId){}
    void emit_amount_event(std::uint8_t,dr::Signal,double,EventId){}
    void lose_block(std::uint8_t side,I64 amount){s.characters[side].buff[0].amount-=amount;}
    void death(std::uint8_t side){s.characters[side].is_dead=true;s.fight_ended=true;}
    void snapshot_character(std::uint8_t,dr::CharacterStat){}
    void item_metric(EntityId,dr::Metric,double){}
    void heal_metric(std::uint8_t,dr::Origin,dr::Metric,double){}
    void play_attack_animation(std::uint8_t){}
    void health_ui(std::uint8_t){}
    void activate_buff_counter(std::uint8_t,int){}
    void damage_label(std::uint8_t,int,I64,EntityId){}
    void heal_label(std::uint8_t,double,dr::Origin){}
    void lose_health_label(std::uint8_t,double){}
    void crit_resisted_label(std::uint8_t){}
    void damage_animation(std::uint8_t,dr::Animation){}
    void on_log(const events::Event&){}
    void dispatch(EntityId,MethodId method,const EventArgs& args){
        order.push_back(3);delivered.push_back(args.event);if(listener)listener(method,args);
    }
    EntityId rule_entity_emitter(EntityId id){return event.bus.entity_emitter(id);}
    void rule_connect_for_combat(EntityId self,EntityId emitter,SignalKey key,MethodId method){
        check(event.bus.connect(emitter,key,self,method),"actual Bus registration");
    }
    static EventArgs integer_arguments(EventId id,I64 amount){EventArgs args;args.event=id;args.integer=amount;return args;}
    EventId create_event(int type,events::Origin origin,EventId parent,int side){return event.events.create(s.time,type,origin,parent,side);}
    void log_stack_event(EventId id){event.emit(*this,no_entity,no_signal,id,{});}
    bool in_timer_pass(){return false;}
    bool native_frame_rng(){return true;}
    int item_side(EntityId id){return s.item(id).side;}
    void buff_counter(unsigned,int){}
    void stack_metric(EntityId,int,I64,bool,buffs::Change){}
    F64 amplification_chance(EntityId,int){return 0;}
    std::size_t random_index(std::size_t count){I64 result=0;check(s.rng.math.randi_range(0,I64(count-1),result),"actual Math index");return std::size_t(result);}
    void begin_delayed_logging(){event.mode=events::Logging::delayed;}
    void flush_logging(){event.flush(*this);}
    void buff_label(const buffs::Label& value){
        if(value.kind==buffs::LabelKind::Item)check(visuals.item_label(s,value.item)==visual::Status::ok,"actual item label draws");
        else{visual::Point p{};check(visuals.buff_label_position(s,p)==visual::Status::ok,"actual resist/protect position");(void)visuals.buff_label_direction(s);}
    }
    // BEGIN_PRODUCTION_add_int
template<auto Member,class N> void rule_character_add_int(EntityId target,N amount) {
    if(target==no_entity)return;
    auto& value=s.characters[target].*Member;
    value=numeric::as_int(numeric::add(value,amount));
}
    // END_PRODUCTION_add_int
    // BEGIN_PRODUCTION_add_fatigue
template<class N> void rule_character_add_fatigue_damage(EntityId target,N amount) {
    if(target==no_entity)return;
    rule_character_add_int<&battle::CharacterState::bonus_fatigue_damage>(target,amount);
    event.bus.emit(*this,target,101,{}); // fatigue_damage_changed, after assignment
}
    // END_PRODUCTION_add_fatigue
    // BEGIN_PRODUCTION_create_stack_event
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
    // END_PRODUCTION_create_stack_event
    // BEGIN_PRODUCTION_emit_stack_changed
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
        auto payload=integer_arguments(id,delta);
        event.emit(*this,side,signal,id,payload);
        if(event.error!=events::Error::none)stop(Domain::event,unsigned(event.error),side);
    }
    // END_PRODUCTION_emit_stack_changed
    // BEGIN_PRODUCTION_item_stack_gain
template<bool Temporary,class Key,class Amount,class Duration>
EventId rule_item_stack_gain(EntityId self,EntityId target,Key raw_type,
        Amount amount,Duration duration,EventId parent=no_event) {
    static_assert(numeric::is_scalar<Key>&&numeric::is_scalar<Amount>&&numeric::is_scalar<Duration>);
    I64 key;
    if constexpr(std::is_same_v<Key,F64>) {
        // Keep the explicit Float->Int annotation before even a non-positive
        // amount return;the conversion can carry source FP flags.
        volatile I64 converted=numeric::as_int(raw_type);key=converted;
    } else key=numeric::as_int(raw_type);
    if(!numeric::gt(amount,I64{0}))return no_event;
    if(key<I64{100}||key>I64{110}) {
        // The closed source buffPowers dictionary has only these Int keys.
        // Missing power:amount*Null -> Null,round(Null) -> Float+0. Do NOT
        // multiply amount by numeric0 (different FP work). Missing target
        // Buff then returns Null;its duration annotation is never executed.
        (void)numeric::round(F64{0.0});
        return no_event;
    }
    const auto type=static_cast<std::int32_t>(key);
    volatile F64 evaluated_round=numeric::round(numeric::mul(amount,s.item(self).buff_power[type-100]));
    const F64 rounded=evaluated_round;
    // Source still computed multiplication/round above on a Null receiver.
    if(target==no_entity)return no_event;
    const I64 count=numeric::as_int(rounded); // Character.gainStacks[Temporary]
    F64 actual_duration=-1.0;
    if constexpr(Temporary) {
        // The valid Buff callee enters its Float annotation even count<=0.
        volatile F64 converted=numeric::as_float(duration);actual_duration=converted;
    }
    const auto result=stacks.gain(*this,static_cast<std::uint8_t>(target),type,count,actual_duration,self,parent);
    if(!result)stop(Domain::buff,unsigned(result.status),self);
    return result.event;
}
    // END_PRODUCTION_item_stack_gain
    // BEGIN_PRODUCTION_give_stacks_temporary
template<class Key,class Amount,class Duration>
EventId rule_give_stacks_temporary(EntityId self,EntityId target,Key type,
        Amount amount,Duration duration,EventId parent=no_event) {
    return rule_item_stack_gain<true>(self,target,type,amount,duration,parent);
}
    // END_PRODUCTION_give_stacks_temporary
    // BEGIN_PRODUCTION_check_trigger_count
bool check_trigger_count(EntityId id, std::int64_t limit) {
    auto& i = s.item(id); const double time = replay_util_time + s.time;
    if (time > double(i.triggers_this_frame)) { i.triggers_this_frame = 1; i.last_trigger_time = time; }
    else if (++i.triggers_this_frame > limit) return false;
    return true;
}
    // END_PRODUCTION_check_trigger_count
#include "../generator/fatigue_atoms.inc"
#include "../generator/character_buff_fanout_atoms.inc"
#include "../generator/event_query_atoms.inc"
#include "../generator/mr_struggles_atoms.inc"
};

void fatigue_live_order(){
    Host h;check(h.event.bus.connect(1,101,2,9),"fatigue changed listener");
    h.listener=[&](MethodId method,const EventArgs& args){
        check(method==9&&args.event==no_event,"101 carries no Event");
        check(h.s.characters[1].bonus_fatigue_damage==2,"assignment before callback");
        h.live_opponent=0;h.fatigue_source.min_damage=h.fatigue_source.max_damage=7;
    };
    h.rule_item_inflict_fatigue(2,I64{2});
    check(h.actor_calls==2&&h.order==std::vector<int>({1,3,1,4}),"two virtual reads around callback,then damage");
    check(h.storage.results.count==1&&h.s.characters[0].cur_health==993,"callback retarget/current shared source");
    const auto& r=h.storage.results.get(0);const auto* row=h.event.events.get(r.event);
    check(r.source.min_damage==7&&row->parent==no_event&&row->origin.stack==99,"current Source copy/default parent/origin99");
    Host null;null.live_opponent=no_entity;const auto before=null.s.rng.core;
    null.rule_item_inflict_fatigue(2,I64{4});
    check(null.actor_calls==2&&null.storage.results.count==0&&rng_equal(null.s.rng.core,before),"Null keeps both lookups and suppresses bodies/draws");
    Host terminal;check(terminal.event.bus.connect(1,101,2,9),"terminal listener");
    terminal.listener=[&](MethodId,const EventArgs&){terminal.s.fight_ended=true;terminal.live_opponent=no_entity;};
    terminal.rule_item_inflict_fatigue(2,I64{0});
    check(terminal.actor_calls==2&&terminal.storage.results.count==0,"terminal during101 does not skip second getter");
    Host dead;dead.s.characters[1].is_dead=true;const auto dead_rng=dead.s.rng.core;
    dead.rule_item_inflict_fatigue(2,I64{1});
    check(dead.actor_calls==2&&dead.s.characters[1].bonus_fatigue_damage==1&&dead.storage.results.count==1,
          "dead nonnull target still gets increment and allocated Source-copy Result");
    check(rng_equal(dead.s.rng.core,dead_rng),"dead result returns before damage draws");
}
unsigned controls(unsigned saved,unsigned mode){return ((saved|0x1f80u)&~(0x6000u|0x8040u|0x3fu))|((mode&3u)<<13)|(((mode>>2)&1u)<<15)|(((mode>>3)&1u)<<6);}
[[gnu::noinline]] bool production_count(Host& h){return h.check_trigger_count(2,I64{10});}
// Fixed typed scalar transcription of frozen sh00:2250,not another Host atom.
// Volatile sum/cast preserve the actual source FP operations in this reference.
[[gnu::noinline]] bool frozen_count_reference(Host& h){
    auto& item=h.s.item(2);volatile F64 time=h.replay_util_time+h.s.time;
    volatile F64 count=static_cast<F64>(item.triggers_this_frame);
    if(time>count){item.triggers_this_frame=I64{1};item.last_trigger_time=time;}
    else{item.triggers_this_frame+=I64{1};if(item.triggers_this_frame>I64{10})return false;}
    return true;
}
void count_private_int10_and_fp(unsigned saved){
    struct Case{I64 count;F64 time,offset;};
    const std::array<Case,9> cases{{{0,0,0},{10,10,0},{10,10.25,0},{11,11,0},
        {11,0,40},{10,6,4},{10,6.5,4},{0,std::numeric_limits<F64>::denorm_min(),0},
        {10,1,9007199254740992.0}}};
    for(unsigned mode=0;mode<16;++mode)for(const auto& input:cases){
        Host h,reference;
        h.s.item(2).triggers_this_frame=reference.s.item(2).triggers_this_frame=input.count;
        h.s.item(2).last_trigger_time=reference.s.item(2).last_trigger_time=123.0;
        h.s.time=reference.s.time=input.time;h.replay_util_time=reference.replay_util_time=input.offset;
        const auto core=h.s.rng.core,math=h.s.rng.math;
        _mm_setcsr(controls(saved,mode));const bool got=production_count(h);const auto actual_csr=_mm_getcsr();
        _mm_setcsr(controls(saved,mode));const bool want=frozen_count_reference(reference);const auto expected_csr=_mm_getcsr();
        check(got==want&&h.s.item(2).triggers_this_frame==reference.s.item(2).triggers_this_frame,
              "existing count primitive matches frozen reset/increment/limit order");
        check(bits(h.s.item(2).last_trigger_time,reference.s.item(2).last_trigger_time)&&actual_csr==expected_csr,
              "live replayOffset+time/lastTriggerTime and16 FP controls");
        check(rng_equal(h.s.rng.core,core)&&rng_equal(h.s.rng.math,math),"count primitive does no Core/Math RNG work");
    }
    _mm_setcsr(saved);
    Host equal;equal.s.item(2).triggers_this_frame=10;equal.s.time=10;
    equal.s.item(2).last_trigger_time=37;
    check(!production_count(equal)&&equal.s.item(2).triggers_this_frame==11&&equal.s.item(2).last_trigger_time==37,
          "time equals count increments to11 and rejects;last time unchanged");
    Host offset;offset.s.item(2).triggers_this_frame=11;offset.replay_util_time=40;
    check(production_count(offset)&&offset.s.item(2).triggers_this_frame==1&&offset.s.item(2).last_trigger_time==40,
          "ReplayUtil offset participates even when battle time zero");
    Host callbacks;std::vector<bool> accepted;
    check(callbacks.event.bus.connect(0,debuff_signals[0],2,60),"real repeated callback connection");
    callbacks.listener=[&](MethodId method,const EventArgs& args){
        check(method==60&&args.event!=no_event,"actual callback Event context");accepted.push_back(production_count(callbacks));
    };
    const auto event=callbacks.event.events.create(0,108,events::Origin::item(2));
    auto args=Host::integer_arguments(event,1);
    const auto core=callbacks.s.rng.core,math=callbacks.s.rng.math;
    for(unsigned n=0;n<12;++n)callbacks.event.bus.emit(callbacks,0,debuff_signals[0],args);
    check(accepted.size()==12&&callbacks.s.item(2).triggers_this_frame==12,"continuous callbacks accumulate rather than reset each callback/frame");
    for(unsigned n=0;n<12;++n)check(accepted[n]==(n<10),"0 to10 admitted,11 and12 return false");
    check(rng_equal(callbacks.s.rng.core,core)&&rng_equal(callbacks.s.rng.math,math),"callback count path keeps complete RNG states");
}
void fatigue_reference_and_fp(unsigned saved){
    for(unsigned mode=0;mode<16;++mode)for(I64 amount:std::array<I64,4>{0,1,-1,3})for(I64 base:std::array<I64,2>{0,5}){
        Host h,reference;h.fatigue_source.min_damage=h.fatigue_source.max_damage=F64(base);
        reference.fatigue_source=h.fatigue_source;
        h.s.characters[1].bonus_fatigue_damage=reference.s.characters[1].bonus_fatigue_damage=2;
        h.s.characters[1].buff[0].amount=reference.s.characters[1].buff[0].amount=1;
        _mm_setcsr(controls(saved,mode));h.rule_item_inflict_fatigue(2,amount);const auto actual_csr=_mm_getcsr();
        _mm_setcsr(controls(saved,mode));reference.rule_character_add_fatigue_damage(reference.rule_opponent(2),amount);
        reference.rule_character_take_fatigue(reference.rule_opponent(2),2);const auto expected_csr=_mm_getcsr();
        check(h.valid&&actual_csr==expected_csr,"bridge FP equals two actual production calls");
        check(rng_equal(h.s.rng.core,reference.s.rng.core)&&rng_equal(h.s.rng.math,reference.s.rng.math),"complete Core/Math stream states");
        const auto& a=h.storage.results.get(0);const auto& b=reference.storage.results.get(0);
        check(a.damage==b.damage&&a.health_damage==b.health_damage&&bits(h.s.characters[1].cur_health,reference.s.characters[1].cur_health),"real damage/block/health pipeline");
    }
    _mm_setcsr(saved);
}
void event_duration_and_callback_lifetime(unsigned saved){
    for(unsigned mode=0;mode<16;++mode){
        Host h;const auto id=h.event.events.create(0,108,events::Origin::item(2));auto* row=h.event.events.get(id);
        _mm_setcsr(controls(saved,mode));auto value=h.rule_mr_duration_param_minus_one(id);
        check(value.is_int()&&value.integer()==-1&&_mm_getcsr()==controls(saved,mode),"absent duration exact Int-1,zero FP");
        row->params=events::duration_int;row->integer=9007199254740993LL;
        value=h.rule_mr_duration_param_minus_one(id);
        check(value.is_int()&&value.integer()==9007199254740993LL,"Int tag retains precision before later annotation");
        for(F64 duration:std::array<F64,4>{-0.0,0.0,2.5,std::bit_cast<F64>(std::uint64_t{1})}){
            row->params=events::duration_float;row->real=duration;value=h.rule_mr_duration_param_minus_one(id);
            check(!value.is_int()&&bits(value.floating(),duration),"raw Float bits survive all16 controls");
        }
        check(_mm_getcsr()==controls(saved,mode),"read never eagerly converts duration");
    }
    _mm_setcsr(saved);
    for(auto logging:{events::Logging::none,events::Logging::instant,events::Logging::delayed}){
        Host h;h.s.phase=battle::Phase::Prepare;
        for(unsigned repeat=0;repeat<2;++repeat)for(auto signal:debuff_signals)
            h.rule_connect_character_buff(2,0,0,signal,50);
        unsigned calls=0;h.listener=[&](MethodId method,const EventArgs& args){
            check(method==50&&args.event!=no_event&&args.integer==3,"symbolic Buff event payload incl LoggingNone");
            const auto* row=h.event.events.get(args.event);check(row->type==108,"Event.type not SignalKey");
            const auto saved_parent=args.event;
            const auto value=h.rule_mr_duration_param_minus_one(saved_parent);
            check(!value.is_int()&&value.floating()==2.5,"live temporary duration");
            for(unsigned i=0;i<120;++i)h.event.events.create(0,0,events::Origin::none());
            check(h.event.events.get(saved_parent)==row&&row->type==108,"deque keeps outer callback Event stable through nested allocation");++calls;
        };
        h.event.mode=logging;
        h.event.bus.emit(h,0,SignalKey(catalog::signals::Key::blinding_light_ended),{});
        check(calls==0,"different symbolic no_event signal never enters Mr Debuff payload");
        const auto got=h.stacks.gain(h,0,108,3,2.5,2,no_event);
        check(bool(got)&&got.event!=no_event,"real Buff constructs nonnull temporary Event before emit");
        if(logging==events::Logging::delayed){check(calls==0&&h.event.pending.size()==1,"delayed event retained");h.event.flush(h);}
        check(calls==2,"repeat prepare duplicate listeners retained in all logging modes");
        check(h.rule_event_type(got.event)==108,"strict event getter returns Debuff type");
    }
    Host invalid;const auto value=invalid.rule_mr_duration_param_minus_one(no_event);
    check(!invalid.valid&&value.is_int(),"Null Event rejects strict scalar result");
    Host invalid_name;invalid_name.s.phase=battle::Phase::Prepare;
    invalid_name.rule_connect_character_buff(2,0,no_entity,debuff_signals[0],50);
    check(!invalid_name.valid,"Null second Character cannot fabricate fixed signalName");
}
void temporary_grant_real_primitive(){
    Host h;h.s.item(2).buff_power[8]=1.5;
    const auto parent=h.event.events.create(0,108,events::Origin::item(2));
    auto permanent=numeric_value::Value::from_int(-1);
    const auto first=numeric_value::visit(permanent,[&](auto duration){return h.rule_give_stacks_temporary(2,1,I64{108},I64{3},duration,parent);});
    check(first!=no_event&&h.s.characters[1].buff[8].amount==5,"actual multiply/round before annotation");
    check((h.event.events.get(first)->params&events::duration_float)==0&&h.event.events.get(first)->parent==parent,"missing Int-1 permanent/default source parent retained");
    auto temporary=numeric_value::Value::from_float(2.5);
    const auto second=numeric_value::visit(temporary,[&](auto duration){return h.rule_give_stacks_temporary(2,1,I64{108},I64{2},duration,parent);});
    check(second!=no_event&&(h.event.events.get(second)->params&events::duration_float)&&h.event.events.get(second)->real==2.5,"actual temporary Buff transport");
    check(h.s.characters[1].buff[8].amount==8&&h.s.characters[1].buff[8].permanent_stacks==5,"temporary and permanent ledgers distinct");
}
}
int main(){const auto saved=_mm_getcsr();try{
    fatigue_live_order();fatigue_reference_and_fp(saved);count_private_int10_and_fp(saved);event_duration_and_callback_lifetime(saved);temporary_grant_real_primitive();
    _mm_setcsr(saved);std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"production atoms plus exact extracted Character/Stack functions and real damage/Buff/EventStore/Bus;not wholeleaf/DLL\"}\n",checks);return 0;
}catch(const std::exception& e){_mm_setcsr(saved);std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,e.what());return 1;}}
