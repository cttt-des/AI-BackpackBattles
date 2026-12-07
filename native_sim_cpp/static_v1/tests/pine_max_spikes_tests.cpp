#include "../runtime/numeric_value.hpp"
#include <array>
#include <bit>
#include <cstdio>
#include <cstdint>
#include <limits>
#include <stdexcept>
#include <xmmintrin.h>

using namespace static_v1;
namespace n=static_v1::numeric;
namespace nv=static_v1::numeric_value;
namespace {
unsigned checks=0;
void check(bool value,const char* why) {++checks;if(!value)throw std::runtime_error(why);}
struct Bits {bool integer;std::uint64_t payload;bool operator==(const Bits&)const=default;};
Bits bits(I64 value) {return {true,static_cast<std::uint64_t>(value)};}
Bits bits(F64 value) {return {false,std::bit_cast<std::uint64_t>(value)};}
Bits bits(nv::Value value) {return value.is_int()?bits(value.integer()):bits(value.floating());}
__attribute__((noinline)) nv::Value selected_min(nv::Value value,I64 maximum) {
    // Exact CPP expression from the new single int_float/I64 binding. Ordinary
    // scalar primitive is already frozen;this checks active tag/FP transport.
    return nv::binary(value,maximum,[](auto x,auto y) {return n::min(x,y);});
}
template<class T> __attribute__((noinline)) T scalar_min(T value,I64 maximum) {
    return n::min(value,maximum);
}
template<class T> void compare(T value,I64 cap,std::uint32_t mode) {
    const auto wrapped=nv::wrap(value);const auto saved=_mm_getcsr();
    _mm_setcsr(mode&~std::uint32_t{63});
    const auto actual=bits(selected_min(wrapped,cap));const auto actual_fp=_mm_getcsr();
    _mm_setcsr(mode&~std::uint32_t{63});
    const auto expected=bits(scalar_min(value,cap));const auto expected_fp=_mm_getcsr();
    _mm_setcsr(saved);
    check(actual==expected,"narrow min binding retains exact selected scalar tag/bits");
    check(actual_fp==expected_fp,"narrow min binding retains FP status/control under active tag only");
}
void active_tags_and_fp() {
    const std::array<I64,6> integers{-9,0,1,3,9007199254740993LL,std::numeric_limits<I64>::max()};
    const std::array<F64,8> floats{-0.0,0.0,-1.5,0.25,1.25,3.0,9007199254740992.0,std::numeric_limits<F64>::denorm_min()};
    const auto saved=_mm_getcsr();
    for(std::uint32_t rounding=0;rounding<4;++rounding)for(std::uint32_t flush=0;flush<4;++flush) {
        const std::uint32_t mode=(saved&~std::uint32_t{0xe040})|(rounding<<13)|((flush&1)?0x8000u:0u)|((flush&2)?0x40u:0u);
        for(const auto cap:integers) {
            for(const auto value:integers)compare(value,cap,mode);
            for(const auto value:floats)compare(value,cap,mode);
        }
    }
    _mm_setcsr(saved);
}
void before_block_tag_and_assignment_boundary() {
    I64 given=4;
    const auto old_cap=nv::Value::from_int(5);
    const auto old_left=nv::sub(old_cap,given);
    const auto old_selected=selected_min(old_left,I64{3});
    check(old_selected.is_int()&&old_selected.integer()==1,"old SpikedShield/Wall cap remains Int path");
    given=nv::as_int(nv::add(given,old_selected));
    check(given==5,"annotated spikesGiven stores Int sum");
    given=4;
    const auto pine_cap=nv::Value::from_float(5.25);
    const auto pine_left=nv::sub(pine_cap,given);
    const auto pine_selected=selected_min(pine_left,I64{3});
    check(!pine_selected.is_int()&&pine_selected.floating()==1.25,"Pine partial cap remains Float rather than eager Int truncation");
    given=nv::as_int(nv::add(given,pine_selected));
    check(given==5,"Float cap is converted only at annotated counter assignment");
    check(!pine_selected.is_int()&&pine_selected.floating()==1.25,"subsequent giveSpikes sees original selected Float after counter conversion");
    const auto zero=nv::sub(pine_cap,I64{6});
    check(!nv::gt(zero,I64{0}),"nonpositive remaining cap does not enter give branch");
}
}
int main() {
    try {
        active_tags_and_fp();before_block_tag_and_assignment_boundary();
        std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"exact narrow min CPP against frozen scalar primitive,16 MXCSR modes;no battle/Source-null proof\"}\n",checks);
        return 0;
    } catch(const std::exception& error) {
        std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,error.what());return 1;
    }
}
