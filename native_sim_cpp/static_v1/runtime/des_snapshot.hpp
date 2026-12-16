#pragma once
#include "core_runtime.hpp"
#include "des_cache_key.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <cstring>
#include <memory>
#include <stdexcept>
#include <vector>

namespace static_v1::kernel_runner::des_snapshot_detail {
// Explicit instantiation may name private members ([temp.explicit]). Typed
// member pointers keep this two-file adapter independent of object layout,
// without access macros or changes to the existing store definitions.
template<class Tag, auto Pointer> struct Member {
    friend constexpr auto member(Tag) noexcept { return Pointer; }
};
struct items_nodes { friend constexpr auto member(items_nodes) noexcept; };
extern template struct Member<items_nodes, &arrays::Store<EntityId>::nodes_>;
struct items_active { friend constexpr auto member(items_active) noexcept; };
extern template struct Member<items_active, &arrays::Store<EntityId>::active_>;
struct ints_nodes { friend constexpr auto member(ints_nodes) noexcept; };
extern template struct Member<ints_nodes, &arrays::Store<I64>::nodes_>;
struct ints_active { friend constexpr auto member(ints_active) noexcept; };
extern template struct Member<ints_active, &arrays::Store<I64>::active_>;
struct chess_nodes { friend constexpr auto member(chess_nodes) noexcept; };
extern template struct Member<chess_nodes, &arrays::Store<chess_cells::CellChoice>::nodes_>;
struct chess_active { friend constexpr auto member(chess_active) noexcept; };
extern template struct Member<chess_active, &arrays::Store<chess_cells::CellChoice>::active_>;
struct item_dict_nodes { friend constexpr auto member(item_dict_nodes) noexcept; };
extern template struct Member<item_dict_nodes, &dicts::ItemStore::nodes_>;
struct item_dict_active { friend constexpr auto member(item_dict_active) noexcept; };
extern template struct Member<item_dict_active, &dicts::ItemStore::active_>;
struct float_dict_nodes { friend constexpr auto member(float_dict_nodes) noexcept; };
extern template struct Member<float_dict_nodes, &dicts::FloatStore::nodes_>;
struct float_dict_active { friend constexpr auto member(float_dict_active) noexcept; };
extern template struct Member<float_dict_active, &dicts::FloatStore::active_>;
struct index_dict_nodes { friend constexpr auto member(index_dict_nodes) noexcept; };
extern template struct Member<index_dict_nodes, &dicts::ItemIndexStore::nodes_>;
struct index_dict_active { friend constexpr auto member(index_dict_active) noexcept; };
extern template struct Member<index_dict_active, &dicts::ItemIndexStore::active_>;
struct bool_dict_nodes { friend constexpr auto member(bool_dict_nodes) noexcept; };
extern template struct Member<bool_dict_nodes, &dicts::ItemBoolStore::nodes_>;
struct bool_dict_active { friend constexpr auto member(bool_dict_active) noexcept; };
extern template struct Member<bool_dict_active, &dicts::ItemBoolStore::active_>;
struct rope_dict_nodes { friend constexpr auto member(rope_dict_nodes) noexcept; };
extern template struct Member<rope_dict_nodes, &dicts::ItemFloatStore::nodes_>;
struct rope_dict_active { friend constexpr auto member(rope_dict_active) noexcept; };
extern template struct Member<rope_dict_active, &dicts::ItemFloatStore::active_>;
struct charge_nodes { friend constexpr auto member(charge_nodes) noexcept; };
extern template struct Member<charge_nodes, &charge::Store::nodes_>;
struct charge_active { friend constexpr auto member(charge_active) noexcept; };
extern template struct Member<charge_active, &charge::Store::active_>;
struct dynamic_nodes { friend constexpr auto member(dynamic_nodes) noexcept; };
extern template struct Member<dynamic_nodes, &dynamic_types::Runtime::nodes_>;
struct dynamic_active { friend constexpr auto member(dynamic_active) noexcept; };
extern template struct Member<dynamic_active, &dynamic_types::Runtime::active_>;
struct ring_array_nodes { friend constexpr auto member(ring_array_nodes) noexcept; };
extern template struct Member<ring_array_nodes, &ring_effects::ArrayStore::nodes_>;
struct ring_array_active { friend constexpr auto member(ring_array_active) noexcept; };
extern template struct Member<ring_array_active, &ring_effects::ArrayStore::active_>;
struct ring_map_nodes { friend constexpr auto member(ring_map_nodes) noexcept; };
extern template struct Member<ring_map_nodes, &ring_effects::MapStore::nodes_>;
struct ring_map_active { friend constexpr auto member(ring_map_active) noexcept; };
extern template struct Member<ring_map_active, &ring_effects::MapStore::active_>;
struct descriptor_store { friend constexpr auto member(descriptor_store) noexcept; };
extern template struct Member<descriptor_store, &descriptor_collections::Store::storage_>;
struct dynamic_slots { friend constexpr auto member(dynamic_slots) noexcept; };
extern template struct Member<dynamic_slots, &dynamic_types::Runtime::owner_slots_>;
struct timer_nodes { friend constexpr auto member(timer_nodes) noexcept; };
extern template struct Member<timer_nodes, &rule_timers::Runtime::objects_>;
struct timer_owners { friend constexpr auto member(timer_owners) noexcept; };
extern template struct Member<timer_owners, &rule_timers::Runtime::owners_>;
struct timer_active { friend constexpr auto member(timer_active) noexcept; };
extern template struct Member<timer_active, &rule_timers::Runtime::active_objects_>;
struct timer_owner_active { friend constexpr auto member(timer_owner_active) noexcept; };
extern template struct Member<timer_owner_active, &rule_timers::Runtime::active_owners_>;
struct timer_depth { friend constexpr auto member(timer_depth) noexcept; };
extern template struct Member<timer_depth, &rule_timers::Runtime::dispatch_depth_>;
struct timer_status { friend constexpr auto member(timer_status) noexcept; };
extern template struct Member<timer_status, &rule_timers::Runtime::status_>;
struct param_entities { friend constexpr auto member(param_entities) noexcept; };
extern template struct Member<param_entities, &parameters::Runtime::entities_>;
struct param_modifiers { friend constexpr auto member(param_modifiers) noexcept; };
extern template struct Member<param_modifiers, &parameters::Runtime::modifiers_>;
struct param_extra { friend constexpr auto member(param_extra) noexcept; };
extern template struct Member<param_extra, &parameters::Runtime::extra_>;
struct bag_slots { friend constexpr auto member(bag_slots) noexcept; };
extern template struct Member<bag_slots, &item_array_cache::Runtime::bags_>;
struct affected_slots { friend constexpr auto member(affected_slots) noexcept; };
extern template struct Member<affected_slots, &affected_array_cache::Runtime::items_>;
struct ring_records { friend constexpr auto member(ring_records) noexcept; };
extern template struct Member<ring_records, &ring_effects::EffectStore::records_>;
struct ring_record_active { friend constexpr auto member(ring_record_active) noexcept; };
extern template struct Member<ring_record_active, &ring_effects::EffectStore::active_>;

template<class Tag, class Object> decltype(auto) field(Object& object) noexcept {
    return object.*member(Tag{});
}
inline void require(bool ok) { if (!ok) throw std::bad_alloc(); }

template<class Node> Node clone_node(const Node& source) {
    Node result{};
    if constexpr (requires { source.slots; source.length; }) {
        result.slots.assign(source.slots.begin(), source.slots.begin() + source.length);
        result.length = source.length;
        if constexpr (requires { source.entry_limit; }) result.entry_limit = source.entry_limit;
        if constexpr (requires { source.limit; }) result.limit = source.limit;
    } else if constexpr (requires { source.entries; source.length; }) {
        result.owner = source.owner; result.length = source.length;
        result.entries.resize(source.length);
        for (std::size_t i = 0; i < source.length; ++i) {
            const auto& src = source.entries[i]; auto& dst = result.entries[i];
            dst.key = src.key; dst.length = src.length;
            dst.grants.assign(src.grants.begin(), src.grants.begin() + src.length);
        }
    } else result = source;
    return result;
}
template<class Node> void write_node(Node& to, const Node& from) {
    if constexpr (requires { from.slots; from.length; }) {
        if (to.slots.size() < from.length) to.slots.resize(from.length);
        std::copy_n(from.slots.begin(), from.length, to.slots.begin());
        to.length = from.length;
        if constexpr (requires { from.entry_limit; }) to.entry_limit = from.entry_limit;
        if constexpr (requires { from.limit; }) to.limit = from.limit;
    } else if constexpr (requires { from.entries; from.length; }) {
        if (to.entries.size() < from.length) to.entries.resize(from.length);
        for (std::size_t i = 0; i < from.length; ++i) {
            auto& dst = to.entries[i]; const auto& src = from.entries[i];
            if (dst.grants.size() < src.length) dst.grants.resize(src.length);
            std::copy_n(src.grants.begin(), src.length, dst.grants.begin());
            dst.key = src.key; dst.length = src.length;
        }
        to.owner = from.owner; to.length = from.length;
    } else to = from;
}
template<class Node> void clear_node(Node& node) {
    if constexpr (requires { node.length; }) node.length = 0;
    else if constexpr (std::is_same_v<Node, charge::State>) {
        node.inventory_cells.clear(); node.callback_delays.clear();
        node.last_charged_item = node.cur_charged_item = no_entity;
        node.elapsed = 0; node.next_cell = 2; node.active = false;
    } else node = {};
}
inline void copy_item(battle::ItemState& to, const battle::ItemState& from, bool copy_metrics = true) {
    // ItemState owns six lists. Never copy their ownership headers or evaluate
    // uninitialized spare timers; copy disjoint POD regions and active timers.
    auto* dst = reinterpret_cast<unsigned char*>(&to);
    const auto* src = reinterpret_cast<const unsigned char*>(&from);
    std::memcpy(dst, src, offsetof(battle::ItemState, affected));
    for (unsigned c = 0; c < 4; ++c) require(to.affected[c].copy_active_from(from.affected[c]));
    require(to.inside_items.copy_active_from(from.inside_items));
    require(to.affected_inside_items.copy_active_from(from.affected_inside_items));
    constexpr auto start = offsetof(battle::ItemState, affected_cached);
    std::memcpy(dst + start, src + start, offsetof(battle::ItemState, timers) - start);
    std::memcpy(to.timers, from.timers, from.timer_count * sizeof(battle::TimerState));
    constexpr auto tail = offsetof(battle::ItemState, timer_count);
    constexpr auto metrics_off = offsetof(battle::ItemState, item_metrics);
    const std::size_t tail_end = copy_metrics ? sizeof(to) : metrics_off;
    std::memcpy(dst + tail, src + tail, tail_end - tail);
}
// Statically typed transfers preserve live object bytes, including scalar
// padding, without inspecting inactive capacity or retaining destinations.
template<class T> void copy_active(ActiveStorage<T>& to, const ActiveStorage<T>& from) {
    if (to.size() == 0 && from.size() == 0) return;
    require(to.reset(from.size()));
    if (from.size()) std::memcpy(to.data(), from.data(), from.size() * sizeof(T));
}
template<class Nodes> struct PoolImage {
    using Node = typename std::remove_cvref_t<Nodes>::value_type::element_type;
    std::vector<Node> values;
    void capture_from(const std::remove_cvref_t<Nodes>& nodes, std::size_t count) {
        values.reserve(count);
        for (std::size_t i = 0; i < count; ++i) values.push_back(clone_node(*nodes[i]));
    }
    template<class Count> void restore_to(std::remove_cvref_t<Nodes>& nodes, Count& count) const {
        if (nodes.size() < values.size()) throw std::logic_error("expired DES pool");
        const auto old = count;
        for (std::size_t i = 0; i < values.size(); ++i) write_node(*nodes[i], values[i]);
        for (std::size_t i = values.size(); i < old; ++i) clear_node(*nodes[i]);
        count = values.size();
    }
};
#define STATIC_V1_DES_SNAPSHOT_SCALAR_POOLS(X) \
    X(pool_0) X(pool_1) X(pool_2) X(pool_3) \
    X(pool_4) X(pool_5) X(pool_6) X(pool_7) \
    X(pool_8) X(pool_9) X(pool_10) X(pool_11) \
    X(pool_12) X(pool_13) X(pool_14) X(pool_15) \
    X(pool_16) X(pool_17) X(pool_18) X(pool_19) \
    X(pool_20) X(pool_21) X(pool_22) X(pool_23) \
    X(pool_24) X(pool_25) X(pool_26) X(pool_27) \
    X(pool_28) X(pool_29) X(pool_30) X(pool_31) \
    X(pool_32) X(pool_33) X(pool_34) X(pool_35) \
    X(pool_36) X(pool_37) X(pool_38) X(pool_39) \
    X(pool_40) X(pool_41) X(pool_42) X(pool_43) \
    X(pool_44) X(pool_45) X(pool_46) X(pool_47) \
    X(pool_48) X(pool_49) X(pool_50) X(pool_51) \
    X(pool_52) X(pool_53) X(pool_54) X(pool_55) \
    X(pool_56) X(pool_57) X(pool_58) X(pool_59) \
    X(pool_60) X(pool_61) X(pool_62) X(pool_63) \
    X(pool_64) X(pool_65) X(pool_66) X(pool_67) \
    X(pool_68) X(pool_69) X(pool_70) X(pool_71) \
    X(pool_72) X(pool_73) X(pool_74) X(pool_75) \
    X(pool_76) X(pool_77) X(pool_78) X(pool_79) \
    X(pool_80) X(pool_81) X(pool_82) X(pool_83) \
    X(pool_84) X(pool_85) X(pool_86) X(pool_87) \
    X(pool_88) X(pool_89) X(pool_90) X(pool_91) \
    X(pool_92) X(pool_93) X(pool_94) X(pool_95) \
    X(pool_96) X(pool_97) X(pool_98) X(pool_99) \
    X(pool_100) X(pool_101) X(pool_102) X(pool_103) \
    X(pool_104) X(pool_105) X(pool_106) X(pool_107) \
    X(pool_108) X(pool_109) X(pool_110) X(pool_111) \
    X(pool_112) X(pool_113) X(pool_114) X(pool_115) \
    X(pool_116) X(pool_117) X(pool_118) X(pool_119) \
    X(pool_120) X(pool_121) X(pool_122) X(pool_123) \
    X(pool_124) X(pool_125) X(pool_126) X(pool_127) \
    X(pool_128) X(pool_129) X(pool_130) X(pool_131) \
    X(pool_132) X(pool_133) X(pool_134) X(pool_135) \
    X(pool_136) X(pool_137) X(pool_138) X(pool_139) \
    X(pool_140) X(pool_141) X(pool_142) X(pool_143) \
    X(pool_144) X(pool_145) X(pool_146) X(pool_147) \
    X(pool_148) X(pool_149) X(pool_150) X(pool_151) \
    X(pool_152) X(pool_153) X(pool_154) X(pool_155) \
    X(pool_156) X(pool_157) X(pool_158) X(pool_159) \
    X(pool_160) X(pool_161) X(pool_162) X(pool_163) \
    X(pool_164) X(pool_165) X(pool_166) X(pool_167) \
    X(pool_168) X(pool_169) X(pool_170) X(pool_171) \
    X(pool_172) X(pool_173) X(pool_174) X(pool_175) \
    X(pool_176) X(pool_177) X(pool_178) X(pool_179) \
    X(pool_180) X(pool_181) X(pool_182) X(pool_183) \
    X(pool_184) X(pool_185) X(pool_186) X(pool_187) \
    X(pool_188) X(pool_189) X(pool_190) X(pool_191) \
    X(pool_192) X(pool_193) X(pool_194) X(pool_195) \
    X(pool_196) X(pool_197) X(pool_198) X(pool_199) \
    X(pool_200) X(pool_201) X(pool_202) X(pool_203) \
    X(pool_204) X(pool_205) X(pool_206) X(pool_207) \
    X(pool_208) X(pool_209) X(pool_210) X(pool_211) \
    X(pool_212) X(pool_213) X(pool_214) X(pool_215) \
    X(pool_216) X(pool_217) X(pool_218) X(pool_219) \
    X(pool_220) X(pool_221) X(pool_222) X(pool_223) \
    X(pool_224) X(pool_225) X(pool_226) X(pool_227) \
    X(pool_228) X(pool_229) X(pool_230) X(pool_231) \
    X(pool_232) X(pool_233) X(pool_234) X(pool_235) \
    X(pool_236) X(pool_237) X(pool_238) X(pool_239) \
    X(pool_240) X(pool_241) X(pool_242) X(pool_243) \
    X(pool_244) X(pool_245) X(pool_246) X(pool_247) \
    X(pool_248) X(pool_249) X(pool_250) X(pool_251) \
    X(pool_252) X(pool_253) X(pool_254) X(pool_255) \
    X(pool_256) X(pool_257) X(pool_258) X(pool_259) \
    X(pool_260) X(pool_261) X(pool_262) X(pool_263) \
    X(pool_264) X(pool_265) X(pool_266) X(pool_267) \
    X(pool_268) X(pool_269) X(pool_270) X(pool_271) \
    X(pool_272) X(pool_273) X(pool_274) X(pool_275) \
    X(pool_276) X(pool_277) X(pool_278) X(pool_279) \
    X(pool_280) X(pool_281) X(pool_282) X(pool_283) \
    X(pool_284) X(pool_285) X(pool_286) X(pool_287) \
    X(pool_288) X(pool_289) X(pool_290) X(pool_291) \
    X(pool_292) X(pool_293) X(pool_294) X(pool_295) \
    X(pool_296) X(pool_297) X(pool_298) X(pool_299) \
    X(pool_300) X(pool_301) X(pool_302) X(pool_303) \
    X(pool_304) X(pool_305) X(pool_306) X(pool_307) \
    X(pool_308) X(pool_309) X(pool_310) X(pool_311) \
    X(pool_312) X(pool_313) X(pool_314) X(pool_315) \
    X(pool_316) X(pool_317) X(pool_318) X(pool_319) \
    X(pool_320) X(pool_321) X(pool_322) X(pool_323) \
    X(pool_324) X(pool_325) X(pool_326) X(pool_327) \
    X(pool_328) X(pool_329) X(pool_330) X(pool_331) \
    X(pool_332) X(pool_333) X(pool_334) X(pool_335) \
    X(pool_336) X(pool_337) X(pool_338) X(pool_339) \
    X(pool_340) X(pool_341) X(pool_342) X(pool_343) \
    X(pool_344) X(pool_345) X(pool_346) X(pool_347) \
    X(pool_348) X(pool_349) X(pool_350) X(pool_351) \
    X(pool_352) X(pool_353) X(pool_354) X(pool_355) \
    X(pool_356) X(pool_357) X(pool_358) X(pool_359) \
    X(pool_360) X(pool_361) X(pool_362) X(pool_363) \
    X(pool_364) X(pool_365) X(pool_366) X(pool_367) \
    X(pool_368) X(pool_369) X(pool_370) X(pool_371) \
    X(pool_372) X(pool_373) X(pool_374) X(pool_375) \
    X(pool_376) X(pool_377) X(pool_378) X(pool_379) \
    X(pool_380) X(pool_381) X(pool_382) X(pool_383) \
    X(pool_384) X(pool_385) X(pool_386) X(pool_387) \
    X(pool_388) X(pool_389) X(pool_390) X(pool_391) \
    X(pool_392) X(pool_393) X(pool_394) X(pool_395) \
    X(pool_396) X(pool_397) X(pool_398) X(pool_399) \
    X(pool_400) X(pool_401) X(pool_402) X(pool_403) \
    X(pool_404) X(pool_405) X(pool_406) X(pool_407) \
    X(pool_408) X(pool_409) X(pool_410) X(pool_411) \
    X(pool_412) X(pool_413) X(pool_414) X(pool_415) \
    X(pool_416) X(pool_417) X(pool_418) X(pool_419) \
    X(pool_420) X(pool_421) X(pool_422) X(pool_423) \
    X(pool_424) X(pool_425) X(pool_426) X(pool_427) \
    X(pool_428) X(pool_429) X(pool_430) X(pool_431) \
    X(pool_432) X(pool_433) X(pool_434) X(pool_435) \
    X(pool_436) X(pool_437) X(pool_438) X(pool_439) \
    X(pool_440) X(pool_441) X(pool_442) X(pool_443) \
    X(pool_444) X(pool_445) X(pool_446) X(pool_447) \
    X(pool_448) X(pool_449) X(pool_450) X(pool_451) \
    X(pool_452) X(pool_453) X(pool_454) X(pool_455) \
    X(pool_456) X(pool_457) X(pool_458) X(pool_459) \
    X(pool_460) X(pool_461) X(pool_462) X(pool_463) \
    X(pool_464) X(pool_465) X(pool_466) X(pool_467) \
    X(pool_468) X(pool_469) X(pool_470) X(pool_471) \
    X(pool_472) X(pool_473) X(pool_474) X(pool_475) \
    X(pool_476) X(pool_477) X(pool_478) X(pool_479) \
    X(pool_480) X(pool_481) X(pool_482) X(pool_483) \
    X(pool_484) X(pool_485) X(pool_486) X(pool_487) \
    X(pool_488) X(pool_489) X(pool_490) X(pool_491)
struct Image {
    // Typed owners hold only the original snapshot inventory. Captured handles
    // still point to the live workspace, never to these owned copies.
    battle::BattleState battle_;
    generated::ScalarStorage scalar_;
    std::remove_cvref_t<decltype(std::declval<kernel::DesRuntime&>().generated_backend)> generated_backend_;
    std::remove_cvref_t<decltype(std::declval<kernel::DesRuntime&>().rule_storage)> rule_storage_;
    std::remove_cvref_t<decltype(std::declval<kernel::DesRuntime&>().item_epochs)> item_epochs_;
    std::remove_cvref_t<decltype(std::declval<kernel::DesRuntime&>().generated_source_handles)> generated_source_handles_;
    std::remove_cvref_t<decltype(field<param_entities>(std::declval<kernel::DesRuntime&>().parameter_storage))> param_entities_;
    std::remove_cvref_t<decltype(field<param_modifiers>(std::declval<kernel::DesRuntime&>().parameter_storage))> param_modifiers_;
    std::remove_cvref_t<decltype(field<param_extra>(std::declval<kernel::DesRuntime&>().parameter_storage))> param_extra_;
    std::remove_cvref_t<decltype(std::declval<kernel::DesRuntime&>().scalar_actual_kinds)> scalar_actual_kinds_;
    std::remove_cvref_t<decltype(std::declval<kernel::DesRuntime&>().thor_effect_sources.rows)> thor_effect_sources_rows_;
    std::remove_cvref_t<decltype(std::declval<kernel::DesRuntime&>().thor_effect_sources.ready_limit)> thor_effect_sources_ready_limit_;
    PoolImage<std::remove_cvref_t<decltype(field<timer_nodes>(std::declval<kernel::DesRuntime&>().generated_timers))>> timer_nodes_;
    PoolImage<std::remove_cvref_t<decltype(field<timer_owners>(std::declval<kernel::DesRuntime&>().generated_timers))>> timer_owners_;
    std::remove_cvref_t<decltype(field<timer_status>(std::declval<kernel::DesRuntime&>().generated_timers))> timer_status_;
    PoolImage<std::remove_cvref_t<decltype(field<items_nodes>(std::declval<kernel::DesRuntime&>().generated_item_arrays))>> items_nodes_;
    PoolImage<std::remove_cvref_t<decltype(field<ints_nodes>(std::declval<kernel::DesRuntime&>().generated_int_arrays))>> ints_nodes_;
    PoolImage<std::remove_cvref_t<decltype(field<chess_nodes>(std::declval<kernel::DesRuntime&>().generated_chess_cells))>> chess_nodes_;
    PoolImage<std::remove_cvref_t<decltype(field<item_dict_nodes>(std::declval<kernel::DesRuntime&>().generated_item_dicts))>> item_dict_nodes_;
    PoolImage<std::remove_cvref_t<decltype(field<float_dict_nodes>(std::declval<kernel::DesRuntime&>().generated_float_dicts))>> float_dict_nodes_;
    PoolImage<std::remove_cvref_t<decltype(field<index_dict_nodes>(std::declval<kernel::DesRuntime&>().generated_item_index_dicts))>> index_dict_nodes_;
    PoolImage<std::remove_cvref_t<decltype(field<bool_dict_nodes>(std::declval<kernel::DesRuntime&>().generated_item_bool_dicts))>> bool_dict_nodes_;
    PoolImage<std::remove_cvref_t<decltype(field<rope_dict_nodes>(std::declval<kernel::DesRuntime&>().generated_rope_float_dicts))>> rope_dict_nodes_;
    PoolImage<std::remove_cvref_t<decltype(field<charge_nodes>(std::declval<kernel::DesRuntime&>().generated_charge_storage))>> charge_nodes_;
    PoolImage<std::remove_cvref_t<decltype(field<dynamic_nodes>(std::declval<kernel::DesRuntime&>().generated_dynamic_types))>> dynamic_nodes_;
    PoolImage<std::remove_cvref_t<decltype(field<ring_array_nodes>(std::declval<kernel::DesRuntime&>().generated_ring_effect_arrays))>> ring_array_nodes_;
    PoolImage<std::remove_cvref_t<decltype(field<ring_map_nodes>(std::declval<kernel::DesRuntime&>().generated_ring_effect_maps))>> ring_map_nodes_;
    PoolImage<std::remove_cvref_t<decltype(field<ints_nodes>(field<descriptor_store>(std::declval<kernel::DesRuntime&>().generated_descriptor_collections)))>> descriptor_nodes_;
    std::remove_cvref_t<decltype(field<dynamic_slots>(std::declval<kernel::DesRuntime&>().generated_dynamic_types))> dynamic_slots_;
    std::remove_cvref_t<decltype(field<bag_slots>(std::declval<kernel::DesRuntime&>().generated_bag_arrays))> bag_slots_;
    std::remove_cvref_t<decltype(field<affected_slots>(std::declval<kernel::DesRuntime&>().generated_affected_arrays))> affected_slots_;
    std::remove_cvref_t<decltype(std::declval<kernel::DesRuntime&>().context_cube_advanced)> context_cube_advanced_;
    std::remove_cvref_t<decltype(std::declval<kernel::DesRuntime&>().context_rope_speedups)> context_rope_speedups_;
    std::remove_cvref_t<decltype(std::declval<kernel::DesRuntime&>().generated_dict_status)> generated_dict_status_;
    std::remove_cvref_t<decltype(std::declval<kernel::DesRuntime&>().generated_sandbag_active)> generated_sandbag_active_;
    std::remove_cvref_t<decltype(std::declval<kernel::DesRuntime&>().particle_draw_state)> particle_draw_state_;
    std::remove_cvref_t<decltype(std::declval<kernel::DesRuntime&>().particle_mega_literal)> particle_mega_literal_;
    std::remove_cvref_t<decltype(std::declval<kernel::DesRuntime&>().fatigue_source)> fatigue_source_;
    std::remove_cvref_t<decltype(std::declval<kernel::DesRuntime&>().published_fatigue_min_damage)> published_fatigue_min_damage_;
    events::Bus::Snapshot event_bus_;
    std::remove_cvref_t<decltype(std::declval<kernel::DesRuntime&>().event_limit)> event_limit_;
    std::vector<ring_effects::Record> ring_records_;
    std::vector<std::uint16_t> non_empty_pools_;
    static_assert(std::tuple_size_v<decltype(generated::ScalarStorage::counts)> == 492,
                  "Extend the snapshot's generated scalar pool inventory");
    void battle_state(battle::BattleState& s) {
        battle_.schema_version = s.schema_version; battle_.phase = s.phase; battle_.options = s.options; battle_.training_start = s.training_start; battle_.rng = s.rng;
        for (unsigned i = 0; i < 2; ++i) battle_.characters[i] = s.characters[i];
        require(battle_.items.reset(s.item_count));
        const bool copy_metrics = (s.options.record_per_item != 0);
        for (std::size_t i = 0; i < s.item_count; ++i) copy_item(battle_.items[i], s.items[i], copy_metrics);
        battle_.item_count = s.item_count;
        for (unsigned i = 0; i < 2; ++i) {
            auto& side = s.sides[i]; auto& saved = battle_.sides[i];
            // The source array views expire at the end of the original call.
            // Preserve validated counts only, even for a persistent cache hit.
            saved.input.referenced = side.input.referenced;
            saved.input.placed_count = side.input.placed_count;
            saved.input.created_gems = side.input.created_gems;
            saved.input.attached_gems = side.input.attached_gems;
            require(saved.inventory.copy_active_from(side.inventory)); require(saved.ordered.copy_active_from(side.ordered));
            require(saved.filled_cells.copy_active_from(side.filled_cells)); require(saved.bag_cells.copy_active_from(side.bag_cells));
            saved.cells = side.cells; saved.computed_geometry = side.computed_geometry; saved.cell_count = side.cell_count;
            saved.fast_grid = side.fast_grid; saved.fast_grid_count = side.fast_grid_count;
        }
        for (unsigned i = 0; i < 2; ++i) require(battle_.ordered_items[i].copy_active_from(s.ordered_items[i]));
        battle_.time = s.time; battle_.combat_time = s.combat_time; battle_.max_time = s.max_time; battle_.fatigue_counter = s.fatigue_counter; battle_.fatigue_damage = s.fatigue_damage;
        battle_.frame_counter = s.frame_counter; battle_.tick_count = s.tick_count; battle_.timer_pass_epoch = s.timer_pass_epoch;
        battle_.activated = s.activated; battle_.fight_ended = s.fight_ended; battle_.global_chain_open = s.global_chain_open; battle_.winner = s.winner;
        battle_.descriptor_epochs = s.descriptor_epochs; battle_.descriptor_epoch = s.descriptor_epoch;
    }
    void runtime(kernel::DesRuntime& h) {
        generated_backend_ = h.generated_backend;
        copy_active(rule_storage_, h.rule_storage); copy_active(item_epochs_, h.item_epochs); copy_active(generated_source_handles_, h.generated_source_handles);
        copy_active(param_entities_, field<param_entities>(h.parameter_storage));
        copy_active(param_modifiers_, field<param_modifiers>(h.parameter_storage)); param_extra_ = field<param_extra>(h.parameter_storage);
        scalar_actual_kinds_ = h.scalar_actual_kinds; copy_active(scalar_.local_slots, h.scalar_storage.local_slots);
        scalar_.counts = h.scalar_storage.counts; scalar_.active_layouts = h.scalar_storage.active_layouts;
        non_empty_pools_.clear();
        constexpr int kCapBase = __COUNTER__ + 1;
#define STATIC_V1_DES_CAPTURE_POOL(name) { \
        constexpr std::uint16_t kIdx = static_cast<std::uint16_t>(__COUNTER__ - kCapBase); \
        if (h.scalar_storage.name.size() != 0) { \
            non_empty_pools_.push_back(kIdx); \
            copy_active(scalar_.name, h.scalar_storage.name); \
        } \
    }
        STATIC_V1_DES_SNAPSHOT_SCALAR_POOLS(STATIC_V1_DES_CAPTURE_POOL)
#undef STATIC_V1_DES_CAPTURE_POOL
        static_assert(__COUNTER__ - kCapBase == 492);
        require(thor_effect_sources_rows_.copy_active_from(h.thor_effect_sources.rows)); thor_effect_sources_ready_limit_ = h.thor_effect_sources.ready_limit;
        timer_nodes_.capture_from(field<timer_nodes>(h.generated_timers), field<timer_active>(h.generated_timers));
        timer_owners_.capture_from(field<timer_owners>(h.generated_timers), field<timer_owner_active>(h.generated_timers));
        timer_status_ = field<timer_status>(h.generated_timers);
        items_nodes_.capture_from(field<items_nodes>(h.generated_item_arrays), field<items_active>(h.generated_item_arrays));
        ints_nodes_.capture_from(field<ints_nodes>(h.generated_int_arrays), field<ints_active>(h.generated_int_arrays));
        chess_nodes_.capture_from(field<chess_nodes>(h.generated_chess_cells), field<chess_active>(h.generated_chess_cells));
        item_dict_nodes_.capture_from(field<item_dict_nodes>(h.generated_item_dicts), field<item_dict_active>(h.generated_item_dicts));
        float_dict_nodes_.capture_from(field<float_dict_nodes>(h.generated_float_dicts), field<float_dict_active>(h.generated_float_dicts));
        index_dict_nodes_.capture_from(field<index_dict_nodes>(h.generated_item_index_dicts), field<index_dict_active>(h.generated_item_index_dicts));
        bool_dict_nodes_.capture_from(field<bool_dict_nodes>(h.generated_item_bool_dicts), field<bool_dict_active>(h.generated_item_bool_dicts));
        rope_dict_nodes_.capture_from(field<rope_dict_nodes>(h.generated_rope_float_dicts), field<rope_dict_active>(h.generated_rope_float_dicts));
        charge_nodes_.capture_from(field<charge_nodes>(h.generated_charge_storage), field<charge_active>(h.generated_charge_storage));
        dynamic_nodes_.capture_from(field<dynamic_nodes>(h.generated_dynamic_types), field<dynamic_active>(h.generated_dynamic_types));
        ring_array_nodes_.capture_from(field<ring_array_nodes>(h.generated_ring_effect_arrays), field<ring_array_active>(h.generated_ring_effect_arrays));
        ring_map_nodes_.capture_from(field<ring_map_nodes>(h.generated_ring_effect_maps), field<ring_map_active>(h.generated_ring_effect_maps));
        descriptor_nodes_.capture_from(field<ints_nodes>(field<descriptor_store>(h.generated_descriptor_collections)), field<ints_active>(field<descriptor_store>(h.generated_descriptor_collections)));
        dynamic_slots_ = field<dynamic_slots>(h.generated_dynamic_types);
        const auto& records = field<ring_records>(h.generated_ring_effect_records);
        const auto count = field<ring_record_active>(h.generated_ring_effect_records);
        ring_records_.assign(records.begin(), records.begin() + count);
        copy_active(bag_slots_, field<bag_slots>(h.generated_bag_arrays)); copy_active(affected_slots_, field<affected_slots>(h.generated_affected_arrays));
        context_cube_advanced_ = h.context_cube_advanced; context_rope_speedups_ = h.context_rope_speedups; generated_dict_status_ = h.generated_dict_status;
        generated_sandbag_active_ = h.generated_sandbag_active; particle_draw_state_ = h.particle_draw_state; particle_mega_literal_ = h.particle_mega_literal;
        fatigue_source_ = h.fatigue_source; published_fatigue_min_damage_ = h.published_fatigue_min_damage; event_bus_.capture(h.event.bus);
        event_limit_ = h.event_limit;
    }
    // Keep the original write order, active-prefix copies, and tail resets.
    void restore_to(battle::BattleState& s, kernel::DesRuntime& h, const abi::PackedSide* player,
                    const abi::PackedSide* opponent, bool record_per_item) const {
        s.schema_version = battle_.schema_version; s.phase = battle_.phase; s.options = battle_.options; s.training_start = battle_.training_start; s.rng = battle_.rng;
        for (unsigned i = 0; i < 2; ++i) s.characters[i] = battle_.characters[i];
        if (s.items.size() > battle_.items.size()) {
            for (std::size_t i = battle_.items.size(); i < s.items.size(); ++i) s.items[i].reset_for_reuse();
        }
        require(s.items.prepare_for_overwrite(battle_.items.size()));
        // Capture without recording leaves the image's freshly reset metric
        // tail at zero. Restore it when a later caller enables recording.
        const bool copy_metrics = record_per_item || battle_.options.record_per_item != 0;
        for (std::size_t i = 0; i < battle_.items.size(); ++i) copy_item(s.items[i], battle_.items[i], copy_metrics);
        s.item_count = battle_.item_count;
        for (unsigned i = 0; i < 2; ++i) {
            auto& side = s.sides[i]; const auto& saved = battle_.sides[i];
            const auto* source = i ? opponent : player;
            side.input = saved.input;
            side.input.source = source;
            side.input.items = {source->items, saved.input.referenced.items};
            side.input.cells_xy = source->cells_xy;
            side.input.affected_groups = source->affected_groups;
            side.input.activation_order = {source->activation_order, saved.input.referenced.activation_order};
            require(side.inventory.copy_active_from(saved.inventory)); require(side.ordered.copy_active_from(saved.ordered));
            require(side.filled_cells.copy_active_from(saved.filled_cells)); require(side.bag_cells.copy_active_from(saved.bag_cells));
            side.cells = saved.cells; side.computed_geometry = saved.computed_geometry; side.cell_count = saved.cell_count;
            side.fast_grid = saved.fast_grid; side.fast_grid_count = saved.fast_grid_count;
        }
        for (unsigned i = 0; i < 2; ++i) require(s.ordered_items[i].copy_active_from(battle_.ordered_items[i]));
        s.time = battle_.time; s.combat_time = battle_.combat_time; s.max_time = battle_.max_time; s.fatigue_counter = battle_.fatigue_counter; s.fatigue_damage = battle_.fatigue_damage;
        s.frame_counter = battle_.frame_counter; s.tick_count = battle_.tick_count; s.timer_pass_epoch = battle_.timer_pass_epoch;
        s.activated = battle_.activated; s.fight_ended = battle_.fight_ended; s.global_chain_open = battle_.global_chain_open; s.winner = battle_.winner;
        s.descriptor_epochs = battle_.descriptor_epochs; s.descriptor_epoch = battle_.descriptor_epoch;
        h.generated_backend = generated_backend_;
        copy_active(h.rule_storage, rule_storage_); copy_active(h.item_epochs, item_epochs_); copy_active(h.generated_source_handles, generated_source_handles_);
        copy_active(field<param_entities>(h.parameter_storage), param_entities_);
        copy_active(field<param_modifiers>(h.parameter_storage), param_modifiers_); field<param_extra>(h.parameter_storage) = param_extra_;
        h.scalar_actual_kinds = scalar_actual_kinds_; copy_active(h.scalar_storage.local_slots, scalar_.local_slots);
        if (h.scalar_storage.active_layouts != scalar_.active_layouts) {
            for (const auto group : h.scalar_storage.active_layouts) {
                constexpr int kClrBase = __COUNTER__ + 1;
                switch (group) {
#define STATIC_V1_DES_CLEAR_POOL(name) case (__COUNTER__ - kClrBase): h.scalar_storage.name.clear(); break;
                    STATIC_V1_DES_SNAPSHOT_SCALAR_POOLS(STATIC_V1_DES_CLEAR_POOL)
#undef STATIC_V1_DES_CLEAR_POOL
                }
                static_assert(__COUNTER__ - kClrBase == 492);
            }
        }
        if (h.scalar_storage.pool_0.size() != 0 && scalar_.pool_0.size() == 0) h.scalar_storage.pool_0.clear();
        h.scalar_storage.counts = scalar_.counts; h.scalar_storage.active_layouts = scalar_.active_layouts;
        for (const auto group : non_empty_pools_) {
            constexpr int kResBase = __COUNTER__ + 1;
            switch (group) {
#define STATIC_V1_DES_RESTORE_POOL(name) case (__COUNTER__ - kResBase): copy_active(h.scalar_storage.name, scalar_.name); break;
                STATIC_V1_DES_SNAPSHOT_SCALAR_POOLS(STATIC_V1_DES_RESTORE_POOL)
#undef STATIC_V1_DES_RESTORE_POOL
            }
            static_assert(__COUNTER__ - kResBase == 492);
        }
        require(h.thor_effect_sources.rows.copy_active_from(thor_effect_sources_rows_)); h.thor_effect_sources.ready_limit = thor_effect_sources_ready_limit_;
        timer_nodes_.restore_to(field<timer_nodes>(h.generated_timers), field<timer_active>(h.generated_timers));
        timer_owners_.restore_to(field<timer_owners>(h.generated_timers), field<timer_owner_active>(h.generated_timers));
        field<timer_status>(h.generated_timers) = timer_status_;
        items_nodes_.restore_to(field<items_nodes>(h.generated_item_arrays), field<items_active>(h.generated_item_arrays));
        ints_nodes_.restore_to(field<ints_nodes>(h.generated_int_arrays), field<ints_active>(h.generated_int_arrays));
        chess_nodes_.restore_to(field<chess_nodes>(h.generated_chess_cells), field<chess_active>(h.generated_chess_cells));
        item_dict_nodes_.restore_to(field<item_dict_nodes>(h.generated_item_dicts), field<item_dict_active>(h.generated_item_dicts));
        float_dict_nodes_.restore_to(field<float_dict_nodes>(h.generated_float_dicts), field<float_dict_active>(h.generated_float_dicts));
        index_dict_nodes_.restore_to(field<index_dict_nodes>(h.generated_item_index_dicts), field<index_dict_active>(h.generated_item_index_dicts));
        bool_dict_nodes_.restore_to(field<bool_dict_nodes>(h.generated_item_bool_dicts), field<bool_dict_active>(h.generated_item_bool_dicts));
        rope_dict_nodes_.restore_to(field<rope_dict_nodes>(h.generated_rope_float_dicts), field<rope_dict_active>(h.generated_rope_float_dicts));
        charge_nodes_.restore_to(field<charge_nodes>(h.generated_charge_storage), field<charge_active>(h.generated_charge_storage));
        dynamic_nodes_.restore_to(field<dynamic_nodes>(h.generated_dynamic_types), field<dynamic_active>(h.generated_dynamic_types));
        ring_array_nodes_.restore_to(field<ring_array_nodes>(h.generated_ring_effect_arrays), field<ring_array_active>(h.generated_ring_effect_arrays));
        ring_map_nodes_.restore_to(field<ring_map_nodes>(h.generated_ring_effect_maps), field<ring_map_active>(h.generated_ring_effect_maps));
        descriptor_nodes_.restore_to(field<ints_nodes>(field<descriptor_store>(h.generated_descriptor_collections)), field<ints_active>(field<descriptor_store>(h.generated_descriptor_collections)));
        field<dynamic_slots>(h.generated_dynamic_types) = dynamic_slots_;
        // Index handles permit record growth; node pools stay in place.
        auto& records = field<ring_records>(h.generated_ring_effect_records);
        auto& count = field<ring_record_active>(h.generated_ring_effect_records);
        if (records.size() < ring_records_.size()) records.resize(ring_records_.size());
        std::copy(ring_records_.begin(), ring_records_.end(), records.begin());
        for (auto i = ring_records_.size(); i < count; ++i) records[i] = {};
        count = ring_records_.size();
        copy_active(field<bag_slots>(h.generated_bag_arrays), bag_slots_); copy_active(field<affected_slots>(h.generated_affected_arrays), affected_slots_);
        h.context_cube_advanced = context_cube_advanced_; h.context_rope_speedups = context_rope_speedups_; h.generated_dict_status = generated_dict_status_;
        h.generated_sandbag_active = generated_sandbag_active_; h.particle_draw_state = particle_draw_state_; h.particle_mega_literal = particle_mega_literal_;
        h.fatigue_source = fatigue_source_; h.published_fatigue_min_damage = published_fatigue_min_damage_; h.event.bus.restore_from(event_bus_);
        h.event_limit = event_limit_;
    }
};
#undef STATIC_V1_DES_SNAPSHOT_SCALAR_POOLS
inline void reset_combat(kernel::DesRuntime& h) {
    h.valid = true; h.rule_error = {}; h.failed_entity = no_entity;
    h.retain_visual_rng = false; h.observer_hook = nullptr;
    h.rules = h.generated_backend ? nullptr : h.rule_storage.data();
    h.event.events.reset(); h.event.pending.clear();
    h.event.mode = events::Logging::instant; h.event.error = events::Error::none;
    h.stacks.reset(); h.damage_storage.reset(); h.startup_storage.reset();
    h.frames = {}; h.frames.native_frame_rng = false;
    h.visuals.initialize(h.s.training_start, h.s.training_start,
                         h.s.training_start && !h.s.options.label_rng_enabled ? 3 : 0);
    h.visuals.failure_entity = no_entity;
    h.failure = {}; h.score = {}; h.in_timer = h.pending_end = false;
    h.replay_util_time = 0;
    h.hidden_log_pending = false; h.hidden_written = h.hidden_previous = h.hidden_rendered = 0;
    h.hidden_next = 0; h.hidden_rows.clear();
    h.replay_host_draws = {}; h.replay_host_next = 0; h.replay_host_invalid = false;
    h.card_deferred_starts.reset(); h.rule_blinding_idle_reset();
    field<timer_depth>(h.generated_timers) = 0;
    h.des_scheduler = nullptr;
    for (auto& call : h.des_startup) call = {};
    h.des_startup_count = 0;
    h.des_clock = h.des_context_origin = h.des_active_context_origin = h.des_activation_clock = 0;
    h.des_activation_tick = h.des_cursor_tick = 0;
    h.des_context_frame_origin = h.des_active_frame_origin = 0;
    h.des_activated = h.des_context_pending = false;
    h.des_item_orders.clear();
}
inline void reseed(battle::BattleState& s) {
    // Exact lifecycle::assemble/create_item draws for openings without
    // seed-dependent rule bodies (MagicRing is handled by cold assembly).
    // Restore adapters as well as streams; PCG discard counts are insufficient.
    s.rng.core = RngStream::core_initialized(static_cast<std::int64_t>(s.options.seed));
    s.rng.math = RngStream::seeded(s.options.seed);
    const auto character = [&](unsigned side) {
        auto& c = s.characters[side];
        for (auto* adapter : {&c.accuracy_rng, &c.crit_rng, &c.crit_resistance_rng, &c.stun_resistance_rng}) {
            *adapter = BalancedRng::defaults(); adapter->initialize(&s.rng.core);
        }
    };
    character(0);
    if (s.options.reseed_after_player_character) s.rng.core.set_seed(s.options.seed);
    else character(1);
    for (unsigned side = 0; side < 2; ++side) {
        if (side == 1 && s.options.reseed_after_player_character) character(1);
        // Include detached excess gems in entity construction order.
        for (std::size_t i = 0; i < s.item_count; ++i) if (s.items[i].side == side) {
            auto& item = s.items[i];
            item.chance_rng = BalancedRng::defaults(); item.chance_rng.initialize(&s.rng.core);
            for (std::int32_t depth = 1; depth < s.meta(item.id).scene_depth; ++depth) {
                item.chance_rng = BalancedRng::defaults(); item.chance_rng.initialize(&s.rng.core);
            }
        }
    }
}
} // namespace static_v1::kernel_runner::des_snapshot_detail

