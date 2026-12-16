#pragma once
#include "runtime/host_runner_types.hpp"
#include "runtime/des_snapshot.hpp"
#include "runtime/kernel_result.hpp"
#include "runtime/observation.hpp"
#include "runtime/assembly_observation.hpp"
#include "runtime/debug_events.hpp"
#include <cstring>
#include <memory>
#include <type_traits>

namespace static_v1::kernel_runner {

inline bool replay_domain(const startup::ReplayConfig& config) noexcept {
    const auto bounded = [](double value) {
        return rng_entry::argument(value) == rng_entry::Status::ok;
    };
    if (!bounded(config.util_time) || !bounded(config.idle[0]) || !bounded(config.idle[1])) return false;
    for (std::uint16_t n = 0; n < config.flicker_count; ++n) {
        const auto& f = config.flickers[n];
        if (!bounded(f.position) || !bounded(f.speed) || !bounded(f.length)) return false;
        for (double limit : f.limits) if (!bounded(limit)) return false;
    }
    for (std::uint16_t n = 0; n < config.pending_count; ++n)
        if (!bounded(config.pending[n].left) || !bounded(config.pending[n].first_physics)) return false;
    return true;
}

inline void observe(const kernel::Runtime& h, std::uint32_t phase, std::int64_t tick) {
    if (!phase) observation::before_tick(tick);
    else observation::capture(h, phase, tick);
}

template<class Host>
void materialize_debug_host(HostRunArgs& args, const Host& h) {
    if (!args.debug_events_requested) return;
    const auto& store = h.event.events;
    args.debug_rows->reserve(store.logged_count);
    for (std::uint32_t i = 0; i < store.logged_count; ++i) {
        const auto& event = *store.get(store.logged[i]);
        DebugRow row;
        row.line = debug::line(h, event);
        if (args.debug_origins_requested) {
            row.item_status = debug::item_origin(h, event, &row.identifier, row.cell);
        }
        row.gem_status = debug::gem_origin(h, event, &row.gem, &row.host, row.coordinates);
        args.debug_rows->push_back(std::move(row));
    }
}

template<class Host>
int execute_host_impl(battle::BattleState& state, Host& h, HostRunArgs& args, bool restored_from_snapshot = false) {
    h.event.events.record_logged = (args.record_logged || args.emit_events || args.debug_events_requested);
    const auto fail = [&](int error) {
        *args.last_error = error;
        if (args.output) std::memset(args.output, 0, sizeof(*args.output));
        return error;
    };
    if constexpr (std::is_same_v<Host, kernel::Runtime>) {
        h.observer_hook = observation::state.enabled ? observe : nullptr;
    } else {
        h.observer_hook = nullptr;
    }
    if (!restored_from_snapshot) {
        if (args.generated_backend) h.reset_generated_scalar_rules();
        const bool strict_visual = (args.mode == 0);
        h.retain_visual_rng = strict_visual;
        h.visuals.initialize(args.training, args.training, args.training ? (args.options->label_rng_enabled ? 0 : 3) : 0);
        h.visuals.retain_rng = strict_visual;
        h.frames.native_frame_rng = strict_visual ? args.training : false;
        const auto assembled = battle::assemble(*args.scene, state, h);
        if (!assembled) return fail(-200 - int(assembled.error));
        if constexpr (!std::is_same_v<Host, kernel::Runtime>) {
            if (args.mode == 1 && !args.request && !args.emit_events && !args.debug_events_requested && h.good()) {
                if (args.snapshot_cache) {
                    if (!*args.snapshot_cache) *args.snapshot_cache = new DesSnapshotCache();
                    (void)static_cast<DesSnapshotCache*>(*args.snapshot_cache)->capture(
                        state, h, args.scene->sides[0].source, args.scene->sides[1].source, args.prepared);
                } else if (args.snapshot_slot) {
                    if (!*args.snapshot_slot) *args.snapshot_slot = new DesOpeningSnapshot();
                    (void)static_cast<DesOpeningSnapshot*>(*args.snapshot_slot)->capture(
                        state, h, args.scene->sides[0].source, args.scene->sides[1].source);
                }
            }
        }
    }
    if constexpr (std::is_same_v<Host, kernel::Runtime>) {
        observation::capture(h, observation::post_assembly, -1);
        assembly::candidate::capture(h, 1);
    }
    if (args.request) {
        startup::ReplayConfig config;
        const auto converted = replay_input::convert(*args.request, *args.options, config, args.host_draws);
        if (!converted) return fail(-700 - int(converted.error));
        if (!replay_domain(config)) return fail(args.unsupported_numeric_domain);
        h.install(config);
    } else {
        args.host_draws->rows.clear();
        h.install_empty();
    }
    h.install_host_draws(args.host_draws->view(), args.request && args.request->entry == replay_input::Entry::HostPhases);
    if (!h.good()) return fail(-300 - 1000 * int(h.failure.domain) - int(h.failure.code));
    if constexpr (std::is_same_v<Host, kernel::Runtime>) {
        observation::capture(h, observation::post_replay_injection, -1);
        assembly::candidate::capture(h, 2);
    }
    bool terminal_natural = false;
    frame::Stop terminal_stop = frame::Stop::NotRun;
    if (args.mode == 1 || args.mode == 3) {
        const auto des_out = h.run_des(args.mode == 3, args.grid_options);
        *args.des_dispatches = des_out.dispatches;
        *args.des_refreshes = des_out.refreshes;
        if (!h.good()) return fail(-300 - 1000 * int(h.failure.domain) - int(h.failure.code));
        terminal_natural = des_out.natural;
        terminal_stop = h.frames.stop;
    } else {
        frame::start(h);
        if (!h.good()) return fail(-300 - 1000 * int(h.failure.domain) - int(h.failure.code));
        if constexpr (std::is_same_v<Host, kernel::Runtime>) {
            observation::capture(h, observation::post_prepare, -1);
            assembly::candidate::capture(h, 3);
        }
        const auto terminal = frame::run(h);
        if constexpr (std::is_same_v<Host, kernel::Runtime>) {
            observation::capture(h, observation::post_tick_loop, h.frames.driver_ticks);
        }
        if (!h.good()) return fail(-300 - 1000 * int(h.failure.domain) - int(h.failure.code));
        terminal_natural = terminal.natural;
        terminal_stop = terminal.stop;
    }
    if (h.event.error != events::Error::none || h.event.events.error != events::Error::none)
        return fail(-500 - int(h.event.error) - int(h.event.events.error));
    const bool capped = terminal_stop == frame::Stop::MaxTicks || terminal_stop == frame::Stop::TimedOut ||
                        terminal_stop == frame::Stop::EventGate;
    if (!terminal_natural && (args.require_natural || !capped)) return fail(-400 - int(terminal_stop));
    if (args.emit_events) {
        if (!*args.log) *args.log = std::make_unique<Writer>(true);
        else (*args.log)->reset(true);
        const auto status = (*args.log)->write_logged(h.event.events);
        if (status != compact_events::Status::ok) return fail(-600 - int(status));
        *args.encoded = true;
        for (std::size_t i = 0; i < (*args.log)->size(); ++i)
            *args.batch_log_digest = (*args.batch_log_digest ^ (*args.log)->data()[i]) * 1099511628211ULL;
        *args.batch_log_bytes += (*args.log)->size();
        *args.batch_log_events += (*args.log)->count();
    }
    *args.events_ptr = &h.event.events;
    const auto result = kernel::extract(h);
    materialize_debug_host(args, h);
    if constexpr (std::is_same_v<Host, kernel::Runtime>) {
        observation::capture(h, observation::post_result, h.frames.driver_ticks);
    }
    static_assert(sizeof(result) == sizeof(*args.output));
    std::memcpy(args.output, &result, sizeof(result));
    *args.complete = true;
    const int host_status = h.host_draw_status();
    if (host_status < 0) {
        *args.last_error = host_status;
        return host_status;
    }
    return 1;
}

template<bool IsStrictA>
int run_host_impl(void*& slot, battle::BattleState& state, HostRunArgs& args) {
    using Host = kernel::RuntimeImpl<IsStrictA>;
    if constexpr (!IsStrictA) {
        if (slot && args.mode == 1 && !args.request && !args.emit_events && !args.debug_events_requested) {
            auto* h = static_cast<Host*>(slot);
            if (args.snapshot_cache && *args.snapshot_cache) {
                auto* cache = static_cast<DesSnapshotCache*>(*args.snapshot_cache);
                bool defer_capture = false;
                const bool adaptive = args.training && !args.record_logged && !args.debug_origins_requested &&
                                      !args.snapshot_slot && !args.skip_seed_restore;
                if (cache->restore(state, *h, *args.options, args.scene->sides[0].source, args.scene->sides[1].source,
                                   args.lookup, args.skip_seed_restore, adaptive ? &defer_capture : nullptr)) {
                    if (args.has_state) *args.has_state = true;
                    return execute_host_impl(state, *h, args, true);
                }
                // Only suppress capture for this invocation. Revalidate the current
                // input and rebuild through the normal cold path below.
                if (defer_capture) args.snapshot_cache = nullptr;
            } else if (args.snapshot_slot && *args.snapshot_slot) {
                auto* snap = static_cast<DesOpeningSnapshot*>(*args.snapshot_slot);
                if (snap->restore(state, *h, *args.options, args.scene->sides[0].source, args.scene->sides[1].source)) {
                    if (args.has_state) *args.has_state = true;
                    return execute_host_impl(state, *h, args, true);
                }
            }
        }
    }
    if (!args.scene->validated) {
        input::SceneView validated_scene;
        const auto input = input::validate_c_api(
            args.scene->sides[0].source, args.scene->sides[1].source, args.options,
            {kernel::admitted_kinds, catalog::kDefaultSockets}, input::Limits{}, validated_scene);
        if (!input) {
            *args.last_error = -100 - int(input.error);
            if (args.output) std::memset(args.output, 0, sizeof(*args.output));
            return *args.last_error;
        }
        bool generated_backend = false;
        if (!kernel::select_rule_backend(validated_scene, generated_backend)) {
            *args.last_error = -150;
            if (args.output) std::memset(args.output, 0, sizeof(*args.output));
            return *args.last_error;
        }
        args.generated_backend = generated_backend;
        const auto begun = battle::begin(validated_scene, state, args.training);
        if (!begun) {
            *args.last_error = -200 - int(begun.error);
            if (args.output) std::memset(args.output, 0, sizeof(*args.output));
            return *args.last_error;
        }
        if (args.has_state) *args.has_state = true;
        if (!slot) slot = new Host(state, args.generated_backend);
        else static_cast<Host*>(slot)->reset(args.generated_backend);
        const_cast<input::SceneView&>(*args.scene) = validated_scene;
        return execute_host_impl(state, *static_cast<Host*>(slot), args, false);
    }
    const auto begun = battle::begin(*args.scene, state, args.training);
    if (!begun) {
        *args.last_error = -200 - int(begun.error);
        if (args.output) std::memset(args.output, 0, sizeof(*args.output));
        return *args.last_error;
    }
    if (args.has_state) *args.has_state = true;
    if (!slot) slot = new Host(state, args.generated_backend);
    else static_cast<Host*>(slot)->reset(args.generated_backend);
    return execute_host_impl(state, *static_cast<Host*>(slot), args, false);
}

template<bool IsStrictA>
void destroy_host_impl(void* slot) noexcept {
    delete static_cast<kernel::RuntimeImpl<IsStrictA>*>(slot);
}

inline void destroy_des_snapshot_impl(void* slot) noexcept {
    delete static_cast<DesOpeningSnapshot*>(slot);
}

inline bool match_des_snapshot_impl(const void* slot, const abi::PackedSide* player,
                                    const abi::PackedSide* opponent) noexcept {
    return slot && static_cast<const DesOpeningSnapshot*>(slot)->matches(player, opponent);
}

inline void destroy_des_snapshot_cache_impl(void* slot) noexcept {
    delete static_cast<DesSnapshotCache*>(slot);
}

inline bool match_des_snapshot_cache_impl(const void* slot, const abi::PackedSide* player,
                                          const abi::PackedSide* opponent) noexcept {
    return slot && static_cast<const DesSnapshotCache*>(slot)->matches(player, opponent);
}

} // namespace static_v1::kernel_runner
