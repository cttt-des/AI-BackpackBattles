// Actual getter/view and unchanged CppEmitter for_view transport.
// Mechanism scope only;not Session/whole leaves or generic Array identity.
#include "../runtime/battle_state.hpp"
#include "../generator/services_ref.hpp"
#include <span>
#include <vector>
#include <cstdio>
#include <cstdlib>
#include <new>
#include <stdexcept>
#include <immintrin.h>
static std::size_t allocation_calls=0;
void* operator new(std::size_t n) {
    ++allocation_calls;if(auto* p=std::malloc(n?n:1))return p;throw std::bad_alloc();
}
void operator delete(void* p) noexcept {std::free(p);}
void operator delete(void* p,std::size_t) noexcept {std::free(p);}
namespace {
using namespace static_v1;
using battle::EntityId;
unsigned checks=0;
void check(bool b,const char* msg){++checks;if(!b)throw std::runtime_error(msg);}
struct Host {
    enum class Domain {unsupported};
    battle::BattleState s;
    std::vector<EntityId> seen;
    unsigned error=0;
    bool change_after_first=false;
    Host() {
        check(s.reset(4),"actual battle/owned item storage");s.item_count=4;
        check(s.sides[0].inventory.reserve(128)&&s.sides[1].inventory.reserve(128),"real backing pre-reservation");
        check(s.sides[0].inventory.push(2)&&s.sides[0].inventory.push(3)&&s.sides[0].inventory.push(2),"side0 order/duplicates");
        check(s.sides[1].inventory.push(4)&&s.sides[1].inventory.push(5),"side1 backing");
        seen.reserve(128);
    }
    void stop(Domain,unsigned value){error=value;}
// BEGIN ITEM_VIEW
struct RuleItemView {
    std::span<const EntityId> borrowed{};
    std::vector<EntityId> owned;
    bool owns=false;
    RuleItemView()=default;
    RuleItemView(std::span<const EntityId> values):borrowed(values){}
    std::size_t size() const { return owns?owned.size():borrowed.size(); }
    EntityId operator[](std::size_t index) const { return owns?owned[index]:borrowed[index]; }
}
// END ITEM_VIEW
;
// BEGIN ORDINARY_GETTER
RuleItemView rule_inventory_items(InventoryRef inventory) {
    if(inventory.side<0) {stop(Domain::unsupported,750);return {};}
    const auto& items=s.sides[std::size_t(inventory.side)].inventory;
    return RuleItemView(std::span<const EntityId>(items.values,items.count));
}
// END ORDINARY_GETTER
#include "../generator/inventory_iteration_atoms.inc"
    void observe(EntityId item) {
        seen.push_back(item);
        if(change_after_first&&seen.size()==1) {
            // Transport stress only,not arbitrary business-callback or
            // reallocation equivalence. No reallocation here.
            s.sides[0].inventory.values[1]=5;s.sides[0].inventory.count=1;
        }
    }
    void emitted_loop(InventoryRef v_inventory) {
        auto& h=*this;
// BEGIN GENERATED_FOR_VIEW
        const static_v1::InventoryRef t1 = v_inventory;
        const typename Host::RuleItemView t2 = h.rule_inventory_iteration_items(t1);
        const std::size_t t3 = t2.size();
        for (std::size_t t4 = 0; t4 < t3; ++t4) {
            EntityId v_item = t2[t4];
            const EntityId t5 = v_item;
            h.observe(t5);
        }
// END GENERATED_FOR_VIEW
    }
};
void zero_allocation_same_span_ordinary_unchanged() {
    Host h;
    for(I64 side:{I64{-1},I64{0},I64{1}}) {
        const auto count=allocation_calls;
        const auto view=h.rule_inventory_iteration_items(InventoryRef{side});
        check(allocation_calls==count,"getter creates no header/allocation");
        check(!view.owns&&view.owned.empty()&&view.owned.capacity()==0,"borrowed/default view,no owned copy");
        if(side<0)check(view.size()==0&&view.borrowed.data()==nullptr&&h.error==0,"Null is zero iterations without stop");
        else {
            const auto old=h.rule_inventory_items(InventoryRef{side});
            const auto& list=h.s.sides[std::size_t(side)].inventory;
            check(view.borrowed.data()==list.values&&view.size()==list.count&&
              view.borrowed.data()==old.borrowed.data()&&view.size()==old.size(),"same ordinary span");
            for(std::size_t n=0;n<view.size();++n)check(view[n]==old[n],"side/order/duplicates unchanged");
        }
    }
    check(h.rule_inventory_items(InventoryRef{-1}).size()==0&&h.error==750,"ordinary Null still stop750");
}
void actual_emitted_capture_live_slots_and_fresh_second_view() {
    Host h;h.emitted_loop(InventoryRef{-1});
    check(h.seen.empty()&&h.error==0,"Null yields zero body calls");
    h.emitted_loop(InventoryRef{1});check(h.seen==std::vector<EntityId>({4,5}),"side1 identity/order");
    h.seen.clear();h.change_after_first=true;h.emitted_loop(InventoryRef{0});
    check(h.seen==std::vector<EntityId>({2,5,2}),"captured original bound;future slots live");
    h.seen.clear();h.change_after_first=false;
    h.emitted_loop(InventoryRef{0});
    check(h.seen==std::vector<EntityId>({2}),"second sequence captures current extent after intervening work");
    h.s.sides[0].inventory.clear();h.seen.clear();
    for(unsigned n=0;n<100;++n)check(h.s.sides[0].inventory.push(EntityId(2+n%4)),"actual >64 transport");
    h.emitted_loop(InventoryRef{0});check(h.seen.size()==100,"no fixed64 truncation");
    for(unsigned n=0;n<100;++n)check(h.seen[n]==EntityId(2+n%4),"full order retained");
}
unsigned control(unsigned saved,unsigned mode) {
    return(saved&~(0x6000u|0x8000u|0x40u|0x3fu))|((mode&3u)<<13)|
      ((mode&4u)?0x8000u:0u)|((mode&8u)?0x40u:0u);
}
void no_FP_RNG_16_controls_and_sticky() {
    Host h;const auto saved=_mm_getcsr();
    const auto core=h.s.rng.core.get_state(),math=h.s.rng.math.get_state();
    for(unsigned mode=0;mode<16;++mode)for(I64 side:{I64{-1},I64{0},I64{1}})for(unsigned sticky:{0u,0x20u}) {
        const auto initial=control(saved,mode)|sticky;const auto count=allocation_calls;
        volatile I64 runtime_side=side;
        _mm_setcsr(initial);const auto view=h.rule_inventory_iteration_items(InventoryRef{runtime_side});const auto actual=_mm_getcsr();
        check(actual==initial,"complete CSR retained in independent16 controls plus sticky");
        check(allocation_calls==count&&!view.owns,"no getter allocation in any control");
        check(h.s.rng.core.get_state()==core&&h.s.rng.math.get_state()==math,"no Core/Math draws");
    }
    _mm_setcsr(saved);
}
} // namespace
int main() {
    try {
        zero_allocation_same_span_ordinary_unchanged();actual_emitted_capture_live_slots_and_fresh_second_view();no_FP_RNG_16_controls_and_sticky();
        std::printf("{\"passed\":true,\"checks\":%u,\"mxcsr_modes\":16,\"scope\":\"private getter/view/emitted transport;not whole leaves or Array API\"}\n",checks);
        return 0;
    }catch(const std::exception& e){std::fprintf(stderr,"inventory_iteration: %s (checks=%u)\n",e.what(),checks);return 1;}
}

