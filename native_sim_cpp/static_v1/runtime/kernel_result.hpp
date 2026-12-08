// Ported common source: frozen stage0/kernel_result.hpp; new layout/rule admission is separately gated.
#pragma once
#include "core_runtime.hpp"
#include <cstring>
namespace static_v1::kernel {
using BattleResult=abi::BattleResult;
template<class Host>
inline BattleResult extract(const Host& h) {
    BattleResult out; std::memset(&out, 0, sizeof(out));
    const auto& b = h.s; const auto& f = h.frames;
    out.player_wins = b.winner == 0; out.timed_out = f.timed_out; out.formal_ev_capped = f.event_capped;
    out.combat_time = f.combat_time; out.ticks = static_cast<std::int32_t>(f.driver_ticks);
    out.fatigue_counter = static_cast<std::int32_t>(f.fatigue_counter);
    out.player_hp = b.characters[0].cur_health; out.player_max_hp = b.characters[0].max_health + b.characters[0].temp_max_health;
    out.player_block = double(b.characters[0].buff[0].amount);
    out.opponent_hp = b.characters[1].cur_health; out.opponent_max_hp = b.characters[1].max_health + b.characters[1].temp_max_health;
    out.opponent_block = double(b.characters[1].buff[0].amount);
    out.out_of_stamina_count = h.score.out_of_stamina; out.event_count = static_cast<std::int32_t>(h.event.events.logged_count);
    out.player_damage_dealt = h.score.damage[0]; out.opponent_damage_dealt = h.score.damage[1];
    out.player_healing_done = h.score.healing[0]; out.opponent_healing_done = h.score.healing[1];
    out.player_crits = h.score.crits[0]; out.opponent_crits = h.score.crits[1];
    out.player_misses = h.score.misses[0]; out.opponent_misses = h.score.misses[1];
    if (b.options.record_per_item) {
        out.n_placed_items = std::min<int>(b.sides[0].inventory.count, 64);
        for (int n = 0; n < out.n_placed_items; ++n) out.item_activations[n] = static_cast<std::int32_t>(b.item(b.sides[0].inventory[n]).item_metrics[4]);
    }
    return out;
}
}
