// Real ItemState/numeric/context RNG atoms plus frozen GdRng reference.
// Callback tables are exterior recording/reentrancy fixtures,not substitutes
// for the Source callbacks (their old/item business IR is checked in Python).
// Caller harness below checks only the exact receive->live flag->one draw seam,
// not Thunder's hit/timer/count/whole-scene behavior or TeslaCoil460 closure.
#include "../runtime/battle_state.hpp"
#include "../runtime/numeric.hpp"
#include "../generator/context_ref.hpp"
#include "../../versions/1.1.10/gd_rt.hpp"
#include <array>
#include <cstdio>
#include <memory>
#include <stdexcept>
#include <vector>
#include <xmmintrin.h>
using namespace static_v1;
namespace static_v1::generated {
template<class H>void received(H& h,EntityId id,EntityId source){h.received(id,source);}
template<class H>void left(H& h,EntityId id,EntityId source){h.left(id,source);}
template<class H>inline constexpr auto dispatch_onChargeReceived_item=[] {
    std::array<void(*)(H&,EntityId,EntityId),catalog::kItemCount> table{};
    for(auto& slot:table)slot=&received<H>;return table;
}();
template<class H>inline constexpr auto dispatch_onChargeLeft_item=[] {
    std::array<void(*)(H&,EntityId,EntityId),catalog::kItemCount> table{};
    for(auto& slot:table)slot=&left<H>;return table;
}();
}
namespace {
unsigned checks=0;
void check(bool value,const char* reason){++checks;if(!value)throw std::runtime_error(reason);}
bool same(const RngStream& a,const gd::GdRng& b){
    return a.pcg.state==b.pcg.state&&a.pcg.inc==b.pcg.inc&&a.inc==b.inc&&
           a.current_seed==b.current_seed&&a.randomized_flag==b.randomized_flag;
}
bool same(const RngStream& a,const RngStream& b){
    return a.pcg.state==b.pcg.state&&a.pcg.inc==b.pcg.inc&&a.inc==b.inc&&
           a.current_seed==b.current_seed&&a.randomized_flag==b.randomized_flag;
}
struct Seen{EntityId id,source;I64 charges;bool receive;};
struct Host{
    using Runtime=Host;
    enum class Domain{unsupported,numeric};
    std::unique_ptr<battle::BattleState> owner=std::make_unique<battle::BattleState>();
    battle::BattleState& s=*owner;
    unsigned errors=0,draws=0;
    bool flip_flag=false,nest_left=false,in_nested=false;
    std::vector<Seen> seen;
    explicit Host(std::uint64_t seed=42){
        check(s.reset(2),"real active Item storage");s.item_count=2;
        for(EntityId id:{EntityId{2},EntityId{3}}){
            auto& i=s.item(id);i.id=id;i.item_id=470;i.num_charges=0;
            i.charge_received=true;i.charge_left=true;
        }
        s.rng.core=RngStream::seeded(seed);s.rng.math=RngStream::seeded(99);
    }
    void stop(Domain,unsigned){++errors;}
    F64 uniform(F64 low,F64 high){++draws;return s.rng.core.randf_range(low,high);}
    bool flip(F64 probability){return s.rng.core.randf()<=probability;}
    void received(EntityId id,EntityId source){
        seen.push_back({id,source,s.item(id).num_charges,true});
        // Fault-injected exterior callbacks test LIVE rereads/aliasing,not a
        // claim that actual readonly ready flags have these Source writers.
        if(flip_flag)s.item(id).charge_received=false;
        if(nest_left&&!in_nested){in_nested=true;rule_thunder_charge_left(id,source);}
    }
    void left(EntityId id,EntityId source){seen.push_back({id,source,s.item(id).num_charges,false});}
#include "../generator/context_atoms.inc"
#include "../generator/thunder_charge_atoms.inc"
};
// This opaque scalar return matches the frozen ordinary CoreRng Float-return
// boundary (shard03 fn_randf_range),using its actual GdRng implementation. Only
// its existing returned result is observed;no forced intermediate arithmetic.
__attribute__((noinline,noipa))
F64 source_range_return(gd::GdRng& rng,F64 low,F64 high){return rng.randf_range(low,high);}
__attribute__((noinline,noipa))
void candidate_range(Host& h,F64 low,F64 high){h.rule_thunder_zap_rng(CoreRngRef{},low,high);}
__attribute__((noinline,noipa))
void caller_seam(Host& h,EntityId target,EntityId source){
    h.rule_thunder_charge_received(target,source);
    if(h.rule_thunder_charge_effect(target))h.rule_thunder_zap_rng(CoreRngRef{},4.0,4.02);
}
void charge_cases(){
    {Host h;h.rule_thunder_charge_received(no_entity,2);h.rule_thunder_charge_left(no_entity,2);
     check(h.seen.empty()&&h.s.item(3).num_charges==0,"Null void methods do nothing");
     check(!h.rule_thunder_charge_effect(no_entity)&&h.errors==1,"Null getter is unsupported,not successful Bool false");}
    {Host h;h.rule_thunder_charge_received(3,2);h.rule_thunder_charge_left(3,2);
     check(h.seen.size()==2&&h.seen[0].charges==1&&h.seen[1].charges==0,"Int writes precede both synchronous callbacks");
     check(h.seen[0].source==2&&h.seen[1].source==2,"real Item identity passed without motion handle");
     check(h.s.item(2).num_charges==0,"emitter not confused with target");}
    {Host h;h.s.item(3).charge_received=false;h.s.item(3).charge_left=false;
     h.rule_thunder_charge_received(3,2);h.rule_thunder_charge_left(3,2);h.rule_thunder_charge_left(3,2);
     check(h.seen.empty()&&h.s.item(3).num_charges==-1,"no callback flag still writes counts,no invented zero clamp");}
    {Host h;h.nest_left=true;h.rule_thunder_charge_received(3,2);
     check(h.seen.size()==2&&h.seen[0].receive&&!h.seen[1].receive,"nested left completes synchronously");
     check(h.seen[0].charges==1&&h.seen[1].charges==0&&h.s.item(3).num_charges==0,"outer receive must not overwrite nested count");}
    {Host h;h.flip_flag=true;const auto before=h.s.rng.core;caller_seam(h,3,2);
     check(h.seen.size()==1&&!h.rule_thunder_charge_effect(3),"postcallback getter reads current slot");
     check(h.draws==0&&same(h.s.rng.core,before),"postcallback false skips zap API draw");}
    {Host h;gd::GdRng reference(42);const auto math=h.s.rng.math;
     caller_seam(h,3,2);const volatile F64 observed=source_range_return(reference,4.0,4.02);(void)observed;
     check(h.draws==1&&same(h.s.rng.core,reference),"effectful target consumes one full range API call");
     check(same(h.s.rng.math,math),"zap does not consume Math RNG");}
    {Host h;h.rule_thunder_charge_received(2,2);
     check(h.seen.size()==1&&h.seen[0].id==2&&h.seen[0].source==2&&h.seen[0].charges==1,"self alias is the same live Item slot");}
}
void fp_matrix(unsigned saved){
    for(unsigned mode=0;mode<16;++mode){
        const unsigned csr=(saved&~(0x6000u|0x8040u|0x3fu))|((mode&3u)<<13)|((mode&4u)?0x8000u:0)|((mode&8u)?0x40u:0);
        for(std::uint64_t seed:{0ULL,1ULL,42ULL,1729ULL,123456789ULL})for(bool zero_proto:{false,true}){
            Host h(seed);gd::GdRng reference(seed);const auto math=h.s.rng.math;
            if(zero_proto){h.s.rng.core.pcg.state=0;reference.pcg.state=0;}
            volatile F64 low=4.0,high=4.02;const F64 a=low,b=high;
            _mm_setcsr(csr);candidate_range(h,a,b);const unsigned actual=_mm_getcsr();
            _mm_setcsr(csr);const volatile F64 result=source_range_return(reference,a,b);(void)result;
            const unsigned expected=_mm_getcsr();_mm_setcsr(saved);
            check(h.draws==1&&same(h.s.rng.core,reference),"range full RNG state including zero-proto one-step branch");
            check(same(h.s.rng.math,math),"range keeps independent Math stream");
            check(actual==expected,"actual new discard consumer matches frozen opaque Float-return MXCSR in16 modes");
        }
    }
}
}
int main(){
    const unsigned saved=_mm_getcsr();
    try{charge_cases();fp_matrix(saved);_mm_setcsr(saved);std::printf("{\"passed\":true,\"checks\":%u}\n",checks);return 0;}
    catch(const std::exception& e){_mm_setcsr(saved);std::printf("{\"passed\":false,\"checks\":%u,\"error\":\"%s\"}\n",checks,e.what());return 1;}
}
