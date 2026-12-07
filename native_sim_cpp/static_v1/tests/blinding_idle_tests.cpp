// Actual private atoms,CharacterState,EventBus and epoch ItemTimer runtime.
// This is a minimal frame hook,NOT frame::tick or generated Lightsaber:
// snapshots/threshold debit are exterior mocks;damage,temporary Blind,geometry,
// activation RNG and the complete generated259/385 battle are not exercised.
#include "../runtime/event_runtime.hpp"
#include "../runtime/frame_runtime.hpp"
#include "../runtime/rule_timers.hpp"
#include <cstdio>
#include <functional>
#include <memory>
#include <stdexcept>
#include <vector>
#include <xmmintrin.h>
using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool ok,const char* why){++checks;if(!ok)throw std::runtime_error(why);}
constexpr auto ended=static_cast<std::uint16_t>(catalog::signals::SignalKey::blinding_light_ended);
constexpr auto regen_changed=static_cast<std::uint16_t>(catalog::signals::SignalKey::character_regeneration_changed);
struct RestoreMxcsr {unsigned saved=_mm_getcsr();~RestoreMxcsr(){_mm_setcsr(saved);}};
struct Host {
    enum class Domain {unsupported};
    std::unique_ptr<battle::BattleState> owned=std::make_unique<battle::BattleState>();
    battle::BattleState& s=*owned;
    frame::FrameState frames{};
    events::Runtime event;
    rule_timers::Runtime timers;
    rule_timers::Context clock{};
    rule_timers::TimerId timer=rule_timers::no_timer;
    std::function<void(EntityId,MethodId,const EventArgs&)> listener;
    std::vector<MethodId> trace;
    std::vector<EntityId> claims;
    I64 mock_regen=10;
    unsigned mock_snapshots=0,timeouts=0;
    bool failed=false;
    Host() {
        check(s.reset(3),"real battle reset");s.item_count=3;
        for(EntityId id=2;id<5;++id){s.item(id).id=id;s.item(id).side=id==4?1:0;}
        s.rng.core=RngStream::seeded(1729);s.rng.math=RngStream::seeded(11);
        event.reset(5);check(timers.reset(5)==rule_timers::Status::ok,"actual timer owner reset");
        const auto made=timers.new_item_timer(*this,EntityId{2},rule_timers::NameKey{1},MethodId{40},false);
        check(bool(made),"exact owner-bound one-shot ItemTimer");timer=made.id;
        rule_blinding_idle_reset();
    }
    void stop(Domain,unsigned,EntityId){failed=true;}
    bool fight_ended() const{return s.fight_ended||failed;}
    EventArgs arguments(EventId id) const {
        const auto* row=event.events.get(id);
        return {id,row&&row->origin.kind==events::OriginKind::entity?row->origin.entity:no_entity};
    }
    void dispatch(EntityId receiver,MethodId method,const EventArgs& args) {
        trace.push_back(method);if(listener)listener(receiver,method,args);
    }
    rule_timers::Context timer_context() const{return clock;}
    void dispatch_timer(EntityId receiver,MethodId method) {
        check(receiver==2&&method==40,"actual timer retains Item owner and callback");
        ++timeouts;++mock_snapshots; // Mock exterior setState(false) snapshot.
        rule_queue_blinding_idle(EntityId{s.item(receiver).side});
    }
    void timer_pass(F64 delta) {
        ++clock.epoch;clock.time+=delta;clock.in_pass=true;frames.phase=frame::Phase::PlayerTimers;
        check(timers.tick_owner(*this,EntityId{2},delta)==rule_timers::Status::ok,"actual epoch timer pass");
        clock.in_pass=false;
    }
    void connect_ended() {
        check(event.bus.connect(0,ended,2,10),"player ended listener");
        check(event.bus.connect(1,ended,4,11),"opponent ended listener");
    }
    // Only a threshold/debit driver for synchronous arbitration;not the leaf.
    void try_claim(EntityId receiver,I64 amount) {
        if(amount<0)return;
        if(!rule_blinding_light_active(0)&&mock_regen>=3) {
            rule_start_blinding_light(0);claims.push_back(receiver);
            mock_regen-=3;
            EventArgs loss;loss.integer=-3;loss.amount=-3;
            event.bus.emit(*this,0,regen_changed,loss);
        }
    }
#include "../generator/blinding_idle_atoms.inc"
};

