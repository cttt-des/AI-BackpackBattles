#include "../runtime/rule_timers.hpp"
#include <bit>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <initializer_list>
#include <vector>

// Component counterexamples for the adapted/frozen 3539 Timer, not the old
// repository GD eng/seen implementation. No battle/whole-kind claim is made.
namespace {
using namespace static_v1;
using namespace static_v1::rule_timers;
unsigned checks = 0;
void check(bool value, const char* why) {
    ++checks;
    if (!value) { std::fprintf(stderr, "rule_timers check %u failed: %s\n", checks, why); std::abort(); }
}
void same(F64 actual, F64 expected, const char* why) {
    check(std::bit_cast<std::uint64_t>(actual) == std::bit_cast<std::uint64_t>(expected), why);
}
enum Action : MethodId { Record = 0, RestartOther, StartOther, ClearQueue, RestartSelf,
    RestartAndQueue, ReplaceSelf, ReplaceOther, Append, GrowPool, ResetInCallback };
struct Host {
    Runtime timers;
    Context ctx{};
    TimerId first = no_timer, other = no_timer, created = no_timer;
    bool once = false;
    std::vector<MethodId> trace;
    Context timer_context() const { return ctx; }
    void dispatch_timer(EntityId owner, MethodId method) {
        trace.push_back(method);
        switch (method) {
        case RestartOther:
            check(timers.stop(*this, other) == Status::ok, "callback stop eligible other");
            check(timers.start(*this, other, .25) == Status::ok, "callback restart eligible other");
            break;
        case StartOther: check(timers.start(*this, other, .25) == Status::ok, "callback start inactive other"); break;
        case ClearQueue: check(timers.stop(*this, first) == Status::ok, "callback stop clears live FIFO"); break;
        case RestartSelf:
            check(timers.start(*this, first, .75) == Status::ok, "callback restarts expired multi");
            break;
        case RestartAndQueue:
            if (!once) {
                once = true;
                timers.start(*this, first, .25);
                timers.start(*this, first, .02);
                timers.start(*this, first, .4);
            } else timers.stop(*this, first);
            break;
        case ReplaceSelf: {
            const auto r = timers.new_item_timer(*this, owner, 1, Record);
            check(bool(r), "replace self during callback"); created = r.id;
            timers.start(*this, created, .25);
            break;
        }
        case ReplaceOther: {
            const auto r = timers.new_item_timer(*this, owner, 2, Record);
            check(bool(r), "replace next during callback"); created = r.id;
            timers.start(*this, created, .25);
            break;
        }
        case Append: {
            const auto r = timers.new_item_timer(*this, owner, 99, Record);
            check(bool(r), "append new owner timer in callback"); created = r.id;
            timers.start(*this, created, .25);
            // Isolate the captured-length rule from the independent epoch guard.
            timers.state(created)->first_pass = ctx.epoch;
            break;
        }
        case GrowPool:
            for (unsigned i = 0; i < 1000; ++i)
                check(bool(timers.create(no_entity, NameKey(i), no_callback)), "grow stable object pool");
            timers.start(*this, first, .5);
            timers.start(*this, first, .5);
            break;
        case ResetInCallback:
            check(timers.reset(4) == Status::reset_in_callback, "callback cannot invalidate battle IDs"); break;
        default: break;
        }
    }
};
void setup(Host& host) { check(host.timers.reset(8) == Status::ok, "actual-entity reset"); }
TimerId add(Host& host, NameKey name = 1, MethodId method = Record, bool multi = false, EntityId owner = 2) {
    const auto r = host.timers.new_item_timer(host, owner, name, method, multi);
    check(bool(r), "new item timer"); return r.id;
}
void trace(const Host& host, std::initializer_list<MethodId> expected) {
    check(host.trace == std::vector<MethodId>(expected), "exact callback order");
}
void wait_and_expiry() {
    Host h; setup(h); const auto id = add(h);
    auto& timer = *h.timers.state(id);
    check(timer.stopped && timer.first_pass == 0 && timer.member_epoch == -1, "source initial countdown/epoch");
    same(timer.wait_time, 1.0, "default wait"); same(timer.left, -1.0, "default left");
    h.timers.set_wait_time(id, .1);
    same(timer.wait_time, numeric::f32_d(.1), "set_wait_time stores f32");
    same(timer.left, -1.0, "set_wait_time does not start or rewrite left");
    h.timers.set_wait_time(id, 0); h.timers.set_wait_time(id, -2);
    same(timer.wait_time, numeric::f32_d(.1), "nonpositive wait ignored");
    h.timers.start(h, id, .25); check(timer.first_pass == 1, "out-of-pass start eligible next epoch");
    h.timers.tick(h, id, .25); same(timer.left, .25, "creation epoch skipped");
    h.ctx = {1, true, 0}; h.timers.tick(h, id, .25);
    same(timer.left, 0.0, "exact zero retained");
    check(!timer.stopped && Runtime::is_stopped(timer), "readback stopped differs from internal active flag at zero");
    trace(h, {});
    h.timers.tick(h, id, .125); trace(h, {Record});
    check(timer.stopped && timer.member_epoch == 1 && timer.fire_count == 1, "negative expiry stops before emit");
    same(timer.left, -1.0, "one-shot left sentinel");
    h.timers.start(h, id); check(timer.first_pass == 1, "same-pass member restart remains eligible");
    same(timer.left, .25, "default -1 retains previous wait");
    h.timers.stop(h, id); h.timers.start_null(h, id);
    same(timer.left, .25, "explicit null retains wait on stopped timer");
    h.ctx = {2, false, .2}; h.timers.stop(h, id); h.timers.start(h, id, 0);
    check(timer.first_pass == 3, "stop outside timer pass loses membership");
    same(timer.wait_time, .25, "zero start retains wait");
    timer.left = std::ldexp(1.0, -151);
    check(Runtime::is_stopped(timer), "positive double underflows f32 readback");
    same(Runtime::get_time_left(timer), 0.0, "readback uses f32");
}
void membership_and_periodic() {
    Host h; setup(h); h.first = add(h, 1, RestartOther); h.other = add(h, 2);
    h.timers.start(h, h.first, .125); h.timers.start(h, h.other, 2);
    h.ctx = {1, true, 0}; h.timers.tick_owner(h, 2, .25);
    trace(h, {RestartOther}); same(h.timers.state(h.other)->left, 0.0, "eligible stop/start other ticked this same pass");
    check(h.timers.state(h.other)->first_pass == 1, "stop captured existing membership");
    Host fresh; setup(fresh); fresh.first = add(fresh, 1, StartOther); fresh.other = add(fresh, 2);
    fresh.timers.start(fresh, fresh.first, .125); fresh.ctx = {1, true, 0};
    fresh.timers.tick_owner(fresh, 2, .25);
    same(fresh.timers.state(fresh.other)->left, .25, "first start mid-pass waits next epoch");
    Host periodic; setup(periodic); const auto p = add(periodic);
    periodic.timers.state(p)->one_shot = false; periodic.timers.start(periodic, p, .25);
    periodic.ctx = {1, true, 0}; periodic.timers.tick(periodic, p, 1.0);
    trace(periodic, {Record}); same(periodic.timers.state(p)->left, -.5, "periodic adds wait once without catch-up");
    check(!periodic.timers.state(p)->stopped, "periodic stays internally active");
    const auto detached = periodic.timers.create(no_entity, 3, no_callback, false, false);
    check(bool(detached), "owner/context null standalone Timer");
    periodic.timers.start(periodic, detached.id, .25); periodic.ctx = {-5, false, 5};
    periodic.timers.tick(periodic, detached.id, .5);
    check(periodic.timers.state(detached.id)->fire_count == 1, "no-context Timer has no epoch guard/no owner callback");
}
void multi_fifo() {
    Host h; setup(h); const auto id = add(h, 1, Record, true);
    auto& timer = *h.timers.state(id);
    h.timers.start(h, id, .125); h.timers.start(h, id, .05);
    check(timer.pending() == 1 && !Runtime::is_finished(timer), "running multi queues raw duration");
    same(timer.wait_time, .125, "queued duration does not change wait");
    h.ctx = {1, true, 0}; h.timers.tick(h, id, .25);
    trace(h, {Record, Record}); check(timer.pending() == 0 && timer.fire_count == 2, ".05 equality immediately emits");
    check(Runtime::is_finished(timer), "isFinished means queue empty");
    Host later; setup(later); const auto next = add(later, 1, Record, true);
    const F64 just_later = std::nextafter(.05, 1.0);
    later.timers.start(later, next, .125); later.timers.start(later, next, just_later);
    later.ctx = {1, true, 0}; later.timers.tick(later, next, .25);
    trace(later, {Record}); same(later.timers.state(next)->wait_time, numeric::f32_d(just_later), ">.05 restarts through f32 setter");
    check(!later.timers.state(next)->stopped && later.timers.state(next)->first_pass == 1, "multi timeout preserves membership when restarting");
    Host optional; setup(optional); const auto n = add(optional, 1, Record, true);
    optional.timers.start(optional, n, .125); optional.timers.start_null(optional, n);
    check(!optional.timers.state(n)->timestamps[0].has_value(), "running start(null) keeps Null, not numeric zero");
    optional.ctx = {1, true, 10}; optional.timers.tick(optional, n, .25);
    trace(optional, {Record, Record});
    Host zero; setup(zero); const auto z = add(zero, 1, Record, true);
    zero.timers.start(zero, z, .25); zero.timers.state(z)->left = 0;
    zero.timers.start(zero, z, .5);
    check(zero.timers.state(z)->pending() == 0, "multi uses is_stopped readback, not internal stopped bit");
    same(zero.timers.state(z)->left, .5, "active exact-zero multi restarts countdown");
}
void callback_queue_mutation() {
    Host clear; setup(clear); clear.first = add(clear, 1, ClearQueue, true);
    clear.timers.start(clear, clear.first, .125); clear.timers.start(clear, clear.first, .02); clear.timers.start(clear, clear.first, .04);
    clear.ctx = {1, true, 0}; clear.timers.tick(clear, clear.first, .25);
    trace(clear, {ClearQueue}); check(clear.timers.state(clear.first)->pending() == 0, "live queue clear stops draining immediately");
    Host restart; setup(restart); restart.first = add(restart, 1, RestartSelf, true);
    restart.timers.start(restart, restart.first, .125); restart.timers.start(restart, restart.first, .4);
    restart.ctx = {1, true, 0}; restart.timers.tick(restart, restart.first, .25);
    trace(restart, {RestartSelf}); same(restart.timers.state(restart.first)->left, .75, "callback restarted countdown not overwritten by FIFO start");
    check(restart.timers.state(restart.first)->pending() == 1, "FIFO restart is itself enqueued on now-running multi");
    same(*restart.timers.state(restart.first)->timestamps[0], .4, "FIFO restart preserves absolute timestamp arithmetic");
    Host append; setup(append); append.first = add(append, 1, RestartAndQueue, true);
    append.timers.start(append, append.first, .125);
    append.ctx = {1, true, 0}; append.timers.tick(append, append.first, .25);
    trace(append, {RestartAndQueue, RestartAndQueue});
    check(append.timers.state(append.first)->pending() == 0, "callback-appended due head seen, next callback clears live remainder");
    Host grow; setup(grow); grow.first = add(grow, 1, GrowPool, true);
    grow.timers.start(grow, grow.first, .125); grow.ctx = {1, true, 0};
    grow.timers.tick(grow, grow.first, .25);
    check(grow.timers.object_count() == 1001, "callback grew object pool");
    check(grow.timers.state(grow.first)->fire_count == 1 && grow.timers.state(grow.first)->pending() == 1,
          "retained Timer identity survives object pool reallocation and live queue processing");
}
void replacement_and_owner_list() {
    Host h; setup(h); const auto old = add(h, 1, Record, true); const auto b = add(h, 2);
    h.timers.start(h, old, .125); h.timers.start(h, old, .4);
    h.ctx = {1, true, 0}; const auto replacement = add(h, 1, Record, true);
    check(replacement != old && h.timers.get_timer(2, 1) == replacement, "replacement creates new identity/mapping");
    check(h.timers.owner_list(2)->size() == 2 && (*h.timers.owner_list(2))[0] == b && (*h.timers.owner_list(2))[1] == replacement,
          "replacement erases first match then appends");
    check(h.timers.state(old)->stopped && h.timers.state(old)->pending() == 0, "old alias stopped/cleared but retained");
    h.timers.start(h, old, .125); h.timers.tick(h, old, .25);
    check(h.timers.state(old)->fire_count == 1, "old alias remains operational outside live owner list");
    check(h.timers.get_timer(2, 77) == no_timer && h.timers.status() == Status::ok, "missing timer lookup is ordinary Null");
    Host self; setup(self); self.first = add(self, 1, ReplaceSelf); self.other = add(self, 2);
    self.timers.start(self, self.first, .125); self.timers.start(self, self.other, .125);
    self.ctx = {1, true, 0}; self.timers.tick_owner(self, 2, .25);
    trace(self, {ReplaceSelf}); same(self.timers.state(self.other)->left, .125, "removing current shifts next before cursor, so next is skipped");
    Host next; setup(next); next.first = add(next, 1, ReplaceOther); next.other = add(next, 2); const auto third = add(next, 3);
    next.timers.start(next, next.first, .125); next.timers.start(next, next.other, .125); next.timers.start(next, third, .125);
    next.ctx = {1, true, 0}; next.timers.tick_owner(next, 2, .25);
    trace(next, {ReplaceOther, Record});
    check(next.timers.state(next.other)->fire_count == 0 && next.timers.state(third)->fire_count == 1,
          "next removal uses live owner slots, not timer snapshot");
    Host append; setup(append); append.first = add(append, 1, Append);
    append.timers.start(append, append.first, .125); append.ctx = {1, true, 0}; append.timers.tick_owner(append, 2, .25);
    trace(append, {Append}); same(append.timers.state(append.created)->left, .25, "appended eligible object lies outside captured length");
}
void reset_and_errors() {
    Host h; setup(h);
    for (unsigned i = 0; i < 100; ++i) add(h, NameKey(i));
    const auto capacity = h.timers.retained_object_capacity();
    check(h.timers.reset(3) == Status::ok && h.timers.object_count() == 0, "reset shrinks actual live prefix");
    check(h.timers.retained_object_capacity() == capacity && h.timers.owner_count() == 3, "workspace retained without max-capacity reset");
    const auto id = add(h); check(id == 0 && h.timers.state(id)->fire_count == 0, "new battle IDs/state reinitialized on actual creation");
    check(h.timers.owner_list(2)->size() == 1, "no previous owner-list residue");
    check(h.timers.reset(std::size_t(no_entity) + 1) == Status::capacity, "invalid reset returns its own capacity rejection");
    check(h.timers.status() == Status::ok && h.timers.object_count() == 1 && h.timers.owner_count() == 3,
          "failed capacity validation preserves prior healthy domain and actual prefixes");
    check(h.timers.get_timer(2, 1) == id && h.timers.state(id)->left == -1.0,
          "failed capacity reset preserves old object and owner mapping");
    check(h.timers.reset(11) == Status::ok && h.timers.owner_list(10)->empty(), "grow after shrink has clean owner lists");
    check(h.timers.start(h, -1, .1) == Status::invalid_timer, "invalid alias explicit failure");
    check(h.timers.reset(4) == Status::ok, "new battle clears error");
    const auto retained = add(h);
    check(!h.timers.new_item_timer(h, no_entity, 1, Record), "newItemTimer rejects absent owner");
    check(h.timers.status() == Status::invalid_owner, "owner error remains explicit");
    check(h.timers.reset(std::size_t(no_entity) + 1) == Status::capacity, "entity bound rejects without truncation");
    check(h.timers.status() == Status::invalid_owner && h.timers.object_count() == 1 &&
          h.timers.state(retained) && h.timers.owner_list(2)->size() == 1,
          "failed reset preserves prior sticky error and live data rather than masking either");
    check(h.timers.reset(4) == Status::ok, "recover via explicit battle reset");
    h.first = add(h, 1, ResetInCallback); h.timers.start(h, h.first, .125); h.ctx = {1, true, 0};
    check(h.timers.tick(h, h.first, .25) == Status::reset_in_callback, "callback invalidation fails closed");
}
} // namespace
int main() {
    wait_and_expiry(); membership_and_periodic(); multi_fifo(); callback_queue_mutation();
    replacement_and_owner_list(); reset_and_errors();
    std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"frozen3539 epoch timer multi FIFO replacement semantics\","
                "\"actual_dll_differential\":false}\n", checks);
}
