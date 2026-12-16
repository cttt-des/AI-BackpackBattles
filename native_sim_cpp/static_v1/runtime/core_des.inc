// FrameGrid60Hz DES host adapter for static_v1 (IsStrictA=false).
// Included inside RuntimeImpl<IsStrictA>, after core_frame.inc.
// B1 shares every item/character/buff/damage/timer rule body with Strict A;
// only outer scheduling, passive integration, and visual-stripping differ.

struct DesStartupCall {
    frame::TrainingCallback callback = frame::TrainingCallback::Clash;
    double at = 0.0;
    bool active = false;
};

des::Scheduler* des_scheduler = nullptr;
DesStartupCall des_startup[8]{};
std::uint32_t des_startup_count = 0;
double des_clock = 0.0, des_context_origin = 0.0, des_active_context_origin = 0.0;
double des_activation_clock = 0.0;
std::uint64_t des_activation_tick = 0, des_cursor_tick = 0;
std::int64_t des_context_frame_origin = 0, des_active_frame_origin = 0;
bool des_activated = false, des_context_pending = false, des_step_advanced = false;
bool des_callback_queued = false, des_deferred_queued = false;
std::vector<std::uint32_t> des_item_orders;
std::vector<EntityId> des_cooldown_items;

void des_dirty_entity(EntityId id) {
    if constexpr (!IsStrictA) {
        if (des_scheduler && id != no_entity) des_scheduler->mark_entity_dirty(id);
    } else { (void)id; }
}
void des_dirty_side(std::uint8_t side) {
    if constexpr (!IsStrictA) {
        if (!des_scheduler) return;
        des_scheduler->mark_entity_dirty(static_cast<EntityId>(side));
        for (auto id : s.sides[side].inventory) {
            des_scheduler->mark_entity_dirty(id);
            for (auto gem : gems(id)) if (gem != no_entity) des_scheduler->mark_entity_dirty(gem);
        }
    } else { (void)side; }
}
void des_dirty_side_stamina(std::uint8_t side) {
    if constexpr (!IsStrictA) {
        if (!des_scheduler) return;
        des_scheduler->mark_entity_dirty(static_cast<EntityId>(side));
    } else { (void)side; }
}
void des_dirty_side_speed(std::uint8_t side) {
    if constexpr (!IsStrictA) {
        if (!des_scheduler) return;
        for (auto id : s.sides[side].inventory) {
            if (s.item(id).cooldown_active) des_scheduler->mark_entity_dirty(id);
            for (auto gem : gems(id)) {
                if (gem != no_entity && s.item(gem).cooldown_active) des_scheduler->mark_entity_dirty(gem);
            }
        }
    } else { (void)side; }
}
void des_dirty_global(std::uint16_t mask = des::GlobalGroup::All) noexcept {
    if constexpr (!IsStrictA) {
        if (des_scheduler) des_scheduler->mark_global_dirty(mask);
    } else { (void)mask; }
}
void des_dirty_fatigue() noexcept { des_dirty_global(des::GlobalGroup::Fatigue); }
void des_dirty_charge() noexcept { des_dirty_global(des::GlobalGroup::ChargeStep); }
void des_dirty_all() {
    if constexpr (!IsStrictA) {
        if (des_scheduler) des_scheduler->mark_all_dirty();
    }
}
void des_sync_item_orders() {
    const std::size_t n_entities = std::size_t(s.item_count) + 2;
    if (des_item_orders.size() < n_entities) des_item_orders.resize(n_entities, 0);
    for (std::uint8_t side = 0; side < 2; ++side) {
        std::uint32_t order = 0;
        for (auto id : s.sides[side].inventory) {
            if (id < n_entities) des_item_orders[id] = order++;
            for (auto gem : gems(id)) {
                if (gem != no_entity && gem < n_entities) des_item_orders[gem] = order++;
            }
        }
    }
}