void order_dedupe_and_signal_payload() {
    Host h;h.connect_ended();const auto core=h.s.rng.core.get_state(),math=h.s.rng.math.get_state();
    h.listener=[&](EntityId,MethodId method,const EventArgs& args){
        const auto side=method==10?0:1;
        check(!h.s.characters[side].blinding_light_active,"flag false before synchronous ended listener");
        check(args.event==no_event&&args.origin==no_entity&&args.damage==no_damage,"one actual default Null Event payload,no fabricated parent");
    };
    h.rule_start_blinding_light(0);h.rule_start_blinding_light(1);
    check(h.rule_blinding_light_active(0)&&h.rule_blinding_light_active(1),"actual existing Bool storage");
    h.rule_queue_blinding_idle(1);h.rule_queue_blinding_idle(0);h.rule_queue_blinding_idle(1);h.rule_queue_blinding_idle(no_entity);
    check(sizeof(h.rule_blinding_idle_pending_mask)==1&&h.rule_blinding_idle_pending_mask==3,"one-byte private storage and per-target dedupe");
    h.rule_flush_blinding_idle_calls();
    check(h.trace==std::vector<MethodId>({10,11}),"Player before Opponent,independent of enqueue order");
    check(h.rule_blinding_idle_pending_mask==0&&h.event.events.count==0,"raw signal creates/logs no Event and clears batch");
    check(h.s.rng.core.get_state()==core&&h.s.rng.math.get_state()==math,"scheduler has no direct RNG draws");
    h.rule_flush_blinding_idle_calls();check(h.trace.size()==2,"empty flush does not repeat old callbacks");
}

void terminal_entry_and_mid_batch_are_distinct() {
    Host before;before.connect_ended();before.rule_start_blinding_light(0);before.rule_start_blinding_light(1);
    before.rule_queue_blinding_idle(0);before.rule_queue_blinding_idle(1);before.frames.context_fight_ended=true;
    before.rule_flush_blinding_idle_calls();
    check(before.trace.empty()&&before.rule_blinding_idle_pending_mask==0,"terminal entry drops captured pending batch");
    check(before.rule_blinding_light_active(0)&&before.rule_blinding_light_active(1),"terminal drop does not clear business flags");
    Host middle;middle.connect_ended();middle.rule_start_blinding_light(0);middle.rule_start_blinding_light(1);
    middle.listener=[&](EntityId,MethodId method,const EventArgs&){
        if(method==10) {
            check(middle.rule_blinding_idle_pending_mask==0,"snapshot clears pending BEFORE first listener");
            middle.frames.context_fight_ended=true;
            middle.rule_start_blinding_light(0);middle.rule_queue_blinding_idle(0);
        }
    };
    middle.rule_queue_blinding_idle(1);middle.rule_queue_blinding_idle(0);middle.rule_flush_blinding_idle_calls();
    check(middle.trace==std::vector<MethodId>({10,11}),"mid-batch terminal does not skip original Opponent callback");
    check(middle.rule_blinding_light_active(0)&&!middle.rule_blinding_light_active(1)&&middle.rule_blinding_idle_pending_mask==1,
          "reentrant new queue survives while original snapshot completes");
    middle.rule_flush_blinding_idle_calls();
    check(middle.trace.size()==2&&middle.rule_blinding_idle_pending_mask==0&&middle.rule_blinding_light_active(0),
          "later terminal-entry flush drops new request without clearing newly active flag");

    Host business_end;business_end.connect_ended();
    business_end.rule_start_blinding_light(0);business_end.rule_start_blinding_light(1);
    business_end.listener=[&](EntityId,MethodId method,const EventArgs&){if(method==10){
        business_end.frames.context_fight_ended=true;business_end.s.fight_ended=true;
    }};
    business_end.rule_queue_blinding_idle(0);business_end.rule_queue_blinding_idle(1);
    business_end.rule_flush_blinding_idle_calls();
    check(business_end.trace==std::vector<MethodId>({10})&&!business_end.rule_blinding_light_active(1),
          "real Bus terminal guard suppresses Opp listener but snapshot still executes Opp end Bool write");
}

void new_enqueue_waits_for_later_flush_and_reset() {
    Host h;h.connect_ended();bool once=false;
    h.listener=[&](EntityId,MethodId method,const EventArgs&){if(method==10&&!once){
        once=true;h.rule_queue_blinding_idle(1);h.rule_queue_blinding_idle(1);
    }};
    h.rule_queue_blinding_idle(0);h.rule_flush_blinding_idle_calls();
    check(h.trace==std::vector<MethodId>({10})&&h.rule_blinding_idle_pending_mask==2,"new callback not consumed recursively in current batch");
    h.rule_flush_blinding_idle_calls();check(h.trace==std::vector<MethodId>({10,11}),"new callback executes once at next flush");
    h.rule_start_blinding_light(0);h.rule_queue_blinding_idle(0);h.rule_blinding_idle_reset();
    check(h.rule_blinding_idle_pending_mask==0&&h.rule_blinding_light_active(0),"private reset clears pending only,not Character business state");
    h.rule_flush_blinding_idle_calls();check(h.trace.size()==2,"reset prevents stale next-battle dispatch");
}

