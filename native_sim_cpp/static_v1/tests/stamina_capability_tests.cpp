// Actual capability atoms + actual descriptor scalar primitive/catalog.
// Table exterior fixture supplies Core helper and Hogus's literal-true Source
// return. Production table is generated;this is not a whole421/dispatch proof.
#include "../runtime/battle_state.hpp"
#include "../runtime/numeric.hpp"
#include "../generator/descriptor_ref.hpp"
#include <array>
#include <bit>
#include <cstdio>
#include <memory>
#include <stdexcept>
#include <xmmintrin.h>
using namespace static_v1;
namespace static_v1::generated {
template<class H> bool fixture_base(H& h,EntityId id){++h.base_dispatch;return h.rule_stamina_base_capable(id);}
template<class H> bool fixture_hogus(H& h,EntityId){++h.hogus_dispatch;return true;}
template<class H> inline constexpr auto dispatch_canUseStamina=[] {
    std::array<bool(*)(H&,EntityId),catalog::kItemCount> result{};
    for(auto& value:result)value=&fixture_base<H>;
    result[225]=&fixture_hogus<H>;return result;
}();
}
namespace {
unsigned checks=0;
void check(bool value,const char* why){++checks;if(!value)throw std::runtime_error(why);}
bool same_rng(const RngStream& a,const RngStream& b){return a.pcg.state==b.pcg.state&&a.pcg.inc==b.pcg.inc&&a.current_seed==b.current_seed&&a.inc==b.inc&&a.randomized_flag==b.randomized_flag;}
struct Host {
    using Runtime=Host;
    enum class Domain{unsupported};
    std::unique_ptr<battle::BattleState> owner=std::make_unique<battle::BattleState>();
    battle::BattleState& s=*owner;
    DescriptorRef descriptor{516,true};
    unsigned base_dispatch=0,hogus_dispatch=0,descriptor_reads=0,errors=0;
    Host(){
        check(s.reset(1),"real active ItemState prefix");s.item_count=1;
        s.item(2).id=2;s.item(2).side=0;s.item(2).item_id=516;
        s.rng.core=RngStream::seeded(42);s.rng.math=RngStream::seeded(99);
    }
    DescriptorRef rule_item_descriptor(EntityId){++descriptor_reads;return descriptor;}
    void stop(Domain,unsigned){++errors;}
#include "../generator/descriptor_atoms.inc"
#include "../generator/stamina_capability_atoms.inc"
};
void cases(unsigned saved){
    for(unsigned mode=0;mode<16;++mode){
        const unsigned csr=(saved&~(0x6000u|0x8040u|0x3fu))|((mode&3u)<<13)|((mode&4u)?0x8000u:0)|((mode&8u)?0x40u:0);
        for(unsigned scenario=0;scenario<7;++scenario){
            Host h;
            EntityId target=2;bool expected=false;
            if(scenario==0){target=no_entity;}
            if(scenario==1){h.descriptor=no_descriptor;}
            if(scenario==2){h.descriptor={12,false};}
            if(scenario==3){h.descriptor={421,true};}
            if(scenario==4){h.descriptor={516,true};expected=catalog::kItems[516].stamina_cost>0.0;}
            if(scenario==5){h.s.item(2).item_id=225;h.descriptor={225,true};expected=true;}
            if(scenario==6){h.descriptor={516,true};h.s.item(2).stamina_factor=-1000.0;
                h.s.item(2).stat_display_override_mask=4;h.s.item(2).stat_display_overrides[2]=-100.0;
                expected=catalog::kItems[516].stamina_cost>0.0;}
            const auto core=h.s.rng.core,math=h.s.rng.math;
            _mm_setcsr(csr);const bool actual=h.rule_spell_stamina_truth(target);const auto after=_mm_getcsr();
            _mm_setcsr(saved);
            check(actual==expected,"whole Native-truth capability result uses rawdescriptor not modified cost");
            check(after==csr,"finite descriptor comparisons preserve fullCSR in16 modes");
            check(h.errors==0,"valid private descriptor forms do not fail");
            check(same_rng(h.s.rng.core,core)&&same_rng(h.s.rng.math,math),"capability consumes no RNG");
            if(scenario==0)check(h.base_dispatch==0&&h.hogus_dispatch==0&&h.descriptor_reads==0,"Nulltruth skips actual method and descriptor");
            else if(scenario==5)check(h.hogus_dispatch==1&&h.base_dispatch==0&&h.descriptor_reads==0,"Hogus true override bypasses base descriptor read");
            else check(h.base_dispatch==1&&h.hogus_dispatch==0&&h.descriptor_reads==1,"one virtual base call+one live descriptor read");
        }
    }
    Host h;h.descriptor={516,true};const bool first=h.rule_spell_stamina_truth(2);
    h.descriptor={421,true};const bool second=h.rule_spell_stamina_truth(2);
    check(first==(catalog::kItems[516].stamina_cost>0.0)&&second==(catalog::kItems[421].stamina_cost>0.0)&&h.descriptor_reads==2,
        "each query reads current descriptor identity rather than script or cached cost");
}
}
int main(){const auto saved=_mm_getcsr();try{cases(saved);_mm_setcsr(saved);
    std::printf("{\"passed\":true,\"checks\":%u,\"mxcsr_modes\":16,\"scope\":\"actual capability atoms/descriptor/catalog;fixture virtual table,not whole421 or loop\"}\n",checks);return 0;
}catch(const std::exception& e){_mm_setcsr(saved);std::fprintf(stderr,"%s\n",e.what());return 1;}}
