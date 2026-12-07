#pragma once
#include "descriptor_ref.hpp"
#include "nullable_i64.hpp"
#include <array>
#include <cstddef>

namespace static_v1::card_counts {
// Private LOCAL projection of Joker.counter and Deck.countDuplicates.descriptors.
// No identity, alias, stored-field, general Dictionary or Descriptor Array API.
// Full descriptors are shared by registered wire kind, not by Card actor.
inline constexpr std::array<std::uint16_t,8> keys{0,125,227,239,373,461,462,508};
constexpr int slot(DescriptorRef key) noexcept {
    if(!key.full||key.is_null())return -1;
    for(std::size_t n=0;n<keys.size();++n)if(keys[n]==key.key)return static_cast<int>(n);
    return -1;
}
struct Counts {
    std::array<I64,8> values{};
    std::array<std::uint8_t,8> order{};
    std::uint8_t distinct=0;
    I64 total=0;
};
inline bool add(Counts& counts,DescriptorRef key) noexcept {
    const int n=slot(key);
    if(n<0)return false; // Null/placeholder/foreign descriptor is NOT Card0.
    auto& value=counts.values[static_cast<std::size_t>(n)];
    if(value==0)counts.order[counts.distinct++]=static_cast<std::uint8_t>(n);
    ++value;++counts.total; // Exact Source prefix bound <=65533,never I64 overflow.
    return true;
}
constexpr std::size_t size(const Counts& counts) noexcept {return counts.distinct;}
constexpr DescriptorRef key_at(const Counts& counts,std::size_t index) noexcept {
    return {keys[counts.order[index]],true}; // Original captured key foreach only.
}
constexpr I64Choice find(const Counts& counts,DescriptorRef key) noexcept {
    const int n=slot(key);
    if(n<0||counts.values[static_cast<std::size_t>(n)]==0)return I64Choice::none();
    return I64Choice::some(counts.values[static_cast<std::size_t>(n)]);
}
constexpr I64 duplicates(const Counts& counts) noexcept {
    return counts.total-static_cast<I64>(counts.distinct);
}
static_assert(std::is_trivially_copyable_v<Counts>);
} // namespace static_v1::card_counts
