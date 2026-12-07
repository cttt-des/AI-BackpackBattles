#include "../runtime/item_array_cache.hpp"
#include <array>
#include <cstdio>
#include <stdexcept>

namespace a=static_v1::arrays;
namespace c=static_v1::item_array_cache;
using static_v1::EntityId;
using static_v1::I64;
namespace {
unsigned checks=0;
void check(bool value,const char* label) {++checks;if(!value)throw std::runtime_error(label);}

template<std::size_t N>a::Result<a::ItemArray> make(a::Store<EntityId>& store,const std::array<EntityId,N>& values) {
    return store.make(std::span<const EntityId>{values});
}
void empty_queries_are_fresh_until_prepare_binds() {
    a::Store<EntityId> store;c::Runtime cache;
    check(cache.reset(2),"actual cache reset");
    unsigned queries=0;
    auto query=[&] {++queries;return make(store,std::array<EntityId,2>{2,3});};
    auto first=cache.get_inside(0,query),second=cache.get_inside(0,query);
    check(bool(first)&&bool(second)&&queries==2,"empty source cache queries each time");
    check(!first.value.same_storage(second.value),"fresh results have separate headers");
    check(cache.inside(0).is_null()&&cache.observed_inside(0).empty(),"getter does not assign source cache");
    a::clear(first.value);
    check(a::size(second.value).value==2,"fresh result mutation is isolated");
    auto prepared=cache.prepare_inside(0,query);
    check(bool(prepared)&&queries==3,"prepare evaluates getter before assignment");
    check(cache.inside(0).same_storage(prepared.value),"prepare binds returned header");
    check(!prepared.value.same_storage(second.value),"old fresh reference remains distinct");
    auto alias=cache.get_inside(0,query);
    check(bool(alias)&&queries==3&&alias.value.same_storage(prepared.value),"nonempty cache returns exact alias");
    a::erase_first(alias.value,EntityId{2});
    check(a::size(prepared.value).value==1&&cache.observed_inside(0)[0]==3,"query field observer share one Node");
    a::clear(alias.value);
    auto fresh=cache.get_inside(0,query);
    check(bool(fresh)&&queries==4&&!fresh.value.same_storage(alias.value),"cleared cache queries fresh again");
    check(cache.inside(0).same_storage(alias.value)&&cache.observed_inside(0).empty(),"fresh query does not replace empty cached header");
    auto replaced=cache.prepare_inside(0,query);
    check(bool(replaced)&&queries==5&&!replaced.value.same_storage(alias.value),"prepare replaces empty cached header");
    check(a::size(alias.value).value==0&&a::size(second.value).value==2,"replacement preserves old references");
    auto repeated=cache.prepare_inside(0,query);
    check(bool(repeated)&&queries==5&&repeated.value.same_storage(replaced.value),"repeat prepare retains nonempty alias");
    check(cache.inside(1).is_null(),"owner cache is independent");
}
void source_prepare_captures_length_and_reads_live_slots() {
    a::Store<EntityId> store;c::Runtime cache;check(cache.reset(1),"single owner reset");
    auto query=[&] {return make(store,std::array<EntityId,3>{2,3,4});};
    auto inside=cache.prepare_inside(0,query);check(bool(inside),"prepare source array");
    auto affected=cache.prepare_affected_inside(0,[&]{return store.make_empty();});
    check(bool(affected),"source affected cache exists independently");
    auto captured=a::capture(inside.value);check(bool(captured),"capture once");
    for(std::uint32_t n=0;n<captured.value.length;++n) {
        const auto target=a::captured_at_assume_in_range(captured.value,n);
        if(n==0)a::erase_first(cache.inside(0),EntityId{2});
        check(a::append(affected.value,target)==a::Status::ok,"append predicate result");
    }
    check(a::size(affected.value).value==3&&a::at(affected.value,0).value==2&&
          a::at(affected.value,1).value==4&&a::at(affected.value,2).value==4,"source live shifted tail is retained");
    auto repeated=cache.prepare_inside(0,query);check(bool(repeated),"repeat prepare uses current cached array");
    auto affected_again=cache.prepare_affected_inside(0,[&]{return store.make_empty();});
    check(bool(affected_again)&&affected_again.value.same_storage(affected.value),"repeat prepare keeps affected header");
    captured=a::capture(repeated.value);check(bool(captured),"repeat captured bound");
    for(std::uint32_t n=0;n<captured.value.length;++n)
        check(a::append(affected.value,a::captured_at_assume_in_range(captured.value,n))==a::Status::ok,"repeat append");
    check(a::size(affected.value).value==5&&a::at(affected.value,3).value==3&&
          a::at(affected.value,4).value==4,"repeat prepare appends rather than clears affected cache");
    auto before_growth=a::capture(cache.inside(0));check(bool(before_growth),"capture before nested append");
    for(unsigned n=0;n<256;++n)check(a::append(inside.value,EntityId{5})==a::Status::ok,"append may reallocate slots");
    check(before_growth.value.length==2&&a::captured_at_assume_in_range(before_growth.value,1)==4,"captured header follows reallocation");
}
void affected_cache_has_its_own_fresh_and_alias_rules() {
    a::Store<EntityId> store;c::Runtime cache;check(cache.reset(1),"affected owner reset");
    unsigned queries=0,empty_queries=0;
    auto query=[&](bool placed) {
        if(!placed){++empty_queries;return store.make_empty();}
        ++queries;return make(store,std::array<EntityId,1>{7});
    };
    auto first=cache.get_affected_inside(0,true,query),second=cache.get_affected_inside(0,true,query);
    check(bool(first)&&bool(second)&&queries==2&&!first.value.same_storage(second.value),"empty affected cache recomputes fresh each call");
    check(cache.affected_inside(0).is_null()&&cache.observed_affected_inside(0).empty(),"filtered getter never publishes its temporary result");
    auto cached=cache.prepare_affected_inside(0,[&]{return store.make_empty();});check(bool(cached),"lazy initial affected cache");
    auto while_empty=cache.get_affected_inside(0,true,query);
    check(bool(while_empty)&&queries==3&&!while_empty.value.same_storage(cached.value),"initialized empty cache still recomputes");
    check(a::append(cached.value,EntityId{4})==a::Status::ok,"source prepare appends cached affected item");
    auto alias=cache.get_affected_inside(0,true,query);
    check(bool(alias)&&queries==3&&alias.value.same_storage(cached.value),"nonempty affected cache aliases");
    auto unplaced=cache.get_affected_inside(0,false,query),unplaced_again=cache.get_affected_inside(0,false,query);
    check(bool(unplaced)&&bool(unplaced_again)&&empty_queries==2&&a::size(unplaced.value).value==0&&
          !unplaced.value.same_storage(unplaced_again.value),"unplaced returns fresh empty even with nonempty cache");
    check(a::size(cached.value).value==1&&cache.observed_affected_inside(0)[0]==4,"unplaced getter leaves cache unchanged");
    a::clear(alias.value);
    auto after_clear=cache.get_affected_inside(0,true,query);
    check(bool(after_clear)&&queries==4&&a::at(after_clear.value,0).value==7,"cleared affected cache filters again");
    check(cache.affected_inside(0).same_storage(alias.value)&&cache.observed_affected_inside(0).empty(),"fresh filtered result does not replace cleared cache");
    auto kept=cache.prepare_affected_inside(0,[&]{return store.make_empty();});
    check(bool(kept)&&kept.value.same_storage(alias.value),"prepare must not replace even an empty affected header");
    a::append(kept.value,EntityId{9});
    check(a::at(alias.value,0).value==9,"old affected alias sees later prepare append");
}
void failed_queries_never_publish_and_reset_is_actual_prefix_only() {
    a::Store<EntityId> store;c::Runtime cache;check(cache.reset(3),"three actual owners");
    auto query=[&] {return make(store,std::array<EntityId,1>{8});};
    check(bool(cache.prepare_inside(0,query))&&bool(cache.prepare_inside(2,query)),"bind two owners");
    check(bool(cache.prepare_affected_inside(2,query)),"bind affected owner too");
    const auto retained=cache.inside(2);
    const auto* spare=&cache.slots()[2];
    check(cache.reset(1)&&cache.active_items()==1,"shrink initializes one actual prefix");
    check(cache.inside(0).is_null(),"active owner handle reset");
    // Store remains in the same component lifetime here. The formerly-active
    // tail object is still alive and is not rewritten by a prefix reset.
    check(spare->inside.same_storage(retained),"shrink leaves inactive tail bytes untouched");
    auto failed=[] {return a::Result<a::ItemArray>{a::Status::allocation_failure,{}};};
    check(!cache.prepare_inside(0,failed)&&cache.inside(0).is_null(),"failed producer not committed");
    auto bogus=[] {return a::Result<a::ItemArray>{a::Status::ok,{}};};
    check(!cache.get_inside(0,bogus)&&cache.inside(0).is_null(),"successful Null is not an Array producer");
    check(cache.reset(5)&&cache.active_items()==5,"expand initializes exactly new actual prefix");
    for(const auto& slot:cache.slots())check(slot.inside.is_null()&&slot.affected_inside.is_null(),"each active handle initialized");
    store.reset();check(cache.reset(1),"battle reset order:Store then cache handles");
    check(store.active_arrays()==0&&cache.inside(0).is_null(),"battle has no stale active headers");
    auto fresh=cache.prepare_inside(0,query);check(bool(fresh)&&a::size(fresh.value).value==1,"new battle cache is usable");
}
} // namespace
int main() {
    try {
        empty_queries_are_fresh_until_prepare_binds();
        source_prepare_captures_length_and_reads_live_slots();
        affected_cache_has_its_own_fresh_and_alias_rules();
        failed_queries_never_publish_and_reset_is_actual_prefix_only();
        std::printf("{\"passed\":true,\"kind\":\"canonical_bag_array_cache_component\",\"checks\":%u,\"battles\":0,\"dll_differential\":false}\n",checks);
        return 0;
    } catch(const std::exception& error) {
        std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,error.what());return 1;
    }
}
