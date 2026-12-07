// Component probes of verbatim production functions, not whole Ring/Scene proof.
// Probe identity: artifacts/ring_production_probe_sources.json. In particular:
// scaled probe 849131fb88b5f5d3de983d811db3ca86a86adc5117c523d08e6af6e888ff0f7f
// backend probe 52311e1aa339eb8423277bbd1e7871657c65df70bce311feaac3de74ee37720d
// Compile with the project's strict FP flags, including -ffp-contract=off.
#include "../runtime/types.hpp"
#include "../runtime/input_view.hpp"
#include "../runtime/item_rules.hpp"
#include "../runtime/numeric.hpp"
#include "../catalog/catalog.hpp"
#include "../generator/ring_param_key.hpp"
#include <array>
#include <bit>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <initializer_list>
#include <limits>
#include <stdexcept>
#include <xmmintrin.h>

#if defined(_MSC_VER)
#define RING_PROBE_NOINLINE __declspec(noinline)
#else
#define RING_PROBE_NOINLINE __attribute__((noinline))
#endif

// The only replacement admission data: no generated leaf implementation here.
namespace static_v1::generated {
inline std::array<bool,catalog::kItemCount> body_closed{};
}
namespace static_v1::ring_backend_component {
using Kind=item_rules::Kind;
#include "../generator/ring_backend_probe.inc"
}
namespace static_v1::ring_scaled_component {
#include "../generator/ring_scaled_param_probe.inc"
}

