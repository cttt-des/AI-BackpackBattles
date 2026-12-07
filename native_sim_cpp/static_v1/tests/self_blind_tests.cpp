// Real selfBlind + giveStacks scalar wrapper + Buff gain/reflect recursion.
// Character dispatch,Bus/metric/label endpoints below are observed fixture
// wiring;this is not the complete EventBus,visual RNG or a battle receipt.
#include "../runtime/buff_runtime.hpp"
#include "../runtime/numeric.hpp"
#include <cstdio>
#include <functional>
#include <limits>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>
#include <xmmintrin.h>

using namespace static_v1;
namespace f=static_v1::buffs;
namespace {
unsigned checks=0;
void check(bool ok,const char* why) {++checks;if(!ok)throw std::runtime_error(why);}
struct Host {
    enum class Domain {buff,unsupported};
    std::unique_ptr<battle::BattleState> owned=std::make_unique<battle::BattleState>();
    battle::BattleState& s;
    f::Runtime stacks;
    EntityId selected_character=0,selected_opponent=1;
    unsigned character_calls=0,opponent_calls=0;
    std::string trace;
    std::vector<f::StackEvent> events;
    std::vector<f::Label> labels;
    std::function<void(std::uint8_t,std::int32_t,I64,EventId)> callback;
    Host():s(*owned) {
        check(s.reset(1),"allocate one real ItemState");s.item_count=1;
        auto& item=s.item(2);item.id=2;item.side=0;
        for(auto& power:item.buff_power)power=1.0;
        s.rng.core=RngStream::seeded(42);s.rng.math=RngStream::seeded(49);
        for(auto& character:s.characters)for(auto& buff:character.buff) {
            buff.max_stacks=10000;buff.timer.wait_time=1.0;buff.timer.time_left=-1.0;buff.timer_member_epoch=-1;
        }
        stacks.reset();
    }
    battle::BattleState& state() {return s;}
    battle::BuffState& blind(unsigned side) {return s.characters[side].buff[9];}
    EntityId rule_character(EntityId self) {check(self==2,"character dispatch receives actual self");++character_calls;trace+='C';return selected_character;}
    EntityId rule_opponent(EntityId self) {check(self==2,"opponent dispatch receives actual self");++opponent_calls;trace+='O';return selected_opponent;}
    I64 rule_character_stack(EntityId side,std::int32_t type) {return s.characters[side].buff[type-100].amount;}
    bool in_timer_pass() {return false;}
    bool native_frame_rng() {return true;}
    bool flip_percent(F64 chance) {trace+='f';return s.rng.core.flip(chance/100.0);}
    F64 amplification_chance(EntityId,int) {return 0.0;}
    int item_side(EntityId item) {return s.item(item).side;}
    void buff_counter(unsigned,int) {trace+='c';}
    void stack_metric(EntityId item,int type,I64,bool,f::Change) {
        check(item==2&&type==109,"actual Blind109/self item metric");trace+='m';
    }
    EventId create_stack_event(const f::StackEvent& event) {
        trace+='e';events.push_back(event);return static_cast<EventId>(events.size());
    }
    void log_stack_event(EventId) {trace+='l';}
    void buff_label(const f::Label& label) {labels.push_back(label);trace+=label.kind==f::LabelKind::Item?'i':'r';}
    void emit_stack_changed(std::uint8_t side,int type,I64 amount,EventId event) {
        trace+='s';
        check(type==109&&blind(side).amount>=amount,"gain state is live before synchronous Blind callback");
        check(!labels.empty()&&labels.back().kind==f::LabelKind::Item,"item label occurs before synchronous callback");
        if(callback)callback(side,type,amount,event);
    }
    void begin_delayed_logging() {trace+='D';}
    void flush_logging() {trace+='F';}
    I64 integer(I64,I64) {throw std::runtime_error("selfBlind must not enter random selector");}
    void stop(Domain,unsigned,EntityId) {throw std::runtime_error("shared Buff transition failure");}
#include "../generator/random_stack_atoms.inc"
#include "../generator/core_atoms.inc"
#include "../generator/self_blind_atoms.inc"
};
template<class N>void check_gain(N amount,F64 power,I64 expected,EventId parent) {
    Host h;h.s.item(2).buff_power[9]=power;
    const auto math=h.s.rng.math.get_state();
    auto core=h.s.rng.core;
    for(I64 n=0;n<expected;++n)(void)core.flip(0.0);
    const EventId event=h.rule_self_inflict_blind(2,amount,parent);
    check(event==1&&h.events.size()==1,"positive rounded amount creates actual Buff Stack event");
    check(h.blind(0).amount==expected&&h.blind(0).permanent_stacks==expected&&h.blind(1).amount==0,"own Character receives exact rounded permanent Blind");
    const auto row=h.events[0];
    check(row.type==109&&row.item==2&&row.parent==parent&&row.amount==expected&&!row.reflected,"actual event preserves Blind/self/parent/amount");
    check(h.character_calls==1&&h.opponent_calls==0,"one virtual Character lookup,never opponent");
    check(h.s.rng.core.get_state()==core.get_state()&&h.s.rng.math.get_state()==math,"only shared zero-percent reflect Core draws;no wrapper or Math draws");
    check(h.trace.front()=='C'&&h.trace.substr(h.trace.size()-5)=="cmeis"&&h.trace.find('D')==std::string::npos&&h.trace.find('F')==std::string::npos,
          "inherit logging mode and keep shared counter/metric/event/label/signal order");
}
void scalar_tags_and_raw_guard() {
    check_gain(I64{3},0.5,2,31);
    check_gain(F64{0.5},1.0,1,32); // Eager Int(amount) would lose this gain.
    check_gain(true,0.5,1,no_event);
    for(I64 amount:{I64{0},I64{-2}}) {
        Host h;h.s.item(2).buff_power[9]=-1.0;
        const auto core=h.s.rng.core.get_state();
        check(h.rule_self_inflict_blind(2,amount,17)==no_event,"raw nonpositive amount returns Null event before product");
        check(h.trace=="C"&&h.character_calls==1&&h.events.empty()&&h.blind(0).amount==0,"Character lookup still runs before raw positive guard");
        check(h.s.rng.core.get_state()==core,"guard has no reflect draws");
    }
    Host false_amount;
    check(false_amount.rule_self_inflict_blind(2,false)==no_event&&false_amount.trace=="C","Boolfalse preserves raw positive guard");
    Host rounds_zero;
    check(rounds_zero.rule_self_inflict_blind(2,F64{0.125})==no_event&&rounds_zero.trace=="C","positive fractional product that rounds0 still reaches real Buff no-op");
}
void virtual_target_and_ordinary_opponent_are_distinct() {
    Host own;own.selected_character=1;own.selected_opponent=0;
    check(own.rule_self_inflict_blind(2,I64{1},43)==1,"selected virtual Character result is used");
    check(own.blind(1).amount==1&&own.blind(0).amount==0&&own.opponent_calls==0,"self is not hardwired to item's side or computed from opponent");
    Host opponent;
    check(opponent.rule_atom_inflict_blind(2,I64{1},44)==1,"actual existing ordinary inflictBlind path also instantiated");
    check(opponent.character_calls==0&&opponent.opponent_calls==1&&opponent.blind(1).amount==1&&opponent.blind(0).amount==0,
          "ordinary inflictBlind uses opponent while self wrapper uses character");
}
void null_character_and_fp_argument_work() {
    Host h;h.selected_character=no_entity;
    const auto core=h.s.rng.core.get_state();
    check(h.rule_self_inflict_blind(2,F64{0.5},61)==no_event,"Null Character returns nullable Event");
    check(h.trace=="C"&&h.events.empty()&&h.s.rng.core.get_state()==core,"Null Character performs no Buff transition,signal or draw");
    // Both inputs are finite. Underflow/inexact observes the real product
    // before Null Character suppresses gainStacks' Int conversion/body.
    const auto saved=_mm_getcsr();_mm_setcsr((saved&~std::uint32_t{0xe07f})|0x1f80u);
    volatile F64 raw=std::numeric_limits<F64>::denorm_min();
    h.s.item(2).buff_power[9]=0.5;
    const auto result=h.rule_self_inflict_blind(2,F64(raw),62);
    const auto flags=_mm_getcsr();_mm_setcsr(saved);
    check(result==no_event&&h.events.empty(),"Null skips Int conversion and real gain after product/round");
    check((flags&0x10u)!=0,"Null Character still evaluates positive finite multiply/round argument work");
    Host opponent;opponent.selected_opponent=no_entity;
    opponent.s.item(2).buff_power[9]=0.5;
    const auto opponent_core=opponent.s.rng.core.get_state();
    _mm_setcsr((saved&~std::uint32_t{0xe07f})|0x1f80u);
    const auto other=opponent.rule_atom_inflict_blind(2,F64(raw),63);
    const auto opponent_flags=_mm_getcsr();_mm_setcsr(saved);
    check(other==no_event&&opponent.trace=="O"&&opponent.events.empty(),"ordinary Null opponent retains its separate dispatch and no Buff body");
    check(opponent.s.rng.core.get_state()==opponent_core&&(opponent_flags&0x10u)!=0,
          "ordinary inflictBlind also preserves finite argument FP work before Null return");
}
void synchronous_nesting_and_reflection() {
    Host h;bool first=true;
    h.callback=[&](std::uint8_t side,std::int32_t,I64,EventId parent) {
        if(!first)return;
        first=false;check(side==0&&h.blind(0).amount==1,"outer state published before callback");
        h.selected_character=1;
        check(h.rule_self_inflict_blind(2,true,parent)==2,"nested self call resolves changed virtual Character");
    };
    check(h.rule_self_inflict_blind(2,I64{1},71)==1,"outer event remains outer after nested gain");
    check(h.events.size()==2&&h.events[0].side==0&&h.events[0].parent==71&&h.events[1].side==1&&h.events[1].parent==1,
          "nested signal callback retains separate gain targets/events/parents");
    Host reflected;reflected.blind(0).reflect_chance_percent=100.0;
    check(reflected.rule_self_inflict_blind(2,I64{2},81)==no_event,"fully reflected outer gain retains nullable original event");
    check(reflected.blind(0).amount==0&&reflected.blind(1).amount==2,"actual shared Buff reflection recurses to other Character");
    check(reflected.events.size()==1&&reflected.events[0].reflected&&reflected.events[0].type==109&&reflected.events[0].parent==81,
          "recursive reflected event keeps original Blind and parent");
}
}
int main() {
    try {
        scalar_tags_and_raw_guard();virtual_target_and_ordinary_opponent_are_distinct();
        null_character_and_fp_argument_work();synchronous_nesting_and_reflection();
        std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"real selfBlind/giveStacks/Buff gain/reflection and RNG;mock Character/Bus/visual endpoints,not battle admission\"}\n",checks);
        return 0;
    } catch(const std::exception& error) {
        std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,error.what());return 1;
    }
}