namespace static_v1::kernel_runner {
// PackedSide inputs must stay alive AND immutable. Keys compare pointers, not
// packet contents. Recapture after begin/reset/reassembly, even on the same pair.
// training_start belongs to the captured assembly (initial stamina depends on
// it). All BattleOptions may vary. MagicRing (including its catalog aliases and
// packed gems) randomizes real effects during ready; on seed/reseed changes it
// requires cold assembly in the SAME workspace and a replacement capture. This
// preserves placement-time observations as well as RNG. Other openings replay
// only adapter construction. max_time is set by begin; remaining options,
// including rng_state, act at install or later. Strict-A, installed replay,
// concurrent/reentrant use is unsupported.
class DesOpeningSnapshot {
    std::unique_ptr<des_snapshot_detail::Image> image_;
    const battle::BattleState* state_ = nullptr;
    const kernel::DesRuntime* runtime_ = nullptr;
    const abi::PackedSide* player_ = nullptr;
    const abi::PackedSide* opponent_ = nullptr;
    const battle::ItemState* items_ = nullptr;
    abi::PackedSide player_copy_{}, opponent_copy_{};
    std::uint64_t epoch_ = 0, seed_ = 0;
    std::int32_t reseed_ = 0;
    bool seed_dependent_assembly_ = false;
public:
    DesOpeningSnapshot() noexcept = default;
    bool needs_reassembly(const abi::BattleOptions& options) const noexcept {
        return seed_dependent_assembly_ &&
            (options.seed != seed_ || options.reseed_after_player_character != reseed_);
    }
    DesOpeningSnapshot(const DesOpeningSnapshot&) = delete;
    DesOpeningSnapshot& operator=(const DesOpeningSnapshot&) = delete;
    DesOpeningSnapshot(DesOpeningSnapshot&&) noexcept = default;
    DesOpeningSnapshot& operator=(DesOpeningSnapshot&&) noexcept = default;
    void clear() noexcept {
        image_.reset(); state_ = nullptr; runtime_ = nullptr; seed_dependent_assembly_ = false;
    }
    bool matches(const abi::PackedSide* player, const abi::PackedSide* opponent) const noexcept {
        if (!image_ || !player || !opponent) return false;
        return (player == player_ && opponent == opponent_) ||
               (std::memcmp(&player_copy_, player, sizeof(abi::PackedSide)) == 0 &&
                std::memcmp(&opponent_copy_, opponent, sizeof(abi::PackedSide)) == 0);
    }
    bool matches(const battle::BattleState& s, const kernel::DesRuntime& h,
                 const abi::PackedSide* player, const abi::PackedSide* opponent) const noexcept {
        return matches(player, opponent) && state_ == &s && runtime_ == &h && &h.s == &s &&
               s.descriptor_epoch == epoch_ && s.items.data() == items_;
    }
    bool capture(battle::BattleState& s, kernel::DesRuntime& h,
                 const abi::PackedSide* player, const abi::PackedSide* opponent) noexcept {
        clear();
        if (&h.s != &s || !player || !opponent || s.sides[0].input.source != player ||
            s.sides[1].input.source != opponent || s.phase != battle::Phase::AfterAssembly ||
            s.schema_version != 1 || s.item_count != s.items.size() ||
            s.time != 0 || s.combat_time != 0 || s.frame_counter || s.tick_count || s.timer_pass_epoch ||
            s.fatigue_counter != 0 || s.fatigue_damage != 0 || s.activated || s.fight_ended ||
            s.global_chain_open || s.winner != -1 || h.event.events.count ||
            !h.event.pending.empty() || h.event.error != events::Error::none ||
            h.event.events.error != events::Error::none || h.in_timer || h.pending_end ||
            h.generated_timers.status() != rule_timers::Status::ok ||
            h.generated_dict_status != dicts::Status::ok || !h.good() || h.retain_visual_rng || h.visuals.retain_rng ||
            h.des_scheduler || h.startup_storage.phase != startup::Phase::Empty ||
            des_snapshot_detail::field<des_snapshot_detail::timer_depth>(h.generated_timers)) return false;
        try {
            auto next = std::make_unique<des_snapshot_detail::Image>();
            next->battle_state(s); next->runtime(h);
            state_ = &s; runtime_ = &h; player_ = player; opponent_ = opponent;
            player_copy_ = *player; opponent_copy_ = *opponent;
            epoch_ = s.descriptor_epoch; items_ = s.items.data();
            seed_ = s.options.seed; reseed_ = s.options.reseed_after_player_character;
            for (std::size_t i = 0; i < s.item_count; ++i)
                if (s.meta(s.items[i].id).script == catalog::ScriptKind::gd_core_items_Exclusive_MagicRing)
                    seed_dependent_assembly_ = true;
            image_ = std::move(next); return true;
        } catch (...) { clear(); return false; }
    }
    bool capture(battle::BattleState& s, kernel::DesRuntime& h) noexcept {
        return capture(s, h, s.sides[0].input.source, s.sides[1].input.source);
    }
    // Key rejection leaves the workspace untouched. An allocation exception
    // invalidates this snapshot; callers must cold begin+reset+assemble the
    // partially restored workspace. No exception escapes capture or restore.
    bool restore(battle::BattleState& s, kernel::DesRuntime& h, const abi::BattleOptions& options,
                 const abi::PackedSide* player, const abi::PackedSide* opponent) noexcept {
        if (!matches(s, h, player, opponent) || h.des_scheduler) return false;
        const auto next_options = options; // May alias s.options.
        try {
            image_->restore_to(s, h, player, opponent, next_options.record_per_item != 0);
            s.options = next_options;
            s.max_time = next_options.max_time > 0 ? next_options.max_time : 180.0;
            const bool changed = next_options.seed != seed_ ||
                                 next_options.reseed_after_player_character != reseed_;
            if (changed && seed_dependent_assembly_) {
                // Replaying randEffects against the completed inventory would
                // issue type notifications at the wrong construction point.
                // Use the original source lifecycle instead. begin/reset retain
                // Node ownership; recapture binds the new assembly epoch/seed.
                input::SceneView scene;
                const bool training = s.training_start, generated = h.generated_backend;
                const auto validated = input::validate_c_api(player, opponent, &next_options,
                    {kernel::admitted_kinds, catalog::kDefaultSockets}, input::Limits{}, scene);
                if (!validated || !battle::begin(scene, s, training))
                    throw std::logic_error("DES seed-dependent opening rejected");
                h.reset(generated);
                if (generated) h.reset_generated_scalar_rules();
                h.retain_visual_rng = false;
                h.visuals.initialize(training, training, training && !next_options.label_rng_enabled ? 3 : 0);
                h.frames.native_frame_rng = false;
                if (!battle::assemble(scene, s, h) || !h.good())
                    throw std::logic_error("DES seed-dependent assembly failed");
                des_snapshot_detail::reset_combat(h);
                if (!capture(s, h, player, opponent)) { h.valid = false; return false; }
                return true;
            }
            if (changed)
                des_snapshot_detail::reseed(s);
            des_snapshot_detail::reset_combat(h);
            return true;
        } catch (...) { clear(); h.valid = false; return false; }
    }
    bool restore(battle::BattleState& s, kernel::DesRuntime& h, const abi::BattleOptions& options) noexcept {
        return restore(s, h, options, s.sides[0].input.source, s.sides[1].input.source);
    }
    bool restore_cached(battle::BattleState& s, kernel::DesRuntime& h, const abi::BattleOptions& options,
                        const abi::PackedSide* player, const abi::PackedSide* opponent) noexcept {
        if (!image_ || !player || !opponent || state_ != &s || runtime_ != &h || &h.s != &s || h.des_scheduler)
            return false;
        const auto next_options = options; // May alias s.options.
        try {
            image_->restore_to(s, h, player, opponent, next_options.record_per_item != 0);
            s.options = next_options;
            s.max_time = next_options.max_time > 0 ? next_options.max_time : 180.0;
            const bool changed = next_options.seed != seed_ ||
                                 next_options.reseed_after_player_character != reseed_;
            if (changed && seed_dependent_assembly_) {
                input::SceneView scene;
                const bool training = s.training_start, generated = h.generated_backend;
                const auto validated = input::validate_c_api(player, opponent, &next_options,
                    {kernel::admitted_kinds, catalog::kDefaultSockets}, input::Limits{}, scene);
                if (!validated || !battle::begin(scene, s, training))
                    throw std::logic_error("DES seed-dependent opening rejected");
                h.reset(generated);
                if (generated) h.reset_generated_scalar_rules();
                h.retain_visual_rng = false;
                h.visuals.initialize(training, training, training && !next_options.label_rng_enabled ? 3 : 0);
                h.frames.native_frame_rng = false;
                if (!battle::assemble(scene, s, h) || !h.good())
                    throw std::logic_error("DES seed-dependent assembly failed");
                des_snapshot_detail::reset_combat(h);
                if (!capture(s, h, player, opponent)) { h.valid = false; return false; }
                return true;
            }
            if (changed)
                des_snapshot_detail::reseed(s);
            des_snapshot_detail::reset_combat(h);
            return true;
        } catch (...) { clear(); h.valid = false; return false; }
    }
};

namespace des_snapshot_detail {
// Dense, owning values only. Item and group offsets are relative to these
// buffers. No EntityId, runtime handle, caller pointer or mutable battle state.
// Populate only while filling a local cache slot, then use const comparisons.
class PackedLayout {
    friend struct PackedSideContentKey;
    std::vector<abi::PackedItem> items;
    std::vector<std::int16_t> cells_xy;
    std::vector<abi::PackedAffectedGroup> affected_groups;

