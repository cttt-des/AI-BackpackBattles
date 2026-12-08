#pragma once
// Diagnostic scalar projection, ABI-compatible with stage0/oracle_snapshot.hpp.
// This observes the fixed public engine-wrapper contract, not arbitrary mutable
// production objects. No RNG draw, callback, getter, FP arithmetic or Gd type.
// All captures must run on the native caller thread, before the next run.
#include "core_runtime.hpp"
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <immintrin.h>
#include <type_traits>

namespace static_v1::observation {

inline constexpr std::uint32_t abi_version = 1;
// One actual record per source hook; no per-tick history or unused-tail reset.
inline constexpr std::uint32_t capacity = 6;

enum Phase : std::uint32_t {
    post_assembly = 1,
    post_replay_injection = 2,
    post_prepare = 3,
    post_activate = 4,
    post_tick_loop = 5,
    post_result = 6,
};
enum Status : std::uint32_t {
    invalid_rng = 1u,
    unsupported_scalar = 2u,
    duplicate_phase = 4u,
    capacity_exceeded = 8u,
    observer_changed_mxcsr = 16u,
    reentered_run = 32u,
};

// These are the frozen GdVal::Kind numbers, not tags stored in the typed state.
// versions/1.1.10/gd_rt.hpp:222-236. Every projected field has a fixed source
// kind under the admitted public wrapper paths documented beside capture().
enum SourceKind : std::uint32_t {
    source_null = 0, source_bool = 1, source_int = 2,
    source_float = 3, source_vec2 = 4, source_rng = 13,
};
struct Scalar {
    std::uint32_t kind;
    std::uint32_t valid;
    std::uint64_t payload[2];
};
struct Rng {
    std::uint32_t valid;
    std::uint32_t kind;
    std::uint64_t pcg_state;
    std::uint64_t pcg_inc;
    std::uint64_t current_seed;
    std::uint64_t inc;
    std::uint32_t randomized;
    std::uint32_t reserved;
};
struct Snapshot {
    std::uint32_t version;
    std::uint32_t byte_size;
    std::uint32_t phase;
    std::uint32_t ordinal;
    std::uint64_t run_id;
    std::int64_t tick_index;
    std::uint32_t mxcsr_entry;
    std::uint32_t mxcsr_before;
    std::uint32_t mxcsr_after;
    std::uint32_t status;
    Rng core_rng;
    Rng math_rng;
    Scalar ctx_time;
    Scalar ctx_combat_time;
    Scalar frame_counter;
    Scalar combat_time;
    Scalar activate_countdown;
    Scalar activated;
    Scalar fight_ended;
    Scalar ctx_fight_ended;
    Scalar pending_deferred;
    Scalar result;
    Scalar timed_out;
    Scalar fatigue_counter;
    Scalar draw_seq;
    Scalar global_chain_open;
};

static_assert(sizeof(Scalar) == 24 && alignof(Scalar) == 8);
static_assert(sizeof(Rng) == 48 && alignof(Rng) == 8);
static_assert(sizeof(Snapshot) == 480 && alignof(Snapshot) == 8);
static_assert(offsetof(Scalar, kind) == 0 && offsetof(Scalar, valid) == 4 &&
              offsetof(Scalar, payload) == 8);
static_assert(offsetof(Rng, valid) == 0 && offsetof(Rng, kind) == 4 &&
              offsetof(Rng, pcg_state) == 8 && offsetof(Rng, pcg_inc) == 16 &&
              offsetof(Rng, current_seed) == 24 && offsetof(Rng, inc) == 32 &&
              offsetof(Rng, randomized) == 40 && offsetof(Rng, reserved) == 44);
#define STATIC_V1_OBSERVATION_OFFSET(member, offset) \
    static_assert(offsetof(Snapshot, member) == offset)
STATIC_V1_OBSERVATION_OFFSET(version, 0);
STATIC_V1_OBSERVATION_OFFSET(byte_size, 4);
STATIC_V1_OBSERVATION_OFFSET(phase, 8);
STATIC_V1_OBSERVATION_OFFSET(ordinal, 12);
STATIC_V1_OBSERVATION_OFFSET(run_id, 16);
STATIC_V1_OBSERVATION_OFFSET(tick_index, 24);
STATIC_V1_OBSERVATION_OFFSET(mxcsr_entry, 32);
STATIC_V1_OBSERVATION_OFFSET(mxcsr_before, 36);
STATIC_V1_OBSERVATION_OFFSET(mxcsr_after, 40);
STATIC_V1_OBSERVATION_OFFSET(status, 44);
STATIC_V1_OBSERVATION_OFFSET(core_rng, 48);
STATIC_V1_OBSERVATION_OFFSET(math_rng, 96);
STATIC_V1_OBSERVATION_OFFSET(ctx_time, 144);
STATIC_V1_OBSERVATION_OFFSET(ctx_combat_time, 168);
STATIC_V1_OBSERVATION_OFFSET(frame_counter, 192);
STATIC_V1_OBSERVATION_OFFSET(combat_time, 216);
STATIC_V1_OBSERVATION_OFFSET(activate_countdown, 240);
STATIC_V1_OBSERVATION_OFFSET(activated, 264);
STATIC_V1_OBSERVATION_OFFSET(fight_ended, 288);
STATIC_V1_OBSERVATION_OFFSET(ctx_fight_ended, 312);
STATIC_V1_OBSERVATION_OFFSET(pending_deferred, 336);
STATIC_V1_OBSERVATION_OFFSET(result, 360);
STATIC_V1_OBSERVATION_OFFSET(timed_out, 384);
STATIC_V1_OBSERVATION_OFFSET(fatigue_counter, 408);
STATIC_V1_OBSERVATION_OFFSET(draw_seq, 432);
STATIC_V1_OBSERVATION_OFFSET(global_chain_open, 456);
#undef STATIC_V1_OBSERVATION_OFFSET
static_assert(std::is_trivially_copyable_v<Scalar> && std::is_standard_layout_v<Scalar>);
static_assert(std::is_trivially_copyable_v<Rng> && std::is_standard_layout_v<Rng>);
static_assert(std::is_trivially_copyable_v<Snapshot> && std::is_standard_layout_v<Snapshot>);

struct State {
    bool enabled = false;
    bool running = false;
    std::uint32_t count = 0;
    std::uint32_t phase_mask = 0;
    std::uint32_t errors = 0;
    std::uint32_t mxcsr_entry = 0;
    std::uint64_t run_id = 0;
    std::int64_t tick_index = -1;
    const kernel::Runtime* runtime = nullptr;
    Snapshot snapshots[capacity];
};
#ifdef STATIC_V1_EXTERN_TEMPLATES
extern thread_local State state;
#else
inline thread_local State state;
#endif

inline std::uint32_t read_mxcsr() noexcept {
    asm volatile("" : : : "memory");
    const auto value = _mm_getcsr();
    asm volatile("" : : : "memory");
    return value;
}
inline void restore_mxcsr(std::uint32_t value) noexcept {
    asm volatile("" : : : "memory");
    _mm_setcsr(value);
    asm volatile("" : : : "memory");
}
inline Scalar boolean(bool value) noexcept {
    return {source_bool, 1u, {value ? 1u : 0u, 0u}};
}
inline Scalar integer(const std::int64_t& value) noexcept {
    Scalar out{source_int, 1u, {0u, 0u}};
    std::memcpy(out.payload, &value, sizeof(value));
    return out;
}
inline Scalar floating(const double& value) noexcept {
    Scalar out{source_float, 1u, {0u, 0u}};
    std::memcpy(out.payload, &value, sizeof(value));
    return out;
}
inline Rng rng(const RngStream& value) noexcept {
    return {1u, source_rng, value.pcg.state, value.pcg.inc,
            value.current_seed, value.inc, value.randomized_flag ? 1u : 0u, 0u};
}

// Public engine_wrapper.cpp never calls set_drawseq_enabled. The source default
// is Int(-1) (shard_03.cpp:1054), and bare_draw_seq only increments values >=0
// (:1295-1296). This is a proved disabled-field default, not a draw-count guess.
// If a future entry enables tracing, its owner must call unsupported() until a
// real typed draw-sequence state is maintained; this adapter cannot reconstruct
// it from PCG state. Arbitrary source setters/reflection are also outside scope.
inline void unsupported() noexcept {
    if (state.enabled && state.running) state.errors |= unsupported_scalar;
}
inline void enable(bool on) noexcept {
    const auto saved = read_mxcsr();
    state.enabled = on;
    state.running = false;
    state.count = state.phase_mask = state.errors = state.mxcsr_entry = 0;
    state.run_id = 0;
    state.tick_index = -1;
    state.runtime = nullptr;
    restore_mxcsr(saved);
}
// Call before entry validation/assembly to record the actual caller MXCSR.
// A persistent Host may be supplied immediately; on its first construction the
// no-argument form binds it on the first capture, without delaying entry CSR.
inline void begin_run(const kernel::Runtime* runtime = nullptr) noexcept {
    if (!state.enabled) return;
    const auto saved = read_mxcsr();
    const bool reentered = state.running;
    ++state.run_id;
    state.running = true;
    state.count = state.phase_mask = 0;
    state.errors = reentered ? reentered_run : 0u;
    state.mxcsr_entry = saved;
    state.tick_index = -1;
    state.runtime = runtime;
    restore_mxcsr(saved);
}
inline void begin_run(const kernel::Runtime& runtime) noexcept { begin_run(&runtime); }
inline void before_tick(std::int64_t tick) noexcept {
    if (state.enabled && state.running) state.tick_index = tick;
}

// Fixed-kind source mapping:
// CoreContext shard_07.cpp:396-400 -> Bool fight_ended, Float time/combat_time,
// Int frame_counter; context tick :905-907 preserves those kinds.
// CoreCombat shard_03.cpp:348-364 -> Int result/fatigue_counter, Float
// combat_time/countdown, Bool activated/fight_ended/pending_deferred/timed_out.
// startBattle :541-575 and activateItems :653-700 retain these kinds. Fatigue
// :895-898 is integer addition. Result enum :341 is Win0/Loss1/Draw2/RunOver3;
// the admitted wrapper's actual writes are -1/0/1 (:348,542,942,946,959).
// s.winner stores those source result numbers, unlike frame::Stop.
// CoreRng globalChainOpen starts Bool(false) (:1055); startBattle :556 opens it
// for preordered input. s.global_chain_open preserves the same field directly.
// The two ended flags are read independently; never collapse them via good().
__attribute__((noinline)) inline void capture(const kernel::Runtime& h,
        std::uint32_t phase, std::int64_t tick_index) noexcept {
    if (!state.enabled || !state.running) return;
    if (state.runtime && state.runtime != &h) {
        state.errors |= unsupported_scalar;
        return;
    }
    const auto saved = read_mxcsr();
    if (state.count >= capacity) {
        state.errors |= capacity_exceeded;
        restore_mxcsr(saved);
        return;
    }
    state.runtime = &h;
    auto& out = state.snapshots[state.count];
    out = Snapshot{}; // Only this actual 480-byte record, never the array tail.
    out.version = abi_version;
    out.byte_size = sizeof(Snapshot);
    out.phase = phase;
    out.ordinal = state.count;
    out.run_id = state.run_id;
    out.tick_index = tick_index;
    out.mxcsr_entry = state.mxcsr_entry;
    out.mxcsr_before = saved;
    out.status = state.errors;
    const auto bit = phase >= post_assembly && phase <= post_result ? 1u << (phase - 1u) : 0u;
    if (!bit || (state.phase_mask & bit)) out.status |= duplicate_phase;
    state.phase_mask |= bit;

    const auto& b = h.s;
    const auto& f = h.frames;
    out.core_rng = rng(b.rng.core);
    out.math_rng = rng(b.rng.math);
    out.ctx_time = floating(b.time);
    out.ctx_combat_time = floating(b.combat_time);
    out.frame_counter = integer(b.frame_counter);
    out.combat_time = floating(f.combat_time);
    out.activate_countdown = floating(f.activate_countdown);
    out.activated = boolean(b.activated);
    out.fight_ended = boolean(b.fight_ended);
    out.ctx_fight_ended = boolean(f.context_fight_ended);
    out.pending_deferred = boolean(f.pending_deferred);
    const std::int64_t source_result = b.winner; // Integer widening only.
    out.result = integer(source_result);
    if (source_result < -1 || source_result > 1) {
        out.result.valid = 0;
        out.status |= unsupported_scalar;
    }
    out.timed_out = boolean(f.timed_out);
    out.fatigue_counter = integer(f.fatigue_counter);
    constexpr std::int64_t disabled_draw_seq = -1;
    out.draw_seq = integer(disabled_draw_seq);
    out.global_chain_open = boolean(b.global_chain_open);

    out.mxcsr_after = read_mxcsr();
    if (out.mxcsr_after != saved) out.status |= observer_changed_mxcsr;
    state.errors |= out.status;
    ++state.count;
    restore_mxcsr(saved);
}
inline void capture(const kernel::Runtime& h, std::uint32_t phase) noexcept {
    capture(h, phase, state.tick_index);
}
// Hook only at real activate() completion, after all timer-seen rebuilds. It
// must not be substituted with start() return (which is still pre-activation).
inline void activated(const kernel::Runtime& h) noexcept {
    capture(h, post_activate, state.tick_index);
}
inline void end_run() noexcept {
    if (state.enabled) state.running = false;
}
inline std::int32_t copy(std::uint32_t index, Snapshot* out, std::uint32_t bytes) noexcept {
    if (!out || bytes != sizeof(Snapshot) || index >= state.count) return -1;
    const auto saved = read_mxcsr();
    std::memcpy(out, &state.snapshots[index], sizeof(Snapshot));
    restore_mxcsr(saved);
    return 1;
}

// Observation is deliberately limited to the original six-phase projection:
// no complete RNG call trace, BalancedRng state, event graph, or all business
// object/container state. Pair it with real 400B results and event comparisons.
} // namespace static_v1::observation
