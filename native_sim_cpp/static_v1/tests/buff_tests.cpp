// Reuses frozen Stage0 valid-domain semantic fixtures;new storage boundary below.
// Managed-only standalone checks of the typed Buff transitions and host order.
// These scripted hosts are local mechanism tests, not a dynamic-oracle receipt.
#include "../runtime/buff_runtime.hpp"
#include <array>
#include <functional>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

namespace b = static_v1::battle;
namespace f = static_v1::buffs;
static unsigned checks;
static void check(bool value, const char* what) {
    ++checks; if (!value) throw std::runtime_error(what);
}
struct Host {
    static constexpr bool strict_a = true; // Keep the original RNG fixtures on the strict path.
    std::unique_ptr<b::BattleState> owned = std::make_unique<b::BattleState>();
    f::Runtime runtime{};
    bool timer_pass = false, native_mode = true, scripted = true;
    std::vector<bool> flips;
    std::vector<std::size_t> choices, bounds;
    std::size_t flip_index = 0, choice_index = 0;
    double amplification = 0;
    std::string trace;
    std::vector<f::StackEvent> events;
    std::vector<f::Label> labels;
    std::vector<std::int64_t> emitted;
    struct Metric {b::EntityId item;int type;f::Change change;};
    std::vector<Metric> metrics;
    std::function<void(std::uint8_t,std::int32_t,std::int64_t,b::EventId)> callback;

    Host() {
        runtime.reset(); owned->schema_version = 1;
        owned->rng.core = static_v1::RngStream::seeded(42);
        owned->items.reset(2);
        owned->item_count = 2;
        owned->items[0].id = 2; owned->items[0].side = 0;
        owned->items[1].id = 3; owned->items[1].side = 1;
        for (std::uint8_t side = 0; side < 2; ++side)
            for (unsigned n = 0; n < 11; ++n) {
                auto& x = owned->characters[side].buff[n];
                x.max_stacks = n == 0 ? 100000 : 10000;
                x.timer.wait_time = 1.0; x.timer.time_left = -1.0;
                x.timer_member_epoch = -1;
            }
    }
    b::BattleState& state() { return *owned; }
    b::BuffState& buff(unsigned side, unsigned type) { return owned->characters[side].buff[type - 100]; }
    bool in_timer_pass() { return timer_pass; }
    bool native_frame_rng() { return native_mode; }
    bool flip_percent(double chance) {
        trace += 'f';
        const auto actual = owned->rng.core.flip(chance / 100.0);
        if (!scripted) return actual;
        return flip_index < flips.size() ? flips[flip_index++] : false;
    }
    std::size_t random_index(std::size_t bound) {
        trace += 'x'; bounds.push_back(bound);
        return choice_index < choices.size() ? choices[choice_index++] : 0;
    }
    double amplification_chance(b::EntityId, int) { return amplification; }
    int item_side(b::EntityId id) { return owned->item(id).side; }
    void buff_counter(unsigned, int) { trace += 'c'; }
    void stack_metric(b::EntityId item, int type, std::int64_t, bool, f::Change change) {
        // Test the ACTUAL shared producers' invariant after removing duplicate
        // production checks. These assertions are component observations only.
        check(owned->valid_item(item),"Buff metric producer supplies nonnull Item identity");
        check(type>=100&&type<=110,"Buff metric producer supplies the closed stack type domain");
        trace += 'm';metrics.push_back({item,type,change});
    }
    b::EventId create_stack_event(const f::StackEvent& event) {
        trace += 'e'; events.push_back(event); return static_cast<b::EventId>(events.size());
    }
    void log_stack_event(b::EventId) { trace += 'l'; }
    void emit_stack_changed(std::uint8_t side, int type, std::int64_t delta, b::EventId event) {
        trace += 's'; emitted.push_back(delta);
        if (callback) callback(side, type, delta, event);
    }
    void buff_label(const f::Label& label) {
        labels.push_back(label);
        switch (label.kind) {
            case f::LabelKind::Item: trace += 'i'; break;
            case f::LabelKind::Reflect: trace += 'r'; break;
            case f::LabelKind::Resisted: trace += 'd'; break;
            case f::LabelKind::Protected: trace += 'p'; break;
        }
    }
    void begin_delayed_logging() { trace += 'b'; }
    void flush_logging() { trace += 'q'; }
    void clear_trace() {
        trace.clear(); labels.clear(); events.clear(); emitted.clear();metrics.clear();
        bounds.clear(); flips.clear(); choices.clear(); flip_index = choice_index = 0;
    }
};

