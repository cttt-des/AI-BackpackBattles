// Actual cold Raw formatter and64B Event size guard;no combat leaf fixture.
#include "../runtime/debug_events.hpp"
#include "../runtime/compact_events.hpp"
#include <xmmintrin.h>
#include <bit>
#include <cstdio>
#include <limits>
#include <memory>
#include <stdexcept>
using namespace static_v1;
int main(){
    const unsigned saved=_mm_getcsr();unsigned checks=0;
    auto require=[&](bool value,const char* message){++checks;if(!value)throw std::runtime_error(message);};
    try{
        static_assert(sizeof(events::Event)==64);
        static_assert(events::stamina_int==16384&&events::stamina_float==2048);
        auto state=std::make_unique<battle::BattleState>();
        require(state->reset(0),"empty real state reset");
        auto runtime=std::make_unique<kernel::Runtime>(*state,false);
        for(unsigned mode=0;mode<16;++mode)for(unsigned sticky:{0u,0x20u}){
            const unsigned csr=(saved&~(0x6000u|0x8040u|0x3fu))|((mode&3u)<<13)|((mode&4u)?0x8000u:0)|((mode&8u)?0x40u:0)|sticky;
            for(I64 amount:{I64{0},I64{1},I64{-1},I64{9007199254740993LL},std::numeric_limits<I64>::min(),std::numeric_limits<I64>::max()}){
                events::Event e{};e.type=20;e.id=1;e.parent=no_event;e.target=-999;e.origin=events::Origin::none();e.params=events::stamina_int;e.integer=amount;e.real=0.0;
                _mm_setcsr(csr);const auto line=debug::line(*runtime,e);const auto after=_mm_getcsr();_mm_setcsr(saved);
                require(after==csr,"Int Raw formatter changed CSR");
                require(line.ends_with("|params=d:{stamina=i:"+std::to_string(amount)+"}"),"Int stamina Raw tag/value");
                require(e.real==0.0&&e.params==events::stamina_int,"formatter mutated payload");
            }
            for(std::uint64_t bits:{0ull,0x8000000000000000ull,0x3fd0000000000000ull,0x7ff0000000000001ull}){
                events::Event e{};e.type=20;e.id=1;e.parent=no_event;e.target=-999;e.origin=events::Origin::none();e.params=events::stamina_float;e.real=std::bit_cast<F64>(bits);
                _mm_setcsr(csr);const auto line=debug::line(*runtime,e);const auto after=_mm_getcsr();_mm_setcsr(saved);
                require(after==csr,"old Float Raw formatter changed CSR");
                require(line.ends_with("|params=d:{stamina=f:"+debug::bits(e.real)+"}"),"old Float stamina Raw bits");
            }
        }
        _mm_setcsr(saved);std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"actual Raw staminaInt/oldFloat formatter;Event64B;not whole360\"}\n",checks);return 0;
    }catch(const std::exception& e){_mm_setcsr(saved);std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,e.what());return 1;}
}
