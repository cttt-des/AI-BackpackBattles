// Real private depth atoms + verbatim current tryUseMana + shared Buff use and
// EventStore. Exterior Character/label/metric/listener wiring is a fixture.
// Source poison/damage arithmetic remains the generator's responsibility:
// not whole Serpent/actual generated damage body,or a strict battle receipt.
#include "../runtime/buff_runtime.hpp"
#include "../runtime/event_runtime.hpp"
#include "../runtime/numeric.hpp"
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
void check(bool ok,const char* why) {++checks;if(!ok)throw std::runtime_error(why);}
struct Host {
    enum class Domain {buff,unsupported};
    std::unique_ptr<battle::BattleState> owned=std::make_unique<battle::BattleState>();
    battle::BattleState& s;
    buffs::Runtime stacks;
    events::EventStore store;
    EntityId selected_character=0;
    unsigned character_calls=0;
    I64 depth=0;
    std::string trace;
    std::function<void(EventId)> listener;
    Host():s(*owned) {
        check(s.reset(1),"allocate real ItemState");s.item_count=1;
        s.item(2).id=2;s.item(2).side=0;
        for(auto& ch:s.characters)for(auto& b:ch.buff) {
            b.max_stacks=10000;b.timer.wait_time=1.0;b.timer.time_left=-1;
            b.timer_member_epoch=-1;
        }
        s.characters[0].buff[5].amount=100;
        s.characters[0].buff[5].permanent_stacks=100;
        stacks.reset();
    }
    battle::BattleState& state() {return s;}
    EntityId rule_character(EntityId self) {
        check(self==2,"real self through virtual Character");++character_calls;trace+='C';return selected_character;
    }
    I64 rule_character_stack(EntityId side,int type) {return s.characters[side].buff[type-100].amount;}
    bool in_timer_pass() {return false;}
    bool native_frame_rng() {return true;}
    bool flip_percent(F64) {throw std::runtime_error("used mana cannot enter protection RNG");}
    int item_side(EntityId item) {return s.item(item).side;}
    void buff_counter(unsigned,int) {trace+='c';}
    void stack_metric(EntityId item,int type,I64 delta,bool,buffs::Change how) {
        check(item==2&&type==105&&delta<0&&how==buffs::Change::Used,"actual used Mana105 metric");trace+='m';
    }
    EventId create_stack_event(const buffs::StackEvent& value) {
        check(value.type==105&&value.used&&value.amount<0,"real use creates fresh negative Mana event");
        trace+='e';
        const auto id=store.create(s.time,value.type,events::Origin::item(value.item),value.parent,value.side);
        if(id!=no_event) {auto* row=store.get(id);row->params=events::amount_int|events::used;row->integer=value.amount;row->was_used=true;}
        return id;
    }
    void log_stack_event(EventId) {trace+='l';}
    void buff_label(const buffs::Label&) {trace+='b';}
    void emit_stack_changed(std::uint8_t,int,I64,EventId id) {trace+='s';if(listener)listener(id);}
    void stop(Domain,unsigned,EntityId) {throw std::runtime_error("shared producer failed");}
// BEGIN TRY_MANA
template<class N> EventId rule_atom_try_use_mana(EntityId self,N amount,EventId parent=no_event) {
    static_assert(numeric::is_scalar<N>,"unproved amount type is unsupported");
    const auto first=rule_character(self);
    if(first!=no_entity) {
        if(first>1) {stop(Domain::unsupported,902,self);return no_event;}
        const I64 current=rule_character_stack(first,105);
        // Compare the ORIGINAL numeric amount. In particular do not truncate a
        // fractional mana cost before checking sufficiency or apply buff power.
        if(numeric::lt(current,amount))return no_event;
    }
    // If the first receiver was Null, getMana returned Null and gd_lt_slow
    // returned false (gd_rt.cpp:396-404). It was NOT a numeric zero comparison.
    // On the successful branch CoreItem.useMana resolves character() again;
    // the two virtual calls must not be cached or consolidated.
    const auto second=rule_character(self);
    if(second==no_entity)return no_event;
    if(second>1) {stop(Domain::unsupported,903,self);return no_event;}
    // CoreCharacter.useMana coerces Int only now,then useStacks does the same
    // already-Int coercion. Negative/zero values intentionally reach lose(used).
    const I64 count=numeric::as_int(amount);
    const auto result=stacks.use(*this,static_cast<std::uint8_t>(second),105,count,self,parent);
    if(!result)stop(Domain::buff,unsigned(result.status),self);
    return result.event;
}
// END TRY_MANA
#include "../generator/serpent_mana_stack_atoms.inc"
    template<class N> EventId fixture_pre_damage(N amount,EventId parent=no_event) {
        const auto event=rule_atom_try_use_mana(2,amount,parent);
        if(event!=no_event) {
            // This spy is the seam boundary: actual addBonusDamage is NOT
            // reimplemented. Generated Source must keep that call right here.
            trace+='B';
            depth=rule_serpent_mana_push(event,depth);
        }
        return event;
    }
    void fixture_dealt(bool hit,const std::function<void()>& inflict) {
        if(hit&&!rule_serpent_mana_empty(depth)) {
            // Opaque synchronous observer at the original inflictPoison point.
            // It may consume/change the live depth before the outer pop.
            if(inflict)inflict();
            depth=rule_serpent_mana_pop(depth);
        }
    }
};

