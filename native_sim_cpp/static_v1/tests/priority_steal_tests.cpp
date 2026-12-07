// Real Buff transitions,EventStore/live Bus,visual allocator and Core/Math RNG.
// Virtual actor lookup/metrics/listener endpoints below are fixture wiring,
// not a handwritten HeartofDarkness leaf or full Scene acceptance.
#include "../runtime/buff_runtime.hpp"
#include "../runtime/event_runtime.hpp"
#include "../runtime/visual_runtime.hpp"
#include "../runtime/numeric.hpp"
#include "../generator/scalar_views.hpp"
#include <array>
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
void check(bool ok,const char* why){++checks;if(!ok)throw std::runtime_error(why);}
struct Host {
    enum class Domain{buff};
    std::unique_ptr<battle::BattleState> owned=std::make_unique<battle::BattleState>();
    battle::BattleState& s=*owned;
    buffs::Runtime stacks;events::Runtime event;
    std::unique_ptr<visual::Runtime> owned_visual=std::make_unique<visual::Runtime>();
    visual::Runtime& visuals=*owned_visual;
    EntityId loser=1,receiver=0;
    unsigned opponents=0,characters=0,batches=0,flushes=0,callbacks=0;
    bool labels=true;
    std::vector<I64> reads;
    std::vector<std::array<I64,2>> bounds;
    std::vector<EventId> dispatched;
    std::string trace;
    std::function<void(unsigned)> opponent_hook;
    std::function<void(const EventArgs&)> listener;
    Host(){
        check(s.reset(1),"real one-item BattleState");s.item_count=1;s.item(2).id=2;s.item(2).side=0;s.item(2).item_id=217;
        for(auto& p:s.item(2).buff_power)p=1.0;
        s.rng.core=RngStream::seeded(42);s.rng.math=RngStream::seeded(49);
        for(auto& c:s.characters)for(auto& b:c.buff){b.max_stacks=10000;b.timer.wait_time=1;b.timer.time_left=-1;b.timer_member_epoch=-1;}
        stacks.reset();event.reset(3);visuals.initialize(true,false);
        for(EntityId side=0;side<2;++side)for(int type=101;type<=107;++type)
            check(event.bus.connect(side,signal(type),2,1),"real seven-Buff callback registrations");
    }
    static SignalKey signal(int type){
        constexpr SignalKey keys[]={static_cast<SignalKey>(catalog::signals::Key::character_lucky_changed),
            static_cast<SignalKey>(catalog::signals::Key::character_regeneration_changed),
            static_cast<SignalKey>(catalog::signals::Key::character_vampirism_changed),
            static_cast<SignalKey>(catalog::signals::Key::character_spikes_changed),
            static_cast<SignalKey>(catalog::signals::Key::character_mana_changed),
            static_cast<SignalKey>(catalog::signals::Key::character_empower_changed),
            static_cast<SignalKey>(catalog::signals::Key::character_heat_changed)};
        return keys[type-101];
    }
    battle::BattleState& state(){return s;}
    battle::BuffState& buff(unsigned side,int type){return s.characters[side].buff[type-100];}
    void seed(unsigned side,int type,I64 value){buff(side,type).amount=buff(side,type).permanent_stacks=value;}
    EntityId rule_opponent(EntityId self){check(self==2,"actual self in opponent dispatch");trace+='O';++opponents;if(opponent_hook)opponent_hook(opponents);return loser;}
    EntityId rule_character(EntityId self){check(self==2,"actual self in character dispatch");trace+='C';++characters;return receiver;}
    I64 rule_character_stack(EntityId target,std::int32_t type){trace+='r';reads.push_back(type);return buff(target,type).amount;}
    I64 integer(I64 first,I64 last){
        check(batches==0,"all selector draws precede Delayed applications");trace+='R';bounds.push_back({first,last});
        I64 result=0;check(s.rng.core.randi_range(first,last,result),"actual Core randi_range");return result;
    }
    bool in_timer_pass(){return false;} bool native_frame_rng(){return true;}
    bool flip_percent(F64 chance){trace+='f';return s.rng.core.flip(chance/100.0);}
    F64 amplification_chance(EntityId,int){return 0.0;}
    int item_side(EntityId id){return s.item(id).side;}
    void buff_counter(unsigned,int){trace+='c';}
    void stack_metric(EntityId id,int type,I64,bool,buffs::Change){check(id==2&&type>=101&&type<=107,"actual self Buff metric");trace+='m';}
    bool fight_ended()const{return false;}
    void on_log(const events::Event&){trace+='l';}
    EventId create_stack_event(const buffs::StackEvent& value){
        trace+='e';const auto id=event.events.create(s.time,value.type,events::Origin::item(value.item),value.parent,value.side);
        auto* row=event.events.get(id);row->params=events::amount_int|events::used|events::reflected;
        row->integer=value.amount;row->was_used=value.used;row->was_reflected=value.reflected;
        if(value.kind==buffs::EventKind::Protect){row->params|=events::protected_stack;row->was_protected=true;}
        if(value.kind==buffs::EventKind::Resist){row->params|=events::resisted;row->was_resisted=true;}
        return id;
    }
    void log_stack_event(EventId id){event.emit(*this,no_entity,no_signal,id,{});}
    void emit_stack_changed(std::uint8_t side,int type,I64 amount,EventId id){
        trace+='s';EventArgs args;args.integer=amount;args.event=id;args.origin=side;
        event.emit(*this,side,signal(type),id,args);
    }
    void dispatch(EntityId,MethodId,const EventArgs& args){
        ++callbacks;trace+='x';dispatched.push_back(args.event);if(listener)listener(args);
    }
    void buff_label(const buffs::Label& value){
        trace+='b';if(!labels)return;
        if(value.kind==buffs::LabelKind::Item)check(visuals.item_label(s,value.item)==visual::Status::ok,"actual item label allocator");
        else{visual::Point ignored{};check(visuals.buff_label_position(s,ignored)==visual::Status::ok,"actual resist/protect label position");(void)visuals.buff_label_direction(s);}
    }
    void begin_delayed_logging(){++batches;trace+='D';event.mode=events::Logging::delayed;}
    void flush_logging(){++flushes;trace+='F';event.flush(*this);}
    void stop(Domain,unsigned,EntityId){throw std::runtime_error("shared Buff transition failure");}
#include "../generator/random_stack_atoms.inc"
#include "../generator/priority_steal_atoms.inc"
};
void check_snapshot(const Host& h){check(h.reads==std::vector<I64>{101,102,103,104,105,106,107},"snapshot reads all positive/zero current slots in exact seven-key Source order");}
void enough_priority_no_selector_and_original_parent(){
    Host h;h.seed(1,102,5);h.seed(1,101,7);const auto math=h.s.rng.math.get_state();auto rng=h.s.rng.core;
    const auto parent=h.event.events.create(0,99,events::Origin::none());
    h.rule_steal_random_buff_priority_enum(2,2,parent,scalar_views::buffs(),102);check_snapshot(h);
    check(h.bounds.empty()&&h.opponents==2&&h.characters==1,"priority2 reserves without selector draws,then live loss/gain receivers");
    check(h.buff(1,102).amount==3&&h.buff(0,102).amount==2&&h.buff(1,101).amount==7,"priority consumed before any other Buff");
    const auto* loss=h.event.events.get(2);const auto* gain=h.event.events.get(3);
    check(loss->integer==-2&&gain->integer==2&&loss->parent==parent&&gain->parent==parent,"BOTH events retain original parent,not loss id");
    check(!loss->was_used&&!gain->was_used&&!gain->was_reflected&&gain->origin.entity==2,"ordinary self-origin stack flags retained");
    check(h.event.events.logged==std::vector<EventId>{2,3}&&h.callbacks==2&&h.batches==1&&h.flushes==1,"actual batch flush logs/emits both stable events");
    for(int n=0;n<4;++n)(void)rng.randf_range(0,1);
    check(h.s.rng.core.get_state()==rng.get_state()&&h.s.rng.math.get_state()==math,"only two label2-draws,no priority selector or Math draw");
}
void partial_absent_singleton_and_exhaustion(){
    Host h;h.labels=false;h.seed(1,102,1);h.seed(1,101,2);auto rng=h.s.rng.core;
    h.rule_steal_random_buff_priority_enum(2,3,no_event,scalar_views::buffs(),102);check_snapshot(h);
    check(h.bounds==std::vector<std::array<I64,2>>{{0,0},{0,0}},"remaining singleton still draws twice after priority reserve1");
    I64 ignored=0;check(rng.randi_range(0,0,ignored)&&rng.randi_range(0,0,ignored),"reference real Core singleton draws");
    check(h.s.rng.core.get_state()==rng.get_state(),"priority phase adds no extra selector RNG");
    check(h.event.events.get(1)->type==102&&h.event.events.get(3)->type==101,"priority-first then random first-selection Dictionary order");
    check(h.event.events.get(3)->integer==-2&&h.event.events.get(4)->integer==2,"duplicate random picks aggregate original count2");
    check(h.trace.find('R')<h.trace.find('D')&&h.trace.find('R',h.trace.find('D'))==std::string::npos,"selection completes before all mutations");
    Host absent;absent.labels=false;absent.seed(1,107,1);
    absent.rule_steal_random_buff_priority_enum(2,5,no_event,scalar_views::buffs(),102);
    check(absent.bounds==std::vector<std::array<I64,2>>{{0,0}}&&absent.buff(0,107).amount==1,"absent priority falls back,exhaustion suppresses later draws");
}
void protection_overdraw_resistance_and_live_null_receivers(){
    Host p;p.seed(1,102,2);p.buff(1,102).cleanse_protection_chance_percent=100;
    const auto parent=p.event.events.create(0,99,events::Origin::none());
    p.rule_steal_random_buff_priority_enum(2,2,parent,scalar_views::buffs(),102);
    check(p.buff(1,102).amount==2&&p.buff(0,102).amount==2,"protected loss still gives original selected count");
    check(p.event.events.get(2)->was_protected&&p.event.events.get(3)->parent==parent,"protection does not become gain parent");
    Host over;over.labels=false;over.seed(1,102,2);
    over.opponent_hook=[&](unsigned call){if(call==2)over.seed(1,102,1);};
    over.rule_steal_random_buff_priority_enum(2,2,no_event,scalar_views::buffs(),102);
    check(over.event.events.get(1)->integer==-1&&over.event.events.get(2)->integer==2,"live overdraw cannot replace snapshot selected amount2 with actual loss1");
    Host resist;resist.labels=false;resist.seed(1,102,2);resist.buff(0,102).resist_chance_percent=100;
    resist.rule_steal_random_buff_priority_enum(2,2,no_event,scalar_views::buffs(),102);
    check(resist.buff(1,102).amount==0&&resist.buff(0,102).amount==0&&resist.event.events.get(2)->was_resisted,"real resisted gain emits flags while loss remains real");
    Host nl;nl.labels=false;nl.seed(1,102,2);nl.opponent_hook=[&](unsigned call){if(call==2)nl.loser=no_entity;};
    nl.rule_steal_random_buff_priority_enum(2,2,no_event,scalar_views::buffs(),102);
    check(nl.event.events.count==1&&nl.event.events.get(1)->integer==2&&nl.buff(1,102).amount==2,"live Null loser skips loss,not original selected gain");
    Host ng;ng.labels=false;ng.seed(1,102,2);ng.receiver=no_entity;
    ng.rule_steal_random_buff_priority_enum(2,2,no_event,scalar_views::buffs(),102);
    check(ng.event.events.count==1&&ng.event.events.get(1)->integer==-2&&ng.buff(1,102).amount==0,"Null gain receiver skips callee after real loss");
}
void empty_nonpositive_and_null_still_flush_old_queue(){
    for(int mode=0;mode<3;++mode){
        Host h;h.labels=false;h.seed(1,102,3);h.event.mode=events::Logging::delayed;
        const auto prior=h.stacks.gain(h,0,101,1,-1.0,2,no_event);check(bool(prior),"real preexisting queued Buff event");
        const auto rng=h.s.rng.core.get_state();const auto math=h.s.rng.math.get_state();
        if(mode==2)h.loser=no_entity;
        const I64 amount=mode==0?I64{0}:mode==1?I64{-2}:I64{2};
        h.rule_steal_random_buff_priority_enum(2,amount,no_event,scalar_views::buffs(),102);
        check(h.batches==1&&h.flushes==1&&h.event.mode==events::Logging::instant&&h.event.pending.empty(),"empty result still enters and flushes real prior batch");
        check(h.event.events.logged==std::vector<EventId>{prior.event}&&h.callbacks==1,"preexisting event is actually published");
        check(h.bounds.empty()&&h.characters==0&&h.opponents==1,"no application getters or draws after empty selection");
        check(h.reads.size()==(mode==2?0u:7u),"nonpositive preserves7 snapshot reads;Null target has7 Null method no-ops");
        check(h.s.rng.core.get_state()==rng&&h.s.rng.math.get_state()==math,"no hidden empty/priority RNG consumption");
    }
}
void nested_flush_preserves_outer_snapshot_and_original_ancestry(){
    Host h;h.labels=false;h.seed(1,102,2);h.event.mode=events::Logging::delayed;
    const auto old=h.stacks.gain(h,0,101,1,-1.0,2,no_event);check(bool(old),"real queued Lucky event before priority helper");
    bool nested=false;
    h.listener=[&](const EventArgs& args){
        if(args.event==old.event&&!nested){
            nested=true;check(h.buff(1,102).amount==0&&h.buff(0,102).amount==2,"old queue callback runs after all outer applications");
            h.loser=0;h.receiver=1;
            h.rule_steal_random_buff_priority_enum(2,1,args.event,scalar_views::buffs(),102);
            h.loser=1;h.receiver=0;
        }
    };
    h.rule_steal_random_buff_priority_enum(2,2,no_event,scalar_views::buffs(),102);
    check(nested&&h.event.events.logged==std::vector<EventId>{1,4,5,2,3},"inner real flush drains newbatch while outer captured array stays ordered");
    check(h.event.events.get(4)->parent==old.event&&h.event.events.get(5)->parent==old.event&&h.event.events.get(2)->parent==no_event&&h.event.events.get(3)->parent==no_event,"nested and outer loss/gain each keep original parents");
    check(h.buff(0,102).amount==1&&h.buff(1,102).amount==1&&h.batches==2&&h.flushes==2,"nested live actors consume independent selection and complete both batches");
}
}
int main(){const auto csr=_mm_getcsr();try{
    enough_priority_no_selector_and_original_parent();partial_absent_singleton_and_exhaustion();
    protection_overdraw_resistance_and_live_null_receivers();empty_nonpositive_and_null_still_flush_old_queue();
    nested_flush_preserves_outer_snapshot_and_original_ancestry();_mm_setcsr(csr);
    std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"fixed getBuffs/Int102 priority prefix and actual selector/Buff/EventStore/live Bus/visual RNG;fixture actor/listener endpoints,not whole217 Native acceptance\"}\n",checks);return 0;
}catch(const std::exception& e){_mm_setcsr(csr);std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,e.what());return 1;}}
