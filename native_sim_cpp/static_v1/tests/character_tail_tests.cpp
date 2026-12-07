// Production Character-tail atoms + real Buff/EventStore/live Bus/visual RNG.
// Mock endpoints: actor lookup,metrics and fixture listeners. Source control
// flow is certified by the Python whole-leaf probe,not by this component.
// No DLL/CABI/whole-leaf equivalence claim.
#include "../runtime/buff_runtime.hpp"
#include "../runtime/event_runtime.hpp"
#include "../runtime/visual_runtime.hpp"
#include "../runtime/numeric.hpp"
#include "../generator/scalar_views.hpp"
#include <array>
#include <bit>
#include <cstdio>
#include <functional>
#include <memory>
#include <stdexcept>
#include <type_traits>
#include <utility>
#include <vector>
#include <xmmintrin.h>
using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool ok,const char* why){++checks;if(!ok)throw std::runtime_error(why);}
bool bits(F64 a,F64 b){return std::bit_cast<std::uint64_t>(a)==std::bit_cast<std::uint64_t>(b);}
bool same_rng(const RngStream& a,const RngStream& b) {
    return a.pcg.state==b.pcg.state&&a.pcg.inc==b.pcg.inc&&a.current_seed==b.current_seed&&
        a.inc==b.inc&&a.randomized_flag==b.randomized_flag;
}
constexpr std::array<std::uint16_t,8> signals{{
    static_cast<std::uint16_t>(catalog::signals::Key::character_lucky_changed),
    static_cast<std::uint16_t>(catalog::signals::Key::character_regeneration_changed),
    static_cast<std::uint16_t>(catalog::signals::Key::character_vampirism_changed),
    static_cast<std::uint16_t>(catalog::signals::Key::character_spikes_changed),
    static_cast<std::uint16_t>(catalog::signals::Key::character_mana_changed),
    static_cast<std::uint16_t>(catalog::signals::Key::character_empower_changed),
    static_cast<std::uint16_t>(catalog::signals::Key::character_heat_changed),
    static_cast<std::uint16_t>(catalog::signals::Key::character_poison_changed)}};
