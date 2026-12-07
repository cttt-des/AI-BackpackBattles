#include "../runtime/numeric_value.hpp"
#include <bit>
#include <cstdint>
#include <iostream>
#include <limits>
#include <type_traits>
#include <xmmintrin.h>

// Component comparison against the existing frozen numeric.hpp primitives.
// No DLL/battle/Wave acceptance. ROOT alone builds/runs this source managed.
namespace n = static_v1::numeric;
namespace nv = static_v1::numeric_value;
using static_v1::I64;
using static_v1::F64;
#if defined(__GNUC__)
#define NUM_NOINLINE __attribute__((noinline))
#elif defined(_MSC_VER)
#define NUM_NOINLINE __declspec(noinline)
#else
#define NUM_NOINLINE
#endif
template<class Fn> NUM_NOINLINE auto evaluate(Fn fn) { return fn(); }
struct Bits { int kind; std::uint64_t payload; bool operator==(const Bits&) const = default; };
Bits bits(I64 v) { return {0, static_cast<std::uint64_t>(v)}; }
Bits bits(F64 v) { return {1, std::bit_cast<std::uint64_t>(v)}; }
Bits bits(bool v) { return {2, static_cast<std::uint64_t>(v)}; }
Bits bits(nv::Value v) { return v.is_int() ? bits(v.integer()) : bits(v.floating()); }
std::uint64_t checks = 0;
bool good = true;
template<class Actual, class Expected>
void check(const char* name, std::uint32_t mode, Actual actual, Expected expected) {
    const auto saved = _mm_getcsr();
    _mm_setcsr(mode & ~std::uint32_t{63});
    const auto a = bits(evaluate(actual));
    const auto acsr = _mm_getcsr();
    _mm_setcsr(mode & ~std::uint32_t{63});
    const auto e = bits(evaluate(expected));
    const auto ecsr = _mm_getcsr();
    _mm_setcsr(saved);
    ++checks;
    if ((a != e || acsr != ecsr) && good) {
        good = false;
        std::cerr << "{\"case\":\"" << name << "\",\"actual_kind\":" << a.kind
                  << ",\"expected_kind\":" << e.kind << ",\"actual_bits\":" << a.payload
                  << ",\"expected_bits\":" << e.payload << ",\"actual_mxcsr\":" << acsr
                  << ",\"expected_mxcsr\":" << ecsr << "}\n";
    }
}
template<class A,class B> void pair(A a,B b,std::uint32_t mode,bool remainder=true) {
    const auto va = nv::wrap(a), vb = nv::wrap(b);
#define NUM_COMPARE(operation) \
    check(#operation " left",mode,[&] { return nv::operation(va,b); },[&] { return n::operation(a,b); }); \
    check(#operation " right",mode,[&] { return nv::operation(a,vb); },[&] { return n::operation(a,b); }); \
    check(#operation " both",mode,[&] { return nv::operation(va,vb); },[&] { return n::operation(a,b); })
    NUM_COMPARE(add); NUM_COMPARE(sub); NUM_COMPARE(mul); NUM_COMPARE(div);
    if(remainder) { NUM_COMPARE(mod); }
    NUM_COMPARE(eq); NUM_COMPARE(lt); NUM_COMPARE(le); NUM_COMPARE(gt); NUM_COMPARE(ge);
#undef NUM_COMPARE
    check("as_float",mode,[&] { return nv::as_float(va); },[&] { return n::as_float(a); });
    check("truth",mode,[&] { return nv::truth(va); },[&] { return n::truth(a); });
    check("positive",mode,[&] { return nv::pos(va); },[&] { return n::pos(a); });
}
void lifecycle(std::uint32_t mode) {
    nv::Value state = nv::Value::from_int(0);
    const auto copied_before_callback = state;
    check("initial Int tag",mode,[&] { return state; },[] { return I64{0}; });
    // One shared field is read/written by successive callbacks. Each RHS
    // operation is the original primitive with the actual active source tag.
    F64 expected = 0.0;
    for(int i=0;i<8;++i) {
        const auto prior = state;
        const F64 amount = i == 0 ? -0.0 : 0.25;
        check("callback update",mode,[&] {
            state = nv::Value::from_float(nv::add(prior,amount));return state;
        },[&] { expected = i == 0 ? n::add(I64{0},amount) : n::add(expected,amount);return expected; });
    }
    check("copied alias retains Int",mode,[&] { return copied_before_callback; },[] { return I64{0}; });
    state = nv::Value::from_int(0);
    check("prepare resets Int",mode,[&] { return state; },[] { return I64{0}; });
    state = nv::Value::from_float(-0.0);
    const auto alias = state;
    state = nv::Value::from_int(std::numeric_limits<I64>::max());
    check("alias preserves negative zero",mode,[&] { return alias; },[] { return -0.0; });
    check("I64 max transport",mode,[&] { return state; },[] { return std::numeric_limits<I64>::max(); });
    check("I64 min transport",mode,[] { return nv::Value::from_int(std::numeric_limits<I64>::min()); },[] { return std::numeric_limits<I64>::min(); });
}
int main() {
    const std::uint32_t entry = _mm_getcsr();
    static_assert(std::is_same_v<decltype(nv::add(nv::Value{},F64{})),F64>);
    static_assert(std::is_same_v<decltype(nv::add(nv::Value{},bool{})),F64>);
    static_assert(std::is_same_v<decltype(nv::add(nv::Value{},I64{})),nv::Value>);
    static_assert(!std::is_convertible_v<nv::Value,F64>);
    volatile I64 integers[] = {0,1,-1,9007199254740993LL,std::numeric_limits<I64>::max(),std::numeric_limits<I64>::min()};
    volatile F64 floats[] = {0.0,-0.0,1.5,-2.25,std::numeric_limits<F64>::denorm_min(),1000000.0};
    for(std::uint32_t rounding=0;rounding<4;++rounding)for(std::uint32_t denormal=0;denormal<4;++denormal) {
        const auto mode = (entry & ~std::uint32_t{0xe040}) | (rounding<<13) |
            ((denormal&1)?0x8000:0) | ((denormal&2)?0x40:0);
        // Integer arithmetic avoids signed overflow and MIN/-1. Transport and
        // comparisons still cover all int64 boundary bit patterns.
        for(auto& raw:integers) {
            const I64 value=raw;
            pair(value,I64{0},mode); // Source Int divide/mod zero return Int0.
            pair(value,F64{1.5},mode);
            check("I64 exact equality vs double ordering",mode,
                [&] { return nv::eq(nv::Value::from_int(value),I64{9007199254740992LL}); },
                [&] { return n::eq(value,I64{9007199254740992LL}); });
        }
        for(auto& raw:floats) {
            const F64 value=raw;
            pair(value,F64{1.5},mode);
            check("as_int finite",mode,[&] { return nv::as_int(nv::Value::from_float(value)); },[&] { return n::as_int(value); });
            check("negative",mode,[&] { return nv::neg(nv::Value::from_float(value)); },[&] { return n::neg(value); });
            check("Bool is static operand",mode,[&] { return nv::add(nv::Value::from_float(value),true); },[&] { return n::add(value,true); });
        }
        lifecycle(mode);
    }
    _mm_setcsr(entry);
    std::cout << "{\"passed\":" << (good?"true":"false") << ",\"checks\":" << checks
              << ",\"scope\":\"numeric_two_tag_vs_frozen_primitives\",\"dll_differential\":false,\"battle\":false}\n";
    return good?0:1;
}