    void assign(const abi::PackedSide& side, const SideExtent& ext) {
        if (side.n_items) items.assign(side.items, side.items + side.n_items);
        else items.clear();
        if (ext.cell_pairs) cells_xy.assign(side.cells_xy, side.cells_xy + ext.cell_pairs * 2);
        else cells_xy.clear();
        if (ext.affected_groups)
            affected_groups.assign(side.affected_groups, side.affected_groups + ext.affected_groups);
        else affected_groups.clear();
    }

    void clear() noexcept {
        items.clear();
        cells_xy.clear();
        affected_groups.clear();
    }

public:
    bool equals(const abi::PackedSide& side, const SideExtent& ext) const noexcept {
        return items.size() == static_cast<std::size_t>(side.n_items) &&
               cells_xy.size() == ext.cell_pairs * 2 &&
               affected_groups.size() == ext.affected_groups &&
               (items.empty() || !std::memcmp(items.data(), side.items, items.size() * sizeof(abi::PackedItem))) &&
               (cells_xy.empty() || !std::memcmp(cells_xy.data(), side.cells_xy, cells_xy.size() * sizeof(std::int16_t))) &&
               (affected_groups.empty() || !std::memcmp(affected_groups.data(), side.affected_groups,
                                                         affected_groups.size() * sizeof(abi::PackedAffectedGroup)));
    }
};

struct PackedSideContentKey {
    std::int32_t char_class = 0;
    std::uint64_t health_bits = 0;
    std::uint64_t stamina_bits = 0;
    std::uint64_t base_max_stamina_bits = 0;
    std::uint64_t regen_bits = 0;
    std::uint64_t snapshot_stamina_bits = 0;
    std::uint64_t digest = 0;
    PackedLayout layout;
    std::vector<std::int32_t> activation_order;

