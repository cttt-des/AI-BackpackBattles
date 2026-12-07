// Independent repair probe;original failed prototype/source/reference remain frozen.
// Historical prototype preface below is retained;the actual helper slice now
// contains Root-authorized real Point-coordinate volatile stores. Reference
// Source-return code contains no new volatile/flags/arithmetic.
// ORIGINAL_FILE_SHA256 0ef0c4f2b343f3d3eb44721183fdca61ae0b08d7fa663beffc49d7db11416b57
// ORIGINAL_HELPER_SHA256 6e0515ba25f5f95372e30e96586d72dfbafd97724fcef3d982fc1cab0ee92660
// REPAIRED_ACTUAL_HELPER_SHA256 d1c9b60f6b76bdcfb6db64d151f0fc8b2139190b1b5e06f70644efb06a211ff0
// ORIGINAL_REFERENCE_REGION_NORMALIZED_SHA256 c81e76f39f490920053f70d2d2e5c24f6092c9bf5f5bc826c622940fd3112f62
// Additional direct F64/Bool cases preserve their actual template tags and
// exercise nonzero/removable/retain/free-vs-busy gates in16 independentCSR.
// Actual current bonus helper and proposed I64-only external wrapper.
// Real ItemState/visual label/RNG;independent ordinary Source-return reference.
// No synthetic flags/volatile result in either label path. This may expose
// old helper label-FP DCE;passing other components is not evidence for this one.
#include "../runtime/visual_runtime.hpp"
#include "../runtime/numeric.hpp"
#include <array>
#include <bit>
#include <cstdio>
#include <limits>
#include <memory>
#include <stdexcept>
#include <string>
#include <xmmintrin.h>
using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool value,const char* why){++checks;if(!value)throw std::runtime_error(why);}
bool bits(F64 a,F64 b){return std::bit_cast<std::uint64_t>(a)==std::bit_cast<std::uint64_t>(b);}
bool rng_equal(const RngStream& a,const RngStream& b){return a.pcg.state==b.pcg.state&&a.pcg.inc==b.pcg.inc&&a.current_seed==b.current_seed&&a.inc==b.inc&&a.randomized_flag==b.randomized_flag;}
struct CsrRestore {unsigned old=_mm_getcsr();~CsrRestore(){_mm_setcsr(old);}};
struct Host {
    std::unique_ptr<battle::BattleState> state=std::make_unique<battle::BattleState>();
    battle::BattleState& s=*state;
    std::unique_ptr<visual::Runtime> v=std::make_unique<visual::Runtime>();
    visual::Runtime& visuals=*v;
    bool retain_visual_rng=true;
    unsigned labels=0,readonly_actors=0;
    unsigned caller=0;
    Host(){check(s.reset(1),"real active Item prefix");s.item_count=1;
        auto& i=s.item(2);i.id=2;i.side=0;i.item_id=516;i.meta_index=516;
        s.time=0.125;s.rng.core=RngStream::seeded(42);s.rng.math=RngStream::seeded(99);
        visuals.initialize(true,false);}
    void checked_visual(visual::Status status){++labels;check(status==visual::Status::ok,"actual label status");}
// BEGIN ACTUAL_HELPER
template<class N> void rule_add_bonus_damage(EntityId self,N damage,bool removable=true) {
    if(numeric::eq(damage,I64{0}))return;
    auto& i=s.item(self);i.bonus_min_damage=numeric::add(i.bonus_min_damage,damage);
    i.bonus_max_damage=numeric::add(i.bonus_max_damage,damage);
    if(removable) {
        i.removable_damage=numeric::add(i.removable_damage,damage);
        if(retain_visual_rng) {
            visual::Point point{};
            const auto status=visuals.next_item_label_position(s,self,point);
            const volatile F64 x=point.x,y=point.y;
            (void)x;(void)y;
            checked_visual(status);
        }
    }
}
// END ACTUAL_HELPER
// BEGIN PROPOSED_WRAPPER
void rule_external_add_bonus_damage(EntityId receiver,I64 amount,bool removable) {
    if(receiver==no_entity)return;
    rule_add_bonus_damage(receiver,amount,removable);
}
// END PROPOSED_WRAPPER
};