struct DesHost : Host {
    static constexpr bool strict_a = false;
    std::vector<b::EntityId> dirty;
    void des_dirty_entity(b::EntityId id) { dirty.push_back(id); }
};

static void test_second_tick_membership() {
    // Permanent stacks isolate character tick membership from start_timer /
    // stop_timer, which would independently invalidate the same character.
    for (std::uint8_t side = 0; side < 2; ++side) for (int type : {102,108}) {
        const std::vector<b::EntityId> expected{side};
        for (bool used : {false,true}) for (bool itemless : {true,false}) {
            DesHost h;
            const auto item = itemless ? f::no_entity : b::EntityId(3 - side);
            check(bool(h.runtime.gain(h,side,type,2)) && h.dirty == expected,
                  "first regeneration or poison stack must schedule its owner");
            h.dirty.clear();
            const auto remove_one = [&] {
                return used ? h.runtime.use(h,side,type,1,item) : h.runtime.lose(h,side,type,1,item);
            };
            check(bool(remove_one()) && h.buff(side,type).amount == 1 && h.dirty.empty(),
                  "partial permanent loss must not invalidate character timers");
            h.clear_trace();
            bool notified_before_emit = false;
            h.callback = [&](std::uint8_t, int, std::int64_t, b::EventId) {
                notified_before_emit = h.dirty == expected && h.buff(side,type).amount == 0;
            };
            check(bool(remove_one()) && h.buff(side,type).amount == 0 && h.dirty == expected,
                  "last regeneration or poison stack must invalidate its owner exactly once");
            check(itemless ? h.events.empty() && !notified_before_emit : notified_before_emit,
                  "notify before synchronous listeners or the itemless early return");
            h.dirty.clear();
            check(bool(remove_one()) && h.dirty.empty(),"empty stack loss must not invalidate");
            check(bool(h.runtime.gain(h,side,type,1)) && h.dirty == expected,
                  "regained stack must restore character tick membership");
        }
        DesHost reset;
        check(bool(reset.runtime.gain(reset,side,type,2)),"prepare permanent stacks for reset");
        reset.dirty.clear();
        check(bool(reset.runtime.reset_buff(reset,side,type)) && reset.buff(side,type).amount == 0 &&
              reset.dirty == expected,"reset of an active tick stack must invalidate its owner");
        reset.dirty.clear();
        check(bool(reset.runtime.reset_buff(reset,side,type)) && reset.dirty.empty(),
              "reset of an empty tick stack must not invalidate");
    }
    DesHost other;
    check(bool(other.runtime.gain(other,1,105,1)) && bool(other.runtime.use(other,1,105,1)) &&
          bool(other.runtime.reset_buff(other,1,105)) && other.dirty.empty(),
          "unrelated permanent stack must not invalidate character timers");
}

static void test_gain_loss_signal_order() {
    Host h;
    auto r = h.runtime.gain(h, 0, 105, 5, -1.0, 2, 17);
    check(bool(r) && r.event == 1, "gain creates event");
    check(h.buff(0,105).amount == 5 && h.buff(0,105).permanent_stacks == 5, "permanent gain shared state");
    check(h.trace == "cmeis", "gain label before emit");
    check(h.events[0].parent == 17 && h.events[0].amount == 5 && !h.events[0].used,
          "gain explicit parent and signed amount");
    h.clear_trace();
    r = h.runtime.use(h, 0, 105, 2, 2, 31);
    check(bool(r) && h.buff(0,105).amount == 3 && h.buff(0,105).permanent_stacks == 3, "use removes permanent stacks");
    check(h.trace == "cmesi", "use emits before item label");
    check(h.events[0].amount == -2 && h.events[0].used && h.events[0].parent == 31,
          "use event signed delta and explicit parent");
    h.clear_trace();
    check(bool(h.runtime.gain(h, 1, 105, 2)), "itemless gain accepted");
    check(h.trace == "c" && h.events.empty() && h.buff(1,105).amount == 2, "itemless gain has counter but no event/label/emit");
}

