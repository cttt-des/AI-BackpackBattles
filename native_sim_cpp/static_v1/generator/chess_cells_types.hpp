#pragma once
// Private Chess finite payload, not a general Variant or integer grid mirror.
// Root seam required in typed_arrays.hpp: ElementExtension<T>:false_type and
// Element's final || ElementExtension<T>::value. Existing families stay intact.
#include "typed_arrays.hpp"
#include "../runtime/rng.hpp"
#include <cmath>
#include <cstring>
#include <type_traits>
#include <utility>

namespace static_v1::chess_cells {
struct Vector2 { F64 x=0.0,y=0.0; };
enum class Tag : std::uint8_t { null=0,vector=4 }; // GdVal storage tags
struct CellChoice {
    Vector2 vector{};
    Tag tag=Tag::null;
    static constexpr CellChoice null() noexcept {return {};}
    static constexpr CellChoice from_xy(F64 x,F64 y) noexcept {return {{x,y},Tag::vector};}
    constexpr bool is_null() const noexcept {return tag==Tag::null;}
    constexpr bool is_vector() const noexcept {return tag==Tag::vector;}
    friend bool operator==(CellChoice a,CellChoice b) noexcept {
        if(a.tag!=b.tag)return false;
        if(a.is_null())return true;
        return a.vector.x==b.vector.x && a.vector.y==b.vector.y;
    }
};
static_assert(sizeof(CellChoice)==24 && std::is_trivially_copyable_v<CellChoice>);
static_assert(std::is_standard_layout_v<CellChoice> && sizeof(Vector2)==16);

// The source builtin's TYPE_VECTOR2 is 5, distinct from GdVal's Vec2 tag 4.
inline I64 source_typeof(CellChoice value) noexcept {return value.is_vector()?I64{5}:I64{0};}
inline bool truth(CellChoice value) noexcept {
    return value.is_vector() && (value.vector.x!=0.0 || value.vector.y!=0.0);
}
inline CellChoice add(CellChoice a,CellChoice b) noexcept {
    if(!a.is_vector()||!b.is_vector())return {};
    return CellChoice::from_xy(a.vector.x+b.vector.x,a.vector.y+b.vector.y);
}
inline CellChoice sub(CellChoice a,CellChoice b) noexcept {
    if(!a.is_vector()||!b.is_vector())return {};
    return CellChoice::from_xy(a.vector.x-b.vector.x,a.vector.y-b.vector.y);
}
inline CellChoice mul(CellChoice a,CellChoice b) noexcept {
    if(!a.is_vector()||!b.is_vector())return {};
    return CellChoice::from_xy(a.vector.x*b.vector.x,a.vector.y*b.vector.y);
}
inline CellChoice div(CellChoice a,CellChoice b) noexcept {
    if(!a.is_vector()||!b.is_vector())return {};
    return CellChoice::from_xy(a.vector.x/b.vector.x,a.vector.y/b.vector.y);
}
template<class N> concept Scalar = std::is_same_v<N,I64> || std::is_same_v<N,F64>;
template<Scalar N> CellChoice mul(CellChoice a,N b) noexcept {
    if(!a.is_vector())return {};
    // Original gd_mul_slow calls as_float only AFTER the Vec2/type tests.
    const F64 scale=static_cast<F64>(b);
    return CellChoice::from_xy(a.vector.x*scale,a.vector.y*scale);
}
template<Scalar N> CellChoice mul(N a,CellChoice b) noexcept {return mul(b,a);}
template<Scalar N> CellChoice div(CellChoice a,N b) noexcept {
    if(!a.is_vector())return {};
    const F64 scale=static_cast<F64>(b);
    return CellChoice::from_xy(a.vector.x/scale,a.vector.y/scale);
}
inline CellChoice neg(CellChoice a) noexcept {
    if(!a.is_vector())return {};
    return CellChoice::from_xy(-a.vector.x,-a.vector.y);
}
inline CellChoice round(CellChoice a) noexcept {
    if(!a.is_vector())return {};
    // Actual Vec2.round method. Scalar gd_round uses std::round and differs.
    auto rnd = [](double d) { return d >= 0.0 ? std::floor(d + 0.5) : -std::floor(-d + 0.5); };
    return CellChoice::from_xy(rnd(a.vector.x),rnd(a.vector.y));
}
inline std::uint64_t splitmix64(std::uint64_t x) noexcept {
    x += 0x9e3779b97f4a7c15ULL;
    x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9ULL;
    x = (x ^ (x >> 27)) * 0x94d049bb133111ebULL;
    return x ^ (x >> 31);
}
inline std::uint64_t hash(CellChoice value) noexcept {
    if(value.is_null())return 0x1234567ULL;
    std::uint64_t bx=0,by=0;
    double x=(value.vector.x==0.0)?0.0:value.vector.x;
    double y=(value.vector.y==0.0)?0.0:value.vector.y;
    std::memcpy(&bx,&x,8);std::memcpy(&by,&y,8);
    return splitmix64(bx)^(splitmix64(by)*0x9e3779b97f4a7c15ULL);
}

// x/y cannot return Float for Null. A separate private Vector2 type is used
// only after exact Source branch proof. No CellChoice->Float/Vector2 coercion.
// Root's specific getItemInCell(globalCell)!=Null branch implies globalCell is
// Vec2 (the canonical grid has no Null key), hence both add operands are Vec2.
inline Vector2 vector_assume_present(CellChoice value) noexcept {return value.vector;}
inline F64 x(Vector2 value) noexcept {return value.x;}
inline F64 y(Vector2 value) noexcept {return value.y;}
} // namespace static_v1::chess_cells

namespace static_v1::arrays {
template<> struct ElementExtension<chess_cells::CellChoice> : std::true_type {};
template<> inline Result<chess_cells::CellChoice> missing_element<chess_cells::CellChoice>() noexcept {
    return {Status::ok,chess_cells::CellChoice::null()};
}
} // namespace static_v1::arrays

namespace static_v1::chess_cells {
using Cells=arrays::Ref<CellChoice>;
using Store=arrays::Store<CellChoice>;
using Capture=arrays::Capture<CellChoice>;
// Foreach-only Null -> zero iterations, not Null.size/empty/has -> successful0.
inline Capture capture(Cells cells) noexcept {
    return {cells,cells.is_null()?0u:cells.node->length};
}
inline CellChoice captured_at(Capture captured,std::uint32_t index) noexcept {
    return arrays::captured_at_assume_in_range(captured,index);
}
// Exact name emitted by normal foreach lowering;retain the original wrapper.
inline CellChoice captured_at_assume_in_range(Capture captured,std::uint32_t index) noexcept {
    return captured_at(captured,index);
}
inline void math_shuffle(Cells cells,RngStream& math_rng) noexcept {
    // Frozen shuffle_array plus private no-timer-watch producer proof.
    if(cells.is_null()||cells.node->length<2)return;
    for(I64 i=static_cast<I64>(cells.node->length)-1;i>0;--i) {
        const std::uint32_t j=math_rng.randi()%static_cast<std::uint32_t>(i+1);
        std::swap(cells.node->slots[static_cast<std::size_t>(i)],cells.node->slots[j]);
    }
}
} // namespace static_v1::chess_cells
