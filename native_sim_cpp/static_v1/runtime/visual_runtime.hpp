// Ported common source: frozen stage0/visual_runtime.hpp; new layout/rule admission is separately gated.
#pragma once
#pragma STDC FP_CONTRACT OFF
// Stage 0 finite-domain visual state machine. No GdVal/GdObj dependencies.
// Frozen sources: shard_02.cpp:1760-2030, shard_00.cpp:2211-2250,4771-4798,
// shard_07.cpp:910-1005,1139-1198,1329-1428,1451-1805; shard_08.cpp:389-421.
// Host owns business callbacks, idle-frame calls, activation/core-state injection,
// and lifecycle ordering. All callDelayed users must share this timed queue.
// Supported entries: finite scalar magnitudes <= 1e6, forward delta >= 0,
// fixed capacities below. A sticky failure stops subsequent draws/transitions.
// This is not a whole-battle or DLL differential acceptance claim.
#include "battle_state.hpp"
#include "../generator/charge_ref.hpp"
#include <cmath>
#include <cstdint>
#include <limits>
#include <type_traits>

namespace static_v1::visual {
using battle::BattleState;
using battle::EntityId;
inline constexpr double physics_delta = 0.01666666753590107;
inline constexpr std::uint16_t no_flicker = 0xffff;
// Independent visual queue budget;do not scale fixed scratch arrays with the
// EntityId transport range. Existing resource rejection remains explicit.
inline constexpr std::size_t max_flickers = 2304;
inline constexpr std::size_t max_timed = 4096;
inline constexpr std::size_t max_motions = 2048;
inline constexpr std::int64_t max_shakes = 1'000'000;

enum class Status : std::uint8_t {
    ok, invalid_entity, non_finite, outside_domain, invalid_rng, capacity,
    invalid_motion, invalid_flicker, duplicate_replay_order,
    unsupported_particle, unsupported_motion, unsupported_callback, reentrant_flush
};
struct Failure { Status status; EntityId entity; finite_rng::Status rng_status; };
struct Point { double x, y; };
enum class TimedKind : std::uint8_t { host, item_flicker, native_flicker };
// method/bind are Host-defined typed callback IDs/data, never process pointers.
struct TimedCall {
    TimedKind kind;
    std::uint16_t subject;
    std::uint16_t method;
    std::int64_t bind;
    double left;
};
// One Source CoreContext queue: character generations and charge identities
// retain their registration order, including synchronous nested sends.
enum class MotionKind : std::uint8_t { character, charge };
struct Motion {
    EntityId subject;
    MotionKind kind;
    union { std::int64_t generation; charge::State* charge; };
};
static_assert(sizeof(Motion)==16&&std::is_trivial_v<Motion>);
struct Flicker {
    double min_dist, max_dist, min_speed, max_speed;
    double position, speed, length;
    EntityId source;
    std::uint8_t side;
    bool playing, inside_tree, loop, listed;
};
// Parsing/coercion and precise-string fallback are performed by the input driver.
// Both pending clocks are retained: ordinary uses left, native uses first_physics.
struct ReplayPending { std::int64_t order; double left, first_physics; };
struct ReplayFlicker {
    double limits[4];
    double position, speed, length;
    bool playing, inside_tree, loop, opponent;
    const ReplayPending* pending;
    std::uint16_t pending_count;
};
struct EngineReplay {
    bool present;
    std::uint64_t prepare_seed, activation_seed;
    std::uint32_t prepare_draws, activation_draws;
    std::int32_t label_mode; // Host supplies this to initialize; seed restore does not change it.
};
struct ReplayVisual {
    bool has_idle, has_flickers;
    double idle[2];
    const ReplayFlicker* flickers;
    std::uint16_t flicker_count;
};
inline double f32(double value) { return static_cast<double>(static_cast<float>(value)); }
inline double visual_lerp(double a, double b, double elapsed, double duration) {
    const double difference = f32(b - a);
    const double product = f32(difference * elapsed);
    const double quotient = f32(product / duration);
    return f32(a + quotient);
}

struct Runtime {
    Failure failure;
    bool native_frame_rng, native_scene_delays, critical_after_idle;
    bool retain_rng;
    bool critical_allocated, flushing_timed;
    std::int32_t label_mode;
    std::int64_t critical_delta[72], critical_active[3];
    std::uint16_t critical_frame;
    // Selected fixture has no Mega Clover/Lovers particle scheduler. A request
    // for it must fail explicitly, rather than consuming guessed fixed draws.
    Flicker flickers[max_flickers];
    std::uint16_t flicker_count;
    std::uint16_t opening[max_timed], opening_count;
    TimedCall timed[max_timed], due_scratch[max_timed];
    std::uint16_t timed_count;
    Motion motions[max_motions];
    std::uint16_t motion_count;

