#pragma once
// Typed event payloads from frozen Stage0; active event storage and the full
// live-array bus replace its fixed, clearing buffers. No reflective values.
#include "event_bus.hpp"
#include "../catalog/signals.hpp"
#include <cstdint>
#include <memory>
#include <type_traits>
#include <utility>
#include <vector>

namespace static_v1::events {
using static_v1::EntityId;
using static_v1::EventId;
inline constexpr auto no_entity = static_v1::no_entity;
inline constexpr auto no_event = static_v1::no_event;
inline constexpr auto no_signal = static_v1::no_signal;
inline constexpr std::uint32_t max_events = 500000;

enum class OriginKind : std::uint8_t { none, entity, stack };
struct Origin {
    OriginKind kind; EntityId entity; std::int32_t stack;
    static constexpr Origin none() { return {OriginKind::none,no_entity,0}; }
    static constexpr Origin item(EntityId id) { return {OriginKind::entity,id,0}; }
    static constexpr Origin buff(std::int32_t type) { return {OriginKind::stack,no_entity,type}; }
};
enum Param : std::uint32_t {
    amount_int=1,amount_float=2,damage_int=4,duration_float=8,
    reflected=16,used=32,protected_stack=64,resisted=128,
    damage_float=256,item_name=512,empty_item=item_name,timeout=1024,stamina_float=2048,duration_int=4096,
    health_int=8192,stamina_int=16384,
};
struct Event {
    double timestamp; EventId id,parent; std::int32_t type,target; Origin origin;
    std::uint32_t params; std::int64_t integer; double real;
    bool was_reflected,was_used,was_protected,was_resisted; EntityId parameter_item;
};
using Arguments=static_v1::EventArgs;
enum class Error : std::uint8_t {
    none,event_capacity,log_capacity,invalid_event,connection_capacity,
    list_capacity,signal_capacity,queue_capacity,map_capacity,
};
struct EventPages {
    static constexpr std::size_t page_size = 256;
    std::vector<std::unique_ptr<Event[]>> pages_;
    std::size_t count_ = 0;
    EventPages() = default;
    EventPages(const EventPages&) = delete;
    EventPages& operator=(const EventPages&) = delete;
    EventPages(EventPages&& other) noexcept : pages_(std::move(other.pages_)), count_(std::exchange(other.count_, 0)) {}
    EventPages& operator=(EventPages&& other) noexcept {
        if (this != &other) { pages_ = std::move(other.pages_); count_ = std::exchange(other.count_, 0); }
        return *this;
    }
    void clear() noexcept { count_ = 0; }
    std::size_t size() const noexcept { return count_; }
    bool empty() const noexcept { return count_ == 0; }
    Event& operator[](std::size_t index) noexcept { return pages_[index / page_size][index % page_size]; }
    const Event& operator[](std::size_t index) const noexcept { return pages_[index / page_size][index % page_size]; }
    void push_back(const Event& ev) {
        if (count_ / page_size == pages_.size()) pages_.push_back(std::unique_ptr<Event[]>(new Event[page_size]));
        (*this)[count_++] = ev;
    }
    template<class Elem, class Store>
    struct Iter {
        Store* store = nullptr;
        std::size_t idx = 0;
        Elem& operator*() const noexcept { return (*store)[idx]; }
        Elem* operator->() const noexcept { return &(*store)[idx]; }
        Iter& operator++() noexcept { ++idx; return *this; }
        bool operator==(const Iter& o) const noexcept { return idx == o.idx; }
        bool operator!=(const Iter& o) const noexcept { return idx != o.idx; }
    };
    using iterator = Iter<Event, EventPages>;
    using const_iterator = Iter<const Event, const EventPages>;
    iterator begin() noexcept { return {this, 0}; }
    iterator end() noexcept { return {this, count_}; }
    const_iterator begin() const noexcept { return {this, 0}; }
    const_iterator end() const noexcept { return {this, count_}; }
};

struct EventStore {
    // Fixed 256-entry pages keep synchronous record addresses stable while
    // retaining peak allocations across resets.
    EventPages values;
    std::vector<EventId> logged;
    std::uint32_t count=0,logged_count=0;
    bool record_logged=true;
    Error error=Error::none;
    void reset() { values.clear();logged.clear();count=logged_count=0;error=Error::none; }
    EventId create(double timestamp,std::int32_t type,Origin origin,
                   EventId parent=no_event,std::int32_t target=-999) {
        if(count==max_events) {error=Error::event_capacity;return no_event;}
        const auto id=static_cast<EventId>(++count);
        values.push_back({timestamp,id,parent,type,target,origin,0,0,0.0,false,false,false,false,no_entity});
        return id;
    }
    Event* get(EventId id) { return id==no_event?nullptr:&values[std::size_t(id-1)]; }
    const Event* get(EventId id) const { return id==no_event?nullptr:&values[std::size_t(id-1)]; }
    bool log(EventId id) { if(record_logged)logged.push_back(id);++logged_count;return true; }
};
struct Bus {
    static_v1::EventBus impl;
    EntityId global=0;
    EntityId context=1,null_source=2;
    Error error=Error::none;
    bool reset(std::size_t entities) {
        error=Error::none;
        if(entities>std::size_t(no_entity)-3)return false;
        global=static_cast<EntityId>(entities);
        context=static_cast<EntityId>(entities+1);
        null_source=static_cast<EntityId>(entities+2);
        return impl.reset(entities+3,catalog::signals::kKeyCount);
    }
    // CoreEventBus keys object identity. A source Null is registered on
    // connect, but its emit returns after logging. The common engine's older
    // no_entity facade denotes Combat; generated code uses explicit domains.
    EntityId emitter(EntityId id) const { return id==no_entity?global:id; }
    EntityId entity_emitter(EntityId id) const { return id==no_entity?null_source:id; }
    EntityId combat_emitter() const { return global; }
    EntityId context_emitter() const { return context; }
    bool connect(EntityId source,std::uint16_t signal,EntityId receiver,std::uint16_t method) {
        if(impl.connect(emitter(source),signal,receiver,method))return true;
        error=Error::connection_capacity;return false;
    }
    void disconnect_all() { impl.disconnect_all(); }
    int signal_id(std::uint16_t key) const { return impl.signal_id(key); }
    bool has_listeners(EntityId source,std::uint16_t signal) const noexcept {
        return source!=null_source&&impl.has_listeners(emitter(source),signal);
    }
    struct Snapshot {
        static_v1::EventBus::Snapshot impl;
        EntityId global=0,context=1,null_source=2;
        Error error=Error::none;
        void capture(const Bus& src) {
            impl.capture(src.impl);
            global=src.global; context=src.context; null_source=src.null_source; error=src.error;
        }
    };
    void restore_from(const Snapshot& src) {
        impl.restore_from(src.impl);
        global=src.global; context=src.context; null_source=src.null_source; error=src.error;
    }
    template<class Host> void emit(Host& host,EntityId source,std::uint16_t signal,const Arguments& args) {
        if(source==null_source)return;
        impl.emit(host,emitter(source),signal,args);
    }
};
struct Pending { EntityId emitter;std::uint16_t signal;EventId event;Arguments arguments; };
enum class Logging : std::uint8_t { none,instant,delayed };
struct Runtime {
    EventStore events;Bus bus;std::vector<Pending> pending;
    Logging mode=Logging::instant;Error error=Error::none;
    void reset(std::size_t entities) {
        events.reset();pending.clear();mode=Logging::instant;error=Error::none;
        if(!bus.reset(entities))error=Error::map_capacity;
    }
    template<class Host> void emit_and_log(Host& host,EntityId emitter,std::uint16_t signal,
                                          EventId event,const Arguments& args) {
        if(event!=no_event&&!host.fight_ended()) {
            events.log(event);host.on_log(*events.get(event));
        }
        if(emitter!=no_entity&&signal!=no_signal)bus.emit(host,emitter,signal,args);
    }
    template<class Host> void emit(Host& host,EntityId emitter,std::uint16_t signal,EventId event,const Arguments& args) {
        if(mode==Logging::delayed)pending.push_back({emitter,signal,event,args});
        else emit_and_log(host,emitter,signal,event,args);
    }
    template<class Host> void flush(Host& host) {
        mode=Logging::instant;
        if(pending.empty())return;
        // A separate captured array is required: callbacks may enqueue/flush a
        // new delayed batch without invalidating this emission's live records.
        std::vector<Pending> captured;captured.swap(pending);
        for(const auto& p:captured)emit_and_log(host,p.emitter,p.signal,p.event,p.arguments);
        if(pending.empty()){captured.clear();pending.swap(captured);}
    }
};
static_assert(std::is_trivially_copyable_v<Event>&&std::is_standard_layout_v<Event>);
} // namespace static_v1::events
