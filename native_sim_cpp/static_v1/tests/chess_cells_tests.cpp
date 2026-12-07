// Real finite payload/array Store/Host atoms versus frozen GdVec2 and exact
// gd_rt bodies below. No whole Chess leaf,geometry/lifecycle or Session claim.
#include "../generator/chess_cells_types.hpp"
#include "../generator/context_ref.hpp"
#include "../../versions/1.1.10/gd_rt.hpp"
#include <array>
#include <bit>
#include <cstdio>
#include <cstdlib>
#include <stdexcept>
#include <vector>
#include <immintrin.h>
#if defined(_MSC_VER)
#define CHESS_NOINLINE __declspec(noinline)
#else
#define CHESS_NOINLINE __attribute__((noinline))
#endif
// Standalone frozen-reference link seam only. Actual Chess Cells arrays are
// never timer-index watched: default GdArr::timer_watch is nullptr and the
// targeted timer registration only marks inventory/timers/gems arrays. Keep
// the real NativeTimerMutation body unchanged;unexpected collection is a
// hard,reported component failure rather than a silent no-op implementation.
namespace gd {
void native_timer_index_hit(unsigned index,uint64_t amount) {
    std::fprintf(stderr,"unexpected reference NativeTimerWatch callback: index=%u amount=%llu\n",index,static_cast<unsigned long long>(amount));
    std::abort();
}
}
using namespace static_v1;
namespace cc=static_v1::chess_cells;
namespace frozen_ref {
using gd::GdVal;using gd::GdVec2;using gd::GdArr;using gd::NativeTimerMutation;
struct RefContext {gd::GdRng math_rng;};
static uint64_t splitmix64(uint64_t x)
// BEGIN_FROZEN_BODY splitmix
{
    x += 0x9e3779b97f4a7c15ULL;
    x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9ULL;
    x = (x ^ (x >> 27)) * 0x94d049bb133111ebULL;
    return x ^ (x >> 31);
}
// END_FROZEN_BODY splitmix

GdVal gd_sub_slow(const GdVal& a,const GdVal& b)
// BEGIN_FROZEN_BODY sub
{
    if (a.kind == GdVal::Kind::Vec2 && b.kind == GdVal::Kind::Vec2) return GdVal::from_vec2(a.v2 - b.v2);
    return GdVal::null();
}
// END_FROZEN_BODY sub

GdVal gd_mul_slow(const GdVal& a,const GdVal& b)
// BEGIN_FROZEN_BODY mul
{
    if (a.kind == GdVal::Kind::Vec2 && b.kind == GdVal::Kind::Vec2) return GdVal::from_vec2(a.v2 * b.v2);
    if (a.kind == GdVal::Kind::Vec2 && b.is_num()) return GdVal::from_vec2(a.v2 * b.as_float());
    if (a.is_num() && b.kind == GdVal::Kind::Vec2) return GdVal::from_vec2(b.v2 * a.as_float());
    return GdVal::null();
}
// END_FROZEN_BODY mul

GdVal gd_div(const GdVal& a,const GdVal& b)
// BEGIN_FROZEN_BODY div
{
    if (a.kind == GdVal::Kind::Int && b.kind == GdVal::Kind::Int) {
        if (b.i == 0) return GdVal::from_int(0);
        return GdVal::from_int(a.i / b.i);
    }
    if (a.is_num() && b.is_num()) return GdVal::from_float(a.as_float() / b.as_float());
    if (a.kind == GdVal::Kind::Vec2 && b.kind == GdVal::Kind::Vec2) return GdVal::from_vec2(a.v2 / b.v2);
    if (a.kind == GdVal::Kind::Vec2 && b.is_num()) return GdVal::from_vec2(a.v2 / b.as_float());
    return GdVal::null();
}
// END_FROZEN_BODY div

GdVal gd_neg_slow(const GdVal& a)
// BEGIN_FROZEN_BODY neg
{
    if (a.kind == GdVal::Kind::Bool) return GdVal::from_int(-(a.b ? 1 : 0));
    if (a.kind == GdVal::Kind::Vec2) return GdVal::from_vec2(-a.v2);
    return GdVal::null();
}
// END_FROZEN_BODY neg

uint64_t gd_val_hash(const GdVal& v)
// BEGIN_FROZEN_BODY hash
{
    switch (v.kind) {
        case GdVal::Kind::Null: return 0x1234567ULL;
        case GdVal::Kind::Bool: return splitmix64(v.b ? 1ULL : 0ULL);
        case GdVal::Kind::Int: return splitmix64(static_cast<uint64_t>(v.i));
        case GdVal::Kind::Float: {
            if (std::isfinite(v.f) && v.f >= -9e18 && v.f <= 9e18) {
                int64_t iv = static_cast<int64_t>(v.f);
                if (static_cast<double>(iv) == v.f) return splitmix64(static_cast<uint64_t>(iv));
            }
            uint64_t bits = 0;
            double d = (v.f == 0.0) ? 0.0 : v.f;
            std::memcpy(&bits, &d, 8);
            return splitmix64(bits);
        }
        case GdVal::Kind::Vec2: {
            uint64_t bx = 0, by = 0;
            double x = (v.v2.x == 0.0) ? 0.0 : v.v2.x;
            double y = (v.v2.y == 0.0) ? 0.0 : v.v2.y;
            std::memcpy(&bx, &x, 8);
            std::memcpy(&by, &y, 8);
            return splitmix64(bx) ^ (splitmix64(by) * 0x9e3779b97f4a7c15ULL);
        }
        case GdVal::Kind::Str: return v.str ? splitmix64(v.str->hash) : 0ULL;
        case GdVal::Kind::Obj: return splitmix64(reinterpret_cast<uintptr_t>(v.obj));
        case GdVal::Kind::ClassRef: return splitmix64(reinterpret_cast<uintptr_t>(v.cls));
        case GdVal::Kind::Enum: return splitmix64(reinterpret_cast<uintptr_t>(v.en));
        default: return splitmix64(reinterpret_cast<uintptr_t>(v.obj));
    }
}
// END_FROZEN_BODY hash

void shuffle_array(RefContext& ctx,GdArr* arr)
// BEGIN_FROZEN_BODY shuffle
{
    NativeTimerMutation native_mutation(arr?arr->timer_watch:nullptr);
    if (!arr || arr->len < 2) return;
    for (int64_t i = static_cast<int64_t>(arr->len) - 1; i > 0; --i) {
        uint32_t j = ctx.math_rng.randi() % static_cast<uint32_t>(i + 1);
        std::swap(arr->data[i], arr->data[j]);
    }
}
// END_FROZEN_BODY shuffle

int64_t gd_typeof(const GdVal& v)
// BEGIN_FROZEN_BODY typeof
{
    switch (v.kind) {
        case GdVal::Kind::Null: return 0;
        case GdVal::Kind::Bool: return 1;
        case GdVal::Kind::Int: return 2;
        case GdVal::Kind::Float: return 3;
        case GdVal::Kind::Str: return 4;
        case GdVal::Kind::Vec2: return 5;
        case GdVal::Kind::Color: return 14;
        case GdVal::Kind::Dict: return 18;
        case GdVal::Kind::Arr: return 19;
        default: return 17;
    }
}
// END_FROZEN_BODY typeof
GdVal finite_add(const GdVal& a,const GdVal& b) {
    if (a.kind == GdVal::Kind::Vec2 && b.kind == GdVal::Kind::Vec2) return GdVal::from_vec2(a.v2 + b.v2);
    return GdVal::null();
}
GdVal finite_round(const GdVal& a) {
    if(a.kind!=GdVal::Kind::Vec2)return GdVal::null();
    const auto& v=a.v2;
    auto rnd = [](double d) { return d >= 0.0 ? std::floor(d + 0.5) : -std::floor(-d + 0.5); };
    return GdVal::from_vec2(rnd(v.x), rnd(v.y));
}
bool finite_equal(const GdVal& a,const GdVal& b) {
    if(a.kind!=b.kind)return false;
    if(a.kind==GdVal::Kind::Null)return true;
    return a.v2==b.v2;
}
}
namespace {
std::uint64_t checks=0;
void check(bool value,const char* message) {++checks;if(!value)throw std::runtime_error(message);}
struct CsrRestore {unsigned old=_mm_getcsr();~CsrRestore(){_mm_setcsr(old);}};
unsigned csr(unsigned mode,unsigned sticky) {
    return 0x1f80u|((mode&3u)<<13)|((mode&4u)?0x8000u:0u)|((mode&8u)?0x40u:0u)|sticky;
}
gd::GdVal as_gd(cc::CellChoice a) {
    return a.is_null()?gd::GdVal::null():gd::GdVal::from_vec2(a.vector.x,a.vector.y);
}
bool bits_equal(cc::CellChoice a,gd::GdVal b) {
    if(a.is_null())return b.kind==gd::GdVal::Kind::Null;
    return b.kind==gd::GdVal::Kind::Vec2&&
        std::bit_cast<std::uint64_t>(a.vector.x)==std::bit_cast<std::uint64_t>(b.v2.x)&&
        std::bit_cast<std::uint64_t>(a.vector.y)==std::bit_cast<std::uint64_t>(b.v2.y);
}
struct Host {
    cc::Store generated_chess_cells;
    struct {RngStreams rng;}s;
    Host(){s.rng.core=RngStream::seeded(19);s.rng.math=RngStream::seeded(73);}
    template<class T>T rule_array_value(arrays::Result<T> r){check(bool(r),"real array status");return r.value;}
#include "../generator/chess_cells_atoms.inc"
};
CHESS_NOINLINE cc::CellChoice candidate(Host& h,unsigned op,cc::CellChoice a,cc::CellChoice b,I64 i,F64 f) {
    switch(op) {
    case 0:return h.rule_chess_cell_add(a,b);
    case 1:return h.rule_chess_cell_sub(a,b);
    case 2:return h.rule_chess_cell_mul(a,b);
    case 3:return h.rule_chess_cell_div(a,b);
    case 4:return h.rule_chess_cell_mul(a,i);
    case 5:return h.rule_chess_cell_mul(i,a);
    case 6:return h.rule_chess_cell_div(a,i);
    case 7:return h.rule_chess_cell_mul(a,f);
    case 8:return h.rule_chess_cell_div(a,f);
    case 9:return h.rule_chess_cell_round(a);
    default:return h.rule_chess_cell_neg(a);
    }
}
CHESS_NOINLINE gd::GdVal reference(unsigned op,gd::GdVal a,gd::GdVal b,I64 i,F64 f) {
    switch(op) {
    case 0:return frozen_ref::finite_add(a,b);
    case 1:return frozen_ref::gd_sub_slow(a,b);
    case 2:return frozen_ref::gd_mul_slow(a,b);
    case 3:return frozen_ref::gd_div(a,b);
    case 4:return frozen_ref::gd_mul_slow(a,gd::GdVal::from_int(i));
    case 5:return frozen_ref::gd_mul_slow(gd::GdVal::from_int(i),a);
    case 6:return frozen_ref::gd_div(a,gd::GdVal::from_int(i));
    case 7:return frozen_ref::gd_mul_slow(a,gd::GdVal::from_float(f));
    case 8:return frozen_ref::gd_div(a,gd::GdVal::from_float(f));
    case 9:return frozen_ref::finite_round(a);
    default:return frozen_ref::gd_neg_slow(a);
    }
}
CHESS_NOINLINE bool candidate_equal(cc::CellChoice a,cc::CellChoice b){return a==b;}
CHESS_NOINLINE bool reference_equal(gd::GdVal a,gd::GdVal b){return frozen_ref::finite_equal(a,b);}
CHESS_NOINLINE std::uint64_t candidate_hash(cc::CellChoice a){return cc::hash(a);}
CHESS_NOINLINE std::uint64_t reference_hash(gd::GdVal a){return frozen_ref::gd_val_hash(a);}
void numeric_tests() {
    Host h;CsrRestore restore;
    const F64 sub=std::bit_cast<F64>(std::uint64_t{1});
    const F64 snan=std::bit_cast<F64>(std::uint64_t{0x7ff0000000000001ULL});
    const F64 qnan=std::bit_cast<F64>(std::uint64_t{0x7ff8000000000123ULL});
    const F64 inf=std::numeric_limits<F64>::infinity();
    const std::array values={cc::CellChoice::null(),cc::CellChoice::from_xy(0.0,-0.0),
        cc::CellChoice::from_xy(0.5,-0.5),cc::CellChoice::from_xy(1.5,-1.5),
        cc::CellChoice::from_xy(sub,-sub),cc::CellChoice::from_xy(1e308,-1e308),
        cc::CellChoice::from_xy(inf,-inf),cc::CellChoice::from_xy(snan,qnan)};
    volatile I64 integers[]={0,3,9007199254740993LL};
    volatile F64 floats[]={0.0,-0.0,sub,3.0};
    for(unsigned mode=0;mode<16;++mode)for(unsigned sticky:{0u,5u})
    for(auto a:values)for(auto b:values)for(unsigned op=0;op<11;++op) {
        const auto ga=as_gd(a),gb=as_gd(b);
        const I64 i=integers[op%3];const F64 f=floats[op%4];
        _mm_setcsr(csr(mode,sticky));const auto want=reference(op,ga,gb,i,f);const auto wanted_csr=_mm_getcsr();
        _mm_setcsr(csr(mode,sticky));const auto got=candidate(h,op,a,b,i,f);const auto got_csr=_mm_getcsr();
        check(bits_equal(got,want),"finite arithmetic result bits/tag");
        check(got_csr==wanted_csr,"finite arithmetic strict16CSR/sticky");
    }
    for(unsigned mode=0;mode<16;++mode)for(unsigned sticky:{0u,5u})for(auto a:values)for(auto b:values) {
        const auto ga=as_gd(a),gb=as_gd(b);
        _mm_setcsr(csr(mode,sticky));const bool want=reference_equal(ga,gb);const auto expected=_mm_getcsr();
        _mm_setcsr(csr(mode,sticky));const bool got=candidate_equal(a,b);const auto actual=_mm_getcsr();
        check(got==want&&actual==expected,"exact Null/Vec2 equality flags");
        _mm_setcsr(csr(mode,sticky));const auto wh=reference_hash(ga);const auto hc=_mm_getcsr();
        _mm_setcsr(csr(mode,sticky));const auto gh=candidate_hash(a);const auto gc=_mm_getcsr();
        check(wh==gh&&hc==gc,"exact hash signedzero/subnormal/NaN flags");
        check(h.rule_chess_cell_typeof(a)==frozen_ref::gd_typeof(ga),"actual typeof0/5");
    }
    check(cc::CellChoice::from_xy(0.0,-0.0)==cc::CellChoice::from_xy(-0.0,0.0),"zero coordinates compare equal");
    check(cc::hash(cc::CellChoice::from_xy(0.0,-0.0))==cc::hash(cc::CellChoice::from_xy(-0.0,0.0)),"zero hashes canonicalize");
    const auto v=h.rule_chess_cell_vector_assume_present(cc::CellChoice::from_xy(3.0,-0.0));
    check(h.rule_chess_cell_x(v)==3.0&&std::bit_cast<std::uint64_t>(h.rule_chess_cell_y(v))==0x8000000000000000ULL,"nonnull-only x/y keep actual stored bits");
}
bool same_stream(const RngStream& a,const RngStream& b) {
    return a.pcg.state==b.pcg.state&&a.pcg.inc==b.pcg.inc&&a.current_seed==b.current_seed&&a.inc==b.inc&&a.randomized_flag==b.randomized_flag;
}
bool same_gd_stream(const RngStream& a,const gd::GdRng& b) {
    return a.pcg.state==b.pcg.state&&a.pcg.inc==b.pcg.inc&&a.current_seed==b.current_seed&&a.inc==b.inc&&a.randomized_flag==b.randomized_flag;
}
void arrays_tests() {
    const gd::NativeTimerWatch default_watch{};
    check(!default_watch.enabled&&!default_watch.collect,"actual default NativeTimerWatch is disabled and noncollecting");
    Host h;const auto a=h.rule_chess_cells_empty();const auto fresh=h.rule_chess_cells_empty();auto alias=a;
    check(!a.is_null()&&!a.same_storage(fresh),"fresh Source arrays have distinct stable headers");
    check(arrays::at(a,I64{0}).value.is_null()&&arrays::at(cc::Cells{},I64{-1}).value.is_null(),"missing/index Null is successful exact CellNull");
    check(!arrays::size(cc::Cells{})&&!arrays::empty(cc::Cells{}),"Null array scalar query is not successful0/false");
    check(h.rule_chess_cells_capture({}).length==0,"private Null foreach is zero iterations only");
    check(arrays::append(a,cc::CellChoice::null())==arrays::Status::ok,"append actual Null element");
    check(arrays::append(a,cc::CellChoice::from_xy(7.0,8.0))==arrays::Status::ok,"append actual Vec2 element");
    const auto cap=h.rule_chess_cells_capture(a);const auto dup=h.rule_chess_cells_duplicate(a,true);
    check(!dup.same_storage(a)&&arrays::size(dup).value==2,"duplicate copied live prefix to fresh header");
    check(arrays::at(a,I64{-1}).value==cc::CellChoice::from_xy(7.0,8.0),"negative index uses current live len");
    for(unsigned n=0;n<1500;++n)check(arrays::append(a,cc::CellChoice::from_xy(F64(n),-F64(n)))==arrays::Status::ok,"growth status");
    check(cap.length==2&&cc::captured_at(cap,1)==cc::CellChoice::from_xy(7.0,8.0),"captured old count survives reallocation,not new tail");
    check(cap.length==2&&cc::captured_at_assume_in_range(cap,0).is_null()&&cc::captured_at_assume_in_range(cap,1)==cc::CellChoice::from_xy(7.0,8.0),"generated foreach symbol retains captured length and original slots after growth");
    check(arrays::clear(alias)==arrays::Status::ok&&arrays::size(a).value==0,"clear mutates same header");
    check(arrays::append(alias,cc::CellChoice::from_xy(9.0,10.0))==arrays::Status::ok,"append after clear");
    check(cc::captured_at(cap,0)==cc::CellChoice::from_xy(9.0,10.0)&&cc::captured_at(cap,1)==cc::CellChoice::from_xy(7.0,8.0),"old capture reads current slots and retained old tail");
    check(cc::captured_at_assume_in_range(cap,0)==cc::CellChoice::from_xy(9.0,10.0)&&cc::captured_at_assume_in_range(cap,1)==cc::CellChoice::from_xy(7.0,8.0),"generated foreach symbol reads live slots and retained tail after clear and append");
    check(arrays::at(dup,I64{0}).value.is_null()&&arrays::size(dup).value==2,"duplicate remains independent");
    cc::Cells field=a;const auto oldfield=field;field=h.rule_chess_cells_empty();
    check(!field.same_storage(oldfield)&&oldfield.same_storage(alias),"field rebind does not change published old header/capture");
    check(arrays::contains(dup,cc::CellChoice::null()).value,"contains actual Null element");
    check(arrays::erase_first(dup,cc::CellChoice::null())==arrays::Status::ok&&arrays::size(dup).value==1,"erase stable first occurrence");
    check(h.rule_chess_cells_duplicate({}).is_null(),"Null duplicate remains Null");
    h.generated_chess_cells.reset(); // no refs used past battle reset
    check(h.generated_chess_cells.active_arrays()==0,"Store lifecycle reset");
    check(arrays::size(h.rule_chess_cells_empty()).value==0,"reused header begins fresh empty");
}
void shuffle_tests() {
    CsrRestore restore;
    for(unsigned mode=0;mode<16;++mode)for(unsigned sticky:{0u,5u})for(unsigned len:{0u,1u,2u,7u,69u}) {
        Host h;auto a=h.rule_chess_cells_empty();auto alias=a;std::vector<gd::GdVal> raw;
        for(unsigned n=0;n<len;++n) {
            const auto cell=n%3==0?cc::CellChoice::null():cc::CellChoice::from_xy(F64(n),-F64(n));
            check(arrays::append(a,cell)==arrays::Status::ok,"shuffle input append");raw.push_back(as_gd(cell));
        }
        frozen_ref::RefContext ref;ref.math_rng.set_seed(73);gd::GdArr arr;arr.data=raw.data();arr.len=len;arr.cap=len;
        check(arr.timer_watch==nullptr,"frozen Cells shuffle reference uses real default unregistered array");
        const auto core=h.s.rng.core;
        _mm_setcsr(csr(mode,sticky));frozen_ref::shuffle_array(ref,&arr);const auto expected_csr=_mm_getcsr();
        _mm_setcsr(csr(mode,sticky));h.rule_core_shuffle_engine_chess_cells(CoreRngRef{},a);const auto actual_csr=_mm_getcsr();
        check(expected_csr==actual_csr,"actual shuffle all16CSR and sticky flags");
        for(unsigned n=0;n<len;++n)check(bits_equal(arrays::at(alias,I64(n)).value,raw[n]),"actual frozen shuffle order including Null");
        check(same_gd_stream(h.s.rng.math,ref.math_rng)&&same_stream(h.s.rng.core,core),"whole actual Math RNG state and Core untouched");
        const auto math=h.s.rng.math;h.rule_core_shuffle_engine_chess_cells(CoreRngRef{},{});
        check(same_stream(h.s.rng.math,math),"Null shuffle has no draw");
    }
}
}
int main() {
    try {numeric_tests();arrays_tests();shuffle_tests();std::printf("{\"passed\":true,\"checks\":%llu,\"mxcsr_modes\":16,\"scope\":\"finite scalar/Store/Host atoms;not whole Chess\"}\n",static_cast<unsigned long long>(checks));return 0;}
    catch(const std::exception& e){std::fprintf(stderr,"chess_cells: %s\n",e.what());return 1;}
}
