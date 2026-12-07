// Only private24B dictionary/nullable amount glue,using actual shared array,
// selection,Core RNG,Buff/EventStore/live Bus engines. No whole Wand body.
#define main wand_unused_cupcake_component_main
#include "cupcake_source_tests.cpp"
#undef main
#include "../generator/wand_source_types.hpp"
#include <limits>
namespace {
struct WandHost:CupcakeHost {
#include "../generator/wand_source_atoms.inc"
};
void wand_int_storage_and_Null() {
    const auto saved=_mm_getcsr();
    volatile I64 run_mana=(I64{1}<<54)+1,run_lucky=std::numeric_limits<I64>::min(),run_regen=std::numeric_limits<I64>::max();
    for(unsigned mode=0;mode<16;++mode)for(unsigned sticky:{0u,5u,0x20u}) {
        WandHost h;const auto input=0x1f80u|((mode&3u)<<13)|((mode&4u)?0x8000u:0u)|((mode&8u)?0x40u:0u)|sticky;
        _mm_setcsr(input);
        const auto values=h.rule_wand_buffs(run_mana,run_lucky,run_regen);
        const auto a=h.rule_wand_buff_at(values,I64Choice::some(105));
        const auto b=h.rule_wand_buff_at(values,I64Choice::some(101));
        const auto c=h.rule_wand_buff_at(values,I64Choice::some(102));
        const auto missing=h.rule_wand_buff_at(values,I64Choice::none());
        const auto foreign=h.rule_wand_buff_at(values,I64Choice::some(0));
        const auto actual=_mm_getcsr();
        check(actual==input,"private integer copies/lookups preserve16 independent CSR modes and sticky bits");
        check(sizeof(values)==24&&a.present&&a.value==run_mana&&b.present&&b.value==run_lucky&&c.present&&c.value==run_regen,"all three actual Int values preserved without Float conversion");
        check(!missing.present&&!foreign.present,"SourceNull/missing key stays absent amount,not Int0");
        const auto keys=h.rule_wand_keys(values);
        check(keys.count==3&&keys[0]==105&&keys[1]==101&&keys[2]==102,"original Mana Lucky Regeneration key insertion order");
    }
    _mm_setcsr(saved);
}
void wand_real_selection_and_parent() {
    WandHost h;h.labels=false;const auto values=h.rule_wand_buffs(4,3,3);
    const auto zero=h.rule_get_most_stacks_enum(0,h.rule_wand_keys(values));
    check(prefix(zero)==std::vector<I64>({105,101,102}),"shared maxInt0 keeps exact three zero ties");
    auto ref=h.s.rng.core;I64 index=0;check(ref.randi_range(0,2,index),"real reference pick draw");
    const auto choice=h.rule_util_random_i64_choice(CoreUtilRef{},zero);
    check(choice.present&&choice.value==prefix(zero)[static_cast<std::size_t>(index)]&&same_stream(ref,h.s.rng.core),"actual shared random draw and postdraw array index unchanged");
    const auto amount=h.rule_wand_buff_at(values,choice);check(amount.present,"present exactkey yields trueIntamount");
    const auto parent=h.event.events.create(0,99,events::Origin::none());
    const auto gained=h.rule_wand_give(2,0,choice,amount,parent);
    check(gained!=no_event&&h.event.events.get(gained)->integer==amount.value&&h.event.events.get(gained)->parent==parent,"existing actual gain chain keeps Intamount and original health-event parent");
    check(h.callbacks>0,"existing synchronous gain listeners remain open");
}
void wand_all_negative_and_missing_amount() {
    const auto saved=_mm_getcsr();
    for(unsigned mode=0;mode<16;++mode)for(unsigned sticky:{0u,5u,0x20u}) {
        WandHost h;h.seed(0,105,-1);h.seed(0,101,-2);h.seed(0,102,-3);
        const auto values=h.rule_wand_buffs(4,3,3);
        const auto candidates=h.rule_get_most_stacks_enum(0,h.rule_wand_keys(values));
        check(!candidates.is_null()&&prefix(candidates).empty(),"negative inputs do not beat original maxInt0");
        auto ref=h.s.rng.core;I64 ignored=0;check(ref.randi_range(0,-1,ignored),"empty reference still draws");
        const auto key=h.rule_util_random_i64_choice(CoreUtilRef{},candidates);
        check(!key.present&&same_stream(ref,h.s.rng.core),"real empty pick retains draw and Null key");
        const auto amount=h.rule_wand_buff_at(values,key);check(!amount.present,"Null dictionary miss is Null amount");
        const auto count=h.event.events.count;const auto core=h.s.rng.core,math=h.s.rng.math;
        const auto input=0x1f80u|((mode&3u)<<13)|((mode&4u)?0x8000u:0u)|((mode&8u)?0x40u:0u)|sticky;
        _mm_setcsr(input);const auto result=h.rule_wand_give(2,0,key,amount,no_event);const auto csr=_mm_getcsr();
        check(result==no_event&&csr==input,"amountNull exits before Float multiply/round/gain in all16 CSR modes");
        check(count==h.event.events.count&&same_stream(core,h.s.rng.core)&&same_stream(math,h.s.rng.math),"missing amount produces no new event/draw/label");
        check(h.rule_wand_give(2,no_entity,key,amount,no_event)==no_event,"Null target does not manufacture amount0 or gain");
    }
    _mm_setcsr(saved);
}
}
int main(){const auto csr=_mm_getcsr();try {
    wand_int_storage_and_Null();wand_real_selection_and_parent();wand_all_negative_and_missing_amount();
    _mm_setcsr(csr);std::printf("{\"passed\":true,\"checks\":%u,\"mxcsr_modes\":16,\"scope\":\"private24B dict and nullableamount glue;real shared engines;not whole496\"}\n",checks);return 0;
}catch(const std::exception& e){_mm_setcsr(csr);std::fprintf(stderr,"%s\n",e.what());return 1;}}
