#include "../generator/typed_dicts.hpp"
#include <array>
#include <bit>
#include <cstdio>
#include <limits>
#include <stdexcept>

namespace d=static_v1::dicts;
namespace a=static_v1::arrays;
using static_v1::EntityId;
using static_v1::I64;
using static_v1::F64;
using static_v1::no_entity;
static_assert(d::Family<EntityId,EntityId> && d::Family<I64,F64>);
static_assert(d::Family<EntityId,I64> && d::Family<EntityId,bool>);
static_assert(d::Family<EntityId,F64>);
static_assert(!d::Family<I64,I64> && !d::Family<F64,I64>);
template<class Dict,class Value> concept AcceptsObjectSet=requires(Dict dict,Value value) {
    d::set(dict,EntityId{2},value);
};
static_assert(AcceptsObjectSet<d::ItemIndexDict,I64> && AcceptsObjectSet<d::ItemBoolDict,bool>);
static_assert(!AcceptsObjectSet<d::ItemIndexDict,bool> && !AcceptsObjectSet<d::ItemBoolDict,I64>);
static_assert(!std::is_convertible_v<d::ItemIndexDict,d::ItemBoolDict>);
static_assert(!std::is_convertible_v<d::ItemFloatDict,d::FloatDict>);
static_assert(AcceptsObjectSet<d::ItemFloatDict,F64> && !AcceptsObjectSet<d::ItemFloatDict,I64>);
namespace {
unsigned checks=0;
void check(bool value,const char* message) { ++checks;if(!value)throw std::runtime_error(message); }
template<class K,class V>d::Ref<K,V> fresh(d::Store<K,V>& store) {
    auto made=store.make_empty();check(bool(made),"make real empty Dict");return made.value;
}
std::uint64_t bits(F64 value) { return std::bit_cast<std::uint64_t>(value); }

void null_and_missing() {
    d::FloatStore floats;
    d::FloatDict null{};
    check(null.is_null(),"Null ref");
    check(d::lookup(null,I64{101}).status==d::Status::null_result,"Null lookup not zero");
    check(d::get_or(null,I64{101},F64{7}).status==d::Status::null_result,"Null receiver ignores get default");
    check(!d::size(null)&&!d::empty(null)&&!d::contains(null,I64{101}),"Null fixed getters fail");
    check(!d::erase(null,I64{101}),"Null erase is not Bool true");
    int evaluated=0;
    const auto amount=[&]()->F64{++evaluated;return -0.5;};
    check(d::set(null,I64{101},amount())==d::Status::ok&&evaluated==1,"Null set preserves argument evaluation");
    check(d::clear(null)==d::Status::ok,"Null clear void no-op");
    auto real=fresh(floats);
    check(!real.is_null()&&!real.same_storage(null),"fresh empty distinct from Null");
    check(d::size(real).value==0&&d::empty(real).value,"empty getters");
    check(d::lookup(real,I64{101}).status==d::Status::missing_key,"missing F64 explicit failure");
    check(d::get_or(real,I64{101},F64{-0.5}).value==-0.5,"explicit default copied");
    check(d::erase(real,I64{101}).value,"real Dict erase absent true");
    a::Store<I64> key_store;
    check(!d::keys(null,key_store)&&key_store.active_arrays()==0,"Null keys not invented empty");

    d::ItemStore items;auto objects=fresh(items);
    check(d::lookup(objects,no_entity).status==d::Status::missing_key,"absent Null key is missing");
    check(d::get_item(objects,no_entity).value==no_entity,"missing object projects source Null");
    check(d::get_item(d::ItemDict{},EntityId{4}).value==no_entity,"Null object lookup projection");
    check(d::set(objects,no_entity,no_entity)==d::Status::ok,"Null key/value legal");
    check(d::contains(objects,no_entity).value,"stored Null key exists");
    auto stored=d::lookup(objects,no_entity);
    check(bool(stored)&&stored.value==no_entity,"stored Null value is successful lookup");
    check(d::get_or(objects,no_entity,EntityId{9}).value==no_entity,"stored Null does not select default");
    check(d::get_or(objects,EntityId{2},EntityId{9}).value==9,"object missing explicit default");
}

void ordered_alias_and_snapshots() {
    d::ItemStore store;auto dict=fresh(store);auto alias=dict;
    a::Store<EntityId> keys;
    check(d::set(dict,EntityId{4},EntityId{5})==d::Status::ok,"first insert");
    check(d::set(dict,no_entity,EntityId{6})==d::Status::ok,"insert Null key");
    check(d::set(dict,EntityId{2},no_entity)==d::Status::ok,"insert Null value");
    auto before=d::keys(dict,keys);check(bool(before),"keys snapshot");
    auto captured=a::capture(before.value);check(bool(captured),"foreach captures keys Array");
    check(d::set(alias,EntityId{4},EntityId{99})==d::Status::ok,"replace existing via alias");
    check(d::size(dict).value==3&&d::lookup(dict,EntityId{4}).value==99,"alias value updated without duplicate");
    auto after_replace=d::keys(dict,keys);check(bool(after_replace),"second independent keys");
    check(!after_replace.value.same_storage(before.value),"each keys call fresh Array");
    for(I64 i=0;i<3;++i)check(a::at(before.value,i).value==a::at(after_replace.value,i).value,"replacement retains first key order");
    check(d::erase(alias,no_entity).value,"erase Null key");
    check(d::set(dict,no_entity,EntityId{7})==d::Status::ok,"reinsert erased key at end");
    auto reordered=d::keys(dict,keys);check(bool(reordered),"reordered snapshot");
    check(a::at(reordered.value,I64{0}).value==4&&a::at(reordered.value,I64{1}).value==2&&a::at(reordered.value,I64{2}).value==no_entity,"erase shifts and reinsert appends");
    check(a::captured_at_assume_in_range(captured.value,1)==no_entity,"old iteration keeps erased key snapshot");
    check(d::clear(alias)==d::Status::ok&&d::size(dict).value==0,"clear visible to aliases");
    check(a::size(before.value).value==3&&a::at(before.value,I64{0}).value==4,"clear leaves prior keys unchanged");
    check(d::set(dict,EntityId{8},EntityId{9})==d::Status::ok,"reuse cleared header");
    check(a::size(reordered.value).value==3&&a::at(reordered.value,I64{0}).value==4,"later insert cannot change snapshot");
    // Array keys are independently mutable; they never alias Dict entries.
    a::erase_first(before.value,EntityId{4});
    check(d::contains(dict,EntityId{8}).value&&d::size(dict).value==1,"mutating keys does not mutate Dict");
    check(a::size(after_replace.value).value==3,"keys Arrays do not alias each other");
}

void header_lifetime_and_reset() {
    d::ItemStore store;auto first=fresh(store);auto second=fresh(store);
    check(!first.same_storage(second),"two instances independent");
    d::set(first,EntityId{2},EntityId{3});d::set(second,EntityId{2},EntityId{4});
    const auto* header=first.node;
    for(unsigned i=0;i<1024;++i) {
        auto extra=store.make_empty();check(bool(extra),"header vector growth");
    }
    check(first.node==header&&d::lookup(first,EntityId{2}).value==3,"Ref survives Store header vector growth");
    for(unsigned i=10;i<2058;++i)check(d::set(first,EntityId(i),EntityId(i+1))==d::Status::ok,"entry vector growth");
    check(d::lookup(first,EntityId{2}).value==3&&d::lookup(second,EntityId{2}).value==4,"stable independent header after entry realloc");
    auto rebound=first;rebound=second;
    check(rebound.same_storage(second)&&!rebound.same_storage(first),"Ref rebind does not mutate header");
    const auto retained=store.retained_headers();
    a::Store<EntityId> arrays;auto snapshot=d::keys(first,arrays);check(bool(snapshot),"snapshot before Dict reset");
    store.reset(); // Old Dict refs expire; do not read them after this point.
    check(store.active_dicts()==0&&store.retained_headers()==retained,"reset clears actual prefix retains allocation");
    auto next=fresh(store);
    check(next.node==header&&d::size(next).value==0&&!d::contains(next,EntityId{2}).value,"new battle header reused as empty");
    check(a::size(snapshot.value).value==2049&&a::at(snapshot.value,I64{0}).value==2,"separate Array snapshot survives Dict-only reset");
    arrays.reset(); // All old keys refs now also expire.
    auto next_keys=d::keys(next,arrays);
    check(bool(next_keys)&&a::size(next_keys.value).value==0,"next battle keys no stale entries");
}

void float_copy_and_two_amulets() {
    d::FloatStore store;auto first=fresh(store);auto second=fresh(store);
    for(I64 buff=101;buff<=107;++buff) {
        check(d::set(first,buff,F64{0})==d::Status::ok,"prepare first seven present zeros");
        check(d::set(second,buff,F64{0})==d::Status::ok,"prepare second seven present zeros");
    }
    // Runtime arithmetic is intentionally outside the Dict layer. Copy the
    // source callback's negative carry unchanged, never floor/clamp it here.
    const F64 negative_carry=-0.5;
    check(d::set(first,I64{101},negative_carry)==d::Status::ok,"write negative carry");
    check(bits(d::lookup(first,I64{101}).value)==bits(negative_carry),"negative carry exact bits");
    check(d::lookup(second,I64{101}).value==0&&d::lookup(first,I64{102}).value==0,"instances and stack keys independent");
    const std::array<F64,5> values{-0.0,0.0,-0.25,std::numeric_limits<F64>::denorm_min(),9007199254740992.0};
    for(std::size_t i=0;i<values.size();++i) {
        check(d::set(first,I64{200+I64(i)},values[i])==d::Status::ok,"copy F64 payload");
        check(bits(d::lookup(first,I64{200+I64(i)}).value)==bits(values[i]),"no extra FP operation/coercion on copy");
    }
    const auto maximum=std::numeric_limits<I64>::max();
    const auto minimum=std::numeric_limits<I64>::min();
    d::set(first,maximum,F64{1});d::set(first,minimum,F64{2});
    check(d::lookup(first,maximum).value==1&&d::lookup(first,minimum).value==2,"full I64 key equality");
    a::Store<I64> keys;auto snapshot=d::keys(first,keys);check(bool(snapshot),"integer key snapshot");
    d::clear(first);
    check(a::size(snapshot.value).value==14&&a::at(snapshot.value,I64{0}).value==101&&a::at(snapshot.value,I64{6}).value==107,"clear retains key snapshot order");
    check(d::size(second).value==7&&d::lookup(second,I64{101}).value==0,"clear only selected instance");
}

void capacity_failure_is_not_success() {
    d::FloatStore store(d::Limits{2,2});auto first=fresh(store);auto second=fresh(store);
    auto absent=store.make_empty();
    check(!absent&&absent.status==d::Status::capacity&&absent.value.is_null(),"header capacity failure returns no Ref");
    check(store.active_dicts()==2,"header failure does not publish active header");
    check(d::set(first,I64{101},F64{-0.5})==d::Status::ok&&d::set(first,I64{102},F64{0.25})==d::Status::ok,"fill actual capacity");
    a::Store<I64> arrays;auto old_keys=d::keys(first,arrays);check(bool(old_keys),"keys before insertion failure");
    check(d::set(first,I64{103},F64{7})==d::Status::capacity,"new key capacity explicit failure");
    check(d::size(first).value==2&&!d::contains(first,I64{103}).value,"failure does not truncate or append");
    check(d::lookup(first,I64{101}).value==-0.5&&d::lookup(first,I64{102}).value==0.25,"failure preserves values");
    check(a::size(old_keys.value).value==2&&a::at(old_keys.value,I64{0}).value==101,"failure preserves previous snapshot");
    check(d::set(first,I64{101},F64{-0.25})==d::Status::ok,"existing replacement permitted at capacity");
    check(d::size(first).value==2&&d::lookup(first,I64{101}).value==-0.25,"replacement not extra key");
    check(d::size(second).value==0,"other Dict not changed by failure");
    d::clear(first);check(d::set(first,I64{103},F64{1})==d::Status::ok,"clear releases logical entry capacity");
    store.reset();auto next=fresh(store);check(d::size(next).value==0,"reset after resource error starts clean");
    d::ItemStore zero(d::Limits{1,0});auto empty=fresh(zero);
    check(d::set(empty,no_entity,no_entity)==d::Status::capacity&&d::empty(empty).value,"zero entry capacity fails without fake Null key");
}

template<class V> void object_family_prefix_and_failure(d::Store<EntityId,V>& store,V first_value,V second_value) {
    auto first=fresh(store);auto alias=first;
    check(d::set(first,no_entity,first_value)==d::Status::ok,"new family stores Null key");
    check(d::set(first,EntityId{0},second_value)==d::Status::ok,"Character0 distinct key");
    check(d::set(first,EntityId{1},first_value)==d::Status::ok,"Character1 distinct key");
    check(d::size(first).value==3&&d::contains(first,no_entity).value&&d::contains(first,EntityId{0}).value,
          "Null and both Character keys remain distinct");
    check(d::set(alias,EntityId{0},first_value)==d::Status::ok&&d::lookup(first,EntityId{0}).value==first_value,
          "duplicate replaces exact value through alias");
    check(first.node->slots[0].key==no_entity&&first.node->slots[1].key==0&&first.node->slots[2].key==1,
          "duplicate replacement preserves first insertion order");
    check(d::set(first,EntityId{2},second_value)==d::Status::capacity&&d::size(first).value==3,
          "new family failed insertion preserves live prefix");
    auto second=fresh(store);check(!second.same_storage(first),"fresh assignment allocates new header");
    check(d::set(second,EntityId{8},second_value)==d::Status::ok,"fresh header accepts independent value");
    first=second;
    check(d::size(alias).value==3&&d::lookup(alias,no_entity).value==first_value,
          "whole Ref assignment retains old alias content");
    d::clear(alias);check(d::empty(alias).value&&d::size(first).value==1,"clear changes only its live aliased header");
    const auto high=store.retained_headers();
    store.reset(); // All old refs expire,including aliases.
    auto next=fresh(store);check(d::empty(next).value,"new family reset clears actual prefix");
    d::set(next,EntityId{4},first_value);
    store.reset(); // Shrink materialized prefix from two headers to one.
    next=fresh(store);auto expanded=fresh(store);
    check(d::empty(next).value&&d::empty(expanded).value&&store.retained_headers()==high,
          "shrink then expand cannot revive old entries");
    check(!store.make_empty()&&store.active_dicts()==2,"new family header capacity failure publishes nothing");
}

void object_index_and_bool_families() {
    d::ItemIndexStore indices(d::Limits{2,3});
    object_family_prefix_and_failure(indices,I64{0},std::numeric_limits<I64>::max());
    d::ItemBoolStore flags(d::Limits{2,3});
    object_family_prefix_and_failure(flags,false,true);
    d::ItemIndexStore exact;auto dict=fresh(exact);
    check(d::set(dict,EntityId{2},std::numeric_limits<I64>::min())==d::Status::ok,
          "index family copies full signed I64");
    check(d::lookup(dict,EntityId{2}).value==std::numeric_limits<I64>::min(),"index family no Bool or Float coercion");
    check(d::lookup(dict,EntityId{3}).status==d::Status::missing_key,"missing index never succeeds with0");
    d::ItemBoolStore boolean;auto bools=fresh(boolean);
    check(d::set(bools,EntityId{2},false)==d::Status::ok&&d::contains(bools,EntityId{2}).value,
          "stored Boolfalse is a present key");
    check(d::lookup(bools,EntityId{3}).status==d::Status::missing_key,"missing Bool not stored false");
}
} // namespace
int main() {
    try {
        null_and_missing();ordered_alias_and_snapshots();header_lifetime_and_reset();
        float_copy_and_two_amulets();capacity_failure_is_not_success();object_index_and_bool_families();
        std::printf("{\"passed\":true,\"checks\":%u,\"battles\":0,\"source_equivalence_claimed\":false}\n",checks);
        return 0;
    } catch(const std::exception& error) {
        std::fprintf(stderr,"typed_dicts: %s (checks=%u)\n",error.what(),checks);return 1;
    }
}