void des_fail(des::Error error) { stop(Domain::frame, 200 + unsigned(error)); }
std::uint64_t des_event_count() const { return event_count(); }
bool des_has_stamina_queue() const {
    return s.characters[0].stamina_update_queued || s.characters[1].stamina_update_queued;
}
bool des_has_deferred() const {
    return des_has_stamina_queue() || card_deferred_starts.size() != 0 || rule_blinding_idle_pending_mask != 0;
}
bool des_terminal_ready() const {
    return s.fight_ended && !frames.pending_deferred && !des_context_pending && !des_has_deferred();
}
std::optional<double> des_combat_origin() const {
    return des_activated ? std::optional<double>(des_activation_clock) : std::nullopt;
}

enum class GridStartupStatus : std::uint8_t { ok, non_finite, negative_delay, invalid_limit, step_limit };
struct GridStartupExpiry {
    GridStartupStatus status;
    std::uint32_t steps;
    double left;
};
static constexpr std::uint32_t grid_startup_step_limit = 4096;
static GridStartupExpiry grid_startup_expiry(double delay, std::uint32_t limit = grid_startup_step_limit) {
    if (!std::isfinite(delay)) return {GridStartupStatus::non_finite, 0, 0.0};
    if (delay < 0.0) return {GridStartupStatus::negative_delay, 0, 0.0};
    if (limit == 0 || limit > grid_startup_step_limit) return {GridStartupStatus::invalid_limit, 0, 0.0};
    if (delay > static_cast<double>(std::numeric_limits<float>::max())) return {GridStartupStatus::non_finite, 0, 0.0};
    double left = visual::f32(delay);
    if (!std::isfinite(left)) return {GridStartupStatus::non_finite, 0, 0.0};
    for (std::uint32_t step = 1; step <= limit; ++step) {
        left = visual::f32(left - des::grid_delta);
        if (left < 0.0) return {GridStartupStatus::ok, step, left};
    }
    return {GridStartupStatus::step_limit, limit, left};
}

void des_schedule(frame::TrainingCallback callback, double delay) {
    if (callback == frame::TrainingCallback::Clash && !visual_rng_enabled()) return;
    if (!finite(delay) || delay < 0.0 || des_startup_count == 8) {
        des_fail(des::Error::SourceCapacity); return;
    }
    double at = des_clock + delay;
    if (s.training_start) {
        if (callback == frame::TrainingCallback::Activate && delay == frame::combat_delay) {
            static constexpr std::uint32_t kActivateSteps = 151;
            at = des_clock + static_cast<double>(kActivateSteps) * des::grid_delta;
        } else {
            const auto expiry = grid_startup_expiry(delay);
            if (expiry.status != GridStartupStatus::ok) {
                des_fail(expiry.status == GridStartupStatus::non_finite ? des::Error::NonFinite : des::Error::ClockOverflow);
                return;
            }
            at = des_clock + static_cast<double>(expiry.steps) * des::grid_delta;
        }
    }
    if (!finite(at)) return;
    des_startup[des_startup_count++] = {callback, at, true};
}

des::Initial des_begin(des::Mode) {
    des_clock = 0.0; des_context_origin = s.time;
    des_active_context_origin = s.time; des_activation_clock = 0.0;
    des_context_frame_origin = des_active_frame_origin = s.frame_counter;
    des_activation_tick = des_cursor_tick = 0;
    des_activated = des_context_pending = des_step_advanced = false; des_startup_count = 0;
    des_callback_queued = des_deferred_queued = false;
    des_cooldown_list_valid = false; des_cooldown_items.clear();
    for (auto& call : des_startup) call = {};
    if (retain_visual_rng || visuals.retain_rng) {
        des_fail(des::Error::InvalidOptions); return {};
    }
    if (startup_storage.phase == startup::Phase::Empty) {
        install_empty();
    } else if (startup_storage.phase != startup::Phase::Installed || startup_storage.replay_present()) {
        des_fail(des::Error::InvalidOptions); return {};
    }
    if (!good()) return {};
    frames.native_frame_rng = false; visuals.native_frame_rng = false;
    frame::start(*this);
    if (!s.training_start) des_schedule(frame::TrainingCallback::Activate, frame::combat_delay);
    des_sync_item_orders();
    return {};
}

