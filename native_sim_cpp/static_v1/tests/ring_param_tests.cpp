#include "../runtime/types.hpp"
#include "../catalog/catalog.hpp"
#include "../generator/ring_param_key.hpp"
#include <array>
#include <bit>
#include <cstdio>
#include <initializer_list>
#include <limits>
#include <stdexcept>
#include <type_traits>
#include <xmmintrin.h>
using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool ok,const char* why){++checks;if(!ok)throw std::runtime_error(why);}
using Key=ring_params::Key;
static_assert(!std::is_convertible_v<Key,I64> && !std::is_convertible_v<Key,bool>);
struct Host {
    enum class Domain{unsupported};
    unsigned errors=0,kind_reads=0;catalog::ItemKind kind=static_cast<catalog::ItemKind>(273);
    void stop(Domain,unsigned,EntityId=no_entity){++errors;}
    catalog::ItemKind rule_kind(EntityId){++kind_reads;return kind;}
    // Deliberately no String,modified-param,RNG,round or effect-state API.
#include "../generator/ring_param_atoms.inc"
};
struct Row {I64 stack;Key key;catalog::ParamKey parameter;};
constexpr std::array<Row,10> rows{{
    {101,Key::lucky,catalog::ParamKey::lucky},
    {102,Key::regeneration,catalog::ParamKey::regeneration},
    {103,Key::vampirism,catalog::ParamKey::vampirism},
    {104,Key::spikes,catalog::ParamKey::spikes},
    {105,Key::mana,catalog::ParamKey::mana},
    {106,Key::empower,catalog::ParamKey::empower},
    {107,Key::heat,catalog::ParamKey::heat},
    {108,Key::poison,catalog::ParamKey::poison},
    {109,Key::blind,catalog::ParamKey::blind},
    {110,Key::cold,catalog::ParamKey::cold}}};
constexpr std::array<Key,4> scales{{Key::scale1,Key::scale2,Key::scale3,Key::scale4}};
constexpr std::array<catalog::ParamKey,4> parameters{{catalog::ParamKey::scale1,catalog::ParamKey::scale2,catalog::ParamKey::scale3,catalog::ParamKey::scale4}};
void exact_mappings_raw_reads_and_no_fp(){
    Host h;
    const unsigned saved=_mm_getcsr(),input=(saved&~0x3fu)|1u;_mm_setcsr(input);
    for(const auto& row:rows)check(h.rule_ring_stack_key(row.stack)==row.key,"exact actual Source enum-to-lowercase identity");
    for(I64 plus_one=1;plus_one<=4;++plus_one)
        check(h.rule_ring_scale_key(plus_one)==scales[std::size_t(plus_one-1)],"scale consumes original already-evaluated +1 result");
    for(unsigned kind:{273u,459u}){
        h.kind=static_cast<catalog::ItemKind>(kind);
        for(const auto& row:rows){
            const auto actual=h.rule_ring_param_get(2,h.rule_ring_stack_key(row.stack));
            const auto expected=catalog::param(h.kind,row.parameter);
            check(std::bit_cast<std::uint64_t>(actual)==std::bit_cast<std::uint64_t>(expected),"actual Magic/Superior Ring raw parameter bits");
        }
        for(std::size_t n=0;n<4;++n){
            const auto actual=h.rule_ring_param_get(2,h.rule_ring_scale_key(I64(n+1)));
            const auto expected=catalog::param(h.kind,parameters[n]);
            check(std::bit_cast<std::uint64_t>(actual)==std::bit_cast<std::uint64_t>(expected),"actual Ring raw scale parameter bits");
        }
    }
    const unsigned after=_mm_getcsr();_mm_setcsr(saved);
    check(after==input,"mapping/raw reads introduce no Float arithmetic or MXCSR change");
    check(h.errors==0&&h.kind_reads==28,"all14 raw reads per actual Ring kind,without modified lookup");
}
void reject_unknown_without_truncating(){
    Host h;
    for(I64 value:{I64{100},I64{111},I64{-1},I64{0},std::numeric_limits<I64>::max(),I64{4294967397LL}})
        (void)h.rule_ring_stack_key(value);
    check(h.errors==6,"Block100/unknown/full-width values reject instead of mapping param0 or truncating to101");
    for(I64 value:{I64{0},I64{5},I64{-1},std::numeric_limits<I64>::max()})
        (void)h.rule_ring_scale_key(value);
    check(h.errors==10,"unknown scale suffix rejects");
    (void)h.rule_ring_param_get(2,static_cast<Key>(255));
    check(h.errors==11&&h.kind_reads==0,"foreign opaque byte rejects before raw metadata lookup");
    check(h.rule_ring_stack_key(110)==Key::cold,"Cold110 remains an actual valid Source key");
}
}
int main(){try{exact_mappings_raw_reads_and_no_fp();reject_unknown_without_truncating();
    std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"actual14-key mapping/raw catalog atoms only;getScaledParam arithmetic remains generated Source,not Ring battle acceptance\"}\n",checks);return 0;}
catch(const std::exception& e){std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,e.what());return 1;}}
