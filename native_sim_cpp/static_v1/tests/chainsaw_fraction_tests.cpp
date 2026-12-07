// Actual fraction kernel + shared steal + real Buff/EventStore/live Bus/visual
// RNG. Mocked endpoints are virtual actor lookup,metrics and fixture listeners.
// This component is NOT a whole Chainsaw/CABI/Source-leaf acceptance.
#include "../runtime/buff_runtime.hpp"
#include "../runtime/event_runtime.hpp"
#include "../runtime/visual_runtime.hpp"
#include "../runtime/numeric.hpp"
#include "../../versions/1.1.10/native_godot_sort.hpp"
#include <algorithm>
#include <array>
#include <cstdio>
#include <functional>
#include <initializer_list>
#include <memory>
#include <stdexcept>
#include <vector>
#include <xmmintrin.h>
using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool ok,const char* why){++checks;if(!ok)throw std::runtime_error(why);}
bool same_rng(const RngStream& a,const RngStream& b) {
    return a.pcg.state==b.pcg.state&&a.pcg.inc==b.pcg.inc&&a.current_seed==b.current_seed&&
        a.inc==b.inc&&a.randomized_flag==b.randomized_flag;
}
constexpr std::array<std::uint16_t,7> signals{{
    static_cast<std::uint16_t>(catalog::signals::Key::character_lucky_changed),
    static_cast<std::uint16_t>(catalog::signals::Key::character_regeneration_changed),
    static_cast<std::uint16_t>(catalog::signals::Key::character_vampirism_changed),
    static_cast<std::uint16_t>(catalog::signals::Key::character_spikes_changed),
    static_cast<std::uint16_t>(catalog::signals::Key::character_mana_changed),
    static_cast<std::uint16_t>(catalog::signals::Key::character_empower_changed),
    static_cast<std::uint16_t>(catalog::signals::Key::character_heat_changed)}};
constexpr auto old_signal=static_cast<std::uint16_t>(catalog::signals::Key::battle_rage_started);
constexpr auto nested_signal=static_cast<std::uint16_t>(catalog::signals::Key::battle_rage_ended);
struct Host {
    enum class Domain{buff};
    std::unique_ptr<battle::BattleState> owned=std::make_unique<battle::BattleState>();
    battle::BattleState& s=*owned;
    buffs::Runtime stacks;events::Runtime event;
    std::unique_ptr<visual::Runtime> visual_owner=std::make_unique<visual::Runtime>();
    visual::Runtime& visuals=*visual_owner;
    EntityId loser=1,receiver=0;
    unsigned opponent_calls=0,character_calls=0,begins=0,flushes=0,labels=0;
    std::vector<int> reads,callback_methods,logged_types;
    std::function<EntityId(unsigned)> opponent_lookup,character_lookup;
    std::function<void(MethodId,const EventArgs&)> listener;
    Host() {
        check(s.reset(1),"real one ItemState");s.item_count=1;s.item(2).id=2;s.item(2).side=0;
        for(auto& power:s.item(2).buff_power)power=1.0;
        s.rng.core=RngStream::seeded(42);s.rng.math=RngStream::seeded(12345);
        for(auto& c:s.characters)for(auto& b:c.buff) {
            b.max_stacks=10000;b.timer.wait_time=1.0;b.timer.time_left=-1.0;b.timer_member_epoch=-1;
        }
        stacks.reset();event.reset(3);visuals.initialize(true,false);
        for(auto signal:signals)for(EntityId side:{EntityId{0},EntityId{1}})
            check(event.bus.connect(side,signal,2,1),"real seven-Stack/two-Character listeners");
        check(event.bus.connect(0,old_signal,2,77)&&event.bus.connect(0,nested_signal,2,78),"arbitrary older/nonBuff queue listeners");
    }
    battle::BattleState& state(){return s;}
    battle::BuffState& buff(unsigned side,int type){return s.characters[side].buff[type-100];}
    void seed(unsigned side,int type,I64 amount){buff(side,type).amount=buff(side,type).permanent_stacks=amount;}
    void seed_all(){for(int type=101;type<=107;++type)seed(1,type,2*(type-100));}
    EntityId rule_opponent(EntityId self){check(self==2,"actual self origin");++opponent_calls;return opponent_lookup?opponent_lookup(opponent_calls):loser;}
    EntityId rule_character(EntityId self){check(self==2,"actual self origin");++character_calls;return character_lookup?character_lookup(character_calls):receiver;}
    I64 rule_character_stack(EntityId side,std::int32_t type){reads.push_back(type);return buff(side,type).amount;}
    bool in_timer_pass(){return false;}
    bool native_frame_rng(){return true;}
    bool flip_percent(F64 chance){return s.rng.core.flip(chance/100.0);}
    F64 amplification_chance(EntityId,int){return 0.0;}
    int item_side(EntityId id){return s.item(id).side;}
    void buff_counter(unsigned,int){}
    void stack_metric(EntityId id,int type,I64,bool,buffs::Change){check(id==2&&type>=101&&type<=107,"actual selected self/type metric");}
    bool fight_ended()const{return false;}
    void on_log(const events::Event& value){logged_types.push_back(value.type);}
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
        EventArgs args;args.event=id;args.integer=amount;args.origin=side;
        event.emit(*this,side,signals[std::size_t(type-101)],id,args);
    }
    void dispatch(EntityId,MethodId method,const EventArgs& args){
        check(flushes>0,"normal delayed stack callbacks do not run during selection/application");
        callback_methods.push_back(method);if(listener)listener(method,args);
    }
    void buff_label(const buffs::Label& value){
        ++labels;
        if(value.kind==buffs::LabelKind::Item)check(visuals.item_label(s,value.item)==visual::Status::ok,"real item label RNG");
        else {visual::Point point{};check(visuals.buff_label_position(s,point)==visual::Status::ok,"real protection/resist label RNG");(void)visuals.buff_label_direction(s);}
    }
    void begin_delayed_logging(){++begins;event.mode=events::Logging::delayed;}
    void flush_logging(){++flushes;event.flush(*this);}
    I64 integer(I64,I64){throw std::runtime_error("fraction is Math shuffle,not Core random selection");}
    void stop(Domain,unsigned,EntityId){throw std::runtime_error("real Buff transition failed");}
    EventId queue_old(){
        const auto id=event.events.create(0,99,events::Origin::none());
        EventArgs args;args.event=id;event.mode=events::Logging::delayed;
        event.emit(*this,0,old_signal,id,args);return id;
    }
