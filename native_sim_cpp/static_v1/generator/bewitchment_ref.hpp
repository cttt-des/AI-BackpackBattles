#pragma once
#include "nullable_i64.hpp"
#include "type_count_snapshot.hpp"
#include <array>
#include <cstdint>
#include <type_traits>

// Feature-private VALUE projections, never general Dictionary/Array identities.
namespace static_v1::bewitchment {
struct Counts {
    std::array<I64,3> values{}; // Nature26, Dark25, Ice28, in Source roll order.
    bool present=false;        // Source uninitialized typesDict is real Null.
};
inline Counts project(const type_counts::Snapshot& source) noexcept {
    return {{{source.values[26],source.values[25],source.values[28]}},true};
}
static_assert(sizeof(Counts)==32 && std::is_trivially_copyable_v<Counts>);

// The closed key universe is the eleven Int stack keys plus a DISTINCT Null.
// Slot11 is storage only: it is neither Source Int0 nor Source Int-1.
struct Picks {
    std::array<I64,12> values{};
    std::array<std::uint8_t,12> order{};
    std::uint8_t length=0;
    std::uint16_t presence=0;
    static constexpr std::uint8_t slot(I64Choice key) noexcept {
        return key.present?static_cast<std::uint8_t>(key.value-I64{100}):std::uint8_t{11};
    }
    static constexpr I64Choice key(std::uint8_t slot) noexcept {
        return slot==11?I64Choice::none():I64Choice::some(I64{100}+slot);
    }
    void set(I64Choice k,I64 value) noexcept {
        const auto s=slot(k);const auto bit=std::uint16_t(1u<<s);
        if(!(presence&bit)) {presence|=bit;order[length++]=s;}
        values[s]=value;
    }
    void add(I64Choice k,I64 value) noexcept {
        const auto s=slot(k);
        set(k,numeric::add(values[s],value)); // missing base is Source Int0.
    }
    I64 at(I64Choice k) const noexcept {return values[slot(k)];}
    std::size_t size() const noexcept {return length;}
    I64Choice operator[](std::size_t index) const noexcept {return key(order[index]);}
};
inline Picks copy_add(Picks value,I64 literal_key,I64 amount) noexcept {
    value.add(I64Choice::some(literal_key),amount);return value;
}
static_assert(sizeof(Picks)==112 && std::is_trivially_copyable_v<Picks>);
// All slot/key accesses are certified at the Source boundary; no public IDs,
// mutable aliases, heap headers, array API or field union is admitted here.
} // namespace static_v1::bewitchment