static void test_resist_amplification_and_zero_reflect_draws() {
    Host h;
    h.buff(0,101).resist_chance_percent = 50.0;
    h.flips = {true,false};
    auto r = h.runtime.gain(h, 0, 101, 2, -1, 2, 7);
    check(bool(r) && h.buff(0,101).amount == 1, "resist decreases gain");
    check(h.trace == "ffdelcmeis", "resist label before resist-only log then gain");
    check(h.events[0].kind == f::EventKind::Resist && h.events[0].amount == 1, "resist event logged separately");
    Host amp;
    amp.amplification = 100; amp.flips = {true,true};
    r = amp.runtime.gain(amp, 0, 105, 2, -1, 2);
    check(bool(r) && amp.buff(0,105).amount == 4 && amp.trace.substr(0,2) == "ff", "negative resist uses captured range, not growing range");
    Host zero; zero.scripted = false;
    auto expected = static_v1::RngStream::seeded(42);
    for (unsigned n = 0; n < 3; ++n) (void)expected.flip(0.0);
    r = zero.runtime.gain(zero, 1, 108, 3);
    check(bool(r) && zero.buff(1,108).amount == 3 && zero.trace == "fffc", "zero debuff reflect still draws per stack");
    check(zero.state().rng.core.get_state() == expected.get_state(), "zero reflect exact backing stream advancement");
}

static void test_reflect_quirks_and_recursive_parent() {
    Host h;
    h.buff(1,110).reflect_chance_percent = 50;
    h.flips = {true,false};
    const auto r = h.runtime.gain(h, 1, 110, 2, -1, 2, 29);
    check(bool(r) && h.buff(1,110).amount == 1 && h.buff(0,110).amount == 1, "reflection recursively targets other side");
    check(h.trace == "ffrcmeiscmeis", "reflect label, own gain, then recursive gain");
    check(h.labels[0].kind == f::LabelKind::Reflect && h.labels[0].side == 0, "reflect label target is opponent of receiver");
    check(h.events[1].parent == 29 && h.events[1].reflected && h.events[1].item == 2,
          "reflected event preserves original item/parent, no inferred causal parent");
    Host overlap;
    overlap.buff(1,110).resist_chance_percent = 100;
    overlap.buff(1,110).reflect_chance_percent = 100;
    overlap.flips = {true,true,true,true};
    check(bool(overlap.runtime.gain(overlap, 1, 110, 2, -1, 2)), "overlap resist+reflect supported");
    check(overlap.buff(1,110).amount == 0 && overlap.buff(1,110).resist_stacks == 2 && overlap.buff(0,110).amount == 2,
          "source negative-left min quirk retained");
    Host capped;
    capped.buff(1,110).amount = capped.buff(1,110).permanent_stacks = 10000;
    capped.buff(1,110).reflect_chance_percent = 50;
    capped.flips = {true,false};
    check(bool(capped.runtime.gain(capped, 1, 110, 2, -1, 2)), "capped mixed-reflect gain returns normally");
    check(capped.buff(0,110).amount == 0 && capped.events.empty() && capped.trace == "ffr",
          "cap-to-zero early return skips pending recursive reflection");
}

