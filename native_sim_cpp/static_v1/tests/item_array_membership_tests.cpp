#include "../generator/typed_arrays.hpp"
#include <array>
#include <cstdio>
#include <stdexcept>

// Runs the actual fragment and actual Array library. Virtual rule_affected_items
// is a minimal dependency seam;this does not emulate Source rules/full battles.
namespace static_v1::item_array_membership_tests {
unsigned checks=0;
void check(bool condition,const char* label){++checks;if(!condition)throw std::runtime_error(label);}
struct Host {
    arrays::Store<EntityId> store;
    std::array<arrays::ItemArray,2> dispatched;
    EntityId last_receiver=no_entity;
    I64 last_color=-1;
    unsigned getter_calls=0;
    arrays::ItemArray rule_affected_items(EntityId receiver,I64 color) {
        ++getter_calls;last_receiver=receiver;last_color=color;
        return dispatched[receiver==EntityId{2}?0:1];
    }
    template<class T> T rule_array_value(arrays::Result<T> result) {
        if(!result)throw std::runtime_error("unexpected Array failure");
        return result.value;
    }
    #include "../generator/item_array_membership_atoms.inc"
};
void run() {
    Host h;
    check(!h.rule_item_array_membership({},no_entity),"NullArray in Null=false");
    check(!h.rule_item_array_membership({},EntityId{2}),"NullArray in Item=false");
    check(arrays::contains(arrays::ItemArray{},no_entity).status==arrays::Status::null_result,"generic contains Null remains failure");
    check(h.rule_item_affected_items_default(no_entity).is_null()&&h.getter_calls==0,"Null getter skips dispatch and returns NullArray");
    const EntityId prefix[]{EntityId{4},no_entity,EntityId{4}};
    auto value=h.store.make(std::span<const EntityId>{prefix});check(bool(value),"real array");
    auto array=value.value,alias=array;
    auto empty=h.store.make_empty();check(bool(empty),"real empty allocation");
    h.dispatched[0]=array;h.dispatched[1]=empty.value;
    check(h.rule_item_affected_items_default(EntityId{2}).same_storage(array)&&h.last_receiver==2&&h.last_color==0,"actual receiver/Primary dispatch");
    check(h.rule_item_affected_items_default(EntityId{3}).same_storage(h.dispatched[1])&&h.last_receiver==3,"second receiver selects its own array");
    check(h.rule_item_array_membership(array,no_entity),"stored Null identity matches Null key");
    check(h.rule_item_array_membership(array,EntityId{4}),"Item found");
    check(!h.rule_item_array_membership(array,EntityId{6}),"Item absent");
    check(arrays::append(alias,EntityId{6})==arrays::Status::ok&&h.rule_item_array_membership(array,EntityId{6}),"live header sees alias append");
    check(arrays::erase_first(alias,EntityId{4})==arrays::Status::ok&&h.rule_item_array_membership(array,EntityId{4}),"duplicate remains after first erase");
    check(arrays::clear(alias)==arrays::Status::ok&&!h.rule_item_array_membership(array,EntityId{4}),"clear uses current length not retained tail");
    check(!h.rule_item_array_membership(h.dispatched[1],no_entity),"real empty array contains no Null");
}
}
int main(){
    try{static_v1::item_array_membership_tests::run();std::printf("{\"passed\":true,\"status\":\"passed\",\"checks\":%u,\"battles\":0,\"source_equivalence_claimed\":false}\n",static_v1::item_array_membership_tests::checks);return 0;}
    catch(const std::exception& error){std::printf("{\"passed\":false,\"reason\":\"%s\"}\n",error.what());return 1;}
}
