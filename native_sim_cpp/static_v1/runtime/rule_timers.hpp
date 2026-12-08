#pragma once
#include "numeric.hpp"
#include "types.hpp"
#include <cstddef>
#include <cstdint>
#include <limits>
#include <memory>
#include <optional>
#include <vector>

// Source contract: v0.6.3/3539 frozen gen/shards/shard_06.cpp:3092-3107,
// 3200-3323 (SHA d3d436d83de7d425ef0a5182a884a90e2b5a9783a30531ad9ae5e328f43b152c),
// and shard_00.cpp:2110-2185 (SHA 1861ed466b996863cb8bceff4b51b54002ff570adde15d750a15c1d3d4cb927b).
// generation/1.1.10/gd/gd_core/CoreTimer.gd.patch (SHA
// e296683d3b9650a5c4aeeb4e9d86b549342986030d53abad3dd36d4203612683)
// replaces the repository GD's old eng/seen protocol with this epoch protocol.
// In particular expiry is STRICTLY < 0, wait_time/readback are f32, and
// rebuildSeen is empty. The unadapted repository GD is not this baseline.
//
// Host: Context timer_context() const; void dispatch_timer(EntityId,MethodId).
// dispatch_timer is the zero-argument, leaf-resolved source callback, not an
// EventBus signal or an event with a fabricated parent. Name/Method keys are
// interned at generation time. Dynamic string/reflection admission is separate.
// Item and gem traversal remains the caller's source-ordered responsibility.
namespace static_v1::rule_timers {
using TimerId = std::int32_t;
using NameKey = std::uint16_t;
inline constexpr TimerId no_timer = -1;
inline constexpr MethodId no_callback = std::numeric_limits<MethodId>::max();
struct Context {
    I64 epoch = 0;
    bool in_pass = false;
    F64 time = 0.0;
};
enum class Status : std::uint8_t { ok, invalid_owner, invalid_timer, capacity, reset_in_callback };
struct Result {
    Status status = Status::ok;
    TimerId id = no_timer;
    explicit operator bool() const noexcept { return status == Status::ok; }
};

struct Timer {
    EntityId owner = no_entity;
    NameKey name = 0;
    MethodId callback = no_callback;
    bool context_attached = true;
    bool one_shot = true;
    bool multi = false;
    bool stopped = true;
    F64 wait_time = 1.0;
    F64 left = -1.0;
    I64 first_pass = 0;
    I64 member_epoch = -1;
    I64 fire_count = 0;
    // An explicit start(null) on a running MultiTimer appends Null because
    // Float utilTime + Null is Null in frozen gd_add_slow. This narrow nullable
    // queue element is not a general numeric-tag/Variant representation.
    std::vector<std::optional<F64>> timestamps;
    std::size_t head = 0;
    std::size_t pending() const noexcept { return timestamps.size() - head; }
};

class Runtime {
    using OwnerList = std::vector<TimerId>;
    // Stable objects/list identities: callbacks may grow both pools while an
    // outer tick retains its Timer/owner list. Replaced objects keep their IDs
    // until reset, including objects reachable only through old script aliases.
    std::vector<std::unique_ptr<Timer>> objects_;
    std::vector<std::unique_ptr<OwnerList>> owners_;
    std::size_t active_objects_ = 0, active_owners_ = 0, dispatch_depth_ = 0;
    Status status_ = Status::ok;
    Status fail(Status status) noexcept {
        if (status_ == Status::ok) status_ = status;
        return status_;
    }
    Timer* checked(TimerId id) noexcept {
        if (id < 0 || std::size_t(id) >= active_objects_) { fail(Status::invalid_timer); return nullptr; }
        return objects_[std::size_t(id)].get();
    }
    bool valid_owner(EntityId owner) noexcept {
        if (owner == no_entity || std::size_t(owner) >= active_owners_) {
            fail(Status::invalid_owner); return false;
        }
        return true;
    }
    template<class Host> static Context context(Host& host, const Timer& timer) {
        return timer.context_attached ? host.timer_context() : Context{};
    }
    template<class Host> void stop_countdown(Host& host, Timer& timer) {
        const auto ctx = context(host, timer);
        timer.member_epoch = timer.context_attached && ctx.in_pass && !timer.stopped &&
            numeric::le(timer.first_pass, ctx.epoch) ? ctx.epoch : I64{-1};
        timer.stopped = true;
        timer.left = -1.0;
    }
    template<class Host> void emit_timeout(Host& host, Timer& timer) {
        ++timer.fire_count;
        if (timer.owner != no_entity && timer.callback != no_callback) {
            ++dispatch_depth_;
            host.dispatch_timer(timer.owner, timer.callback);
            --dispatch_depth_;
        }
    }
    template<class Host> Status start_value(Host& host, TimerId id, std::optional<F64> duration) {
        if (status_ != Status::ok) return status_;
        auto* timer = checked(id);
        if (!timer) return status_;
        if (timer->multi && !is_stopped(*timer)) {
            // Preserve the source addition even for 0/negative/default -1.
            timer->timestamps.push_back(duration ? std::optional<F64>{context(host, *timer).time + *duration} : std::nullopt);
            return status_;
        }
        if (duration && *duration > 0.0) timer->wait_time = numeric::f32_d(*duration);
        timer->left = timer->wait_time;
        if (timer->stopped) {
            const auto ctx = context(host, *timer);
            timer->first_pass = timer->context_attached ? ctx.epoch + I64{1} : I64{0};
            if (timer->context_attached && ctx.in_pass && timer->member_epoch == ctx.epoch)
                timer->first_pass = ctx.epoch;
        }
        timer->stopped = false;
        if constexpr (requires { host.des_dirty_entity(EntityId{}); }) {
            if (timer->owner != no_entity) host.des_dirty_entity(timer->owner);
        }
        return status_;
    }
    template<class Host> void timeout(Host& host, TimerId id, Timer& timer) {
        if (timer.one_shot) stop_countdown(host, timer);
        else timer.left += timer.wait_time; // once, not a catch-up loop
        emit_timeout(host, timer);
        if (timer.multi) {
            // Re-read the live queue after EVERY callback. stop/replacement may
            // clear it; start may append or restart the countdown. In the latter
            // case calling start below can itself enqueue rather than restart.
            while (status_ == Status::ok && timer.pending()) {
                const auto stamp = timer.timestamps[timer.head++];
                if (timer.head == timer.timestamps.size()) { timer.timestamps.clear(); timer.head = 0; }
                if (stamp) {
                    const F64 delay = *stamp - context(host, timer).time;
                    if (delay > 0.05) { start(host, id, delay); break; }
                }
                // Null - Float remains Null; gd_gt(Null,Float(.05)) is false.
                emit_timeout(host, timer);
            }
        }
    }
public:
    Runtime() = default;
    Runtime(const Runtime&) = delete;
    Runtime& operator=(const Runtime&) = delete;
    Status status() const noexcept { return status_; }
    std::size_t object_count() const noexcept { return active_objects_; }
    std::size_t owner_count() const noexcept { return active_owners_; }
    std::size_t retained_object_capacity() const noexcept { return objects_.size(); }
    // IDs have battle lifetime. Capacity validation is transactional: report
    // THIS reset's rejection and preserve all old live state/status, including
    // a prior sticky error. A successful reset begins a fresh error domain.
    // A reset attempted from inside dispatch is an operational contract error:
    // preserve live state, poison the current run, and never invalidate IDs.
    Status reset(std::size_t actual_entities) {
        if (dispatch_depth_) return fail(Status::reset_in_callback);
        if (actual_entities > std::size_t(no_entity)) return Status::capacity;
        for (std::size_t i = 0; i < active_owners_; ++i) owners_[i]->clear();
        while (owners_.size() < actual_entities) owners_.push_back(std::make_unique<OwnerList>());
        active_owners_ = actual_entities;
        active_objects_ = 0;
        status_ = Status::ok;
        return status_;
    }
    Timer* state(TimerId id) noexcept {
        return id >= 0 && std::size_t(id) < active_objects_ ? objects_[std::size_t(id)].get() : nullptr;
    }
    const Timer* state(TimerId id) const noexcept {
        return id >= 0 && std::size_t(id) < active_objects_ ? objects_[std::size_t(id)].get() : nullptr;
    }
    const OwnerList* owner_list(EntityId owner) const noexcept {
        return owner != no_entity && std::size_t(owner) < active_owners_ ? owners_[owner].get() : nullptr;
    }
    Result create(EntityId owner, NameKey name, MethodId callback, bool multi = false, bool attached = true) {
        if (status_ != Status::ok) return {status_, no_timer};
        if (owner != no_entity && !valid_owner(owner)) return {status_, no_timer};
        if (active_objects_ >= std::size_t(std::numeric_limits<TimerId>::max()))
            return {fail(Status::capacity), no_timer};
        if (active_objects_ == objects_.size()) objects_.push_back(std::make_unique<Timer>());
        auto& timer = *objects_[active_objects_];
        // Reinitialize the actual created prefix only; retain queue allocation.
        timer.owner = owner; timer.name = name; timer.callback = callback;
        timer.context_attached = attached; timer.one_shot = true; timer.multi = multi;
        timer.stopped = true; timer.wait_time = 1.0; timer.left = -1.0;
        timer.first_pass = 0; timer.member_epoch = -1; timer.fire_count = 0;
        timer.timestamps.clear(); timer.head = 0;
        return {Status::ok, static_cast<TimerId>(active_objects_++)};
    }
    template<class Host> Result new_item_timer(Host& host, EntityId owner, NameKey name, MethodId callback, bool multi = false) {
        if (status_ != Status::ok || !valid_owner(owner)) return {status_, no_timer};
        auto& list = *owners_[owner];
        const auto length = list.size();
        for (std::size_t i = 0; i < length; ++i) {
            if (objects_[std::size_t(list[i])]->name == name) {
                stop(host, list[i]);
                list.erase(list.begin() + static_cast<std::ptrdiff_t>(i));
                break;
            }
        }
        const auto result = create(owner, name, callback, multi);
        if (result) list.push_back(result.id);
        return result;
    }
    TimerId get_timer(EntityId owner, NameKey name) {
        if (status_ != Status::ok || !valid_owner(owner)) return no_timer;
        for (const auto id : *owners_[owner]) if (objects_[std::size_t(id)]->name == name) return id;
        return no_timer;
    }
    static F64 get_time_left(const Timer& timer) noexcept {
        // gd_max(0.0,left) uses af>bf?af:bf, then float32 readback.
        return numeric::f32_d(0.0 > timer.left ? 0.0 : timer.left);
    }
    static bool is_stopped(const Timer& timer) noexcept { return get_time_left(timer) <= 0.0; }
    static bool is_finished(const Timer& timer) noexcept { return timer.pending() == 0; }
    Status set_wait_time(TimerId id, F64 duration) {
        if (status_ != Status::ok) return status_;
        if (auto* timer = checked(id); timer && duration > 0.0) timer->wait_time = numeric::f32_d(duration);
        return status_;
    }
    template<class Host> Status start(Host& host, TimerId id, F64 duration = -1.0) { return start_value(host, id, duration); }
    template<class Host> Status start_null(Host& host, TimerId id) { return start_value(host, id, std::nullopt); }
    template<class Host> Status stop(Host& host, TimerId id) {
        if (status_ != Status::ok) return status_;
        if (auto* timer = checked(id)) {
            timer->timestamps.clear(); timer->head = 0;
            stop_countdown(host, *timer);
            if constexpr (requires { host.des_dirty_entity(EntityId{}); }) {
                if (timer->owner != no_entity) host.des_dirty_entity(timer->owner);
            }
        }
        return status_;
    }
    template<class Host> Status tick(Host& host, TimerId id, F64 delta) {
        if (status_ != Status::ok) return status_;
        auto* timer = checked(id);
        if (!timer) return status_;
        if (timer->stopped || (timer->context_attached && numeric::lt(context(host, *timer).epoch, timer->first_pass))) return status_;
        timer->left -= delta;
        if (timer->left < 0.0) timeout(host, id, *timer);
        return status_;
    }
    template<class Host> Status tick_owner(Host& host, EntityId owner, F64 delta) {
        if (status_ != Status::ok || !valid_owner(owner)) return status_;
        auto& list = *owners_[owner];
        const auto length = list.size();
        for (std::size_t index = 0; index < length && status_ == Status::ok; ++index) {
            // newItemTimer removes one and appends one, so captured length is
            // preserved on replacement. New names append beyond this bound.
            const auto id = list[index];
            tick(host, id, delta);
        }
        return status_;
    }
    void advance_active(F64 dt) noexcept {
        for (std::size_t i = 0; i < active_objects_; ++i) {
            auto& timer = *objects_[i];
            if (!timer.stopped) timer.left -= dt;
        }
    }
    template<class Host> Status fire_due(Host& host, TimerId id) {
        if (status_ != Status::ok) return status_;
        auto* timer = checked(id);
        if (!timer) return status_;
        if (!timer->stopped) timeout(host, id, *timer);
        return status_;
    }
    static void rebuild_seen() noexcept {} // frozen fn_rebuildSeen is empty
};
} // namespace static_v1::rule_timers