    // Call once before assembly. Training's engine wrapper enables both modes;
    // replay passes engine.present and native_scene_delays from replay_initial.
    void initialize(bool frame_rng, bool scene_delays, std::int32_t labels = 0) {
        failure={Status::ok,battle::kNoEntity,finite_rng::Status::ok};
        critical_allocated=flushing_timed=false;critical_frame=0;
        flicker_count=opening_count=timed_count=motion_count=0;
        // Spare flicker/timed/motion slots are never read before assignment.
        retain_rng = true;
        native_frame_rng = frame_rng; native_scene_delays = scene_delays;
        label_mode = labels; critical_after_idle = true;
        if (labels < 0 || labels > 3) fail(Status::outside_domain);
    }
    bool good() const { return failure.status == Status::ok; }
    Status status() const { return failure.status; }
    Status fail(Status code, EntityId entity = battle::kNoEntity,
                finite_rng::Status rng = finite_rng::Status::ok) {
        if (good()) failure = {code, entity, rng};
        return status();
    }
    bool scalar(double,EntityId=battle::kNoEntity) { return good(); }
    bool time_step(double) { return good(); } // fixed forward 60Hz driver
    bool character(std::uint8_t side) {
        return good() && (side < 2 || (fail(Status::invalid_entity, side), false));
    }
    bool item(const BattleState& b, EntityId id) {
        if (!good()) return false;
        if (!b.valid_item(id) || b.item(id).meta_index >= b.metadata_count || b.item(id).side > 1)
            return fail(Status::invalid_entity, id), false;
        return true;
    }
    double range(BattleState& b, double low, double high) {
        if (!good()) return 0.0;
        if (!retain_rng) return low;
        return b.rng.core.randf_range(low,high);
    }
    std::int64_t integer(BattleState& b,std::int64_t low,std::int64_t high) {
        if(!retain_rng)return low;
        std::int64_t result=0;b.rng.core.randi_range(low,high,result);return result;
    }

