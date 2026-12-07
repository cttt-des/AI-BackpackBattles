#include "../generator/ring_effects.hpp"
#include "../generator/typed_arrays.hpp"
#include <array>
#include <cstdio>
#include <limits>
#include <stdexcept>

using static_v1::I64;
namespace r=static_v1::ring_effects;
namespace ring_effects=static_v1::ring_effects;
namespace a=static_v1::arrays;
template<class T> concept RingKey=requires(r::EffectMap m,T k) { r::map_get(m,k);r::map_contains(m,k); };
template<class T> concept RingIntWrite=requires(r::EffectStore& s,r::EffectRef v,T n) { s.set_stack(v,n);s.set_trigger(v,n); };
static_assert(RingKey<I64> && !RingKey<bool> && !RingKey<double>);
static_assert(RingIntWrite<I64> && !RingIntWrite<bool> && !RingIntWrite<double>);
static_assert(!std::is_convertible_v<r::EffectRef,static_v1::EntityId>);
namespace {
unsigned checks=0;
void check(bool value,const char* message) { ++checks;if(!value)throw std::runtime_error(message); }
template<class T>T value(r::Result<T> result) {check(bool(result),"successful primitive result");return result.value;}

// Only Runtime's stop/Domain plumbing is mocked. All container, record,
// capture and atom code below is real. Callback scheduling/stack business and
// generated MagicRing leaves are NOT implemented by this fixture.
struct Host {
    enum class Domain { unsupported,capacity };
    [[noreturn]] void stop(Domain,unsigned) {throw std::runtime_error("Host stop");}
    #include "../generator/ring_effects_atoms.inc"
};

void records_and_identity() {
    r::EffectStore store;
    auto first=value(store.make());auto alias=first;auto second=value(store.make());
    check(first.id==0&&!first.is_null()&&first!=second,"ID0 is a live object, distinct from Null and another equal object");
    check(value(store.stack(first))==0&&value(store.trigger(first))==0,"both annotated Int fields initialize to Int0");
    store.set_stack(first,I64{101});store.set_trigger(first,I64{3});
    check(value(store.stack(alias))==101&&value(store.trigger(alias))==3,"record updates visible through object alias");
    for(unsigned i=0;i<1024;++i)value(store.make());
    check(value(store.stack(first))==101&&value(store.trigger(first))==3,"IDs survive record vector reallocation");
    store.set_stack(alias,std::numeric_limits<I64>::min());store.set_trigger(alias,std::numeric_limits<I64>::max());
    check(value(store.stack(first))==std::numeric_limits<I64>::min()&&value(store.trigger(first))==std::numeric_limits<I64>::max(),"two fields copy full I64, no clamp or Float conversion");
    check(value(store.stack(second))==0&&value(store.trigger(second))==0,"other equal record not aliased");
    check(store.stack({}).status==r::Status::null_result&&store.trigger({}).status==r::Status::null_result,"Null numeric getters are failures, never Int0");
    check(store.stack(r::EffectRef{999999}).status==r::Status::invalid_ref,"unallocated nonNull ID rejected");
    check(store.set_trigger(r::EffectRef{999999},I64{1})==r::Status::invalid_ref,"invalid ID write rejected");
    int evaluated=0;
    check(store.set_stack({},[&]()->I64{++evaluated;return 7;}())==r::Status::ok&&evaluated==1,"Null void writer preserves argument evaluation");
}

void array_aliases_and_captured_tail() {
    r::EffectStore effects;r::ArrayStore arrays;
    const auto x=value(effects.make()),y=value(effects.make()),z=value(effects.make());
    const std::array input{x,y,z};auto arr=value(arrays.make(input));auto alias=arr;
    auto cap=value(r::capture(arr));check(cap.length==3,"loop captures source length once");
    check(r::remove_at(alias,I64{-1})==r::Status::ok&&value(r::size(arr))==3,"remove negative index does not wrap");
    check(value(r::at(arr,I64{-1}))==z,"ordinary index negative wraps");
    r::remove_at(alias,I64{1});
    check(value(r::size(arr))==2&&value(r::at(arr,I64{1}))==z,"remove shifts live prefix through alias");
    check(r::captured_at_assume_in_range(cap,1)==z&&r::captured_at_assume_in_range(cap,2)==z,"captured loop reads shifted slot and retained physical tail");
    r::clear(arr);
    check(value(r::empty(alias))&&r::captured_at_assume_in_range(cap,0)==x&&r::captured_at_assume_in_range(cap,2)==z,"clear keeps captured initialized old tail");
    r::append(arr,y);
    check(r::captured_at_assume_in_range(cap,0)==y&&r::captured_at_assume_in_range(cap,2)==z,"new live write changes only its physical slot");
    for(unsigned i=0;i<512;++i)r::append(alias,z);
    check(r::captured_at_assume_in_range(cap,0)==y&&cap.length==3,"capture resolves stable header after slot reallocation");
    auto dup=value(arrays.duplicate(arr));check(!dup.same_storage(arr),"duplicate has fresh Array header");
    effects.set_stack(y,I64{110});
    check(value(effects.stack(value(r::at(dup,I64{0}))))==110,"duplicate copies object identities, not records");
    r::clear(dup);r::append(dup,x);r::append(dup,x);r::append(dup,{});
    check(value(r::size(dup))==3&&value(r::at(dup,I64{2})).is_null(),"duplicates and typed Null element preserved");
    r::append_array(dup,dup);
    check(value(r::size(dup))==6&&value(r::at(dup,I64{3}))==x&&value(r::at(dup,I64{5})).is_null(),"self append_array captures old prefix once");
    check(value(r::contains(dup,x))&&!value(r::contains(dup,z)),"Effect Array membership compares object identity");
    const auto old_header=arr.node;
    for(unsigned i=0;i<256;++i)value(arrays.make_empty());
    check(arr.node==old_header&&value(r::at(arr,I64{0}))==y,"header survives header pool growth");
}

void absent_null_and_presence() {
    r::ArrayStore arrays;r::MapStore maps;r::EffectStore effects;
    const auto x=value(effects.make());auto map=value(maps.make_empty());auto map_alias=map;
    for(I64 key=0;key<4;++key) {
        check(!value(r::map_contains(map,key)),"all four keys initially absent");
        const auto bucket=value(r::map_get(map,key));
        check(bucket.is_null()&&value(r::capture(bucket)).length==0,"absent lookup produces Null EffectArray; foreach zero");
    }
    check(!r::size(r::EffectArray{})&&!r::empty(r::EffectArray{}),"Effect Null size/empty remain failures");
    check(!a::capture(a::IntArray{}),"existing IntArray Null iteration remains rejected");
    check(value(r::capture(r::EffectArray{})).length==0&&!r::captured_at(value(r::capture(r::EffectArray{})),0),"zero Null capture cannot be read");
    check(value(r::at(r::EffectArray{},I64{0})).is_null(),"Effect Null/out-of-range indexing returns typed object Null");
    int evaluated=0;
    check(r::append({},[&](){++evaluated;return x;}())==r::Status::ok&&evaluated==1,"Null append preserves evaluated effect argument");
    r::map_set(map,I64{2},{});
    check(value(r::map_contains(map_alias,I64{2}))&&value(r::map_get(map,I64{2})).is_null(),"present Null bucket differs from missing key");
    const auto count=arrays.active_arrays();
    check(r::dict_append(map,I64{2},x,arrays)==r::Status::ok&&arrays.active_arrays()==count,"dictAppend present Null bucket appends to Null, no fresh header");
    r::dict_append(map,I64{1},x,arrays);auto old=value(r::map_get(map,I64{1}));
    r::dict_append(map_alias,I64{1},x,arrays);
    check(value(r::size(old))==2&&value(r::at(old,I64{0}))==x&&value(r::at(old,I64{1}))==x,"dictAppend existing bucket preserves duplicate/source order");
    r::clear(map_alias);
    check(!value(r::map_contains(map,I64{1}))&&!value(r::map_contains(map,I64{2}))&&value(r::size(old))==2,"map clear drops keys and preserves old Array alias");
    r::dict_append(map,I64{1},x,arrays);auto fresh=value(r::map_get(map,I64{1}));
    check(!fresh.same_storage(old)&&value(r::size(fresh))==1&&value(r::size(old))==2,"reinsert allocates fresh bucket, not recycled old header");
    auto replacement=value(arrays.make_empty());r::map_set(map,I64{1},replacement);
    check(value(r::map_get(map,I64{1})).same_storage(replacement)&&value(r::size(fresh))==1,"whole bucket assignment retains old aliases");
    check(!value(r::map_contains(r::EffectMap{},I64{0}))&&value(r::map_get(r::EffectMap{},I64{0})).is_null(),"Source in/index on Null map projects false/Null");
    const auto before=arrays.active_arrays();
    r::dict_append({},I64{0},x,arrays);
    check(arrays.active_arrays()==before+1,"Null dictAppend still constructs missing-branch RHS before ignored assignment");
    for(const I64 key:{I64{-1},I64{4},std::numeric_limits<I64>::max()}) {
        check(r::map_get(map,key).status==r::Status::key_domain&&r::map_contains(map,key).status==r::Status::key_domain,"out-of-domain map keys do not alias a bucket");
        const auto n=arrays.active_arrays();
        check(r::dict_append(map,key,x,arrays)==r::Status::key_domain&&arrays.active_arrays()==n,"rejected key publishes/allocates nothing");
    }
}

void callback_reentry_and_reset() {
    Host h;auto map=h.rule_ring_effect_map_empty();auto effects=h.rule_ring_effect_array_empty();
    auto x=h.rule_ring_effect_new(),y=h.rule_ring_effect_new();
    h.rule_ring_effect_set_stack(x,I64{101});h.rule_ring_effect_set_stack(y,I64{102});
    h.rule_ring_effect_array_append(effects,x);h.rule_ring_effect_array_append(effects,y);
    h.rule_ring_effect_dict_append(map,I64{0},x);h.rule_ring_effect_dict_append(map,I64{0},y);
    const auto old=h.rule_ring_effect_map_get(map,I64{0});const auto cap=h.rule_ring_effect_array_capture(old);
    std::array<I64,2> observed{};
    for(std::uint32_t i=0;i<cap.length;++i) {
        const auto effect=r::captured_at_assume_in_range(cap,i);
        observed[i]=h.rule_ring_effect_stack(effect);
        if(i==0) {
            h.rule_ring_effect_map_clear(map);
            h.rule_ring_effect_array_clear(effects);
            h.rule_ring_effect_dict_append(map,I64{0},x);
            h.rule_ring_effect_set_stack(y,I64{110});
        }
    }
    check(observed==std::array<I64,2>{101,110},"nested clear/rebuild preserves old captured bucket and later live object mutation");
    check(h.rule_ring_effect_array_size(old)==2&&h.rule_ring_effect_array_size(h.rule_ring_effect_map_get(map,I64{0}))==1,"old and rebuilt bucket headers isolated");
    const auto* array_header=effects.node;const auto* map_header=map.node;
    const auto nr=h.generated_ring_effect_records.retained_records(),na=h.generated_ring_effect_arrays.retained_headers(),nm=h.generated_ring_effect_maps.retained_headers();
    h.rule_ring_effects_reset(); // Every old ID/Array/Map/Capture now expires.
    check(h.generated_ring_effect_records.active_records()==0&&h.generated_ring_effect_arrays.active_arrays()==0&&h.generated_ring_effect_maps.active_maps()==0,"one workspace reset releases all active prefixes");
    auto next_effect=h.rule_ring_effect_new();auto next_array=h.rule_ring_effect_array_empty();auto next_map=h.rule_ring_effect_map_empty();
    check(next_effect.id==0&&h.rule_ring_effect_stack(next_effect)==0&&h.rule_ring_effect_trigger(next_effect)==0,"reused record initialized afresh");
    check(next_array.node==array_header&&next_map.node==map_header&&h.rule_ring_effect_array_size(next_array)==0&&!h.rule_ring_effect_map_contains(next_map,I64{0}),"reused physical headers have no live old entries");
    check(nr==h.generated_ring_effect_records.retained_records()&&na==h.generated_ring_effect_arrays.retained_headers()&&nm==h.generated_ring_effect_maps.retained_headers(),"reset retains allocation high-water");
    bool stopped=false;try { h.rule_ring_effect_stack({}); }catch(const std::runtime_error&) {stopped=true;}
    check(stopped,"atom numeric Null failure uses real Host stop boundary");
}

void bounded_failures() {
    r::Limits limits;limits.records=1;limits.arrays=2;limits.maps=1;limits.elements_per_array=2;
    r::EffectStore records(limits);auto x=value(records.make());
    check(!records.make()&&records.active_records()==1,"record resource failure cannot publish fabricated ID");
    r::ArrayStore arrays(limits);auto first=value(arrays.make_empty());auto second=value(arrays.make_empty());
    check(!arrays.make_empty()&&arrays.active_arrays()==2,"array header failure cannot publish Null success");
    r::append(first,x);r::append(first,x);r::append(second,{});
    const auto cap=value(r::capture(first));
    check(r::append(first,{})==r::Status::capacity&&r::append_array(first,second)==r::Status::capacity,"element capacity explicit, no truncation");
    check(value(r::size(first))==2&&r::captured_at_assume_in_range(cap,1)==x&&value(r::size(second))==1,"failed append leaves source/target/capture unchanged");
    r::MapStore maps(limits);auto map=value(maps.make_empty());check(!maps.make_empty(),"map header capacity failure");
    check(r::dict_append(map,I64{0},x,arrays)==r::Status::capacity&&!value(r::map_contains(map,I64{0})),"failed missing bucket allocation publishes no key");
    r::map_set(map,I64{1},first);
    check(r::dict_append(map,I64{1},x,arrays)==r::Status::capacity&&value(r::size(first))==2,"existing bucket failure preserves present key/live prefix");
    r::Limits zero;zero.elements_per_array=0;
    r::ArrayStore no_elements(zero);r::MapStore other_maps;auto other=value(other_maps.make_empty());
    check(r::dict_append(other,I64{3},x,no_elements)==r::Status::capacity&&no_elements.active_arrays()==0&&!value(r::map_contains(other,I64{3})),"zero element capacity allocates no orphan header/key");
    arrays.reset();records.reset();maps.reset();
    auto clean=value(arrays.make_empty());check(value(r::size(clean))==0,"reset after capacity stop gives clean new battle");
}
}
int main() {
    try {
        records_and_identity();array_aliases_and_captured_tail();absent_null_and_presence();
        callback_reentry_and_reset();bounded_failures();
        std::printf("{\"passed\":true,\"checks\":%u,\"battles\":0,\"source_equivalence_claimed\":false,\"record_bytes\":%zu,\"effect_ref_bytes\":%zu,\"array_header_bytes\":%zu,\"map_header_bytes\":%zu}\n",checks,sizeof(r::Record),sizeof(r::EffectRef),sizeof(r::detail::ArrayNode),sizeof(r::detail::MapNode));
        return 0;
    } catch(const std::exception& error) {std::fprintf(stderr,"ring_effects: %s (checks=%u)\n",error.what(),checks);return 1;}
}
