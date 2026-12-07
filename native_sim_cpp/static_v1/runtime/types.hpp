#pragma once
#include <cstdint>
#include <limits>
#include <type_traits>

namespace static_v1 {
using I64 = std::int64_t;
using F64 = double;
using F32 = float;
using EntityId = std::uint16_t;
using EventId = std::int32_t;
using DamageId = std::int32_t;
using SignalKey = std::uint16_t;
using MethodId = std::uint16_t;
inline constexpr EntityId no_entity = std::numeric_limits<EntityId>::max();
inline constexpr EventId no_event = -1;
inline constexpr DamageId no_damage = -1;
inline constexpr SignalKey no_signal = std::numeric_limits<SignalKey>::max();

// Signal-specific lowering assigns these typed slots; no Variant or object
// ownership travels through the synchronous callback boundary.
struct EventArgs {
    EventId event = no_event;
    EntityId origin = no_entity;
    F64 amount = 0.0;
    I64 integer = 0;
    bool boolean = false;
    DamageId damage = no_damage;
    EntityId secondary = no_entity;
};
static_assert(std::is_trivially_copyable_v<EventArgs>);
} // namespace static_v1