constexpr auto old_signal=static_cast<std::uint16_t>(catalog::signals::Key::battle_rage_started);
struct Host {
    enum class Domain{buff};
    std::unique_ptr<battle::BattleState> owned=std::make_unique<battle::BattleState>();
    battle::BattleState& s=*owned;
    buffs::Runtime stacks;events::Runtime event;
    std::unique_ptr<visual::Runtime> visual_owner=std::make_unique<visual::Runtime>();
    visual::Runtime& visuals=*visual_owner;
    EntityId live_actor=1;unsigned actor_calls=0;
    std::vector<int> order,callbacks,labels,metrics;
    std::function<void(MethodId,const EventArgs&)> listener;
    Host() {
        check(s.reset(1),"real state reset");s.item_count=1;s.item(2).id=2;s.item(2).side=0;
        s.rng.core=RngStream::seeded(42);s.rng.math=RngStream::seeded(12345);
        for(auto& c:s.characters)for(auto& b:c.buff) {
            b.max_stacks=10000;b.timer.wait_time=1.0;b.timer.time_left=-1.0;b.timer_member_epoch=-1;
        }
        stacks.reset();event.reset(3);visuals.initialize(true,false);
        for(std::size_t i=0;i<signals.size();++i)for(EntityId side:{EntityId{0},EntityId{1}})
            check(event.bus.connect(side,signals[i],2,static_cast<MethodId>(101+i)),"real live Buff listeners");
        check(event.bus.connect(0,old_signal,2,77),"older unrelated pending event listener");
    }
    battle::BattleState& state(){return s;}
    battle::BuffState& buff(unsigned side,int type){return s.characters[side].buff[type-100];}
    void seed(unsigned side,int type,I64 amount){buff(side,type).amount=buff(side,type).permanent_stacks=amount;}
    EntityId next_actor(){++actor_calls;return live_actor;}
    bool in_timer_pass(){return false;}
    bool native_frame_rng(){return true;}
    bool flip_percent(F64 percent){return s.rng.core.flip(percent/100.0);}
    int item_side(EntityId id){check(id==2,"actual Item self label origin");return s.item(id).side;}
    void buff_counter(unsigned,int){}
    void stack_metric(EntityId item,int type,I64 amount,bool,buffs::Change kind){
        check(item==2&&amount<0&&kind==buffs::Change::Removed,"ordinary loss metric,not use");metrics.push_back(type);
    }
    bool fight_ended()const{return false;}
    void on_log(const events::Event& e){order.push_back(1000+e.type);}
    EventId create_stack_event(const buffs::StackEvent& value){
        const auto id=event.events.create(s.time,value.type,events::Origin::item(value.item),value.parent,value.side);
        auto* e=event.events.get(id);e->params=events::amount_int|events::reflected|events::used;
        e->integer=value.amount;e->was_reflected=value.reflected;e->was_used=value.used;
        if(value.kind==buffs::EventKind::Protect){e->params|=events::protected_stack;e->was_protected=true;}
        if(value.kind==buffs::EventKind::Resist){e->params|=events::resisted;e->was_resisted=true;}
        return id;
    }
    void log_stack_event(EventId id){event.emit(*this,no_entity,no_signal,id,{});}
    void emit_stack_changed(std::uint8_t side,int type,I64 amount,EventId id){
        check(type>=101&&type<=108,"finite fixture signal domain");
        EventArgs args;args.event=id;args.integer=amount;args.origin=side;
        event.emit(*this,side,signals[static_cast<std::size_t>(type-101)],id,args);
    }
    void dispatch(EntityId,MethodId method,const EventArgs& args){
        callbacks.push_back(method);order.push_back(2000+method);
        if(listener)listener(method,args);
    }
    void buff_label(const buffs::Label& value){
        labels.push_back(value.type);order.push_back(3000+value.type);
        if(value.kind==buffs::LabelKind::Item)
            check(visuals.item_label(s,value.item)==visual::Status::ok,"actual item label stream");
        else {visual::Point point{};check(visuals.buff_label_position(s,point)==visual::Status::ok,"actual protection label position stream");(void)visuals.buff_label_direction(s);}
    }
    void stop(Domain,unsigned,EntityId){throw std::runtime_error("production Buff error");}
    EventId queue_old(){
        const auto id=event.events.create(0,99,events::Origin::none());
        EventArgs args;args.event=id;event.mode=events::Logging::delayed;
        event.emit(*this,0,old_signal,id,args);return id;
    }
#include "../generator/character_tail_atoms.inc"
};
static_assert(std::is_same_v<decltype(std::declval<Host&>().rule_character_lose_poison_tail(1,I64{1},2)),EventId>);
static_assert(std::is_same_v<decltype(std::declval<Host&>().rule_character_lose_buff_tail(1,I64{101},I64{1},2)),EventId>);

