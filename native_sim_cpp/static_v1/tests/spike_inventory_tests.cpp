// Real BattleState,inventory_atoms,item_modifier_more_atoms and new bridges.
// Exterior seams: RuleItemView representation and rule_gems verbatim from
// host_methods (Source-function hashes bound by policy);unused heal-param sink.
// No generated leaf/virtual dispatch,full lifecycle or damage-scene claim.
#include "../runtime/battle_state.hpp"
#include "../runtime/numeric.hpp"
#include "../generator/services_ref.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <cstdio>
#include <memory>
#include <span>
#include <stdexcept>
#include <vector>
#include <xmmintrin.h>
using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool v,const char* why){++checks;if(!v)throw std::runtime_error(why);}
bool bits(F64 a,F64 b){return std::bit_cast<std::uint64_t>(a)==std::bit_cast<std::uint64_t>(b);}
struct Host {
    std::unique_ptr<battle::BattleState> owner=std::make_unique<battle::BattleState>();
    battle::BattleState& s=*owner;
    bool failed=false;
    enum class Domain{unsupported};
    struct RuleItemView {
        std::span<const EntityId> borrowed{};
        std::vector<EntityId> owned;
        bool owns=false;
        RuleItemView()=default;
        RuleItemView(std::span<const EntityId> values):borrowed(values){}
        std::size_t size() const {return owns?owned.size():borrowed.size();}
        EntityId operator[](std::size_t index) const {return owns?owned[index]:borrowed[index];}
    };
    Host(){
        check(s.reset(8),"real8-item storage");s.item_count=8;
        s.rng.core=RngStream::seeded(42);s.rng.math=RngStream::seeded(99);
        for(EntityId id=2;id<10;++id){auto& i=s.item(id);i.id=id;i.side=id<6?0:1;i.placed=true;
            i.socket_count=0;std::fill_n(i.gems,8,no_entity);std::fill_n(i.buff_amplification,battle::kStackCount,0.0);}
        for(EntityId id:{EntityId{2},EntityId{3}})check(s.sides[0].inventory.push(id),"real top inventory");
        check(s.sides[1].inventory.push(6),"other-side inventory");
        s.item(2).socket_count=3;s.item(2).gems[0]=4;s.item(2).gems[2]=5;
        s.item(4).placed=s.item(5).placed=false; // attached Gems keep Null inventory
        s.item(6).socket_count=1;s.item(6).gems[0]=7;s.item(7).placed=false;
    }
    void stop(Domain,unsigned){failed=true;}
    template<class Function> void rule_gems(EntityId self,Function fn) {
        const auto& i=s.item(self);EntityId selected[8];std::uint8_t count=0;
        for(std::uint8_t slot=0;slot<i.socket_count;++slot)
            if(i.gems[slot]!=no_entity)selected[count++]=i.gems[slot];
        // getGemsNoNull creates a distinct snapshot before the first callback.
        for(std::uint8_t n=0;n<count;++n)fn(selected[n]);
    }
    template<catalog::ParamGroup> void modify_param(EntityId,F64){
        throw std::runtime_error("unused heal bridge was entered");
    }
#include "../generator/inventory_atoms.inc"
#include "../generator/item_modifier_more_atoms.inc"
#include "../generator/spike_inventory_atoms.inc"
};
bool same_rng(const RngStream& a,const RngStream& b){return a.pcg.state==b.pcg.state&&a.pcg.inc==b.pcg.inc&&a.current_seed==b.current_seed&&a.inc==b.inc&&a.randomized_flag==b.randomized_flag;}
// Matching opaque call boundaries;do not contrast an inlined dead result with
// an artificially volatile reference. Every arithmetic result here is live.
template<class N> [[gnu::noinline,gnu::noclone]] void spike_actual(Host& h,EntityId target,N amount){h.rule_thorn_spike_crit(target,amount);}
template<class N> [[gnu::noinline,gnu::noclone]] void spike_reference(Host& h,EntityId target,N amount){
    if(target==no_entity)return;
    const F64 before=h.s.characters[target].spike_source.crit_chance;
    h.s.characters[target].spike_source.crit_chance=before+static_cast<F64>(amount);
}
[[gnu::noinline,gnu::noclone]] void counter_actual(Host& h,F64 chance,I64 count){
    static_assert(std::is_same_v<decltype(numeric::mul(chance,count)),F64>);
    h.rule_thorn_spike_crit(0,numeric::mul(chance,count));
}
[[gnu::noinline,gnu::noclone]] void counter_reference(Host& h,F64 chance,I64 count){
    const F64 product=chance*static_cast<F64>(count);
    h.s.characters[0].spike_source.crit_chance=h.s.characters[0].spike_source.crit_chance+product;
}
[[gnu::noinline,gnu::noclone]] void inventory_actual(Host& h,InventoryRef inv,F64 amount){h.rule_solaris_inventory_amp(inv,I64{107},amount);}
[[gnu::noinline,gnu::noclone]] F64 add_reference(F64 before,F64 amount){return before+amount;}
template<class N> void spike_case(unsigned csr,EntityId target,F64 before,N amount){
    Host a,b;a.s.characters[0].spike_source.crit_chance=b.s.characters[0].spike_source.crit_chance=before;
    a.s.characters[1].spike_source.crit_chance=b.s.characters[1].spike_source.crit_chance=-3.0;
    const auto core=a.s.rng.core,math=a.s.rng.math;
    _mm_setcsr(csr);spike_actual(a,target,amount);const auto acsr=_mm_getcsr();
    _mm_setcsr(csr);spike_reference(b,target,amount);const auto bcsr=_mm_getcsr();
    check(acsr==bcsr,"spike fullCSR against live Source scalar addition");
    for(unsigned side=0;side<2;++side)check(bits(a.s.characters[side].spike_source.crit_chance,b.s.characters[side].spike_source.crit_chance),"actual target/live Float field");
    check(same_rng(a.s.rng.core,core)&&same_rng(a.s.rng.math,math),"spike no RNG");
}
void matrix(unsigned saved){
    for(unsigned mode=0;mode<16;++mode){
        const unsigned csr=(saved&~(0x6000u|0x8040u|0x3fu))|((mode&3u)<<13)|((mode&4u)?0x8000u:0)|((mode&8u)?0x40u:0);
        for(EntityId target:{EntityId{0},EntityId{1},no_entity})for(F64 before:{0.0,0x1p53,0x1p-1022}){
            spike_case(csr,target,before,F64{0.35});spike_case(csr,target,before,I64{9007199254740993LL});
            spike_case(csr,target,before,true);spike_case(csr,target,before,F64{0x1p-1074});
        }
        {
            Host a,b;
            a.s.characters[0].spike_source.crit_chance=b.s.characters[0].spike_source.crit_chance=0.1;
            _mm_setcsr(csr);counter_actual(a,F64{0.35},I64{3});const auto actual=_mm_getcsr();
            _mm_setcsr(csr);counter_reference(b,F64{0.35},I64{3});const auto reference=_mm_getcsr();
            check(actual==reference&&bits(a.s.characters[0].spike_source.crit_chance,b.s.characters[0].spike_source.crit_chance),
                "actual Floatchance times Intcounter before live Float addition");
        }
        for(F64 amount:{1.0,0.35,0x1p-1074}){
            Host h;check(h.s.sides[0].inventory.push(2),"duplicate representation preserved");
            for(EntityId id=2;id<10;++id)h.s.item(id).buff_amplification[7]=0x1p53;
            const auto core=h.s.rng.core,math=h.s.rng.math;
            _mm_setcsr(csr);inventory_actual(h,InventoryRef{0},amount);const auto actual=_mm_getcsr();
            // Explicit Source snapshot for fixture:tops2,3,2 then2's4,5,
            // then3'snone then2's4,5. Sequentialadds,not multiply-by-count.
            const std::array<EntityId,7> order{{2,3,2,4,5,4,5}};
            std::array<F64,8> expected;expected.fill(0x1p53);
            _mm_setcsr(csr);for(auto id:order)expected[id-2]=add_reference(expected[id-2],amount);const auto reference=_mm_getcsr();
            check(actual==reference,"inventory original sequential Float updates fullCSR");
            for(EntityId id=2;id<10;++id)check(bits(h.s.item(id).buff_amplification[7],expected[id-2]),"real top/Gem/live slot and other-side isolation");
            check(same_rng(h.s.rng.core,core)&&same_rng(h.s.rng.math,math)&&!h.failed,"inventory no RNG/status errors");
        }
    }
    _mm_setcsr(saved);
}
void snapshot_and_null(unsigned saved){
    Host h;auto old=h.rule_inventory_items_and_gems(InventoryRef{0});
    auto fresh=h.rule_inventory_items_and_gems(InventoryRef{0});
    check(old.owns&&fresh.owns&&old.owned.data()!=fresh.owned.data(),"fresh distinct owning snapshots");
    const std::array<EntityId,4> expected{{2,3,4,5}};
    check(old.size()==expected.size(),"all tops before filtered Gems");
    for(std::size_t n=0;n<old.size();++n)check(old[n]==expected[n],"snapshot order");
    auto* const data=old.owned.data();h.s.sides[0].inventory.clear();h.s.item(2).gems[0]=8;
    check(old.owned.data()==data&&old[2]==4,"same captured storage/old Gem membership survives mutation");
    h.s.item(old[2]).buff_amplification[7]=3.0;
    h.rule_item_single_amplification(old[2],I64{107},F64{2.0});
    check(h.s.item(4).buff_amplification[7]==5.0,"old capture still targets live item field");
    h.rule_solaris_inventory_amp(InventoryRef{0},107,8.0);
    check(h.s.item(4).buff_amplification[7]==5.0,"fresh empty inventory has no writes");
    _mm_setcsr(saved&~0x3fu);h.rule_solaris_inventory_amp(InventoryRef{-1},107,0x1p-1074);const auto csr=_mm_getcsr();
    check(csr==(saved&~0x3fu)&&!h.failed,"Null inventory skips getter and FP/no false failure");
    auto side=h.rule_item_inventory(4);check(side.side<0,"attached Gem actual Null inventory");
    h.rule_solaris_inventory_amp(side,107,1.0);check(!h.failed,"Gem Null receiver void no-op");
    check(h.s.sides[1].inventory.size()==1,"other side inventory untouched");
    h.rule_solaris_inventory_amp(InventoryRef{1},107,2.0);
    check(h.s.item(6).buff_amplification[7]==2.0&&h.s.item(7).buff_amplification[7]==2.0,"opponent tops/Gems use their inventory");
    // Fresh header on a later query sees new membership;old captured prefix stays.
    check(h.s.sides[0].inventory.push(2),"reprepare top");auto next=h.rule_inventory_items_and_gems(InventoryRef{0});
    check(next.size()==3&&next[1]==8&&old[2]==4,"later query fresh versus old capture");
}
}
int main(){const auto saved=_mm_getcsr();try{matrix(saved);snapshot_and_null(saved);_mm_setcsr(saved);
    std::printf("{\"passed\":true,\"checks\":%u,\"mxcsr_modes\":16,\"scope\":\"real state/inventory/single-amplification+bridges;Host exterior,no generated leaf/scene\"}\n",checks);return 0;
}catch(const std::exception& e){_mm_setcsr(saved);std::fprintf(stderr,"%s\n",e.what());return 1;}}
