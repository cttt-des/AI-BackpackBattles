// Ported common source: frozen stage0/core_frame.inc; new layout/rule admission is separately gated.
// Included inside kernel::Runtime. Shared typed mechanisms, strict-A scheduling.
frame::FrameState& frame_state() { return frames; }
std::int64_t trigger_priority(EntityId id) { return generated_backend?generated::dispatch_getTriggerPriority<Runtime>[s.item(id).item_id](*this,id):item_rules::priority(kind(id)); }
void frame_fail(frame::Error error) { stop(Domain::frame, unsigned(error)); }
bool startup_ok() const { return good(); }
void check_startup(startup::Status status) {
    if (status != startup::Status::ok) stop(Domain::startup, unsigned(status), startup_storage.error_entity);
}
void install(const startup::ReplayConfig& replay) { check_startup(startup_storage.install_replay(*this, replay)); }
void install_empty() { check_startup(startup_storage.install_empty(*this)); }
void configure_replay_modes(bool native_frame, bool scene_delays, int label_mode, double util_time) {
    visuals.native_frame_rng = native_frame; visuals.native_scene_delays = scene_delays;
    if (label_mode >= 0) visuals.label_mode = label_mode;
    replay_util_time = util_time; frames.native_frame_rng = native_frame;
}
void restore_engine_rng(const visual::EngineReplay& replay, bool activating) {
    checked_visual(visuals.restore_engine_rng(s, replay, activating));
}
void reset_critical_shake() { rule_particle_reset();checked_visual(visuals.reset_critical_shake()); }
void restore_replay_visual(const visual::ReplayVisual& replay) { checked_visual(visuals.restore_replay_visual(s, replay)); }
bool prepare_hidden_log(std::span<const EntityId> items) {
    // CoreCombatLog.prepareHiddenLog,shard_05:512. Descriptor string identity
    // is resolved once in the global readonly catalog,never in the hot log.
    hidden_written=hidden_previous=hidden_rendered=0;hidden_next=0;hidden_rows.clear();
    for(const auto id:items)if(hidden_log_kinds[s.item(id).item_id]) {
        // Hidden replay uses every logged row to position its RNG draws. The
        // count-only activation and stack shortcuts would bypass on_log even
        // for unrelated items. Keep internal rows for this fight only. The
        // host resets record_logged on every entry, including snapshot hits.
        if constexpr (!IsStrictA) event.events.record_logged = true;
        return true;
    }
    return false;
}
bool prepare_start() { const auto hidden = startup_storage.prepare_start(*this); check_startup(startup_storage.error); return hidden; }
std::span<const EntityId> ordered_items() { return startup_storage.ordered_items(); }
void prepare_items() { check_startup(startup_storage.prepare_items(*this)); }
void activate_begin() { check_startup(startup_storage.activate_begin(*this)); }
void schedule_training(frame::TrainingCallback callback, double delay) {
    if constexpr (!IsStrictA) { if (des_scheduler) { des_schedule(callback, delay); return; } }
    checked_visual(visuals.call_delayed_host(65534, unsigned(callback), 0, delay));
}
void combat_started() { s.phase = battle::Phase::Activate; }
void begin_critical_shake() { rule_particle_begin();checked_visual(visuals.begin_critical_frame()); }
void idle_tick(std::uint8_t side, double dt) { checked_visual(visuals.tick_idle(s, side, dt)); }
void flickers_tick(std::uint8_t side, double dt) { checked_visual(visuals.tick_flickers(s, side, dt)); }
void step_critical_shake() { rule_particle_step();checked_visual(visuals.step_critical_shake(s)); }
void run_opening_scene_delays() { checked_visual(visuals.run_opening_scene_delays(s)); }
void rule_register_charge_motion(EntityId self,ChargeRef charge) {
    checked_visual(visuals.register_charge_motion(self,charge));
    if constexpr (!IsStrictA) des_dirty_charge();
}
void tick_motion(double dt) {
    checked_visual(visuals.tick_motions(s,dt,[this](EntityId self,ChargeRef charge,double delta) {
        rule_tick_charge_path(self,charge,delta);
        return charge.value->active; // Source live token field,not Host status.
    }));
}
void flush_timed() {
    checked_visual(visuals.flush_timed(s, [this](const visual::TimedCall& call) {
        if (call.method > unsigned(frame::TrainingCallback::Activate)) return false;
        frame::delayed(*this, static_cast<frame::TrainingCallback>(call.method)); return true;
    }));
}
void fires_tick(double) { /* No selected kind registers LibraryFire. */ }
void defer_hidden_log() { hidden_log_pending=true; }
void replay_hidden_log() {
    // Original deferred replayHiddenLogEvent,shard_05:535. It renders one row
    // only after the number of written rows was stable for a complete call.
    if(hidden_previous==hidden_written&&hidden_rendered<hidden_written) {
        ++hidden_rendered;
        if(hidden_next<hidden_rows.size()&&hidden_rows[hidden_next]==hidden_rendered) {
            ++hidden_next;
            if(flip(0.001))(void)integer(0,3);
        }
    }
    hidden_previous=hidden_written;
}
void flush_deferred() {
    // In the admitted closure,stamina requests precede the frame's one hidden
    // log request;neither callback enqueues a further deferred target. General
    // CoreContext.defer/idle callbacks remain separate admission obligations.
    for (auto& c : s.characters) if (c.stamina_update_queued) {
        c.stamina_update_queued = false;
        double limit = c.base_max_stamina;
        for (auto id : s.sides[c.side].inventory) if (kind(id) == Kind::StaminaSack) limit += 1.0;
        c.max_stamina = limit;
        c.cur_stamina = limit;
    }
    // CoreContext.flushDeferred does not flush CoreCombat._pending_deferred.
    // That flag is consumed at the explicit frame sites,after the idle phase.
    if(hidden_log_pending) {hidden_log_pending=false;replay_hidden_log();}
    rule_card_flush_starts();
}
void flush_idle_calls() {rule_flush_blinding_idle_calls();}
void install_host_draws(std::span<const replay_input::HostDraw> rows,bool enabled) {
    replay_host_draws=rows;replay_host_next=0;replay_host_invalid=false;frames.replay_host=enabled;
}
void consume_host_draws(double combat_time,replay_input::HostPhase phase) {
    // engine_wrapper.cpp:1088-1105. Empty/exhausted/invalid/ended calls return
    // before the floating tick calculation;do not replace range draws by PCG
    // discards or add state fields that are absent from the recording ABI.
    if(replay_host_invalid||replay_host_next>=replay_host_draws.size()||frames.context_fight_ended)return;
    const I64 tick=std::llround(combat_time*60.0);
    while(replay_host_next<replay_host_draws.size()) {
        const auto& row=replay_host_draws[replay_host_next];
        if(row.tick>tick||(row.tick==tick&&unsigned(row.phase)>unsigned(phase)))return;
        if(row.tick!=tick||row.phase!=phase||s.rng.core.get_state()!=row.before) {
            replay_host_invalid=true;return;
        }
        (void)s.rng.core.randf_range(10.0,30.0);
        if(s.rng.core.get_state()!=row.after) {replay_host_invalid=true;return;}
        ++replay_host_next;
    }
}
void replay_before_idle(double combat_time) {consume_host_draws(combat_time,replay_input::HostPhase::before_idle);}
void apply_host_draws(double combat_time) {consume_host_draws(combat_time,replay_input::HostPhase::after_tick);}
int host_draw_status() const {
    return !replay_host_invalid&&replay_host_next==replay_host_draws.size()?0:-int(replay_host_next)-2;
}
void fatigue_animation(frame::FatigueAnimation) {}
void fatigue_sound() {} // Actual CoreHooks.playFatigueSound is empty; no call-site RNG.
void fatigue_start_signal() { event.bus.emit(*this, no_entity, 100, arguments(no_event)); }
void fatigue_changed_signal() { event.bus.emit(*this, no_entity, 101, arguments(no_event)); }
void set_fatigue_damage(std::int64_t amount) {
    published_fatigue_min_damage=amount;
    fatigue_source.min_damage = fatigue_source.max_damage = double(amount);
}
void damage_fatigue(std::uint8_t side) { damage::take_damage(*this, side, fatigue_source, no_event); }
int round_sound_count(bool won) { return visual::Runtime::sound_count(s.characters[0].char_class, won ? 1 : 2); }
std::uint64_t event_count() const { return event.events.logged_count; }
// These are Native GdObj signals,not CoreEventBus names. Under the fixed
// Packed/options/replay ABI no CoreCombat native connection is constructed;
// production emit_signal returns immediately on its null conns_head_.
// Frozen source: gd_rt.cpp:1234; shard_03.cpp:971-972. Newly reachable native
// connection constructors must be implemented or rejected at admission.
void combat_end_signal(int) {}
void round_result_signal() {}
void disconnect_all() { event.bus.disconnect_all(); }
void clear_end_lists() {
    // CoreCombat.combatEndDeferred clears the SAME Context header only AFTER
    // all item.combatEnd callbacks. No prepare/tick path clears this map.
    clear_context_rope_speedups();
    clear_context_cube_advanced();
    generated_sandbag_active=false;
}
void rebuild_timer_seen(EntityId) {} // Current 3539 implementation is empty.
void snapshot_timer_mask(std::uint8_t side) {
    auto& c = s.characters[side];
    c.physics_timer_mask = (c.tick_timer_active ? 1 : 0) | (c.rage_active ? 2 : 0) |
        (c.invul_active ? 4 : 0) | (c.auto_rage_active ? 8 : 0);
}
void character_on_tick(std::uint8_t side) {
    auto& c = s.characters[side];
    if (c.tick_counter % 2 == 0) {
        const auto amount = c.buff[2].amount;
        if (amount > 0) damage::heal(*this, side, double(amount), damage::Origin::counter(102), no_event);
    } else {
        const auto amount = c.buff[8].amount;
        if (amount > 0) {
            c.poison_source.min_damage = c.poison_source.max_damage = double(amount);
            damage::take_damage(*this, side, c.poison_source, no_event);
        }
    }
    ++c.tick_counter;
}
void character_timers(std::uint8_t side, double dt) {
    auto& c = s.characters[side];
    if (c.tick_timer_active && (c.physics_timer_mask & 1)) {
        c.tick_timer_left -= dt;
        if (c.tick_timer_left < 0) { c.tick_timer_left += 1.0; character_on_tick(side); }
    }
    if(c.rage_active&&(c.physics_timer_mask&2)) {
        c.rage_left-=dt;
        if(c.rage_left<0.0) {c.rage_active=false;end_battle_rage(side);}
    }
    if (c.invul_active && (c.physics_timer_mask & 4)) {
        c.invul_left -= dt;
        if (c.invul_left < 0) {
            c.invul_active = false; c.invul_left = -1;
            rule_character_invulnerability_ended(side);
        }
    }
    if(c.auto_rage_active&&(c.physics_timer_mask&8)) {
        c.auto_rage_left-=dt;
        if(c.auto_rage_left<0.0) {
            c.auto_rage_left=-1.0;c.auto_rage_active=false;
            start_battle_rage(side,c.auto_rage_item,4.0);
        }
    }
}
void buff_timers(std::uint8_t side, double dt) {
    for (int type = 100; type <= 110; ++type) {
        const auto r = stacks.tick(*this, side, type, dt);
        if (!r) { stop(Domain::buff, unsigned(r.status)); return; }
    }
}
void item_timer_tick(EntityId id, double dt) {
    if(generated_backend) {
        if(generated_timers.tick_owner(*this,id,dt)!=rule_timers::Status::ok)
            stop(Domain::rule,221,id);
        return;
    }
    auto& i = s.item(id); const auto count = i.timer_count;
    for (unsigned n = 0; n < count; ++n) {
        auto& timer = i.timers[n]; auto& epoch = item_epochs[id - 2][n];
        if (!timer.active || s.timer_pass_epoch < epoch.first) continue;
        timer.time_left -= dt;
        if (timer.time_left < 0) {
            if (timer.one_shot) {
                epoch.member = frames.in_timer_pass && epoch.first <= s.timer_pass_epoch ? s.timer_pass_epoch : -1;
                timer.active = false; timer.time_left = -1;
            } else timer.time_left += timer.wait_time;
            dispatch(timer.target, timer.callback, arguments(no_event));
        }
    }
}
#include "core_grid_index.inc"

