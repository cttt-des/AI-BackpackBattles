// Generated B1. An event is a frame that may run a callback. Only advance
// the strictly passive prefix here. In particular, a timer callback can change
// the speed or stun of an item that has not had its turn in this same frame.
struct GridSources {
    std::size_t objects = 0;
    std::vector<rule_timers::TimerId> timers;
    struct Countdown { double* left; double step; };
    std::vector<Countdown> passive;
};

void grid_refresh(GridSources& sources) {
    des_cooldown_items.clear();
    sources.timers.clear();
    const auto collect = [&](EntityId id) {
        if (s.item(id).cooldown_active) des_cooldown_items.push_back(id);
        // Include stopped members. A restart changes eligibility, not membership.
        if (const auto* list = generated_timers.owner_list(id))
            sources.timers.insert(sources.timers.end(), list->begin(), list->end());
    };
    for (const auto side : {1, 0}) {
        for (auto id : s.sides[side].inventory) {
            collect(id);
            for (auto gem : gems(id)) if (gem != no_entity) collect(gem);
        }
    }
    // new_item_timer appends a new object even on a same-name replacement.
    // Entries removed from the owner list must not be ticked via an old ID.
    sources.objects = generated_timers.object_count();
    des_cooldown_list_valid = true;
}

void grid_advance(GridSources& sources, std::int64_t budget) {
    // Count by repeated binary64 subtraction, never by rounding left/speed.
    // Probe without mutating state so a boundary frame is never half applied.
    constexpr double dt = frame::delta;
    auto n = std::min<std::int64_t>(budget, 60);
    if (s.timer_pass_epoch > std::numeric_limits<std::int64_t>::max() - n ||
        s.frame_counter > std::numeric_limits<std::int64_t>::max() - n) return;
    const auto epoch = s.timer_pass_epoch + 1;
    auto& passive = sources.passive;
    passive.clear();
    const auto add = [&](double& left, double step = frame::delta, bool inclusive = false) {
        double v = left;
        for (std::int64_t k = 0; k < n; ++k) {
            v -= step;
            if (inclusive ? v <= 0.0 : v < 0.0) { n = k; break; }
        }
        passive.push_back({&left, step});
    };
    double combat = frames.combat_time;
    for (std::int64_t k = 0; k < n; ++k) {
        combat += dt;
        if (combat > frames.max_time) { n = k; break; }
    }
    add(frames.fatigue_next);
    for (auto& c : s.characters) {
        if (c.tick_timer_active) add(c.tick_timer_left);
        if (c.rage_active) add(c.rage_left);
        if (c.invul_active) add(c.invul_left);
        if (c.auto_rage_active) add(c.auto_rage_left);
        for (auto& b : c.buff) if (b.timer.active) {
            if (b.timer_first_pass > epoch) return;
            add(b.timer.time_left);
        }
        // On the frame stun ends the item pass already sees an unstunned side.
        if (c.stunned_duration > 0.0) {
            double left = c.stunned_duration;
            for (std::int64_t k = 0; k < n; ++k) {
                left -= dt;
                if (left <= 0.0) { n = k; break; }
            }
        }
        if (!n) return;
    }
    for (auto id : sources.timers) {
        auto* t = generated_timers.state(id);
        if (!t) return;
        if (t->stopped) continue;
        if (t->context_attached && t->first_pass > epoch) return;
        add(t->left);
        if (!n) return;
    }
    for (auto id : des_cooldown_items) {
        auto& item = s.item(id);
        if (s.characters[item.side].stunned_duration > 0.0) continue;
        if (item.cooldown_blocked_epoch >= epoch) return;
        add(item.trigger_time, dt * (item.placed ? get_speed(id) : 1.0), true);
        if (!n) return;
    }
    // No rule, observer or RNG call can see an intermediate state in this span.
    for (const auto& timer : passive) {
        double v = *timer.left;
        for (std::int64_t k = 0; k < n; ++k) v -= timer.step;
        *timer.left = v;
    }
    snapshot_timer_mask(1);
    snapshot_timer_mask(0);
    for (std::int64_t k = 0; k < n; ++k) {
        s.time += dt;
        character_tick(1, dt);
        frames.combat_time += dt;
        character_tick(0, dt);
    }
    s.combat_time = frames.combat_time;
    s.timer_pass_epoch += n;
    s.frame_counter += n;
    frames.driver_ticks += n;
    s.tick_count = frames.driver_ticks;
}

des::Outcome run_grid_des(bool full_refresh) {
    des::Outcome out{};
    if (retain_visual_rng || visuals.retain_rng ||
        (startup_storage.phase != startup::Phase::Empty &&
         (startup_storage.phase != startup::Phase::Installed || startup_storage.replay_present()))) {
        des_fail(des::Error::InvalidOptions);
        out.error = des::Error::InvalidOptions;
        out.stop = des::Stop::Failed;
        return out;
    }
    if (startup_storage.phase == startup::Phase::Empty) install_empty();
    frames.native_frame_rng = visuals.native_frame_rng = false;
    des_cooldown_list_valid = false;
    GridSources sources;
    if (good()) frame::start(*this);
    if (!good()) {
        out.error = des::Error::HostFailure;
        out.stop = des::Stop::Failed;
        return out;
    }
    const auto terminal = frame::run(*this, [&](std::int64_t budget, std::uint64_t gate) {
        ++out.dispatches;
        if (!s.activated || budget <= 0 || frames.pending_deferred ||
            frames.context_fight_ended || frames.replay_host || observer_hook ||
            event_count() > gate || des_has_deferred() || hidden_log_pending ||
            (frames.track_hidden_log && (hidden_previous != hidden_written || hidden_rendered != hidden_written)) ||
            !visuals.host_timed.empty() || !visuals.charge_motions.empty()) return;
        if (full_refresh || !des_cooldown_list_valid || sources.objects != generated_timers.object_count()) {
            grid_refresh(sources);
            ++out.refreshes;
        }
        grid_advance(sources, budget);
    });
    out.virtual_ticks = terminal.ticks;
    out.time = terminal.ticks * frame::delta;
    if (!good()) {
        out.error = des::Error::HostFailure;
        out.stop = des::Stop::Failed;
        return out;
    }
    out.natural = terminal.natural;
    out.timed_out = terminal.timed_out;
    out.stop = terminal.natural ? des::Stop::Natural :
        terminal.event_capped ? des::Stop::EventGate : terminal.timed_out ? des::Stop::TimedOut :
        terminal.max_ticks_hit ? des::Stop::MaxTicks : des::Stop::Failed;
    return out;
}
