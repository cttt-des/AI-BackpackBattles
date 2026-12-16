#include "../runtime/event_bus.hpp"
#include "../runtime/event_runtime.hpp"
#if __has_include("../../stage0/event_runtime.hpp")
#include "../../stage0/event_runtime.hpp"
#define STATIC_V1_STAGE0_BUS_REFERENCE 1
#else
#define STATIC_V1_STAGE0_BUS_REFERENCE 0
#endif
#include <bit>
#include <cstdio>
#include <cstdlib>
#include <initializer_list>
#include <memory>
#include <vector>

namespace {
using namespace static_v1;
unsigned checks = 0;
void check(bool value, const char* message) {
    ++checks;
    if (!value) {
        std::fprintf(stderr, "event_bus check %u failed: %s\n", checks, message);
        std::abort();
    }
}
enum Action : MethodId {
    None, Append, ReplaceMapping, EndFight, NestedOther,
    RemoveSelf, RemoveNext, RemovePrevious, RemoveSelfAppend,
    NestedSame, GrowListStorage
};
struct Host {
    EventBus& bus;
    bool ended = false, once = false;
    std::vector<EntityId> trace;
    std::vector<EventArgs> forwarded;
    bool fight_ended() const { return ended; }
    void dispatch(EntityId receiver, MethodId method, const EventArgs& args) {
        trace.push_back(receiver);
        forwarded.push_back(args);
        switch (method) {
        case Append: check(bus.connect(2, 5, 9, None), "callback append"); break;
        case ReplaceMapping:
            bus.disconnect_all();
            check(bus.connect(2, 5, 10, None), "callback reconnect");
            break;
        case EndFight: ended = true; break;
        case NestedOther: bus.emit(*this, 3, 6, args); break;
        case RemoveSelf: bus.remove_at(2, 5, 0); break;
        case RemoveNext: bus.remove_at(2, 5, 1); break;
        case RemovePrevious: bus.remove_at(2, 5, 0); break;
        case RemoveSelfAppend:
            bus.remove_at(2, 5, 0);
            check(bus.connect(2, 5, 10, None), "append after erase");
            break;
        case NestedSame:
            if (!once) { once = true; bus.emit(*this, 2, 5, args); }
            break;
        case GrowListStorage:
            for (EntityId emitter = 11; emitter < 299; ++emitter)
                check(bus.connect(emitter, 1, 2, None), "grow captured-list storage");
            check(bus.connect(2, 5, 9, None), "append after list-vector growth");
            break;
        default: break;
        }
    }
};
void sequence(const Host& host, std::initializer_list<EntityId> wanted) {
    check(host.trace == std::vector<EntityId>(wanted), "exact synchronous callback sequence");
}
EventArgs arguments() {
    return EventArgs{17, 4, -0.0, 9007199254740993LL, true, 23,11};
}
void setup(EventBus& bus, std::size_t entities = 32) {
    check(bus.reset(entities, 8), "battle reset");
}

// The unchanged Stage0 reference covers its supported append/map-clear/nesting
// operations. Deletion assertions below are independently specified from the
// production live-index loop + GdArr::remove_at's memmove, not from this bus.
#if STATIC_V1_STAGE0_BUS_REFERENCE
struct ReferenceHost {
    stage0::events::Bus& bus;
    bool ended = false;
    std::vector<EntityId> trace;
    bool fight_ended() const { return ended; }
    void dispatch(EntityId receiver, std::uint16_t method,
                  const stage0::events::Arguments& args) {
        trace.push_back(receiver);
        switch (method) {
        case Append: check(bus.connect(2, 5, 9, None), "reference append"); break;
        case ReplaceMapping:
            bus.disconnect_all(); check(bus.connect(2, 5, 10, None), "reference reconnect"); break;
        case EndFight: ended = true; break;
        case NestedOther: bus.emit(*this, 3, 6, args); break;
        default: break;
        }
    }
};
#endif
void reference_cases() {
#if STATIC_V1_STAGE0_BUS_REFERENCE
    auto reference = std::make_unique<stage0::events::Bus>();
#endif
    for (MethodId action : {MethodId(Append), MethodId(ReplaceMapping), MethodId(EndFight), MethodId(NestedOther)}) {
        EventBus bus; setup(bus);
        Host actual{bus};
        for (auto* destination : {&bus}) {
            check(destination->connect(2, 5, 7, action), "connect first");
            check(destination->connect(2, 5, 8, None), "connect second");
            check(destination->connect(3, 6, 9, None), "connect nested");
        }
        const auto args = arguments();
        bus.emit(actual, 2, 5, args);
        // The archived Stage0 bus is absent from the current source tree.
        // Specify the live lists independently, including synchronous nesting.
        switch (action) {
        case Append: sequence(actual,{7,8,9}); break;
        case ReplaceMapping: sequence(actual,{7,8}); break;
        case EndFight: sequence(actual,{7}); break;
        case NestedOther: sequence(actual,{7,9,8}); break;
        }
        check(actual.ended == (action == EndFight), "terminal state after callback");
#if STATIC_V1_STAGE0_BUS_REFERENCE
        reference->reset();
        ReferenceHost expected{*reference};
        check(reference->connect(2, 5, 7, action), "reference first");
        check(reference->connect(2, 5, 8, None), "reference second");
        check(reference->connect(3, 6, 9, None), "reference nested");
        const stage0::events::Arguments old{17, 4, -0.0, 0, true, 23};
        reference->emit(expected, 2, 5, old);
        check(actual.trace == expected.trace && actual.ended == expected.ended, "Stage0 reference differential");
#endif
        if (action == ReplaceMapping) {
            bus.emit(actual, 2, 5, args);
            sequence(actual,{7,8,10});
#if STATIC_V1_STAGE0_BUS_REFERENCE
            reference->emit(expected, 2, 5, old);
            check(actual.trace == expected.trace, "Stage0 reference recreated mapping");
#endif
        }
        for (const auto& copy : actual.forwarded) {
            check(copy.event == args.event && copy.origin == args.origin && copy.integer == args.integer &&
                  copy.boolean == args.boolean && copy.damage == args.damage &&copy.secondary==args.secondary&&
                  std::bit_cast<std::uint64_t>(copy.amount) == std::bit_cast<std::uint64_t>(args.amount),
                  "all typed argument fields, integer precision and negative zero");
        }
    }
}
void typed_facade_case() {
    events::Bus bus;check(bus.reset(32),"typed facade reset");
    Host host{bus.impl};
    check(bus.connect(2,5,7,NestedOther)&&bus.connect(3,6,8,None),"typed facade nested setup");
    const auto args=arguments();bus.emit(host,2,5,args);sequence(host,{7,8});
    for(const auto& row:host.forwarded)
        check(row.integer==args.integer&&row.secondary==11&&row.origin==4&&
              row.damage==23&&row.event==17&&row.boolean&&
              std::bit_cast<std::uint64_t>(row.amount)==std::bit_cast<std::uint64_t>(-0.0),
              "public facade preserves I64 precision,entity pair and FP bits through synchronous nesting");
}
void facade_source_identities() {
    events::Bus bus;check(bus.reset(12),"three singleton emitter slots");
    Host host{bus.impl};
    const auto combat=bus.combat_emitter(),context=bus.context_emitter();
    const auto null_source=bus.entity_emitter(no_entity);
    check(combat==12&&context==13&&null_source==14&&bus.entity_emitter(4)==4,
          "Combat, Context and Null preserve separate object identities");
    check(bus.connect(null_source,7,2,None)&&bus.connect(null_source,7,2,None),
          "Null source retains duplicate connects");
    check(bus.signal_id(7)==0&&bus.impl.listener_count(null_source,7)==2,
          "Null connect participates in first-signal registry");
    check(bus.connect(combat,5,3,None)&&bus.connect(context,5,4,None),"distinct source listeners");
    bus.emit(host,null_source,7,arguments());sequence(host,{});
    bus.emit(host,combat,5,arguments());sequence(host,{3});host.trace.clear();
    bus.emit(host,context,5,arguments());sequence(host,{4});host.trace.clear();
    bus.emit(host,no_entity,5,arguments());sequence(host,{3});
    check(bus.signal_id(7)==0&&bus.signal_id(5)==1,"source identity does not change signal order");
    struct LogHost {
        std::vector<EntityId> calls;unsigned logs=0;
        bool fight_ended() const{return false;}
        void dispatch(EntityId id,MethodId,const EventArgs&){calls.push_back(id);}
        void on_log(const events::Event&){++logs;}
    } log_host;
    events::Runtime runtime;runtime.reset(12);
    const auto null_id=runtime.bus.entity_emitter(no_entity);
    check(runtime.bus.connect(null_id,7,2,None),"Null listener installed in runtime");
    const auto event=runtime.events.create(0.0,31,events::Origin::none());
    runtime.emit(log_host,null_id,7,event,arguments());
    check(log_host.logs==1&&log_host.calls.empty()&&runtime.events.logged_count==1,
          "Null source logs event before skipping callbacks");
    runtime.mode=events::Logging::delayed;
    runtime.emit(log_host,null_id,7,event,arguments());runtime.flush(log_host);
    check(log_host.logs==2&&log_host.calls.empty(),"delayed Null source also preserves logging");
}
void signal_order_and_reset() {
    EventBus bus; setup(bus);
    check(bus.signal_id(5) == -1, "emit does not register a missing signal");
    Host host{bus}; bus.emit(host, 2, 5, arguments()); sequence(host, {});
    check(bus.signal_id(5) == -1 && bus.registered_signal_count() == 0, "missing signal remains missing");
    check(bus.connect(2, 6, 7, None), "first signal");
    check(bus.connect(3, 1, 8, None), "second signal");
    check(bus.connect(4, 6, 9, None), "existing signal another emitter");
    check(bus.signal_id(6) == 0 && bus.signal_id(1) == 1, "first-connect order, not numeric key order");
    bus.disconnect_all();
    check(bus.signal_id(6) == 0 && bus.signal_id(1) == 1, "disconnectAll preserves signalIDs");
    check(bus.connect(2, 5, 7, None), "third signal after disconnectAll");
    check(bus.signal_id(5) == 2 && bus.registered_signal_count() == 3, "registration sequence survives map clear");
    setup(bus, 4);
    check(bus.signal_id(6) == -1 && bus.listener_count(2, 5) == 0, "new battle rejects stale dense-index entries");
    check(bus.connect(2, 5, 3, None) && bus.signal_id(5) == 0, "new battle restarts first-connect registry");
    check(!bus.connect_checked(no_entity, 5, 3, None) && !bus.connect_checked(2, 8, 3, None) &&
          !bus.connect_checked(2, 5, no_entity, None), "explicit diagnostic entry rejects invalid endpoints");
    setup(bus, 300);
    check(bus.signal_id(5) == -1 && bus.listener_count(2, 5) == 0, "regrowth cannot revive old mappings");
}
void checked_connect_matches_internal_entry() {
    EventBus internal, diagnostic;setup(internal);setup(diagnostic);
    check(internal.connect(2,5,7,None)&&diagnostic.connect_checked(2,5,7,None),"both valid entries connect");
    check(internal.connect(2,5,8,None)&&diagnostic.connect_checked(2,5,8,None),"both append without deduplication");
    check(internal.signal_id(5)==diagnostic.signal_id(5)&&
          internal.listener_count(2,5)==diagnostic.listener_count(2,5),"checked entry preserves firstID and listener list");
    Host actual{internal}, checked{diagnostic};
    internal.emit(actual,2,5,arguments());diagnostic.emit(checked,2,5,arguments());
    check(actual.trace==checked.trace,"diagnostic valid entry executes the same internal live dispatch");
}
void deletion_cases() {
    const auto args = arguments();
    for (auto action : {RemoveSelf, RemoveNext, RemoveSelfAppend}) {
        EventBus bus; setup(bus); Host h{bus};
        check(bus.connect(2, 5, 7, action), "deletion first");
        check(bus.connect(2, 5, 8, None), "deletion second");
        check(bus.connect(2, 5, 9, None), "deletion third");
        bus.emit(h, 2, 5, args);
        if (action == RemoveSelfAppend) sequence(h, {7, 9, 10});
        else sequence(h, {7, 9});
    }
    EventBus bus; setup(bus); Host h{bus};
    check(bus.connect(2, 5, 7, None), "earlier first");
    check(bus.connect(2, 5, 8, RemovePrevious), "earlier second");
    check(bus.connect(2, 5, 9, None), "earlier third");
    bus.emit(h, 2, 5, args); sequence(h, {7, 8});
    setup(bus); h.trace.clear();
    check(bus.connect(2, 5, 7, None) && bus.connect(2, 5, 7, None), "duplicate connects retained");
    check(bus.listener_count(2, 5) == 2, "two distinct duplicate pairs");
    check(bus.disconnect(2, 5, 7, None) && bus.listener_count(2, 5) == 1, "disconnect only first matching pair");
    check(!bus.disconnect(2, 5, 9, None), "missing disconnect is no-op");
    bus.remove_at(2, 5, -1); bus.remove_at(2, 5, 8);
    bus.emit(h, 2, 5, args); sequence(h, {7});
}
void nested_cases() {
    EventBus bus; setup(bus); Host h{bus};
    check(bus.connect(2, 5, 7, NestedSame) && bus.connect(2, 5, 8, None), "same-list nesting setup");
    bus.emit(h, 2, 5, arguments()); sequence(h, {7, 7, 8, 8});
    setup(bus); h.trace.clear(); h.ended = true;
    check(bus.connect(2, 5, 7, None), "already-ended setup");
    bus.emit(h, 2, 5, arguments()); sequence(h, {});
    h.ended = false;
    bus.emit(h, no_entity, 5, arguments()); sequence(h, {});
    setup(bus, 300); h.trace.clear();
    check(bus.connect(2, 5, 7, GrowListStorage) && bus.connect(2, 5, 8, None), "storage-growth setup");
    bus.emit(h, 2, 5, arguments()); sequence(h, {7, 8, 9});
}
struct ReconnectNestedHost {
    EventBus& bus;
    std::vector<EntityId> trace;
    bool fight_ended() const { return false; }
    void dispatch(EntityId receiver, MethodId method, const EventArgs& args) {
        trace.push_back(receiver);
        if (method == 1) {
            bus.disconnect_all();
            check(bus.connect(2, 5, 10, None), "nested replacement setup");
            bus.emit(*this, 2, 5, args);
        }
    }
};
void replacement_nesting() {
    EventBus bus; setup(bus); ReconnectNestedHost h{bus};
    check(bus.connect(2, 5, 7, 1) && bus.connect(2, 5, 8, None), "old captured array setup");
    bus.emit(h, 2, 5, arguments());
    check(h.trace == std::vector<EntityId>{7, 10, 8}, "nested emit sees new array; outer continues old suffix");
}

void snapshot_cases() {
    EventBus::Snapshot large, small, cleared;
    {
        EventBus source;
        check(source.reset(300, 131), "large snapshot source");
        check(source.connect(7, 130, 8, None) && source.connect(4, 3, 9, None), "old list slots");
        source.disconnect_all();
        // Registration order survives. New mappings now start after two holes.
        check(source.connect(2, 5, 7, ReplaceMapping) && source.connect(2, 5, 8, None),
              "replacement during dispatch after restore");
        check(source.connect(299, 127, 11, None) && source.connect(299, 127, 11, None),
              "duplicate listener at mask boundary");
        check(source.connect(299, 128, 9, None) && source.connect(299, 128, 10, None),
              "first unmasked signal");
        source.remove_at(299, 128, 0);
        check(source.connect(3, 6, 7, None) && source.disconnect(3, 6, 7, None),
              "registered signal with an empty active list");
        large.capture(source);
        source.disconnect_all();
        cleared.capture(source);
        setup(source, 4);
        check(source.connect(2, 5, 3, None), "overwrite source storage");
        small.capture(source);
        source.disconnect_all();
    }
    EventBus target;
    const auto verify_large = [&] {
        target.restore_from(large);
        check(target.registered_signal_count() == 6 && target.signal_id(130) == 0 &&
              target.signal_id(3) == 1 && target.signal_id(5) == 2 && target.signal_id(127) == 3 &&
              target.signal_id(128) == 4 && target.signal_id(6) == 5 && target.signal_id(129) == -1,
              "snapshot registration order");
        check(!target.has_listeners(7, 130) && !target.has_listeners(4, 3) &&
              !target.has_listeners(3, 6) && target.listener_count(3, 6) == 0, "empty and retired lists");
        check(target.has_listeners(299, 127) && target.listener_count(299, 127) == 2 &&
              target.has_listeners(299, 128) && target.listener_count(299, 128) == 1,
              "both mask words and unmasked dense index");
        Host h{target};
        target.emit(h, 7, 130, arguments());
        target.emit(h, 299, 127, arguments());
        target.emit(h, 299, 128, arguments());
        sequence(h, {11, 11, 10});
        check(target.disconnect(299, 127, 11, None) && target.listener_count(299, 127) == 1,
              "restored duplicate removal affects one pair");
        check(target.connect(3, 6, 12, None) && target.connect(2, 129, 13, None) &&
              target.signal_id(6) == 5 && target.signal_id(129) == 6,
              "append to empty restored mapping and register a fresh signal");
        h.trace.clear();
        target.emit(h, 3, 6, arguments());
        target.emit(h, 2, 129, arguments());
        target.emit(h, 2, 5, arguments());
        target.emit(h, 2, 5, arguments());
        sequence(h, {12, 13, 7, 8, 10});
    };
    verify_large();
    target.restore_from(small);
    check(target.registered_signal_count() == 1 && target.signal_id(5) == 0 &&
          target.signal_id(6) == -1 && target.signal_id(128) == -1 &&
          !target.has_listeners(299, 127) && !target.connect_checked(2, 8, 3, None),
          "small restore drops previous registrations and bounds");
    Host h{target};
    target.emit(h, 2, 5, arguments());
    sequence(h, {3});
    verify_large();
    target.restore_from(cleared);
    check(target.registered_signal_count() == 6 && target.signal_id(5) == 2 &&
          !target.has_listeners(2, 5) && !target.has_listeners(299, 127) &&
          !target.has_listeners(299, 128), "all mappings cleared with signal IDs retained");
    check(target.connect(2, 5, 14, None) && target.signal_id(5) == 2, "reconnect after clear restore");
    h.trace.clear();
    target.emit(h, 2, 5, arguments());
    sequence(h, {14});
}
} // namespace

int main() {
    snapshot_cases();
    reference_cases(); signal_order_and_reset();checked_connect_matches_internal_entry();deletion_cases(); nested_cases(); replacement_nesting();typed_facade_case();facade_source_identities();
    std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"static_v1 synchronous live-array bus\","
                "\"stage0_reference_differential\":%s,\"actual_dll_differential\":false}\n", checks,
                STATIC_V1_STAGE0_BUS_REFERENCE ? "true" : "false");
}
