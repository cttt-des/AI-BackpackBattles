// Actual production atoms + actual ItemState/numeric/visual label/RNG.
// Mock boundary: virtual actor lookup and empty tooltip sink (recording spy).
// No leaf/whole-scene/DLL or generic arbitrary-key-domain claim.
#include "../runtime/battle_state.hpp"
#include "../runtime/visual_runtime.hpp"
#include "../runtime/numeric.hpp"
#include "../generator/scalar_views.hpp"
#include "../generator/services_ref.hpp"
#include <array>
#include <bit>
#include <cstdio>
#include <limits>
#include <memory>
#include <stdexcept>
#include <vector>
#include <xmmintrin.h>
using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool value,const char* why){++checks;if(!value)throw std::runtime_error(why);}
bool bits(F64 a,F64 b){return std::bit_cast<std::uint64_t>(a)==std::bit_cast<std::uint64_t>(b);}
bool same_rng(const RngStream& a,const RngStream& b){return a.pcg.state==b.pcg.state&&a.pcg.inc==b.pcg.inc&&a.current_seed==b.current_seed&&a.inc==b.inc&&a.randomized_flag==b.randomized_flag;}
struct Snapshot {I64 stat;EntityId actor;F64 removable,lo,hi;};
struct Host {
    std::unique_ptr<battle::BattleState> state=std::make_unique<battle::BattleState>();
    battle::BattleState& s=*state;
    std::unique_ptr<visual::Runtime> visual_state=std::make_unique<visual::Runtime>();
    visual::Runtime& visuals=*visual_state;
    bool retain_visual_rng=true;
    unsigned actors=0,labels=0;
    EntityId next_actor=0;
    std::vector<Snapshot> snapshots;
    Host(){
        check(s.reset(1),"real active prefix");s.item_count=1;
        auto& i=s.item(2);i.id=2;i.side=0;i.item_id=516;i.meta_index=516;
        s.time=1.0;s.rng.core=RngStream::seeded(42);s.rng.math=RngStream::seeded(99);
        visuals.initialize(true,false);
    }
    EntityId rule_character(EntityId){++actors;const auto result=next_actor;next_actor=result==0?1:0;return result;}
    // Mirrors the real services endpoint's sole business evaluation,with an
    // observer of each completed store. Actor results deliberately differ.
    void rule_log_snapshot_tooltip(CombatLogRef,EntityId id,I64 stat,bool default_player=true){
        const auto actor=default_player&&id!=no_entity?rule_character(id):no_entity;
        const auto& i=s.item(id);snapshots.push_back({stat,actor,i.removable_damage,i.bonus_min_damage,i.bonus_max_damage});
    }
    void checked_visual(visual::Status value){++labels;check(value==visual::Status::ok,"real visual label succeeded");}
#include "../generator/combat_tail_atoms.inc"
};
// Independent scalar Source sequence. Volatile forces original operations at
// runtime in the CSR matrix;expected results are not compile-time constants.
__attribute__((noinline,noipa))
void actual_purge_entry(Host& h,EntityId id,F64 amount){h.rule_combat_tail_purge_damage(id,amount);}
__attribute__((noinline,noipa))
void reference_purge(Host& h,EntityId id,F64 amount){
    if(id==no_entity)return;
    auto& i=h.s.item(id);
    volatile F64 a=amount,b=i.removable_damage;
    volatile F64 selected=a<b?a:b;
    const F64 p=selected;
    if(p>F64{0}){
        volatile F64 r=i.removable_damage-p;i.removable_damage=r;
        volatile F64 lo=i.bonus_min_damage-p;i.bonus_min_damage=lo;
        volatile F64 hi=i.bonus_max_damage-p;i.bonus_max_damage=hi;
        h.rule_log_snapshot_tooltip(CombatLogRef{},id,0,true);
        h.rule_log_snapshot_tooltip(CombatLogRef{},id,1,true);
        volatile F64 neg=-p;(void)neg;
        if(h.retain_visual_rng)h.checked_visual(h.visuals.item_label(h.s,id));
    }
}
__attribute__((noinline,noipa))
void actual_ranged_entry(Host& h,EntityId target,F64 amount){h.rule_combat_tail_ranged_factor(target,1,amount);}
__attribute__((noinline,noipa))
F64 reference_ranged_value(bool nonnull,F64 before,F64 amount){
    if(!nonnull)return before;
    volatile F64 a=before,b=amount;volatile F64 result=a+b;return result;
}
void equal(const Host& actual,const Host& reference){
    const auto& a=actual.s.item(2);const auto& b=reference.s.item(2);
    check(bits(a.removable_damage,b.removable_damage)&&bits(a.bonus_min_damage,b.bonus_min_damage)&&bits(a.bonus_max_damage,b.bonus_max_damage),"original3 Float stores");
    check(actual.actors==reference.actors&&actual.labels==reference.labels,"snapshot actor and label counts");
    check(actual.snapshots.size()==reference.snapshots.size(),"snapshot count");
    for(std::size_t n=0;n<actual.snapshots.size();++n){const auto& x=actual.snapshots[n];const auto& y=reference.snapshots[n];
        check(x.stat==y.stat&&x.actor==y.actor&&bits(x.removable,y.removable)&&bits(x.lo,y.lo)&&bits(x.hi,y.hi),"snapshot stat/live actor/order sees all completed writes");}
    check(same_rng(actual.s.rng.core,reference.s.rng.core)&&same_rng(actual.s.rng.math,reference.s.rng.math),"real full label RNG streams");
    for(unsigned n=0;n<5;++n)check(bits(a.buff_label_timestamps[n],b.buff_label_timestamps[n]),"real label slot mutation");
}
void purge_matrix(unsigned saved){
    const std::array<F64,8> amounts{{0.0,-0.0,-1.0,0.25,1.0,4.0,0x1p54,0x1p-1022}};
    const std::array<F64,5> removable{{0.0,-1.0,0.5,2.0,0x1p54}};
    for(unsigned mode=0;mode<16;++mode){
        const unsigned csr=(saved&~(0x6000u|0x8040u|0x3fu))|((mode&3u)<<13)|((mode&4u)?0x8000u:0)|((mode&8u)?0x40u:0);
        for(auto amount:amounts)for(auto rem:removable){
            volatile F64 run_amount=amount,run_removable=rem,run_lo=0x1p54,run_hi=-0.25;
            const F64 input_amount=run_amount;
            Host a,b;for(Host* h:{&a,&b}){auto& i=h->s.item(2);i.removable_damage=run_removable;i.bonus_min_damage=run_lo;i.bonus_max_damage=run_hi;}
            _mm_setcsr(csr);actual_purge_entry(a,2,input_amount);const auto acsr=_mm_getcsr();
            _mm_setcsr(csr);reference_purge(b,2,input_amount);const auto bcsr=_mm_getcsr();
            if(acsr!=bcsr) {
                const auto& ai=a.s.item(2);const auto& bi=b.s.item(2);
                std::fprintf(stderr,"purge_mxcsr_mismatch mode=%u amount=%016llx removable_in=%016llx initial=%08x actual=%08x reference=%08x xor=%08x actual_fields=%016llx,%016llx,%016llx reference_fields=%016llx,%016llx,%016llx actors=%u/%u labels=%u/%u\n",
                    mode,static_cast<unsigned long long>(std::bit_cast<std::uint64_t>(amount)),
                    static_cast<unsigned long long>(std::bit_cast<std::uint64_t>(rem)),csr,acsr,bcsr,acsr^bcsr,
                    static_cast<unsigned long long>(std::bit_cast<std::uint64_t>(ai.removable_damage)),
                    static_cast<unsigned long long>(std::bit_cast<std::uint64_t>(ai.bonus_min_damage)),
                    static_cast<unsigned long long>(std::bit_cast<std::uint64_t>(ai.bonus_max_damage)),
                    static_cast<unsigned long long>(std::bit_cast<std::uint64_t>(bi.removable_damage)),
                    static_cast<unsigned long long>(std::bit_cast<std::uint64_t>(bi.bonus_min_damage)),
                    static_cast<unsigned long long>(std::bit_cast<std::uint64_t>(bi.bonus_max_damage)),a.actors,b.actors,a.labels,b.labels);
            }
            _mm_setcsr(saved);equal(a,b);check(acsr==bcsr,"purge full MXCSR matches source scalar sequence in16 modes");
        }
    }
}
void live_repeat_null_and_label_gate(unsigned saved){
    Host a,b;for(Host* h:{&a,&b}){auto& i=h->s.item(2);i.removable_damage=3.0;i.bonus_min_damage=8.0;i.bonus_max_damage=11.0;}
    for(unsigned n=0;n<4;++n){actual_purge_entry(a,2,1.0);reference_purge(b,2,1.0);equal(a,b);}
    check(a.actors==6&&a.labels==3,"only3 positive calls each perform2 virtual actor reads+1label");
    a.s.item(2).removable_damage=0.5;b.s.item(2).removable_damage=0.5;
    actual_purge_entry(a,2,1.0);reference_purge(b,2,1.0);equal(a,b);
    a.retain_visual_rng=b.retain_visual_rng=false;
    a.s.item(2).removable_damage=b.s.item(2).removable_damage=1.0;
    actual_purge_entry(a,2,1.0);reference_purge(b,2,1.0);equal(a,b);
    const auto old_rng=a.s.rng.core;const auto old_actors=a.actors;
    _mm_setcsr(saved&~0x3fu);actual_purge_entry(a,no_entity,0.1);const auto after=_mm_getcsr();
    check(after==(saved&~0x3fu)&&same_rng(a.s.rng.core,old_rng)&&a.actors==old_actors,"Null skips FP/actors/label/RNG after caller evaluation");
}
void ranged_matrix(unsigned saved){
    for(unsigned mode=0;mode<16;++mode){
        const unsigned csr=(saved&~(0x6000u|0x8040u|0x3fu))|((mode&3u)<<13)|((mode&4u)?0x8000u:0)|((mode&8u)?0x40u:0);
        for(EntityId target:{EntityId{0},EntityId{1},no_entity})for(F64 amount:{-0.35,0.35,0x1p-1022,1.0}){
            volatile F64 run_amount=amount,run_player=0x1p54,run_opponent=-0.25;
            const F64 input_amount=run_amount;
            Host h;h.s.characters[0].typed_damage_factors[1]=run_player;h.s.characters[1].typed_damage_factors[1]=run_opponent;
            const auto core=h.s.rng.core,math=h.s.rng.math;
            const F64 before=target==no_entity?0.0:h.s.characters[target].typed_damage_factors[1];
            _mm_setcsr(csr);actual_ranged_entry(h,target,input_amount);const auto actual=_mm_getcsr();
            _mm_setcsr(csr);const F64 expected=reference_ranged_value(target!=no_entity,before,input_amount);const auto reference=_mm_getcsr();
            if(actual!=reference)std::fprintf(stderr,"ranged_mxcsr_mismatch mode=%u target=%u before=%016llx amount=%016llx initial=%08x actual=%08x reference=%08x xor=%08x\n",
                mode,unsigned(target),static_cast<unsigned long long>(std::bit_cast<std::uint64_t>(before)),
                static_cast<unsigned long long>(std::bit_cast<std::uint64_t>(amount)),csr,actual,reference,actual^reference);
            _mm_setcsr(saved);check(actual==reference,"Ranged original Float add fullCSR");
            if(target!=no_entity)check(bits(h.s.characters[target].typed_damage_factors[1],expected),"Ranged actual target field");
            check(h.actors==0&&h.labels==0,"sealed snapshot loop adds no actor/UI/RNG mechanism work");
            check(same_rng(h.s.rng.core,core)&&same_rng(h.s.rng.math,math),"Ranged consumes neither real RNG stream");
        }
    }
}
}
int main(){const auto saved=_mm_getcsr();try{purge_matrix(saved);live_repeat_null_and_label_gate(saved);ranged_matrix(saved);_mm_setcsr(saved);
    std::printf("{\"passed\":true,\"checks\":%u,\"mxcsr_modes\":16,\"scope\":\"actual common atoms/state/numeric/label RNG;mock snapshot/actor exterior,not DLL or leaf\"}\n",checks);return 0;
}catch(const std::exception& e){_mm_setcsr(saved);std::fprintf(stderr,"%s\n",e.what());return 1;}}
