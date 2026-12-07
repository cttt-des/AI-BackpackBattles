// Real default damage pool only;no copied pool/take_damage algorithm.
// Managed component pending. Storage cost is not a measured speed benefit.
#include "../runtime/damage_runtime.hpp"
#include "../runtime/numeric.hpp"
#include <bit>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <new>
#include <stdexcept>
#include <type_traits>
#include <utility>
#include <xmmintrin.h>

// Isolated executable-only allocator fault seam,not a production test hook.
// Single-threaded tests arm it only around one actual Pool::allocate call.
namespace allocation_probe {
long fail_after=-1;
bool capture=false;
std::size_t scalar_calls=0,array_calls=0;
void* acquire(std::size_t n,bool array) {
    if(fail_after==0)throw std::bad_alloc();
    if(fail_after>0)--fail_after;
    if(capture){if(array)++array_calls;else ++scalar_calls;}
    if(void* p=std::malloc(n?n:1))return p;
    throw std::bad_alloc();
}
struct Fault {explicit Fault(long n){fail_after=n;}~Fault(){fail_after=-1;}};
}
void* operator new(std::size_t n){return allocation_probe::acquire(n,false);}
void* operator new[](std::size_t n){return allocation_probe::acquire(n,true);}
void operator delete(void* p) noexcept{std::free(p);}
void operator delete[](void* p) noexcept{std::free(p);}
void operator delete(void* p,std::size_t) noexcept{std::free(p);}
void operator delete[](void* p,std::size_t) noexcept{std::free(p);}

