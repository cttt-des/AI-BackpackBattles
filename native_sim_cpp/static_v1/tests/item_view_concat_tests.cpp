#include "../generator/typed_arrays.hpp"
#include <array>
#include <cstdio>
#include <cstdint>
#include <span>
#include <stdexcept>
#include <vector>

using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool value,const char* label) {++checks;if(!value)throw std::runtime_error(label);}
struct Host {
    arrays::Store<EntityId> generated_item_arrays;
    // Same immutable borrowed/owned representation and accessors as Runtime's
    // RuleItemView. Only the surrounding Host wiring is supplied by this test.
    struct RuleItemView {
        std::span<const EntityId> borrowed{};
        std::vector<EntityId> owned;
        bool owns=false;
        RuleItemView()=default;
        RuleItemView(std::span<const EntityId> values):borrowed(values){}
        std::size_t size() const {return owns?owned.size():borrowed.size();}
        EntityId operator[](std::size_t index) const {return owns?owned[index]:borrowed[index];}
    };
    arrays::ItemArray rule_item_array_empty() {
        const auto made=generated_item_arrays.make_empty();
        check(bool(made),"real typed Store empty allocation succeeds");
        return made.value;
    }
    void rule_array_status(arrays::Status status) {
        check(status==arrays::Status::ok,"concat allocation status");
    }
#include "../generator/item_view_concat_atoms.inc"
};
Host::RuleItemView view(std::span<const EntityId> values,bool owned=false) {
    Host::RuleItemView result;
    if(owned) {result.owns=true;result.owned.assign(values.begin(),values.end());}
    else result.borrowed=values;
    return result;
}
template<std::size_t N>
void prefix(arrays::ItemArray actual,const std::array<EntityId,N>& expected,const char* label) {
    check(!actual.is_null()&&actual.node->length==N,label);
    for(std::size_t index=0;index<N;++index)check(actual.node->slots[index]==expected[index],label);
}
void empty_fresh_headers() {
    Host h;Host::RuleItemView empty;
    const auto first=h.rule_item_view_concat(empty,empty);
    const auto second=h.rule_item_view_concat(empty,empty);
    prefix(first,std::array<EntityId,0>{},"empty + empty returns actual empty Array");
    prefix(second,std::array<EntityId,0>{},"second empty concat also returns actual Array");
    check(!first.same_storage(second),"each empty concat creates a distinct header in this battle");
    check(h.generated_item_arrays.active_arrays()==2,"one fresh header per concat,including empties");
    check(arrays::append(first,EntityId{9})==arrays::Status::ok,"first empty result can mutate");
    check(second.node->length==0,"two empty results never share their header");
}
void order_null_duplicates_and_input_isolation() {
    for(const bool left_owned:{false,true})for(const bool right_owned:{false,true}) {
        Host h;
        const std::array<EntityId,4> left_values{2,no_entity,2,3};
        const std::array<EntityId,3> right_values{3,no_entity,4};
        auto left=view(left_values,left_owned),right=view(right_values,right_owned);
        const auto result=h.rule_item_view_concat(left,right);
        prefix(result,std::array<EntityId,7>{2,no_entity,2,3,3,no_entity,4},"left prefix then right prefix retains duplicates and typed Null");
        for(std::size_t index=0;index<left_values.size();++index)check(left[index]==left_values[index],"left input is unchanged");
        for(std::size_t index=0;index<right_values.size();++index)check(right[index]==right_values[index],"right input is unchanged");
        auto alias=result;
        check(alias.same_storage(result),"copying result handle aliases its fresh header");
        check(arrays::erase_first(alias,EntityId{2})==arrays::Status::ok,"result alias mutates the real typed Array");
        prefix(result,std::array<EntityId,6>{no_entity,2,3,3,no_entity,4},"alias removal shifts only the result");
        check(left[0]==2&&left[1]==no_entity&&right[0]==3,"result mutation cannot modify either input");
    }
}
void self_concat_and_source_storage() {
    Host h;
    const std::array<EntityId,3> initial{2,no_entity,5};
    const auto made=h.generated_item_arrays.make(initial);
    check(bool(made),"input in same real Store allocated");
    const auto source=made.value;
    const auto input=view(std::span<const EntityId>{source.node->slots.data(),source.node->length});
    const auto result=h.rule_item_view_concat(input,input);
    check(!source.same_storage(result),"selfconcat output is fresh even for same-Store input");
    prefix(result,std::array<EntityId,6>{2,no_entity,5,2,no_entity,5},"selfconcat copies its source twice in order");
    check(arrays::clear(source)==arrays::Status::ok&&arrays::append(source,EntityId{8})==arrays::Status::ok,"mutate original after concat");
    prefix(result,std::array<EntityId,6>{2,no_entity,5,2,no_entity,5},"result is a copied snapshot,not a borrowed input view");
    const auto captured=arrays::capture(result);
    check(bool(captured)&&captured.value.length==6,"capture concatenated result once");
    const auto alias=result;
    check(arrays::pop_back(alias).value==5&&result.node->length==5,"result alias pop shortens shared logical length");
    check(arrays::at(result,I64{5}).value==no_entity,"ordinary indexing excludes popped tail");
    check(arrays::captured_at_assume_in_range(captured.value,5)==5,"old capture still reads initialized physical concat tail");
    check(arrays::clear(alias)==arrays::Status::ok,"clear result through its alias");
    check(arrays::captured_at_assume_in_range(captured.value,0)==2&&arrays::captured_at_assume_in_range(captured.value,5)==5,
          "clear retains concatenated physical prefix and tail for this battle's old capture");
    check(arrays::append(result,EntityId{11})==arrays::Status::ok&&arrays::captured_at_assume_in_range(captured.value,0)==11,
          "append overwrites retained live cell visible through capture");
}
void reset_reuses_capacity_without_exposing_old_tail() {
    Host h;
    const std::array<EntityId,3> left{2,3,4},right{5,6,7};
    auto old=h.rule_item_view_concat(view(left),view(right));
    const auto old_address=reinterpret_cast<std::uintptr_t>(old.node);
    const auto highwater=old.node->slots.size();
    const auto headers=h.generated_item_arrays.retained_headers();
    // Expire every old-battle handle before reset;no stale capture is used
    // across battles. Compare only the saved allocation address afterward.
    old={};h.generated_item_arrays.reset();
    check(h.generated_item_arrays.active_arrays()==0,"reset expires only active header prefix");
    const std::array<EntityId,1> a{9},b{10};
    const auto fresh=h.rule_item_view_concat(view(a),view(b));
    check(reinterpret_cast<std::uintptr_t>(fresh.node)==old_address,"new battle may reuse the retained header allocation");
    check(h.generated_item_arrays.retained_headers()==headers&&fresh.node->slots.size()==highwater,"reuse retains initialized physical capacity without max clearing");
    prefix(fresh,std::array<EntityId,2>{9,10},"new concat overwrites exactly its new live prefix");
    check(arrays::at(fresh,I64{2}).value==no_entity,"new logical Array does not expose retained old tail");
    check(fresh.node->slots[2]==4&&fresh.node->slots[5]==7,"internal physical old tail remains initialized and untouched");
    const auto captured=arrays::capture(fresh);
    check(bool(captured)&&captured.value.length==2,"new capture binds only new logical prefix");
    check(arrays::captured_at(captured.value,2).status==arrays::Status::invalid_capture,"new capture cannot reach old-battle highwater tail");
}
void two_maximum_inventory_views() {
    Host h;
    std::array<EntityId,64> left{},right{};
    for(std::size_t index=0;index<64;++index) {left[index]=EntityId(2+index);right[index]=EntityId(65-index);}
    left[17]=no_entity;right[41]=no_entity;
    const auto result=h.rule_item_view_concat(view(left),view(right,true));
    check(result.node->length==128,"two entry-certified64 views produce128 ordered elements");
    for(std::size_t index=0;index<64;++index) {
        check(result.node->slots[index]==left[index],"maximum left prefix preserved");
        check(result.node->slots[64+index]==right[index],"maximum right prefix preserved");
    }
    check(h.generated_item_arrays.active_arrays()==1,"maximum concat still allocates one result header");
}
}
int main() {
    try {
        empty_fresh_headers();order_null_duplicates_and_input_isolation();self_concat_and_source_storage();
        reset_reuses_capacity_without_exposing_old_tail();two_maximum_inventory_views();
        std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"real item_view concat and typed Array Store;only peripheral Host/view wiring,not battle admission\"}\n",checks);
        return 0;
    } catch(const std::exception& error) {
        std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,error.what());return 1;
    }
}
