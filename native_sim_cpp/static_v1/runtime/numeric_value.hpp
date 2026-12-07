#pragma once
#include "numeric.hpp"
#include <cstdint>
#include <type_traits>
#include <utility>

// Opt-in representation for a SOURCE NUMERIC slot proven to contain only
// Int or Float. This is not a Null/object/container value and has no implicit
// scalar conversion. Bool remains a separate source tag. Admission, lifecycle
// closure and integer-overflow domains belong to the compiler/entry contract.
// Each active branch calls the already-frozen numeric primitive: never eagerly
// convert the inactive Int payload to Float or change the caller's FP controls.
// Source: frozen gd_rt.hpp scalar helpers and gd_rt.cpp gd_add/sub/mul/div/mod.
namespace static_v1::numeric_value {
class Value {
public:
    enum class Kind : std::uint8_t { integer, floating };
private:
    union Payload {
        I64 integer;
        F64 floating;
        constexpr explicit Payload(I64 v) noexcept : integer(v) {}
        constexpr explicit Payload(F64 v) noexcept : floating(v) {}
    } payload_;
    Kind kind_;
    constexpr explicit Value(I64 v) noexcept : payload_(v), kind_(Kind::integer) {}
    constexpr explicit Value(F64 v) noexcept : payload_(v), kind_(Kind::floating) {}
public:
    constexpr Value() noexcept : Value(I64{0}) {}
    static constexpr Value from_int(I64 v) noexcept { return Value(v); }
    static constexpr Value from_float(F64 v) noexcept { return Value(v); }
    constexpr Kind kind() const noexcept { return kind_; }
    constexpr bool is_int() const noexcept { return kind_ == Kind::integer; }
    // Only visit() (or a caller that has checked kind()) reads active payload.
    constexpr I64 integer() const noexcept { return payload_.integer; }
    constexpr F64 floating() const noexcept { return payload_.floating; }
};
static_assert(std::is_trivially_copyable_v<Value>);
static_assert(!std::is_convertible_v<Value, I64> && !std::is_convertible_v<Value, F64>);
static_assert(!std::is_constructible_v<Value, bool>);

template<class T> inline constexpr bool is_value = std::is_same_v<std::remove_cvref_t<T>, Value>;
template<class T> concept Operand = numeric::Scalar<T> || is_value<T>;
template<class T> inline constexpr bool can_be_int = is_value<T> || numeric::is_int<T>;

template<class Fn> constexpr decltype(auto) visit(const Value& value, Fn&& fn) {
    using IntResult = decltype(fn(I64{}));
    using FloatResult = decltype(fn(F64{}));
    static_assert(std::is_same_v<IntResult, FloatResult>, "numeric visit result must have one explicit C++ type");
    if (value.is_int()) return fn(value.integer());
    return fn(value.floating());
}
template<numeric::Scalar T, class Fn> constexpr decltype(auto) visit(T value, Fn&& fn) {
    return fn(value);
}

template<class T> requires (numeric::is_int<T> || std::is_same_v<std::remove_cvref_t<T>, F64>)
constexpr Value wrap(T value) noexcept {
    if constexpr (numeric::is_int<T>) return Value::from_int(value);
    else return Value::from_float(value);
}

template<Operand A, Operand B, class Operation> requires (is_value<A> || is_value<B>)
constexpr auto binary(A a, B b, Operation operation) {
    // If either static operand is Float/Bool, source arithmetic always returns
    // Float. With two potentially-Int operands the result keeps its source tag.
    using Result = std::conditional_t<can_be_int<A> && can_be_int<B>, Value, F64>;
    return visit(a, [&](auto left) -> Result {
        return visit(b, [&](auto right) -> Result {
            if constexpr (is_value<Result>) return wrap(operation(left, right));
            else return operation(left, right);
        });
    });
}

#define STATIC_V1_NUMERIC_BINARY(name) \
template<Operand A, Operand B> requires (is_value<A> || is_value<B>) \
constexpr auto name(A a, B b) { \
    return binary(a,b,[](auto x,auto y) { return numeric::name(x,y); }); \
}
STATIC_V1_NUMERIC_BINARY(add)
STATIC_V1_NUMERIC_BINARY(sub)
STATIC_V1_NUMERIC_BINARY(mul)
STATIC_V1_NUMERIC_BINARY(div)
STATIC_V1_NUMERIC_BINARY(mod)
#undef STATIC_V1_NUMERIC_BINARY

#define STATIC_V1_NUMERIC_COMPARE(name) \
template<Operand A, Operand B> requires (is_value<A> || is_value<B>) \
constexpr bool name(A a,B b) { \
    return visit(a,[&](auto x) { return visit(b,[&](auto y) { return numeric::name(x,y); }); }); \
}
STATIC_V1_NUMERIC_COMPARE(eq)
STATIC_V1_NUMERIC_COMPARE(lt)
STATIC_V1_NUMERIC_COMPARE(le)
STATIC_V1_NUMERIC_COMPARE(gt)
STATIC_V1_NUMERIC_COMPARE(ge)
#undef STATIC_V1_NUMERIC_COMPARE

constexpr F64 as_float(Value value) { return visit(value,[](auto v) { return numeric::as_float(v); }); }
constexpr I64 as_int(Value value) { return visit(value,[](auto v) { return numeric::as_int(v); }); }
constexpr bool truth(Value value) { return visit(value,[](auto v) { return numeric::truth(v); }); }
constexpr Value neg(Value value) { return visit(value,[](auto v) { return wrap(numeric::neg(v)); }); }
constexpr Value pos(Value value) { return value; }
} // namespace static_v1::numeric_value