void real_producer_and_miss() {
    Host h;const auto parent=h.store.create(0,17,events::Origin::item(2));
    const auto id=h.fixture_pre_damage(F64{4.0},parent);
    check(id!=no_event&&id!=parent&&h.depth==1,"fresh successful event gives one entry");
    const auto* event=h.store.get(id);
    check(event->type==105&&event->parent==parent&&event->integer==-4&&event->was_used,"actual event amount,used,parent");
    check(h.character_calls==2&&h.trace.find("CCcmesbB")!=std::string::npos,"two live Character lookups,loss emit then label,bonus then push");
    h.fixture_dealt(false,{});check(h.depth==1,"miss must not pop");
    h.fixture_dealt(true,{});check(h.depth==0,"later hit consumes prior entry");
    check(h.store.get(id)==event&&event->parent==parent,"pop does not destroy battle-owned event");
    h.depth=h.rule_serpent_mana_clear(h.depth);check(h.depth==0&&h.store.get(id)==event,"clear leaves Event identity alive");
    h.s.characters[0].buff[5].amount=3;
    check(h.fixture_pre_damage(F64{3.5})==no_event&&h.depth==0,"compare fractional amount BEFORE Int coercion");
    h.selected_character=no_entity;
    check(h.fixture_pre_damage(F64{4})==no_event&&h.depth==0,"Null Character yields no fresh event and no push");
}
void nested_callbacks_and_current_pop() {
    Host h;h.fixture_pre_damage(I64{4});h.fixture_dealt(true,[&] {
        h.fixture_dealt(true,{});check(h.depth==0,"nested hit consumes outer entry");
    });
    check(h.depth==0,"after inflict callback current depth: empty pop saturates");
    h.fixture_pre_damage(I64{4});h.fixture_dealt(true,[&] {
        h.depth=h.rule_serpent_mana_clear(h.depth);
        h.fixture_pre_damage(I64{4});h.fixture_pre_damage(I64{4});
        check(h.depth==2,"callback clear then two fresh pushes");
    });
    check(h.depth==1,"outer postcallback pop reads new live depth");
    bool once=true;h.listener=[&](EventId parent) {
        if(!once)return;once=false;
        const auto nested=h.fixture_pre_damage(I64{4},parent);
        check(nested!=parent&&h.store.get(nested)->parent==parent,"nested mana producer has fresh event and real parent");
    };
    const auto outer=h.fixture_pre_damage(I64{4});
    check(outer!=no_event&&h.depth==3,"nested producer returns and outer push each happen once");
}
void accepted_capacity_and_reset() {
    Host h;
    const auto saved=_mm_getcsr();
    for(unsigned mode=0;mode<16;++mode) {
        const unsigned csr=(saved&~0xe07fu)|0x1f80u|((mode&3u)<<13)|((mode&4u)?0x8000u:0u)|((mode&8u)?0x40u:0u);
        _mm_setcsr(csr);
        I64 depth=0;
        for(std::uint32_t n=0;n<events::max_events;++n)depth=h.rule_serpent_mana_push(EventId(n+1),depth);
        const auto got=_mm_getcsr();_mm_setcsr(saved);
        check(depth==I64(events::max_events)&&got==csr,"integer depth at real event bound has no FP work in16CSR");
    }
    I64 depth=0;
    const events::Event* first=nullptr;
    for(std::uint32_t n=0;n<events::max_events;++n) {
        const auto id=h.store.create(0,105,events::Origin::item(2));
        check(id!=no_event,"accepted EventStore create");
        if(!n)first=h.store.get(id);
        depth=h.rule_serpent_mana_push(id,depth);
    }
    check(depth==500000&&h.store.count==500000,"depth bounded by monotonic real create count");
    check(h.store.get(1)==first,"nested append retains deque event addresses");
    check(h.store.create(0,105,events::Origin::item(2))==no_event&&h.store.count==500000,"hard event capacity fails rather than authorizing further push");
    depth=h.rule_serpent_mana_clear(depth);h.store.reset();
    check(depth==0&&h.store.count==0,"new battle/store reset paired with fresh field initialization");
    check(h.rule_serpent_mana_pop(0)==0,"discarded empty pop is no-op");
}
}
int main() {
    try {real_producer_and_miss();nested_callbacks_and_current_pop();accepted_capacity_and_reset();
        std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"real Buff use/EventStore/private atoms;not whole Serpent/actual generated damage body\"}\n",checks);return 0;
    }catch(const std::exception& e) {std::fprintf(stderr,"%s\n",e.what());std::printf("{\"passed\":false,\"checks\":%u}\n",checks);return 1;}
}