    bool assign(const abi::PackedSide& side, const SideExtent& ext) {
        char_class = side.char_class;
        health_bits = std::bit_cast<std::uint64_t>(side.health);
        stamina_bits = std::bit_cast<std::uint64_t>(side.stamina);
        base_max_stamina_bits = std::bit_cast<std::uint64_t>(side.base_max_stamina);
        regen_bits = std::bit_cast<std::uint64_t>(side.regen);
        snapshot_stamina_bits = std::bit_cast<std::uint64_t>(side.snapshot_stamina);
        digest = ext.digest;
        layout.assign(side, ext);
        if (side.n_activation_order)
            activation_order.assign(side.activation_order, side.activation_order + side.n_activation_order);
        else activation_order.clear();
        return true;
    }

    bool equals(const abi::PackedSide& side, const SideExtent& ext) const noexcept {
        if (digest != ext.digest ||
            char_class != side.char_class ||
            health_bits != std::bit_cast<std::uint64_t>(side.health) ||
            stamina_bits != std::bit_cast<std::uint64_t>(side.stamina) ||
            base_max_stamina_bits != std::bit_cast<std::uint64_t>(side.base_max_stamina) ||
            regen_bits != std::bit_cast<std::uint64_t>(side.regen) ||
            snapshot_stamina_bits != std::bit_cast<std::uint64_t>(side.snapshot_stamina) ||
            activation_order.size() != static_cast<std::size_t>(side.n_activation_order) ||
            !layout.equals(side, ext)) {
            return false;
        }
        if (!activation_order.empty() &&
            std::memcmp(activation_order.data(), side.activation_order, activation_order.size() * sizeof(std::int32_t)) != 0)
            return false;
        return true;
    }

