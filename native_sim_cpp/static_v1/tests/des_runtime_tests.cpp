#include "../runtime/des_runtime.hpp"
#include "../runtime/battle_state.hpp"
#include <bit>
#include <cstdio>
#include <functional>
#include <utility>
#include <vector>

namespace {
using namespace static_v1;
using namespace static_v1::des;
unsigned checks=0;
struct Failure { const char* reason; };
void check(bool value,const char* why) { ++checks; if(!value) throw Failure{why}; }
std::uint64_t bits(double value) { return std::bit_cast<std::uint64_t>(value); }
void same(double a,double b,const char* why) { check(bits(a)==bits(b),why); }
Deadline deadline(EntityId owner,std::uint32_t slot,double at=0.0,
                  Phase phase=Phase::OpponentTimers,std::uint32_t order=0) {
    Deadline d{}; d.source={owner,Kind::ItemTimer,slot}; d.at=at;
    d.phase=phase; d.order=order; return d;
}
Options budget(std::uint64_t ticks=8) { Options o; o.max_ticks=ticks; return o; }
struct Node { Deadline d; bool active=true; };
struct Host {
    // Same constructed-prefix convention as battle::BattleState, without the
    // unrelated rule/catalog state in these scheduler-only fixtures.
    struct State { std::uint32_t item_count=2; } storage;
    Scheduler* scheduler=nullptr;
    Initial initial{};
    bool healthy=true, terminal=false, terminal_on_timeout=false;
    Error failure=Error::None;
    std::optional<double> origin;
    std::vector<Node> nodes;
    std::vector<Event> trace;
    std::vector<std::pair<double,double>> advances;
    std::vector<unsigned> entity_collections;
    unsigned global_collections=0, full_collections=0, timeouts=0;
    std::vector<std::uint16_t> global_masks;
    std::vector<unsigned> global_visits;
    std::function<void(Host&,const Event&)> action;
    std::function<void(Host&)> timeout_action;
    State& state() { return storage; }
    bool good() const { return healthy; }
    Initial des_begin(Mode mode) { check(mode==Mode::FrameGrid60Hz,"B1 mode passed to begin"); return initial; }
    std::optional<double> des_combat_origin() const { return origin; }
    bool des_terminal_ready() const { return terminal; }
    std::uint64_t des_event_count() const { return trace.size()+timeouts; }
    void des_fail(Error e) { failure=e; }
    void des_advance(Mode mode,double from,double to) {
        check(mode==Mode::FrameGrid60Hz && to>from,"advance only across a positive interval");
        advances.emplace_back(from,to);
    }
    void des_collect_entity(EntityId entity,Scheduler::Collector& c) {
        if(entity_collections.size()<=entity) entity_collections.resize(std::size_t(entity)+1);
        ++entity_collections[entity]; c.cover(entity);
        for(const auto& n:nodes) if(n.active && n.d.source.owner==entity) c.add(n.d);
    }
    void des_collect_global(Scheduler::Collector& c) {
        ++global_collections;
        global_masks.push_back(c.global_mask());
        if(global_visits.size()<nodes.size()) global_visits.resize(nodes.size());
        for(std::size_t i=0;i<nodes.size();++i) {
            const auto& n=nodes[i];
            if(n.d.source.owner==no_entity && (global_group(n.d.source.kind)&c.global_mask())) {
                ++global_visits[i]; if(n.active) c.add(n.d);
            }
        }
    }
    void des_collect(Scheduler::Collector& c) {
        ++full_collections;
        check(c.global_mask()==GlobalGroup::All,"full reference always collects all groups");
        for(std::uint32_t e=0;e<storage.item_count+2;++e) c.cover(static_cast<EntityId>(e));
        // Deliberately reverse collection order: neither heap insertion order
        // nor dense registration order may affect event ordering.
        for(auto i=nodes.rbegin();i!=nodes.rend();++i)
            if(i->active && (i->d.source.owner==no_entity || i->d.source.owner<storage.item_count+2)) c.add(i->d);
    }
    void des_dispatch(const Event& event) {
        trace.push_back(event);
        for(auto& n:nodes) if(n.d.source.key()==event.deadline.source.key()) n.active=false;
        if(action) action(*this,event);
    }
    void des_timeout() {
        ++timeouts;
        if(terminal_on_timeout) terminal=true;
        if(timeout_action) timeout_action(*this);
    }
    void dirty(EntityId owner) {
        if(owner==no_entity) scheduler->mark_global_dirty(); else scheduler->mark_entity_dirty(owner);
    }
    void enable(std::size_t n) { nodes[n].active=true; dirty(nodes[n].d.source.owner); }
};
Outcome run(Host& h,Scheduler& s,Options o=budget(),bool full=false) {
    h.scheduler=&s; return s.run(h,Mode::FrameGrid60Hz,o,full);
}
void event_equal(const Event& a,const Event& b) {
    check(a.deadline.source.key()==b.deadline.source.key(),"trace source identity");
    same(a.deadline.at,b.deadline.at,"trace absolute deadline bits");
    check(a.deadline.phase==b.deadline.phase && a.deadline.order==b.deadline.order &&
          a.deadline.boundary==b.deadline.boundary &&
          a.deadline.once_per_grid_tick==b.deadline.once_per_grid_tick &&
          a.deadline.earliest_tick==b.deadline.earliest_tick,"trace complete deadline");
    check(a.tick==b.tick && a.microstep==b.microstep,"trace grid tick/microstep");
    same(a.time,b.time,"trace time bits");
}
void equivalent(const Host& a,const Host& b,const Outcome& x,const Outcome& y) {
    check(x.stop==y.stop && x.error==y.error && x.virtual_ticks==y.virtual_ticks &&
          x.dispatches==y.dispatches && x.natural==y.natural && x.timed_out==y.timed_out,
          "reference outcome identity");
    same(x.time,y.time,"reference final time bits");
    check(a.trace.size()==b.trace.size(),"reference trace length");
    for(std::size_t i=0;i<a.trace.size();++i) event_equal(a.trace[i],b.trace[i]);
    check(a.advances==b.advances && a.timeouts==b.timeouts && a.failure==b.failure,
          "reference advances, timeout and failure identity");
    check(a.nodes.size()==b.nodes.size() && a.storage.item_count==b.storage.item_count,
          "reference entity/source lifecycle");
    for(std::size_t i=0;i<a.nodes.size();++i) check(a.nodes[i].active==b.nodes[i].active,"reference source liveness");
}

void quantization() {
    static_assert(battle::kMaxItems+2==max_entities);
    static_assert(static_cast<unsigned>(Phase::Budget)==15);
    same(grid_delta,0.01666666753590107,"frozen delta bits");
    // Independent bounded search, not the scheduler's quotient/correction code.
    for(double initial:{0.0,0.125,2.5}) for(std::uint64_t k:{1ULL,2ULL,7ULL,31ULL}) {
        const double boundary=initial+double(k)*grid_delta;
        for(double at:{std::nextafter(boundary,-std::numeric_limits<double>::infinity()),
                       boundary,std::nextafter(boundary,std::numeric_limits<double>::infinity())}) {
            for(auto b:{Boundary::Inclusive,Boundary::Strict}) {
                Host h; Scheduler s; h.initial.time=initial;
                auto d=deadline(2,0,at); d.boundary=b; h.nodes.push_back({d});
                const auto result=run(h,s,budget(34));
                check(result.stop==Stop::MaxTicks && h.trace.size()==1,"single quantized event");
                std::uint64_t expected=1;
                while(b==Boundary::Strict ? initial+double(expected)*grid_delta<=at :
                                           initial+double(expected)*grid_delta<at) ++expected;
                check(h.trace[0].tick==expected,"ULP boundary independent tick");
                same(h.trace[0].time,initial+double(expected)*grid_delta,"defined double grid time");
            }
        }
    }
    for(double at:{-3.0,0.0}) {
        Host h; Scheduler s; h.nodes.push_back({deadline(2,0,at)});
        run(h,s); check(h.trace[0].tick==1,"overdue starts in active tick one");
    }
    Host h; Scheduler s; auto d=deadline(2,0); d.earliest_tick=5; h.nodes.push_back({d});
    run(h,s); check(h.trace[0].tick==5,"first-pass earliest tick");
}
void ordering_and_batching() {
    Host h; Scheduler s;
    for(unsigned p=0;p<16;++p) {
        if(p==static_cast<unsigned>(Phase::Timeout) || p==static_cast<unsigned>(Phase::Budget)) continue;
        h.nodes.push_back({deadline(2,p,0,static_cast<Phase>(p),4)});
    }
    auto a=deadline(3,100,0,Phase::PlayerItems,1); a.source.kind=Kind::CharacterRage;
    auto b=a; b.source.kind=Kind::CharacterAutoRage;
    auto c=a; c.source.owner=2; c.source.slot=101;
    auto e=c; e.source.slot=102;
    h.nodes.insert(h.nodes.end(),{{b},{e},{a},{c}});
    h.nodes.push_back({deadline(2,999,3*grid_delta,Phase::OpponentTimers)});
    const auto result=run(h,s,budget(6));
    check(result.stop==Stop::MaxTicks && h.trace.size()==19,"all phases and ties dispatched");
    const std::vector<std::uint32_t> expected_slots={0,1,2,3,4,5,6,101,102,100,100,7,8,9,10,11,13,14,999};
    for(std::size_t i=0;i<expected_slots.size();++i)
        check(h.trace[i].deadline.source.slot==expected_slots[i],"independent complete phase/order/tie sequence");
    check(h.trace[9].deadline.source.owner==3 && h.trace[9].deadline.source.kind==Kind::CharacterRage &&
          h.trace[10].deadline.source.kind==Kind::CharacterAutoRage,"kind tie-break after owner");
    for(std::size_t i=1;i<h.trace.size();++i)
        check(event_less(h.trace[i-1],h.trace[i]),"phase/order/source-key total order");
    check(h.advances.size()==3,"same tick batching skips redundant advance");
    same(h.advances[0].first,0,"first interval start"); same(h.advances[0].second,grid_delta,"first interval end");
    same(h.advances[1].first,grid_delta,"second interval start");
    same(h.advances[1].second,4*grid_delta,"strict future interval end");
    same(h.advances[2].first,4*grid_delta,"budget interval start");
    same(h.advances[2].second,6*grid_delta,"budget interval end");
    check(h.entity_collections[0]==1 && h.entity_collections[1]==1 && h.global_collections==1,
          "unaffected entities/global never recollected per dispatch");

    // Earlier phase, earlier order, and smaller source key all wait one tick.
    for(unsigned variant=0;variant<4;++variant) {
        Host x; Scheduler q; auto first=deadline(2,10,0,Phase::PlayerItems,5);
        auto next=first; next.source.slot=20;
        if(variant==0) next.phase=Phase::OpponentTimers;
        if(variant==1) next.order=4;
        if(variant==2) next.source.slot=1;
        x.nodes={{first},{next,false}};
        x.action=[](Host& host,const Event& ev) { if(ev.deadline.source.slot==10) host.enable(1); };
        run(x,q); check(x.trace.size()==2,"cursor cascade dispatched");
        check(x.trace[1].tick==(variant==3?1:2),"cursor phase/order/key deferral");
    }
}

void heap_invariant(const SourceHeap& heap) {
    std::vector<unsigned> seen(heap.active_sources());
    for(std::size_t pos=0;pos<heap.size();++pos) {
        const auto id=heap.at(pos);
        check(id<heap.active_sources() && ++seen[id]==1,"dense heap unique active ID");
        check(heap.source(id).heap_pos==static_cast<std::int32_t>(pos),"heap_pos inverse mapping");
        if(pos) check(!event_less(heap.source(id).event,heap.source(heap.at((pos-1)/2)).event),"min heap parent invariant");
    }
    for(SourceId id=0;id<heap.active_sources();++id)
        check((heap.source(id).heap_pos==-1)==(seen[id]==0),"absence exactly minus one");
}
Event heap_event(SourceId id,double time) {
    Event e; e.deadline=deadline(2,id); e.time=time; e.tick=std::uint64_t(time); return e;
}
void heap_cases() {
    SourceHeap heap;
    for(SourceId i=0;i<31;++i) {
        check(heap.register_source({2,Kind::ItemTimer,i})==i,"dense registered prefix");
        heap.upsert(i,heap_event(i,100-double(i))); heap_invariant(heap);
    }
    heap.upsert(10,heap_event(10,1)); check(heap.at(0)==10,"upsert earlier sifts up"); heap_invariant(heap);
    heap.upsert(10,heap_event(10,200)); check(heap.at(0)!=10,"upsert later sifts down"); heap_invariant(heap);
    for(std::size_t position:{std::size_t(7),std::size_t(0),std::size_t(28)}) {
        const auto id=heap.at(position); heap.source(id).fired=1; heap.source(id).last_fired_tick=77;
        heap.remove(id); heap.remove(id); heap_invariant(heap);
        check(heap.source(id).fired && heap.source(id).last_fired_tick==77,"remove retains once history");
        heap.upsert(id,heap_event(id,50)); heap_invariant(heap);
    }
    // Deterministic mixed mutations checked against an independent linear min.
    std::uint32_t rng=123;
    for(unsigned i=0;i<1500;++i) {
        rng=rng*1664525u+1013904223u; const auto id=rng%31;
        if(rng&64) heap.remove(id); else heap.upsert(id,heap_event(id,double((rng>>8)%1000)));
        heap_invariant(heap);
        if(!heap.empty()) {
            SourceId minimum=no_source;
            for(SourceId n=0;n<heap.active_sources();++n)
                if(heap.source(n).heap_pos>=0 && (minimum==no_source || event_less(heap.source(n).event,heap.source(minimum).event))) minimum=n;
            check(heap.at(0)==minimum,"heap matches linear minimum");
        }
    }
    while(!heap.empty()) { heap.pop(); heap_invariant(heap); }
    check(heap.active_sources()==31,"dormant prefix remains dense");
    heap.clear_pending(); heap.reset();
    check(heap.active_sources()==0 && heap.empty(),"new battle resets actual prefix");
    check(heap.register_source({0,Kind::Startup,0})==0 && !heap.source(0).fired,"reused dense ID has no old history");
    for(SourceId id=1;id<9001;++id)
        check(heap.register_source({0,Kind::Callback,id})==id,"dense history has no former 8192-slot ceiling");
    auto last=heap_event(9000,1); last.deadline.source=heap.source(9000).event.deadline.source;
    heap.upsert(9000,last); heap_invariant(heap);
    heap.clear_pending(); heap_invariant(heap);
}

Host machine(unsigned variant=0) {
    Host h; h.storage.item_count=4;
    h.nodes={
        {deadline(2,0,0,Phase::OpponentTimers)},
        {deadline(3,1,0,Phase::PlayerItems)},
        {deadline(4,2,0,Phase::Deferred)},
        {deadline(5,3,0,Phase::Motion)},
        {deadline(2,4,0,Phase::PlayerItems),false},
        {deadline(3,5,0,Phase::Deferred),false},
        {deadline(no_entity,6,0,Phase::EndDeferred),false},
        {deadline(2,7,2*grid_delta,Phase::OpponentTimers),false},
        {deadline(4,8,4*grid_delta,Phase::PlayerItems)},
    };
    h.nodes[0].d.source.kind=Kind::RuleTimer;
    h.nodes[6].d.source.kind=Kind::Callback; h.nodes[6].d.once_per_grid_tick=false;
    h.action=[variant](Host& x,const Event& ev) {
        const auto slot=ev.deadline.source.slot;
        if(slot==0 && ev.tick==1) {
            x.nodes[1].active=false; x.dirty(3); // Cancel a pending same-tick event.
            x.nodes[2].d.at=5*grid_delta; x.dirty(4); // Reschedule later.
            x.enable(4); // New source in a later phase of the same owner/tick.
            x.enable(5); x.enable(6);
        } else if(slot==4) {
            x.enable(0); // Earlier phase + once => next frame.
            x.enable(7); // Later future source in same entity.
            // Stop source 0 again from another owner before its next fire.
            x.nodes[0].active=false;
        } else if(slot==5) {
            x.nodes[2].d.at=0; x.dirty(4); // Reschedule earlier in same phase, source-key later.
            x.enable(0); // Source disappeared from collection before reappearance.
            x.nodes[0].d.phase=Phase::ContextDeferred;
            x.nodes[0].d.order=20; // Even moved later it may not fire twice in tick 1.
        } else if(slot==2) {
            x.storage.item_count=3; // Retire entity 5 and cancel its pending motion.
            x.nodes[3].active=false;
            x.nodes[8].d.at=2*grid_delta; x.dirty(4);
        } else if(slot==6) {
            x.enable(6); // once=false plus later order permits a same-tick cascade.
            if(x.nodes[6].d.order==0) x.nodes[6].d.order=1;
            else x.nodes[6].active=false;
        } else if(slot==7) {
            x.storage.item_count=4; // Revive entity slot, preserving historical IDs.
            x.nodes[3].active=true;
            x.nodes[3].d.at=ev.time; x.nodes[3].d.boundary=Boundary::Inclusive;
            x.nodes[3].d.phase=Phase::ContextDeferred;
            x.nodes[3].d.earliest_tick=ev.tick+1;
            x.dirty(5); x.dirty(5); // New-prefix invalidation before scheduler sync.
            x.nodes[8].active=false; x.dirty(4); // Delete future source.
        }
        if(slot==0 && ev.tick>1) {
            x.nodes[4].active=false;
            x.nodes[0].active=false;
        }
        if(variant==1 && ev.tick>=4) x.terminal=true;
    };
    return h;
}
void differential_machine() {
    for(unsigned variant=0;variant<6;++variant) {
        Host a=machine(variant),b=machine(variant); Scheduler sa,sb; auto o=budget(9);
        if(variant==2) { o.max_time=2*grid_delta; a.origin=b.origin=0; a.terminal_on_timeout=b.terminal_on_timeout=true; }
        if(variant==3) o.event_gate=2;
        if(variant==4) o.dispatch_limit=4;
        if(variant==5) o.same_time_limit=3;
        const auto x=run(a,sa,o),y=run(b,sb,o,true); equivalent(a,b,x,y);
        if(variant==0) {
            check(x.stop==Stop::MaxTicks,"machine budget closure");
            const std::vector<std::uint32_t> expected={0,4,5,2,6,6,0,7,3};
            std::vector<std::uint32_t> actual;
            for(const auto& ev:a.trace) actual.push_back(ev.deadline.source.slot);
            check(actual==expected,"independent lifecycle/cascade trace");
            check(a.trace[6].tick==2,"removed/readded once source cannot refire in tick one");
            check(a.trace.back().tick==4,"new entity source earliest tick honored");
            check(a.full_collections==0 && b.full_collections==1+y.dispatches,"distinct incremental/full collection paths");
        }
        if(variant==1) check(x.stop==Stop::Natural,"machine natural closure");
        if(variant==2) check(x.stop==Stop::TimedOut,"machine timeout closure");
        if(variant==3) check(x.stop==Stop::EventGate && a.trace.size()==6,"event gate closes entire event-bearing tick");
        if(variant==4) check(x.error==Error::DispatchLimit,"machine dispatch limit");
        if(variant==5) check(x.error==Error::SameTimeLimit,"machine same tick limit");
    }

    for(bool transient:{false,true}) {
        Host a,b; Scheduler sa,sb; a.storage.item_count=1;
        a.nodes={{deadline(2,0)},{deadline(0,1,0,Phase::PlayerItems)}};
        a.action=[transient](Host& x,const Event& ev) {
            if(ev.deadline.source.slot==0 && ev.tick==1) {
                x.storage.item_count=0; // Retire the source's entire owner.
                if(transient) {
                    x.storage.item_count=2; x.dirty(3); // Nested temporary append.
                    x.storage.item_count=0;
                }
            } else if(ev.deadline.source.slot==1) {
                x.storage.item_count=1;
                x.nodes[0].d.phase=Phase::ContextDeferred; x.enable(0);
            }
        };
        b=a;
        const auto x=run(a,sa),y=run(b,sb,budget(),true); equivalent(a,b,x,y);
        check(x.stop==Stop::MaxTicks && a.trace.size()==3 && a.trace[2].tick==2,
              "retired/revived owner retains once history; transient new owner leaves no event");
    }
}

void once_and_controls() {
    for(bool once:{false,true}) {
        Host a,b; Scheduler sa,sb;
        auto d=deadline(2,0); d.once_per_grid_tick=once; a.nodes={{d}};
        a.action=[](Host& h,const Event& e) {
            if(h.trace.size()<3) { h.nodes[0].d.order=e.deadline.order+1; h.enable(0); }
        };
        b=a;
        const auto x=run(a,sa),y=run(b,sb,budget(),true); equivalent(a,b,x,y);
        check(a.trace.size()==3,"recurrence dispatch count");
        for(std::size_t i=0;i<3;++i) check(a.trace[i].tick==(once?i+1:1),"once flag and later-order same-tick recurrence");
    }
    // False firings must not poison history if the source later becomes once.
    Host h; Scheduler s; auto d=deadline(2,0); d.once_per_grid_tick=false; h.nodes={{d}};
    h.action=[](Host& x,const Event& e) {
        if(x.trace.size()==1) { x.nodes[0].d.once_per_grid_tick=true; x.nodes[0].d.order=e.deadline.order+1; x.enable(0); }
    };
    run(h,s); check(h.trace.size()==2 && h.trace[1].tick==1,"once=false dispatch writes no once history");

    Host mixed; Scheduler smixed; mixed.nodes={{deadline(2,0)}};
    mixed.action=[](Host& x,const Event& e) {
        if(x.trace.size()<3) {
            x.nodes[0].d.once_per_grid_tick=x.trace.size()!=1;
            x.nodes[0].d.order=e.deadline.order+1; x.enable(0);
        }
    };
    run(mixed,smixed);
    check(mixed.trace.size()==3 && mixed.trace[0].tick==1 && mixed.trace[1].tick==1 && mixed.trace[2].tick==2,
          "once-false update never erases an earlier once-true firing");

    Host t; Scheduler st; t.origin=0; t.nodes={{deadline(2,0,0,Phase::EndDeferred),false},
                                              {deadline(no_entity,1,0,Phase::ContextDeferred),false}};
    t.timeout_action=[](Host& x) { x.enable(0); };
    t.action=[](Host& x,const Event& e) { if(e.deadline.source.slot==0) x.enable(1); else x.terminal=true; };
    auto o=budget(6); o.max_time=2*grid_delta;
    const auto result=run(t,st,o);
    check(result.stop==Stop::TimedOut && result.dispatches==3 && t.trace.size()==2,"timeout waits for deferred closure");
    check(t.trace[0].tick==3 && t.trace[1].tick==3,"strict timeout followed by same-tick deferred phases");
    check(t.advances.size()==1,"timeout deferred batch advances once");
    same(t.advances[0].second,3*grid_delta,"strict timeout exact clock");

    // Activation can introduce the timeout after the initial global collection.
    Host u; Scheduler su; u.nodes={{deadline(2,0)}}; u.terminal_on_timeout=true;
    u.action=[](Host& x,const Event& e) { x.origin=e.time; };
    const auto activation=run(u,su,o);
    check(activation.stop==Stop::TimedOut && activation.virtual_ticks==4,"new combat origin updates internal timeout");

    Host v; Scheduler sv; v.initial={2.5,7}; v.nodes={{deadline(2,0,-1)}};
    const auto consumed=run(v,sv,budget(9));
    check(consumed.virtual_ticks==9 && v.trace[0].tick==1,"budget includes previously consumed ticks");
    same(consumed.time,2.5+2*grid_delta,"initial elapsed origin grid");
    Host empty; Scheduler se; empty.initial.consumed_ticks=9;
    check(run(empty,se,budget(9)).stop==Stop::MaxTicks && empty.advances.empty(),"already consumed budget exits without collection/advance");

    for(bool full:{false,true}) {
        Host edge; Scheduler sedge; auto first=deadline(2,0,2*grid_delta,Phase::PlayerItems);
        first.boundary=Boundary::Inclusive;
        edge.nodes={{first},{deadline(no_entity,1,0,Phase::ContextDeferred),false}};
        edge.action=[](Host& x,const Event& ev) { if(ev.deadline.source.slot==0) x.enable(1); };
        auto limits=budget(2); limits.event_gate=2; limits.dispatch_limit=2;
        const auto stopped=run(edge,sedge,limits,full);
        check(stopped.stop==Stop::MaxTicks && stopped.dispatches==2 && edge.trace.size()==2,
              "budget waits for newly discovered same-tick cascade; gate equality passes");
        check(edge.trace[0].tick==2 && edge.trace[1].tick==2 && edge.advances.size()==1,
              "horizon callbacks batch before final budget");
    }

    Host guard; Scheduler sguard; auto at_end=deadline(2,0,grid_delta);
    at_end.boundary=Boundary::Inclusive; guard.nodes={{at_end}};
    auto limited=budget(1); limited.same_time_limit=1;
    check(run(guard,sguard,limited).error==Error::SameTimeLimit && guard.trace.size()==1,
          "budget consumes same-time guard but no dispatch budget");

    // Reuse after large -> small -> large battles does not leak source history.
    Scheduler reused;
    for(unsigned count:{128u,0u,16u}) {
        Host x; x.storage.item_count=count;
        for(unsigned n=0;n<count+2;++n) x.nodes.push_back({deadline(static_cast<EntityId>(n),0)});
        check(run(x,reused).stop==Stop::MaxTicks && x.trace.size()==count+2,"scheduler reuse actual prefixes");
        for(const auto& ev:x.trace) check(ev.tick==1,"history reset between battles");
    }

    Host kinds; Scheduler skinds;
    for(unsigned k=0;k<static_cast<unsigned>(Kind::Timeout);++k) {
        auto item=deadline(2,k); item.source.kind=static_cast<Kind>(k); kinds.nodes.push_back({item});
    }
    check(run(kinds,skinds).dispatches==static_cast<unsigned>(Kind::Timeout),"every static-v1 source kind accepted");
}

void cached_controls_and_noop_refresh() {
    // Timeout is popped with no host invalidation. A later entity refresh must
    // neither resurrect it nor lose the cached budget in the full reference.
    Host a,b; Scheduler sa,sb; a.origin=0;
    a.nodes={{deadline(2,0,4*grid_delta)}}; b=a;
    auto o=budget(7); o.max_time=2*grid_delta;
    auto x=run(a,sa,o),y=run(b,sb,o,true); equivalent(a,b,x,y);
    check(a.timeouts==1 && x.stop==Stop::MaxTicks && x.timed_out,"popped timeout stays absent after later refresh");
    check(x.refreshes==2 && y.refreshes==3,"no-op timeout skips collection only in incremental mode");
    check(a.trace[0].tick==5 && x.virtual_ticks==7,"cached controls retain original timeout and budget horizons");

    // Exercise present -> absent -> present and a changed origin, with many
    // otherwise redundant controls calls between transitions.
    Host c,d; Scheduler sc,sd; c.origin=0;
    for(unsigned i=0;i<4;++i) c.nodes.push_back({deadline(2,i,double(i)*grid_delta)});
    c.action=[](Host& h,const Event& e) {
        if(e.deadline.source.slot==0) h.origin.reset();
        if(e.deadline.source.slot==1) h.origin=e.time;
        if(e.deadline.source.slot==2) h.origin=0;
    };
    d=c; o.max_time=5*grid_delta;
    x=run(c,sc,o); y=run(d,sd,o,true); equivalent(c,d,x,y);
    check(c.timeouts==1 && x.virtual_ticks==7,"origin removal/replacement keeps one timeout and budget");
    check(c.advances[c.advances.size()-2].second==6*grid_delta,"changed origin restores strict timeout tick");

    // All controls cache fields reset at each run(), including after a timeout
    // and full collection. Reuse different initial/consumed tick horizons.
    for(bool full:{false,true}) {
        Scheduler reused;
        for(unsigned i=0;i<3;++i) {
            Host h; h.initial={double(i),i}; h.origin=h.initial.time;
            auto limits=budget(6+i); limits.max_time=grid_delta;
            const auto out=run(h,reused,limits,full);
            check(out.stop==Stop::MaxTicks && out.virtual_ticks==6+i && h.timeouts==1,
                  "battle reset reinstalls budget and timeout caches");
            same(out.time,double(i)+6*grid_delta,"reused budget has current initial origin");
        }
    }
}

Deadline global_deadline(Kind kind,unsigned slot,double at=0.0,Phase phase=Phase::Motion) {
    auto d=deadline(no_entity,slot,at,phase); d.source.kind=kind; return d;
}
void global_subgroups() {
    // Each mask owns its complete stale set; unselected pending sources and
    // dormant history must survive other groups' collection generations.
    Host a,b; Scheduler sa,sb;
    a.nodes={{deadline(2,0)},
             {global_deadline(Kind::ChargeStep,1,4*grid_delta)},
             {global_deadline(Kind::ChargeStep,2,4*grid_delta)},
             {global_deadline(Kind::BuffTimer,3,4*grid_delta)},
             {global_deadline(Kind::Fatigue,4,2*grid_delta)},
             {global_deadline(Kind::Callback,5,5*grid_delta)},
             {deadline(2,6,grid_delta)}};
    a.action=[](Host& h,const Event& e) {
        if(e.deadline.source.slot==0) {
            h.nodes[1].active=h.nodes[2].active=h.nodes[3].active=false;
            h.scheduler->mark_global_dirty(GlobalGroup::ChargeStep);
            h.scheduler->mark_global_dirty(GlobalGroup::BuffTimer);
            h.scheduler->mark_global_dirty(0); // Empty mask must not widen.
        } else if(e.deadline.source.slot==6) {
            h.nodes[1].active=true; // Reuse dormant dense ID/once history.
            h.nodes[1].d.at=e.time;
            h.nodes[1].d.boundary=Boundary::Inclusive;
            h.scheduler->mark_global_dirty(GlobalGroup::ChargeStep);
        }
    };
    b=a; auto x=run(a,sa),y=run(b,sb,budget(),true); equivalent(a,b,x,y);
    check(a.global_masks.size()>=3 && a.global_masks[0]==GlobalGroup::All &&
          a.global_masks[1]==(GlobalGroup::ChargeStep|GlobalGroup::BuffTimer) &&
          a.global_masks[2]==GlobalGroup::ChargeStep,"dirty masks union and clear between refreshes");
    std::vector<unsigned> slots;
    for(const auto& e:a.trace) slots.push_back(e.deadline.source.slot);
    check(slots==std::vector<unsigned>({0,6,1,4,5}),"subgroups cancel stale IDs and preserve unrelated pending events");
    check(a.global_visits[1]==a.global_visits[3]+1 && a.global_visits[3]==a.global_visits[4]+1,
          "only selected global groups are recollected before arbitrary-rule events");

    // Startup's inert calls are isolated; activation must explicitly widen.
    for(bool activate:{false,true}) {
        Host h,k; Scheduler sh,sk;
        h.nodes={{global_deadline(Kind::Startup,0,0,Phase::Startup)},
                 {global_deadline(Kind::Fatigue,1,2*grid_delta)},
                 {global_deadline(Kind::Callback,2,0,Phase::Deferred),false}};
        h.action=[activate](Host& host,const Event& e) {
            if(activate && e.deadline.source.kind==Kind::Startup) {
                host.nodes[2].active=true; host.scheduler->mark_all_dirty();
            }
        };
        k=h; const auto p=run(h,sh),q=run(k,sk,budget(),true); equivalent(h,k,p,q);
        check(h.global_masks[1]==(activate?GlobalGroup::All:GlobalGroup::Startup),
              "startup isolation and activation-wide invalidation");
    }

    Host boundary,reference_boundary; Scheduler s_boundary,s_reference_boundary;
    boundary.nodes={{global_deadline(Kind::ResourceBoundary,0,0,Phase::OpponentCharacter)},
                    {global_deadline(Kind::ResourceBoundary,1,2*grid_delta,Phase::PlayerCharacter)},
                    {global_deadline(Kind::Fatigue,2,4*grid_delta,Phase::Fatigue)},
                    {global_deadline(Kind::Callback,3,5*grid_delta,Phase::Deferred)}};
    boundary.action=[](Host& h,const Event& e) {
        if(e.deadline.source.slot==0) h.nodes[1].active=false;
    };
    reference_boundary=boundary;
    const auto bx=run(boundary,s_boundary),by=run(reference_boundary,s_reference_boundary,budget(),true);
    equivalent(boundary,reference_boundary,bx,by);
    check(boundary.global_masks[1]==GlobalGroup::ResourceBoundary && boundary.trace.size()==3,
          "resource boundary collects its group, cancels stale sibling, preserves fatigue/callback");

    // Every arbitrary-rule global event can create another group even without
    // an explicit host mark. Deferred group membership is shared by both kinds.
    for(auto kind:{Kind::RuleTimer,Kind::ChargeStep,Kind::Fatigue,Kind::Callback,
                   Kind::EndDeferred,Kind::ContextDeferred,Kind::BuffTimer,Kind::CharacterRage}) {
        Host h,k; Scheduler sh,sk;
        h.nodes={{global_deadline(kind,0)},
                 {global_deadline(Kind::ChargeStep,1,0,Phase::ContextDeferred),false},
                 {global_deadline(Kind::Callback,2,0,Phase::Deferred),false},
                 {global_deadline(Kind::EndDeferred,3,4*grid_delta,Phase::EndDeferred)}};
        h.action=[](Host& host,const Event& e) {
            if(e.deadline.source.slot==0) {
                host.nodes[1].active=host.nodes[2].active=true;
                host.nodes[3].active=false;
            }
        };
        k=h; const auto p=run(h,sh),q=run(k,sk,budget(),true); equivalent(h,k,p,q);
        check(h.global_masks[1]==GlobalGroup::All && h.trace.size()==3,
              "arbitrary nested global rules collect all and delete cross-group stale events");
    }

    // One-argument legacy global collectors may ignore the mask. Collector
    // filtering still prevents unrelated upserts and stale cleanup.
    struct Legacy : Host {
        void des_collect_global(Scheduler::Collector& c) {
            for(const auto& n:nodes) if(n.active && n.d.source.owner==no_entity) c.add(n.d);
        }
    } legacy;
    legacy.nodes={{global_deadline(Kind::Startup,0,0,Phase::Startup)},
                  {global_deadline(Kind::Fatigue,1,3*grid_delta)}};
    Host reference=legacy; Scheduler sl,sr; legacy.scheduler=&sl;
    const auto p=sl.run(legacy,budget()),q=run(reference,sr,budget(),true); equivalent(legacy,reference,p,q);
    check(legacy.trace.size()==2,"legacy collector preserves unrelated global sources");
}

void rejected_contracts() {
    auto rejected=[](Host h,Error expected,Options o=budget()) {
        Scheduler s; const auto result=run(h,s,o);
        check(result.stop==Stop::Failed && result.error==expected && h.failure==expected,"explicit scheduler rejection");
    };
    Host h; h.nodes={{deadline(2,0)},{deadline(2,0)}}; rejected(h,Error::DuplicateSource);
    h.nodes={{deadline(2,0)}}; h.nodes[0].d.at=std::numeric_limits<double>::infinity(); rejected(h,Error::NonFinite);
    h.nodes[0].d.at=0; h.nodes[0].d.source.kind=Kind::TickBudget; rejected(h,Error::InvalidSource);
    h.nodes[0].d.source.kind=Kind::ItemTimer; h.nodes[0].d.phase=Phase::Timeout; rejected(h,Error::InvalidSource);
    h.nodes[0].d.phase=Phase::PlayerItems; h.nodes[0].d.earliest_tick=std::uint64_t(1)<<52; rejected(h,Error::ClockOverflow);
    h.nodes.clear(); h.initial.time=-1; rejected(h,Error::NonFinite);
    h.initial.time=1e20; rejected(h,Error::ClockOverflow);
    h.initial={}; h.storage.item_count=static_cast<std::uint32_t>(max_entities); rejected(h,Error::InvalidEntity);
    h.storage.item_count=0; auto o=budget(0); rejected(h,Error::InvalidOptions,o);
    o=budget(); o.same_time_limit=0; rejected(h,Error::InvalidOptions,o);
    o=budget(); o.dispatch_limit=0; rejected(h,Error::InvalidOptions,o);
    h.healthy=false; rejected(h,Error::HostFailure);
    struct Missing : Host {
        void des_collect_entity(EntityId,Scheduler::Collector&) {}
    } missing;
    Scheduler sn; missing.scheduler=&sn;
    check(sn.run(missing,budget()).error==Error::MissingCoverage,"dormant entities must be covered");
    struct Invalid : Host {
        void des_collect_entity(EntityId id,Scheduler::Collector& c) {
            c.cover(id); if(id==0) c.add(deadline(no_entity,0));
        }
    } invalid;
    Scheduler si; check(si.run(invalid,budget()).error==Error::InvalidEntity,"scoped source ownership checked");
    // Reference-only Hosts need no incremental methods.
    struct ReferenceOnly {
        Host h;
        auto& state() { return h.state(); }
        bool good() { return h.good(); }
        Initial des_begin(Mode m) { return h.des_begin(m); }
        auto des_combat_origin() { return h.des_combat_origin(); }
        bool des_terminal_ready() { return h.des_terminal_ready(); }
        auto des_event_count() { return h.des_event_count(); }
        void des_fail(Error e) { h.des_fail(e); }
        void des_advance(Mode m,double a,double b) { h.des_advance(m,a,b); }
        void des_timeout() { h.des_timeout(); }
        void des_dispatch(const Event& e) { h.des_dispatch(e); }
        void des_collect(Scheduler::Collector& c) { h.des_collect(c); }
    } reference;
    Scheduler sr; check(sr.run(reference,budget(),true).stop==Stop::MaxTicks,"full-only host supported");
    struct IncrementalOnly : Host { void des_collect(Scheduler::Collector&)=delete; } incremental;
    Scheduler sinc;
    check(sinc.run(incremental,budget()).stop==Stop::MaxTicks,"incremental-only host needs no full collector");
}
} // namespace
int main() {
    try {
        quantization(); ordering_and_batching(); heap_cases(); differential_machine();
        once_and_controls(); cached_controls_and_noop_refresh(); global_subgroups(); rejected_contracts();
        std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"static_v1 FrameGrid60Hz dense incremental DES\","
                    "\"actual_dll_differential\":false,\"complete_battle\":false,\"wave_accepted\":false}\n",checks);
        return 0;
    } catch(const Failure& f) {
        std::fprintf(stderr,"des_runtime check %u failed: %s\n",checks,f.reason);
        std::printf("{\"passed\":false,\"checks\":%u,\"failure\":\"%s\"}\n",checks,f.reason); return 1;
    } catch(...) {
        std::printf("{\"passed\":false,\"checks\":%u,\"failure\":\"unexpected exception\"}\n",checks); return 2;
    }
}