double des_weapon_cost(EntityId id) const {
    const auto& item = s.item(id);
    return (item.stat_display_override_mask & 4) && item.stat_display_overrides[2] != 0.0
        ? item.stat_display_overrides[2] : s.meta(id).stamina_cost * item.stamina_factor;
}
void des_add(des::Scheduler::Collector& collector, EntityId owner, des::Kind kind,
             std::uint32_t slot, double left, des::Phase phase, std::uint32_t order,
             des::Boundary boundary = des::Boundary::Strict, bool once = true,
             std::uint64_t earliest = 0) {
    des::Deadline deadline{};
    deadline.source = {owner, kind, slot}; deadline.at = des_clock + left;
    deadline.phase = phase; deadline.order = order; deadline.boundary = boundary;
    deadline.once_per_grid_tick = once; deadline.earliest_tick = earliest;
    collector.add(deadline);
}
std::uint64_t des_first_tick(std::int64_t epoch) const {
    if (epoch <= 0) return 0;
    return des_activation_tick + static_cast<std::uint64_t>(epoch);
}

void des_collect_global(des::Scheduler::Collector& collector) {
    const auto mask = collector.global_mask();
    if (des_context_pending) {
        if (mask & des::GlobalGroup::Deferred)
            des_add(collector, no_entity, des::Kind::ContextDeferred, 0, 0.0, des::Phase::ContextDeferred, 0,
                    des::Boundary::Inclusive, false);
        return;
    }
    if (mask & des::GlobalGroup::Startup) {
        for (std::uint32_t n = 0; n < des_startup_count; ++n) if (des_startup[n].active) {
            des_add(collector, no_entity, des::Kind::Startup, n, des_startup[n].at - des_clock,
                    des::Phase::Startup, n, des::Boundary::Inclusive, false);
        }
    }
    if (mask & des::GlobalGroup::Callback) {
        des_callback_queued = des_has_deferred();
        if (des_callback_queued)
            des_add(collector, no_entity, des::Kind::Callback, 0, 0.0, des::Phase::Deferred, 0,
                    des::Boundary::Inclusive, false);
    }
    if (mask & des::GlobalGroup::Deferred) {
        des_deferred_queued = frames.pending_deferred;
        if (des_deferred_queued)
            des_add(collector, no_entity, des::Kind::EndDeferred, 0, 0.0, des::Phase::EndDeferred, 0,
                    des::Boundary::Inclusive, false);
    }
    if (!des_activated) return;
    if (mask & des::GlobalGroup::Fatigue)
        des_add(collector, no_entity, des::Kind::Fatigue, 0, frames.fatigue_next, des::Phase::Fatigue, 0);
    if constexpr (!IsStrictA) {
        if ((mask & des::GlobalGroup::ChargeStep) && !frames.context_fight_ended && !visuals.charge_motions.empty()) {
            bool has_charge = false;
            double min_left = 0.0;
            for (const auto& m : visuals.charge_motions) {
                auto* st = m.charge;
                if (!st || !st->active || st->next_cell > static_cast<I64>(st->inventory_cells.size())) continue;
                const auto idx = static_cast<std::size_t>(st->next_cell - 2);
                const double left = std::max(0.0, static_cast<double>(st->callback_delays[idx]) - st->elapsed);
                if (!has_charge || left < min_left) { min_left = left; has_charge = true; }
            }
            if (has_charge) {
                des_add(collector, no_entity, des::Kind::ChargeStep, 0, min_left, des::Phase::Motion, 0,
                        des::Boundary::Inclusive, false);
            }
        }
    }
}

