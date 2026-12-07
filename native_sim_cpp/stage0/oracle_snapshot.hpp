#pragma once
// Diagnostic-only observer, copied beside gd_rt.hpp in a managed source tree.
// No RNG draw, getter/callback, floating-point conversion, formatting or arena allocation.
#include "gd_rt.hpp"
#include "gen/hdrs/Gd__gd_core__CoreContext.hpp"
#include "gen/hdrs/Gd__gd_core__CoreCombat.hpp"
#include "gen/hdrs/Gd__gd_core__CoreRng.hpp"
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <immintrin.h>
#include <type_traits>

namespace gd::stage0_oracle {

constexpr uint32_t abi_version = 1;
constexpr uint32_t capacity = 16;

enum Phase : uint32_t {
    post_assembly = 1,
    post_replay_injection = 2,
    post_prepare = 3,
    post_activate = 4,
    post_tick_loop = 5,
    post_result = 6,
};

enum Status : uint32_t {
    invalid_rng = 1u,
    unsupported_scalar = 2u,
    duplicate_phase = 4u,
    capacity_exceeded = 8u,
    observer_changed_mxcsr = 16u,
    reentered_run = 32u,
};

struct Scalar {
    uint32_t kind;
    uint32_t valid;
    uint64_t payload[2];
};

struct Rng {
    uint32_t valid;
    uint32_t kind;
    uint64_t pcg_state;
    uint64_t pcg_inc;
    uint64_t current_seed;
    uint64_t inc;
    uint32_t randomized;
    uint32_t reserved;
};

struct Snapshot {
    uint32_t version;
    uint32_t byte_size;
    uint32_t phase;
    uint32_t ordinal;
    uint64_t run_id;
    int64_t tick_index;
    uint32_t mxcsr_entry;
    uint32_t mxcsr_before;
    uint32_t mxcsr_after;
    uint32_t status;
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

static_assert(sizeof(Scalar) == 24 && sizeof(Rng) == 48);
static_assert(sizeof(Snapshot) == 480 && alignof(Snapshot) == 8);
static_assert(offsetof(Snapshot, core_rng) == 48 && offsetof(Snapshot, ctx_time) == 144);
static_assert(std::is_trivially_copyable_v<Snapshot>);

struct State {
    bool enabled = false;
    bool running = false;
    uint32_t count = 0;
    uint32_t phase_mask = 0;
    uint32_t errors = 0;
    uint32_t mxcsr_entry = 0;
    uint64_t run_id = 0;
    int64_t tick_index = -1;
    const BattleCtx* battle = nullptr;
    const Gd__gd_core__CoreContext* context = nullptr;
    const Gd__gd_core__CoreCombat* combat = nullptr;
    Snapshot snapshots[capacity]{};
};

// A single inline TLS instance is shared across the wrapper and generated shard.
inline thread_local State state;

inline uint32_t read_mxcsr() {
    asm volatile("" : : : "memory");
    const auto value = _mm_getcsr();
    asm volatile("" : : : "memory");
    return value;
}

inline void restore_mxcsr(uint32_t value) {
    asm volatile("" : : : "memory");
    _mm_setcsr(value);
    asm volatile("" : : : "memory");
}

inline Scalar scalar(const GdVal& value, uint32_t& status) {
    Scalar out{};
    out.kind = static_cast<uint32_t>(value.kind);
    out.valid = 1;
    switch (value.kind) {
        case GdVal::Kind::Null: break;
        case GdVal::Kind::Bool: out.payload[0] = value.b ? 1u : 0u; break;
        case GdVal::Kind::Int: std::memcpy(out.payload, &value.i, sizeof(value.i)); break;
        case GdVal::Kind::Float: std::memcpy(out.payload, &value.f, sizeof(value.f)); break;
        case GdVal::Kind::Vec2: std::memcpy(out.payload, &value.v2, sizeof(value.v2)); break;
        default: out.valid = 0; status |= unsupported_scalar; break;
    }
    return out;
}

inline Rng rng(const GdRng* value, uint32_t kind, uint32_t& status) {
    Rng out{};
    out.kind = kind;
    if (!value) { status |= invalid_rng; return out; }
    out.valid = 1;
    out.pcg_state = value->pcg.state;
    out.pcg_inc = value->pcg.inc;
    out.current_seed = value->current_seed;
    out.inc = value->inc;
    out.randomized = value->randomized_flag ? 1u : 0u;
    return out;
}

inline void enable(bool on) {
    const auto saved = read_mxcsr();
    state = State{};
    state.enabled = on;
    restore_mxcsr(saved);
}

inline void begin_run(const BattleCtx& battle) {
    if (!state.enabled) return;
    const auto saved = read_mxcsr();
    const bool reentered = state.running;
    const uint64_t next = state.run_id + 1;
    state = State{};
    state.enabled = true;
    state.running = true;
    state.battle = &battle;
    state.run_id = next;
    state.mxcsr_entry = saved;
    if (reentered) state.errors |= reentered_run;
    restore_mxcsr(saved);
}

inline void before_tick(int64_t tick) {
    if (state.enabled && state.running) state.tick_index = tick;
}

// The wrapper constructs exact CoreContext/CoreCombat/CoreRng objects. These are
// direct field reads from that run, not reflective getters that could call user code.
__attribute__((noinline)) inline void capture(BattleCtx& battle,
        const Gd__gd_core__CoreContext* context, const Gd__gd_core__CoreCombat* combat,
        uint32_t phase, int64_t tick_index) {
    if (!state.enabled || !state.running || state.battle != &battle) return;
    const auto saved = read_mxcsr();
    if (state.count >= capacity) {
        state.errors |= capacity_exceeded;
        restore_mxcsr(saved);
        return;
    }
    auto& out = state.snapshots[state.count];
    out = Snapshot{};
    out.version = abi_version;
    out.byte_size = sizeof(Snapshot);
    out.phase = phase;
    out.ordinal = state.count;
    out.run_id = state.run_id;
    out.tick_index = tick_index;
    out.mxcsr_entry = state.mxcsr_entry;
    out.mxcsr_before = saved;
    out.status = state.errors;
    const uint32_t bit = phase >= post_assembly && phase <= post_result ? 1u << (phase - 1) : 0u;
    if (!bit || state.phase_mask & bit) out.status |= duplicate_phase;
    state.phase_mask |= bit;
    state.context = context;
    state.combat = combat;
    const Gd__gd_core__CoreRng* core = nullptr;
    const GdRng* stream = nullptr;
    uint32_t kind = 0;
    if (context && context->f_rng.kind == GdVal::Kind::Obj && context->f_rng.obj) {
        core = static_cast<const Gd__gd_core__CoreRng*>(context->f_rng.obj);
        kind = static_cast<uint32_t>(core->f_rng.kind);
        if (core->f_rng.kind == GdVal::Kind::Rng) stream = core->f_rng.rng;
    }
    out.core_rng = rng(stream, kind, out.status);
    out.math_rng = rng(&battle.math_rng, static_cast<uint32_t>(GdVal::Kind::Rng), out.status);
    if (context && combat) {
        out.ctx_time = scalar(context->f_time, out.status);
        out.ctx_combat_time = scalar(context->f_combat_time, out.status);
        out.frame_counter = scalar(context->f_frame_counter, out.status);
        out.combat_time = scalar(combat->f_combat_time, out.status);
        out.activate_countdown = scalar(combat->f__activate_countdown, out.status);
        out.activated = scalar(combat->f_activated, out.status);
        out.fight_ended = scalar(combat->f_fight_ended, out.status);
        out.ctx_fight_ended = scalar(context->f_fight_ended, out.status);
        out.pending_deferred = scalar(combat->f__pending_deferred, out.status);
        out.result = scalar(combat->f_result, out.status);
        out.timed_out = scalar(combat->f_timed_out, out.status);
        out.fatigue_counter = scalar(combat->f_fatigue_counter, out.status);
    } else out.status |= unsupported_scalar;
    if (core) {
        out.draw_seq = scalar(core->f_draw_seq, out.status);
        out.global_chain_open = scalar(core->f_globalChainOpen, out.status);
    }
    out.mxcsr_after = read_mxcsr();
    if (out.mxcsr_after != saved) out.status |= observer_changed_mxcsr;
    state.errors |= out.status;
    ++state.count;
    restore_mxcsr(saved);
}

inline void activated(BattleCtx& battle, const Gd__gd_core__CoreCombat* combat) {
    if (!state.enabled || !state.running || state.battle != &battle || state.combat != combat) return;
    capture(battle, state.context, combat, post_activate, state.tick_index);
}

inline void end_run() {
    if (state.enabled) state.running = false;
}

inline int32_t copy(uint32_t index, Snapshot* out, uint32_t bytes) {
    if (!out || bytes != sizeof(Snapshot) || index >= state.count) return -1;
    const auto saved = read_mxcsr();
    std::memcpy(out, &state.snapshots[index], sizeof(Snapshot));
    restore_mxcsr(saved);
    return 1;
}

} // namespace gd::stage0_oracle