void item_timers(std::uint8_t side, double dt) {
    if constexpr (!IsStrictA) {
        if (grid_frame.enabled) return grid_indexed_pass<true>(grid_frame.timers[side], side, dt);
    }
    for (auto id : s.sides[side].inventory) {
        item_timer_tick(id, dt);
        for (auto gem : gems(id)) if (gem != no_entity) item_timer_tick(gem, dt);
    }
}
void character_tick(std::uint8_t side, double dt) {
    auto& c = s.characters[side];
    if (c.stunned_duration > 0) {
        c.stunned_duration -= dt;
        if (c.stunned_duration <= 0) c.stunned_duration = 0;
    }
    c.cur_stamina = std::clamp(c.cur_stamina + c.stamina_regen * dt, 0.0, c.max_stamina + c.temp_max_stamina);
}
double get_speed(EntityId id) const {
    const auto& i = s.item(id);
    if ((i.stat_display_override_mask & 8) && i.stat_display_overrides[3] != 0) return i.stat_display_overrides[3];
    const auto& c = s.characters[i.side];
    const double bonus = i.speed_scale + double(c.buff[7].amount - c.buff[10].amount) * .02;
    const double value = bonus >= 0 ? 1.0 + bonus : 1.0 / (1.0 - bonus);
    return std::clamp(value, .1, 10.0);
}
double adjust_cooldown(EntityId id) {
    if(generated_backend)return rule_adjust_cooldown(id);
    const auto& i = s.item(id);
    const auto cd = (i.stat_display_override_mask & 16) && i.stat_display_overrides[4] != 0 ? i.stat_display_overrides[4] : i.base_cooldown_override;
    return cd * uniform(i.owner_type == 3 && s.options.below_master ? .975 : .95, 1.05);
}
bool des_cooldown_list_valid = false;
void set_cooldown_active(EntityId id, bool active) {
    auto& i = s.item(id);
    if constexpr (!IsStrictA) {
        if (i.cooldown_active != active) {
            des_cooldown_list_valid = false;
            grid_frame.cooldowns[0].valid = grid_frame.cooldowns[1].valid = false;
        }
    }
    if (i.cooldown_active != active && frames.in_item_pass && i.cooldown_changed_epoch != s.timer_pass_epoch) {
        i.cooldown_changed_epoch = s.timer_pass_epoch;
        if (active) i.cooldown_blocked_epoch = s.timer_pass_epoch;
    }
    i.cooldown_active = active;
    des_dirty_entity(id);
}
void activate_cooldown(EntityId id) { set_cooldown_active(id, true); }
bool check_trigger_count(EntityId id, std::int64_t limit) {
    auto& i = s.item(id); const double time = replay_util_time + s.time;
    if (time > double(i.triggers_this_frame)) { i.triggers_this_frame = 1; i.last_trigger_time = time; }
    else if (++i.triggers_this_frame > limit) return false;
    return true;
}
void rule_base_trigger(EntityId id) {
    // Frozen shard00:2275 retains getSpeed even with diagnostic tracing off.
    // Preserve its scalar FP evaluation,including exception state,when the
    // computed speed is otherwise unused by this trigger's body.
    if constexpr (IsStrictA) {
        const volatile F64 trace_speed=get_speed(id);(void)trace_speed;
    }
    auto& i = s.item(id);
    i.iteration_cooldown = adjust_cooldown(id); i.trigger_time += i.iteration_cooldown;
    des_dirty_entity(id);
    if(generated_backend)rule_cooldown(id);else item_rules::cooldown(*this,id);
    if (i.double_activation_chance > 0 && flip(i.double_activation_chance)) {
        if(generated_backend)rule_cooldown(id);else item_rules::cooldown(*this,id);
    }
}
void trigger(EntityId id) {
    static constexpr std::array<bool, catalog::kItemCount> kCustomTriggerKinds = [] {
        std::array<bool, catalog::kItemCount> custom{};
        for (std::size_t idx : {0u, 125u, 225u, 227u, 239u, 248u, 373u, 404u, 461u, 462u, 508u}) {
            custom[idx] = true;
        }
        return custom;
    }();
    if (generated_backend) {
        const auto kind_id = static_cast<std::size_t>(s.item(id).item_id);
        if (kCustomTriggerKinds[kind_id]) {
            generated::dispatch_trigger<Runtime>[kind_id](*this, id);
            return;
        }
    }
    rule_base_trigger(id);
}
void item_tick(EntityId id, double dt) {
    auto& i = s.item(id);
    if (!i.cooldown_active || (i.cooldown_blocked_epoch >= 0 && i.cooldown_blocked_epoch == s.timer_pass_epoch) ||
        s.characters[i.side].stunned_duration > 0) return;
    i.trigger_time -= dt * (i.placed ? get_speed(id) : 1.0);
    if (i.trigger_time <= 0) trigger(id);
}
void items_tick(std::uint8_t side, double dt) {
    if constexpr (!IsStrictA) {
        if (grid_frame.enabled) return grid_indexed_pass<false>(grid_frame.cooldowns[side], side, dt);
    }
    for (auto id : s.sides[side].inventory) {
        item_tick(id, dt);
        for (auto gem : gems(id)) if (gem != no_entity) item_tick(gem, dt);
    }
}