void des_collect_entity(EntityId entity, des::Scheduler::Collector& collector) {
    collector.cover(entity);
    if (des_context_pending || !des_activated) return;
    if (entity < 2) {
        const auto side = static_cast<std::uint8_t>(entity);
        const auto& character = s.characters[side];
        const auto timer_phase = side ? des::Phase::OpponentTimers : des::Phase::PlayerTimers;
        const auto character_phase = side ? des::Phase::OpponentCharacter : des::Phase::PlayerCharacter;
        if (character.tick_timer_active && (character.buff[2].amount > 0 || character.buff[8].amount > 0))
            des_add(collector, side, des::Kind::CharacterSecondTick, 0, character.tick_timer_left, timer_phase, 0);
        if (character.rage_active)
            des_add(collector, side, des::Kind::CharacterRage, 0, character.rage_left, timer_phase, 1);
        if (character.invul_active)
            des_add(collector, side, des::Kind::CharacterTimer, 0, character.invul_left, timer_phase, 2);
        if (character.auto_rage_active)
            des_add(collector, side, des::Kind::CharacterAutoRage, 0, character.auto_rage_left, timer_phase, 3);
        for (std::uint32_t type = 0; type < 11; ++type) {
            const auto& buff = character.buff[type];
            if (buff.timer.active)
                des_add(collector, side, des::Kind::BuffTimer, type, buff.timer.time_left, timer_phase, 4 + type,
                        des::Boundary::Strict, true, des_first_tick(buff.timer_first_pass));
        }
        if (character.stunned_duration > 0.0)
            des_add(collector, side, des::Kind::ResourceBoundary, 0, character.stunned_duration,
                    character_phase, 0, des::Boundary::Inclusive);
        const double limit = character.max_stamina + character.temp_max_stamina;
        if (character.stamina_regen > 0.0 && character.cur_stamina < limit)
            des_add(collector, side, des::Kind::ResourceBoundary, 1,
                    (limit - character.cur_stamina) / character.stamina_regen, character_phase, 1, des::Boundary::Inclusive);
        else if (character.stamina_regen < 0.0 && character.cur_stamina > 0.0)
            des_add(collector, side, des::Kind::ResourceBoundary, 2,
                    -character.cur_stamina / character.stamina_regen, character_phase, 1, des::Boundary::Inclusive);
        return;
    }
    if (!s.valid_item(entity)) { des_fail(des::Error::InvalidEntity); return; }
    const auto& item = s.item(entity);
    const auto side = item.side;
    const auto& character = s.characters[side];
    const auto timer_phase = side ? des::Phase::OpponentTimers : des::Phase::PlayerTimers;
    const auto character_phase = side ? des::Phase::OpponentCharacter : des::Phase::PlayerCharacter;
    const auto item_phase = side ? des::Phase::OpponentItems : des::Phase::PlayerItems;
    const std::uint32_t order = entity < des_item_orders.size() ? des_item_orders[entity] : static_cast<std::uint32_t>(entity);
    if (generated_backend) {
        if (const auto* list = generated_timers.owner_list(entity)) {
            for (std::size_t idx = 0; idx < list->size(); ++idx) {
                const auto tid = (*list)[idx];
                const auto* timer = generated_timers.state(tid);
                if (!timer || timer->stopped) continue;
                const std::uint64_t earliest = timer->context_attached ? des_first_tick(timer->first_pass) : 0;
                des_add(collector, entity, des::Kind::RuleTimer, static_cast<std::uint32_t>(tid),
                        timer->left, timer_phase, 15 + order * 32 + static_cast<std::uint32_t>(idx),
                        des::Boundary::Strict, true, earliest);
            }
        }
    } else {
        for (std::uint32_t n = 0; n < item.timer_count; ++n) if (item.timers[n].active) {
            des_add(collector, entity, des::Kind::ItemTimer, n, item.timers[n].time_left, timer_phase,
                    15 + order * battle::kMaxTimers + n, des::Boundary::Strict, true,
                    des_first_tick(item_epochs[entity - 2][n].first));
        }
    }
    if (item.cooldown_active && character.stunned_duration <= 0.0) {
        const double speed = item.placed ? get_speed(entity) : 1.0;
        if (!std::isfinite(speed) || speed <= 0.0) { des_fail(des::Error::NonFinite); return; }
        std::uint64_t first = 0;
        if (item.cooldown_blocked_epoch >= 0) first = des_first_tick(item.cooldown_blocked_epoch + 1);
        des_add(collector, entity, des::Kind::ItemCooldown, 0, item.trigger_time / speed, item_phase, order,
                des::Boundary::Inclusive, true, first);
    }
}