// Same floating primitive as Source CoreRng's normal Float-return boundary.
// noipa prevents whole-caller constprop/inlining from erasing that existing
// return value. It introduces no new arithmetic or synthetic FP flag setting.
__attribute__((noinline,noipa))
F64 source_range_return(RngStream& rng,F64 from,F64 to){return rng.randf_range(from,to);}
void source_label(Host& h,EntityId id){
    if(!h.retain_visual_rng)return;
    auto& slots=h.s.item(id).buff_label_timestamps;
    for(auto& until:slots)if(h.s.time>=until){
        until=h.s.time+0.5;
        (void)source_range_return(h.s.rng.core,-10.0,10.0);
        (void)source_range_return(h.s.rng.core,-10.0,10.0);++h.labels;return;
    }
    (void)source_range_return(h.s.rng.core,-30.0,30.0);
    (void)source_range_return(h.s.rng.core,-30.0,30.0);++h.labels;
}
__attribute__((noinline,noipa))
void reference_entry(Host& h,EntityId receiver,I64 amount,bool removable){
    if(receiver==no_entity)return;
    if(amount!=0){
        auto& i=h.s.item(receiver);
        i.bonus_min_damage=i.bonus_min_damage+static_cast<F64>(amount);
        i.bonus_max_damage=i.bonus_max_damage+static_cast<F64>(amount);
        if(removable)i.removable_damage=i.removable_damage+static_cast<F64>(amount);
        // Actual Source snapshotItemTooltipStat default-player queries are
        // pure;the empty installed hook cannot observe these counters.
        // This spy documents two original reads AFTER all completed stores.
        h.readonly_actors+=2;
        if(removable)source_label(h,receiver);
    }
}
__attribute__((noinline,noipa))
void actual_entry(Host& h,EntityId receiver,I64 amount,bool removable){
    h.rule_external_add_bonus_damage(receiver,amount,removable);
}
void equal(const Host& a,const Host& b){
    const auto& x=a.s.item(2);const auto& y=b.s.item(2);
    check(bits(x.bonus_min_damage,y.bonus_min_damage)&&bits(x.bonus_max_damage,y.bonus_max_damage)&&bits(x.removable_damage,y.removable_damage),"all3 actual Float fields match original ordered stores");
    check(a.labels==b.labels,"real label count");
    for(unsigned n=0;n<5;++n)check(bits(x.buff_label_timestamps[n],y.buff_label_timestamps[n]),"all label slot timestamps");
    check(rng_equal(a.s.rng.core,b.s.rng.core)&&rng_equal(a.s.rng.math,b.s.rng.math),"full Core/Math RNG state not a guessed draw count");
    check(a.visuals.status()==b.visuals.status(),"visual status");
}
void matrix(){
    CsrRestore restore;
    const std::array<I64,8> amounts{{0,1,-1,3,9007199254740993LL,-9007199254740993LL,std::numeric_limits<I64>::max(),std::numeric_limits<I64>::min()}};
    for(unsigned mode=0;mode<16;++mode)for(unsigned sticky:{0u,5u})for(I64 raw:amounts)for(bool removable:{true,false})for(bool busy:{false,true}){
        Host a,b;
        // First (amount1, initial zeros) isolates genuine label FP from exact
        // business arithmetic;large Int variants exercise actual promotion.
        for(Host* h:{&a,&b}){
            auto& i=h->s.item(2);i.bonus_min_damage=0;i.bonus_max_damage=2;i.removable_damage=-2;
            if(busy)for(auto& slot:i.buff_label_timestamps)slot=10.0;
        }
        volatile I64 runtime_amount=raw;const I64 amount=runtime_amount;
        const unsigned csr=(restore.old&~0xe07fu)|0x1f80u|((mode&3u)<<13)|((mode&4u)?0x8000u:0u)|((mode&8u)?0x40u:0u)|sticky;
        _mm_setcsr(csr);actual_entry(a,2,amount,removable);const unsigned acsr=_mm_getcsr();
        _mm_setcsr(csr);reference_entry(b,2,amount,removable);const unsigned bcsr=_mm_getcsr();
        _mm_setcsr(restore.old);equal(a,b);
        if(acsr!=bcsr)std::fprintf(stderr,"bonus_i64_csr mode=%u sticky=%x amount=%lld removable=%u busy=%u init=%08x actual=%08x source_return=%08x xor=%08x\n",mode,sticky,(long long)amount,removable,busy,csr,acsr,bcsr,acsr^bcsr);
        check(acsr==bcsr,"full16 independent MXCSR including initial sticky bits");
        check((acsr&sticky)==sticky,"existing sticky bits preserved");
        check(b.readonly_actors==(amount?2u:0u)&&a.readonly_actors==0,"source two readonly snapshots are removable only by sealed proof");
    }
}
void null_and_caller_anf(){
    CsrRestore restore;Host h;
    for(unsigned mode=0;mode<16;++mode){
        const unsigned csr=(restore.old&~0xe07fu)|0x1f80u|((mode&3u)<<13)|((mode&4u)?0x8000u:0u)|((mode&8u)?0x40u:0u)|5u;
        const auto core=h.s.rng.core,math=h.s.rng.math;
        _mm_setcsr(csr);
        // Original generated ANF evaluates supplied arguments before receiver.
        h.caller=0;
        auto amount=[&](){h.caller=(h.caller<<4)|0xAu;return std::numeric_limits<I64>::max();}();
        auto receiver=[&](){h.caller=(h.caller<<4)|0xBu;return no_entity;}();
        h.rule_external_add_bonus_damage(receiver,amount,true);
        const unsigned after=_mm_getcsr();_mm_setcsr(restore.old);
        check(h.caller==0xABu,"caller argument then receiver before Null guard");
        check(after==csr,"Null receiver does not preconvert large Int or perform label FP");
        check(h.labels==0&&h.s.item(2).bonus_min_damage==0,"Null does not load/write target or label");
        check(rng_equal(core,h.s.rng.core)&&rng_equal(math,h.s.rng.math),"Null keeps both RNG streams");
    }
}
void defaults_and_repeat(){
    Host a,b;
    for(unsigned n=0;n<7;++n){a.rule_external_add_bonus_damage(2,I64{1},true);reference_entry(b,2,I64{1},true);}
    equal(a,b);check(a.labels==7,"onearg binding supplies exact defaulttrue;first5 slots then busy fallback");
}

