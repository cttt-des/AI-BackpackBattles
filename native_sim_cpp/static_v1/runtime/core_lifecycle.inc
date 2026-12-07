// Ported common source: frozen stage0/core_lifecycle.inc; new layout/rule admission is separately gated.
// Included inside kernel::Runtime. Actual v0.6.3/3539 lifecycle operations.
// CoreCharacter: shard_02.cpp:1525-1667; CoreItem: shard_00.cpp:1906-2014;
// Gem's unconditional combatStart cooldown reset: shard_10.cpp:1053-1069.
// Generated lineages dispatch their real leaf methods; legacy19 remains only
// an isolated anchor until full generated rule acceptance replaces it.

bool lifecycle_item(EntityId id) {
    if (!good()) return false;
    if (!s.valid_item(id) || s.item(id).meta_index >= s.metadata_count || s.item(id).side > 1) {
        stop(Domain::unsupported, 120, id); return false;
    }
    if (!generated_backend && !item_rules::known(kind(id))) { stop(Domain::unsupported, 121, id); return false; }
    return true;
}
template<class Function> void lifecycle_gem_pass(EntityId id, Function function) {
    if (!lifecycle_item(id)) return;
    const auto& item = s.item(id);
    if (item.socket_count > 8) { stop(Domain::capacity, 120, id); return; }
    // CoreItem.getGemsNoNull builds a distinct array. Capture the existing
    // non-null slot sequence before invoking the first synchronous callback.
    EntityId selected[8]; std::uint8_t count = 0;
    for (std::uint8_t slot = 0; slot < item.socket_count; ++slot) {
        const auto gem = item.gems[slot];
        if (gem == no_entity) continue;
        if (!s.valid_item(gem) || gem == id || s.item(gem).host != id ||
            (!generated_backend&&kind(gem) != Kind::Sapphire)) {
            stop(Domain::unsupported, 122, id); return;
        }
        selected[count++] = gem;
    }
    for (std::uint8_t n = 0; n < count; ++n) function(selected[n]);
}

void character_prepare(std::uint8_t side) {
    if (!good()) return;
    if (side > 1) { stop(Domain::unsupported, 123, side); return; }
    auto& character = s.characters[side];
    character.stamina_regen = character.base_stamina_regen;
    // Source calls getMaxHealth first and applies the temporary delta with no
    // origin item. That path changes health but creates no event or label.
    const double multiplier_delta = s.options.custom_health_multiplier - 100.0;
    const double ratio = multiplier_delta / 100.0;
    const double bonus = max_health(side) * ratio;
    if (!finite(bonus, side)) return;
    if (bonus != 0.0) {
        character.temp_max_health = character.temp_max_health + bonus;
        character.cur_health = character.cur_health + bonus;
        if (!finite(character.temp_max_health,side) || !finite(character.cur_health,side)) return;
    }
    character.accuracy_rng.reset();
    character.crit_rng.reset();
    character.crit_resistance_rng.reset();
    character.stun_resistance_rng.reset();
    // engine_wrapper has no lobbies_mode input; the frozen context default is
    // false. Player/opponent receive opposite biases even for a mirror lineup.
    item_rules::apply_below_master_bias(character.accuracy_rng, character.crit_rng,
                                      side, s.options.below_master != 0, false);
    character.auto_rage_item = no_entity;
    // CoreGrid.getItemsAndGems duplicates all top items first,then appends
    // non-null gems in host/slot order (shard_13:455). pick_random consumes one
    // math stream draw even when the candidate array has only one entry.
    const auto& inventory=s.sides[side].inventory;
    bool starter=false;
    for(const auto id:inventory)if(s.meta(id).tags&64) {starter=true;break;}
    if(!starter) {
        std::vector<EntityId> candidates;
        const auto inspect=[&](EntityId id) {
            const bool eligible=generated_backend?
                generated::dispatch_isBattleRageItem<Runtime>[s.item(id).item_id](*this,id):
                s.meta(id).has_battle_rage_effect;
            if(eligible)candidates.push_back(id);
        };
        for(const auto id:inventory)inspect(id);
        for(const auto id:inventory)for(const auto gem:gems(id))if(gem!=no_entity)inspect(gem);
        if(!candidates.empty())character.auto_rage_item=candidates[s.rng.math.randi()%candidates.size()];
    }
}
void character_start(std::uint8_t side) {
    if (!good()) return;
    if (side > 1) { stop(Domain::unsupported, 124, side); return; }
    auto& character = s.characters[side];
    character.stunned_duration = 0.0;
    character.tick_counter = 0;
    if (character.auto_rage_item != no_entity) {
        character.auto_rage_left = visual::f32(5.0);
        character.auto_rage_active = true;
    }
    character.tick_timer_left = 1.0;
    character.tick_timer_active = true;
}
void character_end(std::uint8_t side) {
    if (!good()) return;
    if (side > 1) { stop(Domain::unsupported, 125, side); return; }
    auto& character = s.characters[side];
    // attackMovingForward_reset affects these fields only; retained motion
    // entries are invalidated by visual_kind==0, not removed by an extra flush.
    character.attack_moving_forward = false;
    character.visual_kind = 0;
    character.visual_x = 0.0; character.visual_y = 0.0;
    character.tick_timer_active = false;
    for (std::int32_t type = 100; type <= 110; ++type) {
        const auto result = stacks.combat_end(*this,side,type);
        if (!result) { stop(Domain::buff,unsigned(result.status),side); return; }
    }
    character.rage_left = 0.0; character.rage_active = false;
    character.auto_rage_left = 0.0; character.auto_rage_active = false;
    character.invul_left = 0.0; character.invul_active = false;
}

