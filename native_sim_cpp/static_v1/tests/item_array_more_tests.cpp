#include "../generator/typed_arrays.hpp"
#include "../generator/context_ref.hpp"
#include "../runtime/rng.hpp"
#include <array>
#include <cstdio>
#include <stdexcept>
#include <utility>

namespace {
unsigned checks=0;
void check(bool value,const char* label) {++checks;if(!value)throw std::runtime_error(label);}
}
namespace static_v1 {
// A component Host,not the battle kernel. The actual frozen fragment is
// instantiated below with the same Array Store and real RNG primitive types.
struct ArrayMoreHost {
    struct {RngStreams rng;} s;
    arrays::Store<EntityId> generated_item_arrays;
    struct RuleItemView {
        std::span<const EntityId> borrowed{};
        std::vector<EntityId> owned;
        bool owns=false;
        std::size_t size() const {return owns?owned.size():borrowed.size();}
    };
    bool good() const noexcept {return true;}
    void rule_array_status(arrays::Status status) {
        check(status==arrays::Status::ok,"Array resource status");
    }
    arrays::ItemArray rule_array_value(arrays::Result<arrays::ItemArray> value) {
        check(bool(value),"Array Store result");return value.value;
    }
    arrays::ItemArray rule_array_duplicate(arrays::ItemArray values) {
        return rule_array_value(generated_item_arrays.duplicate(values));
    }
#include "../generator/item_array_more_atoms.inc"
};
}
using namespace static_v1;
namespace {
template<std::size_t N> arrays::ItemArray make(ArrayMoreHost& h,const std::array<EntityId,N>& values) {
    return h.rule_array_value(h.generated_item_arrays.make(std::span<const EntityId>{values}));
}
template<std::size_t N> void prefix(arrays::ItemArray actual,const std::array<EntityId,N>& expected,const char* label) {
    check(!actual.is_null()&&actual.node->length==N,label);
    for(std::size_t n=0;n<N;++n)check(actual.node->slots[n]==expected[n],label);
}
void append_alias_self_and_old_tail() {
    ArrayMoreHost h;
    auto values=make(h,std::array<EntityId,3>{2,no_entity,4});auto alias=values;
    const auto before=arrays::capture(values);
    h.rule_item_array_append_more(values,alias);
    prefix(values,std::array<EntityId,6>{2,no_entity,4,2,no_entity,4},"self append old prefix exactly once");
    check(alias.same_storage(values)&&alias.node->length==6,"self append keeps live aliases");
    check(before.value.length==3&&arrays::captured_at_assume_in_range(before.value,2)==4,"self append does not enlarge captured bound");

    auto target=make(h,std::array<EntityId,5>{10,20,30,40,50});
    const auto captured=arrays::capture(target);
    arrays::erase_first(target,EntityId{10});arrays::erase_first(target,EntityId{20});arrays::erase_first(target,EntityId{30});
    auto source=make(h,std::array<EntityId,1>{7});const auto highwater=target.node->slots.size();
    h.rule_item_array_append_more(target,source);
    prefix(target,std::array<EntityId,3>{40,50,7},"append writes only the new live suffix");
    check(target.node->slots.size()==highwater,"append reuses existing highwater allocation");
    check(captured.value.length==5&&arrays::captured_at_assume_in_range(captured.value,2)==7&&
          arrays::captured_at_assume_in_range(captured.value,4)==50,"captured loop sees new suffix and retained old tail");
    prefix(source,std::array<EntityId,1>{7},"different source header not mutated");
    auto empty=h.rule_array_value(h.generated_item_arrays.make_empty());
    h.rule_item_array_append_more(target,empty);h.rule_item_array_append_more(target,{});
    h.rule_item_array_append_more({},source);h.rule_item_array_append_null_more(target);
    prefix(target,std::array<EntityId,3>{40,50,7},"empty and Null append are source noops");
}
void view_copy_and_bool_deep_identity() {
    ArrayMoreHost h;
    auto original=make(h,std::array<EntityId,3>{2,no_entity,4});
    auto shallow=h.rule_item_array_duplicate_more(original,false);
    auto deep=h.rule_item_array_duplicate_more(original,true);
    check(!shallow.same_storage(original)&&!deep.same_storage(original)&&!deep.same_storage(shallow),"duplicate always creates distinct Array header");
    arrays::erase_first(original,EntityId{2});
    prefix(shallow,std::array<EntityId,3>{2,no_entity,4},"shallow copy retains live prefix");
    prefix(deep,std::array<EntityId,3>{2,no_entity,4},"deep Bool does not clone Item objects");
    std::array<int,5> object_values{};object_values[2]=91;
    check(object_values[shallow.node->slots[0]]==91&&object_values[deep.node->slots[0]]==91,"copied Item IDs refer to the same object identity");
    check(h.rule_item_array_duplicate_more({},true).is_null(),"Null duplicate remains Null");

    ArrayMoreHost::RuleItemView borrowed;
    borrowed.borrowed={shallow.node->slots.data(),shallow.node->length};
    auto copied=h.rule_item_view_duplicate_more(borrowed,true);
    shallow.node->slots[0]=3;
    prefix(copied,std::array<EntityId,3>{2,no_entity,4},"borrowed View duplicate owns copied prefix");
    ArrayMoreHost::RuleItemView owned;owned.owns=true;owned.owned={4,3};
    auto owned_copy=h.rule_item_view_duplicate_more(owned);owned.owned[0]=2;
    prefix(owned_copy,std::array<EntityId,2>{4,3},"owned View duplicate independent of later View change");

    auto target=make(h,std::array<EntityId,2>{2,3});
    ArrayMoreHost::RuleItemView target_alias;
    target_alias.borrowed={target.node->slots.data(),target.node->length};
    h.rule_item_array_append_view_more(target,target_alias);
    prefix(target,std::array<EntityId,4>{2,3,2,3},"View alias snapshotted before target growth");
    ArrayMoreHost::RuleItemView empty;
    auto empty_copy=h.rule_item_view_duplicate_more(empty);
    check(!empty_copy.is_null()&&empty_copy.node->length==0,"empty View duplicate is fresh empty Array");
    h.rule_item_array_append_view_more(target,empty);
    prefix(target,std::array<EntityId,4>{2,3,2,3},"empty View append no change");
}
void math_reverse_shuffle() {
    ArrayMoreHost h;
    h.s.rng.core=RngStream::seeded(991);h.s.rng.math=RngStream::seeded(12345);
    const auto core_before=h.s.rng.core.get_state();const auto math_before=h.s.rng.math.get_state();
    check(math_before==10694831691143060119ULL,"fixed PCG seed fixture start");
    auto empty=h.rule_array_value(h.generated_item_arrays.make_empty());
    auto single=make(h,std::array<EntityId,1>{2});
    h.rule_item_array_math_shuffle_more({});h.rule_item_array_math_shuffle_more(empty);h.rule_item_array_math_shuffle_more(single);
    check(h.s.rng.math.get_state()==math_before,"Null/length0/length1 consume zero Math draws");
    check(h.s.rng.core.get_state()==core_before,"empty/singleton never consume Core");
    prefix(single,std::array<EntityId,1>{2},"singleton stays unchanged");

    auto values=make(h,std::array<EntityId,5>{2,3,4,5,6});const auto alias=values;
    const auto captured=arrays::capture(values);
    h.rule_item_array_math_shuffle_more(values);
    // Fixture from frozen PCG32 seed12345/sequence1442695040888963407:
    // words1321476956,17539747,3348728241,2863338820;reverse i4,3,2,1.
    prefix(values,std::array<EntityId,5>{6,4,2,5,3},"known reverse Math shuffle permutation");
    check(h.s.rng.math.get_state()==4665899913361710971ULL,"exact four Math words");
    check(h.s.rng.core.get_state()==core_before,"Core stream untouched by native shuffle");
    check(alias.same_storage(values)&&arrays::captured_at_assume_in_range(captured.value,0)==6,"shuffle visible through alias and captured live slots");

    auto forwarded=make(h,std::array<EntityId,5>{2,3,4,5,6});
    h.s.rng.math=RngStream::seeded(12345);
    h.rule_core_shuffle_engine_item_more(CoreRngRef{},forwarded);
    prefix(forwarded,std::array<EntityId,5>{6,4,2,5,3},"shuffleEngine forwards same Math algorithm");
    check(h.s.rng.math.get_state()==4665899913361710971ULL&&h.s.rng.core.get_state()==core_before,"shuffleEngine has no extra/Core draw");
}
}
int main() {
    try {
        append_alias_self_and_old_tail();view_copy_and_bool_deep_identity();math_reverse_shuffle();
        std::printf("{\"status\":\"passed\",\"passed\":true,\"kind\":\"item_array_more_component\",\"checks\":%u,\"battles\":0,\"source_equivalence_claimed\":false}\n",checks);
        return 0;
    } catch(const std::exception& error) {
        std::printf("{\"status\":\"failed\",\"checks\":%u,\"reason\":\"%s\"}\n",checks,error.what());return 1;
    }
}