// BEGIN ADDITIONAL_DIRECT_SHARED_SCALARS
// Separate reference for the newly tested F64/Bool amounts. The original
// I64 reference_entry/source_range_return/source_label above remain verbatim.
// Bool remains Bool across the actual call;numeric promotion occurs only at
// the three Source Float additions after the original nonzero predicate.
template<class N>
__attribute__((noinline,noipa))
void actual_shared_scalar(Host& h,N damage,bool removable){
    h.rule_add_bonus_damage(2,damage,removable);
}
template<class N>
__attribute__((noinline,noipa))
void reference_shared_scalar(Host& h,N damage,bool removable){
    if(damage!=0){
        auto& i=h.s.item(2);
        i.bonus_min_damage=i.bonus_min_damage+static_cast<F64>(damage);
        i.bonus_max_damage=i.bonus_max_damage+static_cast<F64>(damage);
        if(removable)i.removable_damage=i.removable_damage+static_cast<F64>(damage);
        h.readonly_actors+=2;
        if(removable)source_label(h,2);
    }
}
template<class N>void direct_shared_case(N raw){
    CsrRestore restore;
    for(unsigned mode=0;mode<16;++mode)for(unsigned sticky:{0u,5u})
    for(bool removable:{false,true})for(bool retain:{false,true})for(bool busy:{false,true}){
        Host a,b;
        for(Host* h:{&a,&b}){
            h->retain_visual_rng=retain;
            auto& i=h->s.item(2);
            i.bonus_min_damage=0;i.bonus_max_damage=2;i.removable_damage=-2;
            if(busy)for(auto& slot:i.buff_label_timestamps)slot=10.0;
        }
        volatile N run=raw;const N amount=run;
        const unsigned csr=(restore.old&~0xe07fu)|0x1f80u|((mode&3u)<<13)|((mode&4u)?0x8000u:0u)|((mode&8u)?0x40u:0u)|sticky;
        _mm_setcsr(csr);actual_shared_scalar(a,amount,removable);const unsigned acsr=_mm_getcsr();
        _mm_setcsr(csr);reference_shared_scalar(b,amount,removable);const unsigned bcsr=_mm_getcsr();
        _mm_setcsr(restore.old);equal(a,b);
        if(acsr!=bcsr)std::fprintf(stderr,"bonus_shared_scalar_csr bytes=%zu mode=%u sticky=%x removable=%u retain=%u busy=%u init=%08x actual=%08x source_return=%08x xor=%08x\n",sizeof(N),mode,sticky,removable,retain,busy,csr,acsr,bcsr,acsr^bcsr);
        check(acsr==bcsr,"direct shared F64/Bool full16 independentCSR/sticky");
        check((acsr&sticky)==sticky,"direct shared retains existing sticky flags");
        const unsigned expected=(amount!=0&&removable&&retain)?1u:0u;
        check(a.labels==expected,"nonzero/removable/retain gates select exactly one label or none");
        check(b.readonly_actors==(amount!=0?2u:0u)&&a.readonly_actors==0,"same sealed two-read readonly snapshot removal");
    }
}
void direct_shared_gates(){
    for(F64 amount:{F64{0},F64{1},F64{-1}})direct_shared_case(amount);
    for(bool amount:{false,true})direct_shared_case(amount);
}
// END ADDITIONAL_DIRECT_SHARED_SCALARS
}
int main(){
    try{null_and_caller_anf();defaults_and_repeat();matrix();direct_shared_gates();
        std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"Point-fixed shared I64/F64/Bool/real label;original I64 Source-return reference unchanged;not installed275 or all generated callers\"}\n",checks);return 0;
    }catch(const std::exception& e){std::fprintf(stderr,"%s\n",e.what());std::printf("{\"passed\":false,\"checks\":%u}\n",checks);return 1;}
}