bool des_fast_cooldown_deadline(EntityId entity, des::Deadline& d) const {
    if (!generated_backend || !s.valid_item(entity) || generated_timers.owner_list(entity) != nullptr)
        return false;
    const auto& item = s.item(entity);
    const auto side = item.side;
    if (!item.cooldown_active || s.characters[side].stunned_duration > 0.0) return false;
    const double speed = item.placed ? get_speed(entity) : 1.0;
    if (!std::isfinite(speed) || speed <= 0.0) return false;
    const std::uint32_t order = entity < des_item_orders.size() ? des_item_orders[entity] : static_cast<std::uint32_t>(entity);
    const auto item_phase = side ? des::Phase::OpponentItems : des::Phase::PlayerItems;
    std::uint64_t first = 0;
    if (item.cooldown_blocked_epoch >= 0) first = des_first_tick(item.cooldown_blocked_epoch + 1);
    d.source = {entity, des::Kind::ItemCooldown, 0};
    d.at = des_clock + item.trigger_time / speed;
    d.phase = item_phase; d.order = order; d.boundary = des::Boundary::Inclusive;
    d.once_per_grid_tick = true; d.earliest_tick = first;
    return true;
}

void des_collect(des::Scheduler::Collector& collector) {
    des_collect_global(collector);
    const std::uint32_t n_entities = static_cast<std::uint32_t>(s.item_count) + 2;
    for (std::uint32_t n = 0; n < n_entities; ++n) des_collect_entity(static_cast<EntityId>(n), collector);
}

void des_advance(des::Mode, double from, double to) {
    const double dt = to - from;
    if (from != des_clock || !finite(dt) || dt < 0.0) { des_fail(des::Error::ClockDidNotAdvance); return; }
    des_step_advanced = (dt > 0.0);
    if (des_activated) {
        const bool side_stunned[2] = {s.characters[0].stunned_duration > 0.0, s.characters[1].stunned_duration > 0.0};
        for (std::uint8_t side = 0; side < 2; ++side) {
            auto& character = s.characters[side];
            const bool stunned = character.stunned_duration > 0.0;
            if (character.tick_timer_active) {
                character.tick_timer_left -= dt;
                if (character.buff[2].amount <= 0 && character.buff[8].amount <= 0) {
                    while (character.tick_timer_left < 0.0) {
                        character.tick_timer_left += 1.0;
                        ++character.tick_counter;
                    }
                }
            }
            if (character.rage_active) character.rage_left -= dt;
            if (character.invul_active) character.invul_left -= dt;
            if (character.auto_rage_active) character.auto_rage_left -= dt;
            for (auto& buff : character.buff) if (buff.timer.active) buff.timer.time_left -= dt;
            if (!generated_backend) {
                for (auto id : s.sides[side].inventory) {
                    const auto advance_item = [&](EntityId item_id) {
                        auto& item = s.item(item_id);
                        for (std::uint8_t n = 0; n < item.timer_count; ++n)
                            if (item.timers[n].active) item.timers[n].time_left -= dt;
                        if (item.cooldown_active && !stunned)
                            item.trigger_time -= dt * (item.placed ? get_speed(item_id) : 1.0);
                    };
                    advance_item(id);
                    for (auto gem : gems(id)) if (gem != no_entity) advance_item(gem);
                }
            }
            character.stunned_duration = std::max(0.0, character.stunned_duration - dt);
            if (stunned && character.stunned_duration <= 0.0) des_dirty_side_speed(side);
            const double limit = character.max_stamina + character.temp_max_stamina;
            if (!finite(limit, side) || limit < 0.0) { des_fail(des::Error::NonFinite); return; }
            character.cur_stamina = std::clamp(character.cur_stamina + character.stamina_regen * dt, 0.0, limit);
            if (!finite(character.cur_stamina, side)) return;
        }
        if (generated_backend) {
            if (!des_cooldown_list_valid) {
                des_cooldown_items.clear();
                for (std::uint8_t s_idx = 0; s_idx < 2; ++s_idx) {
                    for (auto id : s.sides[s_idx].inventory) {
                        if (s.item(id).cooldown_active) des_cooldown_items.push_back(id);
                        for (auto gem : gems(id)) {
                            if (gem != no_entity && s.item(gem).cooldown_active) des_cooldown_items.push_back(gem);
                        }
                    }
                }
                des_cooldown_list_valid = true;
            }
            for (auto item_id : des_cooldown_items) {
                auto& item = s.item(item_id);
                if (item.cooldown_active && !side_stunned[item.side])
                    item.trigger_time -= dt * (item.placed ? get_speed(item_id) : 1.0);
            }
            generated_timers.advance_active(dt);
        }
        frames.fatigue_next -= dt;
        if constexpr (!IsStrictA) {
            for (const auto& m : visuals.charge_motions) {
                if (m.charge && m.charge->active) m.charge->elapsed += dt;
            }
        }
    }
    des_clock = to;
    if (des_activated) {
        const double active = std::max(0.0, to - des_activation_clock);
        s.time = des_active_context_origin + active;
        s.combat_time = frames.combat_time = active;
        s.frame_counter = des_active_frame_origin + static_cast<std::int64_t>(std::floor(active / des::grid_delta));
    } else if (s.training_start) {
        s.time = des_context_origin + to;
        s.frame_counter = des_context_frame_origin + static_cast<std::int64_t>(std::floor(to / des::grid_delta));
    }
    if (!finite(s.time) || !finite(s.combat_time)) return;
}