    void clear() noexcept {
        digest = 0;
        layout.clear();
        activation_order.clear();
    }
};
} // namespace des_snapshot_detail

class DesSnapshotCache {
public:
    static constexpr std::size_t kCapacity = 16;

private:
    struct Entry {
        bool occupied = false;
        // A second request for the same replacement seed justifies a new image.
        // These fields only decide admission, never whether a hit is valid.
        bool deferred = false;
        std::int32_t deferred_reseed = 0;
        std::uint64_t deferred_seed = 0;
        std::uint64_t combined_digest = 0;
        std::uint64_t stamp = 0;
        des_snapshot_detail::PackedSideContentKey player_key;
        des_snapshot_detail::PackedSideContentKey opponent_key;
        DesOpeningSnapshot snap;

        void clear() noexcept {
            occupied = false;
            deferred = false;
            combined_digest = 0;
            stamp = 0;
            player_key.clear();
            opponent_key.clear();
            snap.clear();
        }
    };

    std::array<Entry, kCapacity> entries_{};
    std::uint64_t clock_ = 0;

    Entry* find_entry(const abi::PackedSide* player, const abi::PackedSide* opponent,
                      des_snapshot_detail::SideExtent& p_ext,
                      des_snapshot_detail::SideExtent& o_ext,
                      std::uint64_t& combined,
                      const des_snapshot_detail::PairExtent* prepared = nullptr) const noexcept {
        if (!player || !opponent) return nullptr;
        if (!des_snapshot_detail::read_extents(*player, *opponent, prepared, p_ext, o_ext)) return nullptr;
        combined = des_snapshot_detail::combine_digest(p_ext.digest, o_ext.digest);
        for (const auto& entry : entries_) {
            if (!entry.occupied || entry.combined_digest != combined) continue;
            if (entry.player_key.equals(*player, p_ext) && entry.opponent_key.equals(*opponent, o_ext))
                return const_cast<Entry*>(&entry);
        }
        return nullptr;
    }

public:
    bool probe(const abi::PackedSide* player, const abi::PackedSide* opponent,
               des_snapshot_detail::Lookup& lookup,
               const des_snapshot_detail::PairExtent* prepared = nullptr) const noexcept {
        des_snapshot_detail::SideExtent p_ext, o_ext;
        std::uint64_t combined = 0;
        const Entry* entry = find_entry(player, opponent, p_ext, o_ext, combined, prepared);
        lookup = {this, player, opponent, entry ? std::size_t(entry - entries_.data()) : kCapacity,
                  entry ? entry->stamp : 0};
        return entry != nullptr;
    }
    bool matches(const abi::PackedSide* player, const abi::PackedSide* opponent) const noexcept {
        des_snapshot_detail::SideExtent p_ext, o_ext;
        std::uint64_t combined = 0;
        return find_entry(player, opponent, p_ext, o_ext, combined) != nullptr;
    }

