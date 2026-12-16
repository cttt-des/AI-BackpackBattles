// Directly observe the placement plan's effectful calls. The full generated
// host and geometry are exercised separately in des_snapshot_tests.cpp.
#include "placement_plan.hpp"
#include "../runtime/event_bus.hpp"
#include <cstdio>
#include <stdexcept>
#include <vector>

namespace {
using namespace static_v1;
void check(bool ok) {
    if (!ok) throw std::runtime_error("placement route or callback order");
}

struct Host {
    EventBus bus;
    RngStream rng = RngStream::seeded(42);
    std::vector<EntityId> trace;
    bool ended = false;
    bool fight_ended() const { return ended; }
    void dispatch(EntityId receiver, MethodId method, const EventArgs& args) {
        trace.push_back(receiver);
        if (method == 1) {
            // Remove the next listener, append, then synchronously reenter.
            bus.remove_at(2, 5, 1);
            check(bus.connect(2, 5, 12, 0));
            bus.emit(*this, 2, 6, args);
        }
        if (method == 2) ended = true;
    }
    void item_added(EntityId source, EntityId) {
        trace.push_back(source);
        // An empty listener list must not eliminate an effectful override.
        EventArgs args{};
        args.amount = rng.randf();
        bus.emit(*this, source, 5, args);
    }
    void placement_single(EntityId source, EntityId, std::uint8_t color) {
        check(color == 2);
        trace.push_back(source);
    }
    void rule_base_item_added(EntityId, EntityId) { check(false); }
    void rule_bag_item_added(EntityId, EntityId) { check(false); }
};
} // namespace

int main() {
    using namespace static_v1;
    battle::BattleState state;
    check(state.reset(64));
    Host host;
    check(host.bus.reset(70, 8));
    placement::Plan plan;
    plan.begin(placement::Plan::Geometry | placement::Plan::Dispatch);
    static_assert(placement::routes[76] == placement::Route::Custom);
    static_assert(placement::routes[0] == placement::Route::Base);
    auto add = [&](EntityId id) {
        auto& item = state.item(id);
        item.id = id;
        item.item_id = item.meta_index = (id == 2 ? 76 : 0);
        check(!state.meta(id).is_bag);
        item.placed = true;
        if (id == 65) item.affected_cells[2].count = 1;
        check(state.sides[0].inventory.push(id));
        ++state.item_count;
        host.trace.clear();
        plan.notify(state, host, id);
    };
    auto expected = host.rng;
    add(2);
    (void)expected.randf();
    check(host.trace == std::vector<EntityId>{2} && expected.pcg.state == host.rng.pcg.state);
    check(host.bus.connect(2, 5, 7, 1) && host.bus.connect(2, 5, 8, 0) &&
          host.bus.connect(2, 6, 9, 0));
    add(3);
    check(host.trace == std::vector<EntityId>{2,7,9,12});
    host.bus.disconnect_all();
    check(host.bus.connect(2, 5, 10, 2) && host.bus.connect(2, 5, 11, 0));
    add(4);
    check(host.trace == std::vector<EntityId>{2,10} && host.ended);
    host.ended = false;
    host.bus.disconnect_all();
    for (EntityId id = 5; id <= 65; ++id) add(id);
    check(host.trace == std::vector<EntityId>{2,65});
    for (unsigned i = 1; i < 64; ++i) (void)expected.randf();
    check(expected.pcg.state == host.rng.pcg.state);
    std::puts("{\"passed\":true,\"scope\":\"placement plan with synthetic callbacks and live EventBus\"}");
}
