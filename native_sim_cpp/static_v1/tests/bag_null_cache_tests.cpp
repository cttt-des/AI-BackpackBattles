// Real canonical Bag cache,ItemArray Store and Source Item foreach capture.
// Only the caller-owned ItemState::inside_cached publication bit and query
// outcomes are fixture wiring. No Host/geometry/observer/whole-actor proof.
#include "../runtime/item_array_cache.hpp"
#include "../runtime/affected_array_cache.hpp"
#include "../runtime/battle_state.hpp"
#include <array>
#include <cstdio>
#include <stdexcept>

namespace a=static_v1::arrays;
namespace c=static_v1::item_array_cache;
namespace source=static_v1::affected_array_cache;
using static_v1::EntityId;
using static_v1::no_entity;
namespace {
unsigned checks=0;
void check(bool ok,const char* why){++checks;if(!ok)throw std::runtime_error(why);}
template<std::size_t N>a::Result<a::ItemArray> make(a::Store<EntityId>& store,const std::array<EntityId,N>& values){
    return store.make(std::span<const EntityId>{values});
}
struct Fixture {
    a::Store<EntityId> store;
    c::Runtime cache;
    static_v1::battle::ItemState item{};
    Fixture(){check(cache.reset(2),"two actual cache owners");}
};
void latent_empty_getters_then_published_null_is_sticky(){
    Fixture f;unsigned queries=0;
    auto query=[&]() -> a::Result<a::ItemArray> {
        ++queries;
        if(!f.item.placed)return {a::Status::ok,{}};
        return make(f.store,std::array<EntityId,1>{7});
    };
    auto first=f.cache.get_inside(0,f.item.inside_cached,query);
    auto second=f.cache.get_inside(0,f.item.inside_cached,query);
    check(bool(first)&&bool(second)&&first.value.is_null()&&second.value.is_null()&&queries==2,
          "initial latent EMPTY invokes both getters and accepts each Source Null result");
    check(!f.item.inside_cached&&f.cache.inside(0).is_null()&&f.store.active_arrays()==0,
          "getters do not publish even a successful Null");
    check(!a::size(first.value)&&!a::empty(first.value)&&!a::capture(first.value),
          "Null scalar/base capture interfaces remain strict");
    check(!a::capture(a::IntArray{}),"special Item foreach does not open numeric Null capture");
    auto captured=source::source_item_capture(first.value);unsigned iterations=0;
    for(unsigned n=0;n<captured.length;++n){(void)a::captured_at_assume_in_range(captured,n);++iterations;}
    check(captured.array.is_null()&&captured.length==0&&iterations==0,"special Source Item foreach on Null is empty");
    auto prepared=f.cache.prepare_inside(0,f.item.inside_cached,query);
    check(bool(prepared)&&prepared.value.is_null()&&queries==3,"first prepare queries latent EMPTY and publishes real Null");
    // The Runtime deliberately does not own or mutate this existing Item bit.
    check(!f.item.inside_cached,"cache overload leaves publication bit caller-owned");
    if(prepared)f.item.inside_cached=true;
    f.item.placed=true;
    for(unsigned n=0;n<3;++n){
        auto got=f.cache.get_inside(0,f.item.inside_cached,query);
        auto again=f.cache.prepare_inside(0,f.item.inside_cached,query);
        check(bool(got)&&bool(again)&&got.value.is_null()&&again.value.is_null(),
              "published Null survives getter and repeated prepare after placement changes");
    }
    check(queries==3&&f.item.inside_cached&&f.store.active_arrays()==0,
          "sticky Null never queries changed placement or allocates an invented empty header");
    auto other=f.cache.get_inside(1,false,query);
    check(bool(other)&&!other.value.is_null()&&queries==4&&f.cache.inside(1).is_null(),
          "other unassigned owner still queries independently");
}
void real_empty_arrays_stay_fresh_without_getter_publication(){
    Fixture f;unsigned queries=0;
    auto query=[&]{++queries;return f.store.make_empty();};
    auto first=f.cache.get_inside(0,f.item.inside_cached,query);
    auto second=f.cache.get_inside(0,f.item.inside_cached,query);
    check(bool(first)&&bool(second)&&!first.value.is_null()&&!first.value.same_storage(second.value)&&queries==2,
          "two initial empty queries allocate distinct real headers");
    check(!f.item.inside_cached&&f.cache.inside(0).is_null(),"empty getters leave latent cache unpublished");
    auto prepared=f.cache.prepare_inside(0,f.item.inside_cached,query);
    check(bool(prepared)&&queries==3&&!prepared.value.same_storage(first.value),"empty prepare obtains its own fresh header");
    if(prepared)f.item.inside_cached=true;
    check(f.cache.inside(0).same_storage(prepared.value),"prepare alone publishes its returned empty header");
    auto third=f.cache.get_inside(0,f.item.inside_cached,query);
    auto fourth=f.cache.get_inside(0,f.item.inside_cached,query);
    check(bool(third)&&bool(fourth)&&queries==5&&!third.value.same_storage(fourth.value)&&
          !third.value.same_storage(prepared.value),"assigned nonNull empty still queries fresh each time");
    check(f.cache.inside(0).same_storage(prepared.value)&&a::empty(prepared.value).value,
          "fresh empty getters never replace the published empty alias");
    auto replacement=f.cache.prepare_inside(0,f.item.inside_cached,query);
    check(bool(replacement)&&queries==6&&!replacement.value.same_storage(prepared.value)&&
          f.cache.inside(0).same_storage(replacement.value),"repeated empty prepare publishes another fresh header");
    check(a::append(prepared.value,EntityId{9})==a::Status::ok&&a::empty(replacement.value).value,
          "replaced empty header remains live and independent");
}
void nonempty_alias_clear_and_old_capture_tail(){
    Fixture f;unsigned queries=0;
    auto query=[&]{++queries;return make(f.store,std::array<EntityId,4>{2,no_entity,3,2});};
    auto prepared=f.cache.prepare_inside(0,f.item.inside_cached,query);
    check(bool(prepared),"prepare ordered duplicate/typedNull Item array");
    if(prepared)f.item.inside_cached=true;
    auto alias=f.cache.get_inside(0,f.item.inside_cached,query);
    auto repeat=f.cache.prepare_inside(0,f.item.inside_cached,query);
    check(bool(alias)&&bool(repeat)&&queries==1&&alias.value.same_storage(prepared.value)&&
          repeat.value.same_storage(prepared.value),"nonempty getter/repeated prepare return the exact old header");
    auto captured=source::source_item_capture(alias.value);
    check(captured.length==4&&a::captured_at_assume_in_range(captured,1)==no_entity,
          "capture retains original length and real typedNull cell");
    check(a::pop_front(alias.value).value==2&&a::size(prepared.value).value==3,
          "alias mutation updates canonical length");
    check(a::captured_at_assume_in_range(captured,0)==no_entity&&
          a::captured_at_assume_in_range(captured,1)==3&&
          a::captured_at_assume_in_range(captured,2)==2&&
          a::captured_at_assume_in_range(captured,3)==2,"old capture reads shifted slots and retained physical tail");
    check(a::clear(alias.value)==a::Status::ok&&a::empty(f.cache.inside(0)).value,"clear empties shared published header");
    check(captured.length==4&&a::captured_at_assume_in_range(captured,3)==2,
          "clear preserves old captured bound and initialized tail");
    auto fresh=f.cache.get_inside(0,f.item.inside_cached,query);
    check(bool(fresh)&&queries==2&&!fresh.value.same_storage(alias.value)&&
          f.cache.inside(0).same_storage(alias.value),"clear causes a fresh query without getter publication");
    auto replacement=f.cache.prepare_inside(0,f.item.inside_cached,query);
    check(bool(replacement)&&queries==3&&!replacement.value.same_storage(alias.value)&&
          f.cache.inside(0).same_storage(replacement.value),"prepare after clear replaces only the cache header");
    check(a::append(alias.value,EntityId{10})==a::Status::ok&&
          a::captured_at_assume_in_range(captured,0)==10&&
          a::captured_at_assume_in_range(captured,3)==2,"old capture follows old header writes and keeps its tail");
    check(a::at(replacement.value,0).value==2&&a::size(fresh.value).value==4,
          "replacement and earlier fresh query remain independent of the old capture");
}
void failure_reset_and_strict_overloads(){
    Fixture f;unsigned calls=0;
    auto failed=[&]{++calls;return a::Result<a::ItemArray>{a::Status::allocation_failure,{}};};
    auto result=f.cache.prepare_inside(0,f.item.inside_cached,failed);
    if(result)f.item.inside_cached=true;
    check(!result&&result.status==a::Status::allocation_failure&&calls==1&&
          !f.item.inside_cached&&f.cache.inside(0).is_null(),"failed first prepare publishes neither value nor caller bit");
    auto empty=f.cache.prepare_inside(0,f.item.inside_cached,[&]{return f.store.make_empty();});
    check(bool(empty),"prepare real empty before later failure");if(empty)f.item.inside_cached=true;
    result=f.cache.prepare_inside(0,f.item.inside_cached,failed);
    check(!result&&calls==2&&f.item.inside_cached&&f.cache.inside(0).same_storage(empty.value),
          "failed refresh preserves the old empty header and existing publication bit");
    auto bogus=[] {return a::Result<a::ItemArray>{a::Status::ok,{}};};
    auto strict_get=f.cache.get_inside(0,bogus);
    auto strict_prepare=f.cache.prepare_inside(0,bogus);
    check(!strict_get&&!strict_prepare&&strict_get.status==a::Status::null_result&&
          strict_prepare.status==a::Status::null_result&&f.cache.inside(0).same_storage(empty.value),
          "legacy strict overloads still reject a successful bogus Null and preserve prior cache");
    // Battle reset invalidates all old Store refs/captures;none is read below.
    f.store.reset();check(f.cache.reset(2),"reset Store before cache actual prefix");f.item.inside_cached=false;
    check(f.store.active_arrays()==0&&!f.item.inside_cached&&f.cache.inside(0).is_null()&&
          f.cache.affected_inside(0).is_null(),"external publication bit and cache reset for a new battle");
    unsigned queries=0;
    auto null_query=[&]{++queries;return bogus();};
    auto fresh=f.cache.get_inside(0,f.item.inside_cached,null_query);
    auto prepared=f.cache.prepare_inside(0,f.item.inside_cached,null_query);
    if(prepared)f.item.inside_cached=true;
    check(bool(fresh)&&bool(prepared)&&fresh.value.is_null()&&prepared.value.is_null()&&queries==2&&f.item.inside_cached,
          "new battle starts latent again and may publish a fresh Source Null");
    check(!f.cache.get_inside(1,bogus)&&!f.cache.prepare_inside(1,bogus)&&f.cache.inside(1).is_null(),
          "unassigned second owner also retains the old strict producer contract");
    f.store.reset();check(f.cache.reset(2),"reset after published Null");f.item.inside_cached=false;
    auto nonnull=f.cache.get_inside(0,f.item.inside_cached,[&]{
        ++queries;return make(f.store,std::array<EntityId,1>{8});
    });
    check(bool(nonnull)&&!nonnull.value.is_null()&&a::at(nonnull.value,0).value==8&&queries==3&&
          !f.item.inside_cached&&f.cache.inside(0).is_null(),"reset removes sticky Null and restores fresh unpublished querying");
}
} // namespace
int main(){try{
    latent_empty_getters_then_published_null_is_sticky();real_empty_arrays_stay_fresh_without_getter_publication();
    nonempty_alias_clear_and_old_capture_tail();failure_reset_and_strict_overloads();
    std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"real Bag cache/ItemArray Store/Source Item capture;fixture query outcomes and ItemState publication bit;not Host geometry/observer/all actors\",\"battles\":0,\"dll_differential\":false}\n",checks);return 0;
}catch(const std::exception& error){
    std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,error.what());return 1;
}}
