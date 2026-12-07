// Real shared Buff transitions,EventStore/live Bus,visual label allocator and
// Core/Math streams. Only virtual actor lookup,metric endpoint and listeners
// are fixture wiring. Not full Crow/Scene/DLL business acceptance.
#include "../runtime/buff_runtime.hpp"
#include "../runtime/event_runtime.hpp"
#include "../runtime/visual_runtime.hpp"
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
namespace {
unsigned checks=0;
void check(bool ok,const char* why){++checks;if(!ok)throw std::runtime_error(why);}
constexpr auto lucky_signal=static_cast<std::uint16_t>(catalog::signals::Key::character_lucky_changed);
struct Host {
    enum class Domain{buff};
    std::unique_ptr<battle::BattleState> owned=std::make_unique<battle::BattleState>();
    battle::BattleState& s=*owned;
    buffs::Runtime stacks;events::Runtime event;
    std::unique_ptr<visual::Runtime> owned_visual=std::make_unique<visual::Runtime>();
    visual::Runtime& visuals=*owned_visual;
    EntityId loser=1,receiver=0;
    unsigned opponent_calls=0,character_calls=0,callbacks=0,label_calls=0;
    bool labels=true,ended=false;
    std::string trace;
    std::vector<buffs::Label> label_rows;
    std::vector<std::uint64_t> label_rng_entries;
    std::function<void(const EventArgs&)> listener;
    Host(){
        check(s.reset(1),"one real ItemState");s.item_count=1;s.item(2).id=2;s.item(2).side=0;
        for(auto& power:s.item(2).buff_power)power=1.0;
        s.rng.core=RngStream::seeded(42);s.rng.math=RngStream::seeded(49);
        for(auto& c:s.characters)for(auto& b:c.buff){b.max_stacks=10000;b.timer.wait_time=1.0;b.timer.time_left=-1.0;b.timer_member_epoch=-1;}
        stacks.reset();event.reset(3);visuals.initialize(true,false);
        check(event.bus.connect(0,lucky_signal,2,1)&&event.bus.connect(1,lucky_signal,2,1),"real two-Character live Bus listeners");
    }
    battle::BattleState& state(){return s;}
    battle::BuffState& lucky(unsigned side){return s.characters[side].buff[1];}
    void seed_luck(unsigned side,I64 count){lucky(side).amount=lucky(side).permanent_stacks=count;}
    EntityId rule_opponent(EntityId self){check(self==2,"opponent receives self");++opponent_calls;trace+='O';return loser;}
    EntityId rule_character(EntityId self){check(self==2,"character receives self");++character_calls;trace+='C';return receiver;}
    I64 rule_character_stack(EntityId side,std::int32_t type){return s.characters[side].buff[type-100].amount;}
    bool in_timer_pass(){return false;}
    bool native_frame_rng(){return true;}
    bool flip_percent(F64 chance){trace+='f';return s.rng.core.flip(chance/100.0);}
    F64 amplification_chance(EntityId,int){return 0.0;}
    int item_side(EntityId id){return s.item(id).side;}
    void buff_counter(unsigned,int){trace+='c';}
    void stack_metric(EntityId id,int type,I64,bool,buffs::Change){check(id==2&&type==101,"actual Lucky self metric");trace+='m';}
    bool fight_ended()const{return ended;}
    void on_log(const events::Event&){trace+='l';}
    EventId create_stack_event(const buffs::StackEvent& value){
        trace+='e';const auto id=event.events.create(s.time,value.type,events::Origin::item(value.item),value.parent,value.side);
        auto* e=event.events.get(id);e->params=events::amount_int|events::reflected|events::used;
        e->integer=value.amount;e->was_reflected=value.reflected;e->was_used=value.used;
        if(value.kind==buffs::EventKind::Protect){e->params|=events::protected_stack;e->was_protected=true;}
        if(value.kind==buffs::EventKind::Resist){e->params|=events::resisted;e->was_resisted=true;}
        return id;
    }
    void log_stack_event(EventId id){trace+='p';event.emit(*this,no_entity,no_signal,id,{});}
    void emit_stack_changed(std::uint8_t side,int type,I64 amount,EventId id){
        check(type==101,"closed Lucky signal domain");trace+='s';
        EventArgs args;args.event=id;args.integer=amount;args.origin=side;
        event.emit(*this,side,lucky_signal,id,args);
    }
    void dispatch(EntityId,MethodId,const EventArgs& args){++callbacks;trace+='x';if(listener)listener(args);}
    void buff_label(const buffs::Label& value){
        trace+='b';++label_calls;label_rows.push_back(value);label_rng_entries.push_back(s.rng.core.get_state());
        if(!labels)return;
        if(value.kind==buffs::LabelKind::Item)check(visuals.item_label(s,value.item)==visual::Status::ok,"real item label allocator");
        else {visual::Point point{};check(visuals.buff_label_position(s,point)==visual::Status::ok,"real protected/resist position");(void)visuals.buff_label_direction(s);}
    }
    void begin_delayed_logging(){throw std::runtime_error("stealStack must not open a batch");}
    void flush_logging(){throw std::runtime_error("stealStack must not flush a batch");}
    I64 integer(I64,I64){throw std::runtime_error("stealStack is not a random selector");}
    void stop(Domain,unsigned,EntityId){throw std::runtime_error("shared Buff transition failure");}
#include "../generator/random_stack_atoms.inc"
#include "../generator/steal_stack_atoms.inc"
};
void raw_amount_parent_event_and_overdraw(){
    Host h;h.seed_luck(1,2);const auto math=h.s.rng.math.get_state();auto expected=h.s.rng.core;
    const auto parent=h.event.events.create(0,99,events::Origin::none());
    const auto result=h.rule_steal_stack(2,101,I64{5},parent);
    const auto* loss=h.event.events.get(2);const auto* gain=h.event.events.get(3);
    check(result==3&&h.lucky(1).amount==0&&h.lucky(0).amount==5,"overdraw gives original5 despite actual loss2");
    check(loss->integer==-2&&loss->parent==parent&&gain->integer==5&&gain->parent==2,"loss original parent then gain removal Event parent");
    check(gain->origin.kind==events::OriginKind::entity&&gain->origin.entity==2&&!gain->was_used&&!gain->was_reflected,"real self origin and original flags");
    check(h.trace=="OcmeslxbCcmebslx","loss emits before label;next character then gain label before emit");
    for(int n=0;n<4;++n)(void)expected.randf_range(0,1);
    check(h.s.rng.core.get_state()==expected.get_state()&&h.s.rng.math.get_state()==math,"two real item labels each draw2,no helper/Math draws");
    check(h.opponent_calls==1&&h.character_calls==1,"exactly two ordered virtual receivers");
}
void zero_negative_float_and_parent_default(){
    for(I64 amount:{I64{0},I64{-2}}){Host h;h.seed_luck(1,8);const auto rng=h.s.rng.core.get_state();
        check(h.rule_steal_stack(2,101,amount)==no_event&&h.trace=="OC","nonpositive still resolves both actors,no gain guard hoist");
        check(h.event.events.count==0&&h.lucky(1).amount==8&&h.s.rng.core.get_state()==rng,"nonpositive no event or draw");}
    Host f;f.seed_luck(1,10);f.s.item(2).buff_power[1]=2.0;
    const auto id=f.rule_steal_stack(2,101,F64{3.25});
    check(f.lucky(1).amount==7&&f.lucky(0).amount==7,"Float loss truncates3;gain uses original3.25*2 round7");
    check(f.event.events.get(1)->parent==no_event&&f.event.events.get(id)->parent==1,"default parent only belongs to removal");
}
void protection_resistance_and_actual_rng(){
    Host p;p.seed_luck(1,2);p.lucky(1).cleanse_protection_chance_percent=100;auto rng=p.s.rng.core;
    const auto id=p.rule_steal_stack(2,101,I64{5},73);
    check(p.lucky(1).amount==2&&p.lucky(0).amount==5,"fully protected loss still gives original5");
    check(p.event.events.get(1)->was_protected&&p.event.events.get(1)->parent==73&&p.event.events.get(id)->parent==no_event,"protect log is not returned removeEvent");
    for(int n=0;n<2;++n)(void)rng.flip(1.0);for(int n=0;n<5;++n)(void)rng.randf_range(0,1);
    check(p.s.rng.core.get_state()==rng.get_state(),"real capped protection rolls and3+2label draws");
    Host r;r.seed_luck(1,8);r.lucky(0).resist_chance_percent=100;auto rr=r.s.rng.core;
    check(r.rule_steal_stack(2,101,I64{3},81)==no_event,"fully resisted gain returns Null even after real loss");
    check(r.lucky(1).amount==5&&r.lucky(0).amount==0&&r.event.events.get(2)->was_resisted&&r.event.events.get(2)->parent==1,"actual resist event flags and removal parent");
    for(int n=0;n<2;++n)(void)rr.randf_range(0,1);for(int n=0;n<3;++n)(void)rr.flip(1.0);for(int n=0;n<3;++n)(void)rr.randf_range(0,1);
    check(r.s.rng.core.get_state()==rr.get_state(),"real loss label precedes gain resist rolls/resist label");
}
void live_loss_listener_changes_later_receiver_power_labels_and_rng(){
    Host h;h.seed_luck(1,8);auto expected=h.s.rng.core;
    h.listener=[&](const EventArgs& args){if(args.integer<0){
        check(h.character_calls==0&&h.label_calls==0,"loss synchronous listener precedes character and loss label");
        h.receiver=1;h.s.item(2).buff_power[1]=3.0;h.seed_luck(1,10);h.labels=false;
        (void)h.s.rng.core.randf_range(0,1);
    }};
    const auto id=h.rule_steal_stack(2,101,I64{2},91);(void)expected.randf_range(0,1);
    check(h.lucky(0).amount==0&&h.lucky(1).amount==16&&h.event.events.get(id)->integer==6,"gain observes changed actor,live count and power after listener");
    check(h.event.events.get(id)->parent==1&&h.callbacks==2,"same stable removal Event survives listener and is gain parent");
    check(h.label_calls==2&&h.s.rng.core.get_state()==expected.get_state(),"listener label gate suppresses both later labels;only its own real draw survives");
    check(h.label_rng_entries[0]==expected.get_state()&&h.label_rng_entries[1]==expected.get_state(),"both label endpoints acquire RNG state after listener");
}
void null_receivers_int_coercion_fp_and_delayed_mode(){
    Host n;n.loser=no_entity;n.receiver=no_entity;
    const auto rng=n.s.rng.core.get_state();const auto saved=_mm_getcsr();_mm_setcsr((saved&~0xe07fu)|0x1f80u);
    volatile F64 large=1e100;const auto id=n.rule_steal_stack(2,101,F64(large),97);const auto csr=_mm_getcsr();_mm_setcsr(saved);
    check(id==no_event&&n.trace=="OC"&&n.event.events.count==0&&n.s.rng.core.get_state()==rng,"both Null actors still queried,skip events and draws");
    check((csr&1u)==0,"Null loss and gain skip both out-of-range Int callee coercions");
    Host fraction;fraction.seed_luck(1,2);fraction.receiver=no_entity;
    _mm_setcsr((saved&~0xe07fu)|0x1f80u);volatile F64 part=0.75;
    const auto null_gain=fraction.rule_steal_stack(2,101,F64(part));const auto loss_flags=_mm_getcsr();_mm_setcsr(saved);
    check(null_gain==no_event&&fraction.event.events.count==0&&(loss_flags&0x20u)!=0,"nonNull loss callee performs actual Float-to-Int cast even when count0");
    Host under;under.loser=under.receiver=no_entity;under.s.item(2).buff_power[1]=0.5;
    _mm_setcsr((saved&~0xe07fu)|0x1f80u);volatile F64 tiny=std::numeric_limits<F64>::denorm_min();
    (void)under.rule_steal_stack(2,101,F64(tiny));const auto under_flags=_mm_getcsr();_mm_setcsr(saved);
    check((under_flags&0x10u)!=0,"Null gain still evaluates original positive product/round FP work");
    Host d;d.seed_luck(1,3);d.event.mode=events::Logging::delayed;
    const auto last=d.rule_steal_stack(2,101,I64{2},103);
    check(d.event.mode==events::Logging::delayed&&d.callbacks==0&&d.event.pending.size()==2,"helper inherits delay mode and does not flush");
    check(d.event.events.get(last)->parent==1&&d.lucky(0).amount==2&&d.lucky(1).amount==1,"states and event ancestry remain live before flush");
    d.event.flush(d);check(d.callbacks==2&&d.event.events.logged_count==2,"actual later Bus flush emits ordered stable events");
}
}
int main(){const auto saved=_mm_getcsr();try{
    raw_amount_parent_event_and_overdraw();zero_negative_float_and_parent_default();protection_resistance_and_actual_rng();
    live_loss_listener_changes_later_receiver_power_labels_and_rng();null_receivers_int_coercion_fp_and_delayed_mode();_mm_setcsr(saved);
    std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"real Buff/EventStore/Bus/visual RNG shared-steal primitive;mock virtual actor/metric/listener endpoints;not full Crow battle acceptance\"}\n",checks);return 0;
}catch(const std::exception& e){_mm_setcsr(saved);std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,e.what());return 1;}}