    Status math_draws(BattleState& b, std::int64_t count) {
        if (!good()) return status();
        if (!retain_rng) return status();
        if (count > max_shakes) return fail(Status::outside_domain);
        // The entrance constructs this stream with seeded(); replay changes
        // seed/state only, so pcg.inc == (inc<<1)|1 remains invariant. Rechecking
        // that integer relation for every shake draw does no machine work used
        // by the frozen engine. Keep the actual bounded loop and its RNG draws.
        for (std::int64_t i = 0; i < count; ++i) (void)b.rng.math.randi();
        return status();
    }
    Status restore_engine_rng(BattleState& b, const EngineReplay& replay, bool activating) {
        if (!good() || !replay.present) return status();
        const auto draws = activating ? replay.activation_draws : replay.prepare_draws;
        if (draws > max_shakes) return fail(Status::outside_domain);
        b.rng.math.set_seed(activating ? replay.activation_seed : replay.prepare_seed);
        return math_draws(b, draws);
    }
    Status call_delayed(TimedCall call) {
        if (!good()) return status();
        if (!scalar(call.left)) return status();
        if (timed_count >= max_timed) return fail(Status::capacity);
        if (native_scene_delays) call.left = f32(call.left);
        timed[timed_count++] = call; return status();
    }
    Status call_delayed_host(EntityId subject, std::uint16_t method, std::int64_t bind, double delay) {
        if (!good() || subject == battle::kNoEntity) return status(); // native null target is ignored
        return call_delayed({TimedKind::host, subject, method, bind, delay});
    }
    // Assembly already drew initial delay. Call immediately in base ready, before
    // connector/gem/subclass draws. No flush/update is allowed during assembly.
    // initial_playing is descriptor.identifier == "Magic Torch" (false here).
    Status accept_item_flicker(BattleState& b, EntityId id, bool initial_playing = false) {
        if (!item(b, id)) return status();
        auto& entry = b.item(id);
        if (!entry.flicker_pending) return status();
        if (!scalar(entry.flicker_delay, id)) return status();
        if (!b.training_start) {
            call_delayed({TimedKind::item_flicker, id, 0, 0, entry.flicker_delay});
        } else {
            if (flicker_count >= max_flickers) return fail(Status::capacity, id);
            const auto& m = b.meta(id);
            if (!scalar(m.flicker_min_dist, id) || !scalar(m.flicker_max_dist, id) ||
                !scalar(m.flicker_min_speed, id) || !scalar(m.flicker_max_speed, id)) return status();
            const auto index = flicker_count++;
            flickers[index] = {m.flicker_min_dist, m.flicker_max_dist,
                m.flicker_min_speed, m.flicker_max_speed, 0.0, 1.0, f32(0.3),
                id, entry.side, initial_playing, true, false, true};
            call_delayed({TimedKind::native_flicker, index, 0, 0, entry.flicker_delay});
        }
        if (good()) entry.flicker_pending = false;
        return status();
    }
    Status play_flicker(BattleState& b, std::uint16_t index) {
        if (!good()) return status();
        if (index >= flicker_count) return fail(Status::invalid_flicker);
        auto& f = flickers[index];
        const auto speed = range(b, f.min_speed, f.max_speed);
        if (!good()) return status();
        f.speed = f32(speed);
        if (f.position == f.length) f.position = 0.0;
        f.playing = true; return status();
    }
    // Callback signature: bool(const TimedCall&). It may synchronously append
    // timed calls via this Runtime; false means an unimplemented business path.
    template<class HostCallback> Status dispatch(BattleState& b, const TimedCall& call, HostCallback& host) {
        if (!good()) return status();
        if (call.kind == TimedKind::host) {
            if (!host(call)) return fail(Status::unsupported_callback, call.subject);
        } else if (call.kind == TimedKind::item_flicker) {
            if (!item(b, call.subject)) return status();
            const auto& m = b.meta(call.subject);
            (void)range(b, m.flicker_min_speed, m.flicker_max_speed);
        } else if (call.kind == TimedKind::native_flicker) {
            play_flicker(b, call.subject);
        } else return fail(Status::unsupported_callback, call.subject);
        return status();
    }
    template<class HostCallback> Status flush_timed(BattleState& b, HostCallback host,
                                                   double delta = physics_delta) {
        if (!good() || !time_step(delta)) return status();
        if (flushing_timed) return fail(Status::reentrant_flush);
        flushing_timed = true;
        const auto limit = timed_count;
        std::uint16_t write = 0;
        if (native_scene_delays) {
            // Capture initial limit; callbacks see preceding compaction and
            // append at old tail. Newly appended tail does not age this frame.
            for (std::uint16_t read = 0; read < limit && good(); ++read) {
                timed[read].left = f32(timed[read].left - delta);
                const auto call = timed[read];
                if (call.left < 0.0) {
                    if (!b.fight_ended) dispatch(b, call, host);
                } else timed[write++] = call;
            }
            if (good()) {
                const auto end = timed_count;
                for (std::uint16_t read = limit; read < end; ++read) timed[write++] = timed[read];
                timed_count = write;
            }
        } else {
            std::uint16_t due = 0;
            for (std::uint16_t read = 0; read < limit; ++read) {
                auto call = timed[read]; call.left -= delta;
                if (call.left > 0.0) timed[write++] = call;
                else if (!b.fight_ended) due_scratch[due++] = call;
            }
            timed_count = write; // replace keep BEFORE invoking the due batch
            for (std::uint16_t read = 0; read < due && good(); ++read)
                dispatch(b, due_scratch[read], host); // no second ended check
        }
        flushing_timed = false; return status();
    }
    Status flush_timed(BattleState& b, double delta = physics_delta) {
        return flush_timed(b, [](const TimedCall&) { return false; }, delta);
    }
    template<class HostCallback> Status flush_timed(BattleState& b, double delta, HostCallback host) {
        return flush_timed(b, host, delta);
    }
    Status tick_flickers(BattleState& b, std::uint8_t side, double delta) {
        if (!character(side) || !time_step(delta)) return status();
        const auto limit = flicker_count;
        for (std::uint16_t i = 0; i < limit && good(); ++i) {
            auto& f = flickers[i];
            if (!f.listed || f.side != side || !f.inside_tree || !f.playing) continue;
            if (!scalar(f.position) || !scalar(f.speed) || !scalar(f.length)) return status();
            if (f.loop && f.length == 0.0) return fail(Status::invalid_flicker, f.source);
            f.position = f32(f.position + f32(delta * f.speed));
            if (f.position >= f.length) {
                if (f.loop) f.position = std::fmod(f.position, f.length);
                else {
                    f.position = f.length; f.playing = false;
                    const auto delay = range(b, f.min_dist, f.max_dist);
                    if (good()) call_delayed({TimedKind::native_flicker, i, 0, 0, delay});
                }
            }
        }
        return status();
    }
    Status restore_replay_visual(BattleState& b, const ReplayVisual& replay) {
        if (!good()) return status();
        if (replay.has_idle && (!scalar(replay.idle[0]) || !scalar(replay.idle[1]))) return status();
        if (replay.has_idle) for (unsigned side = 0; side < 2; ++side)
            b.characters[side].idle_animation_left = replay.idle[side]; // not f32 again
        if (!replay.has_flickers) return status();
        if ((replay.flicker_count && !replay.flickers) ||
            static_cast<std::size_t>(flicker_count) + replay.flicker_count > max_flickers)
            return fail(Status::capacity);
        // Keep old NativeFlicker objects alive for any retained playAni callback,
        // but remove them from both tick lists, exactly like restoring new lists.
        for (std::uint16_t i = 0; i < flicker_count; ++i) flickers[i].listed = false;
        std::uint16_t write = 0;
        for (std::uint16_t i = 0; i < timed_count; ++i)
            if (timed[i].kind != TimedKind::item_flicker) timed[write++] = timed[i];
        timed_count = write; opening_count = 0;
        struct Ordered { std::int64_t order; std::uint16_t flicker; double left; };
        Ordered ordered[max_timed]; std::uint16_t count = 0;
        for (std::uint16_t i = 0; i < replay.flicker_count; ++i) {
            const auto& s = replay.flickers[i];
            for (double value : s.limits) if (!scalar(value)) return status();
            if (!scalar(s.position) || !scalar(s.speed) || !scalar(s.length)) return status();
            if (s.loop && f32(s.length) == 0.0) return fail(Status::invalid_flicker);
            if (s.pending_count && !s.pending) return fail(Status::invalid_flicker);
            const auto index = flicker_count++;
            flickers[index] = {s.limits[0], s.limits[1], s.limits[2], s.limits[3],
                f32(s.position), f32(s.speed), f32(s.length), battle::kNoEntity,
                static_cast<std::uint8_t>(s.opponent ? 1 : 0), s.playing, s.inside_tree, s.loop, true};
            for (std::uint16_t j = 0; j < s.pending_count; ++j) {
                const auto& p = s.pending[j];
                if (!scalar(native_scene_delays ? p.first_physics : p.left)) return status();
                if (!native_scene_delays) call_delayed({TimedKind::native_flicker, index, 0, 0, p.left});
                else {
                    if (count >= max_timed) return fail(Status::capacity);
                    // Godot sort_custom tie ordering is not reproduced here.
                    for (std::uint16_t k = 0; k < count; ++k)
                        if (ordered[k].order == p.order) return fail(Status::duplicate_replay_order);
                    auto at = count++;
                    while (at && ordered[at - 1].order > p.order) {
                        ordered[at] = ordered[at - 1]; --at;
                    }
                    ordered[at] = {p.order, index, p.first_physics};
                }
                if (!good()) return status();
            }
        }
        for (std::uint16_t i = 0; i < count && good(); ++i) {
            if (ordered[i].left < 0.0) opening[opening_count++] = ordered[i].flicker;
            else call_delayed({TimedKind::native_flicker, ordered[i].flicker, 0, 0, ordered[i].left});
        }
        return status();
    }
    Status run_opening_scene_delays(BattleState& b) {
        const auto count = opening_count;
        for (std::uint16_t i = 0; i < count && good(); ++i) play_flicker(b, opening[i]);
        if (good()) opening_count = 0;
        return status();
    }
    Status begin_motion(BattleState& b, std::uint8_t side, std::int64_t kind,
                        double x, double y, double forward, double back) {
        if (!character(side) || !scalar(x, side) || !scalar(y, side) ||
            !scalar(forward, side) || !scalar(back, side)) return status();
        if (kind != 1 && kind != 2) return fail(Status::unsupported_motion, side);
        auto& c = b.characters[side];
        if (!scalar(c.visual_x, side) || !scalar(c.visual_y, side)) return status();
        if (motion_count >= max_motions) return fail(Status::capacity, side);
        if (c.visual_generation == std::numeric_limits<std::int64_t>::max()) return fail(Status::invalid_motion, side);
        ++c.visual_generation;
        motions[motion_count++] = {side,MotionKind::character,{.generation=c.visual_generation}}; // register before assigning motion fields
        c.visual_from_x = c.visual_x; c.visual_from_y = c.visual_y;
        c.visual_to_x = x; c.visual_to_y = y;
        c.visual_forward = f32(forward); c.visual_back = f32(back);
        c.visual_elapsed = 0.0; c.visual_kind = kind; c.visual_stage = 0;
        c.attack_moving_forward = true; return status();
    }
    Status tick_character_motion(BattleState& b, std::uint8_t side, double delta) {
        if (!character(side) || !time_step(delta)) return status();
        auto& c = b.characters[side];
        if (!c.visual_kind) return status();
        if ((c.visual_kind != 1 && c.visual_kind != 2) || c.visual_stage < 0 || c.visual_stage > 2)
            return fail(Status::invalid_motion, side);
        if (c.visual_elapsed < 0.0) return fail(Status::invalid_motion, side);
        const double fields[] = {c.visual_x, c.visual_y, c.visual_from_x, c.visual_from_y,
            c.visual_to_x, c.visual_to_y, c.visual_forward, c.visual_back, c.visual_elapsed};
        for (double value : fields) if (!scalar(value, side)) return status();
        double remaining = delta;
        if (c.visual_stage == 0) {
            c.visual_elapsed = f32(c.visual_elapsed + remaining);
            if (c.visual_elapsed < c.visual_forward) {
                c.visual_x = visual_lerp(c.visual_from_x, c.visual_to_x, c.visual_elapsed, c.visual_forward);
                c.visual_y = visual_lerp(c.visual_from_y, c.visual_to_y, c.visual_elapsed, c.visual_forward);
                return status();
            }
            c.visual_x = c.visual_to_x; c.visual_y = c.visual_to_y;
            const auto overshoot = f32(c.visual_elapsed - c.visual_forward);
            remaining = delta < overshoot ? delta : overshoot;
            c.visual_elapsed = 0.0; c.visual_stage = 1;
        }
        if (c.visual_stage == 1) {
            if (remaining <= 0.0) return status();
            c.attack_moving_forward = false; c.visual_stage = 2;
        }
        c.visual_elapsed = f32(c.visual_elapsed + remaining);
        const auto back_x = c.visual_kind == 1 ? 0.0 : c.visual_from_x;
        if (c.visual_elapsed < c.visual_back) {
            c.visual_x = visual_lerp(c.visual_to_x, back_x, c.visual_elapsed, c.visual_back);
            c.visual_y = visual_lerp(c.visual_to_y, 0.0, c.visual_elapsed, c.visual_back);
        } else { c.visual_x = back_x; c.visual_y = 0.0; c.visual_kind = 0; }
        return status();
    }
    Status register_charge_motion(EntityId subject,ChargeRef charge) {
        if(!charge.value)return fail(Status::invalid_motion,subject);
        if(motion_count>=max_motions)return fail(Status::capacity,subject);
        motions[motion_count++]={subject,MotionKind::charge,{.charge=charge.value}};return status();
    }
    template<class ChargeTick>
    Status tick_motions(BattleState& b, double delta,ChargeTick&& tick_charge) {
        if (!good() || !time_step(delta)) return status();
        const auto limit = motion_count;
        std::uint16_t write = 0;
        for (std::uint16_t i = 0; i < limit && good(); ++i) {
            const auto call = motions[i];
            if(call.kind==MotionKind::charge) {
                if(tick_charge(call.subject,ChargeRef{call.charge},delta))motions[write++]=call;
                continue;
            }
            if (call.subject >= 2) return fail(Status::invalid_entity, call.subject);
            auto& c = b.characters[call.subject];
            if (c.visual_generation != call.generation || !c.visual_kind) continue;
            tick_character_motion(b, static_cast<std::uint8_t>(call.subject), delta);
            if (c.visual_kind) motions[write++] = call;
        }
        if (good()) {
            const auto end = motion_count;
            for (std::uint16_t i = limit; i < end; ++i) motions[write++] = motions[i];
            motion_count = write;
        }
        return status();
    }
    Status tick_motions(BattleState& b, double delta = physics_delta) {
        return tick_motions(b,delta,[this](EntityId subject,ChargeRef,double) {
            fail(Status::unsupported_motion,subject);return false;
        });
    }
    static std::int32_t sound_count(std::int32_t character_class, unsigned column) {
        static constexpr std::int32_t counts[7][3] = {
            {3,6,6},{3,2,4},{3,4,6},{5,4,4},{3,6,5},{4,7,6},{6,5,8}};
        return character_class >= 0 && character_class < 7 && column < 3 ? counts[character_class][column] : 0;
    }
    Status play_attack(BattleState& b, std::uint8_t side) {
        if (!character(side)) return status();
        auto& c = b.characters[side];
        const auto distance = range(b, 100.0, 160.0); // even when busy
        if (!good() || c.attack_moving_forward) return status();
        if (!scalar(c.visual_x, side) || !scalar(b.time) || !scalar(c.attack_sound_ready_time, side)) return status();
        const auto count = sound_count(c.char_class, 0);
        if (!count) return fail(Status::outside_domain, side);
        const auto forward = (f32(distance - c.visual_x) / 2600.0) * range(b, 0.9, 1.1);
        const auto back = (distance / 1000.0) * range(b, 0.9, 1.1);
        if (!good()) return status();
        begin_motion(b, side, 1, distance, 0.0, forward, back);
        (void)integer(b, 0, 2); (void)range(b, 0.8, 1.2);
        if (good() && b.time > c.attack_sound_ready_time) {
            (void)integer(b, 0, count - 1);
            if (good()) c.attack_sound_ready_time = b.time + 0.1;
        }
        return status();
    }
    Status play_activate(BattleState& b, std::uint8_t side) {
        if (!character(side)) return status();
        auto& c = b.characters[side];
        if (c.attack_moving_forward) return status(); // zero draws while busy
        if (!scalar(c.visual_y, side)) return status();
        const auto forward = (f32(-40.0 - c.visual_y) / 300.0) * range(b, 0.9, 1.1);
        const auto back = (40.0 / 300.0) * range(b, 0.9, 1.1);
        if (good()) begin_motion(b, side, 2, c.visual_x, -40.0, forward, back);
        return status();
    }
    Status tick_idle(BattleState& b, std::uint8_t side, double delta) {
        if (!character(side) || !time_step(delta) || !scalar(b.characters[side].idle_animation_left, side)) return status();
        auto& left = b.characters[side].idle_animation_left;
        left -= delta; // double subtraction, never round this per-frame clock
        if (left < 0.0) {
            (void)range(b, 0.8, 1.2);
            const auto next = range(b, 2.0, 5.0);
            if (good()) left = f32(next);
        }
        return status();
    }
    Status step_character_idle(BattleState& b, double delta = physics_delta) {
        tick_idle(b, 1, delta); tick_flickers(b, 1, delta);
        tick_idle(b, 0, delta); tick_flickers(b, 0, delta);
        if (native_frame_rng) step_critical_shake(b);
        return status();
    }
    Status next_item_label_position(BattleState& b, EntityId id, Point& out) {
        if (!item(b, id) || !scalar(b.time)) return status();
        auto& slots = b.item(id).buff_label_timestamps;
        for (double value : slots) if (!scalar(value, id)) return status();
        for (auto& until : slots) if (b.time >= until) {
            until = b.time + 0.5;
            out.x = range(b, -10.0, 10.0); out.y = range(b, -10.0, 10.0);
            return status();
        }
        out.x = range(b, -30.0, 30.0); out.y = range(b, -30.0, 30.0);
        return status();
    }
    Status buff_label_position(BattleState& b, Point& out) {
        out.x = range(b, -60.0, 60.0); out.y = range(b, -40.0, 40.0); return status();
    }
    double buff_label_direction(BattleState& b) { return range(b, -75.0, -120.0); }
    Status number_position(BattleState& b, Point& out) {
        out.x = range(b, -50.0, 50.0); out.y = range(b, -70.0, 70.0); return status();
    }
    double damage_number_direction(BattleState& b) { return range(b, -0.3665191429188092, -0.05235987755982988); }
    Status take_damage_number(BattleState& b) {
        Point ignored{}; number_position(b, ignored); (void)damage_number_direction(b); return status();
    }
    Status spawn_damage_label(BattleState& b, bool has_item, bool critical, bool is_core_item) {
        if (has_item) { (void)range(b, -10.0, 10.0); (void)range(b, -10.0, 10.0); }
        if (native_frame_rng && critical) collect_critical_labels(has_item && is_core_item);
        return status();
    }
    Status heal_number(BattleState& b, bool has_item) {
        take_damage_number(b);
        if (has_item) { (void)range(b, -10.0, 10.0); (void)range(b, -10.0, 10.0); }
        return status();
    }
    Status item_activation_scene(BattleState& b) {
        (void)range(b, -30.0, 30.0); (void)range(b, -100.0, 100.0);
        (void)range(b, -5.0, 5.0); (void)range(b, 0.8, 1.2); return status();
    }
    Status drop_sound(BattleState& b) { (void)range(b, 0.9, 1.1); return status(); }
    Status item_label(BattleState& b, EntityId id) {
        Point ignored{}; return next_item_label_position(b, id, ignored);
    }
    Status tick_motion(BattleState& b, double delta = physics_delta) { return tick_motions(b, delta); }
    Status reset_critical_shake() {
        if (!good()) return status();
        for (auto& value : critical_delta) value = 0;
        for (auto& value : critical_active) value = 0;
        critical_allocated = false; critical_frame = 0; critical_after_idle = true; return status();
    }
    Status begin_critical_frame() { if (good()) critical_after_idle = false; return status(); }
    Status begin_critical_frame(BattleState&) { return begin_critical_frame(); }
    Status collect_critical_shake(bool on_item) {
        if (!good()) return status();
        if (critical_frame >= 72) return fail(Status::outside_domain);
        critical_allocated = true;
        const auto first = (critical_frame + 2) % 72;
        const auto offset = on_item ? (critical_after_idle ? 39 : 42) : 66;
        const auto last = (first + offset) % 72;
        if (critical_delta[first] >= max_shakes || critical_delta[last] <= -max_shakes)
            return fail(Status::outside_domain);
        ++critical_delta[first]; --critical_delta[last]; return status();
    }
    Status collect_critical_labels(bool has_item) {
        if (label_mode == 0 || label_mode == 1) collect_critical_shake(false);
        if (has_item && (label_mode == 0 || label_mode == 2)) collect_critical_shake(true);
        return status();
    }
    Status step_critical_shake(BattleState& b) {
        if (!good()) return status();
        critical_after_idle = true;
        if (!critical_allocated) return status(); // do not advance empty ring
        if (critical_frame >= 72) return fail(Status::outside_domain);
        const auto phase = critical_frame % 3;
        if (critical_active[phase] > max_shakes || critical_active[phase] < -max_shakes ||
            critical_delta[critical_frame] > max_shakes || critical_delta[critical_frame] < -max_shakes)
            return fail(Status::outside_domain);
        critical_active[phase] += critical_delta[critical_frame];
        critical_delta[critical_frame] = 0;
        math_draws(b, critical_active[phase]);
        if (good()) critical_frame = (critical_frame + 1) % 72;
        return status();
    }
    Status collect_particle_draws() { return fail(Status::unsupported_particle); }
    // Exact roundEnd guard/sound branch. Host performs result/deferred bookkeeping;
    // forceLoseCombat must not call this method because that path has no sound.
    Status round_end_sound(BattleState& b) {
        if (!good() || b.fight_ended) return status();
        if (!scalar(b.characters[1].cur_health, 1)) return status();
        const bool won = b.characters[1].cur_health <= 0.0;
        const auto count = sound_count(b.characters[0].char_class, won ? 1 : 2);
        if (!count) return fail(Status::outside_domain, 0);
        b.fight_ended = true;
        (void)integer(b, 0, count - 1); return status();
    }
};

static_assert(max_flickers < no_flicker && max_timed < 65536 && max_motions < 65536);
static_assert(std::is_trivial_v<Runtime> && std::is_standard_layout_v<Runtime>);

// Lightweight visual-stripped stub for IsStrictA=false (B1 / A_no_visual).
// Eliminates per-battle zeroing of timed[4096], due_scratch[4096], motions[2048],
// and flickers[2304], while retaining charge motion and minimal host_timed.
struct NullRuntime {
    struct ChargeMotion { EntityId subject; charge::State* charge; };
    std::vector<ChargeMotion> charge_motions;
    std::vector<TimedCall> host_timed;
    bool native_frame_rng = false;
    bool native_scene_delays = false;
    int label_mode = 0;
    bool retain_rng = false;
    bool critical_after_idle = false;
    EntityId failure_entity = battle::kNoEntity;

