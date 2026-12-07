#pragma once
#include <cstdint>
#include <type_traits>
namespace static_v1::ring_params {
// Exactly the fourteen String identities consumed by the authenticated Ring
// expressions. No String storage,Null,numeric coercion or generic ParamKey.
enum class Key : std::uint8_t {
    lucky,regeneration,vampirism,spikes,mana,empower,heat,poison,blind,cold,
    scale1,scale2,scale3,scale4
};
static_assert(std::is_trivially_copyable_v<Key>);
}
