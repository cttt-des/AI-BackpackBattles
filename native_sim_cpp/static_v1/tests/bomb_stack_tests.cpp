// New private Character-call transport only; not a handwritten Bomb leaf.
// Real shared Buff/EventStore/Bus/visual/Core+Math RNG, fixture actor/metrics.
// These hand-driven sequences are input stimuli,not generated Session proof.
#define main bomb_stack_unused_priority_component_main
#include "priority_steal_tests.cpp"
#undef main

namespace {
struct BombHost : Host {
    enum class Domain { buff };
    struct LabelAt { buffs::Label value;std::size_t position; };
    std::vector<LabelAt> labels_seen;
    BombHost(){s.item(2).item_id=52;}
    void buff_label(const buffs::Label& value) {
        labels_seen.push_back({value,trace.size()});
        Host::buff_label(value); // real visual/RNG exactly once
    }
    void dispatch(EntityId,MethodId,const EventArgs& args) {
        ++callbacks;trace+='x';dispatched.push_back(args.event);if(listener)listener(args);
    }
    void emit_stack_changed(std::uint8_t side,int type,I64 amount,EventId id) {
        trace+='s';EventArgs args;args.event=id;args.integer=amount;args.origin=side;
        event.emit(*this,side,signal(type),id,args);
    }
    void stop(Domain,unsigned,EntityId){throw std::runtime_error("Bomb shared Buff failure");}
#include "../generator/bomb_stack_atoms.inc"
};

EventId direct_source_call(BombHost& h,EntityId receiver,I64 key,I64 amount,EntityId item) {
    // Frozen CoreCharacter.useStacks: Null AttrCall skips method;otherwise
    // return buffs[key].loseStacks(amount,item,defaultNull,true). Real engine,
    // not a second arithmetic algorithm or additional FP reference work.
    if(receiver==no_entity)return no_event;
    const auto result=h.stacks.use(h,static_cast<std::uint8_t>(receiver),
        static_cast<std::int32_t>(key),amount,item,no_event);
    check(bool(result),"reference actual shared engine status");return result.event;
}

void transport_matches_actual_shared_transition_16csr() {
    const auto saved=_mm_getcsr();
    for(unsigned mode=0;mode<16;++mode)for(I64 request:{I64{-1},I64{0},I64{1},I64{4}}) {
        BombHost candidate,reference;
        for(int type=101;type<=107;++type) {
            candidate.seed(0,type,2);reference.seed(0,type,2);
            // useStacks must bypass protection/resistance. These chances
            // would be observable RNG/amount changes under used=false.
            candidate.buff(0,type).cleanse_protection_chance_percent=100;
            reference.buff(0,type).cleanse_protection_chance_percent=100;
            candidate.buff(0,type).resist_chance_percent=100;
            reference.buff(0,type).resist_chance_percent=100;
        }
        const unsigned initial=0x1f80u|((mode&3u)<<13)|((mode&4u)?0x8000u:0u)|((mode&8u)?0x40u:0u);
        _mm_setcsr(initial);
        std::array<EventId,7> actual{};
        for(int type=101;type<=107;++type)
            actual[type-101]=candidate.rule_bomb_use_stacks(0,type,request,2);
        const auto candidate_csr=_mm_getcsr();
        _mm_setcsr(initial);
        std::array<EventId,7> expected{};
        for(int type=101;type<=107;++type)
            expected[type-101]=direct_source_call(reference,0,type,request,2);
        const auto reference_csr=_mm_getcsr();_mm_setcsr(saved);
        check(actual==expected,"nullable Event identity matches original Character transition");
        check(candidate_csr==reference_csr,"strict complete MXCSR equality;independent FTZ/DAZ16 modes");
        check(candidate.trace==reference.trace,"same real labels/metrics/dispatch/RNG order");
        check(candidate.s.rng.core.get_state()==reference.s.rng.core.get_state()&&
            candidate.s.rng.math.get_state()==reference.s.rng.math.get_state(),"complete Core and Math RNG state");
        check(candidate.event.events.logged==reference.event.events.logged,"same original event publication");
        for(int type=101;type<=107;++type) {
            const auto& a=candidate.buff(0,type);const auto& b=reference.buff(0,type);
            check(a.amount==b.amount&&a.permanent_stacks==b.permanent_stacks,"actual zero/negative/overdraw bookkeeping preserved");
            const auto id=actual[type-101];
            if(id==no_event){check(request<=0,"nonpositive transition has no Event");continue;}
            const auto* e=candidate.event.events.get(id);
            check(e&&e->integer==-(request<2?request:2)&&e->was_used&&!e->was_protected&&
                !e->was_reflected&&e->parent==no_event&&e->origin.entity==2&&
                (e->params&events::amount_int),"Int actual amount/defaultNull parent/self origin/used flags");
        }
    }
    _mm_setcsr(saved);
}

void null_receiver_and_no_batch_work() {
    BombHost h;h.seed(0,101,3);
    const auto core=h.s.rng.core.get_state(),math=h.s.rng.math.get_state();
    const auto before=h.trace;
    check(h.rule_bomb_use_stacks(no_entity,101,2,2)==no_event,"actual Nullreceiver returns Null Event");
    check(h.trace==before&&h.buff(0,101).amount==3&&h.event.events.count==0,"Nullreceiver does not enter callee");
    check(h.s.rng.core.get_state()==core&&h.s.rng.math.get_state()==math,"Nullreceiver adds no RNG");
    check(h.batches==0&&h.flushes==0,"bridge owns no mode/queue/flush");
}

void synchronous_listener_precedes_exact_item_label() {
    BombHost h;h.seed(0,101,3);std::size_t listener_at=0;
    h.listener=[&](const EventArgs& args){
        check(args.integer==-2&&h.buff(0,101).amount==1,"live post-use state inside real listener");
        listener_at=h.trace.size()-1;
    };
    const auto id=h.rule_bomb_use_stacks(0,101,2,2);
    check(id!=no_event&&h.callbacks==1&&h.labels_seen.size()==1,"one real listener and label");
    const auto& label=h.labels_seen[0];
    check(label.value.kind==buffs::LabelKind::Item&&label.value.amount==-2&&
        listener_at<label.position,"actual used listener before its negative Item label");
}

void requested_live_counts_old_queue_and_nested_open_flush() {
    BombHost h;h.labels=false;
    // Existing outer queue predates this Source stimulus. It is not replaced.
    h.begin_delayed_logging();
    const auto old=h.stacks.gain(h,1,102,1,-1.0,2,no_event);check(bool(old),"real old queued event");
    for(int type=101;type<=107;++type)h.seed(0,type,type-100);
    std::array<EventId,7> outer{};I64 requested_total=0;
    for(int type=101;type<=107;++type) {
        const auto requested=h.rule_character_stack(0,type);requested_total+=requested;
        // A call-between-read-and-use stimulus proves transport never replaces
        // the Source's original requested local with a return-event amount.
        if(type==101)h.seed(0,type,0);
        outer[type-101]=h.rule_bomb_use_stacks(0,type,requested,2);
    }
    check(requested_total==28&&outer[0]==no_event,"original requested total survives actual zero loss");
    check(h.callbacks==0&&h.event.pending.size()==7,"old queue plus six real uses remain delayed");
    std::vector<EventId> outer_saved;
    for(const auto id:outer)if(id!=no_event)outer_saved.push_back(id);
    bool nested=false;EventId nested_id=no_event;
    h.listener=[&](const EventArgs& args){
        if(args.event==old.event&&!nested) {
            nested=true;for(int type=101;type<=107;++type)check(h.buff(0,type).amount==0,"old callback sees completed original loop");
            h.seed(1,103,2);h.begin_delayed_logging();
            nested_id=h.rule_bomb_use_stacks(1,103,1,2);
            h.flush_logging();
        }
    };
    h.flush_logging();
    std::vector<EventId> expected{old.event,nested_id};
    expected.insert(expected.end(),outer_saved.begin(),outer_saved.end());
    check(nested&&h.dispatched==expected&&h.event.events.logged==expected,"nested flush preserves captured old queue and outer Event lifetime/order");
    check(h.event.mode==events::Logging::instant&&h.event.pending.empty(),"original open flush ends Instant with no lost nested batch");
    check(h.event.events.get(outer_saved[0])->integer==-2&&h.event.events.get(nested_id)->parent==no_event,"stable independent event payload and default parent");
}

void temporary_and_negative_requests_use_real_bookkeeping() {
    BombHost h;h.labels=false;
    const auto temporary=h.stacks.gain(h,0,104,3,2.0,2,no_event);check(bool(temporary),"real temporary Buff setup");
    check(h.buff(0,104).permanent_stacks==0,"temporary setup is not permanent");
    const auto id=h.rule_bomb_use_stacks(0,104,2,2);
    check(id!=no_event&&h.buff(0,104).amount==1&&h.buff(0,104).permanent_stacks==0,"actual temporary tail consumed with no fabricated permanent count");
    const auto negative=h.rule_bomb_use_stacks(0,104,-1,2);
    check(negative==no_event&&h.buff(0,104).amount==1,"negative amount follows actual shared transition without positive filter");
}
} // namespace

int main() {
    try {
        transport_matches_actual_shared_transition_16csr();null_receiver_and_no_batch_work();
        synchronous_listener_precedes_exact_item_label();requested_live_counts_old_queue_and_nested_open_flush();
        temporary_and_negative_requests_use_real_bookkeeping();
        std::printf("{\"passed\":true,\"checks\":%u,\"mxcsr_modes\":16,\"scope\":\"private Bomb call bridge versus actual shared use transition;not wholeleaf or Session\"}\n",checks);
        return 0;
    } catch(const std::exception& e) {std::fprintf(stderr,"Bomb bridge: %s\n",e.what());return 1;}
}