unsigned controls(unsigned saved,unsigned mode) {
    return ((saved|0x1f80u)&~(0x6000u|0x8040u|0x3fu))|
        ((mode&3u)<<13)|(((mode>>2)&1u)<<15)|(((mode>>3)&1u)<<6);
}
void dodge_exact_integer_and_null(unsigned saved) {
    const std::array<std::pair<I64,I64>,8> inputs{{{0,0},{0,3},{7,-2},{2,-5},
        {9007199254740993LL,1},{9007199254740993LL,-9007199254740992LL},
        {0,-9007199254740993LL},{9223372036854775806LL,1}}};
    for(unsigned mode=0;mode<16;++mode)for(auto [before,delta]:inputs){
        Host h;h.s.characters[1].dodge_stacks=before;
        const auto core=h.s.rng.core,math=h.s.rng.math;
        volatile I64 amount=delta;const auto expected=before+delta>0?before+delta:I64{0};
        // Int path must preserve already-sticky FP flags as well as controls.
        const auto csr=controls(saved,mode)|0x21u;_mm_setcsr(csr);
        h.rule_character_change_dodge_stacks(1,amount);const auto actual=_mm_getcsr();_mm_setcsr(saved);
        check(h.s.characters[1].dodge_stacks==expected,"exact Int sum/max0 including values above2^53");
        check(actual==csr,"Dodge clamp adds zero FP work in16 MXCSR modes");
        check(same_rng(h.s.rng.core,core)&&same_rng(h.s.rng.math,math),"Dodge changes no stream fields");
        check(h.event.events.count==0&&h.labels.empty()&&h.callbacks.empty(),"pinned snapshot hook has no event/label work");
    }
    Host h;h.s.characters[1].dodge_stacks=4;const auto old=h.queue_old();const auto core=h.s.rng.core,math=h.s.rng.math;
    h.rule_character_change_dodge_stacks(no_entity,I64{3});
    check(h.rule_character_lose_poison_tail(no_entity,I64{9},2)==no_event&&
        h.rule_character_lose_buff_tail(no_entity,I64{101},I64{1},2)==no_event,"actual Null Character call returns Null event");
    check(h.event.pending.size()==1&&h.event.pending[0].event==old&&h.callbacks.empty()&&
        h.s.characters[1].dodge_stacks==4,"Null calls preserve preexisting queue/state");
    check(same_rng(h.s.rng.core,core)&&same_rng(h.s.rng.math,math),"Null calls draw nothing");
}
void equal_state(const Host& a,const Host& b) {
    check(same_rng(a.s.rng.core,b.s.rng.core)&&same_rng(a.s.rng.math,b.s.rng.math),"all Core/Math stream fields match actual loss primitive");
    check(a.order==b.order&&a.callbacks==b.callbacks&&a.labels==b.labels&&a.metrics==b.metrics,"log/signal/label/metric order matches");
    check(a.event.events.count==b.event.events.count&&a.event.events.logged==b.event.events.logged&&
        a.event.pending.size()==b.event.pending.size()&&a.event.mode==b.event.mode,"real event store/log/pending counts match");
    for(std::size_t i=0;i<a.event.events.values.size();++i){
        const auto& x=a.event.events.values[i];const auto& y=b.event.events.values[i];
        check(bits(x.timestamp,y.timestamp)&&x.id==y.id&&x.parent==y.parent&&x.type==y.type&&x.target==y.target&&
            x.origin.kind==y.origin.kind&&x.origin.entity==y.origin.entity&&x.origin.stack==y.origin.stack&&
            x.params==y.params&&x.integer==y.integer&&bits(x.real,y.real)&&x.was_reflected==y.was_reflected&&
            x.was_used==y.was_used&&x.was_protected==y.was_protected&&x.was_resisted==y.was_resisted&&
            x.parameter_item==y.parameter_item,"complete actual event payload/tag/parent identity matches");
    }
    for(unsigned side=0;side<2;++side){
        check(a.s.characters[side].buff_protect_stacks==b.s.characters[side].buff_protect_stacks,"live Character protection matches");
        for(unsigned slot=0;slot<11;++slot){
            const auto& x=a.s.characters[side].buff[slot];const auto& y=b.s.characters[side].buff[slot];
            check(x.amount==y.amount&&x.permanent_stacks==y.permanent_stacks&&x.resist_stacks==y.resist_stacks&&
                x.timer.active==y.timer.active&&bits(x.timer.time_left,y.timer.time_left)&&
                x.timer_member_epoch==y.timer_member_epoch,"actual Buff count/protection/timer state matches");
            const auto& u=a.stacks.aux[side][slot];const auto& v=b.stacks.aux[side][slot];
            check(u.next_timeout==v.next_timeout&&u.temporary.size()==v.temporary.size(),"actual temporary sequence length matches");
            for(std::size_t n=0;n<u.temporary.size();++n)check(u.temporary[n].amount==v.temporary[n].amount&&
                bits(u.temporary[n].timeout,v.temporary[n].timeout)&&u.temporary[n].item==v.temporary[n].item,"ordered temporary entries match");
        }
    }
    for(unsigned n=0;n<5;++n)check(bits(a.s.item(2).buff_label_timestamps[n],b.s.item(2).buff_label_timestamps[n]),"actual label slot reuse state matches");
}
I64 scenario(Host& h,int type,unsigned which) {
    if(which==0){h.seed(1,type,0);return 1;}
    h.seed(1,type,7);
    if(which==1)return 9; // Original request exceeds current:primitive owns clamp.
    if(which==2){h.buff(1,type).resist_stacks=1;h.s.characters[1].buff_protect_stacks=2;h.buff(1,type).cleanse_protection_chance_percent=37.5;return 6;}
    if(which==3||which==4){
        h.buff(1,type).amount=9;h.buff(1,type).permanent_stacks=1;h.buff(1,type).timer.active=true;
        h.stacks.aux[1][type-100].temporary={{2,2.0,2},{3,7.0,2},{3,7.0,2}};
        return which==3?5:9;
    }
    if(which==5)return -2; // Primitive behavior,not a newly authorized Source call.
    h.buff(1,type).cleanse_protection_chance_percent=100.0;return 6;
}
void wrapper_vs_actual_loss(unsigned saved) {
    for(unsigned mode=0;mode<16;++mode)for(int type=101;type<=108;++type)for(unsigned which=0;which<7;++which){
        Host bridge,reference;const auto amount=scenario(bridge,type,which);check(scenario(reference,type,which)==amount,"matched fixture");
        const auto csr=controls(saved,mode);_mm_setcsr(csr);
        const auto actual=type==108?bridge.rule_character_lose_poison_tail(1,amount,2):bridge.rule_character_lose_buff_tail(1,type,amount,2);
        const auto actual_csr=_mm_getcsr();_mm_setcsr(csr);
        const auto expected=reference.stacks.lose(reference,1,type,amount,2,no_event,false);const auto expected_csr=_mm_getcsr();_mm_setcsr(saved);
        check(bool(expected)&&actual==expected.event,"nullable Event return matches actual unchanged loss kernel");
        check(actual_csr==expected_csr,"bridge adds no Float/cast/order/FP change in16 MXCSR modes");equal_state(bridge,reference);
        for(const auto& e:bridge.event.events.values)check(e.parent==no_event&&e.origin.entity==2&&!e.was_used,"default Null parent and explicit self,normal loss");
    }
}
void live_callbacks_and_delayed_queue() {
    Host h;h.seed(1,101,2);h.seed(1,102,2);h.seed(1,108,3);
    h.listener=[&](MethodId method,const EventArgs& args){if(method==101){
        check(h.labels.empty()&&h.event.events.get(args.event)->parent==no_event,"synchronous changed signal precedes outer label");
        h.live_actor=0;h.seed(0,102,3);
        check(h.rule_character_lose_poison_tail(1,I64{1},2)!=no_event,"nested real loss during live callback");
    }};
    // Fixture dispatch over the exact production immutable view. The real
    // Source loop/actor expression/activation is checked by Python C.build.
    const auto list=scalar_views::buffs();for(I64 i=0;i<list.size();++i)
        (void)h.rule_character_lose_buff_tail(h.next_actor(),list[static_cast<std::size_t>(i)],I64{1},2);
    check(h.actor_calls==7&&h.buff(1,102).amount==2&&h.buff(0,102).amount==2,"all7 live row lookups,not a count/actor snapshot");
    check(h.callbacks==std::vector<int>({101,108,102})&&h.labels==std::vector<int>({108,101,102}),"nested callback label finishes before outer label and next row");
    check(h.order==std::vector<int>({1101,2101,1108,2108,3108,3101,1102,2102,3102}),"real log/callback/label order preserved");
    Host delayed;const auto old=delayed.queue_old();delayed.seed(1,108,6);
    const auto loss=delayed.rule_character_lose_poison_tail(1,I64{2},2);
    check(loss!=no_event&&loss!=old&&delayed.event.pending.size()==2&&delayed.callbacks.empty()&&
        delayed.event.events.logged_count==0&&delayed.event.mode==events::Logging::delayed,"loss does not flush older queue or change logging mode");
    check(delayed.labels==std::vector<int>({108}),"delayed event retains original immediate label acquisition");
    delayed.event.flush(delayed);
    check(delayed.callbacks==std::vector<int>({77,108})&&delayed.event.pending.empty(),"external real flush preserves older-before-new order");
    Host zero;const auto pending=zero.queue_old();
    for(auto type:scalar_views::kBuffs)check(zero.rule_character_lose_buff_tail(1,type,I64{1},2)==no_event,"zero rows return actual Null events");
    check(zero.event.pending.size()==1&&zero.event.pending[0].event==pending&&zero.callbacks.empty()&&zero.labels.empty(),"allzero seven losses introduce no flush,label or event");
}
}
int main(){const auto saved=_mm_getcsr();try{
    dodge_exact_integer_and_null(saved);wrapper_vs_actual_loss(saved);live_callbacks_and_delayed_queue();_mm_setcsr(saved);
    std::printf("{\"passed\":true,\"checks\":%u,\"mxcsr_modes\":16,\"scope\":\"production Character atoms and real Buff/EventStore/Bus/visual RNG;mock actor/metric/listener endpoints,not whole leaves or DLL\"}\n",checks);return 0;
}catch(const std::exception& e){_mm_setcsr(saved);std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,e.what());return 1;}}
