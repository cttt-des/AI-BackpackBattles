#pragma once
// FrameGrid B1 scheduling only. Shared rule bodies and passive integration
// belong to Host; this is not the strict-A repeated-FP-addition model.
#include "types.hpp"
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <optional>
#include <vector>

namespace static_v1::des {
inline constexpr double grid_delta=0.01666666753590107;
inline constexpr std::size_t max_entities=std::size_t(no_entity);
enum class Mode : std::uint8_t { FrameGrid60Hz };
enum class Boundary : std::uint8_t { Inclusive, Strict };
enum class Kind : std::uint8_t {
    Startup, CharacterSecondTick, CharacterTimer, CharacterRage, CharacterAutoRage,
    BuffTimer, ItemTimer, RuleTimer, Fatigue, ItemCooldown, ResourceBoundary,
    Callback, ChargeStep, EndDeferred, ContextDeferred, Timeout, TickBudget,
};
namespace GlobalGroup {
inline constexpr std::uint16_t Startup=1u<<0, RuleTimer=1u<<1, ChargeStep=1u<<2,
    Rage=1u<<3, BuffTimer=1u<<4, ResourceBoundary=1u<<5, Fatigue=1u<<6,
    Callback=1u<<7, Deferred=1u<<8, All=0xFFFF;
}
// Membership is separate from invalidation: a callback's own group does not
// describe the global state that arbitrary nested item rules may change.
inline constexpr std::uint16_t global_group(Kind kind) noexcept {
    switch(kind) {
        case Kind::Startup: return GlobalGroup::Startup;
        case Kind::RuleTimer: return GlobalGroup::RuleTimer;
        case Kind::ChargeStep: return GlobalGroup::ChargeStep;
        case Kind::CharacterRage: case Kind::CharacterAutoRage: return GlobalGroup::Rage;
        case Kind::BuffTimer: return GlobalGroup::BuffTimer;
        case Kind::ResourceBoundary: return GlobalGroup::ResourceBoundary;
        case Kind::Fatigue: return GlobalGroup::Fatigue;
        case Kind::Callback: return GlobalGroup::Callback;
        case Kind::EndDeferred: case Kind::ContextDeferred: return GlobalGroup::Deferred;
        default: return GlobalGroup::All; // Unknown sources stay conservative.
    }
}
inline constexpr std::uint16_t global_dispatch_mask(Kind kind) noexcept {
    // Startup activation explicitly marks all dirty in the host. Other startup
    // calls are inert. ResourceBoundary only materializes stamina/stun state.
    if(kind==Kind::Startup || kind==Kind::ResourceBoundary) return global_group(kind);
    return GlobalGroup::All; // Rules, fatigue, charge and deferred calls can nest.
}
enum class Phase : std::uint8_t {
    Startup, OpponentTimers, Fatigue, PlayerTimers, OpponentCharacter,
    OpponentItems, PlayerCharacter, PlayerItems, Deferred, Idle,
    Timed, Motion, Timeout, EndDeferred, ContextDeferred, Budget,
};
enum class Error : std::uint8_t {
    None, InvalidOptions, NonFinite, InvalidEntity, MissingCoverage,
    InvalidSource, DuplicateSource, SourceCapacity, HistoryCapacity,
    ClockOverflow, ClockDidNotAdvance, DispatchLimit, SameTimeLimit,
    HostFailure, InvalidTerminal,
};
enum class Stop : std::uint8_t { NotRun, Natural, TimedOut, MaxTicks, EventGate, Failed };
struct Options {
    std::uint64_t max_ticks=20000, event_gate=25000;
    double max_time=180.0;
    std::uint64_t dispatch_limit=1000000, same_time_limit=16384;
};
struct Initial { double time=0.0; std::uint64_t consumed_ticks=0; };
struct Source {
    EntityId owner=0;
    Kind kind=Kind::CharacterSecondTick;
    std::uint32_t slot=0;
    constexpr std::uint64_t key() const noexcept {
        return (std::uint64_t(owner)<<48)|(std::uint64_t(kind)<<32)|slot;
    }
};
struct Deadline {
    Source source{};
    double at=0.0; // Absolute elapsed deadline, not a countdown.
    Phase phase=Phase::OpponentTimers;
    std::uint32_t order=0;
    Boundary boundary=Boundary::Strict;
    bool once_per_grid_tick=true;
    std::uint64_t earliest_tick=0;
};
struct Event {
    Deadline deadline{};
    double time=0.0;
    std::uint64_t tick=0, microstep=0; // B1 microstep is always zero.
};
struct Outcome {
    Stop stop=Stop::NotRun;
    Error error=Error::None;
    double time=0.0;
    std::uint64_t virtual_ticks=0, dispatches=0, refreshes=0;
    bool natural=false, timed_out=false;
};
inline bool cursor_less(const Event& a,const Event& b) noexcept {
    if(a.deadline.phase!=b.deadline.phase) return a.deadline.phase<b.deadline.phase;
    if(a.deadline.order!=b.deadline.order) return a.deadline.order<b.deadline.order;
    return a.deadline.source.key()<b.deadline.source.key();
}
inline bool event_less(const Event& a,const Event& b) noexcept {
    if(a.time!=b.time) return a.time<b.time;
    const bool ab=a.deadline.source.kind==Kind::TickBudget;
    const bool bb=b.deadline.source.kind==Kind::TickBudget;
    if(ab!=bb) return !ab;
    return cursor_less(a,b);
}

using SourceId=std::uint32_t;
inline constexpr SourceId no_source=std::numeric_limits<SourceId>::max();
// IDs are the dense registered prefix, including dormant sources. Removing a
// pending event never forgets identity or once-per-tick history. No hash table,
// tombstone search or maximum-capacity initialization is needed.
class SourceHeap {
public:
    struct Entry {
        Event event{};
        std::int32_t heap_pos=-1;
        std::uint64_t last_fired_tick=0;
        std::uint8_t fired=0;
        std::uint64_t collected=0;
    };
private:
    std::vector<Entry> sources_;
    std::vector<SourceId> heap_;
    bool less(std::size_t a,std::size_t b) const noexcept {
        return event_less(sources_[heap_[a]].event,sources_[heap_[b]].event);
    }
    void swap_nodes(std::size_t a,std::size_t b) noexcept {
        std::swap(heap_[a],heap_[b]);
        sources_[heap_[a]].heap_pos=static_cast<std::int32_t>(a);
        sources_[heap_[b]].heap_pos=static_cast<std::int32_t>(b);
    }
    void sift_up(std::size_t pos) noexcept {
        while(pos>0) {
            const auto parent=(pos-1)/2;
            if(!less(pos,parent)) break;
            swap_nodes(pos,parent); pos=parent;
        }
    }
    void sift_down(std::size_t pos) noexcept {
        for(;;) {
            auto child=pos*2+1;
            if(child>=heap_.size()) break;
            if(child+1<heap_.size() && less(child+1,child)) ++child;
            if(!less(child,pos)) break;
            swap_nodes(child,pos); pos=child;
        }
    }
public:
    void reset() { heap_.clear(); sources_.clear(); }
    void clear_pending() noexcept {
        for(auto id:heap_) sources_[id].heap_pos=-1;
        heap_.clear();
    }
    SourceId register_source(Source source) {
        if(sources_.size()>=std::size_t(std::numeric_limits<std::int32_t>::max())) return no_source;
        const auto id=static_cast<SourceId>(sources_.size());
        sources_.emplace_back(); sources_.back().event.deadline.source=source;
        return id;
    }
    std::size_t active_sources() const noexcept { return sources_.size(); }
    std::size_t size() const noexcept { return heap_.size(); }
    bool empty() const noexcept { return heap_.empty(); }
    Entry& source(SourceId id) noexcept { return sources_[id]; }
    const Entry& source(SourceId id) const noexcept { return sources_[id]; }
    SourceId at(std::size_t pos) const noexcept { return heap_[pos]; }
    const Event& top() const noexcept { return sources_[heap_[0]].event; }
    void upsert(SourceId id,const Event& event) {
        auto& entry=sources_[id]; entry.event=event;
        if(entry.heap_pos<0) {
            entry.heap_pos=static_cast<std::int32_t>(heap_.size());
            heap_.push_back(id); sift_up(heap_.size()-1);
        } else {
            auto pos=static_cast<std::size_t>(entry.heap_pos);
            if(pos>0 && less(pos,(pos-1)/2)) sift_up(pos);
            else sift_down(pos);
        }
    }
    void remove(SourceId id) noexcept {
        auto& entry=sources_[id];
        if(entry.heap_pos<0) return;
        const auto pos=static_cast<std::size_t>(entry.heap_pos);
        const auto last=heap_.back(); heap_.pop_back(); entry.heap_pos=-1;
        if(pos==heap_.size()) return;
        heap_[pos]=last; sources_[last].heap_pos=static_cast<std::int32_t>(pos);
        if(pos>0 && less(pos,(pos-1)/2)) sift_up(pos);
        else sift_down(pos);
    }
    SourceId pop() noexcept {
        const auto id=heap_[0];
        auto& popped=sources_[id]; popped.heap_pos=-1;
        const auto last=heap_.back(); heap_.pop_back();
        if(!heap_.empty()) { heap_[0]=last; sources_[last].heap_pos=0; sift_down(0); }
        return id;
    }
};
struct EmptyScheduler {};

// Host contract (collection is pure; all nested mutations must invalidate):
// Initial des_begin(Mode); state().item_count includes gems; bool good();
// optional<double> des_combat_origin(); bool des_terminal_ready();
// uint64_t des_event_count(); void des_fail(Error); void des_timeout();
// void des_advance(Mode,double from,double to); void des_dispatch(const Event&);
// void des_collect_entity(EntityId,Collector&); void des_collect_global(Collector&);
// void des_collect(Collector&); // required only for full_refresh reference runs
// Global collectors may query Collector::global_mask() to skip unrelated
// groups; legacy all-group collectors remain supported by add() filtering.
//
// Every entity collection covers its entity, even if dormant. add() emits the
// COMPLETE current deadline set for that owner; omissions delete stale nodes.
// Global sources use owner=no_entity. Fixed sources retain (owner,kind,slot)
// across stop/restart; distinct queued occurrences need distinct slots/once=false.
// The fired owner is automatically dirty. Host calls mark_entity_dirty on ALL
// other affected owners and mark_global_dirty on global queue/rate changes,
// including nested callbacks. mark_all_dirty handles genuinely global effects.
// mark_global_dirty(mask) invalidates complete groups (global_group(kind));
// rule-bearing global dispatches conservatively invalidate All. Startup hosts
// must mark_all_dirty on activation, which changes every group's eligibility.
// Item IDs are 2..item_count+1; 0/1 are characters. Growth/shrink is reconciled
// automatically; recycled IDs retain source history until the next run().
//
// Passive advancement materializes only an event-free interval, with no RNG,
// callbacks or changes to absolute deadlines/eligibility. Piecewise rate/cap
// discontinuities must be explicit ResourceBoundary events. Snapshot membership
// uses earliest_tick/phase/order. Host sets phase-observable clocks on dispatch.
// No external mutation during run(). B1 omits visual RNG by Host policy.
class Scheduler {
    struct EntitySources { std::vector<SourceId> ids; SourceId cooldown_id=no_source; std::uint8_t dirty=0, covered=0; };
    SourceHeap heap_;
    std::vector<EntitySources> entities_;
    std::vector<SourceId> globals_;
    std::vector<EntityId> dirty_entities_;
    std::vector<EntityId> pending_entities_;
    std::size_t entity_count_=0, max_entities_used_=0;
    SourceId timeout_id_=no_source, budget_id_=no_source;
    std::uint64_t generation_=0, remaining_ticks_=0, same_time_count_=0;
    Initial initial_{};
    Options options_{};
    Outcome out_{};
    Event cursor_{};
    bool cursor_valid_=false, timeout_dispatched_=false;
    std::uint16_t global_dirty_mask_=0;
    bool budget_set_=false, timeout_cache_valid_=false, last_timeout_dispatched_=false;
    std::optional<double> last_origin_;

