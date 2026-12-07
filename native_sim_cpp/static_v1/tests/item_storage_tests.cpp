#include "../runtime/battle_state.hpp"
#include <algorithm>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <type_traits>
#include <utility>

namespace {
using namespace static_v1;
unsigned checks=0;
void check(bool yes,const char* reason) {
    ++checks;if(!yes){std::fprintf(stderr,"item storage: %s\n",reason);std::abort();}
}
bool retained(const void* pointer,std::size_t length) {
    const auto* bytes=static_cast<const unsigned char*>(pointer);
    return std::all_of(bytes,bytes+length,[](unsigned char value){return value==0x5a;});
}
static_assert(!std::is_copy_constructible_v<battle::ItemList>);
static_assert(std::is_nothrow_move_constructible_v<battle::ItemList>);
static_assert(std::is_standard_layout_v<battle::ItemList>);
static_assert(!std::is_copy_constructible_v<battle::ItemState>);
static_assert(std::is_standard_layout_v<battle::ItemState>);
static_assert(noexcept(std::declval<battle::ItemList&>().reserve(1)));
static_assert(noexcept(std::declval<battle::ItemList&>().copy_active_from(std::declval<const battle::ItemList&>())));
static_assert(noexcept(std::declval<OwnedActiveStorage<battle::ItemState>&>().reserve(1)));
static_assert(noexcept(std::declval<OwnedActiveStorage<battle::ItemState>&>().reset(1)));

void growing_prefix_copy_move_and_empty() {
    battle::ItemList list;
    check(list.values==nullptr&&list.count==0&&list.begin()==list.end(),"fresh list has no allocated backing");
    check(list.reserve(130)&&list.capacity()==130,"reserve actual uninitialized list capacity");
    // Only trivial EntityId spare bytes are filled,never an owning header.
    std::memset(list.values,0x5a,list.capacity()*sizeof(EntityId));
    for(EntityId n=0;n<100;++n)check(list.push(n),"ItemList accepts more than64 entries");
    check(list.count==100&&list[64]==64&&list[99]==99,"actual prefix above old64 cap");
    check(retained(list.values+100,30*sizeof(EntityId)),"push leaves spare untouched");
    check(list.push_unique(99)&&list.count==100,"duplicate unique insertion keeps order/count");
    check(list.push_unique(777)&&list.count==101&&list[100]==777,"new unique entry appends");
    auto* kept=list.values;const auto cap=list.capacity();list.clear();
    check(list.count==0&&list.values==kept&&list.capacity()==cap,"clear retains backing");
    check(list.push(12)&&list.push(21),"reuse live prefix");
    battle::ItemList target;check(target.reserve(8),"deep copy destination");
    std::memset(target.values,0x5a,target.capacity()*sizeof(EntityId));
    check(target.copy_active_from(list)&&target.count==2&&target[0]==12&&target[1]==21,"explicit bool deep copy");
    check(target.values!=list.values&&retained(target.values+2,6*sizeof(EntityId)),"copy only live prefix;spare retained");
    target[0]=31;check(list[0]==12,"destination independent");
    check(target.copy_active_from(target)&&target[0]==31,"self copy unchanged");
    auto* old=list.values;battle::ItemList moved(std::move(list));
    check(moved.values==old&&moved.count==2&&moved[1]==21&&list.values==nullptr&&list.count==0,"move transfers raw pointer");
    target=std::move(moved);
    check(target.values==old&&target[0]==12&&moved.values==nullptr&&moved.capacity()==0,"move assignment transfers ownership");
    const auto before_count=target.count;old=target.values;
    check(!target.reserve(std::numeric_limits<std::size_t>::max())&&target.values==old&&target.count==before_count,"impossible reserve preserves old live prefix");
    battle::ItemList empty;
    check(target.copy_active_from(empty)&&target.count==0&&target.values==old,"empty copy retains allocation");
    check(target.copy_active_from(empty)&&target.count==0,"repeated empty copy");
}
void spatial_prefix_beyond_old_fixed_capacity() {
    battle::SpatialList cells;
    for(unsigned n=0;n<9000;++n)
        check(cells.push({{static_cast<std::int16_t>(n%128),static_cast<std::int16_t>(n/128)},EntityId{2}}),"SpatialList beyond8192");
    check(cells.count==9000&&cells[8999].entity==2,"ordered spatial prefix");
    battle::SpatialList copy;check(copy.copy_active_from(cells)&&copy.values!=cells.values,"independent spatial copy");
    auto* pointer=cells.values;const auto capacity=cells.capacity();cells.clear();
    check(cells.count==0&&cells.values==pointer&&cells.capacity()==capacity&&copy.count==9000,"spatial clear retains own storage");
}
void item_ctor_reuse_and_owner_move() {
    OwnedActiveStorage<battle::ItemState> items;
    check(items.reserve(4)&&items.constructed_size()==0,"outer reserve constructs no spare");
    // Touch ONLY uncreated timer-slot raw storage. Never memset a live owning
    // ItemState or any list pointer/header.
    for(std::size_t n=0;n<3;++n) {
        auto* bytes=reinterpret_cast<unsigned char*>(items.data()+n);
        std::memset(bytes+offsetof(battle::ItemState,timers),0x5a,sizeof(battle::ItemState::timers));
    }
    check(items.reset(2)&&items.constructed_size()==2,"construct actual prefix only");
    for(std::size_t n=0;n<2;++n) {
        const auto& item=items[n];
        check(item.timer_count==0&&!item.affected_cached&&!item.placed&&item.num_charges==0&&
              item.chance_rng.expected_wins==0.0&&item.damage_source.type_count==0,"scalar defaults remain zero");
        for(const auto& list:item.affected)check(list.count==0&&list.values==nullptr,"fresh affected list unallocated");
        check(item.inside_items.count==0&&item.affected_inside_items.count==0,"fresh inside lists empty");
        check(retained(item.timers,sizeof(item.timers)),"uncreated timers untouched");
        for(double value:item.stat_display_overrides)check(value==0.0,"stat defaults remain zero");
    }
    auto* spare=reinterpret_cast<unsigned char*>(items.data()+2);
    check(retained(spare+offsetof(battle::ItemState,timers),sizeof(battle::ItemState::timers)),"unconstructed outer spare untouched");
    for(EntityId n=0;n<100;++n)check(items[0].affected[0].push(n),"real affected list grows beyond64");
    check(items[1].inside_items.push(88),"inactive owner has independent allocation");
    auto* active_values=items[0].affected[0].values;auto* inactive_values=items[1].inside_items.values;
    items[0].bonus_damage_factor=12.0;items[0].stat_display_overrides[3]=4.0;
    check(items.reset(1)&&items.constructed_size()==2&&items[0].affected[0].values==active_values&&
          items[0].affected[0].count==0&&items[0].affected[0][99]==99&&items[0].bonus_damage_factor==0.0&&
          items[0].stat_display_overrides[3]==0.0,"reset live counts/scalars,retain list capacity/dead bytes");
    check(items.reset(3)&&items.constructed_size()==3&&items[1].inside_items.values==inactive_values&&items[1].inside_items.count==0,"regrow retained inactive owner resets without losing buffer");
    check(items[2].inside_items.values==nullptr&&retained(items[2].timers,sizeof(items[2].timers)),"new owner constructs header,not spare timers");
    check(items.reset(1),"shrink before outer grow");
    check(items[0].affected[0].push(34),"live payload before relocation");
    items[0].bonus_damage_factor=9.0;items[0].timer_count=1;
    items[0].timers[0]={2.0,3.0,true,false,true,2,7};
    active_values=items[0].affected[0].values;
    check(items.reserve(8)&&items.size()==1&&items.constructed_size()==1,"move only active;destroy old inactive owners");
    check(items[0].affected[0].values==active_values&&items[0].affected[0].count==1&&items[0].affected[0][0]==34&&
          items[0].bonus_damage_factor==9.0&&items[0].timer_count==1&&items[0].timers[0].time_left==2.0,"custom owner move keeps pointers/POD state");
    check(retained(items[0].timers+1,sizeof(items[0].timers)-sizeof(items[0].timers[0])),"dead timer representation copied without typed reads");
    check(items.reset(3)&&items.constructed_size()==3&&items[1].inside_items.values==nullptr&&items[2].inside_items.values==nullptr,"new replacement spare must be constructed again");
    auto* allocation=items.data();OwnedActiveStorage<battle::ItemState> moved(std::move(items));
    check(moved.data()==allocation&&moved.size()==3&&items.data()==nullptr&&items.constructed_size()==0,"outer move transfers counters/allocation");
    OwnedActiveStorage<battle::ItemState> assigned;check(assigned.reset(1),"owned move destination");
    assigned=std::move(moved);
    check(assigned.data()==allocation&&assigned[0].affected[0].values==active_values&&moved.data()==nullptr,"outer move assignment frees old owner exactly once");
    check(!assigned.reserve(std::numeric_limits<std::size_t>::max())&&assigned.data()==allocation&&assigned.size()==3,"outer impossible size preserves ownership");
    assigned.clear();check(assigned.size()==0&&assigned.constructed_size()==3,"clear retains constructed owners");
    assigned.release();check(assigned.data()==nullptr&&assigned.constructed_size()==0,"release destroys all retained owners");
}
struct OwnerProbe {
    static inline unsigned constructed=0,moved=0,destroyed=0;
    GrowingList<EntityId> list;
    OwnerProbe() noexcept{++constructed;}
    OwnerProbe(OwnerProbe&& other) noexcept:list(std::move(other.list)){++moved;}
    OwnerProbe(const OwnerProbe&)=delete;
    ~OwnerProbe(){++destroyed;}
    void reset_for_reuse() noexcept{list.clear();}
};
void owner_lifetime_accounting() {
    OwnerProbe::constructed=OwnerProbe::moved=OwnerProbe::destroyed=0;
    {
        OwnedActiveStorage<OwnerProbe> storage;
        check(storage.reserve(4)&&OwnerProbe::constructed==0,"owner reserve leaves spare raw");
        check(storage.reset(3)&&OwnerProbe::constructed==3,"construct actual owners");
        for(std::size_t i=0;i<3;++i)check(storage[i].list.push(EntityId(i)),"nested owner allocation");
        check(storage.reset(1)&&storage.constructed_size()==3&&OwnerProbe::destroyed==0,"inactive owners retained");
        check(storage.reserve(8)&&OwnerProbe::moved==1&&OwnerProbe::destroyed==3&&storage.constructed_size()==1,"grow destroys moved-from/inactive and resets constructed count");
        check(storage.reset(3)&&OwnerProbe::constructed==5,"discarded inactive must be constructed again");
    }
    check(OwnerProbe::destroyed==OwnerProbe::constructed+OwnerProbe::moved,"every owner instance destroyed once");
}
}
int main() {
    growing_prefix_copy_move_and_empty();spatial_prefix_beyond_old_fixed_capacity();
    item_ctor_reuse_and_owner_move();owner_lifetime_accounting();
    std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"actual-prefix dynamic lists and owning ItemState storage/move/reset;not battle/span acceptance\","
                "\"native_battles\":0,\"performance_measured\":false}\n",checks);
}