    static constexpr bool good() noexcept { return true; }
    static constexpr Status status() noexcept { return Status::ok; }
    void initialize(bool, bool, int label = 0) noexcept {
        charge_motions.clear();
        host_timed.clear();
        native_frame_rng = false;
        native_scene_delays = false;
        label_mode = label;
        retain_rng = false;
        critical_after_idle = false;
    }
    static constexpr Status accept_item_flicker(BattleState&, EntityId) noexcept { return Status::ok; }
    static constexpr Status restore_engine_rng(BattleState&, const EngineReplay&, bool) noexcept { return Status::ok; }
    static constexpr Status reset_critical_shake() noexcept { return Status::ok; }
    static constexpr Status restore_replay_visual(BattleState&, const ReplayVisual&) noexcept { return Status::ok; }
    Status call_delayed_host(std::uint16_t subject, std::uint16_t method, std::int64_t bind, double delay) {
        host_timed.push_back({TimedKind::host, subject, method, bind, f32(delay)});
        return Status::ok;
    }
    template<class Fn> Status flush_timed(BattleState&, Fn&& fn) {
        std::size_t write = 0;
        for (std::size_t i = 0; i < host_timed.size(); ++i) {
            auto call = host_timed[i];
            call.left = f32(call.left - physics_delta);
            if (call.left < 0.0) {
                (void)fn(call);
            } else {
                host_timed[write++] = call;
            }
        }
        host_timed.resize(write);
        return Status::ok;
    }
    static constexpr Status begin_critical_frame() noexcept { return Status::ok; }
    static constexpr Status tick_idle(BattleState&, std::uint8_t, double) noexcept { return Status::ok; }
    static constexpr Status tick_flickers(BattleState&, std::uint8_t, double) noexcept { return Status::ok; }
    static constexpr Status step_critical_shake(BattleState&) noexcept { return Status::ok; }
    static constexpr Status run_opening_scene_delays(BattleState&) noexcept { return Status::ok; }
    Status register_charge_motion(EntityId subject, ChargeRef charge) {
        if (charge.value) charge_motions.push_back({subject, charge.value});
        return Status::ok;
    }
    template<class Fn> Status tick_motions(BattleState&, double dt, Fn&& fn) {
        if (charge_motions.empty()) return Status::ok;
        std::size_t write = 0;
        for (std::size_t i = 0; i < charge_motions.size(); ++i) {
            const auto m = charge_motions[i];
            if (fn(m.subject, ChargeRef{m.charge}, dt)) charge_motions[write++] = m;
        }
        charge_motions.resize(write);
        return Status::ok;
    }
    static constexpr Status item_label(BattleState&, EntityId) noexcept { return Status::ok; }
    static constexpr Status next_item_label_position(BattleState&, EntityId, Point&) noexcept { return Status::ok; }
    static constexpr Status drop_sound(BattleState&) noexcept { return Status::ok; }
    static constexpr Status item_activation_scene(BattleState&) noexcept { return Status::ok; }
    static constexpr Status play_activate(BattleState&, std::uint8_t) noexcept { return Status::ok; }
    static constexpr Status play_attack(BattleState&, std::uint8_t) noexcept { return Status::ok; }
    static constexpr Status math_draws(BattleState&, std::int64_t) noexcept { return Status::ok; }
    static constexpr Status collect_critical_labels(bool) noexcept { return Status::ok; }
    static constexpr Status buff_label_position(BattleState&, Point&) noexcept { return Status::ok; }
    static constexpr double buff_label_direction(BattleState&) noexcept { return 1.0; }
    static int sound_count(std::int32_t char_class, int kind) noexcept { return Runtime::sound_count(char_class, kind); }
};
} // namespace static_v1::visual