using namespace static_v1;
using DamageId=damage::DamageId;
namespace {
unsigned checks=0;
void check(bool value,const char* message){++checks;if(!value)throw std::runtime_error(message);}
struct CsrRestore {unsigned old=_mm_getcsr();~CsrRestore(){_mm_setcsr(old);}};
static_assert(!std::is_copy_constructible_v<damage::Pool<>>);
static_assert(!std::is_copy_assignable_v<damage::Pool<>>);
static_assert(std::is_nothrow_move_constructible_v<damage::Pool<>>);
static_assert(std::is_nothrow_move_assignable_v<damage::Pool<>>);
static_assert(std::is_same_v<decltype(std::declval<damage::RuntimeState<>>().results),damage::Pool<0>>);
static_assert(std::is_same_v<decltype(std::declval<const damage::Pool<>&>().get(0)),const damage::Result&>);
static_assert(std::is_same_v<decltype(std::declval<damage::Pool<2>>().rows),std::array<damage::Result,2>>);

damage::Source sample() {
    damage::Source s{};s.origin=2;s.types[0]=0;s.types[1]=104;s.type_count=2;
    s.flags=damage::All;s.min_damage=3;s.max_damage=7;s.accuracy=100;s.crit_chance=12;s.initialized=true;
    return s;
}
bool same_source(const damage::Source& a,const damage::Source& b) {
    if(a.origin!=b.origin||a.type_count!=b.type_count||a.flags!=b.flags||a.initialized!=b.initialized)return false;
    for(unsigned n=0;n<4;++n)if(a.types[n]!=b.types[n])return false;
    return std::bit_cast<std::uint64_t>(a.min_damage)==std::bit_cast<std::uint64_t>(b.min_damage)&&
        std::bit_cast<std::uint64_t>(a.max_damage)==std::bit_cast<std::uint64_t>(b.max_damage)&&
        std::bit_cast<std::uint64_t>(a.accuracy)==std::bit_cast<std::uint64_t>(b.accuracy)&&
        std::bit_cast<std::uint64_t>(a.crit_chance)==std::bit_cast<std::uint64_t>(b.crit_chance);
}
void fresh(const damage::Result& r,const damage::Source& source,unsigned side) {
    check(same_source(r.source,source),"independent full Source value copy");
    check(r.damage==0&&r.health_damage==0&&r.damage_reduction==0&&r.event==damage::no_event&&
        !r.hit&&!r.critical&&r.defender_side==side,"all Result fields reinitialized before publication");
}
void default_growth_and_nested_style() {
    damage::Pool<> pool;auto source=sample();
    check(pool.count==0&&pool.rows.allocated_rows()==0,"default pool is lazy without fixed8192 backing");
    const auto outer=pool.allocate(source,1);auto& r=pool.get(outer);auto& copied=r.source;auto& scalar=r.damage;
    auto* outer_address=&r;auto* source_address=&copied;
    scalar=71;r.health_damage=19;r.damage_reduction=5;r.hit=true;r.critical=true;r.event=31;
    allocation_probe::scalar_calls=allocation_probe::array_calls=0;allocation_probe::capture=true;
    for(std::uint32_t n=1;n<10001;++n) {
        const auto id=pool.allocate(source,static_cast<std::uint8_t>(n&1));
        check(id==static_cast<DamageId>(n),"monotonic handles through and beyond8192");
        if((n&255)==0)check(&pool.get(outer)==outer_address&&&pool.get(outer).source==source_address,"outer references survive page/table growth");
    }
    allocation_probe::capture=false;
    check(allocation_probe::array_calls>=39,"many real256-row pages allocated");
    check(allocation_probe::scalar_calls>1,"actual toolchain exercised multiple pointer-table allocations");
    check(pool.count==10001&&pool.rows.allocated_rows()==10240,"allocated only rounded active high-water pages");
    check(scalar==71&&r.health_damage==19&&r.damage_reduction==5&&r.event==31&&r.hit&&r.critical,"outer complete mutable result survives nested allocations");
    check(same_source(copied,source),"nested copies do not replace outer source");
    // Synchronous-callback-shaped storage test,not a mock of take_damage.
    auto listener=[&](){const auto inner=pool.allocate(copied,0);pool.get(inner).source.flags=0;pool.get(inner).damage=900;return inner;};
    const auto inner=listener();scalar+=9;copied.flags&=~damage::Blockable;
    check(scalar==80&&pool.get(inner).damage==900&&pool.get(inner).source.flags==0,"outer continuation and nested row remain independently live");
    check(source.flags==damage::All&&copied.flags!=source.flags,"persistent incoming Source remains independent");
    const auto& constant=pool;check(&constant.get(outer)==outer_address,"const getter returns same stable row");
}
void reset_reuse_and_runtime_reset() {
    damage::RuntimeState<> state;state.reset();auto source=sample();
    for(unsigned n=0;n<770;++n)state.results.allocate(source,1);
    auto* first=&state.results.get(0);auto* far=&state.results.get(769);
    first->damage=44;first->source.flags=0;first->event=17;first->hit=true;first->critical=true;
    far->damage=88;const auto high=state.results.rows.allocated_rows();
    state.animation[0]=damage::Animation::Hit;state.unhealing_source.flags=0;state.reset();
    check(state.results.count==0&&!state.results.valid(0)&&!state.results.valid(769)&&!state.results.valid(-1),"reset invalidates logical handles immediately");
    check(state.results.rows.allocated_rows()==high,"reset keeps allocated high-water pages");
    // Raw saved addresses are inspected only as storage,not valid post-reset IDs.
    check(first->damage==44&&far->damage==88,"reset did not zero inactive retained storage");
    check(state.animation[0]==damage::Animation::Empty&&state.animation[1]==damage::Animation::Empty&&
       state.unhealing_source.origin==damage::no_entity&&state.unhealing_source.types[0]==98&&
       state.unhealing_source.flags==(damage::Blockable|damage::TriggerItems),"RuntimeState reset preserves unhealing/animation initialization");
    {allocation_probe::Fault fail_any_allocation(0);
        for(unsigned n=0;n<770;++n){const auto id=state.results.allocate(source,static_cast<std::uint8_t>(n&1));check(id==static_cast<DamageId>(n),"reuse requires no allocation");}}
    check(&state.results.get(0)==first&&&state.results.get(769)==far,"reset reuses exact original addresses");
    fresh(state.results.get(0),source,0);fresh(state.results.get(769),source,1);
    check(state.results.rows.allocated_rows()==high,"reuse did not expand retained capacity");
}
void bounded_and_move() {
    auto source=sample();damage::Pool<2> fixed;
    check(fixed.allocate(source,1)==0&&fixed.allocate(source,0)==1&&fixed.allocate(source,0)==damage::no_damage,"explicit2 stays bounded with unchanged failure");
    fixed.get(0).damage=29;check(fixed.count==2&&fixed.get(0).damage==29,"bounded exhaustion cannot recycle outer result");
    fixed.reset();check(!fixed.valid(0)&&fixed.allocate(source,0)==0,"bounded reset unchanged");
    damage::Pool<> a;for(unsigned n=0;n<513;++n)a.allocate(source,1);
    auto* address=&a.get(256);address->damage=73;const auto high=a.rows.allocated_rows();
    damage::Pool<> b(std::move(a));
    check(a.count==0&&a.rows.allocated_rows()==0&&!a.valid(0),"move construction empties source count/pages");
    check(&b.get(256)==address&&b.get(256).damage==73&&b.count==513&&b.rows.allocated_rows()==high,"move construction preserves row addresses and contents");
    damage::Pool<> c;c.allocate(source,0);c=std::move(b);
    check(b.count==0&&b.rows.allocated_rows()==0&&!b.valid(0),"move assignment empties source count/pages");
    check(&c.get(256)==address&&c.count==513,"move assignment transfers page ownership without moving Results");
    check(a.allocate(source,0)==0&&b.allocate(source,0)==0,"both moved-from pools reusable");
    auto* keep=&c.get(0);c=std::move(c);check(c.count==513&&&c.get(0)==keep,"self move preserves owner");
}
// Full actual Source handle atom include;the owned-item branch below is only
// a compile-time peripheral endpoint. No owned item or invalid handle is used.
struct EncodingHost {
    struct Item {damage::Source damage_source{};};
    struct State {Item owned;Item& item(EntityId){return owned;}} s;
    damage::RuntimeState<> damage_storage;
    enum class Domain {damage};
    void stop(Domain,unsigned){throw std::runtime_error("unexpected Source handle stop");}
#include "../generator/damage_source_atoms.inc"
};
void encoding_and_limit() {
    EncodingHost h;auto source=sample();const auto id=h.damage_storage.results.allocate(source,1);
    check(h.rule_result_source_handle(damage::no_damage)==damage::no_damage,"Source Null remains separate sentinel");
    check(h.rule_result_source_handle(id)==-2&&&h.rule_source_handle_state_assume_valid_nonnull(-2)==&h.damage_storage.results.get(id).source,"actual source encoding/resolver reaches same Result Source");
    constexpr DamageId last=std::numeric_limits<DamageId>::max()-1;
    const auto encoded=h.rule_result_source_handle(last);
    check(encoded==std::numeric_limits<DamageId>::min()&&-I64(encoded)-I64{2}==I64(last),"last legal Source negative encoding is exactly I32min");
    auto& pool=h.damage_storage.results;const auto pages=pool.rows.allocated_rows();auto* outer=&pool.get(0);
    pool.count=static_cast<std::uint32_t>(std::numeric_limits<DamageId>::max());
    {allocation_probe::Fault no_allocation(0);check(pool.allocate(source,0)==damage::no_damage,"I32 encoded-domain count limit rejects before allocation");}
    check(pool.count==static_cast<std::uint32_t>(std::numeric_limits<DamageId>::max())&&pool.rows.allocated_rows()==pages&&&pool.get(0)==outer,"limit failure changes no backing/count/outer address");
    pool.count=1; // Restore actual active prefix before any normal operations.
}
void allocation_failures() {
    auto source=sample();
    for(long fail_at:{0L,1L}) {
        damage::Pool<> pool;bool threw=false;
        try{allocation_probe::Fault fault(fail_at);pool.allocate(source,0);}catch(const std::bad_alloc&){threw=true;}
        check(threw,"actual page or first pointer-table allocation propagates bad_alloc");
        check(pool.count==0&&pool.rows.allocated_rows()==0&&!pool.valid(0),"uncommitted initial page/table failure publishes nothing");
        check(pool.allocate(source,1)==0,"pool usable after allocation failure");fresh(pool.get(0),source,1);
    }
    damage::Pool<> pool;for(unsigned n=0;n<256;++n)pool.allocate(source,1);
    auto* row=&pool.get(0);row->damage=131;auto* copied=&row->source;const auto pages=pool.rows.allocated_rows();bool threw=false;
    try{allocation_probe::Fault fault(0);pool.allocate(row->source,0);}catch(const std::bad_alloc&){threw=true;}
    check(threw&&pool.count==256&&pool.rows.allocated_rows()==pages,"later-page failure retains committed active prefix");
    check(&pool.get(0)==row&&&pool.get(0).source==copied&&row->damage==131,"failed nested allocation leaves outer references untouched");
    check(pool.allocate(row->source,0)==256,"retry commits same next handle");fresh(pool.get(256),source,0);
}
void storage_csr() {
    CsrRestore restore;damage::Pool<> pool;auto source=sample();
    // Float fields deliberately include subnormal/signzero bit patterns,but no
    // Float arithmetic/comparison is performed by this storage-only matrix.
    source.min_damage=std::bit_cast<F64>(std::uint64_t{1});
    source.max_damage=std::bit_cast<F64>(std::uint64_t{0x8000000000000000ULL});
    for(unsigned n=0;n<513;++n)pool.allocate(source,1);
    for(unsigned mode=0;mode<16;++mode)for(unsigned sticky:{0u,1u,4u,0x20u,0x3fu}) {
        pool.reset();const unsigned csr=(restore.old&~0xe07fu)|0x1f80u|((mode&3u)<<13)|((mode&4u)?0x8000u:0u)|((mode&8u)?0x40u:0u)|sticky;
        _mm_setcsr(csr);
        for(unsigned n=0;n<513;++n){const auto id=pool.allocate(source,static_cast<std::uint8_t>(n&1));auto& row=pool.get(id);row.damage=I64(n);row.source.flags=source.flags;}
        const auto after=_mm_getcsr();_mm_setcsr(restore.old);
        check(after==csr,"storage preserves fullCSR in16 independent rounding/FTZ/DAZ modes and existing sticky sets");
        check(same_source(pool.get(512).source,source)&&pool.get(512).damage==512,"storage preserves subnormal/signzero Float bits without arithmetic");
    }
}
}
int main() {
    try {
        default_growth_and_nested_style();reset_reuse_and_runtime_reset();bounded_and_move();encoding_and_limit();allocation_failures();storage_csr();
        std::printf("{\"passed\":true,\"checks\":%u,\"mxcsr_modes\":16,\"result_bytes\":%zu,\"scope\":\"real default stable-page Result pool;fault injection and storage-only CSR;not whole take_damage or run1302\"}\n",checks,sizeof(damage::Result));return 0;
    }catch(const std::exception& e){allocation_probe::capture=false;allocation_probe::fail_after=-1;std::fprintf(stderr,"damage_result_pool: %s\n",e.what());std::printf("{\"passed\":false,\"checks\":%u}\n",checks);return 1;}
}
