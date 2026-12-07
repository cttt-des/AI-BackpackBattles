#include "../runtime/affected_array_cache.hpp"
#include <array>
#include <cstdio>
#include <stdexcept>

namespace a=static_v1::arrays;
namespace c=static_v1::affected_array_cache;
using static_v1::EntityId;
using static_v1::I64;
namespace {
unsigned checks=0;
void check(bool value,const char* label){++checks;if(!value)throw std::runtime_error(label);}
template<std::size_t N>a::Result<a::ItemArray> make(a::Store<EntityId>& store,const std::array<EntityId,N>& values){
    return store.make(std::span<const EntityId>{values});
}
void initial_fresh_and_partial_dictionary() {
    a::Store<EntityId> store;c::Runtime cache;check(cache.reset(2),"actual reset");
    unsigned queries=0;
    auto fresh=[&]{++queries;return make(store,std::array<EntityId,2>{2,3});};
    auto before=cache.get(0,0,fresh),other=cache.get(0,0,fresh);
    check(bool(before)&&bool(other)&&queries==2&&!before.value.same_storage(other.value),"empty dict produces fresh arrays each call");
    check(cache.dictionary_size(0)==0,"getter does not publish");
    auto empty=store.make_empty();check(bool(empty),"empty keys array");
    check(cache.publish(0,0,empty)==a::Status::ok&&cache.dictionary_size(0)==1,"first color published immediately");
    auto first=cache.get(0,0,fresh),missing=cache.get(0,3,fresh);
    check(bool(first)&&first.value.same_storage(empty.value)&&queries==2,"cached empty array aliases without fresh query");
    check(bool(missing)&&missing.value.is_null()&&queries==2,"missing color in nonempty dict is Null");
    check(!a::size(missing.value)&&!a::empty(missing.value),"Null scalar getters remain unsupported");
    check(!a::capture(missing.value),"base Array capture contract remains unchanged");
    const auto zero=c::source_item_capture(missing.value);
    check(zero.length==0&&zero.array.is_null(),"only Source foreach maps Null to zero iterations");
    check(a::append(first.value,EntityId{9})==a::Status::ok,"mutate empty alias");
    check(a::at(cache.get(0,0,fresh).value,0).value==9,"ordinary query sees canonical mutation");
    check(a::size(before.value).value==2,"precache fresh reference remains independent");
    check(cache.mask(1)==0,"other owner unaffected");
}
void sequential_replace_old_aliases_and_failed_publish() {
    a::Store<EntityId> store;c::Runtime cache;check(cache.reset(1),"one owner");
    std::array<a::ItemArray,4> old{};
    for(unsigned color=0;color<4;++color){
        auto value=make(store,std::array<EntityId,1>{static_cast<EntityId>(2+color)});check(bool(value),"keys snapshot");
        old[color]=value.value;check(cache.publish(0,color,value)==a::Status::ok,"ordered publish");
        check(cache.dictionary_size(0)==color+1,"dict grows in Source color order");
    }
    auto replacement=make(store,std::array<EntityId,1>{20});check(bool(replacement),"replacement keys");
    check(cache.publish(0,0,replacement)==a::Status::ok,"replace first color");
    check(cache.value(0,0).same_storage(replacement.value)&&cache.value(0,1).same_storage(old[1]),"later colors remain old until their own assignment");
    check(a::at(old[0],0).value==2&&!old[0].same_storage(cache.value(0,0)),"old alias survives replacement");
    check(cache.publish(0,1,{a::Status::allocation_failure,{}})==a::Status::allocation_failure,"failed next allocation");
    check(cache.value(0,0).same_storage(replacement.value)&&cache.value(0,1).same_storage(old[1])&&cache.dictionary_size(0)==4,"failed publish does not roll back earlier color or clear later color");
    check(cache.publish(0,2,{a::Status::ok,{}})==a::Status::ok,"present Null value is distinct from absent key");
    check(cache.has_color(0,2)&&cache.dictionary_size(0)==4&&cache.value(0,2).is_null(),"present Null is observable as Null not empty Array");
}
void captures_live_slots_and_actual_reset() {
    a::Store<EntityId> store;c::Runtime cache;check(cache.reset(3),"three actual owners");
    auto values=make(store,std::array<EntityId,3>{2,3,4});check(bool(values),"live values");
    check(cache.publish(0,0,values)==a::Status::ok,"bind cache");
    auto capture=c::source_item_capture(cache.value(0,0));
    check(a::pop_front(cache.value(0,0)).value==2,"pop canonical alias");
    check(capture.length==3&&a::captured_at_assume_in_range(capture,0)==3&&a::captured_at_assume_in_range(capture,2)==4,"captured length reads shifted retained tail");
    for(unsigned n=0;n<128;++n)check(a::append(values.value,EntityId{8})==a::Status::ok,"append may relocate slots");
    check(capture.length==3&&a::captured_at_assume_in_range(capture,1)==4,"capture follows stable header");
    check(cache.publish(2,0,values)==a::Status::ok,"tail owner initialized");
    const auto* tail=&cache.slots()[2];
    check(cache.reset(1)&&cache.active_items()==1&&cache.mask(0)==0,"reset actual prefix only");
    check(tail->published==1,"inactive tail not rewritten");
    store.reset();check(cache.reset(5)&&cache.active_items()==5,"next battle expanded actual prefix");
    for(const auto& slot:cache.slots()){
        check(slot.published==0,"all actual masks reset");
        for(auto value:slot.colors)check(value.is_null(),"all actual refs reset");
    }
}
} // namespace
int main(){
    try{
        initial_fresh_and_partial_dictionary();sequential_replace_old_aliases_and_failed_publish();captures_live_slots_and_actual_reset();
        std::printf("{\"passed\":true,\"kind\":\"canonical_affected_array_component\",\"checks\":%u,\"battles\":0,\"dll_differential\":false}\n",checks);return 0;
    }catch(const std::exception& error){
        std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,error.what());return 1;
    }
}