void item_before_prepare(EntityId id) {
    if (lifecycle_item(id)) item_rules::before_prepare(*this,id);
}
void item_on_prepare(EntityId id) {
    if (lifecycle_item(id)) item_rules::on_prepare(*this,id);
}
void item_after_prepare(EntityId id) {
    if (lifecycle_item(id)) item_rules::after_prepare(*this,id);
}
void item_prepare(EntityId id) {
    if(generated_backend){rule_prepare(id);return;}
    if (!lifecycle_item(id)) return;
    const auto result = startup_storage.prepare_common_item(*this,id);
    if (result != startup::Status::ok)
        stop(Domain::startup,unsigned(result),startup_storage.error_entity);
}
void item_pre_start(EntityId id) {
    if(generated_backend){rule_pre_combat_start(id);return;}
    if (!lifecycle_item(id)) return;
    lifecycle_gem_pass(id,[this](EntityId gem) { item_pre_start(gem); });
    if (!good()) return;
    if (has_cooldown(id)) {
        auto& item = s.item(id);
        item.iteration_cooldown = adjust_cooldown(id);
        if (!finite(item.iteration_cooldown,id)) return;
        item.trigger_time = item.iteration_cooldown;
        activate_cooldown(id);
        snapshot_cooldown(id,no_event);
    }
    // All nineteen selected classes inherit the empty onPreCombatStart; the
    // three real pre-start effects in this closure are gem recursion, jitter
    // and cooldown activation above. No script callback is silently skipped.
}
void item_start(EntityId id) {
    if(generated_backend){rule_combat_start(id);return;}
    if (!lifecycle_item(id)) return;
    lifecycle_gem_pass(id,[this](EntityId gem) { item_start(gem); });
    if (!good()) return;
    if (has_start_of_battle(id)) item_rules::combat_start(*this,id);
    if (!good()) return;
    // Gem.combatStart calls parent Item.combatStart and THEN adjusts cooldown
    // unconditionally. A weapon socket has hasCooldown()==false in pre-start,
    // yet still consumes this draw. Sapphire's three mode-start hooks are empty.
    if (kind(id) == Kind::Sapphire) {
        auto& item = s.item(id);
        item.iteration_cooldown = adjust_cooldown(id);
        if (!finite(item.iteration_cooldown,id)) return;
        item.trigger_time = item.iteration_cooldown;
    }
}
void item_post_start(EntityId id) {
    if(generated_backend){rule_post_combat_start(id);return;}
    if (!lifecycle_item(id)) return;
    lifecycle_gem_pass(id,[this](EntityId gem) { item_post_start(gem); });
    // All selected own/inherited onPostCombatStart bodies are the empty base.
}
void item_end(EntityId id) {
    if(generated_backend){rule_combat_end(id);return;}
    if (!lifecycle_item(id)) return;
    set_cooldown_active(id,false);
    // Selected connectForCombat uses CoreEventBus, never the separate
    // connectForCombat_signal/ combatConnections array. frame::flush_combat_end
    // already performs the single global disconnect_all BEFORE item_end.
    // Therefore each selected item's native disconnectCombat loop is empty.
    lifecycle_gem_pass(id,[this](EntityId gem) { item_end(gem); });
    if (!good()) return;
    item_rules::combat_end(*this,id); // King stops its distinct BuffTimer.
    // Sapphire mode-specific combatEnd hooks are the empty Gem base methods.
}
