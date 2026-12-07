// Thin Host executing the ACTUAL dict_atoms.inc and frame::flush_combat_end.
// No generated item rules,DLL,random draws or complete battle are exercised.
#include "../generator/typed_dicts.hpp"
#include "../generator/context_ref.hpp"
#include "../generator/services_ref.hpp"
#include "../generator/origin_ref.hpp"
#include "../runtime/frame_runtime.hpp"
#include <array>
#include <bit>
#include <cstdio>
#include <immintrin.h>
#include <span>
#include <stdexcept>
#include <vector>

using namespace static_v1;
namespace d=static_v1::dicts;
namespace a=static_v1::arrays;
namespace {
unsigned checks=0;
void check(bool result,const char* message) {++checks;if(!result)throw std::runtime_error(message);}
std::uint64_t bits(F64 value) {return std::bit_cast<std::uint64_t>(value);}

struct DictHost {
    enum class Domain {none,capacity,unsupported};
    d::ItemStore generated_item_dicts;
    d::FloatStore generated_float_dicts;
    d::ItemIndexStore generated_item_index_dicts;
    d::ItemBoolStore generated_item_bool_dicts;
    d::ItemFloatStore generated_rope_float_dicts;
    d::Status generated_dict_status=d::Status::ok;
    d::ItemDict context_cube_advanced{};
    d::ItemFloatDict context_rope_speedups{};
    a::Store<EntityId> generated_item_arrays;
    a::Store<I64> generated_int_arrays;
    Domain domain=Domain::none;
    unsigned code=0;
    bool valid=true;
    explicit DictHost(const d::Limits& item_limits={},const d::Limits& float_limits={},
                      const d::Limits& index_limits={},const d::Limits& bool_limits={}):
        generated_item_dicts(item_limits),generated_float_dicts(float_limits),
        generated_item_index_dicts(index_limits),generated_item_bool_dicts(bool_limits) {reset();}
    void stop(Domain value,unsigned reason) {if(valid){domain=value;code=reason;}valid=false;}
    void reset() {
        valid=true;domain=Domain::none;code=0;
        generated_item_arrays.reset();generated_int_arrays.reset();
        reset_generated_dict_runtime();
    }
#include "../generator/dict_atoms.inc"
};

void canonical_context_and_two_instances() {
    DictHost h;
    check(h.valid&&h.generated_item_dicts.active_dicts()==1,"Context owns one fresh empty Dict before items");
    auto canonical=h.rule_context_cube_advanced(ContextRef{});
    auto alias=h.rule_context_cube_advanced(ContextRef{});
    check(!canonical.is_null()&&canonical.same_storage(alias),"Context reads return the SAME nonnull Node");
    auto item_state=h.rule_item_dict_empty();
    auto first=h.rule_float_dict_empty();auto second=h.rule_float_dict_empty();
    check(!item_state.same_storage(canonical),"ordinary ItemDict is independent of Context");
    check(!first.same_storage(second),"two actual instance FloatDicts are independent");
    h.rule_dict_set(canonical,EntityId{2},EntityId{3});
    h.rule_dict_set(first,I64{101},F64{-0.25});
    h.rule_dict_set(second,I64{101},F64{0.5});
    check(h.rule_dict_lookup(alias,EntityId{2})==3,"Context alias sees live write");
    auto first_alias=first;
    h.rule_dict_set(first_alias,I64{101},F64{-0.5});
    check(bits(h.rule_dict_lookup(first,I64{101}))==bits(-0.5),"instance alias shares its Node");
    check(bits(h.rule_dict_lookup(second,I64{101}))==bits(0.5),"other instance value survives alias write");
    h.clear_context_cube_advanced();
    check(h.rule_dict_empty(alias),"end clear empties the same Context Node");
    check(bits(h.rule_dict_lookup(first,I64{101}))==bits(-0.5)&&
          bits(h.rule_dict_lookup(second,I64{101}))==bits(0.5),"Context end clear does not reset per-item maps");
    const auto retained_items=h.generated_item_dicts.retained_headers();
    const auto retained_floats=h.generated_float_dicts.retained_headers();
    // No old Ref is used after reset;cross-battle use is outside the contract.
    h.reset();
    check(h.valid&&h.generated_dict_status==d::Status::ok,"battle reset clears sticky status");
    check(h.generated_item_dicts.active_dicts()==1&&h.generated_float_dicts.active_dicts()==0,
          "new battle has just the Context map,not maximum or historical active size");
    check(h.generated_item_dicts.retained_headers()==retained_items&&
          h.generated_float_dicts.retained_headers()==retained_floats,"reset retains allocated headers without whole-capacity construction");
    check(h.rule_dict_empty(h.rule_context_cube_advanced(ContextRef{})),"next Context starts empty");
}

void source_null_missing_and_defaults() {
    DictHost h;auto items=h.rule_item_dict_empty();
    check(h.rule_dict_lookup(items,EntityId{2})==no_entity&&h.valid,"missing Item index is Source Null");
    check(h.rule_dict_lookup(d::ItemDict{},EntityId{2})==no_entity&&h.valid,"Null Item receiver projects Source Null");
    int evaluated=0;
    auto fallback=[&]()->EntityId{++evaluated;return EntityId{9};};
    check(h.rule_dict_get_or(d::ItemDict{},EntityId{2},fallback())==no_entity&&evaluated==1&&h.valid,
          "Null receiver evaluates fallback but returns Source Null,not fallback");
    check(h.rule_dict_get_or(items,EntityId{2},EntityId{9})==9,"real absent key selects explicit Item default");
    h.rule_dict_set(items,EntityId{2},no_entity);
    check(h.rule_dict_contains(items,EntityId{2}),"stored Null Item remains a PRESENT key");
    check(h.rule_dict_get_or(items,EntityId{2},EntityId{9})==no_entity,"stored Null does not select default");
    h.rule_dict_set(items,no_entity,EntityId{4});
    check(h.rule_dict_lookup(items,no_entity)==4,"object Null key is legitimate,not Int0");
    check(h.rule_dict_erase(items,EntityId{999})&&h.rule_dict_erase(items,no_entity),
          "real Dict erase returns true for absent and present keys");
    auto floats=h.rule_float_dict_empty();
    check(bits(h.rule_dict_get_or(floats,I64{101},F64{-0.0}))==bits(-0.0)&&h.valid,"explicit F64 default preserves signed zero");
    (void)h.rule_dict_lookup(floats,I64{101});
    check(!h.valid&&h.domain==DictHost::Domain::unsupported&&h.generated_dict_status==d::Status::missing_key,
          "missing Float is explicit failure,never successful0");
    const auto first_error=h.code;
    (void)h.rule_dict_get_or(d::FloatDict{},I64{1},F64{5});
    check(h.code==first_error&&h.generated_dict_status==d::Status::missing_key,"subsequent Null cannot overwrite first failure");
    h.reset();
    (void)h.rule_dict_get_or(d::FloatDict{},I64{1},F64{5});
    check(!h.valid&&h.generated_dict_status==d::Status::null_result,"Null Float get does not choose its default");
    h.reset();
    h.rule_dict_set(d::FloatDict{},I64{1},F64{-0.5});h.rule_dict_clear(d::ItemDict{});
    check(h.valid,"void set/clear on Null remain Source no-op");
    (void)h.rule_dict_size(d::ItemDict{});
    check(!h.valid&&h.generated_dict_status==d::Status::null_result,"Null fixed scalar getter is not a successful size0");
}

void ordered_fresh_keys_and_copy_bits() {
    DictHost h;auto dict=h.rule_item_dict_empty();
    h.rule_dict_set(dict,EntityId{4},EntityId{5});h.rule_dict_set(dict,EntityId{2},EntityId{3});
    auto keys=h.rule_dict_keys(dict);auto again=h.rule_dict_keys(dict);
    check(!keys.same_storage(again),"keys always returns a new Array");
    check(a::at(keys,I64{0}).value==4&&a::at(keys,I64{1}).value==2,"key insertion order preserved");
    auto captured=a::capture(keys);
    h.rule_dict_clear(dict);h.rule_dict_set(dict,EntityId{9},EntityId{8});
    check(captured&&a::captured_at_assume_in_range(captured.value,0)==4&&a::size(keys).value==2,
          "Dict clear/reinsert cannot change captured key snapshot");
    a::erase_first(keys,EntityId{4});
    check(h.rule_dict_lookup(dict,EntityId{9})==8&&a::size(again).value==2,"key Array mutation aliases neither Dict nor other keys result");
    auto floats=h.rule_float_dict_empty();
    const auto csr=_mm_getcsr();
    const std::array<std::uint64_t,5> representations={0,0x8000000000000000ULL,1,0x8000000000000001ULL,0x3fefffffffffffffULL};
    for(std::size_t n=0;n<representations.size();++n) {
        const F64 value=std::bit_cast<F64>(representations[n]);
        h.rule_dict_set(floats,I64(n),value);
        check(bits(h.rule_dict_lookup(floats,I64(n)))==representations[n],"F64 wrapper preserves value bits without arithmetic/coercion");
    }
    check(_mm_getcsr()==csr,"dictionary transport leaves MXCSR flags and controls unchanged");
    auto int_keys=h.rule_dict_keys(floats);
    check(a::size(int_keys).value==I64(representations.size())&&a::at(int_keys,I64{0}).value==0,
          "Float Dict keys use independent I64 Array family");
}

void shared_sticky_resource_failure() {
    DictHost h(d::Limits{2,1},d::Limits{1,1});
    auto item=h.rule_item_dict_empty(); // Context already consumes header0.
    h.rule_dict_set(item,EntityId{2},EntityId{3});
    auto float_dict=h.rule_float_dict_empty();
    h.rule_dict_set(float_dict,I64{101},F64{-0.25});
    h.rule_dict_set(item,EntityId{4},EntityId{5});
    check(!h.valid&&h.domain==DictHost::Domain::capacity&&h.generated_dict_status==d::Status::capacity,"entry capacity is sticky resource failure");
    h.rule_dict_set(float_dict,I64{101},F64{1});
    check(bits(d::lookup(float_dict,I64{101}).value)==bits(-0.25),"first Item resource failure prevents later Float mutation");
    const auto item_count=h.generated_item_dicts.active_dicts(),float_count=h.generated_float_dicts.active_dicts();
    check(h.rule_item_dict_empty().is_null()&&h.rule_float_dict_empty().is_null(),"neither family allocates after shared failure");
    check(h.generated_item_dicts.active_dicts()==item_count&&h.generated_float_dicts.active_dicts()==float_count,"failed operations do not publish extra headers");
    h.reset();check(h.valid,"resource failure is reset only at battle boundary");
    auto allowed=h.rule_item_dict_empty();check(!allowed.is_null(),"next battle can use active prefix again");
    auto failed=h.rule_item_dict_empty();
    check(failed.is_null()&&!h.valid&&h.domain==DictHost::Domain::capacity,"header capacity has no successful empty replacement");
    check(h.rule_float_dict_empty().is_null()&&h.generated_float_dicts.active_dicts()==0,"header error also blocks other Store");
}

void actual_index_producer_and_origin_membership() {
    DictHost h;
    const auto csr=_mm_getcsr();
    auto from_null=h.rule_array_as_index_dict(CoreUtilRef{},a::ItemArray{});
    auto empty=h.generated_item_arrays.make_empty();check(bool(empty),"construct actual empty input Array");
    auto from_empty=h.rule_array_as_index_dict(CoreUtilRef{},empty.value);
    check(h.valid&&!from_null.is_null()&&d::empty(from_null).value,
          "Null Array producer returns a fresh real empty Dict");
    check(!from_null.same_storage(from_empty)&&d::empty(from_empty).value,
          "every arrayAsIndexDict call allocates an independent header");
    const std::array<EntityId,6> input={EntityId{2},no_entity,EntityId{0},EntityId{1},EntityId{2},no_entity};
    auto array=h.generated_item_arrays.make(std::span<const EntityId>(input));check(bool(array),"construct source ItemArray prefix");
    auto indices=h.rule_array_as_index_dict(CoreUtilRef{},array.value);
    check(h.valid&&d::size(indices).value==4,"producer keeps distinct object identities including Null");
    check(d::lookup(indices,EntityId{2}).value==4&&d::lookup(indices,no_entity).value==5,
          "duplicate object and Null keys retain LAST I64 index");
    check(d::lookup(indices,EntityId{0}).value==2&&d::lookup(indices,EntityId{1}).value==3,
          "Character0/1 cannot collide with Null or I64 values");
    check(indices.node->slots[0].key==2&&indices.node->slots[1].key==no_entity&&
          indices.node->slots[2].key==0&&indices.node->slots[3].key==1,
          "duplicate keys retain FIRST insertion order");
    check(a::size(array.value).value==I64(input.size())&&a::at(array.value,I64{0}).value==2,
          "producer leaves live input unchanged");
    auto flags=h.rule_item_bool_dict_empty();auto alias=flags;
    h.rule_dict_set(flags,EntityId{0},false);h.rule_dict_set(flags,EntityId{1},true);
    h.rule_dict_set(flags,no_entity,true);h.rule_dict_set(flags,EntityId{100},true);
    check(h.rule_item_dict_origin_in(OriginRef::item(EntityId{0}),flags),
          "entity0 membership observes a PRESENT Boolfalse value");
    check(h.rule_item_dict_origin_in(OriginRef::item(EntityId{1}),flags)&&
          h.rule_item_dict_origin_in(OriginRef::none(),flags)&&h.rule_item_dict_origin_in(OriginRef::item(no_entity),flags),
          "Character1 and both Source Null representations use exact identity");
    check(!h.rule_item_dict_origin_in(OriginRef::buff(0),flags)&&
          !h.rule_item_dict_origin_in(OriginRef::buff(100),flags)&&
          h.rule_item_dict_origin_in(OriginRef::item(EntityId{100}),flags),
          "StackInt0/100 never alias Entity0/100 or the Null key");
    check(h.rule_item_dict_origin_in(OriginRef::none(),indices)&&
          h.rule_item_dict_origin_in(OriginRef::item(EntityId{2}),indices),
          "same Origin operator works on the I64 value family");
    check(!h.rule_item_dict_origin_in(OriginRef::none(),d::ItemIndexDict{})&&
          !h.rule_item_dict_origin_in(OriginRef::item(EntityId{0}),d::ItemBoolDict{})&&h.valid,
          "in NullDict returns Source Boolfalse without sticky getter failure");
    h.rule_dict_clear(flags);
    check(d::empty(alias).value&&!h.rule_item_dict_origin_in(OriginRef::none(),alias),
          "prepare clear mutates the existing live alias");
    h.rule_dict_set(flags,EntityId{2},true);
    flags=h.rule_item_bool_dict_empty();
    check(d::contains(alias,EntityId{2}).value&&d::empty(flags).value,
          "fresh whole assignment retains prior alias header");
    check(_mm_getcsr()==csr,"index and Origin bridges perform no FP operation");
    const auto retained_indices=h.generated_item_index_dicts.retained_headers();
    const auto retained_flags=h.generated_item_bool_dicts.retained_headers();
    h.reset(); // All old references now expire.
    check(h.generated_item_index_dicts.active_dicts()==0&&h.generated_item_bool_dicts.active_dicts()==0,
          "reset touches only the old actual prefixes and allocates no new family headers");
    auto next=h.rule_item_index_dict_empty();auto next_flags=h.rule_item_bool_dict_empty();
    check(d::empty(next).value&&d::empty(next_flags).value&&
          h.generated_item_index_dicts.retained_headers()==retained_indices&&
          h.generated_item_bool_dicts.retained_headers()==retained_flags,"reset reuses empty retained headers");
}

void producer_resource_failure_is_shared_and_not_partial_success() {
    DictHost h({}, {},d::Limits{1,2},d::Limits{1,2});
    auto flags=h.rule_item_bool_dict_empty();h.rule_dict_set(flags,EntityId{2},false);
    const std::array<EntityId,3> input={EntityId{2},EntityId{3},EntityId{4}};
    auto array=h.generated_item_arrays.make(std::span<const EntityId>(input));check(bool(array),"resource fixture input");
    auto failed=h.rule_array_as_index_dict(CoreUtilRef{},array.value);
    check(failed.is_null()&&!h.valid&&h.domain==DictHost::Domain::capacity,
          "producer entry allocation failure returns no successful partial Dict");
    check(h.generated_item_index_dicts.active_dicts()==1,"only one failed producer header was charged");
    h.rule_dict_set(flags,EntityId{2},true);
    check(!d::lookup(flags,EntityId{2}).value,"shared sticky failure prevents later Bool mutation");
    check(h.rule_item_bool_dict_empty().is_null()&&h.generated_item_bool_dicts.active_dicts()==1,
          "failed producer blocks all further new-family allocations");
    h.reset();check(h.valid,"next actual battle resets producer failure");
    auto next=h.rule_array_as_index_dict(CoreUtilRef{},a::ItemArray{});
    check(!next.is_null()&&d::empty(next).value,"next battle recovers with fresh empty producer");
    auto second=h.rule_array_as_index_dict(CoreUtilRef{},a::ItemArray{});
    check(second.is_null()&&!h.valid&&h.generated_item_index_dicts.active_dicts()==1,
          "header resource failure cannot masquerade as an empty success");
}

struct EndHost:DictHost {
    battle::BattleState model;
    frame::FrameState clock;
    std::array<EntityId,2> order={2,3};
    std::vector<int> trace;
    d::FloatDict per_item;
    EndHost() {
        check(model.reset(2),"actual active item capacity");model.item_count=2;model.winner=0;
        model.characters[0].cur_health=0;model.characters[1].cur_health=4;
        clock.pending_deferred=true;
        rule_dict_set(context_cube_advanced,EntityId{8},EntityId{9});
        per_item=rule_float_dict_empty();rule_dict_set(per_item,I64{101},F64{0.5});
    }
    battle::BattleState& state(){return model;}
    frame::FrameState& frame_state(){return clock;}
    std::span<const EntityId> ordered_items(){return order;}
    void frame_fail(frame::Error){throw std::runtime_error("unexpected frame error");}
    void combat_end_signal(int){trace.push_back(1);check(!clock.pending_deferred,"pending cleared before end signal");}
    void round_result_signal(){trace.push_back(2);}
    void disconnect_all(){trace.push_back(3);}
    void character_end(std::uint8_t side){trace.push_back(4+side);}
    void fatigue_animation(frame::FatigueAnimation){trace.push_back(6);}
    void set_fatigue_damage(std::int64_t){trace.push_back(7);}
    void health_ui(std::uint8_t side){trace.push_back(side==1?8:9);}
    void item_end(EntityId id) {
        trace.push_back(id==2?10:11);
        check(rule_dict_lookup(context_cube_advanced,EntityId{8})==9,"Context data survives through ALL item_end callbacks");
        if(id==2)rule_dict_set(context_cube_advanced,EntityId{2},EntityId{3});
        else check(rule_dict_lookup(context_cube_advanced,EntityId{2})==3,"later end callback sees earlier live Context write");
    }
    void clear_end_lists(){trace.push_back(12);clear_context_cube_advanced();}
};

void actual_deferred_end_location() {
    EndHost host;const auto alias=host.rule_context_cube_advanced(ContextRef{});
    frame::flush_combat_end(host);
    check(host.trace==std::vector<int>({1,2,3,4,5,6,7,8,9,10,11,12}),"actual frame::flush_combat_end retains clear-after-items order");
    check(host.rule_dict_empty(alias)&&alias.same_storage(host.context_cube_advanced),"end clears same canonical header in place");
    check(host.rule_dict_lookup(host.per_item,I64{101})==0.5,"end cleanup leaves unrelated instance Dict alive");
    check(host.generated_item_dicts.active_dicts()==1,"end clear neither allocates nor resets Dict Store");
}
} // namespace

int main() {
    try {
        canonical_context_and_two_instances();source_null_missing_and_defaults();
        ordered_fresh_keys_and_copy_bits();shared_sticky_resource_failure();actual_deferred_end_location();
        actual_index_producer_and_origin_membership();producer_resource_failure_is_shared_and_not_partial_success();
        std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"typed_dict_host_and_deferred_end\",\"battles\":0,\"dll_differential\":false}\n",checks);
        return 0;
    } catch(const std::exception& error) {
        std::fprintf(stderr,"dict_runtime: %s (checks=%u)\n",error.what(),checks);return 1;
    }
}
