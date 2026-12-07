// Actual shared damage bound specializations + actual Dark omitted-Source atom.
// Frozen stage0 damage bound is the scalar reference;no Kernel/leaf,nullable
// getter,setup lifecycle or whole-battle acceptance is claimed by this fixture.
#include "../runtime/damage_runtime.hpp"
#include "../../stage0/damage_runtime.hpp"
#include <array>
#include <bit>
#include <cstdio>
#include <stdexcept>
#include <type_traits>
#include <xmmintrin.h>

using namespace static_v1;
namespace dr=static_v1::damage;
namespace frozen=stage0::damage;
#if defined(_MSC_VER)
#define DARK_TEST_NOINLINE __declspec(noinline)
#else
#define DARK_TEST_NOINLINE __attribute__((noinline))
#endif
namespace {
unsigned checks=0;
void check(bool condition,const char* label) {++checks;if(!condition)throw std::runtime_error(label);}

struct Meta {
    double min_damage=5,max_damage=7;
    bool is_weapon=false;
    std::uint64_t tags=0;
};
struct State {
    battle::ItemState one{};
    std::array<battle::CharacterState,2> characters{};
    Meta metadata{};
    battle::ItemState& item(EntityId id) {check(id==2,"one actual typed Item identity");return one;}
    const battle::ItemState& item(EntityId id)const {check(id==2,"one actual typed Item identity");return one;}
    const Meta& meta(EntityId id)const {check(id==2,"one installed descriptor shape");return metadata;}
};
struct Host {
    State s;
    unsigned errors=0,last_error=0;
    Host() {
        s.one.id=2;s.one.side=0;s.one.placed=true;s.one.owner_type=1;
        s.one.bonus_damage_factor=1;
        auto& source=s.one.damage_source;
        source.origin=2;source.initialized=true;source.types[0]=2;source.type_count=1;
        source.flags=41;source.accuracy=100;
        // Deliberately different cached Source bounds:the actual getter reads
        // descriptor/live bonuses and uses Source only for ordered type factors.
        source.min_damage=997;source.max_damage=998;
    }
    State& state() {return s;}
    void damage_fail(dr::Error error,EntityId) {++errors;last_error=unsigned(error);}
    void damage_fail(frozen::Error error,EntityId) {++errors;last_error=unsigned(error);}
#include "../generator/dark_lantern_damage_atoms.inc"
};

frozen::Source old_source(const dr::Source& source) {
    frozen::Source out{};out.origin=source.origin;out.type_count=source.type_count;
    for(std::size_t n=0;n<4;++n)out.types[n]=source.types[n];
    out.flags=source.flags;out.min_damage=source.min_damage;out.max_damage=source.max_damage;
    out.accuracy=source.accuracy;out.crit_chance=source.crit_chance;out.initialized=source.initialized;
    return out;
}
enum class Path {old_wrapper,character_true,character_false,dark_bridge};
DARK_TEST_NOINLINE I64 actual(Host& host,Path path,bool high) {
    const auto& source=host.s.one.damage_source;
    switch(path) {
        case Path::old_wrapper:return dr::item_damage_bound(host,2,source,high);
        case Path::character_true:return dr::item_damage_bound_with_character<true>(host,2,source,high);
        case Path::character_false:return dr::item_damage_bound_with_character<false>(host,2,source,high);
        case Path::dark_bridge:return host.rule_dark_lantern_min_damage(2);
    }
    throw std::runtime_error("invalid test path");
}
DARK_TEST_NOINLINE I64 legacy(Host& host,bool high,bool with_character) {
    if(!with_character) {
        // Character-free Source path compared with the AUTHENTIC frozen bound
        // after neutralizing only its Character inputs. ceil's finite integral
        // result times exact1 has no extra rounding/flags;all zero factor adds
        // are exact. Disable is_weapon to omit even the neutral empower add.
        // Invalid/Null Sources are not admitted through this equivalence.
        host.s.metadata.is_weapon=false;
        for(auto& value:host.s.characters[host.s.one.side].typed_damage_factors)value=0;
    }
    const auto source=old_source(host.s.one.damage_source);
    return frozen::item_damage_bound(host,2,source,high);
}
struct Result {I64 value;unsigned mxcsr,errors,last_error;};
Result run_actual(Host host,Path path,bool high,unsigned controls) {
    _mm_setcsr(controls&~0x3fu);
    const I64 value=actual(host,path,high);const unsigned csr=_mm_getcsr();
    return {value,csr,host.errors,host.last_error};
}
Result run_legacy(Host host,bool high,bool with_character,unsigned controls) {
    _mm_setcsr(controls&~0x3fu);
    const I64 value=legacy(host,high,with_character);const unsigned csr=_mm_getcsr();
    return {value,csr,host.errors,host.last_error};
}
void same(Result candidate,Result expected,const char* label) {
    check(candidate.value==expected.value,label);
    check(candidate.mxcsr==expected.mxcsr,"full MXCSR equals frozen scalar path");
    check(candidate.errors==expected.errors&&candidate.last_error==expected.last_error,"same failure domain as frozen scalar path");
}
void compare(const Host& host,bool high,unsigned controls) {
    const auto reference=run_legacy(host,high,true,controls);
    same(run_actual(host,Path::old_wrapper,high,controls),reference,"old wrapper still uses Character=true");
    same(run_actual(host,Path::character_true,high,controls),reference,"explicit Character=true equals frozen body");
    const auto no_character=run_legacy(host,high,false,controls);
    same(run_actual(host,Path::character_false,high,controls),no_character,"Character=false skips only Character work");
    if(!high) {
        const auto bridge_reference=host.s.one.placed?reference:no_character;
        same(run_actual(host,Path::dark_bridge,false,controls),bridge_reference,"Dark bridge selects actual placed state");
    }
}

void live_fields_and_socket_boundary(unsigned controls) {
    Host host;auto& item=host.s.one;auto& c=host.s.characters[0];
    c.buff[6].amount=100;c.empower_damage=20;c.typed_damage_factors[2]=0.5;
    item.bonus_min_damage=0.25;item.bonus_max_damage=0.75;item.bonus_damage_factor=1.5;
    compare(host,false,controls);compare(host,true,controls);
    check(run_actual(host,Path::old_wrapper,false,controls).value==14,"nonweapon skips empower but retains typed factor");
    check(run_actual(host,Path::character_false,false,controls).value==9,"unplaced skips both empower/type factor");
    // No all-placed assumption:an actual nongem script in a socket has owner7,
    // nonnull setup Character and placed=false. Getter admission is still only
    // the separately Source-authenticated Dark callback,not arbitrary owner7.
    item.owner_type=7;item.placed=false;compare(host,false,controls);
    check(run_actual(host,Path::dark_bridge,false,controls).value==9,"unplaced nongem socket uses Character=false");
    item.bonus_min_damage=2.25;item.bonus_damage_factor=0.5;compare(host,false,controls);
    check(run_actual(host,Path::dark_bridge,false,controls).value==4,"live bonus and factor are read after mutation");
    item.damage_source.min_damage=1000000;item.damage_source.max_damage=1000001;
    compare(host,false,controls);check(run_actual(host,Path::dark_bridge,false,controls).value==4,"getter does not return cached Source damage");
    item.side=1;host.s.characters[1].typed_damage_factors[2]=0.25;item.placed=true;
    compare(host,false,controls); // Real side index,not an assumed Character0.
}
void override_and_integer_conversion(unsigned controls) {
    Host host;auto& item=host.s.one;item.stat_display_override_mask=1;
    item.stat_display_overrides[0]=0.0;compare(host,false,controls);
    check(run_actual(host,Path::dark_bridge,false,controls).value==5,"override Float0 falls through");
    item.stat_display_overrides[0]=-0.0;compare(host,false,controls);
    item.stat_display_overrides[0]=-3.75;compare(host,false,controls);
    check(run_actual(host,Path::dark_bridge,false,controls).value==-3,"truthy override bypasses clamp and truncates toward0");
    item.stat_display_overrides[0]=1.9999999999999998;compare(host,false,controls);
    check(run_actual(host,Path::dark_bridge,false,controls).value==1,"override bypasses round");
    for(double value:{9007199254740991.0,9223372036854774784.0,-9223372036854774784.0}) {
        item.stat_display_overrides[0]=value;compare(host,false,controls);
    }
    item.stat_display_override_mask=0;item.stat_display_overrides[0]=999;
    compare(host,false,controls);check(run_actual(host,Path::dark_bridge,false,controls).value==5,"mask absent ignores stored override");
    item.stat_display_override_mask=3;item.stat_display_overrides[1]=8.9;compare(host,true,controls);
    // True override returns before any Source type traversal/validation.
    item.damage_source.types[0]=777;item.stat_display_overrides[0]=12.5;
    same(run_actual(host,Path::old_wrapper,false,controls),run_legacy(host,false,true,controls),"early override bypasses type domain");
    check(run_actual(host,Path::dark_bridge,false,controls).value==12,"override keeps early-return precedence");
}
void ordered_types_and_empower(unsigned controls) {
    Host host;auto& source=host.s.one.damage_source;auto& c=host.s.characters[0];
    source.type_count=4;source.types[0]=0;source.types[1]=0;source.types[2]=1;source.types[3]=2;
    c.typed_damage_factors[0]=0.25;c.typed_damage_factors[1]=0.5;c.typed_damage_factors[2]=0.25;
    host.s.metadata.min_damage=4;compare(host,false,controls);
    check(run_actual(host,Path::old_wrapper,false,controls).value==9,"duplicate types contribute repeatedly in original order");
    host.s.metadata.is_weapon=true;c.buff[6].amount=7;c.empower_damage=0.25;
    host.s.one.bonus_damage_factor=1.1;compare(host,false,controls);
    host.s.metadata.min_damage=0;host.s.metadata.tags=1;host.s.one.bonus_min_damage=2;
    compare(host,false,controls); // Weapon with Lifesteal tag despite baseMin0.
    host.s.metadata.tags=0;compare(host,false,controls); // No empower branch.
    // Nonassociative sequence catches sorting/dedup/reassociation of types.
    Host order;order.s.metadata.min_damage=8;auto& oc=order.s.characters[0];auto& os=order.s.one.damage_source;
    oc.typed_damage_factors[0]=1e16;oc.typed_damage_factors[1]=-1e16;oc.typed_damage_factors[2]=0.25;
    os.type_count=3;os.types[0]=0;os.types[1]=1;os.types[2]=2;compare(order,false,controls);
    const auto first=run_actual(order,Path::old_wrapper,false,controls).value;
    os.types[1]=2;os.types[2]=1;compare(order,false,controls);
    if((controls&0x6000u)==0)check(first!=run_actual(order,Path::old_wrapper,false,controls).value,"type evaluation order is numerically observable");
}
void float_edges_and_fixed_source_domain(unsigned controls) {
    Host host;auto& item=host.s.one;
    for(double bonus:{-5.5,-5.0,-4.999999999999999,0.5,0.5000000000000001}) {
        item.bonus_min_damage=bonus;item.bonus_damage_factor=0.5;compare(host,false,controls);
    }
    item.bonus_min_damage=0;item.bonus_damage_factor=std::bit_cast<double>(std::uint64_t{1});
    compare(host,false,controls); // FTZ/DAZ/subnormal multiplication + round0.
    item.bonus_damage_factor=1;item.stat_display_override_mask=1;
    item.stat_display_overrides[0]=std::bit_cast<double>(std::uint64_t{1});compare(host,false,controls);
    // Sentinel dependency probe only:the actual ready-owned Dark Source has
    // valid Effect types. This is NOT an admission of arbitrary malformed or
    // Null Source values through the Source-bound getter.
    Host invalid;invalid.s.one.damage_source.types[0]=777;invalid.s.one.placed=false;
    const auto yes=run_actual(invalid,Path::character_true,false,controls);
    const auto no=run_actual(invalid,Path::character_false,false,controls);
    check(yes.errors==1&&yes.last_error==unsigned(dr::Error::MissingDamageType),"true path retains existing type validation");
    check(no.errors==0&&no.value==5,"false path never inspects type factor keys");
}
using FixedSourceGetter=decltype(&dr::item_damage_bound_with_character<false,Host>);
static_assert(std::is_invocable_v<FixedSourceGetter,Host&,EntityId,const dr::Source&,bool>);
static_assert(!std::is_invocable_v<FixedSourceGetter,Host&,EntityId,std::nullptr_t,bool>);
static_assert(!std::is_invocable_v<FixedSourceGetter,Host&,EntityId,const dr::Source*,bool>);
}
int main() {
    const unsigned saved=_mm_getcsr();
    try {
        for(unsigned rounding=0;rounding<4;++rounding)for(unsigned ftz=0;ftz<2;++ftz)for(unsigned daz=0;daz<2;++daz) {
            const unsigned controls=(saved&~0xe07fu)|(rounding<<13u)|(ftz<<15u)|(daz<<6u);
            live_fields_and_socket_boundary(controls);override_and_integer_conversion(controls);
            ordered_types_and_empower(controls);float_edges_and_fixed_source_domain(controls);
        }
        _mm_setcsr(saved);
        std::printf("{\"passed\":true,\"checks\":%u,\"mxcsr_modes\":16,\"scope\":\"actual template/bridge scalar arithmetic versus frozen stage0 bound;no leaf/setup/DLL or nullable-getter acceptance\"}\n",checks);
        return 0;
    } catch(const std::exception& error) {
        _mm_setcsr(saved);std::fprintf(stderr,"dark_lantern_damage: %s\n",error.what());return 1;
    }
}
#undef DARK_TEST_NOINLINE
