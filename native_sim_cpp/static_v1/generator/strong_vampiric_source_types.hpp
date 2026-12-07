#pragma once
#include "typed_arrays.hpp"
#include "../runtime/numeric.hpp"
#include <bit>
#include <type_traits>

// Private StrongVamp456 field only. IntArray cells contain F64 OBJECT BITS,
// never numeric Int values. No FloatArray/iteration/index/identity API opens.
namespace static_v1::strong_vampiric {
struct Ref { arrays::IntArray bits{}; };
static_assert(sizeof(Ref)==sizeof(void*) && std::is_trivially_copyable_v<Ref>);
static_assert(sizeof(F64)==sizeof(I64));
inline arrays::Status clear(Ref queue) noexcept { return arrays::clear(queue.bits); }
inline arrays::Status push(Ref queue,F64 value) noexcept {
    return arrays::append(queue.bits,std::bit_cast<I64>(value));
}
struct Pop { bool present=false; F64 value=0.0; };
inline Pop pop_front(Ref queue) noexcept {
    // Producer proof:annotated Source Array is initialized with a fresh header
    // before ready,including attached/excess instances. No Null field writer.
    auto& node=*queue.bits.node;
    if(node.length==0)return {};
    const I64 first=node.slots[0];
    for(std::uint32_t i=1;i<node.length;++i)node.slots[i-1]=node.slots[i];
    --node.length; // Source keeps initialized physical tail,not vector.pop_back.
    return {true,std::bit_cast<F64>(first)};
}
inline F64 subpop(F64 current,Ref queue) noexcept {
    const auto oldest=pop_front(queue);
    // gd_sub(Float,Null)->Null;gd_coerce_float(Null)->+0. No arithmetic on
    // current here,including sNaN/-0;empty is NOT current-Float0.
    return oldest.present ? numeric::sub(current,oldest.value) : F64{0.0};
}
} // namespace static_v1::strong_vampiric
