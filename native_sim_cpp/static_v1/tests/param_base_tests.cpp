#include "../runtime/param_runtime.hpp"
#include <array>
#include <bit>
#include <cstdio>
#include <limits>
#include <stdexcept>
#include <vector>
#include <xmmintrin.h>
using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool v,const char* reason) {++checks;if(!v)throw std::runtime_error(reason);}
struct Item {int item_id;int storage=0,n_gems=0;int gems[8]{};};
struct Side {struct {std::vector<Item> items;} input;};
}
int main() {
    const auto saved=_mm_getcsr();
    try {
        auto absent=catalog::ItemKind::None;
        for(unsigned id=0;id<519;++id)if(catalog::param_modifier_slot(static_cast<catalog::ItemKind>(id),catalog::ParamKey::damblock)==catalog::kNoParamSlot) {absent=static_cast<catalog::ItemKind>(id);break;}
        check(absent!=catalog::ItemKind::None,"find actual registered missing full param key");
        std::array<Side,2> sides;
        sides[0].input.items={{320},{static_cast<int>(absent)}};
        parameters::Runtime p;p.reset(sides,2);
        p.change<catalog::ParamGroup::damblock,true>(2,0.25);
        p.change<catalog::ParamGroup::damblock,false>(2,0.5);
        const std::array<F64,6> bases{0.0,-0.0,7.25,-3.5,std::numeric_limits<F64>::denorm_min(),-std::numeric_limits<F64>::denorm_min()};
        for(unsigned rounding=0;rounding<4;++rounding)for(unsigned flush=0;flush<4;++flush) {
            const unsigned mode=(saved&~unsigned(0x6000|0x8040|0x3f))|(rounding<<13)|((flush&1)?0x8000:0)|((flush&2)?0x40:0);
            for(const auto raw:bases) {
                volatile F64 base=raw,add=0.25,mult=1.5;
                _mm_setcsr(mode);volatile F64 first=base+add;volatile F64 expected=first*mult;
                const auto expected_flags=_mm_getcsr();
                _mm_setcsr(mode);const F64 actual=p.modified_from_base<catalog::ParamKey::damblock>(2,base);
                const auto actual_flags=_mm_getcsr();
                check(std::bit_cast<std::uint64_t>(actual)==std::bit_cast<std::uint64_t>(F64(expected)),"supplied base plus live modifiers preserves ordered Float result");
                check(actual_flags==expected_flags,"supplied base path preserves MXCSR rounding/FTZ/DAZ and exception flags");
                volatile F64 zero=0.0,one=1.0;
                _mm_setcsr(mode);volatile F64 noadd=base+zero;volatile F64 default_expected=noadd*one;
                const auto default_flags=_mm_getcsr();
                _mm_setcsr(mode);const F64 missing=p.modified_from_base<catalog::ParamKey::damblock>(3,base);
                const auto missing_flags=_mm_getcsr();
                check(std::bit_cast<std::uint64_t>(missing)==std::bit_cast<std::uint64_t>(F64(default_expected)),"missing full key retains source null-key defaults");
                check(default_flags==missing_flags,"missing-key operations are retained,not returned base directly");
            }
        }
        _mm_setcsr(saved);
        check(p.modified_from_base<catalog::ParamKey::damblock>(2,11.0)==16.875,"getter uses caller base rather than catalog raw param");
        p.change<catalog::ParamGroup::damblock,true>(2,0.25);
        check(p.modified_from_base<catalog::ParamKey::damblock>(2,11.0)==17.25,"next read observes current modifier state");
        std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"real ParamRuntime supplied base and16MXCSR modes;not battle admission\"}\n",checks);return 0;
    } catch(const std::exception& e) {
        _mm_setcsr(saved);std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,e.what());return 1;
    }
}