    bool restore(battle::BattleState& s, kernel::DesRuntime& h, const abi::BattleOptions& options,
                 const abi::PackedSide* player, const abi::PackedSide* opponent,
                 const des_snapshot_detail::Lookup* lookup = nullptr, bool skip_seed_restore = false,
                 bool* defer_capture = nullptr) noexcept {
        if (defer_capture) *defer_capture = false;
        des_snapshot_detail::SideExtent p_ext, o_ext;
        std::uint64_t combined = 0;
        Entry* entry = nullptr;
        if (lookup) {
            if (lookup->cache != this || player != lookup->player || opponent != lookup->opponent ||
                lookup->slot >= kCapacity) return false;
            entry = &entries_[lookup->slot];
            if (!entry->occupied || entry->stamp != lookup->stamp) return false;
        } else {
            entry = find_entry(player, opponent, p_ext, o_ext, combined);
        }
        if (!entry) return false;
        // No state has been touched yet. The caller can cold-assemble and
        // recapture instead of restoring a graph that would be discarded.
        if ((skip_seed_restore || defer_capture) && entry->snap.needs_reassembly(options)) {
            if (defer_capture) {
                // Keep the original image across a stream of one-off seeds.
                // A repeated replacement seed goes through ordinary cold capture.
                *defer_capture = !entry->deferred || entry->deferred_seed != options.seed ||
                                 entry->deferred_reseed != options.reseed_after_player_character;
                entry->deferred = true;
                entry->deferred_seed = options.seed;
                entry->deferred_reseed = options.reseed_after_player_character;
            }
            return false;
        }
        if (!entry->snap.restore_cached(s, h, options, player, opponent)) {
            entry->clear();
            return false;
        }
        entry->deferred = false;
        entry->stamp = ++clock_;
        return true;
    }

