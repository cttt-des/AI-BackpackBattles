// Component only:real opaque FIFO/IntArray Store and real rule_timers Runtime.
// Source arithmetic reference uses frozen gd_sub/gd_coerce_float,with an exact
// gd_sub_slow extraction below. Peripheral dispatch is the one original
// timeout assignment,not a substitute potion/heal/whole-CABI implementation.
#include "../generator/strong_vampiric_source_types.hpp"
#include "../runtime/rule_timers.hpp"
#include "../../versions/1.1.10/gd_rt.hpp"
#include <array>
#include <bit>
#include <cstdio>
#include <cstdlib>
#include <immintrin.h>
#include <vector>

// BEGIN EXACT FROZEN gd_sub_slow
namespace gd {
GdVal gd_sub_slow(const GdVal& a, const GdVal& b) {
    if (a.kind == GdVal::Kind::Vec2 && b.kind == GdVal::Kind::Vec2) return GdVal::from_vec2(a.v2 - b.v2);
    return GdVal::null();
}
}
// END EXACT FROZEN gd_sub_slow

#if defined(__GNUC__)
#define OPAQUE __attribute__((noinline,noipa))
#else
#define OPAQUE __declspec(noinline)
#endif
namespace {
using namespace static_v1;
unsigned checks=0;
void check(bool ok,const char* why){++checks;if(!ok){std::fprintf(stderr,"strong_vampiric check %u failed:%s\n",checks,why);std::abort();}}
std::uint64_t bits(F64 x){return std::bit_cast<std::uint64_t>(x);}
void same(F64 a,F64 b,const char* why){check(bits(a)==bits(b),why);}
struct Host {
    arrays::Store<I64> generated_int_arrays;
    rule_timers::Runtime timers;
    rule_timers::Context ctx{};
    strong_vampiric::Ref queue{};
    F64 current=0.0;
    rule_timers::TimerId timer=rule_timers::no_timer;
    unsigned fired=0;
    enum Action {Plain,Reprepare,Enqueue} action=Plain;
    bool once=false;
    std::vector<F64> observations;
    arrays::IntArray rule_int_array_empty(){auto r=generated_int_arrays.make_empty();check(bool(r),"real Store fresh header");return r.value;}
    void rule_array_status(arrays::Status s){check(s==arrays::Status::ok,"existing real Array status");}
#include "../generator/strong_vampiric_source_atoms.inc"
    rule_timers::Context timer_context()const{return ctx;}
    void dispatch_timer(EntityId owner,MethodId method){
        check(owner==2&&method==7,"actual timer owner and callback key");++fired;
        // Exactly Source timeout:read current,pop CURRENT queue,subtract/coerce,
        // then store. No extra Float test/cast before the helper.
        current=rule_strong_vampiric_fifo_subpop(current,queue);
        observations.push_back(current);
        if(action==Reprepare&&!once){once=true;current=0.0;rule_strong_vampiric_fifo_clear(queue);}
        if(action==Enqueue&&!once){once=true;current=numeric::add(current,.125);rule_strong_vampiric_fifo_push(queue,.125);timers.start(*this,timer,.25);}
    }
    void ready(){check(timers.reset(8)==rule_timers::Status::ok,"real timer owner capacity");queue=rule_strong_vampiric_fifo_new();auto r=timers.new_item_timer(*this,2,1,7,true);check(bool(r),"real named multi timer");timer=r.id;}
    void trigger(F64 amount,F64 duration){current=numeric::add(current,amount);rule_strong_vampiric_fifo_push(queue,amount);check(timers.start(*this,timer,duration)==rule_timers::Status::ok,"real multi start");}
};

OPAQUE F64 actual_sub(Host& h,F64 current,strong_vampiric::Ref queue){return h.rule_strong_vampiric_fifo_subpop(current,queue);}
OPAQUE F64 source_sub(F64 current,bool present,F64 oldest){
    const auto popped=present?gd::GdVal::from_float(oldest):gd::GdVal::null();
    return gd::gd_coerce_float(gd::gd_sub(gd::GdVal::from_float(current),popped)).as_float();
}

void header_alias_fifo_lifetime(){
    Host h;auto a=h.rule_strong_vampiric_fifo_new(),b=h.rule_strong_vampiric_fifo_new();
    check(!a.bits.same_storage(b.bits),"two annotated Arrays have distinct fresh headers");
    auto alias=a;
    constexpr std::array<std::uint64_t,7> values={0,0x8000000000000000ULL,1,0x7ff0000000000001ULL,0x7ff8000000000123ULL,0x3fb999999999999aULL,0xbff0000000000000ULL};
    for(auto raw:values)h.rule_strong_vampiric_fifo_push(a,std::bit_cast<F64>(raw));
    check(alias.bits.node->length==values.size(),"Ref copy aliases header,not snapshot length");
    for(unsigned i=0;i<1200;++i)(void)h.rule_strong_vampiric_fifo_new();
    for(auto raw:values){auto popped=strong_vampiric::pop_front(alias);check(popped.present&&bits(popped.value)==raw,"bitwise FIFO survives Store page-table growth");}
    check(!strong_vampiric::pop_front(a).present,"empty exact Null choice");
    check(a.bits.node->slots.size()>=values.size()&&std::bit_cast<std::uint64_t>(a.bits.node->slots[0])==values.back(),"pop retains initialized physical old tail");
    h.rule_strong_vampiric_fifo_push(a,.125);h.rule_strong_vampiric_fifo_clear(alias);
    check(a.bits.node->length==0&&bits(std::bit_cast<F64>(a.bits.node->slots[0]))==bits(.125),"clear is header mutation without tail deletion");
    h.rule_strong_vampiric_fifo_push(a,.25);same(strong_vampiric::pop_front(alias).value,.25,"reuse same header after clear");
    auto* retained=a.bits.node;h.generated_int_arrays.reset();auto fresh=h.rule_strong_vampiric_fifo_new();
    check(fresh.bits.node==retained&&fresh.bits.node->length==0,"battle reset high-water reuse;old refs not used across reset");
}

void fp_matrix(){
    Host h;auto queue=h.rule_strong_vampiric_fifo_new();const unsigned saved=_mm_getcsr();
    constexpr std::array<std::uint64_t,9> values={0,0x8000000000000000ULL,1,0x8000000000000001ULL,0x3fb999999999999aULL,0x3fd6666666666666ULL,0x7ff0000000000001ULL,0x7ff8000000000123ULL,0xfff0000000000000ULL};
    for(unsigned mode=0;mode<16;++mode)for(unsigned sticky:{0u,0x3fu})for(bool present:{false,true})for(auto cur:values)for(auto old:values){
        arrays::clear(queue.bits);if(present)check(strong_vampiric::push(queue,std::bit_cast<F64>(old))==arrays::Status::ok,"matrix bit snapshot push");
        const unsigned state=((saved&~0xe07fu)|0x1f80u|((mode&3u)<<13)|((mode&4u)?0x40u:0)|((mode&8u)?0x8000u:0)|sticky);
        _mm_setcsr(state);const F64 actual=actual_sub(h,std::bit_cast<F64>(cur),queue);const unsigned actual_csr=_mm_getcsr();
        _mm_setcsr(state);const F64 reference=source_sub(std::bit_cast<F64>(cur),present,std::bit_cast<F64>(old));const unsigned ref_csr=_mm_getcsr();
        _mm_setcsr(saved);
        if(bits(actual)!=bits(reference)||actual_csr!=ref_csr){std::fprintf(stderr,"matrix mode=%u sticky=%x present=%d cur=%llx old=%llx actual=%llx ref=%llx csr=%x/%x\n",mode,sticky,int(present),(unsigned long long)cur,(unsigned long long)old,(unsigned long long)bits(actual),(unsigned long long)bits(reference),actual_csr,ref_csr);}
        check(bits(actual)==bits(reference),"all sixteen MXCSR control modes exact Float result bits");
        check(actual_csr==ref_csr,"full MXCSR including sticky flags matches original annotated subtraction");
        check(queue.bits.node->length==0,"exactly one/zero snapshot removed");
    }
    _mm_setcsr(saved);
}

void actual_multi_timer_and_live_reentry(){
    Host h;h.ready();h.trigger(.1,.25);h.trigger(.2,.5);h.trigger(.3,.75);
    F64 expected=0.0;expected=numeric::add(expected,.1);expected=numeric::add(expected,.2);expected=numeric::add(expected,.3);
    same(h.current,expected,"ordinary Source sequential accumulation,not count times amount");
    h.ctx={1,false,1.0};check(h.timers.tick_owner(h,2,1.0)==rule_timers::Status::ok,"actual owner pass catches queued expiries");
    expected=numeric::sub(expected,.1);same(h.observations[0],expected,"first FIFO expiration");expected=numeric::sub(expected,.2);same(h.observations[1],expected,"second differing snapshot expiration");expected=numeric::sub(expected,.3);same(h.current,expected,"third Float residue retained");
    check(h.fired==3&&h.queue.bits.node->length==0,"three real timer callbacks drain three snapshot cells");

    Host clear;clear.ready();clear.trigger(.1,.25);clear.trigger(.2,.5);clear.action=Host::Reprepare;clear.ctx={1,false,1.0};
    check(clear.timers.tick_owner(clear,2,1.0)==rule_timers::Status::ok,"callback reprepare clear on real multi timer");
    check(clear.fired==2&&clear.queue.bits.node->length==0,"already queued second timeout still runs after Source reprepare clear");same(clear.current,0.0,"empty pop resets annotated cur to positive zero");

    Host live;live.ready();live.trigger(.25,.25);live.action=Host::Enqueue;live.ctx={1,false,1.0};
    check(live.timers.tick_owner(live,2,1.0)==rule_timers::Status::ok,"callback enqueue real multi timer");
    check(live.fired==1&&live.queue.bits.node->length==1,"new Float snapshot retained after synchronous callback");same(live.current,.125,"callback live current preserved");
    live.ctx={2,false,2.0};check(live.timers.tick_owner(live,2,1.0)==rule_timers::Status::ok,"next owner pass new timestamp");
    check(live.fired==2&&live.queue.bits.node->length==0,"second callback pops current queue snapshot");same(live.current,0.0,"reentrant enqueue expires once");
    auto old=live.timer;auto replacement=live.timers.new_item_timer(live,2,1,7,true);check(bool(replacement)&&replacement.id!=old,"same-name ready replacement preserves old object identity and stops it");
    check(live.timers.state(old)->stopped,"old timer alias remains alive and stopped");
}
}
int main(){header_alias_fifo_lifetime();fp_matrix();actual_multi_timer_and_live_reentry();std::printf("{\"passed\":true,\"checks\":%u}\n",checks);}