void des_set_cursor(const des::Event& event_due) {
    des_cursor_tick = event_due.tick;
    s.tick_count = frames.driver_ticks = static_cast<std::int64_t>(event_due.tick);
    frames.in_timer_pass = event_due.deadline.phase == des::Phase::OpponentTimers ||
        event_due.deadline.phase == des::Phase::Fatigue || event_due.deadline.phase == des::Phase::PlayerTimers;
    frames.in_item_pass = event_due.deadline.phase == des::Phase::OpponentItems || event_due.deadline.phase == des::Phase::PlayerItems;
    const auto phase = event_due.deadline.phase;
    switch (phase) {
        case des::Phase::Startup: frames.phase = frame::Phase::Waiting; break;
        case des::Phase::OpponentTimers: frames.phase = frame::Phase::OpponentTimers; break;
        case des::Phase::Fatigue: frames.phase = frame::Phase::Fatigue; break;
        case des::Phase::PlayerTimers: frames.phase = frame::Phase::PlayerTimers; break;
        case des::Phase::OpponentCharacter: frames.phase = frame::Phase::OpponentCharacter; break;
        case des::Phase::OpponentItems: frames.phase = frame::Phase::OpponentItems; break;
        case des::Phase::PlayerCharacter: frames.phase = frame::Phase::PlayerCharacter; break;
        case des::Phase::PlayerItems: frames.phase = frame::Phase::PlayerItems; break;
        case des::Phase::Motion: frames.phase = frame::Phase::FiresTimedMotion; break;
        case des::Phase::EndDeferred: frames.phase = frame::Phase::EndDeferred; break;
        default: frames.phase = frame::Phase::Deferred; break;
    }
    if (!des_activated) {
        if (s.training_start)
            s.frame_counter = des_context_frame_origin + static_cast<std::int64_t>(event_due.tick);
        return;
    }
    s.phase = battle::Phase::Frame;
    const auto active_tick = event_due.tick >= des_activation_tick ? event_due.tick - des_activation_tick : 0;
    s.timer_pass_epoch = static_cast<std::int64_t>(active_tick);
    const double current = static_cast<double>(active_tick) * des::grid_delta;
    const double previous = active_tick ? static_cast<double>(active_tick - 1) * des::grid_delta : 0.0;
    const bool old_context = phase <= des::Phase::PlayerTimers;
    const bool old_combat = phase <= des::Phase::OpponentItems;
    s.frame_counter = des_active_frame_origin + static_cast<std::int64_t>(old_context && active_tick ? active_tick - 1 : active_tick);
    s.time = des_active_context_origin + (old_context ? previous : current);
    s.combat_time = frames.combat_time = old_combat ? previous : current;
}