    bool capture(battle::BattleState& s, kernel::DesRuntime& h,
                 const abi::PackedSide* player, const abi::PackedSide* opponent,
                 const des_snapshot_detail::PairExtent* prepared = nullptr) noexcept {
        if (!player || !opponent) return false;
        des_snapshot_detail::SideExtent p_ext, o_ext;
        if (!des_snapshot_detail::read_extents(*player, *opponent, prepared, p_ext, o_ext)) return false;
        const std::uint64_t combined = des_snapshot_detail::combine_digest(p_ext.digest, o_ext.digest);

        Entry* target = nullptr;
        for (auto& entry : entries_) {
            if (entry.occupied && entry.combined_digest == combined &&
                entry.player_key.equals(*player, p_ext) && entry.opponent_key.equals(*opponent, o_ext)) {
                target = &entry;
                break;
            }
            if (!entry.occupied && !target) {
                target = &entry;
            }
        }
        if (!target) {
            target = &entries_[0];
            for (std::size_t i = 1; i < kCapacity; ++i) {
                if (entries_[i].stamp < target->stamp) target = &entries_[i];
            }
        }
        try {
            target->player_key.assign(*player, p_ext);
            target->opponent_key.assign(*opponent, o_ext);
            if (!target->snap.capture(s, h, player, opponent)) {
                target->clear();
                return false;
            }
            target->deferred = false;
            target->combined_digest = combined;
            target->occupied = true;
            target->stamp = ++clock_;
            return true;
        } catch (...) {
            target->clear();
            return false;
        }
    }
};
} // namespace static_v1::kernel_runner