static void test_protection_and_use_bypass() {
    Host h;
    h.buff(0,105).amount = h.buff(0,105).permanent_stacks = 10;
    h.buff(0,105).cleanse_protection_chance_percent = 50;
    h.buff(0,105).resist_stacks = 1;
    h.state().characters[0].buff_protect_stacks = 1;
    h.flips = {true,false,false,false};
    check(bool(h.runtime.lose(h,0,105,4,3,18)), "protected removal succeeds");
    check(h.buff(0,105).amount == 9 && h.buff(0,105).resist_stacks == 0 && h.state().characters[0].buff_protect_stacks == 0,
          "chance, own and character protection remove in order");
    check(h.trace == "ffffpelcmesi", "protection label/log before loss event");
    check(h.events[0].kind == f::EventKind::Protect && h.events[0].amount == 3, "combined protected amount logged");
    h.clear_trace(); h.buff(0,105).resist_stacks = 8;
    h.state().characters[0].buff_protect_stacks = 8;
    check(bool(h.runtime.use(h,0,105,2,2)), "use path accepted");
    check(h.trace == "cmesi" && h.buff(0,105).amount == 7 && h.buff(0,105).resist_stacks == 8,
          "use bypasses all protection and chance draws");
    Host block;
    block.buff(0,100).amount = block.buff(0,100).permanent_stacks = 5;
    block.state().characters[0].buff_protect_stacks = 5;
    check(bool(block.runtime.lose(block,0,100,2,3)), "Block removal accepted");
    check(block.buff(0,100).amount == 3 && block.state().characters[0].buff_protect_stacks == 5,
          "character buff protection excludes Block");
}

static void test_temporary_consumption_and_timer_boundary() {
    Host h;
    check(bool(h.runtime.gain(h,0,101,3,-1,2)), "temporary test permanent setup");
    check(bool(h.runtime.gain(h,0,101,4,2,2)), "first temporary gain");
    check(bool(h.runtime.gain(h,0,101,5,4,2)), "second temporary gain");
    check(bool(h.runtime.lose(h,0,101,5,3)), "mixed permanent/temporary loss");
    auto& a = h.runtime.aux[0][1];
    check(h.buff(0,101).permanent_stacks == 0 && a.temporary.size() == 2 && a.temporary[0].amount == 4 && a.temporary[1].amount == 3,
          "remove permanent first, then farthest timeout");
    check(bool(h.runtime.use(h,0,101,5,2)), "temporary use");
    check(a.temporary.size() == 1 && a.temporary[0].amount == 2 && h.buff(0,101).amount == 2, "farthest erased before closer partial use");
    Host timer;
    check(bool(timer.runtime.gain(timer,0,101,2,0.5,2)), "timer gain setup");
    check(timer.buff(0,101).timer_first_pass == 1, "new timer starts next pass");
    timer.runtime.tick(timer,0,101,0.25);
    check(timer.buff(0,101).timer.time_left == 0.5, "first-pass guard skips current epoch");
    timer.state().timer_pass_epoch = 1; timer.runtime.tick(timer,0,101,0.25);
    timer.state().timer_pass_epoch = 2; timer.runtime.tick(timer,0,101,0.25);
    check(timer.buff(0,101).timer.active && timer.buff(0,101).timer.time_left == 0.0, "zero left does not fire");
    timer.state().timer_pass_epoch = 3; timer.runtime.tick(timer,0,101,0.25);
    check(!timer.buff(0,101).timer.active && timer.buff(0,101).timer.time_left == -1.0 && timer.buff(0,101).amount == 0,
          "strict negative left fires then clears current");
    check(timer.events.back().kind == f::EventKind::Timeout && timer.events.back().parent == f::no_event,
          "timeout has explicit null parent");
    Host restart;
    restart.state().timer_pass_epoch = 4;
    restart.runtime.start_timer(restart,0,101,0.1);
    check(restart.buff(0,101).timer.wait_time == static_cast<double>(static_cast<float>(0.1)), "timer wait stores f32");
    restart.state().timer_pass_epoch = 5; restart.timer_pass = true;
    restart.runtime.stop_timer(restart,0,101);
    restart.runtime.start_timer(restart,0,101,1.0);
    check(restart.buff(0,101).timer_member_epoch == 5 && restart.buff(0,101).timer_first_pass == 5,
          "same-pass member restart remains eligible this pass");
    const auto left = restart.buff(0,101).timer.time_left;
    restart.runtime.rebuild_timer_seen(restart,0,101);
    check(restart.buff(0,101).timer.time_left == left, "current C++ rebuildTimerSeen is no-op");
}

