#include "../generator/descriptor_collections.hpp"
#include <array>
#include <cstdio>
#include <iterator>
#include <stdexcept>

// Executes actual collection/storage code only;not Source ready/Shop rules,
// lifecycle admission,FP/RNG/battle equivalence or a performance experiment.
namespace static_v1::descriptor_collections_tests {
namespace dc=descriptor_collections;
unsigned checks=0;
void check(bool condition,const char* label){++checks;if(!condition)throw std::runtime_error(label);}
template<class T> T need(dc::Result<T> value){check(bool(value),"collection result");return value.value;}

void null_and_fresh_headers(){
    dc::Store store;
    dc::DescriptorArray null_array;
    dc::DescriptorSet null_set;
    check(null_array.is_null()&&null_set.is_null(),"Null headers");
    check(dc::size(null_array).status==dc::Status::null_result,"NullArray size not successful0");
    check(dc::size(null_set).status==dc::Status::null_result,"NullSet size not successful0");
    check(dc::has(null_array,no_descriptor).status==dc::Status::null_result,"NullArray has not successfulfalse");
    check(dc::has(null_set,no_descriptor).status==dc::Status::null_result,"NullSet has not successfulfalse");
    check(store.append(null_array,no_descriptor)==dc::Status::null_result,"Null builder append fails");
    check(store.append(null_set,no_descriptor)==dc::Status::null_result,"Null set builder append fails");
    auto array=need(store.make_array());auto set=need(store.make_set());
    check(!array.is_null()&&!set.is_null(),"real empty headers");
    check(need(dc::size(array))==0&&need(dc::size(set))==0,"real empty sizes");
    check(!need(dc::has(array,no_descriptor))&&!need(dc::has(set,no_descriptor)),"real empty membership");
    check(store.active_collections()==2,"one shared active prefix");
}

void identity_order_duplicates_and_alias(){
    dc::Store store;
    auto array=need(store.make_array());auto alias=array;
    // Same key with different full flag is a DIFFERENT object. Placeholder519
    // is a legal name token,not a valid full519 registry-kind lookup.
    constexpr DescriptorRef values[]={{0,true},{0,false},{5,true},{5,false},
        {518,true},{519,false},{65534,false},no_descriptor,{5,false}};
    for(auto value:values)check(store.append(array,value)==dc::Status::ok,"array append");
    check(array.same_storage(alias),"array aliases same header");
    check(need(dc::size(alias))==std::size(values),"array duplicates/order preserved");
    for(std::uint32_t n=0;n<std::size(values);++n){
        check(need(dc::detail::ordered_at(alias,n))==values[n],"array ordered identity");
        check(need(dc::has(alias,values[n])),"array identity lookup");
        check(dc::detail::decode(dc::detail::encode(values[n]))==values[n],"codec round trip");
    }
    check(!need(dc::has(array,DescriptorRef{518,false})),"no full/placeholder normalization");
    check(!dc::detail::ordered_at(array,999),"internal prefix inspection does not fabricate key0");
    auto set=need(store.make_set());auto set_alias=set;
    for(auto value:values)check(store.append(set,value)==dc::Status::ok,"set append");
    check(need(dc::size(set))==std::size(values)-1,"set merges only exact duplicate keys");
    for(std::uint32_t n=0;n<std::size(values)-1;++n)
        check(need(dc::detail::ordered_at(set,n))==values[n],"set first insertion order");
    check(store.append(set_alias,DescriptorRef{519,false})==dc::Status::ok,"duplicate grant does not move key");
    check(need(dc::detail::ordered_at(set,5))==DescriptorRef{519,false},"duplicate keeps original position");
    // Creation and whole assignment make a new header;old aliases stay live.
    auto previous=array;
    array=need(store.make_array());
    check(!array.same_storage(previous)&&need(dc::size(array))==0,"whole assignment fresh header");
    check(need(dc::size(previous))==std::size(values),"old alias retained old array");
    check(store.append(previous,DescriptorRef{7,true})==dc::Status::ok&&
          need(dc::size(alias))==std::size(values)+1,"old alias remains live after reassignment");
    check(need(dc::size(array))==0,"new header independent");
}

void header_growth_and_actual_reset(){
    dc::Store store;
    auto first=need(store.make_array());auto alias=first;
    for(std::uint16_t n=0;n<128;++n){
        check(store.append(first,DescriptorRef{n,true})==dc::Status::ok,"live prefix growth");
        check(need(dc::size(alias))==I64(n)+1,"alias sees longer live header");
    }
    for(unsigned n=0;n<128;++n){auto other=need(store.make_set());check(store.append(other,DescriptorRef{519,false})==dc::Status::ok,"new stable header");}
    check(first.same_storage(alias)&&need(dc::has(alias,DescriptorRef{127,true})),"header vector growth keeps aliases stable");
    const auto retained=store.retained_headers();
    check(store.active_collections()==129,"actual mixed prefix");
    store.reset(); // all earlier handles intentionally expire here
    check(store.active_collections()==0&&store.retained_headers()==retained,"reset retains backing allocations");
    for(unsigned n=0;n<2;++n)check(need(dc::size(need(store.make_array())))==0,"short prefix starts empty");
    store.reset();
    for(unsigned n=0;n<129;++n){auto fresh=need(store.make_set());check(need(dc::size(fresh))==0&&!need(dc::has(fresh,DescriptorRef{519,false})),"shrink then expand never resurrects old keys");}
}

void resource_failure_keeps_published_prefix(){
    dc::Store store({1,2});
    auto array=need(store.make_array());auto alias=array;
    check(store.append(array,DescriptorRef{5,true})==dc::Status::ok,"first limited element");
    check(store.append(array,DescriptorRef{5,false})==dc::Status::ok,"second limited element");
    check(store.append(array,DescriptorRef{519,false})==dc::Status::capacity,"array limit explicit");
    check(need(dc::size(alias))==2&&!need(dc::has(alias,DescriptorRef{519,false})),"failed append preserves live prefix");
    const auto failed=store.make_set();
    check(failed.status==dc::Status::capacity&&failed.value.is_null(),"header capacity failure not an empty success");
    check(store.active_collections()==1&&need(dc::size(array))==2,"failed creation preserves prior header");
    store.reset();
    auto set=need(store.make_set());
    check(store.append(set,DescriptorRef{5,true})==dc::Status::ok&&store.append(set,DescriptorRef{5,false})==dc::Status::ok,"set capacity filled");
    check(store.append(set,DescriptorRef{5,true})==dc::Status::ok,"duplicate does not require new capacity");
    check(store.append(set,DescriptorRef{519,false})==dc::Status::capacity,"new set key exceeds resource limit");
    check(need(dc::size(set))==2&&need(dc::detail::ordered_at(set,0))==DescriptorRef{5,true}&&
          need(dc::detail::ordered_at(set,1))==DescriptorRef{5,false},"set order/state unchanged after failed append");
}
}
int main(){
    using namespace static_v1::descriptor_collections_tests;
    try{null_and_fresh_headers();identity_order_duplicates_and_alias();header_growth_and_actual_reset();resource_failure_keeps_published_prefix();
        std::printf("{\"passed\":true,\"status\":\"passed\",\"checks\":%u,\"battles\":0,\"source_equivalence_claimed\":false}\n",checks);return 0;}
    catch(const std::exception& error){std::printf("{\"passed\":false,\"status\":\"failed\",\"checks\":%u,\"reason\":\"%s\"}\n",checks,error.what());return 1;}
}
