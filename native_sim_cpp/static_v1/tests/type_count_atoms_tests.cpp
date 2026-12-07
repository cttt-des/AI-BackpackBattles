#include "../generator/type_count_snapshot.hpp"
#include <array>
#include <cstdio>
#include <functional>
#include <initializer_list>
#include <limits>
#include <stdexcept>
#include <vector>
#include <xmmintrin.h>

using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool ok,const char* why) { ++checks;if(!ok)throw std::runtime_error(why); }
template<class T> arrays::Ref<T> make(arrays::Store<T>& store,
                                    std::initializer_list<std::type_identity_t<T>> data) {
    auto result=store.make(std::span<const T>{data.begin(),data.size()});
    if(!result)throw std::runtime_error("fixture array allocation");return result.value;
}
struct Host {
    arrays::Store<EntityId> item_store;
    arrays::Store<I64> type_store;
    std::array<arrays::IntArray,8> types{};
    std::vector<EntityId> visits;
    std::function<void(EntityId)> before_get;
    arrays::IntArray rule_dynamic_get_types(EntityId item) {
        visits.push_back(item);if(before_get)before_get(item);
        if(item==no_entity)return {};return types[item];
    }
#include "../generator/type_count_atoms.inc"
};

void null_and_empty() {
    Host h;
    const auto null_result=h.rule_count_types_snapshot(2,{});
    for(const I64 count:null_result.values)check(count==0,"Null iterable retains all thirty Int0 keys");
    check(h.visits.empty(),"Null iterable has no getTypes calls");
    auto empty=h.item_store.make_empty();check(bool(empty),"fresh empty allocation");
    const auto fresh=h.rule_count_types_snapshot(2,empty.value);
    check(fresh.values==null_result.values&&h.visits.empty(),"fresh empty has same projected values");
}

void occurrences_and_fp() {
    Host h;h.visits.reserve(8);
    h.types[2]=make(h.type_store,{0,1,1,29});
    h.types[3]=make(h.type_store,{1,-1,30,std::numeric_limits<I64>::max(),
                                     std::numeric_limits<I64>::min(),I64{1}<<40});
    // Entity4 is nonnull but getTypes returns Null. Null item is also visited.
    const auto items=make(h.item_store,{2,3,2,no_entity,4});
    const unsigned saved=_mm_getcsr();const unsigned input=(saved&~0x3fu)|1u;
    _mm_setcsr(input);
    const auto result=h.rule_count_types_snapshot(2,items);
    const unsigned output=_mm_getcsr();_mm_setcsr(saved);
    check(output==input,"integer counting preserves exact MXCSR control/status bits");
    check(h.visits==std::vector<EntityId>{2,3,2,no_entity,4},"every actual receiver occurrence in order");
    std::array<I64,30> expected{};expected[0]=2;expected[1]=5;expected[29]=2;
    for(std::size_t key=0;key<expected.size();++key)
        check(result.values[key]==expected[key],"known counts include duplicate items/types,not unknown keys");
    const auto copy=result;
    check(arrays::append(h.types[2],I64{5})==arrays::Status::ok,"mutate later Source array");
    check(copy.values==expected&&result.values==expected,"value snapshot does not alias getTypes array");
    check(h.rule_type_count_snapshot_at<0>(result)==2,"fixed key0 getter");
    check(h.rule_type_count_snapshot_at<1>(result)==5,"fixed key1 getter");
    check(h.rule_type_count_snapshot_at<22>(result)==0,"fixed unobserved enum stays Int0");
    check(h.rule_type_count_snapshot_at<29>(result)==2,"fixed final enum getter");
}

void captured_length_live_slots_and_types() {
    Host h;
    h.types[2]=make(h.type_store,{0});
    h.types[4]=make(h.type_store,{4});
    auto items=make(h.item_store,{2,3,4});
    const auto alias=items;unsigned fourth=0;
    h.before_get=[&](EntityId item) {
        if(item==2)check(arrays::erase_first(alias,EntityId{3})==arrays::Status::ok,"erase via outer alias");
        if(item==4) {
            ++fourth;
            if(fourth==1)check(arrays::append(h.types[4],I64{5})==arrays::Status::ok,"live shared type append");
            else {
                check(arrays::clear(h.types[4])==arrays::Status::ok,"live shared type clear");
                check(arrays::append(h.types[4],I64{6})==arrays::Status::ok,"live shared type replacement");
            }
        }
    };
    const auto result=h.rule_count_types_snapshot(2,items);
    check(h.visits==std::vector<EntityId>{2,4,4},"captured outer len reads shifted slot then retained tail");
    check(result.values[0]==1&&result.values[4]==1&&result.values[5]==1&&result.values[6]==1,
          "each getTypes result captures its current length and values,not prior snapshot");
    check(arrays::size(items).value==2,"Source erase changes live len,not captured len");
}

void append_after_capture_is_not_extra_iteration() {
    Host h;h.types[2]=make(h.type_store,{7,7});h.types[3]=h.types[2];
    const auto items=make(h.item_store,{2,3});
    h.before_get=[&](EntityId item) {
        if(item==2)check(arrays::append(items,EntityId{4})==arrays::Status::ok,"outer append after capture");
    };
    const auto result=h.rule_count_types_snapshot(2,items);
    check(h.visits==std::vector<EntityId>{2,3},"appended outer tail excluded by captured length");
    check(result.values[7]==4,"aliased getTypes arrays are counted per occurrence");
    check(arrays::size(items).value==3,"append really happened");
}
}

int main() {
    null_and_empty();occurrences_and_fp();captured_length_live_slots_and_types();
    append_after_capture_is_not_extra_iteration();
    std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"countTypes Source snapshot component,not battle admission\"}\n",checks);
}
