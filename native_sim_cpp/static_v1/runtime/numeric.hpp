#pragma once
#include "types.hpp"
#include <cmath>
#include <type_traits>

// Static numeric operations mirror the frozen gd_rt scalar rules. Operand
// types are resolved by the lowering pass, not carried by a runtime tag.
// Entry validation/type analysis owns supported ranges. No hot finite checks.
namespace static_v1::numeric {
template<class T> inline constexpr bool is_int = std::is_same_v<std::remove_cvref_t<T>, I64>;
template<class T> inline constexpr bool is_scalar = is_int<T> ||
    std::is_same_v<std::remove_cvref_t<T>, F64> || std::is_same_v<std::remove_cvref_t<T>, bool>;
template<class T> concept Scalar = is_scalar<T>;
template<class A, class B> using promoted_t = std::conditional_t<is_int<A> && is_int<B>, I64, F64>;

template<Scalar T> constexpr F64 as_float(T value) noexcept { return static_cast<F64>(value); }
template<Scalar T> constexpr I64 as_int(T value) noexcept { return static_cast<I64>(value); }
template<Scalar T> constexpr bool truth(T value) noexcept { return value != T{0}; }
inline constexpr F64 f32_d(F64 value) noexcept { return static_cast<F64>(static_cast<F32>(value)); }

template<Scalar A, Scalar B> constexpr promoted_t<A, B> add(A a, B b) noexcept {
    if constexpr (is_int<A> && is_int<B>) return a + b;
    else return as_float(a) + as_float(b);
}
template<Scalar A, Scalar B> constexpr promoted_t<A, B> sub(A a, B b) noexcept {
    if constexpr (is_int<A> && is_int<B>) return a - b;
    else return as_float(a) - as_float(b);
}
template<Scalar A, Scalar B> constexpr promoted_t<A, B> mul(A a, B b) noexcept {
    if constexpr (is_int<A> && is_int<B>) return a * b;
    else return as_float(a) * as_float(b);
}
template<Scalar A, Scalar B> constexpr promoted_t<A, B> div(A a, B b) noexcept {
    if constexpr (is_int<A> && is_int<B>) return b == 0 ? I64{0} : a / b;
    else return as_float(a) / as_float(b);
}
template<Scalar A, Scalar B> inline promoted_t<A, B> mod(A a, B b) noexcept {
    if constexpr (is_int<A> && is_int<B>) return b == 0 ? I64{0} : a % b;
    else return std::fmod(as_float(a), as_float(b));
}
template<Scalar T> constexpr auto neg(T value) noexcept {
    if constexpr (std::is_same_v<std::remove_cvref_t<T>, bool>) return -as_int(value);
    else return -value;
}
template<Scalar T> constexpr T pos(T value) noexcept { return value; }
template<Scalar A, Scalar B> constexpr bool eq(A a, B b) noexcept {
    if constexpr (!std::is_same_v<std::remove_cvref_t<A>, F64> &&
                  !std::is_same_v<std::remove_cvref_t<B>, F64>) return as_int(a) == as_int(b);
    else return as_float(a) == as_float(b);
}
// gd_lt/gd_le convert even two Int operands to double; equality differs.
template<Scalar A, Scalar B> constexpr bool lt(A a, B b) noexcept { return as_float(a) < as_float(b); }
template<Scalar A, Scalar B> constexpr bool le(A a, B b) noexcept { return as_float(a) <= as_float(b); }
template<Scalar A, Scalar B> constexpr bool gt(A a, B b) noexcept { return lt(b, a); }
template<Scalar A, Scalar B> constexpr bool ge(A a, B b) noexcept { return le(b, a); }
template<Scalar A, Scalar B> constexpr promoted_t<A, B> min(A a, B b) noexcept {
    if constexpr (is_int<A> && is_int<B>) return a < b ? a : b;
    else { const F64 x = as_float(a), y = as_float(b); return x < y ? x : y; }
}
template<Scalar A, Scalar B> constexpr promoted_t<A, B> max(A a, B b) noexcept {
    if constexpr (is_int<A> && is_int<B>) return a > b ? a : b;
    else { const F64 x = as_float(a), y = as_float(b); return x > y ? x : y; }
}
template<Scalar V, Scalar L, Scalar H> constexpr auto clamp(V value, L low, H high) noexcept {
    if constexpr (is_int<V> && is_int<L> && is_int<H>) return value < low ? low : (value > high ? high : value);
    else {
        const F64 v = as_float(value), lo = as_float(low), hi = as_float(high);
        return v < lo ? lo : (v > hi ? hi : v);
    }
}
template<Scalar T> inline auto abs(T value) noexcept {
    if constexpr (is_int<T>) return value < 0 ? -value : value;
    else return std::abs(as_float(value));
}
template<Scalar T> inline F64 floor(T value) noexcept { return std::floor(as_float(value)); }
template<Scalar T> inline F64 ceil(T value) noexcept { return std::ceil(as_float(value)); }
template<Scalar T> inline F64 round(T value) noexcept { return std::round(as_float(value)); }
template<Scalar T> constexpr auto sign(T value) noexcept {
    if constexpr (is_int<T>) return I64{(value > 0) - (value < 0)};
    else { const F64 v = as_float(value); return static_cast<F64>((v > 0) - (v < 0)); }
}
} // namespace static_v1::numeric
