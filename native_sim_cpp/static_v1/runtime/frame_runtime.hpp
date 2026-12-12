// Ported common source: frozen stage0/frame_runtime.hpp; new layout/rule admission is separately gated.
#pragma once
// Strict A outer scheduler, translated from the actual 3539 CoreCombat C++.
// shard_03.cpp:536-705,733-1002,1020-1041; engine_wrapper.cpp:1400-1420.
// Startup/prepare/replay restoration and all actual item/character mechanisms
// belong to the shared typed Host. No dynamic simulator or DES fallback.
#include "battle_state.hpp"
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <span>

namespace static_v1::frame {
using battle::EntityId;
inline constexpr double delta=0.01666666753590107;
inline constexpr double combat_delay=2.5;
inline constexpr double fatigue_time=17.0;
inline constexpr double fatigue_start_delay=3.0;
inline constexpr double fatigue_slow_time=60.0;
enum class Phase : std::uint8_t {
    Empty, Start, Prepare, Activate, Waiting, TimerSnapshot, OpponentTimers,
    Fatigue, PlayerTimers, AdvanceContext, OpponentCharacter, OpponentItems,
    AdvanceCombat, PlayerCharacter, PlayerItems, Deferred, Idle,
    FiresTimedMotion, EndDeferred, Returned,
};
enum class Stop : std::uint8_t { NotRun, Running, Natural, TimedOut, EventGate, MaxTicks };
enum class Error : std::uint8_t { NonFinite, CounterOverflow, InvalidSoundCount, OrderedCapacity, InvalidEntity, NotStarted, InvalidTerminal };
enum class TrainingCallback : std::uint8_t { Clash, Activate };
enum class FatigueAnimation : std::uint8_t { Start, Tick, Hide };

struct FrameState {
    double activate_countdown=0.0;
    double fatigue_next=0.0, fatigue_interval=0.0, time_advance=0.0;
    double combat_time=0.0, max_time=180.0;
    double speed_scale=1.0;
    double tick_timer_left=0.0;
    std::int64_t fatigue_counter=0;
    std::int64_t driver_ticks=0;
    bool fatigue_started=false, pending_deferred=false, timed_out=false;
    bool context_fight_ended=false;
    bool in_timer_pass=false, in_item_pass=false;
    bool native_frame_rng=true, track_hidden_log=false, replay_host=false;
    bool tick_timer_active=false, started=false;
    bool event_capped=false, max_ticks_hit=false;
    Phase phase=Phase::Empty;
    Stop stop=Stop::NotRun;
};
struct Outcome {
    Stop stop;
    std::int64_t ticks;
    bool natural, timed_out, event_capped, max_ticks_hit, pending_deferred;
};

// Host interface. Phase flags above are observable by every callback.
// BattleState& state(); FrameState& frame_state(); void frame_fail(Error);
// bool prepare_start(); // startup_runtime handles selected engine_wrapper
//   order/math bind + CoreCombat order, restoreEngine(false), critical reset,
//   prepareHiddenLog. Return the original hidden-log tracking flag.
// span<const EntityId> ordered_items(); // startup's combined live backing.
// void prepare_items(); // exact player/opponent prepare then ordered items.
// void schedule_training(TrainingCallback,double delay);
// void activate_begin(); // startup_runtime restores engine/replay buffs,
//   optional activation Core state, idle timers and flicker state ONLY.
// void combat_started(), character_start(uint8 side), item_pre_start(EntityId),
//      item_start(EntityId), item_post_start(EntityId), rebuild_timer_seen(EntityId);
// void begin_critical_shake(), snapshot_timer_mask(uint8 side);
// void character_timers(uint8 side,double), buff_timers(uint8 side,double),
//      item_timers(uint8 side,double); // character -> buffs -> item/gem timers.
// void character_tick(uint8 side,double), items_tick(uint8 side,double);
//   items_tick keeps original inventory/socket order and live activity tests;
//   it must NOT short-circuit the whole phase because a prior callback died.
// void defer_hidden_log(), flush_deferred(), flush_idle_calls();
// void replay_before_idle(double combat_time), run_opening_scene_delays();
// void idle_tick(uint8 side,double), flickers_tick(uint8 side,double),
//      step_critical_shake(), fires_tick(double), flush_timed(), tick_motion(double);
//   flush_timed dispatches stored TrainingCallback using frame::delayed().
// void fatigue_animation(FatigueAnimation), fatigue_sound(), fatigue_start_signal(),
//      fatigue_changed_signal(), set_fatigue_damage(int64), damage_fatigue(uint8 side);
// int round_sound_count(bool player_wins); int64 integer(int64,int64);
// double uniform(double,double); uint64 event_count();
// void apply_host_draws(double combat_time); // engine_wrapper phase 1, not idle hook.
// void combat_end_signal(int winner), round_result_signal(), disconnect_all(),
//      character_end(uint8 side), item_end(EntityId), health_ui(uint8 side),
//      clear_end_lists(); // rope_speedups, cube_advanced, sandbag_active.
// Host death handlers must call frame::end_combat, not set just one ended flag.
// Frame and context ended flags intentionally remain separately observable.

template<class Host> bool finite(Host& h,double value) {
    // Scalar domain authenticated at the C ABI;production has no hot finite guard.
    return true;
}
template<class Host> bool increment(Host& h,std::int64_t& value) {
    if (value==std::numeric_limits<std::int64_t>::max()) { h.frame_fail(Error::CounterOverflow); return false; }
    ++value; return true;
}
template<class Host,class Function> void ordered_pass(Host& h,Function function) {
    // One captured logical array length per pass, as the native for-loop does.
    // The three activation passes capture independently. No sorting/deduplication.
    const auto count=h.ordered_items().size();
    for (std::size_t i=0;i<count;++i) {
        // The closed Host retains this same owning-list header throughout a
        // pass. Re-fetch its backing after each callback: append can relocate
        // it,and future slots remain live,while the captured length stays fixed.
        // This is not a general Source array-variable replacement operation.
        const auto id=h.ordered_items().data()[i];
        if (!h.state().valid_item(id)) { h.frame_fail(Error::InvalidEntity); return; }
        function(id); // Read the live slot; do not snapshot future item IDs.
    }
}

template<class Host> void start(Host& h) {
    auto& f=h.frame_state(); auto& b=h.state();
    f.phase=Phase::Start;
    b.fight_ended=false; f.context_fight_ended=false; b.winner=-1;
    f.timed_out=false; b.activated=false; f.pending_deferred=false;
    f.combat_time=0.0; b.combat_time=0.0;
    f.fatigue_counter=0; b.fatigue_counter=0;
    f.fatigue_started=false; f.fatigue_interval=0.0; f.fatigue_next=0.0;
    f.speed_scale=1.0;
    f.event_capped=false; f.max_ticks_hit=false; f.driver_ticks=0; b.tick_count=0;
    f.stop=Stop::Running; f.started=true;
    // startBattle does not reset context time/frame counter or time_advance.
    f.max_time=b.options.max_time>0?b.options.max_time:180.0;
    b.max_time=f.max_time;
    if (!finite(h,f.max_time)||!finite(h,f.time_advance)) return;
    f.track_hidden_log=h.prepare_start();
    if (b.training_start) {
        h.schedule_training(TrainingCallback::Clash,1.0);
        h.schedule_training(TrainingCallback::Activate,combat_delay);
    }
    f.phase=Phase::Prepare; h.prepare_items();
    f.activate_countdown=combat_delay;
    f.phase=Phase::Waiting;
}

template<class Host> void activate(Host& h) {
    auto& f=h.frame_state(); auto& b=h.state();
    f.phase=Phase::Activate;
    h.activate_begin(); h.combat_started();
    f.combat_time=0.0; b.combat_time=0.0;
    f.fatigue_next=(fatigue_time-fatigue_start_delay)-f.time_advance;
    f.fatigue_interval=0.0; f.fatigue_started=false;
    if (!finite(h,f.fatigue_next)) return;
    h.character_start(0); h.character_start(1);
    ordered_pass(h,[&](EntityId id){h.item_pre_start(id);});
    ordered_pass(h,[&](EntityId id){h.item_start(id);});
    ordered_pass(h,[&](EntityId id){h.item_post_start(id);});
    b.activated=true;
    h.rebuild_timer_seen(0); h.rebuild_timer_seen(1);
    ordered_pass(h,[&](EntityId id){h.rebuild_timer_seen(id);});
    if constexpr(requires { h.observe_activation(); })h.observe_activation();
}
template<class Host> void delayed(Host& h,TrainingCallback callback) {
    if (callback==TrainingCallback::Clash) {
        if constexpr (requires { h.visual_rng_enabled(); }) { if (h.visual_rng_enabled()) (void)h.uniform(0.9,1.0); }
        else (void)h.uniform(0.9,1.0);
    }
    else activate(h);
}
template<class Host> void start_fatigue(Host& h) {
    auto& f=h.frame_state();
    h.fatigue_animation(FatigueAnimation::Start);
    f.fatigue_started=true; f.fatigue_counter=0; h.state().fatigue_counter=0;
    f.fatigue_interval=fatigue_start_delay;
}
template<class Host> void fatigue_damage(Host& h) {
    auto& f=h.frame_state(); auto& b=h.state();
    if (f.fatigue_counter==0) { h.fatigue_sound(); h.fatigue_start_signal(); }
    const double fraction=f.combat_time<fatigue_slow_time?0.1:0.2;
    const double growth=std::floor(fraction*static_cast<double>(f.fatigue_counter));
    if (!finite(h,growth)) return;
    if (growth<0 || growth>=0x1p63) { h.frame_fail(Error::CounterOverflow); return; }
    const auto step=static_cast<std::int64_t>(growth);
    if (step==std::numeric_limits<std::int64_t>::max() ||
        f.fatigue_counter>std::numeric_limits<std::int64_t>::max()-1-step) {
        h.frame_fail(Error::CounterOverflow); return;
    }
    f.fatigue_counter=f.fatigue_counter+(1+step);
    b.fatigue_counter=static_cast<double>(f.fatigue_counter);
    b.fatigue_damage=static_cast<double>(f.fatigue_counter);
    h.set_fatigue_damage(f.fatigue_counter);
    h.fatigue_changed_signal();
    h.damage_fatigue(1); h.damage_fatigue(0); // no ended guard between sides.
    h.fatigue_animation(FatigueAnimation::Tick);
    f.fatigue_interval=1.0;
}
template<class Host> void fatigue_tick(Host& h) {
    auto& f=h.frame_state();
    f.fatigue_next=f.fatigue_next-delta; // constant PHYSICS_DELTA, not caller dt.
    if (!finite(h,f.fatigue_next)) return;
    if (f.fatigue_next>=0.0) return; // Strict <0, including the zero boundary.
    if (!f.fatigue_started) start_fatigue(h); else fatigue_damage(h);
    f.fatigue_next=f.fatigue_interval; // discard negative overshoot, never +=.
}
template<class Host> void advance_time(Host& h,double amount) {
    auto& f=h.frame_state();
    if (!finite(h,amount)) return;
    f.time_advance=f.time_advance+amount;
    if (!finite(h,f.time_advance)) return;
    const double left=f.fatigue_started?0.0:static_cast<double>(static_cast<float>(f.fatigue_next>0?f.fatigue_next:0.0));
    const double new_time=left-amount;
    if (new_time>0) f.fatigue_next=static_cast<double>(static_cast<float>(new_time));
    else { start_fatigue(h); f.fatigue_next=f.fatigue_interval; }
    finite(h,f.fatigue_next);
    if constexpr (requires { h.des_dirty_fatigue(); }) h.des_dirty_fatigue();
}
inline bool has_fatigue_started(const FrameState& f) { return f.fatigue_counter>0; }
inline double effective_time(const FrameState& f) { return (combat_delay+f.combat_time)+f.time_advance; }

template<class Host> void end_combat(Host& h) {
    auto& f=h.frame_state(); auto& b=h.state();
    if (b.fight_ended) return;
    b.fight_ended=true; f.context_fight_ended=true;
    b.winner=b.characters[1].cur_health<=0?0:1;
    const int sounds=h.round_sound_count(b.winner==0);
    if (sounds<=0) { h.frame_fail(Error::InvalidSoundCount); return; }
    if constexpr (requires { h.round_sound(sounds); }) (void)h.round_sound(sounds);
    else (void)h.integer(0,static_cast<std::int64_t>(sounds)-1);
    f.pending_deferred=true;
}
template<class Host> void force_lose(Host& h) {
    auto& f=h.frame_state(); auto& b=h.state();
    if (b.fight_ended) return;
    b.fight_ended=true; f.context_fight_ended=true; b.winner=1;
    f.pending_deferred=true; // Unlike endCombat, forceLose consumes no sound draw.
}
template<class Host> void flush_combat_end(Host& h) {
    auto& f=h.frame_state(); auto& b=h.state();
    f.phase=Phase::EndDeferred;
    f.pending_deferred=false; // before synchronous end signals.
    h.combat_end_signal(b.winner); h.round_result_signal(); h.disconnect_all();
    h.character_end(0); h.character_end(1);
    f.tick_timer_active=false; f.tick_timer_left=0.0;
    h.fatigue_animation(FatigueAnimation::Hide);
    b.fatigue_damage=0; h.set_fatigue_damage(0);
    if (b.winner==0) {
        b.characters[1].cur_health=0; h.health_ui(1);
        b.characters[0].cur_health=b.characters[0].cur_health>1?b.characters[0].cur_health:1.0;
        h.health_ui(0);
    } else {
        b.characters[0].cur_health=0; h.health_ui(0);
        b.characters[1].cur_health=b.characters[1].cur_health>1?b.characters[1].cur_health:1.0;
        h.health_ui(1);
    }
    ordered_pass(h,[&](EntityId id){h.item_end(id);});
    h.clear_end_lists();
}
template<class Host> void advance_context(Host& h,double dt) {
    auto& b=h.state();
    if (!increment(h,b.frame_counter)) return;
    b.time=b.time+dt;
    finite(h,b.time);
}
template<class Host> void idle(Host& h,double dt) {
    h.idle_tick(1,dt); h.flickers_tick(1,dt);
    h.idle_tick(0,dt); h.flickers_tick(0,dt);
    if (h.frame_state().native_frame_rng) h.step_critical_shake();
}
template<class Host> void timer_side(Host& h,std::uint8_t side,double dt) {
    h.character_timers(side,dt); h.buff_timers(side,dt); h.item_timers(side,dt);
}

template<class Host> void physics_tick(Host& h,double dt=delta) {
    auto& f=h.frame_state(); auto& b=h.state();
    if (!finite(h,dt)) return;
    if (f.pending_deferred) { flush_combat_end(h); f.phase=Phase::Returned; return; }
    if (b.fight_ended) { f.phase=Phase::Returned; return; }
    if (!b.activated) {
        f.phase=Phase::Waiting;
        if (f.track_hidden_log) h.defer_hidden_log();
        h.flush_deferred(); h.flush_idle_calls(); h.flush_deferred();
        if (b.training_start) {
            f.phase=Phase::AdvanceContext; advance_context(h,dt);
            h.begin_critical_shake(); // unconditional in this waiting branch.
            f.phase=Phase::Idle; idle(h,dt);
            h.flush_deferred(); h.flush_timed(); h.tick_motion(dt); h.flush_deferred();
            f.phase=Phase::Returned; return;
        }
        f.activate_countdown=f.activate_countdown-dt;
        if (!finite(h,f.activate_countdown)) return;
        if (f.activate_countdown<=0.0) {
            activate(h);
            if (f.replay_host) h.replay_before_idle(f.combat_time);
            h.run_opening_scene_delays(); h.tick_motion(dt);
        }
        h.flush_deferred(); f.phase=Phase::Returned; return;
    }
    if (f.native_frame_rng) h.begin_critical_shake();
    if (!increment(h,b.timer_pass_epoch)) return;
    f.in_timer_pass=true; f.phase=Phase::TimerSnapshot;
    h.snapshot_timer_mask(1); h.snapshot_timer_mask(0);
    f.phase=Phase::OpponentTimers; timer_side(h,1,dt);
    f.phase=Phase::Fatigue; fatigue_tick(h);
    f.phase=Phase::PlayerTimers; timer_side(h,0,dt);
    f.in_timer_pass=false;
    f.phase=Phase::AdvanceContext; advance_context(h,dt);
    f.in_item_pass=true;
    f.phase=Phase::OpponentCharacter; h.character_tick(1,dt);
    f.phase=Phase::OpponentItems; h.items_tick(1,dt);
    f.phase=Phase::AdvanceCombat; f.combat_time=f.combat_time+dt;
    if (!finite(h,f.combat_time)) return;
    b.combat_time=f.combat_time;
    f.phase=Phase::PlayerCharacter; h.character_tick(0,dt);
    f.phase=Phase::PlayerItems; h.items_tick(0,dt);
    f.in_item_pass=false;
    f.phase=Phase::Deferred;
    if (f.track_hidden_log) h.defer_hidden_log();
    h.flush_deferred(); h.flush_idle_calls();
    if (f.replay_host) h.replay_before_idle(f.combat_time);
    f.phase=Phase::Idle; idle(h,dt); h.flush_deferred();
    if (!f.context_fight_ended) {
        f.phase=Phase::FiresTimedMotion;
        h.fires_tick(delta); h.flush_timed(); h.tick_motion(dt);
    }
    if (!b.fight_ended && f.combat_time>f.max_time) { f.timed_out=true; force_lose(h); }
    if (f.pending_deferred) flush_combat_end(h);
    h.flush_deferred(); f.phase=Phase::Returned;
}

template<class Host, class Schedule = std::nullptr_t> Outcome run(Host& h, Schedule schedule = nullptr) {
    auto& f=h.frame_state(); auto& b=h.state();
    if (!f.started) { h.frame_fail(Error::NotStarted); return {Stop::NotRun,0,false,false,false,false,false}; }
    const std::int64_t max_ticks=b.options.max_ticks>0?b.options.max_ticks:20000;
    const std::uint64_t gate=b.options.formal_ev_gate>0?static_cast<std::uint64_t>(b.options.formal_ev_gate):25000;
    while (!b.fight_ended && f.driver_ticks<max_ticks) {
        // Only B1 supplies a scheduler. Leave at least one real tick for the
        // phase callbacks and the original post-tick budget/terminal checks.
        if constexpr (requires { schedule(max_ticks,gate); }) {
            if (!h.good()) break;
            schedule(max_ticks-f.driver_ticks-1,gate);
        }
        if constexpr(requires { h.observe_tick(); })h.observe_tick();
        physics_tick(h,delta);
        if (f.replay_host && b.activated) h.apply_host_draws(f.combat_time);
        if (!increment(h,f.driver_ticks)) break;
        b.tick_count=f.driver_ticks;
        // Native C API checks strictly > after tick+host draws, even if this
        // same tick reached natural end. Do not silently accept a capped fight.
        if (h.event_count()>gate) { f.event_capped=true; break; }
    }
    f.max_ticks_hit=!b.fight_ended && !f.event_capped && f.driver_ticks>=max_ticks;
    if (b.fight_ended && !f.timed_out && !f.event_capped && (b.winner<0 || b.winner>1)) {
        h.frame_fail(Error::InvalidTerminal); return {Stop::Running,f.driver_ticks,false,false,false,false,f.pending_deferred};
    }
    f.stop=f.event_capped?Stop::EventGate:f.timed_out?Stop::TimedOut:b.fight_ended?Stop::Natural:f.max_ticks_hit?Stop::MaxTicks:Stop::Running;
    // No extra flush here. Native wrapper can stop with pending end work after
    // activation/pre-activation death; its observable terminal must be retained.
    return {f.stop,f.driver_ticks,f.stop==Stop::Natural,f.timed_out,f.event_capped,f.max_ticks_hit,f.pending_deferred};
}

} // namespace static_v1::frame
