#include "../runtime/damage_runtime.hpp"
#include "../runtime/event_runtime.hpp"
#include "../runtime/compact_events.hpp"
#include "../runtime/numeric.hpp"
#include <bit>
#include <cstdio>
#include <functional>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>
#include <xmmintrin.h>
using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool ok,const char* text) {++checks;if(!ok)throw std::runtime_error(text);}
constexpr auto reincarnated=static_cast<std::uint16_t>(catalog::signals::SignalKey::reincarnated);
constexpr auto damaged=static_cast<std::uint16_t>(catalog::signals::SignalKey::character_damaged);
struct Host {
    enum class Domain {unsupported};
    std::unique_ptr<battle::BattleState> owned=std::make_unique<battle::BattleState>();
    battle::BattleState& s=*owned;
    events::Runtime event;
    std::vector<std::string> trace;
    std::function<void(MethodId,const EventArgs&)> callback;
    unsigned snapshots=0,deaths=0,health_ui_calls=0;
    bool fail=false;
    Host() {
        check(s.reset(1),"real Item and Character state");s.item_count=1;s.item(2).side=0;s.item(2).id=2;
        for(auto& c:s.characters){c.max_health=27.9;c.temp_max_health=0;c.cur_health=-3;c.is_dead=false;}
        s.rng.core=RngStream::seeded(1729);s.rng.math=RngStream::seeded(11);
        event.reset(3);check(event.bus.connect(0,reincarnated,2,1),"real reincarnated Bus listener");
    }
    battle::BattleState& state() {return s;}
    bool fight_ended() const {return false;}
    void stop(Domain,unsigned,EntityId) {fail=true;throw std::runtime_error("unsupported receiver");}
    EventId create_event(int type,events::Origin origin,EventId parent,int target=-999) {
        trace.push_back("create"+std::to_string(type));return event.events.create(0,type,origin,parent,target);
    }
    EntityId rule_character(EntityId item) {
        check(item==2,"factory snapshots actual self Item");++snapshots;trace.push_back("snapshot");
        check(event.events.values.back().params==events::health_int,"health parameter precedes virtual snapshot");
        return 0;
    }
    void on_log(const events::Event& row) {trace.push_back("log"+std::to_string(row.type));}
    void emit(EntityId target,std::uint16_t signal,EventId id) {
        EventArgs args;args.event=id;event.emit(*this,target,signal,id,args);
    }
    void dispatch(EntityId,MethodId method,const EventArgs& args) {
        trace.push_back(method==1?"reincarnated":"damaged");if(callback)callback(method,args);
    }
    // Peripheral endpoints for the real lose_health callback/death window.
    void damage_fail(damage::Error,EntityId) {throw std::runtime_error("damage primitive failure");}
    bool visual_rng_enabled() const {return false;}
    F64 uniform(F64,F64) {throw std::runtime_error("unexpected direct visual RNG");}
    void lose_health_label(std::uint8_t,F64) {trace.push_back("losslabel");}
    EventId lose_health_event(std::uint8_t side,damage::Origin,I64 amount,EventId parent) {
        const auto id=create_event(5,events::Origin::item(2),parent,side);
        event.events.get(id)->params=events::amount_int;event.events.get(id)->integer=amount;return id;
    }
    void emit_amount_event(std::uint8_t side,damage::Signal signal,F64,EventId id) {
        check(signal==damage::Signal::CharacterDamaged,"real loss emits damaged before death check");emit(side,damaged,id);
    }
    void health_ui(std::uint8_t) {++health_ui_calls;trace.push_back("lossUI");}
    void death(std::uint8_t side) {++deaths;s.characters[side].is_dead=true;}
#include "../generator/character_reincarnate_atoms.inc"
};
void event_order_and_nested_identity() {
    Host h;const auto core=h.s.rng.core.get_state(),math=h.s.rng.math.get_state();
    bool once=false;h.callback=[&](MethodId method,const EventArgs& args){
        if(method!=1)return;
        check(h.s.characters[0].cur_health==27.0,"listener sees double Int truncation completed");
        if(!once){once=true;h.rule_character_reincarnate(1,I64{4},false,2,args.event);}
    };
    const auto id=h.rule_character_reincarnate(0,F64{42.75},false,2,EventId{17});
    const auto row=*h.event.events.get(id);
    check(id==1&&h.event.events.count==2&&row.type==23&&row.target==-999,"original event handle and Null target survive nested creation");
    check(row.params==events::health_int&&row.integer==27&&row.origin.entity==2&&row.parent==17,"health Int/Item/parent retained");
    check(h.event.events.get(2)->parent==1&&h.s.characters[1].cur_health==4.0,"nested event uses distinct parent and target state");
    check(h.trace==std::vector<std::string>({"create23","snapshot","log23","reincarnated","create23","snapshot","log23"}),"factory snapshot then log/listener order");
    check(h.snapshots==2&&h.health_ui_calls==0&&h.s.rng.core.get_state()==core&&h.s.rng.math.get_state()==math,"only real snapshot lookup,no direct heal/UI/RNG pipeline");
    check(h.s.item(2).item_metrics[1]==0.0,"proven unobserved Int-only metric is not replaced by Float arithmetic");
    compact_events::Writer<256> writer(true);check(writer.write(row)==compact_events::Status::ok,"existing compact transport accepts named health bit");
    compact_events::Reader reader(writer.data(),writer.size());events::Event decoded;
    check(reader.read(decoded)==compact_events::Status::ok&&decoded.params==row.params&&decoded.integer==27&&decoded.parent==17,"health presence/payload lossless without Event layout change");
}
void null_negative_dead_and_delayed() {
    Host null;const auto saved=_mm_getcsr();_mm_setcsr(saved&~std::uint32_t{63});
    volatile F64 raw=1e300;const auto id=null.rule_character_reincarnate(no_entity,F64(raw),false,2,no_event);
    const auto flags=_mm_getcsr();_mm_setcsr(saved);
    check(id==no_event&&null.trace.empty()&&(flags&1)==0,"Null receiver skips callee Int annotation even for otherwise unsupported numeric value");
    Host negative;negative.s.characters[0].is_dead=true;
    negative.rule_character_reincarnate(0,I64{-5},false,2,no_event);
    check(negative.s.characters[0].cur_health==-5.0&&negative.s.characters[0].is_dead&&negative.event.events.get(1)->integer==-5,"no positive clamp,no is_dead reset");
    Host delayed;delayed.event.mode=events::Logging::delayed;
    const auto outer=delayed.rule_character_reincarnate(0,I64{7},false,2,no_event);
    check(outer==1&&delayed.event.pending.size()==1&&delayed.event.events.logged_count==0&&delayed.trace==std::vector<std::string>({"create23","snapshot"}),"delayed mode queues event without force flush");
    delayed.event.flush(delayed);check(delayed.trace.back()=="reincarnated","existing bus performs delayed delivery");
}
void actual_loss_callback_prevents_death() {
    Host h;h.s.characters[0].cur_health=5.0;
    check(h.event.bus.connect(0,damaged,2,2),"connect real damage callback");
    h.callback=[&](MethodId method,const EventArgs& args){if(method==2){
        check(h.s.characters[0].cur_health==-5.0&&!h.s.characters[0].is_dead,"damaged callback precedes final death decision");
        h.rule_character_reincarnate(0,I64{9},false,2,args.event);
    }};
    const auto loss=damage::lose_health(h,0,10.0,damage::Origin::entity(2),no_event);
    check(loss==1&&h.event.events.get(2)->parent==loss&&h.s.characters[0].cur_health==9.0&&h.deaths==0,"real loss primitive rechecks revived current health before death");
    check(h.health_ui_calls==1,"only original outer lose_health UI endpoint is mocked");
}
template<class Amount> __attribute__((noinline)) F64 reference(Amount raw,F64 maximum,F64 temporary) {
    volatile I64 first=static_cast<I64>(raw);
    volatile F64 max_sum=maximum+temporary;
    volatile F64 second_operand=static_cast<F64>(first);
    volatile F64 selected=max_sum<second_operand?max_sum:second_operand;
    volatile I64 second=static_cast<I64>(selected);
    return static_cast<F64>(second);
}
void fp_boundaries() {
    const auto saved=_mm_getcsr();
    for(unsigned rounding=0;rounding<4;++rounding)for(unsigned ftz=0;ftz<2;++ftz)for(unsigned daz=0;daz<2;++daz) {
        const auto mode=(saved&~std::uint32_t{0xe07f})|0x1f80u|(rounding<<13)|(ftz<<15)|(daz<<6);
        for(F64 input:{42.75,-3.75,0.25,9007199254740992.0}) {
            Host h;volatile F64 bound=27.9,temporary=0.0,raw=input;
            h.s.characters[0].max_health=bound;h.s.characters[0].temp_max_health=temporary;
            _mm_setcsr(mode);h.rule_character_reincarnate(0,F64(raw),false,2,no_event);
            const auto actual_flags=_mm_getcsr();const auto actual=h.s.characters[0].cur_health;
            _mm_setcsr(mode);const auto expected=reference(F64(raw),F64(bound),F64(temporary));
            const auto expected_flags=_mm_getcsr();_mm_setcsr(saved);
            check(std::bit_cast<std::uint64_t>(actual)==std::bit_cast<std::uint64_t>(expected)&&
                  (actual_flags&63)==(expected_flags&63),"double annotation/min/health Float matches primitive reference in16MXCSR modes");
        }
        Host integer;volatile I64 raw_integer=9007199254740993LL;
        volatile F64 integer_bound=9007199254741092.0,temporary=0.0;
        integer.s.characters[0].max_health=integer_bound;integer.s.characters[0].temp_max_health=temporary;
        _mm_setcsr(mode);integer.rule_character_reincarnate(0,I64(raw_integer),false,2,no_event);
        const auto actual_flags=_mm_getcsr();const auto actual=integer.s.characters[0].cur_health;
        _mm_setcsr(mode);const auto expected=reference(I64(raw_integer),F64(integer_bound),F64(temporary));
        const auto expected_flags=_mm_getcsr();_mm_setcsr(saved);
        check(std::bit_cast<std::uint64_t>(actual)==std::bit_cast<std::uint64_t>(expected)&&
              (actual_flags&63)==(expected_flags&63),"large original Int retains mixed min conversion/rounding flags in16modes");
    }
}
}
int main() {
    try {event_order_and_nested_identity();null_negative_dead_and_delayed();actual_loss_callback_prevents_death();fp_boundaries();
        std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"real reincarnate atom/EventBus/compact/loss callback and16MXCSR;mock snapshot/UI endpoints,not full take_damage or battle\"}\n",checks);return 0;
    }catch(const std::exception& e){std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,e.what());return 1;}
}
