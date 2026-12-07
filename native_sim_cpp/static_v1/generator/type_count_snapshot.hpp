#pragma once
#include "typed_arrays.hpp"
#include "../runtime/numeric.hpp"
#include <array>
#include <type_traits>

// Closed projection of CoreItem.countTypes,not a general Dictionary. Only
// Source CoreConst.Type's thirty fixed Int keys are observable in this domain.
namespace static_v1::type_counts {
inline constexpr std::size_t key_count=30;
struct Snapshot {
    std::array<I64,key_count> values{};
};
static_assert(std::is_trivially_copyable_v<Snapshot> && std::is_standard_layout_v<Snapshot>);
static_assert(sizeof(Snapshot)==key_count*sizeof(I64));

inline void increment(Snapshot& result,I64 type) noexcept {
    // This is the Source key-domain projection,not an arbitrary-ID guard.
    // Unknown Int keys acquire Null+Int1 -> Null in the original Dict. No
    // admitted consumer can observe those entries or enumerate the Dict.
    if(type>=I64{0} && type<I64{30}) {
        auto& count=result.values[static_cast<std::size_t>(type)];
        // Actual entity/uint32 Array capacities keep these Int counts in I64.
        // Do not claim arbitrary signed-overflow behavior outside that domain.
        count=numeric::add(count,I64{1});
    }
}

template<I64 Key> constexpr I64 at(const Snapshot& value) noexcept {
    static_assert(Key>=I64{0} && Key<I64{30},"only a fixed Source Type key is observable");
    return value.values[static_cast<std::size_t>(Key)];
}

template<class GetTypes> Snapshot collect(arrays::ItemArray items,GetTypes&& get_types) {
    Snapshot result; // Source initializes each declared Type key with Int0.
    // gd_iter_seq(Null) is empty in this exact Source loop. Do not generalize
    // this to Null.size/empty/capture or other Array operations.
    if(items.is_null())return result;
    const auto outer=arrays::capture(items).value;
    for(std::uint32_t n=0;n<outer.length;++n) {
        // Captured length and LIVE slots,including Source's retained old tail.
        const EntityId item=arrays::captured_at_assume_in_range(outer,n);
        const arrays::IntArray types=get_types(item); // exactly once per item occurrence
        if(types.is_null())continue; // Null item/getTypes -> Null -> empty inner iteration
        const auto inner=arrays::capture(types).value;
        for(std::uint32_t p=0;p<inner.length;++p)
            increment(result,arrays::captured_at_assume_in_range(inner,p));
    }
    return result;
}
} // namespace static_v1::type_counts