void real_timer_interval_and_synchronous_shared_mutex() {
    Host timer;timer.connect_ended();timer.rule_start_blinding_light(0);
    check(timer.timers.start(timer,timer.timer,0.25)==rule_timers::Status::ok,"actual one-shot duration start");
    timer.timer_pass(0.25);check(timer.timeouts==0&&timer.rule_blinding_light_active(0),"strict negative timer expiry");
    timer.timer_pass(0.25);
    check(timer.timeouts==1&&timer.mock_snapshots==1&&timer.rule_blinding_light_active(0)&&timer.rule_blinding_idle_pending_mask==1,
          "timeout snapshot occurs but shared flag remains active until idle flush");
    timer.frames.phase=frame::Phase::Deferred;timer.rule_flush_blinding_idle_calls();timer.frames.phase=frame::Phase::Idle;
    check(!timer.rule_blinding_light_active(0)&&timer.trace==std::vector<MethodId>({10}),"minimal real frame hook ends light before visual idle");
    check(timer.timers.stop(timer,timer.timer)==rule_timers::Status::ok,"actual Source combatEnd timer stop");
    timer.timer_pass(1.0);check(timer.timeouts==1,"stopped timer does not enqueue again");

    Host mutex;
    for(EntityId item:{EntityId{2},EntityId{3}}) {
        check(mutex.event.bus.connect(0,regen_changed,item,20),"actual ordered regeneration listener");
        check(mutex.event.bus.connect(0,ended,item,21),"actual ordered ended listener");
    }
    mutex.listener=[&](EntityId receiver,MethodId method,const EventArgs& args){
        if(method==20)mutex.try_claim(receiver,args.integer);
        else if(method==21){check(args.event==no_event,"ended listener sees Null event");mutex.try_claim(receiver,0);}
    };
    EventArgs gain;gain.integer=1;gain.amount=1;mutex.event.bus.emit(mutex,0,regen_changed,gain);
    check(mutex.claims==std::vector<EntityId>({2})&&mutex.mock_regen==7,"first same-side listener sets flag before nested loss listeners");
    mutex.rule_queue_blinding_idle(0);mutex.rule_flush_blinding_idle_calls();
    check(mutex.claims==std::vector<EntityId>({2,2})&&mutex.mock_regen==4&&mutex.rule_blinding_light_active(0),
          "end false-before-signal allows first listener to reclaim;later listener sees true");
}

void null_and_fp_passthrough() {
    Host null;null.rule_start_blinding_light(no_entity);null.rule_end_blinding_light(no_entity);null.rule_queue_blinding_idle(no_entity);
    check(!null.failed&&null.trace.empty()&&null.rule_blinding_idle_pending_mask==0,"Null void methods/queue skip without fabricating signal");
    (void)null.rule_blinding_light_active(no_entity);check(null.failed,"Null getter is rejected,not successful Bool false");
    // All nonnull inputs are authenticated CharacterRef0/1. Arbitrary Item or
    // integer IDs are outside this private ABI,not a hot guarded input domain.
    RestoreMxcsr restore;
    for(unsigned rounding=0;rounding<4;++rounding)for(unsigned ftz=0;ftz<2;++ftz)for(unsigned daz=0;daz<2;++daz) {
        Host h;h.connect_ended();const auto core=h.s.rng.core.get_state(),math=h.s.rng.math.get_state();
        const unsigned mode=(restore.saved&~0xe07fu)|0x1f80u|(rounding<<13)|(ftz<<15)|(daz<<6)|0x20u;
        _mm_setcsr(mode);h.rule_start_blinding_light(0);h.rule_queue_blinding_idle(0);h.rule_flush_blinding_idle_calls();
        const unsigned after=_mm_getcsr();_mm_setcsr(restore.saved);
        check(after==mode&&h.s.rng.core.get_state()==core&&h.s.rng.math.get_state()==math,
              "private Bool/scheduler/empty bus listener preserves MXCSR and both RNG states in16modes");
    }
}
}
int main() {
    try {
        order_dedupe_and_signal_payload();terminal_entry_and_mid_batch_are_distinct();
        new_enqueue_waits_for_later_flush_and_reset();real_timer_interval_and_synchronous_shared_mutex();null_and_fp_passthrough();
        std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"actual atoms+CharacterState+Bus+ItemTimer;minimal frame hook,mock leaf exterior\"}\n",checks);return 0;
    }catch(const std::exception& e){std::printf("{\"passed\":false,\"checks\":%u,\"error\":\"%s\"}\n",checks,e.what());return 1;}
}