void des_dispatch(const des::Event& due) {
    des_set_cursor(due);
    const auto source = due.deadline.source;
    switch (source.kind) {
        case des::Kind::Startup: {
            if (source.slot >= des_startup_count || !des_startup[source.slot].active) { des_fail(des::Error::InvalidSource); break; }
            const auto callback = des_startup[source.slot].callback;
            des_startup[source.slot].active = false;
            if (callback == frame::TrainingCallback::Activate) {
                if (des_activated) { des_fail(des::Error::InvalidSource); break; }
                frame::activate(*this);
                des_activated = true; des_activation_clock = des_clock;
                des_activation_tick = due.tick; des_active_context_origin = s.time;
                des_active_frame_origin = s.frame_counter; s.timer_pass_epoch = 0;
                des_dirty_all();
            }
            break;
        }
        case des::Kind::CharacterSecondTick: {
            auto& character = s.characters[source.owner];
            character.tick_timer_left += 1.0;
            character_on_tick(static_cast<std::uint8_t>(source.owner));
            break;
        }
        case des::Kind::CharacterTimer: {
            auto& character = s.characters[source.owner];
            character.invul_active = false; character.invul_left = -1.0;
            rule_character_invulnerability_ended(static_cast<std::uint8_t>(source.owner));
            break;
        }
        case des::Kind::CharacterRage: {
            auto& character = s.characters[source.owner];
            character.rage_active = false;
            end_battle_rage(static_cast<std::uint8_t>(source.owner));
            break;
        }
        case des::Kind::CharacterAutoRage: {
            auto& character = s.characters[source.owner];
            character.auto_rage_left = -1.0; character.auto_rage_active = false;
            start_battle_rage(static_cast<std::uint8_t>(source.owner), character.auto_rage_item, 4.0);
            break;
        }
        case des::Kind::BuffTimer: {
            auto& buff = s.characters[source.owner].buff[source.slot];
            buff.timer.active = false; buff.timer.time_left = -1.0;
            const auto result = stacks.on_timeout(*this, static_cast<std::uint8_t>(source.owner), 100 + source.slot);
            if (!result) stop(Domain::buff, unsigned(result.status), source.owner);
            if (source.slot == 7 || source.slot == 10) des_dirty_side_speed(static_cast<std::uint8_t>(source.owner));
            break;
        }
        case des::Kind::ItemTimer: {
            auto& timer = s.item(source.owner).timers[source.slot];
            auto& epoch = item_epochs[source.owner - 2][source.slot];
            if (timer.one_shot) {
                epoch.member = frames.in_timer_pass && epoch.first <= s.timer_pass_epoch ? s.timer_pass_epoch : -1;
                timer.active = false; timer.time_left = -1.0;
            } else {
                timer.time_left += timer.wait_time;
            }
            dispatch(timer.target, timer.callback, arguments(no_event));
            break;
        }
        case des::Kind::RuleTimer: {
            if (generated_timers.fire_due(*this, static_cast<rule_timers::TimerId>(source.slot)) != rule_timers::Status::ok)
                stop(Domain::rule, 221, source.owner);
            break;
        }
        case des::Kind::ItemCooldown:
            trigger(source.owner);
            break;
        case des::Kind::Fatigue:
            if (!frames.fatigue_started) frame::start_fatigue(*this); else frame::fatigue_damage(*this);
            frames.fatigue_next = frames.fatigue_interval;
            break;
        case des::Kind::ResourceBoundary:
            if (source.owner < 2) {
                auto& character = s.characters[source.owner];
                if (source.slot == 0) {
                    character.stunned_duration = 0.0;
                    des_dirty_side_speed(static_cast<std::uint8_t>(source.owner));
                } else if (source.slot == 1) {
                    character.cur_stamina = character.max_stamina + character.temp_max_stamina;
                } else {
                    character.cur_stamina = 0.0;
                }
            }
            break;
        case des::Kind::ChargeStep: {
            if constexpr (!IsStrictA) {
                if (frames.context_fight_ended) break;
                std::size_t write = 0;
                for (std::size_t i = 0; i < visuals.charge_motions.size(); ++i) {
                    const auto m = visuals.charge_motions[i];
                    auto* st = m.charge;
                    if (!st || !st->active) continue;
                    while (st->next_cell <= static_cast<I64>(st->inventory_cells.size())) {
                        const auto idx = static_cast<std::size_t>(st->next_cell - 2);
                        if (st->elapsed < static_cast<double>(st->callback_delays[idx])) break;
                        rule_charge_enter(m.subject, ChargeRef{st}, st->next_cell);
                        st->next_cell += 1;
                    }
                    if (st->next_cell > static_cast<I64>(st->inventory_cells.size())) {
                        st->active = false;
                        st->last_charged_item = st->cur_charged_item = no_entity;
                    }
                    if (st->active) visuals.charge_motions[write++] = m;
                }
                visuals.charge_motions.resize(write);
            }
            break;
        }
        case des::Kind::Callback:
            flush_deferred();
            flush_idle_calls();
            des_dirty_all();
            break;
        case des::Kind::EndDeferred:
            frame::flush_combat_end(*this);
            if (s.fight_ended) des_context_pending = true;
            des_dirty_all();
            break;
        case des::Kind::ContextDeferred:
            flush_deferred();
            flush_idle_calls();
            des_context_pending = false;
            des_dirty_all();
            break;
        default: des_fail(des::Error::InvalidSource); break;
    }
    // Nested rules can enqueue global work without an explicit dirty mark
    // (e.g. stamina recalculation). Keep All for every rule-bearing source.
    // Startup activation already marks all; other startup calls are inert.
    // Even callback-free ResourceBoundary keeps All: passive countdown/elapsed
    // arithmetic followed by des_clock + left must retain the full collector's
    // FP reconstruction points for fatigue and charge (and pending globals).
    des_step_advanced = false;
    if (source.kind != des::Kind::Startup) {
        std::uint16_t mask = 0;
        if (source.kind != des::Kind::ResourceBoundary) {
            if (des_has_deferred() || des_callback_queued) mask |= des::GlobalGroup::Callback;
            if (frames.pending_deferred || des_context_pending || des_deferred_queued) mask |= des::GlobalGroup::Deferred;
        }
        if (source.kind == des::Kind::Fatigue) mask |= des::GlobalGroup::Fatigue;
        if (source.kind == des::Kind::ChargeStep ||
            (!IsStrictA && !visuals.charge_motions.empty())) {
            mask |= des::GlobalGroup::ChargeStep;
        }
        if (mask) des_dirty_global(mask);
    }
    frames.in_timer_pass = frames.in_item_pass = false;
}

