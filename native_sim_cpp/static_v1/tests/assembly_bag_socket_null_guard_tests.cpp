// This shape-guard component includes the ACTUAL production predicate .inc.
// Only GdVal/Binding/source fields are mocked. It is not an observer DLL,
// row-serialization,Source-lifecycle or whole-battle equivalence acceptance.
#include "../runtime/assembly_schema.hpp"
#include <cstdint>
#include <cstdio>
#include <initializer_list>
#include <stdexcept>
#include <xmmintrin.h>

namespace gd::assembly_oracle {
namespace schema=static_v1::assembly;
struct GdVal {
    enum class Kind:std::uint32_t {Null=0,Bool=1,Int=2,Float=3,Arr=7,Obj=9};
    Kind kind=Kind::Null;
    bool b=false;
};
struct Gd__gd_core__CoreItem {GdVal f_placed,f_inventory;};
struct Gd__gd_core_items__Bag:Gd__gd_core__CoreItem {GdVal f_cachedInsideItems;};
struct Binding {schema::Identity identity{};bool bag=false,gem=false;};
#include "../runtime/assembly_bag_socket_null_guard.inc"
}

namespace {
namespace probe=gd::assembly_oracle;
namespace schema=static_v1::assembly;
using Kind=probe::GdVal::Kind;
// An actual volatile function-pointer load prevents folding known fixtures
// into constants;the central component executes the real included predicate.
using Guard=decltype(&probe::bag_socket_null_inside_allowed);
Guard volatile production_guard=&probe::bag_socket_null_inside_allowed;
unsigned checks=0;
void check(bool ok,const char* reason){++checks;if(!ok)throw std::runtime_error(reason);}
struct Fixture {
    probe::Binding binding{{static_cast<std::int32_t>(schema::Domain::gem),0,0,0},true,false};
    probe::Gd__gd_core_items__Bag bag;
    std::uint32_t phase=3;
    Fixture() {bag.f_placed.kind=Kind::Bool;bag.f_placed.b=false;}
    bool allowed() const {
        return production_guard(binding,bag,bag,phase);
    }
};
void each_guard_is_required() {
    const Fixture valid;
    check(valid.allowed(),"actual Bag/socket actor Null at phase3 is the narrow permitted shape");
    check(!valid.binding.gem,"Bag socket actor does not need actual Gem class inheritance");
    for(std::int32_t slot:{-1,0,1,7}) {
        auto f=valid;f.binding.identity.slot=slot;
        check(f.allowed()==(slot>=0),"slot nonnegative is required independently of actor domain");
    }
    for(std::uint32_t phase:{0u,1u,2u,3u,4u,0xffffffffu}) {
        auto f=valid;f.phase=phase;
        check(f.allowed()==(phase==3u),"only actual postPrepare phase3 is allowed");
    }
    for(std::int32_t domain:{-1,0,1,2,3,4,5,6}) {
        auto f=valid;f.binding.identity.domain=domain;
        check(f.allowed()==(domain==static_cast<std::int32_t>(schema::Domain::gem)),
              "top/nonactor identities cannot receive a relaxed shape");
    }
    auto wrong=valid;wrong.binding.bag=false;
    check(!wrong.allowed(),"actual Bag metadata binding required");
    wrong=valid;wrong.bag.f_placed.b=true;
    check(!wrong.allowed(),"placed actor remains strict even with Bool tag");
    for(Kind tag:{Kind::Null,Kind::Bool,Kind::Int,Kind::Float,Kind::Arr,Kind::Obj}) {
        auto f=valid;f.bag.f_placed.kind=tag;
        check(f.allowed()==(tag==Kind::Bool),"placed must be exactly Boolfalse,no Null/Int0/Float0 coercion");
        f=valid;f.bag.f_inventory.kind=tag;
        check(f.allowed()==(tag==Kind::Null),"inventory must be exact Null,not an Obj-null or Array tag");
        f=valid;f.bag.f_cachedInsideItems.kind=tag;
        check(f.allowed()==(tag==Kind::Null),"inside must be exact Null;Arr-null stays on strict array validator");
    }
    // The predicate intentionally consumes actor identity,not class Gem flag.
    // Actual metadata registration validates side/top and Bag inheritance;
    // this component does not claim to reimplement that separate validator.
    wrong=valid;wrong.binding.gem=true;
    check(wrong.allowed(),"Gem class flag does not replace or invert actor identity checks");
}
void integer_only_guard_preserves_mxcsr(unsigned saved) {
    for(unsigned rounding=0;rounding<4;++rounding)
    for(unsigned ftz=0;ftz<2;++ftz)for(unsigned daz=0;daz<2;++daz) {
        const unsigned marker=((saved|0x1f80u)&~(0x6000u|0x8040u|0x3fu))|
            (rounding<<13)|(ftz<<15)|(daz<<6)|0x21u;
        Fixture valid;auto invalid=valid;invalid.bag.f_placed.kind=Kind::Float;
        _mm_setcsr(marker);
        const bool accepted=valid.allowed(),rejected=invalid.allowed();
        const unsigned after=_mm_getcsr();
        _mm_setcsr(saved);
        check(accepted&&!rejected,"tag guard still distinguishes source values in every mode");
        check(after==marker,"actual production guard preserves full MXCSR including sticky bits");
    }
}
}
int main() {
    const unsigned saved=_mm_getcsr();
    try {
        each_guard_is_required();integer_only_guard_preserves_mxcsr(saved);_mm_setcsr(saved);
        std::printf("{\"passed\":true,\"checks\":%u,\"mxcsr_modes\":16,\"scope\":\"actual production predicate only;mock fields,no DLL or row/lifecycle equivalence\"}\n",checks);
        return 0;
    }catch(const std::exception& error) {
        _mm_setcsr(saved);
        std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,error.what());return 1;
    }
}
