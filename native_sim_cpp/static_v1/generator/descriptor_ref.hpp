#pragma once
#include "../runtime/types.hpp"

namespace static_v1 {
// Identity domain separate from EntityId and ScriptKind. engine_wrapper's
// descriptor cache is keyed by registered wire kind, not by its script alias.
// For a full descriptor key is its wire kind. For a placeholder key is its
// literal-name token: two aliases of one unregistered kind create DIFFERENT
// objects,whereas after registration both aliases resolve to the same object.
// Constructor descriptor=null is neither.
// The admitted install preregisters both sides before setup and admits no later
// register/fromDict mutation: a captured placeholder therefore remains distinct
// from a full descriptor. Unknown names/reflection require another cold key map.
inline constexpr std::uint16_t no_descriptor_key = 65535;
struct DescriptorRef {
    std::uint16_t key = no_descriptor_key;
    bool full = false;
    constexpr bool is_null() const noexcept { return key == no_descriptor_key; }
    friend constexpr bool operator==(DescriptorRef, DescriptorRef) = default;
};
inline constexpr DescriptorRef no_descriptor{};
static_assert(std::is_trivially_copyable_v<DescriptorRef>);
} // namespace static_v1
