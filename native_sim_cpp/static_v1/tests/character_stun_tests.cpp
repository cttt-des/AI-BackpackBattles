#include "../runtime/battle_state.hpp"
#include "../runtime/damage_runtime.hpp"
#include "../runtime/event_runtime.hpp"
#include "../runtime/numeric.hpp"
#include <cstdio>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>
using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool ok,const char* why){++checks;if(!ok)throw std::runtime_error(why);}
constexpr auto stunned=static_cast<std::uint16_t>(catalog::signals::SignalKey::character_stunned);
struct Host {
    std::unique_ptr<battle::BattleState> owned=std::make_unique<battle::BattleState>();
    battle::BattleState& s=*owned;
    events::Runtime event;
    std::vector<std::string> trace;
    unsigned rolls=0,labels=0,listeners=0,character_queries=0,opponent_queries=0;
    bool visuals=true,listener_draw=false,mutate_duration=false;
    double listener_seen_duration=0;EventId listener_event=no_event;
    Host(){
        check(s.reset(1),"actual one-item battle state");s.item_count=1;
        s.rng.core=RngStream::seeded(1729);s.rng.math=RngStream::seeded(19);
        for(auto& c:s.characters){c.stunned_duration=0;c.stun_resistance=0;c.stun_resistance_rng=BalancedRng::defaults();}
        event.reset(3);check(event.bus.connect(0,stunned,2,1),"actual Bus listener on explicit Character0");
    }
    bool visual_rng_enabled()const{return visuals;}
    bool roll_percent(BalancedRng& rng,double p){++rolls;trace.push_back("roll");return rng.roll_percent(s.rng.core,p);}
    double uniform(double lo,double hi){++labels;trace.push_back("draw");return s.rng.core.randf_range(lo,hi);}
    bool fight_ended()const{return false;}
    void on_log(const events::Event& row){trace.push_back("log"+std::to_string(row.type));}
    EventId create_event(int type,events::Origin origin,EventId parent,int target){
        trace.push_back("create"+std::to_string(type));return event.events.create(0,type,origin,parent,target);
    }
    void emit(EntityId target,std::uint16_t signal,EventId id){EventArgs args;args.event=id;event.emit(*this,target,signal,id,args);}
    void log_event(EventId id){emit(no_entity,no_signal,id);}
    void dispatch(EntityId,MethodId,const EventArgs& args){
        ++listeners;trace.push_back("listener");listener_seen_duration=s.characters[0].stunned_duration;listener_event=args.event;
        if(mutate_duration)s.characters[0].stunned_duration=-20;
        if(listener_draw)(void)uniform(0,1);
    }
#include "../generator/character_stun_atoms.inc"
};
void no_resist_original_tag_max_and_parent(){
    Host h;h.s.characters[0].stunned_duration=7.5;h.listener_draw=true;h.mutate_duration=true;
    auto parent=h.event.events.create(0,99,events::Origin::none());
    h.rule_character_stun_direct(0,F64{2.25},2,parent);
    const auto* row=h.event.events.get(2);
    check(h.rolls==1&&h.listeners==1&&h.labels==4,"one real resistance invocation and listener draw then three labels");
    check(h.trace==std::vector<std::string>{"roll","create9","log9","listener","draw","draw","draw","draw"},"unresisted log/listener precedes post-call labels");
    check(h.listener_seen_duration==7.5&&h.s.characters[0].stunned_duration==-20,"max precedes listener and no post-listener state overwrite");
    check(row&&row->type==9&&row->target==0&&row->origin.kind==events::OriginKind::entity&&row->origin.entity==2&&row->parent==parent,"actual target/item/parent identity");
    check(row->params==events::duration_float&&row->real==2.25,"event retains original Float duration rather than max/listener value");
    check(h.character_queries==0&&h.opponent_queries==0,"direct body needs no Character/opponent dispatch");
    Host ints;ints.visuals=false;
    constexpr I64 large=9007199254740993LL;
    ints.rule_stun_character_item(1,large,2);
    const auto* integer=ints.event.events.get(1);
    check(integer->params==events::duration_int&&integer->integer==large&&integer->target==1&&integer->parent==no_event,"shared old Int path keeps full-width tag/default parent");
    check(ints.s.characters[1].stunned_duration==numeric::as_float(large),"only typed state assignment converts large Int to Float");
    Host zero;zero.s.characters[0].stunned_duration=3;
    zero.rule_stun_character_item(0,I64{-2},2);
    check(zero.labels==0&&zero.s.characters[0].stunned_duration==3&&zero.event.events.get(1)->integer==-2,"negative duration event is preserved without label/max clamp substitution");
    zero.rule_character_stun_direct(0,F64{0.0},2);
    check(zero.labels==0&&zero.event.events.get(2)->params==events::duration_float,"Float zero emits its tag without labels");
}
void resisted_order_and_real_balanced_rng(){
    Host h;h.s.characters[0].stun_resistance=100;h.s.characters[0].stunned_duration=8;
    h.rule_character_stun_direct(0,F64{9.0},2);
    check(h.trace==std::vector<std::string>{"roll","draw","draw","draw","create10","log10"},"resist label position/direction precede type10 creation/log");
    check(h.listeners==0&&h.s.characters[0].stunned_duration==8&&h.event.events.get(1)->params==0,"resist leaves duration and emits no stunned signal/payload");
    Host rng;rng.visuals=false;rng.s.characters[0].stun_resistance=37;
    auto expected_rng=rng.s.rng.core;auto expected_adapter=rng.s.characters[0].stun_resistance_rng;
    const bool expected=expected_adapter.roll_percent(expected_rng,37);
    rng.rule_character_stun_direct(0,F64{1.0},2);
    const auto& actual=rng.s.characters[0].stun_resistance_rng;
    check(rng.s.rng.core.get_state()==expected_rng.get_state()&&actual.expected_wins==expected_adapter.expected_wins&&actual.wins==expected_adapter.wins&&actual.last_result==expected_adapter.last_result,"actual shared BalancedRng adapter and stream transitions");
    check(rng.event.events.get(1)->type==(expected?10:9),"resistance outcome comes from BalancedRng");
    for(double percent:{0.0,100.0}){Host extreme;extreme.visuals=false;extreme.s.characters[0].stun_resistance=percent;
        extreme.rule_character_stun_direct(0,F64{1.0},2);check(extreme.rolls==1,"even extreme percentages invoke the actual adapter exactly once");}
}
void null_and_delayed_emission(){
    Host null;const auto saved=null.s.rng.core.get_state();
    null.rule_character_stun_direct(no_entity,F64{4},2);
    check(null.trace.empty()&&null.rolls==0&&null.event.events.count==0&&null.s.rng.core.get_state()==saved,"Null target skips entire callee body/RNG/event work");
    Host delayed;delayed.event.mode=events::Logging::delayed;delayed.listener_draw=true;
    delayed.rule_character_stun_direct(0,F64{2},2);
    check(delayed.listeners==0&&delayed.labels==3&&delayed.event.pending.size()==1&&delayed.event.events.logged_count==0,"direct helper never flushes delayed Event emission");
    check(delayed.trace==std::vector<std::string>{"roll","create9","draw","draw","draw"},"delayed labels follow queue insertion and precede listener");
    delayed.event.flush(delayed);
    check(delayed.listeners==1&&delayed.labels==4&&delayed.event.pending.empty()&&delayed.listener_event==1,"existing runtime flush owns later logging/listener draw");
}
}
int main(){try{no_resist_original_tag_max_and_parent();resisted_order_and_real_balanced_rng();null_and_delayed_emission();
    std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"actual shared Character stun body,real BalancedRng/Event/Bus;mock label and listener endpoints,not battle acceptance\"}\n",checks);return 0;}
catch(const std::exception& e){std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,e.what());return 1;}}
