// Generated B1 only. The caller applies the common observer, deferred work,
// hidden log and event-gate guards and reserves one real physics tick.
bool grid_wait_prefix(std::int64_t budget) {
    if (budget <= 0 || s.activated || !visuals.charge_motions.empty()) return false;
    auto& calls = visuals.host_timed;
    std::int64_t n = 0;
    if (s.training_start) {
        // frame::start schedules Clash then Activate. Leave both callbacks
        // to flush_timed, including the elapsed time of the other call on
        // the Clash frame. NullRuntime's idle and flicker methods are inert.
        if (particle_draw_state.before_physics != 0 || calls.empty() || calls.size() > 2 ||
            s.frame_counter > std::numeric_limits<std::int64_t>::max() - budget) return false;
        const bool clash = calls.size() == 2;
        const auto matches = [](const visual::TimedCall& call, frame::TrainingCallback method) {
            return call.kind == visual::TimedKind::host && call.subject == 65534 &&
                   call.method == unsigned(method) && call.bind == 0;
        };
        if (!matches(calls.back(), frame::TrainingCallback::Activate) ||
            (clash && !matches(calls.front(), frame::TrainingCallback::Clash))) return false;
        double activate_left = calls.back().left;
        double clash_left = clash ? calls.front().left : 0.0;
        double time = s.time;
        for (; n < budget; ++n) {
            const double next_clash = clash ? visual::f32(clash_left - visual::physics_delta) : 0.0;
            if (next_clash < 0.0) break;
            const double next_activate = visual::f32(activate_left - visual::physics_delta);
            if (next_activate < 0.0) break;
            clash_left = next_clash;
            activate_left = next_activate;
            time += frame::delta;
        }
        if (!n) return false;
        if (clash) calls.front().left = clash_left;
        calls.back().left = activate_left;
        s.time = time;
        s.frame_counter += n;
    } else {
        // Non-training waits use a binary64 countdown and do not advance
        // the context clock. Their activation test includes exact zero.
        if (!calls.empty()) return false;
        double left = frames.activate_countdown;
        for (; n < budget; ++n) {
            const double next = left - frame::delta;
            if (next <= 0.0) break;
            left = next;
        }
        if (!n) return false;
        frames.activate_countdown = left;
    }
    frames.phase = frame::Phase::Returned;
    frames.driver_ticks += n;
    s.tick_count = frames.driver_ticks;
    return true;
}

// Match rule_tick_charge_path's binary64 add and binary32 rounding exactly.
static F64 grid_charge_step(F64 elapsed) noexcept {
    return numeric::f32_d(numeric::add(elapsed, frame::delta));
}

bool grid_charge_limit(std::int64_t& n) {
    const auto& motions = visuals.charge_motions;
    if (motions.empty()) return true;
    // Probing a future frame must not introduce a new sticky FP exception
    // if an earlier callback ends combat before the motion pass. With the
    // bounded clocks below, the only possible exception is inexact.
#if defined(__SSE__) || defined(_M_X64)
    constexpr unsigned precision = _MM_MASK_INEXACT | _MM_EXCEPT_INEXACT;
    if ((_mm_getcsr() & precision) != precision) return false;
#else
    return false;
#endif
    const auto clock_ok = [](F64 value) {
        const auto bits = std::bit_cast<std::uint64_t>(value);
        return bits == 0 || (bits >= std::bit_cast<std::uint64_t>(0x1p-126) &&
                             bits <= std::bit_cast<std::uint64_t>(0x1p126));
    };
    auto limit = n;
    for (std::size_t i = 0; i < motions.size(); ++i) {
        const auto* state = motions[i].charge;
        if (!state || !state->active || state->next_cell < 2 ||
            std::size_t(state->next_cell) > state->inventory_cells.size()) return false;
        // The generated sender registers a fresh token once. An aliased
        // motion would advance that token twice during the same frame.
        for (std::size_t j = 0; j < i; ++j)
            if (motions[j].charge == state) return false;
        const auto index = std::size_t(state->next_cell - 2);
        if (index >= state->callback_delays.size()) return false;
        const auto delay = state->callback_delays[index];
        auto elapsed = state->elapsed;
        if (!clock_ok(elapsed) || !clock_ok(delay)) return false;
        for (std::int64_t k = 0; k < limit; ++k) {
            elapsed = grid_charge_step(elapsed);
            if (!numeric::lt(elapsed, delay)) { limit = k; break; }
        }
        if (!limit) break;
    }
    n = limit;
    return true;
}

// No callbacks between limit and commit. The final prefix may be shorter.
// No motion enters a cell, so order, active flags and membership are stable.
void grid_charge_commit(std::int64_t n) {
    for (const auto& motion : visuals.charge_motions) {
        auto elapsed = motion.charge->elapsed;
        for (std::int64_t k = 0; k < n; ++k) elapsed = grid_charge_step(elapsed);
        motion.charge->elapsed = elapsed;
    }
}