    void reject(Error error) noexcept { if(out_.error==Error::None) out_.error=error; }
    double grid_time(std::uint64_t tick) const noexcept {
        return initial_.time+static_cast<double>(tick)*grid_delta;
    }
    bool is_due(double sample,const Deadline& d) const noexcept {
        return d.boundary==Boundary::Strict?sample>d.at:sample>=d.at;
    }
    std::uint64_t quantize(const Deadline& d) {
        if(cursor_valid_ && cursor_.tick>0 && d.at==out_.time && d.boundary==Boundary::Inclusive) {
            if(grid_time(cursor_.tick)>=d.at && !is_due(grid_time(cursor_.tick-1),d)) return cursor_.tick;
        }
        static constexpr double kInvGridDelta=1.0/grid_delta;
        const double ratio=(d.at-initial_.time)*kInvGridDelta;
        if(!std::isfinite(ratio)) { reject(Error::ClockOverflow); return 0; }
        if(ratio<=0.0) return 1;
        if(ratio>=static_cast<double>(std::uint64_t(1)<<52)) {
            reject(Error::ClockOverflow); return 0;
        }
        auto k=static_cast<std::uint64_t>(std::floor(ratio));
        while(k>0 && is_due(grid_time(k-1),d)) --k;
        while(!is_due(grid_time(k),d)) ++k;
        return std::max<std::uint64_t>(k,1);
    }
    SourceId identify(const Source& source,std::vector<SourceId>& ids) {
        // Lookup is owner-local (small timer/buff/queue list), never a battle scan.
        for(auto id:ids) if(heap_.source(id).event.deadline.source.key()==source.key()) return id;
        const auto id=heap_.register_source(source);
        if(id==no_source) reject(Error::SourceCapacity);
        else ids.push_back(id);
        return id;
    }
    void schedule_event(SourceId id, const Deadline& d, SourceHeap::Entry& entry) {
        Event event{}; event.deadline=d;
        auto tick=std::max(quantize(d),d.earliest_tick);
        if(out_.error!=Error::None) return;
        if(d.once_per_grid_tick && entry.fired && tick<=entry.last_fired_tick) tick=entry.last_fired_tick+1;
        tick=std::max(tick,cursor_.tick);
        if(cursor_valid_ && tick==cursor_.tick && !cursor_less(cursor_,event)) ++tick;
        event.tick=tick; event.time=grid_time(tick);
        if(!std::isfinite(event.time)) { reject(Error::ClockOverflow); return; }
        heap_.upsert(id,event);
    }
    void add(const Deadline& d,EntityId scope,bool full,std::uint16_t global_mask) {
        if(out_.error!=Error::None) return;
        const auto owner=d.source.owner;
        if(owner!=no_entity && owner>=entity_count_) { reject(Error::InvalidEntity); return; }
        if(!full && owner!=scope) { reject(Error::InvalidEntity); return; }
        if(d.source.kind>=Kind::Timeout || d.phase>=Phase::Budget || d.phase==Phase::Timeout ||
           static_cast<unsigned>(d.boundary)>static_cast<unsigned>(Boundary::Strict)) {
            reject(Error::InvalidSource); return;
        }
        if(!std::isfinite(d.at)) { reject(Error::NonFinite); return; }
        if(d.earliest_tick>=(std::uint64_t(1)<<52)) { reject(Error::ClockOverflow); return; }
        // Also supports legacy collectors that emit all global groups: leave
        // unrelated heap entries and their collected generation untouched.
        if(owner==no_entity && !(global_group(d.source.kind)&global_mask)) return;
        auto& ids=owner==no_entity?globals_:entities_[owner].ids;
        SourceId id=no_source;
        if(d.source.kind==Kind::ItemCooldown && owner!=no_entity) {
            auto& slot=entities_[owner].cooldown_id;
            if(slot!=no_source) id=slot;
            else {
                id=identify(d.source,ids);
                if(id!=no_source) slot=id;
            }
        } else {
            id=identify(d.source,ids);
        }
        if(id==no_source) return;
        auto& entry=heap_.source(id);
        if(entry.collected==generation_) { reject(Error::DuplicateSource); return; }
        entry.collected=generation_;
        schedule_event(id, d, entry);
    }
    void remove_stale(const std::vector<SourceId>& ids) {
        for(auto id:ids) if(heap_.source(id).collected!=generation_) heap_.remove(id);
    }
    void remove_stale_globals(std::uint16_t mask) {
        for(auto id:globals_) {
            const auto& entry=heap_.source(id);
            if((global_group(entry.event.deadline.source.kind)&mask) && entry.collected!=generation_)
                heap_.remove(id);
        }
    }
    template<class Host> void sync_entities(Host& host) {
        const auto count=std::size_t(host.state().item_count)+2;
        if(count>max_entities) { reject(Error::InvalidEntity); return; }
        if(count<entity_count_) {
            for(auto n=count;n<entity_count_;++n)
                for(auto id:entities_[n].ids) heap_.remove(id);
        }
        if(count>entities_.size()) entities_.resize(count);
        if(count>max_entities_used_) max_entities_used_=count;
        const auto old=entity_count_; entity_count_=count;
        for(auto n=old;n<count;++n) mark_entity_dirty(static_cast<EntityId>(n));
        for(auto entity:pending_entities_) {
            // A nested chain may create AND retire an entity before it is ever
            // observed by collection. Such dirty marks have no pending work.
            if(entity<count) mark_entity_dirty(entity);
        }
        pending_entities_.clear();
    }
    void controls(std::optional<double> origin) {
        if(!budget_set_) {
            Event e{}; e.deadline.source={no_entity,Kind::TickBudget,0};
            e.deadline.phase=Phase::Budget; e.deadline.at=grid_time(remaining_ticks_);
            e.time=e.deadline.at; e.tick=remaining_ticks_; heap_.upsert(budget_id_,e);
            budget_set_=true;
        }
        if(timeout_cache_valid_ && last_timeout_dispatched_==timeout_dispatched_ && last_origin_==origin) return;
        if(!timeout_dispatched_ && origin) {
            if(!std::isfinite(*origin) || *origin>out_.time) { reject(Error::NonFinite); return; }
            Deadline d{}; d.at=*origin+options_.max_time;
            if(!std::isfinite(d.at)) { reject(Error::ClockOverflow); return; }
            Event e{}; e.deadline=d;
            e.deadline.source={no_entity,Kind::Timeout,0}; e.deadline.phase=Phase::Timeout;
            auto tick=std::max(quantize(d),cursor_.tick);
            if(cursor_valid_ && tick==cursor_.tick && !cursor_less(cursor_,e)) ++tick;
            e.tick=tick; e.time=grid_time(tick);
            heap_.upsert(timeout_id_,e);
        } else heap_.remove(timeout_id_);
        last_origin_=origin; last_timeout_dispatched_=timeout_dispatched_; timeout_cache_valid_=true;
    }
public:
    class Collector {
        Scheduler& scheduler_;
        EntityId scope_;
        bool full_;
        std::uint16_t global_mask_;
        friend class Scheduler;
        Collector(Scheduler& s,EntityId scope,bool full,std::uint16_t mask=GlobalGroup::All)
            :scheduler_(s),scope_(scope),full_(full),global_mask_(mask){}
    public:
        Mode mode() const noexcept { return Mode::FrameGrid60Hz; }
        double now() const noexcept { return scheduler_.out_.time; }
        std::uint64_t tick() const noexcept { return scheduler_.cursor_.tick; }
        std::uint16_t global_mask() const noexcept { return global_mask_; }
        void cover(EntityId entity) {
            if(entity>=scheduler_.entity_count_ || (!full_ && entity!=scope_)) scheduler_.reject(Error::InvalidEntity);
            else scheduler_.entities_[entity].covered=1;
        }
        void add(const Deadline& d) { scheduler_.add(d,scope_,full_,global_mask_); }
    };
    Scheduler()=default;
    Scheduler(const Scheduler&)=delete;
    Scheduler& operator=(const Scheduler&)=delete;
    void mark_entity_dirty(EntityId entity) {
        if(entity==no_entity) { reject(Error::InvalidEntity); return; }
        // A callback may append an item and invalidate it before refresh has
        // observed the final constructed prefix. Reconcile at the next sync.
        if(entity>=entity_count_) { pending_entities_.push_back(entity); return; }
        auto& entry=entities_[entity];
        if(!entry.dirty) { entry.dirty=1; dirty_entities_.push_back(entity); }
    }
    void mark_global_dirty() noexcept { mark_global_dirty(GlobalGroup::All); }
    void mark_global_dirty(std::uint16_t mask) noexcept { global_dirty_mask_|=mask; }
    void mark_all_dirty() {
        for(std::size_t n=0;n<entity_count_;++n) mark_entity_dirty(static_cast<EntityId>(n));
        mark_global_dirty();
    }
private:
    template<class Host> void refresh(Host& host,bool full) {
        if(full || !pending_entities_.empty() || std::size_t(host.state().item_count)+2!=entity_count_) {
            sync_entities(host);
            if(out_.error!=Error::None) return;
        }
        if(++generation_==0) { reject(Error::ClockOverflow); return; }
        ++out_.refreshes;
        if(full) {
            // Reconcile all business sources after collection instead of
            // clearing the heap: cached control nodes must remain pending.
            for(std::size_t n=0;n<entity_count_;++n) entities_[n].covered=0;
            Collector c(*this,no_entity,true);
            if constexpr(requires { host.des_collect(c); }) host.des_collect(c);
            else reject(Error::MissingCoverage);
            for(std::size_t n=0;n<entity_count_;++n)
                if(!entities_[n].covered) reject(Error::MissingCoverage);
            for(std::size_t n=0;n<entity_count_;++n) remove_stale(entities_[n].ids);
            remove_stale_globals(GlobalGroup::All);
            for(auto entity:dirty_entities_) entities_[entity].dirty=0;
        } else {
            if constexpr(requires(EntityId id,Collector& c) {
                host.des_collect_entity(id,c); host.des_collect_global(c);
            }) {
                for(auto entity:dirty_entities_) {
                    if(entity>=entity_count_) continue;
                    auto& entry=entities_[entity]; entry.dirty=0; entry.covered=0;
                    Collector c(*this,entity,false); host.des_collect_entity(entity,c);
                    if(!entry.covered) reject(Error::MissingCoverage);
                    remove_stale(entry.ids);
                }
                if(global_dirty_mask_) {
                    Collector c(*this,no_entity,false,global_dirty_mask_); host.des_collect_global(c);
                    remove_stale_globals(global_dirty_mask_);
                }
            } else reject(Error::MissingCoverage);
        }
        dirty_entities_.clear(); global_dirty_mask_=0;
        if(!host.good()) reject(Error::HostFailure);
        if(out_.error==Error::None) controls(host.des_combat_origin());
    }
    template<class Host> Outcome finish(Host& host,Stop stop) {
        out_.stop=stop; out_.natural=stop==Stop::Natural; out_.timed_out=timeout_dispatched_;
        if(stop==Stop::Failed) host.des_fail(out_.error);
        return out_;
    }
public:
    template<class Host> Outcome run(Host& host,Mode mode,const Options& options={},bool full_refresh_mode=false) {
        // Only previously constructed/registered prefixes are reset, never capacity.
        heap_.reset();
        for(std::size_t n=0;n<max_entities_used_;++n) {
            entities_[n].ids.clear(); entities_[n].cooldown_id=no_source; entities_[n].dirty=0; entities_[n].covered=0;
        }
        max_entities_used_=0;
        globals_.clear(); dirty_entities_.clear(); pending_entities_.clear();
        out_={}; cursor_={}; cursor_valid_=timeout_dispatched_=false; global_dirty_mask_=0;
        budget_set_=timeout_cache_valid_=last_timeout_dispatched_=false; last_origin_.reset();
        entity_count_=0; generation_=same_time_count_=0; options_=options;
        if(mode!=Mode::FrameGrid60Hz || !std::isfinite(options.max_time) || options.max_time<=0.0 ||
           options.max_ticks==0 || options.max_ticks>=(std::uint64_t(1)<<52) ||
           options.dispatch_limit==0 || options.same_time_limit==0) {
            reject(Error::InvalidOptions); return finish(host,Stop::Failed);
        }
        initial_=host.des_begin(mode);
        if(!host.good()) { reject(Error::HostFailure); return finish(host,Stop::Failed); }
        if(!std::isfinite(initial_.time) || initial_.time<0.0) {
            reject(Error::NonFinite); return finish(host,Stop::Failed);
        }
        out_.time=initial_.time; out_.virtual_ticks=initial_.consumed_ticks;
        sync_entities(host);
        if(out_.error!=Error::None) return finish(host,Stop::Failed);
        if(host.des_terminal_ready()) return finish(host,Stop::Natural);
        if(initial_.consumed_ticks>=options.max_ticks) return finish(host,Stop::MaxTicks);
        remaining_ticks_=options.max_ticks-initial_.consumed_ticks;
        if(!std::isfinite(grid_time(remaining_ticks_)) || grid_time(1)<=initial_.time) {
            reject(Error::ClockOverflow); return finish(host,Stop::Failed);
        }
        timeout_id_=heap_.register_source({no_entity,Kind::Timeout,0});
        budget_id_=heap_.register_source({no_entity,Kind::TickBudget,0});
        mark_global_dirty(); refresh(host,full_refresh_mode);
        while(out_.error==Error::None) {
            if(host.des_terminal_ready()) {
                if(host.des_event_count()>options.event_gate) return finish(host,Stop::EventGate);
                return finish(host,timeout_dispatched_?Stop::TimedOut:Stop::Natural);
            }
            if(heap_.empty()) { reject(Error::InvalidTerminal); break; }
            const auto id=heap_.pop(); const Event event=heap_.source(id).event;
            if(event.time<out_.time || (cursor_valid_ && event.tick>cursor_.tick && event.time==out_.time)) {
                reject(Error::ClockDidNotAdvance); break;
            }
            if(cursor_valid_ && event.time>out_.time && host.des_event_count()>options.event_gate)
                return finish(host,Stop::EventGate);
            if(event.time>out_.time) {
                host.des_advance(mode,out_.time,event.time);
                if(!host.good()) { reject(Error::HostFailure); break; }
                out_.time=event.time; same_time_count_=0; cursor_valid_=false;
            }
            if(++same_time_count_>options.same_time_limit) { reject(Error::SameTimeLimit); break; }
            cursor_=event; cursor_valid_=true;
            out_.virtual_ticks=initial_.consumed_ticks+event.tick;
            if(event.deadline.source.kind==Kind::TickBudget) {
                if(host.des_event_count()>options.event_gate) return finish(host,Stop::EventGate);
                return finish(host,Stop::MaxTicks);
            }
            if(out_.dispatches>=options.dispatch_limit) { reject(Error::DispatchLimit); break; }
            ++out_.dispatches;
            if(event.deadline.source.kind==Kind::Timeout) {
                timeout_dispatched_=true; host.des_timeout();
            } else {
                if(event.deadline.once_per_grid_tick) {
                    auto& entry=heap_.source(id); entry.fired=1; entry.last_fired_tick=event.tick;
                }
                host.des_dispatch(event);
                if constexpr(requires { host.des_host_manages_global_dirty; }) {
                    if(event.deadline.source.owner!=no_entity &&
                       event.deadline.source.owner<std::size_t(host.state().item_count)+2)
                        mark_entity_dirty(event.deadline.source.owner);
                } else {
                    if(event.deadline.source.owner==no_entity) mark_global_dirty(global_dispatch_mask(event.deadline.source.kind));
                    else if(event.deadline.source.owner<std::size_t(host.state().item_count)+2)
                        mark_entity_dirty(event.deadline.source.owner);
                }
            }
            if(!host.good()) { reject(Error::HostFailure); break; }
            if constexpr(requires(EntityId o, Deadline& d) { host.des_fast_cooldown_deadline(o, d); }) {
                if(!full_refresh_mode && event.deadline.source.kind==Kind::ItemCooldown &&
                   global_dirty_mask_==0 && dirty_entities_.size()==1 &&
                   dirty_entities_[0]==event.deadline.source.owner && pending_entities_.empty() &&
                   std::size_t(host.state().item_count)+2==entity_count_) {
                    const EntityId owner=event.deadline.source.owner;
                    auto& es=entities_[owner];
                    Deadline fast_d{};
                    if(es.ids.size()==1 && es.cooldown_id!=no_source &&
                       host.des_fast_cooldown_deadline(owner, fast_d)) {
                        es.dirty=0; dirty_entities_.clear(); ++out_.refreshes;
                        schedule_event(es.cooldown_id, fast_d, heap_.source(es.cooldown_id));
                        if(out_.error==Error::None) controls(host.des_combat_origin());
                        continue;
                    }
                }
            }
            if(full_refresh_mode || global_dirty_mask_!=0 || !dirty_entities_.empty() || !pending_entities_.empty() ||
               std::size_t(host.state().item_count)+2!=entity_count_)
                refresh(host,full_refresh_mode);
            else
                // A popped timeout and changes to combat origin still need
                // control reconciliation even when collection has no work.
                controls(host.des_combat_origin());
        }
        return finish(host,Stop::Failed);
    }
    template<class Host> Outcome run(Host& host,const Options& options={},bool full_refresh_mode=false) {
        return run(host,Mode::FrameGrid60Hz,options,full_refresh_mode);
    }
};
} // namespace static_v1::des