static void test_timeout_reselection_and_live_callback() {
    Host h;
    h.runtime.gain(h,0,101,2,1.0,2);
    h.runtime.gain(h,0,101,3,1.005,2);
    h.state().time = 1.0; h.state().timer_pass_epoch = 1;
    check(bool(h.runtime.tick(h,0,101,2.0)), "timeout chain tick");
    check(h.runtime.aux[0][1].temporary.size() == 0 && h.buff(0,101).amount == 0, "within-0.01 next timeout recurses immediately");
    Host invalid;
    invalid.runtime.gain(invalid,0,101,2,2.0,2);
    invalid.runtime.aux[0][1].next_timeout = 5;
    invalid.native_mode = false;
    invalid.runtime.on_timeout(invalid,0,101);
    check(invalid.runtime.aux[0][1].next_timeout == 5 && invalid.buff(0,101).amount == 2,
          "invalid index stops outside native-frame mode");
    invalid.native_mode = true;
    invalid.runtime.on_timeout(invalid,0,101);
    check(invalid.runtime.aux[0][1].next_timeout == 0 && invalid.buff(0,101).timer.active,
          "native-frame invalid index reselects earliest and rearms");
    Host live;
    live.runtime.gain(live,0,101,2,2.0,2);
    live.runtime.gain(live,0,101,3,4.0,2);
    bool once = false;
    live.callback = [&](std::uint8_t side, int type, std::int64_t delta, b::EventId) {
        if (delta < 0 && !once) {
            once = true;
            live.runtime.gain(live,side,type,1,0.5,2);
            live.runtime.gain(live,side,type,1,0.1,2);
        }
    };
    live.state().time = 2.0; live.state().timer_pass_epoch = 1;
    check(bool(live.runtime.tick(live,0,101,3.0)), "live timeout callback supported");
    const auto& a = live.runtime.aux[0][1];
    check(a.temporary.size() == 2 && a.temporary[0].amount == 3 && a.temporary[1].timeout == 2.5 && live.buff(0,101).amount == 3,
          "timeout removal rereads next index after synchronous gains");
}

static void test_random_cleanse_order() {
    Host h;
    h.buff(0,108).amount = h.buff(0,108).permanent_stacks = 2;
    h.buff(0,109).amount = h.buff(0,109).permanent_stacks = 1;
    h.buff(0,110).amount = h.buff(0,110).permanent_stacks = 2;
    h.choices = {2,0,1,0,0};
    f::Picked picked{};
    check(bool(h.runtime.pick_random_stacks(h,0,f::debuffs,8,picked)), "pick whole finite pool");
    check(picked.count == 3 && picked.entries[0].type == 110 && picked.entries[0].amount == 2 &&
          picked.entries[1].type == 108 && picked.entries[2].type == 109, "picked dictionary first-hit insertion order");
    check(h.bounds == std::vector<std::size_t>({3,3,3,2,1}), "uniform current types, including singleton draw; no draw after empty");
    h.clear_trace(); h.choices = {2,0,1,0,0};
    check(bool(h.runtime.cleanse_random_debuffs(h,0,5,2,21)), "random cleanse wrapper");
    check(h.events.size() == 3 && h.events[0].type == 110 && h.events[1].type == 108 && h.events[2].type == 109,
          "loss calls follow frozen picked insertion order");
    check(h.trace.substr(0,6) == "xxxxxb" && h.trace.back() == 'q', "selection before delayed logging, flush after callbacks");
    h.clear_trace();
    check(bool(h.runtime.cleanse_random_debuffs(h,0,1,2)) && h.trace == "bq", "empty cleanse still enters/flushes delayed logging");
}

