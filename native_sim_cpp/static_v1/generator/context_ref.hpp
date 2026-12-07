#pragma once
#include <type_traits>

namespace static_v1 {
// These are typed references to THIS battle's already constructed singletons.
// No pool/index, Variant, owning pointer, iteration, or cross-battle identity.
// Source CoreItem.ctx is Null before setup: that phase is NOT inhabited by this
// ContextRef contract. Only its resolved BASE field after_setup may create it.
struct ContextRef {
    friend constexpr bool operator==(ContextRef,ContextRef) noexcept = default;
};
struct CoreRngRef {
    friend constexpr bool operator==(CoreRngRef,CoreRngRef) noexcept = default;
};
static_assert(std::is_trivially_copyable_v<ContextRef>);
static_assert(std::is_trivially_copyable_v<CoreRngRef>);
} // namespace static_v1