void des_timeout() {
    frames.timed_out = true;
    frame::force_lose(*this);
    des_dirty_global();
}

#include "core_des_grid.inc"

des::Outcome run_des(bool full_refresh_mode = false, unsigned grid_options = 0) {
    des::Options options{};
    options.max_ticks = s.options.max_ticks > 0 ? static_cast<std::uint64_t>(s.options.max_ticks) : 20000;
    options.event_gate = s.options.formal_ev_gate > 0 ? static_cast<std::uint64_t>(s.options.formal_ev_gate) : 25000;
    options.max_time = s.options.max_time > 0 ? s.options.max_time : 180.0;
    if constexpr (!IsStrictA) {
        // The nineteen-kind regression backend has its own timer storage.
        if (generated_backend) return run_grid_des(full_refresh_mode, grid_options);
        struct SchedulerGuard {
            des::Scheduler*& slot;
            ~SchedulerGuard() noexcept { slot = nullptr; }
        } guard{des_scheduler};
        des_scheduler = &des_scheduler_storage;
        const auto outcome = des_scheduler_storage.run(*this, des::Mode::FrameGrid60Hz, options, full_refresh_mode);
        des_scheduler = nullptr;
        s.tick_count = frames.driver_ticks = static_cast<std::int64_t>(outcome.virtual_ticks);
        frames.event_capped = outcome.stop == des::Stop::EventGate;
        frames.max_ticks_hit = outcome.stop == des::Stop::MaxTicks;
        frames.timed_out = outcome.timed_out;
        frames.stop = outcome.stop == des::Stop::Natural ? frame::Stop::Natural :
            outcome.stop == des::Stop::TimedOut ? frame::Stop::TimedOut :
            outcome.stop == des::Stop::EventGate ? frame::Stop::EventGate :
            outcome.stop == des::Stop::MaxTicks ? frame::Stop::MaxTicks : frame::Stop::Running;
        frames.phase = frame::Phase::Returned;
        if (outcome.natural && (s.winner < 0 || s.winner > 1)) {
            des_fail(des::Error::InvalidTerminal);
        }
        return outcome;
    } else {
        return {};
    }
}
