// True IntArray Store,Math/Core RNG,most-selection/nullable-choice helpers and
// real Buff/EventStore/live Bus chain. Reuse existing peripheral fixture.
// No Cupcake leaf algorithm is implemented here;normal Compiler/whole CABI
// callback acceptance is a separate Root obligation.
#pragma push_macro("main")
#undef main
#define main cupcake_unused_priority_component_main
#include "priority_steal_tests.cpp"
#undef main
#pragma pop_macro("main")
#include "../generator/typed_arrays.hpp"
#include "../generator/context_ref.hpp"
#include "../generator/services_ref.hpp"
#include "../generator/nullable_i64.hpp"
#include "../runtime/numeric_value.hpp"
#include <bit>
#include <span>
#include <utility>

namespace {
struct CupcakeHost:Host {
    arrays::Store<I64> generated_int_arrays;
    arrays::IntArray rule_int_array_empty() {
        auto v=generated_int_arrays.make_empty();check(bool(v),"real fresh header");return v.value;
    }
    arrays::IntArray rule_array_copy_int_view(I64EnumView view) {
        auto v=generated_int_arrays.make(std::span<const I64>(view.values,view.count));
        check(bool(v),"real enum prefix copy");return v.value;
    }
    void rule_array_status(arrays::Status status){check(status==arrays::Status::ok,"real Array status");}
    void rule_array_append(arrays::IntArray values,I64 value){rule_array_status(arrays::append(values,value));}
    void rule_array_clear(arrays::IntArray values){rule_array_status(arrays::clear(values));}
    I64 rule_core_rng_randi_range(CoreRngRef,I64 first,I64 last){return integer(first,last);}
#include "../generator/array_random_atoms.inc"
#include "../generator/stack_selection_more_atoms.inc"
#include "../generator/array_choice_atoms.inc"
#include "../generator/character_tail_atoms.inc"
#include "../generator/cupcake_source_atoms.inc"
};

std::vector<I64> prefix(arrays::IntArray value) {
    if(value.is_null())return {};
    return {value.node->slots.begin(),value.node->slots.begin()+value.node->length};
}
bool same_stream(const RngStream& a,const RngStream& b) {
    return a.pcg.state==b.pcg.state&&a.pcg.inc==b.pcg.inc&&a.current_seed==b.current_seed&&
           a.inc==b.inc&&a.randomized_flag==b.randomized_flag;
}
void most_and_fresh_lifetime() {
    CupcakeHost h;h.labels=false;
    auto zero=h.rule_get_most_stacks_enum(0,scalar_views::buffs());
    auto another=h.rule_get_most_stacks_enum(0,scalar_views::buffs());
    check(prefix(zero)==std::vector<I64>({101,102,103,104,105,106,107}),"max0 preserves ordered seven zeros");
    check(!zero.same_storage(another),"two invocations have distinct fresh result headers");
    for(int t=101;t<=107;++t)h.seed(0,t,-1);
    auto negative=h.rule_get_most_stacks_enum(0,scalar_views::buffs());
    auto null_target=h.rule_get_most_stacks_enum(no_entity,scalar_views::buffs());
    check(!negative.is_null()&&prefix(negative).empty(),"all negative does not beat Int0");
    check(!null_target.is_null()&&prefix(null_target).empty(),"Null counts produce real fresh empty");
    h.seed(0,102,7);h.seed(0,106,7);h.seed(0,104,3);
    auto tied=h.rule_get_most_stacks_enum(0,scalar_views::buffs());
    check(prefix(tied)==std::vector<I64>({102,106}),"greatest positive ties in first Source key order");
    const auto cap=arrays::capture(zero).value;const auto old=prefix(zero);
    for(unsigned n=0;n<64;++n)(void)h.rule_get_most_stacks_enum(0,scalar_views::buffs());
    check(prefix(zero)==old&&cap.length==7&&arrays::captured_at_assume_in_range(cap,6)==107,"nested allocations preserve outer header/capture");
    h.rule_array_clear(zero);h.rule_array_append(zero,111);
    check(cap.length==7&&arrays::captured_at_assume_in_range(cap,0)==111&&arrays::captured_at_assume_in_range(cap,6)==107,"captured length/live slot/retained old physical tail");
}
void exact_math_shuffle_and_flags() {
    const unsigned saved=_mm_getcsr();
    for(unsigned mode=0;mode<16;++mode)for(unsigned sticky:{0u,5u})for(unsigned n:{0u,1u,2u,7u}) {
        CupcakeHost h;auto a=h.rule_int_array_empty();for(unsigned i=0;i<n;++i)h.rule_array_append(a,I64(101+i));
        auto alias=a;auto expected=prefix(a);auto ref=h.s.rng.math;const auto core=h.s.rng.core;
        // The frozen shuffle_array reverse Fisher-Yates integer body,normal
        // observable output. No synthetic flags/volatile FP work are added.
        for(std::uint32_t i=n;i>1;--i){const auto j=ref.randi()%i;std::swap(expected[i-1],expected[j]);}
        const auto input=0x1f80u|((mode&3u)<<13)|((mode&4u)?0x8000u:0u)|((mode&8u)?0x40u:0u)|sticky;
        _mm_setcsr(input);h.rule_cupcake_shuffle(CoreRngRef{},a);const auto actual_csr=_mm_getcsr();
        check(prefix(a)==expected&&alias.same_storage(a)&&prefix(alias)==expected,"Math order mutates original header and aliases");
        check(same_stream(h.s.rng.math,ref)&&same_stream(h.s.rng.core,core),"full Math state exact and Core state unchanged");
        check(actual_csr==input,"integer shuffle preserves all16 modes and sticky FP bits");
    }
    _mm_setcsr(saved);
}
void empty_singleton_choice_and_null_key_give() {
    CupcakeHost h;h.labels=false;auto empty=h.rule_int_array_empty();
    auto ref=h.s.rng.core;I64 unused=0;check(ref.randi_range(0,-1,unused),"reference real empty Core bound draw");
    const auto absent=h.rule_util_random_i64_choice(CoreUtilRef{},empty);
    check(!absent.present&&same_stream(ref,h.s.rng.core),"empty still exact Core draw then Null index");
    const auto events_before=h.event.events.count;const auto math_before=h.s.rng.math;
    check(h.rule_cupcake_give_choice(2,0,absent,3)==no_event,"Null key traverses existing give chain");
    check(h.event.events.count==events_before&&same_stream(h.s.rng.math,math_before),"Null missing Buff emits no label or event");
    auto one=h.rule_int_array_empty();h.rule_array_append(one,104);ref=h.s.rng.core;
    check(ref.randi_range(0,0,unused),"reference singleton draw");
    auto selected=h.rule_util_random_i64_choice(CoreUtilRef{},one);
    check(selected.present&&selected.value==104&&same_stream(ref,h.s.rng.core),"singleton is not a no-draw shortcut");
    const auto gain=h.rule_cupcake_give_choice(2,0,selected,2);
    check(gain!=no_event&&h.event.events.get(gain)->integer==2&&h.event.events.get(gain)->parent==no_event,"real positive give/default Null parent");
    check(h.rule_cupcake_give_choice(2,0,selected,0)==no_event&&h.rule_cupcake_give_choice(2,0,selected,-2)==no_event,"raw nonpositive amount guard kept");
}
void real_loss_callbacks_and_postloss_selection() {
    CupcakeHost h;h.labels=false;h.seed(1,101,8);h.seed(1,102,8);
    const auto before=h.rule_get_most_stacks_enum(1,scalar_views::buffs());
    h.listener=[&](const EventArgs&){h.seed(1,102,1);h.seed(1,107,9);};
    const auto loss=h.rule_character_lose_buff_tail(1,101,3,2);
    check(loss!=no_event&&h.event.events.get(loss)->integer==-3&&h.event.events.get(loss)->parent==no_event,"real open loss/default parent");
    check(h.buff(1,102).amount==1&&h.callbacks>0,"synchronous listener changes later live bucket");
    const auto after=h.rule_get_most_stacks_enum(1,scalar_views::buffs());
    check(prefix(before)==std::vector<I64>({101,102})&&prefix(after)==std::vector<I64>({107}),"old private snapshot stable while post-loss fresh maximum observes callback");
    const auto count=h.event.events.count;
    (void)h.rule_character_lose_buff_tail(1,101,0,2);
    check(h.event.events.count==count,"loss0 is evaluated,not an invented event");
    // Negative request and buffsLeft bookkeeping remain ordinary Source;this
    // component does not mirror the whole leaf or assert an artificial clamp.
}
}
int main(){const auto csr=_mm_getcsr();try{
    most_and_fresh_lifetime();exact_math_shuffle_and_flags();
    empty_singleton_choice_and_null_key_give();real_loss_callbacks_and_postloss_selection();
    _mm_setcsr(csr);std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"real arrays/Math shuffle/most/choice/Buff Bus;not generated whole114\"}\n",checks);return 0;
}catch(const std::exception& e){_mm_setcsr(csr);std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,e.what());return 1;}}