#include "../generator/random_stack_atoms.inc"
#include "../generator/steal_stack_atoms.inc"
#include "../generator/buff_fraction_atoms.inc"
#include "../generator/chainsaw_fraction_atoms.inc"
};
void exact_snapshot_order_amounts_and_parent(bool steal) {
    Host h;h.seed_all();const auto parent=h.event.events.create(0,99,events::Origin::none());
    auto core=h.s.rng.core,math=h.s.rng.math;
    if(steal)h.rule_steal_buffs_fraction_default(2,0.5,1000,parent);
    else h.rule_remove_buffs_fraction_default(2,0.5,1000,parent);
    check(h.reads==std::vector<int>({101,102,103,104,105,106,107}),"one complete current stack snapshot in Source order");
    check(h.opponent_calls==8&&h.character_calls==(steal?7u:0u),"snapshot once plus all seven live row receivers");
    check(h.begins==1&&h.flushes==1&&h.event.pending.empty(),"one delayed batch and final flush");
    check(h.event.mode==events::Logging::instant,"flush leaves real bus Instant");
    for(int type=101;type<=107;++type) {
        const I64 count=type-100;const EventId loss=2+(type-101)*(steal?2:1);
        const auto* removed=h.event.events.get(loss);
        check(removed&&removed->type==type&&removed->integer==-count&&removed->parent==parent&&!removed->was_used,
              "seven ordered real loss events retain original parent/request and flags");
        check(h.buff(1,type).amount==count,"real fraction removal amount");
        if(steal) {
            const auto* gained=h.event.events.get(loss+1);
            check(gained&&gained->integer==count&&gained->parent==loss,"gain uses original selected Int and removal Event parent");
            check(h.buff(0,type).amount==count,"real self gain");
        }
    }
    for(unsigned n=0;n<(steal?28u:14u);++n)(void)core.randf_range(0,1);
    for(unsigned n=0;n<6;++n)(void)math.randi();
    check(same_rng(h.s.rng.core,core)&&same_rng(h.s.rng.math,math),"complete Core/Math stream fields preserve actual labels and six shuffle draws");
}
void null_records_preserve_queue_and_limit_zero_flushes(bool steal) {
    for(bool null_actor:{false,true})for(auto mode:{events::Logging::none,events::Logging::instant,events::Logging::delayed}) {
        Host h;h.queue_old();if(null_actor)h.loser=no_entity;
        h.event.mode=mode;
        const auto core=h.s.rng.core,math=h.s.rng.math;
        if(steal)h.rule_steal_buffs_fraction_default(2,0.5,1000);
        else h.rule_remove_buffs_fraction_default(2,0.5,1000);
        check(h.begins==0&&h.flushes==0&&h.event.pending.size()==1&&h.callback_methods.empty(),"Null record leaves older queued event unflushed");
        check(h.event.mode==mode&&h.labels==0,"Null record leaves every prior mode and labels untouched");
        check(h.opponent_calls==1&&h.reads.size()==(null_actor?0u:7u),"Null actor skips numeric reads;zero sum still reads seven");
        check(same_rng(h.s.rng.core,core)&&same_rng(h.s.rng.math,math),"Null record has no selection/application draw");
    }
    Host z;for(int type=101;type<=107;++type)z.seed(1,type,1);z.queue_old();auto math=z.s.rng.math;const auto core=z.s.rng.core;
    if(steal)z.rule_steal_buffs_fraction_default(2,0.5,0);
    else z.rule_remove_buffs_fraction_default(2,0.5,0);
    for(unsigned n=0;n<6;++n)(void)math.randi();
    check(z.begins==1&&z.flushes==1&&z.event.pending.empty()&&z.callback_methods==std::vector<int>{77},"limit0 nonNull map flushes the old arbitrary event");
    check(z.opponent_calls==8&&z.character_calls==(steal?7u:0u)&&z.labels==0,"limit0 retains all seven zero-row calls");
    check(same_rng(z.s.rng.math,math)&&same_rng(z.s.rng.core,core),"limit0 keeps six Math draws and no zero-row labels/Core draws");
}
void requested_amount_protection_live_receivers_and_nested_flush() {
    Host p;p.seed(1,101,4);p.buff(1,101).cleanse_protection_chance_percent=100;
    p.rule_steal_buffs_fraction_default(2,0.5,1000,61);
    check(p.buff(1,101).amount==4&&p.buff(0,101).amount==2,"protected removal0 still gives original selected2");
    check(p.event.events.get(1)->was_protected&&p.event.events.get(1)->parent==61&&
          p.event.events.get(2)->integer==2&&p.event.events.get(2)->parent==no_event,"protected log is not the removal Event returned to gain");
    Host resisted;resisted.seed(1,101,4);resisted.buff(0,101).resist_chance_percent=100;
    resisted.rule_steal_buffs_fraction_default(2,0.5,1000,71);
    check(resisted.buff(1,101).amount==2&&resisted.buff(0,101).amount==0,
          "real gain resistance follows the real fraction removal");
    check(resisted.event.events.get(1)->parent==71&&resisted.event.events.get(2)->was_resisted&&
          resisted.event.events.get(2)->parent==1,"real resisted gain still uses actual removal parent");
    Host live;live.seed_all();
    live.opponent_lookup=[](unsigned call){return call==3?EntityId{0}:EntityId{1};};
    live.character_lookup=[](unsigned call){return call==2?EntityId{1}:call==3?no_entity:EntityId{0};};
    live.rule_steal_buffs_fraction_default(2,0.5,1000);
    check(live.buff(1,102).amount==6&&live.buff(0,102).amount==0,"each row re-resolves opponent and gain target,not snapshot actor");
    check(live.buff(1,103).amount==3&&live.buff(0,103).amount==0,"Null live gain target still keeps preceding real loss");
    check(live.opponent_calls==8&&live.character_calls==7,"all live actor lookups occur despite zeros/Null");
    Host h;h.seed_all();h.queue_old();
    h.listener=[&](MethodId method,const EventArgs&){if(method==77) {
        check(h.buff(1,107).amount==7&&h.buff(0,107).amount==7,"entire real application completes before old queued callback");
        const auto id=h.event.events.create(0,98,events::Origin::none());EventArgs args;args.event=id;
        h.begin_delayed_logging();h.event.emit(h,0,nested_signal,id,args);h.flush_logging();
    }};
    h.rule_steal_buffs_fraction_default(2,0.5,1000);
    check(h.callback_methods.size()==16&&h.callback_methods[0]==77&&h.callback_methods[1]==78,
          "nested real flush emits its new batch before resuming the captured outer seven loss/gain suffix");
    check(h.event.pending.empty()&&h.flushes==2&&h.event.events.logged_count==16,"nested queue capture preserves every original log and callback exactly once");
}
void zero_row_bridge_adds_no_fp_work(unsigned saved) {
    for(unsigned rounding=0;rounding<4;++rounding)for(unsigned ftz=0;ftz<2;++ftz)for(unsigned daz=0;daz<2;++daz) {
        const auto controls=((saved|0x1f80u)&~(0x6000u|0x8040u|0x3fu))|(rounding<<13)|(ftz<<15)|(daz<<6);
        Host bridge,selection;
        for(int type=101;type<=107;++type){bridge.seed(1,type,1);selection.seed(1,type,1);}
        volatile F64 fraction=0.5;
        _mm_setcsr(controls);bridge.rule_steal_buffs_fraction_default(2,fraction,0);const auto actual=_mm_getcsr();
        _mm_setcsr(controls);const auto selected=selection.rule_default_buff_fraction(1,fraction,0);const auto expected=_mm_getcsr();
        _mm_setcsr(saved);
        check(!selected.is_null&&actual==expected,"zero-row real bridge full MXCSR equals unchanged actual selection primitive in16 modes");
        check(same_rng(bridge.s.rng.math,selection.s.rng.math)&&same_rng(bridge.s.rng.core,selection.s.rng.core),"zero-row bridge preserves all real stream fields");
    }
}
}
int main(){const auto saved=_mm_getcsr();try {
    exact_snapshot_order_amounts_and_parent(false);exact_snapshot_order_amounts_and_parent(true);
    null_records_preserve_queue_and_limit_zero_flushes(false);null_records_preserve_queue_and_limit_zero_flushes(true);
    requested_amount_protection_live_receivers_and_nested_flush();zero_row_bridge_adds_no_fp_work(saved);_mm_setcsr(saved);
    std::printf("{\"passed\":true,\"checks\":%u,\"mxcsr_modes\":16,\"scope\":\"real fraction/steal/Buff/EventStore/Bus/visual RNG;mock lookup/metric/listener endpoints,not whole83 or DLL acceptance\"}\n",checks);return 0;
}catch(const std::exception& e){_mm_setcsr(saved);std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,e.what());return 1;}}
