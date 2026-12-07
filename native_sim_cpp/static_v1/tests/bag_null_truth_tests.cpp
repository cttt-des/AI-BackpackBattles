// Actual ItemArray Store/header behavior;Truth atom only,not shared Bag
// cache/actor/observer lifecycle acceptance. No Native simulator/DLL here.
#include "../generator/typed_arrays.hpp"
#include "../runtime/rng.hpp"
#include <array>
#include <bit>
#include <cstdio>
#include <stdexcept>
#include <xmmintrin.h>
using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool ok,const char* why){++checks;if(!ok)throw std::runtime_error(why);}
struct Host {
    arrays::Store<EntityId> store;
    arrays::ItemArray selected;
    unsigned getter_calls=0;
    RngStreams rng{RngStream::seeded(42),RngStream::seeded(49)};
    arrays::ItemArray getter(){++getter_calls;return selected;}
    // No Float/RNG/state/event/cache API exists for this truth-only helper.
#include "../generator/bag_null_truth_atoms.inc"
};
void null_empty_nonempty_alias_and_one_getter(){
    Host h;
    const auto core=h.rng.core.get_state(),math=h.rng.math.get_state();
    check(!h.rule_bag_null_empty_truth({}),"Null.empty truth remains false,not ArrayEmpty true");
    unsigned entered=0;if(!h.rule_bag_null_empty_truth({}))++entered;
    check(entered==1,"original not of Null.empty truth enters true branch");
    const auto empty=h.store.make_empty();check(bool(empty),"real ArrayEmpty allocation");
    h.selected=empty.value;
    check(h.rule_bag_null_empty_truth(h.getter())&&h.getter_calls==1,"empty projection evaluates its getter argument exactly once");
    if(!h.rule_bag_null_empty_truth(empty.value))++entered;
    check(entered==1,"real empty skips original not branch");
    auto alias=empty.value;check(alias.same_storage(empty.value),"same real header alias");
    check(arrays::append(alias,EntityId{2})==arrays::Status::ok,"mutate real header through alias");
    check(!h.rule_bag_null_empty_truth(empty.value)&&!h.rule_bag_null_empty_truth(h.getter()),"both current aliases see nonempty truthfalse");
    if(!h.rule_bag_null_empty_truth(empty.value))++entered;
    check(entered==2,"nonempty keeps original not branch true");
    check(h.getter_calls==2&&empty.value.node->length==1&&empty.value.node->slots[0]==2,"projection never mutates contents or duplicates lookup");
    check(arrays::clear(alias)==arrays::Status::ok&&h.rule_bag_null_empty_truth(empty.value),"live clear changes truth without replacing header");
    h.selected={};check(!h.rule_bag_null_empty_truth(h.getter())&&h.getter_calls==3,"Null getter result is consumed once");
    check(h.store.active_arrays()==1,"projection allocates no result Array or hidden storage");
    check(h.rng.core.get_state()==core&&h.rng.math.get_state()==math,"real Core and Math streams remain exact");
}
void no_fp_under_all_controls_and_sticky_flags(){
    Host h;const auto a=h.store.make_empty(),b=h.store.make(std::array<EntityId,1>{7});
    check(bool(a)&&bool(b),"real empty/nonempty headers");
    const unsigned saved=_mm_getcsr();
    for(unsigned rounding=0;rounding<4;++rounding)for(unsigned ftz=0;ftz<2;++ftz)for(unsigned daz=0;daz<2;++daz){
        const unsigned input=((saved|0x1f80u)&~(0x6000u|0x8040u|0x3fu))|(rounding<<13)|(ftz<<15)|(daz<<6)|0x21u;
        _mm_setcsr(input);
        const bool null=h.rule_bag_null_empty_truth({});
        const bool empty=h.rule_bag_null_empty_truth(a.value);
        const bool nonempty=h.rule_bag_null_empty_truth(b.value);
        const unsigned after=_mm_getcsr();_mm_setcsr(saved);
        check(!null&&empty&&!nonempty,"Null/empty/nonempty Truth across all16control modes");
        check(after==input,"no FP operation and exact complete sticky/control preservation");
    }
    _mm_setcsr(saved);
}
}
int main(){const auto saved=_mm_getcsr();try{
    null_empty_nonempty_alias_and_one_getter();no_fp_under_all_controls_and_sticky_flags();_mm_setcsr(saved);
    std::printf("{\"passed\":true,\"checks\":%u,\"mxcsr_modes\":16,\"scope\":\"real ItemArray header and exact nullable-empty Truth atom only;no RNG API and no whole Bag actor/Native acceptance\"}\n",checks);return 0;
}catch(const std::exception& e){_mm_setcsr(saved);std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,e.what());return 1;}}
