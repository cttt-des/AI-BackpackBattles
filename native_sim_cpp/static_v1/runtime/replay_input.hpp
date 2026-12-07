#pragma once
// Cold public-replay ABI adapter. No production object/Variant types and no RNG
// draws live here. The caller must install the resulting config AFTER assembly;
// applying its visual modes before ready would change the production draw chain.
// ABI authority: versions/1.1.10/engine_wrapper.cpp:584-613,1073-1079,
// 1259-1331,1510-1616; matching ctypes: backpack_native/sim.py:72-113,663-746.
// Only the active prefixes are copied. ReplayConfig's unused fixed-array tails
// remain untouched, including when a caller reuses its conversion scratch.
#include "abi.hpp"
#include "startup_runtime.hpp"
#include <bit>
#include <cstddef>
#include <cstdint>
#include <initializer_list>
#include <limits>
#include <new>
#include <span>
#include <stdexcept>
#include <type_traits>
#include <vector>

namespace static_v1::replay_input {

struct PackedFlicker {
    double position, speed, length, min_dist, max_dist, min_speed, max_speed;
    std::int32_t playing, attachment, loop, n_pending;
    const double* pending;
};
struct ReplayInitial {
    std::int32_t has_activation_state;
    std::uint64_t activation_state;
    double player_idle_left, opponent_idle_left;
    std::int32_t n_flickers;
    const PackedFlicker* flickers;
};
struct PackedReplayBuff { std::int32_t side, type, current, permanent; };
struct ReplayBuffState { std::int32_t count; const PackedReplayBuff* rows; };
struct ReplayEngineRng {
    std::int64_t prepare_seed, activate_seed;
    std::int32_t prepare_offset, activate_offset, label_mode;
};
struct ReplayHostDraw {
    std::int32_t tick, phase;
    std::uint64_t before, after;
};
using RawPackedFlicker = PackedFlicker;
using RawReplayInitial = ReplayInitial;
using RawPackedReplayBuff = PackedReplayBuff;
using RawReplayBuffState = ReplayBuffState;
using RawReplayEngineRng = ReplayEngineRng;
using RawReplayHostDraw = ReplayHostDraw;

// engine_wrapper.cpp:1088-1105 has one operation, not a variable draw opcode:
// core/util.randf_range(10.0,30.0), checked against before/after PCG state.
// Phase only selects the exact call site. The math stream is untouched.
enum class HostPhase : std::int32_t { before_idle = 0, after_tick = 1 };
struct HostDraw {
    std::int32_t tick;
    HostPhase phase;
    std::uint64_t before, after;
};
// Cold owned input, separate from the execution cursor/invalid flag. A view is
// valid until the next successful conversion into this table. Failed conversion
// leaves it unchanged. No maximum-sized table is cleared or constructed.
struct HostDrawTable {
    std::vector<HostDraw> rows;
    std::span<const HostDraw> view() const noexcept { return rows; }
};
static_assert(std::is_trivial_v<HostDraw> && std::is_standard_layout_v<HostDraw>);
static_assert(sizeof(HostDraw) == sizeof(ReplayHostDraw));

static_assert(sizeof(void*) == 8, "The frozen public replay ABI is Win64");
static_assert(sizeof(PackedFlicker) == 80 && alignof(PackedFlicker) == 8);
static_assert(sizeof(ReplayInitial) == 48 && alignof(ReplayInitial) == 8);
static_assert(sizeof(PackedReplayBuff) == 16 && alignof(PackedReplayBuff) == 4);
static_assert(sizeof(ReplayBuffState) == 16 && alignof(ReplayBuffState) == 8);
static_assert(sizeof(ReplayEngineRng) == 32 && alignof(ReplayEngineRng) == 8);
static_assert(sizeof(ReplayHostDraw) == 24 && alignof(ReplayHostDraw) == 8);
#define STATIC_V1_REPLAY_OFFSET(type, member, byte) static_assert(offsetof(type, member) == byte)
STATIC_V1_REPLAY_OFFSET(PackedFlicker, position, 0);
STATIC_V1_REPLAY_OFFSET(PackedFlicker, speed, 8);
STATIC_V1_REPLAY_OFFSET(PackedFlicker, length, 16);
STATIC_V1_REPLAY_OFFSET(PackedFlicker, min_dist, 24);
STATIC_V1_REPLAY_OFFSET(PackedFlicker, max_dist, 32);
STATIC_V1_REPLAY_OFFSET(PackedFlicker, min_speed, 40);
STATIC_V1_REPLAY_OFFSET(PackedFlicker, max_speed, 48);
STATIC_V1_REPLAY_OFFSET(PackedFlicker, playing, 56);
STATIC_V1_REPLAY_OFFSET(PackedFlicker, attachment, 60);
STATIC_V1_REPLAY_OFFSET(PackedFlicker, loop, 64);
STATIC_V1_REPLAY_OFFSET(PackedFlicker, n_pending, 68);
STATIC_V1_REPLAY_OFFSET(PackedFlicker, pending, 72);
STATIC_V1_REPLAY_OFFSET(ReplayInitial, has_activation_state, 0);
STATIC_V1_REPLAY_OFFSET(ReplayInitial, activation_state, 8);
STATIC_V1_REPLAY_OFFSET(ReplayInitial, player_idle_left, 16);
STATIC_V1_REPLAY_OFFSET(ReplayInitial, opponent_idle_left, 24);
STATIC_V1_REPLAY_OFFSET(ReplayInitial, n_flickers, 32);
STATIC_V1_REPLAY_OFFSET(ReplayInitial, flickers, 40);
STATIC_V1_REPLAY_OFFSET(PackedReplayBuff, side, 0);
STATIC_V1_REPLAY_OFFSET(PackedReplayBuff, type, 4);
STATIC_V1_REPLAY_OFFSET(PackedReplayBuff, current, 8);
STATIC_V1_REPLAY_OFFSET(PackedReplayBuff, permanent, 12);
STATIC_V1_REPLAY_OFFSET(ReplayBuffState, count, 0);
STATIC_V1_REPLAY_OFFSET(ReplayBuffState, rows, 8);
STATIC_V1_REPLAY_OFFSET(ReplayEngineRng, prepare_seed, 0);
STATIC_V1_REPLAY_OFFSET(ReplayEngineRng, activate_seed, 8);
STATIC_V1_REPLAY_OFFSET(ReplayEngineRng, prepare_offset, 16);
STATIC_V1_REPLAY_OFFSET(ReplayEngineRng, activate_offset, 20);
STATIC_V1_REPLAY_OFFSET(ReplayEngineRng, label_mode, 24);
STATIC_V1_REPLAY_OFFSET(ReplayHostDraw, tick, 0);
STATIC_V1_REPLAY_OFFSET(ReplayHostDraw, phase, 4);
STATIC_V1_REPLAY_OFFSET(ReplayHostDraw, before, 8);
STATIC_V1_REPLAY_OFFSET(ReplayHostDraw, after, 16);
#undef STATIC_V1_REPLAY_OFFSET
template<class T> inline constexpr bool raw_layout =
    std::is_trivial_v<T> && std::is_standard_layout_v<T>;
static_assert(raw_layout<PackedFlicker> && raw_layout<ReplayInitial> &&
    raw_layout<PackedReplayBuff> && raw_layout<ReplayBuffState> &&
    raw_layout<ReplayEngineRng> && raw_layout<ReplayHostDraw>);
static_assert(startup::max_replay_pending <= std::numeric_limits<std::uint16_t>::max());
static_assert(startup::max_replay_flickers <= std::numeric_limits<std::uint16_t>::max());
static_assert(startup::max_buff_rows <= std::numeric_limits<std::uint16_t>::max());

enum class Entry : std::uint8_t {
    Plain, ReplayV2, BuffState, EngineRng, SceneDelays, NativeClock, HostPhases
};
struct Request {
    Entry entry = Entry::Plain;
    const ReplayInitial* initial = nullptr;
    const ReplayBuffState* buffs = nullptr;
    const ReplayEngineRng* engine = nullptr;
    std::int32_t scene_delays = 0;
    double util_time = 0.0;
    const ReplayHostDraw* host_draws = nullptr;
    std::int32_t host_draw_count = 0;
};
struct ModeFlags {
    bool replay = false;
    // native_frame_rng follows engine_initial presence, even on NativeClock.
    // The entry name alone does NOT enable this production context flag.
    bool native_frame_rng = false;
    bool scene_delays = false;
    bool native_clock = false;
    bool host_phases = false;
};
enum class Error : std::uint8_t {
    ok, invalid_entry, missing_initial, unexpected_argument, missing_buffs,
    missing_engine, negative_count, null_flickers, null_pending, null_buffs,
    flicker_capacity, pending_capacity, buff_capacity, non_finite,
    engine_domain, buff_domain, permanent_domain, pending_order_domain,
    unsupported_host_draws, null_host_draws, host_draw_domain, host_draw_capacity
};
struct Result {
    Error error = Error::ok;
    ModeFlags modes{};
    std::int32_t flicker = -1, pending = -1;
    std::int32_t host_draw = -1;
    explicit constexpr operator bool() const noexcept { return error == Error::ok; }
};
inline Result fail(Error error, std::int32_t flicker = -1,
                   std::int32_t pending = -1, std::int32_t host_draw = -1) noexcept {
    return {error, {}, flicker, pending, host_draw};
}
inline bool finite(double value) noexcept {
    // Classification does not change MXCSR flags when rejecting a NaN payload.
    return (std::bit_cast<std::uint64_t>(value) & 0x7fffffffffffffffULL) < 0x7ff0000000000000ULL;
}
inline bool order_representable(double value) noexcept {
    // The original scene ABI casts this double to int64_t (truncation). Do not
    // demand integral input, but reject the conversion's undefined domain.
    return finite(value) && value >= -0x1p63 && value < 0x1p63;
}

// Raw pointer readability/backing lifetime remains the public C ABI caller's
// responsibility. A nonzero count requires its pointer; all count arithmetic is
// bounded before access. No caller-supplied trailing arrays are inspected.
// Failure leaves both outputs unchanged. All validation/allocation precedes the
// prefix copy. The three-argument legacy bridge still rejects nonempty HostDraws
// until its caller explicitly supplies and executes the fourth output table.
inline Result convert(const Request& request, const abi::BattleOptions& options,
                      startup::ReplayConfig& out, HostDrawTable* host_out = nullptr) noexcept {
    bool accepts_buffs = false, accepts_engine = false;
    ModeFlags modes{};
    switch (request.entry) {
        case Entry::Plain:
            if (request.initial) return fail(Error::unexpected_argument);
            break;
        case Entry::ReplayV2:
            // The original replay_v2 accepts null and takes the plain replay
            // (training=false) path; later public replay entries require it.
            break;
        case Entry::BuffState:
            accepts_buffs = true;
            if (!request.buffs) return fail(Error::missing_buffs);
            break;
        case Entry::EngineRng:
            accepts_buffs = accepts_engine = true;
            if (!request.engine) return fail(Error::missing_engine);
            break;
        case Entry::SceneDelays:
            accepts_buffs = accepts_engine = true;
            modes.scene_delays = true;
            break;
        case Entry::NativeClock:
        case Entry::HostPhases:
            accepts_buffs = accepts_engine = true;
            modes.scene_delays = request.scene_delays != 0;
            modes.native_clock = true;
            modes.host_phases = request.entry == Entry::HostPhases;
            if (!finite(request.util_time)) return fail(Error::non_finite);
            if (request.util_time < 0.0) return fail(Error::unexpected_argument);
            break;
        default: return fail(Error::invalid_entry);
    }
    if (request.entry != Entry::Plain && request.entry != Entry::ReplayV2 && !request.initial)
        return fail(Error::missing_initial);
    if ((!accepts_buffs && request.buffs) || (!accepts_engine && request.engine))
        return fail(Error::unexpected_argument);
    if (request.host_draw_count < 0) return fail(Error::negative_count);
    if (request.host_draw_count) {
        if (request.entry != Entry::HostPhases) return fail(Error::unexpected_argument);
        if (!request.host_draws) return fail(Error::null_host_draws);
        if (!host_out) return fail(Error::unsupported_host_draws);
        const auto count = static_cast<std::size_t>(request.host_draw_count);
        if (count > host_out->rows.max_size()) return fail(Error::host_draw_capacity);
        std::int32_t previous_tick = -1;
        for (std::size_t n = 0; n < count; ++n) {
            const auto& row = request.host_draws[n];
            if (row.tick < 0 || row.tick < previous_tick || row.phase < 0 || row.phase > 1)
                return fail(Error::host_draw_domain, -1, -1, static_cast<std::int32_t>(n));
            previous_tick = row.tick;
        }
        // Production validates only nondecreasing ticks, not phase ordering.
        // Preserve same-tick rows verbatim: wrong live phase/state is diagnosed
        // at apply_host_draws, never sorted/repaired by input preparation.
    }
    // An empty host table is explicitly certified as no host draw work. This is
    // a supported no-op envelope, not a claim that the old host_phases export
    // (which requires count>0) accepts that same empty call.
    if (request.host_draws && request.entry != Entry::HostPhases)
        return fail(Error::unexpected_argument);
    modes.replay = request.initial != nullptr;
    modes.native_frame_rng = modes.replay && request.engine != nullptr;

    std::size_t flicker_count = 0, pending_count = 0, buff_count = 0;
    if (request.initial) {
        const auto& initial = *request.initial;
        if (!finite(initial.player_idle_left) || !finite(initial.opponent_idle_left))
            return fail(Error::non_finite);
        // Every negative value means unspecified in production. Its pointer is
        // dead input; zero is a present empty list that clears existing lists.
        if (initial.n_flickers >= 0) {
            flicker_count = static_cast<std::size_t>(initial.n_flickers);
            if (flicker_count > startup::max_replay_flickers) return fail(Error::flicker_capacity);
            if (flicker_count && !initial.flickers) return fail(Error::null_flickers);
        }
        for (std::size_t n = 0; n < flicker_count; ++n) {
            const auto& f = initial.flickers[n];
            for (double value : {f.position, f.speed, f.length, f.min_dist, f.max_dist, f.min_speed, f.max_speed})
                if (!finite(value)) return fail(Error::non_finite, static_cast<std::int32_t>(n));
            if (f.n_pending < 0) return fail(Error::negative_count, static_cast<std::int32_t>(n));
            const auto count = static_cast<std::size_t>(f.n_pending);
            if (count > startup::max_replay_pending - pending_count)
                return fail(Error::pending_capacity, static_cast<std::int32_t>(n));
            if (count && !f.pending) return fail(Error::null_pending, static_cast<std::int32_t>(n));
            for (std::size_t j = 0; j < count; ++j) {
                const auto at = modes.scene_delays ? 3 * j : j;
                if (!finite(f.pending[at]))
                    return fail(Error::non_finite, static_cast<std::int32_t>(n), static_cast<std::int32_t>(j));
                if (modes.scene_delays) {
                    if (!finite(f.pending[at + 1]) || !finite(f.pending[at + 2]))
                        return fail(Error::non_finite, static_cast<std::int32_t>(n), static_cast<std::int32_t>(j));
                    if (!order_representable(f.pending[at + 1]))
                        return fail(Error::pending_order_domain, static_cast<std::int32_t>(n), static_cast<std::int32_t>(j));
                }
            }
            pending_count += count;
        }
    }
    if (request.buffs) {
        if (request.buffs->count < 0) return fail(Error::negative_count);
        buff_count = static_cast<std::size_t>(request.buffs->count);
        if (buff_count > startup::max_buff_rows) return fail(Error::buff_capacity);
        if (buff_count && !request.buffs->rows) return fail(Error::null_buffs);
        for (std::size_t n = 0; n < buff_count; ++n) {
            const auto& row = request.buffs->rows[n];
            if (row.side < 0 || row.side > 1 || row.type < 100 || row.type > 110)
                return fail(Error::buff_domain);
            // The public wrapper transports both signed32 values unchanged.
            // MAX_STACKS bounds gains,not permanent replay restoration.
            // `current` is authenticated input but is not restored to stacks.
        }
    }
    if (request.engine && (request.engine->prepare_offset < 0 || request.engine->prepare_offset >= 8192 ||
        request.engine->activate_offset < 0 || request.engine->activate_offset >= 8192 ||
        request.engine->label_mode < 0 || request.engine->label_mode > 3))
        return fail(Error::engine_domain);

    std::vector<HostDraw> host_rows;
    if (host_out) {
        try {
            host_rows.reserve(static_cast<std::size_t>(request.host_draw_count));
            for (std::int32_t n = 0; n < request.host_draw_count; ++n) {
                const auto& row = request.host_draws[n];
                host_rows.push_back({row.tick, static_cast<HostPhase>(row.phase), row.before, row.after});
            }
        } catch (const std::bad_alloc&) { return fail(Error::host_draw_capacity); }
        catch (const std::length_error&) { return fail(Error::host_draw_capacity); }
    }

    // Small header reset only. Do not `out={}`: this is a large owned config.
    out.present = modes.replay;
    out.has_rng_state = options.has_rng_state != 0;
    out.rng_state = options.rng_state;
    out.has_activation_rng_state = request.initial && request.initial->has_activation_state != 0;
    out.activation_rng_state = request.initial ? request.initial->activation_state : 0;
    out.idle[0] = request.initial ? request.initial->player_idle_left : 0.0;
    out.idle[1] = request.initial ? request.initial->opponent_idle_left : 0.0;
    out.util_time = modes.native_clock ? request.util_time : 0.0;
    out.scene_delays = modes.scene_delays;
    out.has_flickers = request.initial && request.initial->n_flickers >= 0;
    out.has_buff_state = request.buffs != nullptr;
    out.engine = {};
    if (request.engine) {
        const auto& raw = *request.engine;
        // Signed seeds cross to the RNG's uint64 bit pattern, including seed0.
        out.engine = {true, static_cast<std::uint64_t>(raw.prepare_seed),
            static_cast<std::uint64_t>(raw.activate_seed), static_cast<std::uint32_t>(raw.prepare_offset),
            static_cast<std::uint32_t>(raw.activate_offset), raw.label_mode};
    }
    out.buff_count = static_cast<std::uint16_t>(buff_count);
    out.flicker_count = static_cast<std::uint16_t>(flicker_count);
    out.pending_count = static_cast<std::uint16_t>(pending_count);
    for (std::size_t n = 0; n < buff_count; ++n) {
        const auto& raw = request.buffs->rows[n];
        out.buffs[n] = {raw.side, raw.type, raw.current, raw.permanent};
    }
    std::uint16_t cursor = 0;
    for (std::size_t n = 0; n < flicker_count; ++n) {
        const auto& raw = request.initial->flickers[n];
        auto& f = out.flickers[n];
        f.position = raw.position; f.speed = raw.speed; f.length = raw.length;
        f.limits[0] = raw.min_dist; f.limits[1] = raw.max_dist;
        f.limits[2] = raw.min_speed; f.limits[3] = raw.max_speed;
        // The raw bridge treats every nonzero attachment as inside_tree, but
        // only exactly2 as native_opponent. Normalize that source predicate.
        f.attachment = raw.attachment == 2 ? 2 : (raw.attachment != 0 ? 1 : 0);
        f.playing = raw.playing != 0; f.loop = raw.loop != 0;
        f.pending_offset = cursor; f.pending_count = static_cast<std::uint16_t>(raw.n_pending);
        for (std::int32_t j = 0; j < raw.n_pending; ++j) {
            if (modes.scene_delays) {
                const auto at = 3 * static_cast<std::size_t>(j);
                out.pending[cursor++] = {static_cast<std::int64_t>(raw.pending[at + 1]),
                    raw.pending[at], raw.pending[at + 2]};
            } else {
                // The one-double ABI has no order/first-physics fields; visual
                // restore consumes only left and retains this loop's sequence.
                out.pending[cursor++] = {0, raw.pending[j], raw.pending[j]};
            }
        }
    }
    if (host_out) host_out->rows.swap(host_rows);
    return {Error::ok, modes, -1, -1, -1};
}
} // namespace static_v1::replay_input
