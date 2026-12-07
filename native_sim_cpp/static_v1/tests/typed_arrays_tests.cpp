#include "../generator/typed_arrays.hpp"
#include <array>
#include <cstdio>
#include <stdexcept>

namespace a=static_v1::arrays;
using static_v1::EntityId;
using static_v1::I64;
using static_v1::no_entity;
template<class T> concept HasPopFront = requires(a::Ref<T> value) { a::pop_front(value); };
static_assert(HasPopFront<EntityId> && !HasPopFront<I64>);
namespace {
unsigned checks=0;
void check(bool value,const char* label) {++checks;if(!value)throw std::runtime_error(label);}
template<class T,std::size_t N>a::Ref<T> make(a::Store<T>& store,const std::array<T,N>& values) {
    auto out=store.make(std::span<const T>{values});check(bool(out),"make");return out.value;
}
void null_and_annotated_empty() {
    a::Store<I64> numbers;
    a::IntArray null{};
    check(null.is_null(),"Null identity");
    check(!a::size(null)&&a::size(null).status==a::Status::null_result,"Null size is not zero success");
    check(!a::empty(null)&&a::empty(null).status==a::Status::null_result,"Null empty is not Bool success");
    check(!a::at(null,I64{0}),"Null numeric index");
    check(!a::capture(null),"Null iteration not admitted");
    auto duplicate=numbers.duplicate(null);
    check(bool(duplicate)&&duplicate.value.is_null(),"duplicate Null stays Null");
    int evaluated=0;
    const auto argument=[&]()->I64{++evaluated;return 7;};
    check(a::append(null,argument())==a::Status::ok&&evaluated==1,"Null mutator argument still evaluated");
    check(a::clear(null)==a::Status::ok&&a::erase_first(null,I64{7})==a::Status::ok,"Null void calls no-op");
    auto made=numbers.make_empty();check(bool(made),"annotated Array default create");
    check(!made.value.is_null()&&!made.value.same_storage(null),"empty is not Null");
    check(a::size(made.value).value==0&&a::empty(made.value).value,"real empty getters");
    auto capture=a::capture(made.value);check(bool(capture)&&capture.value.length==0,"empty capture");
}
void alias_duplicate_and_indices() {
    a::Store<EntityId> items;
    auto original=make(items,std::array<EntityId,4>{2,no_entity,3,2});
    auto alias=original;
    check(alias.same_storage(original),"copy keeps header identity");
    auto duplicated=items.duplicate(original);check(bool(duplicated),"duplicate succeeds");
    auto copy=duplicated.value;check(!copy.same_storage(original),"duplicate independent header");
    check(a::at(copy,I64{1}).value==no_entity,"duplicate keeps Null item element");
    check(a::erase_first(alias,EntityId{2})==a::Status::ok,"erase first");
    check(a::size(original).value==3&&a::at(original,I64{0}).value==no_entity,"alias mutation visible");
    check(a::at(original,I64{-1}).value==2&&a::at(original,I64{-3}).value==no_entity,"negative live index");
    check(a::at(original,I64{3}).value==no_entity&&a::at(original,I64{-4}).value==no_entity,"item missing is typed Null");
    check(a::size(copy).value==4&&a::at(copy,I64{0}).value==2,"duplicate not mutated");
    check(a::erase_first(original,EntityId{9})==a::Status::ok&&a::size(original).value==3,"erase absent no-op");
    check(a::contains(original,EntityId{2}).value,"has retained duplicate");
    a::Store<I64> ints;
    auto integer=make(ints,std::array<I64,3>{101,105,107});
    check(a::erase_first(integer,I64{105})==a::Status::ok,"Mana list erase");
    check(a::at(integer,I64{0}).value==101&&a::at(integer,I64{1}).value==107,"erase shifts order");
    check(a::at(integer,I64{-1}).value==107,"numeric negative index");
    check(!a::at(integer,I64{2})&&a::at(integer,I64{2}).status==a::Status::null_result,"numeric missing not zero success");
    check(!a::at(integer,std::numeric_limits<I64>::min()),"minimum index safely missing");
}
void captured_live_cells() {
    a::Store<I64> store;
    auto values=make(store,std::array<I64,3>{10,20,30});
    auto captured=a::capture(values);check(bool(captured),"capture nonempty");
    const I64 first=a::captured_at_assume_in_range(captured.value,0);
    a::erase_first(values,I64{10});
    const I64 second=a::captured_at_assume_in_range(captured.value,1);
    a::clear(values);
    const I64 third=a::captured_at_assume_in_range(captured.value,2);
    check(first==10&&second==30&&third==30,"captured bound with live shifted physical tail");
    check(a::size(values).value==0&&!a::at(values,I64{2}),"ordinary index respects cleared live length");
    check(a::captured_at(captured.value,2).value==30,"captured read ignores new logical length");
    check(a::captured_at(captured.value,3).status==a::Status::invalid_capture,"outside captured bound rejects");
    check(a::append(values,I64{99})==a::Status::ok,"append after clear");
    check(a::captured_at_assume_in_range(captured.value,0)==99,"capture sees overwrite at live cell");
    // The source loop captures the array object,not the variable cell.
    auto replacement=make(store,std::array<I64,1>{77});values=replacement;
    check(a::captured_at_assume_in_range(captured.value,0)==99,"rebind does not replace captured object");
    auto growing=make(store,std::array<I64,2>{1,2});auto old=a::capture(growing);
    for(I64 n=0;n<2048;++n)check(a::append(growing,n)==a::Status::ok,"append growth");
    check(old.value.length==2&&a::captured_at_assume_in_range(old.value,1)==2,"header survives element reallocation");
    check(a::size(growing).value==2050,"append does not enlarge old captured bound");
}
void item_pop_front_alias_and_captured_tail() {
    a::Store<EntityId> store;
    a::ItemArray null{};
    const auto absent=a::pop_front(null);
    check(bool(absent)&&absent.value==no_entity,"Null pop_front is typed Null success");
    auto empty=store.make_empty();check(bool(empty),"make empty pop source");
    const auto empty_front=a::pop_front(empty.value);
    check(bool(empty_front)&&empty_front.value==no_entity&&a::size(empty.value).value==0,"empty pop_front typed Null");
    auto values=make(store,std::array<EntityId,4>{2,no_entity,3,4});
    const auto alias=values;
    const auto captured=a::capture(values);check(bool(captured),"capture before pop_front");
    const auto highwater=values.node->slots.size();
    const auto first=a::pop_front(alias);
    check(bool(first)&&first.value==2&&a::size(values).value==3,"pop returns old first and mutates aliases");
    check(values.node->slots.size()==highwater,"pop retains initialized highwater cells");
    check(a::at(values,I64{0}).value==no_entity&&a::at(values,I64{1}).value==3&&a::at(values,I64{2}).value==4,"pop shifts ordered live prefix");
    check(captured.value.length==4&&a::captured_at_assume_in_range(captured.value,3)==4,"captured length still sees old tail");
    const auto null_element=a::pop_front(values);
    check(bool(null_element)&&null_element.value==no_entity&&a::size(alias).value==2,"popping actual Null element still removes one slot");
    check(a::captured_at_assume_in_range(captured.value,0)==3&&a::captured_at_assume_in_range(captured.value,2)==4,"capture reads live shifted slots after second pop");
    check(a::append(values,EntityId{9})==a::Status::ok&&a::captured_at_assume_in_range(captured.value,2)==9,"append reuses popped live slot");
    auto singleton=make(store,std::array<EntityId,1>{7});
    const auto one=a::capture(singleton);
    check(a::pop_front(singleton).value==7&&a::size(singleton).value==0,"singleton pop empties source");
    check(a::at(singleton,I64{0}).value==no_entity&&a::captured_at_assume_in_range(one.value,0)==7,"ordinary empty index and captured stale tail differ");
    check(a::pop_front(singleton).value==no_entity&&a::captured_at_assume_in_range(one.value,0)==7,"empty pop does not clear retained tail");
}
void actual_array_reset_and_family_separation() {
    a::Store<I64> numbers;a::Store<EntityId> items;
    auto ints=make(numbers,std::array<I64,2>{4,5});
    auto objects=make(items,std::array<EntityId,1>{2});
    check(numbers.active_arrays()==1&&items.active_arrays()==1,"actual stores independent");
    check(a::size(ints).value==2&&a::size(objects).value==1,"separate family values");
    const auto headers=numbers.retained_headers();
    numbers.reset();check(numbers.active_arrays()==0,"reset actual header prefix");
    // ints/captures from the old battle are invalid and MUST NOT be read here.
    auto fresh=numbers.make_empty();check(bool(fresh)&&a::size(fresh.value).value==0,"new battle real empty");
    check(numbers.retained_headers()==headers,"reset retains allocation without max-pool clearing");
    check(a::append(fresh.value,I64{8})==a::Status::ok&&a::at(fresh.value,I64{0}).value==8,"fresh prefix overwritten");
    check(a::size(objects).value==1,"reset one family does not touch another");
}
void item_pop_back_alias_and_capture() {
    a::Store<EntityId> store;
    check(a::pop_back(a::ItemArray{}).value==no_entity,"Null pop_back remains Source Null");
    auto values=make(store,std::array<EntityId,3>{2,3,no_entity});
    auto alias=values;
    auto captured=a::capture(values);
    const auto highwater=values.node->slots.size();
    check(a::pop_back(alias).value==no_entity&&a::size(values).value==2,"real Null tail still removes one slot");
    check(captured.value.length==3&&a::captured_at_assume_in_range(captured.value,2)==no_entity,"old loop length and popped physical tail survive");
    check(a::pop_back(values).value==3&&a::size(alias).value==1,"last element and aliases follow live len");
    check(a::captured_at_assume_in_range(captured.value,1)==3,"second popped cell is not cleared");
    check(a::append(alias,EntityId{9})==a::Status::ok&&a::captured_at_assume_in_range(captured.value,1)==9,"append overwrites retained physical cell");
    check(a::pop_back(values).value==9&&a::pop_back(values).value==2,"pop order follows current tail");
    check(a::pop_back(values).value==no_entity&&a::size(values).value==0,"empty pop leaves actual header empty");
    check(values.node->slots.size()==highwater&&a::captured_at_assume_in_range(captured.value,0)==2,"empty pop does not clear captured old prefix");
}
} // namespace
int main() {
    try {
        null_and_annotated_empty();alias_duplicate_and_indices();captured_live_cells();item_pop_front_alias_and_captured_tail();actual_array_reset_and_family_separation();item_pop_back_alias_and_capture();
        std::printf("{\"status\":\"passed\",\"passed\":true,\"kind\":\"typed_array_component\",\"checks\":%u,\"battles\":0,\"source_equivalence_claimed\":false}\n",checks);
        return 0;
    } catch(const std::exception& error) {
        std::printf("{\"status\":\"failed\",\"checks\":%u,\"reason\":\"%s\"}\n",checks,error.what());return 1;
    }
}
