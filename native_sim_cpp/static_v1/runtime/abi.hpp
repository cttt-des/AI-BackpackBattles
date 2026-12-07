#pragma once
// Public Win64 ABI only. Do not call the frozen Stage0 19-item validators.
#include "../../stage0/packed_input.hpp"
#include <cstddef>
#include <cstdint>
#include <type_traits>

namespace static_v1::abi {
using PackedEffect = stage0::packed_input::PackedEffect;
using PackedAffectedGroup = stage0::packed_input::PackedAffectedGroup;
using PackedItem = stage0::packed_input::PackedItem;
using PackedSide = stage0::packed_input::PackedSide;
using BattleOptions = stage0::packed_input::BattleOptions;

// versions/1.1.10/engine_wrapper.cpp:632-656; no runtime dependency.
struct BattleResult {
    std::int32_t player_wins, timed_out, formal_ev_capped;
    double combat_time;
    std::int32_t ticks, fatigue_counter;
    double player_hp, player_max_hp, player_block;
    double opponent_hp, opponent_max_hp, opponent_block;
    std::int32_t out_of_stamina_count, event_count;
    double player_damage_dealt, opponent_damage_dealt;
    double player_healing_done, opponent_healing_done;
    std::int32_t player_crits, opponent_crits, player_misses, opponent_misses;
    std::int32_t n_placed_items, item_activations[64];
};
static_assert(sizeof(BattleResult) == 400 && alignof(BattleResult) == 8);
static_assert(std::is_trivial_v<BattleResult> && std::is_standard_layout_v<BattleResult>);
#define STATIC_V1_RESULT_OFFSET(member, offset) static_assert(offsetof(BattleResult, member) == offset)
STATIC_V1_RESULT_OFFSET(player_wins, 0);
STATIC_V1_RESULT_OFFSET(timed_out, 4);
STATIC_V1_RESULT_OFFSET(formal_ev_capped, 8);
STATIC_V1_RESULT_OFFSET(combat_time, 16);
STATIC_V1_RESULT_OFFSET(ticks, 24);
STATIC_V1_RESULT_OFFSET(fatigue_counter, 28);
STATIC_V1_RESULT_OFFSET(player_hp, 32);
STATIC_V1_RESULT_OFFSET(player_max_hp, 40);
STATIC_V1_RESULT_OFFSET(player_block, 48);
STATIC_V1_RESULT_OFFSET(opponent_hp, 56);
STATIC_V1_RESULT_OFFSET(opponent_max_hp, 64);
STATIC_V1_RESULT_OFFSET(opponent_block, 72);
STATIC_V1_RESULT_OFFSET(out_of_stamina_count, 80);
STATIC_V1_RESULT_OFFSET(event_count, 84);
STATIC_V1_RESULT_OFFSET(player_damage_dealt, 88);
STATIC_V1_RESULT_OFFSET(opponent_damage_dealt, 96);
STATIC_V1_RESULT_OFFSET(player_healing_done, 104);
STATIC_V1_RESULT_OFFSET(opponent_healing_done, 112);
STATIC_V1_RESULT_OFFSET(player_crits, 120);
STATIC_V1_RESULT_OFFSET(opponent_crits, 124);
STATIC_V1_RESULT_OFFSET(player_misses, 128);
STATIC_V1_RESULT_OFFSET(opponent_misses, 132);
STATIC_V1_RESULT_OFFSET(n_placed_items, 136);
STATIC_V1_RESULT_OFFSET(item_activations, 140);
#undef STATIC_V1_RESULT_OFFSET
} // namespace static_v1::abi