static void test_reset_end_and_fail_closed() {
    Host h;
    h.runtime.gain(h,0,101,2,1.0,2);
    h.buff(0,101).resist_stacks = 3; h.buff(0,101).resist_chance_percent = 5;
    check(bool(h.runtime.reset_buff(h,0,101)), "source reset");
    check(h.buff(0,101).amount == 0 && h.buff(0,101).resist_stacks == 0 &&
          h.runtime.aux[0][1].temporary.size() == 1 && h.buff(0,101).timer.active, "reset does not silently clear temporary list/timer");
    check(bool(h.runtime.combat_end(h,0,101)) && h.runtime.aux[0][1].temporary.size() == 0 && !h.buff(0,101).timer.active,
          "combatEnd stops timer and clears temp list");
    Host domain;
    check(bool(domain.runtime.gain(domain,0,105,-3))&&domain.buff(0,105).amount==0&&domain.trace.empty(),
          "source gainTemporary nonpositive input returns without hooks");
    check(bool(domain.runtime.gain(domain,0,105,2)),"source negative-use setup");
    check(bool(domain.runtime.use(domain,0,105,-3))&&domain.buff(0,105).amount==2&&domain.buff(0,105).permanent_stacks==5,
          "source negative used amount preserves existing permanent-stack arithmetic");

}

static void test_actual_temporary_prefix() {
    Host h;
    for(unsigned n=0;n<384;++n)
        check(bool(h.runtime.gain(h,0,101,1,1.0+double(n)*0.000001)),"temporary entries exceed old diagnostic128 cap");
    check(h.runtime.aux[0][1].temporary.size()==384&&h.buff(0,101).amount==384,
          "all actual temporary entries retained");
    h.state().time=2.0;h.state().timer_pass_epoch=1;
    check(bool(h.runtime.tick(h,0,101,1.1))&&h.buff(0,101).amount==0&&h.runtime.aux[0][1].temporary.empty(),
          "expired <=0.01 chain removes all384 entries using source next-timeout recursion");
    for(unsigned n=0;n<3;++n)h.runtime.gain(h,0,101,1,2.0);
    h.runtime.reset();
    check(h.runtime.aux[0][1].temporary.empty(),"reset clears only actual retained temporary entries");
}

static void test_metric_producer_domains() {
    Host null_item;
    check(bool(null_item.runtime.gain(null_item,0,105,3))&&null_item.metrics.empty(),
          "Source Null gain excludes metric before the Host callback");
    check(bool(null_item.runtime.lose(null_item,0,105,1))&&null_item.metrics.empty(),
          "Source Null loss excludes metric before the Host callback");
    Host h;
    for(std::uint8_t side=0;side<2;++side)for(int type=100;type<=110;++type) {
        check(bool(h.runtime.gain(h,side,type,3,-1.0,2)),"all stack types reach Added metric");
        check(bool(h.runtime.lose(h,side,type,1,2,static_v1::no_event,false)),"all stack types reach Removed metric");
        check(bool(h.runtime.lose(h,side,type,1,2,static_v1::no_event,true)),"all stack types reach Used metric");
    }
    check(h.metrics.size()==66,"eleven stack types,two sides,three real metric transitions");
    for(std::size_t i=0;i<h.metrics.size();i+=3)
        check(h.metrics[i].change==f::Change::Added&&h.metrics[i+1].change==f::Change::Removed&&
              h.metrics[i+2].change==f::Change::Used,"actual producers supply only the three proven Change alternatives");
}

int main() {
    try {
        test_gain_loss_signal_order();
        test_resist_amplification_and_zero_reflect_draws();
        test_reflect_quirks_and_recursive_parent();
        test_protection_and_use_bypass();
        test_temporary_consumption_and_timer_boundary();
        test_timeout_reselection_and_live_callback();
        test_random_cleanse_order();
        test_reset_end_and_fail_closed();
        test_actual_temporary_prefix();
        test_metric_producer_domains();
        test_second_tick_membership();
        std::cout << "{\"passed\":true,\"checks\":" << checks << ",\"scope\":\"static_v1_buff_semantics_storage_and_des_second_tick\"}\n";
        return 0;
    } catch (const std::exception& e) {
        std::cerr << "buff checks=" << checks << " failed: " << e.what() << '\n'; return 2;
    }
}