using namespace static_v1;
namespace {
unsigned checks=0,backend_cases=0,fp_cases=0;
void check(bool condition,const char* why) {
    ++checks;if(!condition)throw std::runtime_error(why);
}
void set_admission(bool rings=true) {
    generated::body_closed.fill(false);
    generated::body_closed[51]=true;
    generated::body_closed[273]=rings;
    generated::body_closed[459]=rings;
}
abi::PackedItem item(unsigned kind) {
    abi::PackedItem result{};result.item_id=static_cast<std::int32_t>(kind);
    result.n_sockets=-1;result.crafted=-1;return result;
}
void expect_backend(const abi::PackedItem& packed,bool accepted,bool generated) {
    // Deliberately already-bounded SceneView; this is NOT validate_c_api.
    input::SceneView scene{};scene.sides[0].items={&packed,1};
    bool actual_generated=!generated;
    const bool actual=ring_backend_component::select_rule_backend(scene,actual_generated);
    ++backend_cases;
    check(actual==accepted,"production backend selection admission");
    check(actual_generated==generated,"production generated-versus-legacy result");
}
void backend_domain() {
    set_admission();
    check(!item_rules::known(static_cast<item_rules::Kind>(273))&&
          !item_rules::known(static_cast<item_rules::Kind>(459)),"Ring has no legacy escape");
    for(unsigned kind:{273u,459u}) {
        for(int trigger=0;trigger<4;++trigger)for(int stack=101;stack<=110;++stack) {
            for(bool placement:{false,true}) {
                auto packed=item(kind);
                packed.n_effects=placement?0:1;packed.n_placement_effects=placement?1:0;
                packed.effects[0]={static_cast<std::int16_t>(trigger),static_cast<std::int16_t>(stack)};
                packed.effects[1]={-1,100}; // inactive tail must not be consumed
                expect_backend(packed,true,true);
            }
        }
        for(const auto counts:std::array<std::array<unsigned,2>,5>{{{1,1},{3,5},{8,0},{0,8},{0,0}}}) {
            auto packed=item(kind);packed.n_effects=static_cast<std::uint8_t>(counts[0]);
            packed.n_placement_effects=static_cast<std::uint16_t>(counts[1]);
            for(unsigned n=0;n<8;++n)packed.effects[n]={-1,100};
            for(unsigned n=0;n<counts[0]+counts[1];++n)
                packed.effects[n]={static_cast<std::int16_t>(n%4),static_cast<std::int16_t>(101+n%10)};
            expect_backend(packed,true,true);
        }
        // Both fields at every saved/suffix position. Valid prefix must not
        // conceal a bad placement row, and the offset is not reset to zero.
        for(unsigned position=0;position<5;++position)for(unsigned bad=0;bad<4;++bad) {
            auto packed=item(kind);packed.n_effects=3;packed.n_placement_effects=2;
            for(unsigned n=0;n<5;++n)packed.effects[n]={static_cast<std::int16_t>(n%4),101};
            if(bad<2)packed.effects[position].trigger_type=bad==0?-1:4;
            else packed.effects[position].stack_type=bad==2?100:111;
            expect_backend(packed,false,false);
        }
        set_admission(false);
        expect_backend(item(kind),false,false);
        set_admission();
    }
    auto storage=item(273);storage.storage=1;
    storage.item_id=std::numeric_limits<std::int32_t>::max();
    storage.n_effects=std::numeric_limits<std::uint8_t>::max();
    storage.n_placement_effects=std::numeric_limits<std::uint16_t>::max();storage.n_gems=255;
    expect_backend(storage,true,true); // early skip, no catalog/effect/gem read
    auto nonring=item(51);nonring.n_effects=3;nonring.n_placement_effects=5;
    for(auto& effect:nonring.effects)effect={-1,100};
    expect_backend(nonring,true,true);
    // This demonstrates no payload-domain consumption in selection. The
    // actual absent-setter/null dispatch is outside this component, not mocked.
    generated::body_closed[51]=false;
    expect_backend(nonring,true,false); // existing anchor also ignores payload
    set_admission();
}

using Key=ring_params::Key;
struct KeyRow {Key key;catalog::ParamKey parameter;};
constexpr std::array<KeyRow,14> keys{{
    {Key::lucky,catalog::ParamKey::lucky},
    {Key::regeneration,catalog::ParamKey::regeneration},
    {Key::vampirism,catalog::ParamKey::vampirism},
    {Key::spikes,catalog::ParamKey::spikes},
    {Key::mana,catalog::ParamKey::mana},
    {Key::empower,catalog::ParamKey::empower},
    {Key::heat,catalog::ParamKey::heat},
    {Key::poison,catalog::ParamKey::poison},
    {Key::blind,catalog::ParamKey::blind},
    {Key::cold,catalog::ParamKey::cold},
    {Key::scale1,catalog::ParamKey::scale1},
    {Key::scale2,catalog::ParamKey::scale2},
    {Key::scale3,catalog::ParamKey::scale3},
    {Key::scale4,catalog::ParamKey::scale4}
}};
struct RawParamHost {
    enum class Domain {unsupported};
    catalog::ItemKind kind=static_cast<catalog::ItemKind>(273);
    unsigned errors=0,kind_reads=0;
    void stop(Domain,unsigned,EntityId=no_entity) {++errors;}
    catalog::ItemKind rule_kind(EntityId self) {
        check(self==2,"actual generated helper preserves the supplied self identity");
        ++kind_reads;return kind;
    }
#include "../generator/ring_param_atoms.inc"
};
struct ParamHost:RawParamHost {
    unsigned getter_calls=0;
    RING_PROBE_NOINLINE F64 rule_ring_param_get(EntityId self,Key key) {
        ++getter_calls;return RawParamHost::rule_ring_param_get(self,key);
    }
};
RING_PROBE_NOINLINE F64 actual_scaled(ParamHost& host,Key key,F64 scale) {
    return ring_scaled_component::rule_MagicRing_e21ede1595__getScaledParam(host,2,key,scale);
}
// An independent scalar reference only: original separate F64 multiplication
// and round. Source identity comes from the INCLUDED actual generated helper,
// not from claiming this comparison formula is a second Source implementation.
RING_PROBE_NOINLINE F64 scalar_reference(catalog::ItemKind kind,catalog::ParamKey key,F64 scale) {
    volatile F64 left=catalog::param(kind,key);
    volatile F64 right=scale;
    volatile F64 product=left*right;
    return std::round(product);
}
void compare_scaled(ParamHost& host,const KeyRow& row,F64 scale,unsigned controls) {
    const auto calls=host.getter_calls,reads=host.kind_reads;
    volatile F64 dynamic_scale=scale;
    _mm_setcsr(controls&~0x3fu);
    const F64 actual=actual_scaled(host,row.key,dynamic_scale);
    const unsigned actual_csr=_mm_getcsr();
    _mm_setcsr(controls&~0x3fu);
    const F64 expected=scalar_reference(host.kind,row.parameter,dynamic_scale);
    const unsigned expected_csr=_mm_getcsr();
    // Capture flags before integer/check/report machinery can affect them.
    ++fp_cases;
    check(std::bit_cast<std::uint64_t>(actual)==std::bit_cast<std::uint64_t>(expected),
          "actual generated getScaledParam result bits equal separated F64 scalar reference");
    check(actual_csr==expected_csr,"actual generated helper full MXCSR equals scalar reference");
    check((actual_csr&~0x3fu)==(controls&~0x3fu),"actual helper preserves requested MXCSR controls");
    check((expected_csr&~0x3fu)==(controls&~0x3fu),"scalar reference preserves requested MXCSR controls");
    check(host.getter_calls==calls+1&&host.kind_reads==reads+1&&host.errors==0,
          "actual generated entry performs exactly one real raw getter and no fallback");
}
void generated_scaled_parameter(unsigned saved) {
    ParamHost host;
    const std::array<F64,10> extra_scales{{
        0.0,-0.0,std::numeric_limits<F64>::denorm_min(),-std::numeric_limits<F64>::denorm_min(),
        std::numeric_limits<F64>::min(),-std::numeric_limits<F64>::min(),
        0.5,-0.5,std::numeric_limits<F64>::max(),-std::numeric_limits<F64>::max()
    }};
    // Four rounding controls times FTZ/DAZ, all exceptions masked. Sticky
    // flags are cleared separately for each candidate/reference invocation.
    for(unsigned rounding=0;rounding<4;++rounding)
    for(unsigned ftz=0;ftz<2;++ftz)for(unsigned daz=0;daz<2;++daz) {
        const unsigned controls=((saved|0x1f80u)&~(0x6000u|0x8040u|0x3fu))|
            (rounding<<13)|(ftz<<15)|(daz<<6);
        for(unsigned kind:{273u,459u}) {
            host.kind=static_cast<catalog::ItemKind>(kind);
            for(const auto& row:keys) {
                for(std::size_t s=10;s<14;++s) {
                    // Read real metadata scale outside the measured call, then
                    // pass via volatile/noinline barriers to prevent folding.
                    const F64 scale=catalog::param(host.kind,keys[s].parameter);
                    compare_scaled(host,row,scale,controls);
                }
                for(F64 scale:extra_scales)compare_scaled(host,row,scale,controls);
            }
        }
    }
    _mm_setcsr(saved);
    check(fp_cases==14u*14u*2u*16u,"all raw keys,actual4 scales,extra10 scales,both kinds,16 modes");
}
}

int main() {
    const unsigned saved=_mm_getcsr();
    try {
        backend_domain();generated_scaled_parameter(saved);_mm_setcsr(saved);
        std::printf("{\"passed\":true,\"checks\":%u,\"backend_cases\":%u,\"fp_cases\":%u,"
                    "\"mxcsr_modes\":16,\"scope\":\"verbatim production backend and generated scaled-param probes;not whole Scene validation,setter dispatch or Ring battle acceptance\"}\n",
                    checks,backend_cases,fp_cases);
        return 0;
    } catch(const std::exception& error) {
        _mm_setcsr(saved);
        std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,error.what());
        return 1;
    }
}
#undef RING_PROBE_NOINLINE
