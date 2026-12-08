#pragma once
#include "core_runtime.hpp"
#include <functional>
#include <memory>
#include <stdexcept>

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
inline void copy_item(battle::ItemState& to, const battle::ItemState& from) {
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
    std::memcpy(dst + tail, src + tail, sizeof(to) - tail);
}
struct Image {
    std::vector<std::function<void()>> writes;
    template<class T> void save(T& destination) {
        writes.emplace_back([&destination, value = destination] { destination = value; });
    }
    // One erased byte-copy closure avoids instantiating vector/function
    // ownership machinery separately for all 492 trivial scalar pool types.
    void active_bytes(void* destination, const void* source, std::size_t count,
                      std::size_t width, void (*write)(void*, const void*, std::size_t)) {
        std::vector<unsigned char> values(count * width);
        if (!values.empty()) std::memcpy(values.data(), source, values.size());
        writes.emplace_back([destination, count, write, values = std::move(values)] {
            write(destination, values.data(), count);
        });
    }
    template<class T> void active(ActiveStorage<T>& destination) {
        static_assert(std::is_trivially_copyable_v<T>);
        active_bytes(&destination, destination.data(), destination.size(), sizeof(T),
            [](void* object, const void* bytes, std::size_t count) {
                auto& storage = *static_cast<ActiveStorage<T>*>(object);
                require(storage.reset(count));
                if (count) std::memcpy(storage.data(), bytes, count * sizeof(T));
            });
    }
    template<class T> void list(GrowingList<T>& destination) {
        auto values = std::make_shared<GrowingList<T>>();
        require(values->copy_active_from(destination));
        writes.emplace_back([&destination, values] { require(destination.copy_active_from(*values)); });
    }
    template<class Nodes, class Count> void pool(Nodes& nodes, Count& count) {
        using Node = typename Nodes::value_type::element_type;
        std::vector<Node> values;
        values.reserve(count);
        for (std::size_t i = 0; i < count; ++i) values.push_back(clone_node(*nodes[i]));
        writes.emplace_back([&nodes, &count, values = std::move(values)] {
            if (nodes.size() < values.size()) throw std::logic_error("expired DES pool");
            const auto old = count;
            for (std::size_t i = 0; i < values.size(); ++i) write_node(*nodes[i], values[i]);
            for (std::size_t i = values.size(); i < old; ++i) clear_node(*nodes[i]);
            count = values.size();
        });
    }
    void battle_state(battle::BattleState& s) {
        save(s.schema_version); save(s.phase); save(s.options); save(s.training_start); save(s.rng);
        for (auto& c : s.characters) save(c);
        auto items = std::make_shared<OwnedActiveStorage<battle::ItemState>>();
        require(items->reset(s.item_count));
        for (std::size_t i = 0; i < s.item_count; ++i) copy_item((*items)[i], s.items[i]);
        writes.emplace_back([&s, items] {
            for (std::size_t i = items->size(); i < s.items.size(); ++i) s.items[i].reset_for_reuse();
            require(s.items.reset(items->size()));
            for (std::size_t i = 0; i < items->size(); ++i) copy_item(s.items[i], (*items)[i]);
        });
        save(s.item_count);
        for (auto& side : s.sides) {
            save(side.input); list(side.inventory); list(side.ordered);
            list(side.filled_cells); list(side.bag_cells);
            save(side.cells); save(side.computed_geometry); save(side.cell_count);
        }
        for (auto& order : s.ordered_items) list(order);
        save(s.time); save(s.combat_time); save(s.max_time); save(s.fatigue_counter); save(s.fatigue_damage);
        save(s.frame_counter); save(s.tick_count); save(s.timer_pass_epoch);
        save(s.activated); save(s.fight_ended); save(s.global_chain_open); save(s.winner);
        save(s.descriptor_epochs); save(s.descriptor_epoch);
    }
    void runtime(kernel::DesRuntime& h) {
        save(h.generated_backend);
        active(h.rule_storage); active(h.item_epochs); active(h.generated_source_handles);
        active(field<param_entities>(h.parameter_storage));
        active(field<param_modifiers>(h.parameter_storage)); save(field<param_extra>(h.parameter_storage));
        save(h.scalar_actual_kinds); active(h.scalar_storage.local_slots);
        save(h.scalar_storage.counts); save(h.scalar_storage.active_layouts);
        static_assert(std::tuple_size_v<decltype(generated::ScalarStorage::counts)> == 492,
                      "Extend the snapshot's generated scalar pool inventory");
        // Explicit current ScalarStorage inventory (492 pools). Extend when regenerated.
        active(h.scalar_storage.pool_0); active(h.scalar_storage.pool_1); active(h.scalar_storage.pool_2); active(h.scalar_storage.pool_3);
        active(h.scalar_storage.pool_4); active(h.scalar_storage.pool_5); active(h.scalar_storage.pool_6); active(h.scalar_storage.pool_7);
        active(h.scalar_storage.pool_8); active(h.scalar_storage.pool_9); active(h.scalar_storage.pool_10); active(h.scalar_storage.pool_11);
        active(h.scalar_storage.pool_12); active(h.scalar_storage.pool_13); active(h.scalar_storage.pool_14); active(h.scalar_storage.pool_15);
        active(h.scalar_storage.pool_16); active(h.scalar_storage.pool_17); active(h.scalar_storage.pool_18); active(h.scalar_storage.pool_19);
        active(h.scalar_storage.pool_20); active(h.scalar_storage.pool_21); active(h.scalar_storage.pool_22); active(h.scalar_storage.pool_23);
        active(h.scalar_storage.pool_24); active(h.scalar_storage.pool_25); active(h.scalar_storage.pool_26); active(h.scalar_storage.pool_27);
        active(h.scalar_storage.pool_28); active(h.scalar_storage.pool_29); active(h.scalar_storage.pool_30); active(h.scalar_storage.pool_31);
        active(h.scalar_storage.pool_32); active(h.scalar_storage.pool_33); active(h.scalar_storage.pool_34); active(h.scalar_storage.pool_35);
        active(h.scalar_storage.pool_36); active(h.scalar_storage.pool_37); active(h.scalar_storage.pool_38); active(h.scalar_storage.pool_39);
        active(h.scalar_storage.pool_40); active(h.scalar_storage.pool_41); active(h.scalar_storage.pool_42); active(h.scalar_storage.pool_43);
        active(h.scalar_storage.pool_44); active(h.scalar_storage.pool_45); active(h.scalar_storage.pool_46); active(h.scalar_storage.pool_47);
        active(h.scalar_storage.pool_48); active(h.scalar_storage.pool_49); active(h.scalar_storage.pool_50); active(h.scalar_storage.pool_51);
        active(h.scalar_storage.pool_52); active(h.scalar_storage.pool_53); active(h.scalar_storage.pool_54); active(h.scalar_storage.pool_55);
        active(h.scalar_storage.pool_56); active(h.scalar_storage.pool_57); active(h.scalar_storage.pool_58); active(h.scalar_storage.pool_59);
        active(h.scalar_storage.pool_60); active(h.scalar_storage.pool_61); active(h.scalar_storage.pool_62); active(h.scalar_storage.pool_63);
        active(h.scalar_storage.pool_64); active(h.scalar_storage.pool_65); active(h.scalar_storage.pool_66); active(h.scalar_storage.pool_67);
        active(h.scalar_storage.pool_68); active(h.scalar_storage.pool_69); active(h.scalar_storage.pool_70); active(h.scalar_storage.pool_71);
        active(h.scalar_storage.pool_72); active(h.scalar_storage.pool_73); active(h.scalar_storage.pool_74); active(h.scalar_storage.pool_75);
        active(h.scalar_storage.pool_76); active(h.scalar_storage.pool_77); active(h.scalar_storage.pool_78); active(h.scalar_storage.pool_79);
        active(h.scalar_storage.pool_80); active(h.scalar_storage.pool_81); active(h.scalar_storage.pool_82); active(h.scalar_storage.pool_83);
        active(h.scalar_storage.pool_84); active(h.scalar_storage.pool_85); active(h.scalar_storage.pool_86); active(h.scalar_storage.pool_87);
        active(h.scalar_storage.pool_88); active(h.scalar_storage.pool_89); active(h.scalar_storage.pool_90); active(h.scalar_storage.pool_91);
        active(h.scalar_storage.pool_92); active(h.scalar_storage.pool_93); active(h.scalar_storage.pool_94); active(h.scalar_storage.pool_95);
        active(h.scalar_storage.pool_96); active(h.scalar_storage.pool_97); active(h.scalar_storage.pool_98); active(h.scalar_storage.pool_99);
        active(h.scalar_storage.pool_100); active(h.scalar_storage.pool_101); active(h.scalar_storage.pool_102); active(h.scalar_storage.pool_103);
        active(h.scalar_storage.pool_104); active(h.scalar_storage.pool_105); active(h.scalar_storage.pool_106); active(h.scalar_storage.pool_107);
        active(h.scalar_storage.pool_108); active(h.scalar_storage.pool_109); active(h.scalar_storage.pool_110); active(h.scalar_storage.pool_111);
        active(h.scalar_storage.pool_112); active(h.scalar_storage.pool_113); active(h.scalar_storage.pool_114); active(h.scalar_storage.pool_115);
        active(h.scalar_storage.pool_116); active(h.scalar_storage.pool_117); active(h.scalar_storage.pool_118); active(h.scalar_storage.pool_119);
        active(h.scalar_storage.pool_120); active(h.scalar_storage.pool_121); active(h.scalar_storage.pool_122); active(h.scalar_storage.pool_123);
        active(h.scalar_storage.pool_124); active(h.scalar_storage.pool_125); active(h.scalar_storage.pool_126); active(h.scalar_storage.pool_127);
        active(h.scalar_storage.pool_128); active(h.scalar_storage.pool_129); active(h.scalar_storage.pool_130); active(h.scalar_storage.pool_131);
        active(h.scalar_storage.pool_132); active(h.scalar_storage.pool_133); active(h.scalar_storage.pool_134); active(h.scalar_storage.pool_135);
        active(h.scalar_storage.pool_136); active(h.scalar_storage.pool_137); active(h.scalar_storage.pool_138); active(h.scalar_storage.pool_139);
        active(h.scalar_storage.pool_140); active(h.scalar_storage.pool_141); active(h.scalar_storage.pool_142); active(h.scalar_storage.pool_143);
        active(h.scalar_storage.pool_144); active(h.scalar_storage.pool_145); active(h.scalar_storage.pool_146); active(h.scalar_storage.pool_147);
        active(h.scalar_storage.pool_148); active(h.scalar_storage.pool_149); active(h.scalar_storage.pool_150); active(h.scalar_storage.pool_151);
        active(h.scalar_storage.pool_152); active(h.scalar_storage.pool_153); active(h.scalar_storage.pool_154); active(h.scalar_storage.pool_155);
        active(h.scalar_storage.pool_156); active(h.scalar_storage.pool_157); active(h.scalar_storage.pool_158); active(h.scalar_storage.pool_159);
        active(h.scalar_storage.pool_160); active(h.scalar_storage.pool_161); active(h.scalar_storage.pool_162); active(h.scalar_storage.pool_163);
        active(h.scalar_storage.pool_164); active(h.scalar_storage.pool_165); active(h.scalar_storage.pool_166); active(h.scalar_storage.pool_167);
        active(h.scalar_storage.pool_168); active(h.scalar_storage.pool_169); active(h.scalar_storage.pool_170); active(h.scalar_storage.pool_171);
        active(h.scalar_storage.pool_172); active(h.scalar_storage.pool_173); active(h.scalar_storage.pool_174); active(h.scalar_storage.pool_175);
        active(h.scalar_storage.pool_176); active(h.scalar_storage.pool_177); active(h.scalar_storage.pool_178); active(h.scalar_storage.pool_179);
        active(h.scalar_storage.pool_180); active(h.scalar_storage.pool_181); active(h.scalar_storage.pool_182); active(h.scalar_storage.pool_183);
        active(h.scalar_storage.pool_184); active(h.scalar_storage.pool_185); active(h.scalar_storage.pool_186); active(h.scalar_storage.pool_187);
        active(h.scalar_storage.pool_188); active(h.scalar_storage.pool_189); active(h.scalar_storage.pool_190); active(h.scalar_storage.pool_191);
        active(h.scalar_storage.pool_192); active(h.scalar_storage.pool_193); active(h.scalar_storage.pool_194); active(h.scalar_storage.pool_195);
        active(h.scalar_storage.pool_196); active(h.scalar_storage.pool_197); active(h.scalar_storage.pool_198); active(h.scalar_storage.pool_199);
        active(h.scalar_storage.pool_200); active(h.scalar_storage.pool_201); active(h.scalar_storage.pool_202); active(h.scalar_storage.pool_203);
        active(h.scalar_storage.pool_204); active(h.scalar_storage.pool_205); active(h.scalar_storage.pool_206); active(h.scalar_storage.pool_207);
        active(h.scalar_storage.pool_208); active(h.scalar_storage.pool_209); active(h.scalar_storage.pool_210); active(h.scalar_storage.pool_211);
        active(h.scalar_storage.pool_212); active(h.scalar_storage.pool_213); active(h.scalar_storage.pool_214); active(h.scalar_storage.pool_215);
        active(h.scalar_storage.pool_216); active(h.scalar_storage.pool_217); active(h.scalar_storage.pool_218); active(h.scalar_storage.pool_219);
        active(h.scalar_storage.pool_220); active(h.scalar_storage.pool_221); active(h.scalar_storage.pool_222); active(h.scalar_storage.pool_223);
        active(h.scalar_storage.pool_224); active(h.scalar_storage.pool_225); active(h.scalar_storage.pool_226); active(h.scalar_storage.pool_227);
        active(h.scalar_storage.pool_228); active(h.scalar_storage.pool_229); active(h.scalar_storage.pool_230); active(h.scalar_storage.pool_231);
        active(h.scalar_storage.pool_232); active(h.scalar_storage.pool_233); active(h.scalar_storage.pool_234); active(h.scalar_storage.pool_235);
        active(h.scalar_storage.pool_236); active(h.scalar_storage.pool_237); active(h.scalar_storage.pool_238); active(h.scalar_storage.pool_239);
        active(h.scalar_storage.pool_240); active(h.scalar_storage.pool_241); active(h.scalar_storage.pool_242); active(h.scalar_storage.pool_243);
        active(h.scalar_storage.pool_244); active(h.scalar_storage.pool_245); active(h.scalar_storage.pool_246); active(h.scalar_storage.pool_247);
        active(h.scalar_storage.pool_248); active(h.scalar_storage.pool_249); active(h.scalar_storage.pool_250); active(h.scalar_storage.pool_251);
        active(h.scalar_storage.pool_252); active(h.scalar_storage.pool_253); active(h.scalar_storage.pool_254); active(h.scalar_storage.pool_255);
        active(h.scalar_storage.pool_256); active(h.scalar_storage.pool_257); active(h.scalar_storage.pool_258); active(h.scalar_storage.pool_259);
        active(h.scalar_storage.pool_260); active(h.scalar_storage.pool_261); active(h.scalar_storage.pool_262); active(h.scalar_storage.pool_263);
        active(h.scalar_storage.pool_264); active(h.scalar_storage.pool_265); active(h.scalar_storage.pool_266); active(h.scalar_storage.pool_267);
        active(h.scalar_storage.pool_268); active(h.scalar_storage.pool_269); active(h.scalar_storage.pool_270); active(h.scalar_storage.pool_271);
        active(h.scalar_storage.pool_272); active(h.scalar_storage.pool_273); active(h.scalar_storage.pool_274); active(h.scalar_storage.pool_275);
        active(h.scalar_storage.pool_276); active(h.scalar_storage.pool_277); active(h.scalar_storage.pool_278); active(h.scalar_storage.pool_279);
        active(h.scalar_storage.pool_280); active(h.scalar_storage.pool_281); active(h.scalar_storage.pool_282); active(h.scalar_storage.pool_283);
        active(h.scalar_storage.pool_284); active(h.scalar_storage.pool_285); active(h.scalar_storage.pool_286); active(h.scalar_storage.pool_287);
        active(h.scalar_storage.pool_288); active(h.scalar_storage.pool_289); active(h.scalar_storage.pool_290); active(h.scalar_storage.pool_291);
        active(h.scalar_storage.pool_292); active(h.scalar_storage.pool_293); active(h.scalar_storage.pool_294); active(h.scalar_storage.pool_295);
        active(h.scalar_storage.pool_296); active(h.scalar_storage.pool_297); active(h.scalar_storage.pool_298); active(h.scalar_storage.pool_299);
        active(h.scalar_storage.pool_300); active(h.scalar_storage.pool_301); active(h.scalar_storage.pool_302); active(h.scalar_storage.pool_303);
        active(h.scalar_storage.pool_304); active(h.scalar_storage.pool_305); active(h.scalar_storage.pool_306); active(h.scalar_storage.pool_307);
        active(h.scalar_storage.pool_308); active(h.scalar_storage.pool_309); active(h.scalar_storage.pool_310); active(h.scalar_storage.pool_311);
        active(h.scalar_storage.pool_312); active(h.scalar_storage.pool_313); active(h.scalar_storage.pool_314); active(h.scalar_storage.pool_315);
        active(h.scalar_storage.pool_316); active(h.scalar_storage.pool_317); active(h.scalar_storage.pool_318); active(h.scalar_storage.pool_319);
        active(h.scalar_storage.pool_320); active(h.scalar_storage.pool_321); active(h.scalar_storage.pool_322); active(h.scalar_storage.pool_323);
        active(h.scalar_storage.pool_324); active(h.scalar_storage.pool_325); active(h.scalar_storage.pool_326); active(h.scalar_storage.pool_327);
        active(h.scalar_storage.pool_328); active(h.scalar_storage.pool_329); active(h.scalar_storage.pool_330); active(h.scalar_storage.pool_331);
        active(h.scalar_storage.pool_332); active(h.scalar_storage.pool_333); active(h.scalar_storage.pool_334); active(h.scalar_storage.pool_335);
        active(h.scalar_storage.pool_336); active(h.scalar_storage.pool_337); active(h.scalar_storage.pool_338); active(h.scalar_storage.pool_339);
        active(h.scalar_storage.pool_340); active(h.scalar_storage.pool_341); active(h.scalar_storage.pool_342); active(h.scalar_storage.pool_343);
        active(h.scalar_storage.pool_344); active(h.scalar_storage.pool_345); active(h.scalar_storage.pool_346); active(h.scalar_storage.pool_347);
        active(h.scalar_storage.pool_348); active(h.scalar_storage.pool_349); active(h.scalar_storage.pool_350); active(h.scalar_storage.pool_351);
        active(h.scalar_storage.pool_352); active(h.scalar_storage.pool_353); active(h.scalar_storage.pool_354); active(h.scalar_storage.pool_355);
        active(h.scalar_storage.pool_356); active(h.scalar_storage.pool_357); active(h.scalar_storage.pool_358); active(h.scalar_storage.pool_359);
        active(h.scalar_storage.pool_360); active(h.scalar_storage.pool_361); active(h.scalar_storage.pool_362); active(h.scalar_storage.pool_363);
        active(h.scalar_storage.pool_364); active(h.scalar_storage.pool_365); active(h.scalar_storage.pool_366); active(h.scalar_storage.pool_367);
        active(h.scalar_storage.pool_368); active(h.scalar_storage.pool_369); active(h.scalar_storage.pool_370); active(h.scalar_storage.pool_371);
        active(h.scalar_storage.pool_372); active(h.scalar_storage.pool_373); active(h.scalar_storage.pool_374); active(h.scalar_storage.pool_375);
        active(h.scalar_storage.pool_376); active(h.scalar_storage.pool_377); active(h.scalar_storage.pool_378); active(h.scalar_storage.pool_379);
        active(h.scalar_storage.pool_380); active(h.scalar_storage.pool_381); active(h.scalar_storage.pool_382); active(h.scalar_storage.pool_383);
        active(h.scalar_storage.pool_384); active(h.scalar_storage.pool_385); active(h.scalar_storage.pool_386); active(h.scalar_storage.pool_387);
        active(h.scalar_storage.pool_388); active(h.scalar_storage.pool_389); active(h.scalar_storage.pool_390); active(h.scalar_storage.pool_391);
        active(h.scalar_storage.pool_392); active(h.scalar_storage.pool_393); active(h.scalar_storage.pool_394); active(h.scalar_storage.pool_395);
        active(h.scalar_storage.pool_396); active(h.scalar_storage.pool_397); active(h.scalar_storage.pool_398); active(h.scalar_storage.pool_399);
        active(h.scalar_storage.pool_400); active(h.scalar_storage.pool_401); active(h.scalar_storage.pool_402); active(h.scalar_storage.pool_403);
        active(h.scalar_storage.pool_404); active(h.scalar_storage.pool_405); active(h.scalar_storage.pool_406); active(h.scalar_storage.pool_407);
        active(h.scalar_storage.pool_408); active(h.scalar_storage.pool_409); active(h.scalar_storage.pool_410); active(h.scalar_storage.pool_411);
        active(h.scalar_storage.pool_412); active(h.scalar_storage.pool_413); active(h.scalar_storage.pool_414); active(h.scalar_storage.pool_415);
        active(h.scalar_storage.pool_416); active(h.scalar_storage.pool_417); active(h.scalar_storage.pool_418); active(h.scalar_storage.pool_419);
        active(h.scalar_storage.pool_420); active(h.scalar_storage.pool_421); active(h.scalar_storage.pool_422); active(h.scalar_storage.pool_423);
        active(h.scalar_storage.pool_424); active(h.scalar_storage.pool_425); active(h.scalar_storage.pool_426); active(h.scalar_storage.pool_427);
        active(h.scalar_storage.pool_428); active(h.scalar_storage.pool_429); active(h.scalar_storage.pool_430); active(h.scalar_storage.pool_431);
        active(h.scalar_storage.pool_432); active(h.scalar_storage.pool_433); active(h.scalar_storage.pool_434); active(h.scalar_storage.pool_435);
        active(h.scalar_storage.pool_436); active(h.scalar_storage.pool_437); active(h.scalar_storage.pool_438); active(h.scalar_storage.pool_439);
        active(h.scalar_storage.pool_440); active(h.scalar_storage.pool_441); active(h.scalar_storage.pool_442); active(h.scalar_storage.pool_443);
        active(h.scalar_storage.pool_444); active(h.scalar_storage.pool_445); active(h.scalar_storage.pool_446); active(h.scalar_storage.pool_447);
        active(h.scalar_storage.pool_448); active(h.scalar_storage.pool_449); active(h.scalar_storage.pool_450); active(h.scalar_storage.pool_451);
        active(h.scalar_storage.pool_452); active(h.scalar_storage.pool_453); active(h.scalar_storage.pool_454); active(h.scalar_storage.pool_455);
        active(h.scalar_storage.pool_456); active(h.scalar_storage.pool_457); active(h.scalar_storage.pool_458); active(h.scalar_storage.pool_459);
        active(h.scalar_storage.pool_460); active(h.scalar_storage.pool_461); active(h.scalar_storage.pool_462); active(h.scalar_storage.pool_463);
        active(h.scalar_storage.pool_464); active(h.scalar_storage.pool_465); active(h.scalar_storage.pool_466); active(h.scalar_storage.pool_467);
        active(h.scalar_storage.pool_468); active(h.scalar_storage.pool_469); active(h.scalar_storage.pool_470); active(h.scalar_storage.pool_471);
        active(h.scalar_storage.pool_472); active(h.scalar_storage.pool_473); active(h.scalar_storage.pool_474); active(h.scalar_storage.pool_475);
        active(h.scalar_storage.pool_476); active(h.scalar_storage.pool_477); active(h.scalar_storage.pool_478); active(h.scalar_storage.pool_479);
        active(h.scalar_storage.pool_480); active(h.scalar_storage.pool_481); active(h.scalar_storage.pool_482); active(h.scalar_storage.pool_483);
        active(h.scalar_storage.pool_484); active(h.scalar_storage.pool_485); active(h.scalar_storage.pool_486); active(h.scalar_storage.pool_487);
        active(h.scalar_storage.pool_488); active(h.scalar_storage.pool_489); active(h.scalar_storage.pool_490); active(h.scalar_storage.pool_491);
        list(h.thor_effect_sources.rows); save(h.thor_effect_sources.ready_limit);
        pool(field<timer_nodes>(h.generated_timers), field<timer_active>(h.generated_timers));
        pool(field<timer_owners>(h.generated_timers), field<timer_owner_active>(h.generated_timers));
        save(field<timer_status>(h.generated_timers));
        pool(field<items_nodes>(h.generated_item_arrays), field<items_active>(h.generated_item_arrays));
pool(field<ints_nodes>(h.generated_int_arrays), field<ints_active>(h.generated_int_arrays));
pool(field<chess_nodes>(h.generated_chess_cells), field<chess_active>(h.generated_chess_cells));
pool(field<item_dict_nodes>(h.generated_item_dicts), field<item_dict_active>(h.generated_item_dicts));
pool(field<float_dict_nodes>(h.generated_float_dicts), field<float_dict_active>(h.generated_float_dicts));
pool(field<index_dict_nodes>(h.generated_item_index_dicts), field<index_dict_active>(h.generated_item_index_dicts));
pool(field<bool_dict_nodes>(h.generated_item_bool_dicts), field<bool_dict_active>(h.generated_item_bool_dicts));
pool(field<rope_dict_nodes>(h.generated_rope_float_dicts), field<rope_dict_active>(h.generated_rope_float_dicts));
pool(field<charge_nodes>(h.generated_charge_storage), field<charge_active>(h.generated_charge_storage));
pool(field<dynamic_nodes>(h.generated_dynamic_types), field<dynamic_active>(h.generated_dynamic_types));
pool(field<ring_array_nodes>(h.generated_ring_effect_arrays), field<ring_array_active>(h.generated_ring_effect_arrays));
pool(field<ring_map_nodes>(h.generated_ring_effect_maps), field<ring_map_active>(h.generated_ring_effect_maps));
        auto& descriptors = field<descriptor_store>(h.generated_descriptor_collections);
        pool(field<ints_nodes>(descriptors), field<ints_active>(descriptors));
        save(field<dynamic_slots>(h.generated_dynamic_types));
        // Ring records have index handles; record addresses never escape.
        auto& records = field<ring_records>(h.generated_ring_effect_records);
        auto& count = field<ring_record_active>(h.generated_ring_effect_records);
        std::vector<ring_effects::Record> saved(records.begin(), records.begin() + count);
        writes.emplace_back([&records, &count, saved = std::move(saved)] {
            if (records.size() < saved.size()) records.resize(saved.size());
            std::copy(saved.begin(), saved.end(), records.begin());
            for (auto i = saved.size(); i < count; ++i) records[i] = {};
            count = saved.size();
        });
        active(field<bag_slots>(h.generated_bag_arrays)); active(field<affected_slots>(h.generated_affected_arrays));
        save(h.context_cube_advanced); save(h.context_rope_speedups); save(h.generated_dict_status);
        save(h.generated_sandbag_active); save(h.particle_draw_state); save(h.particle_mega_literal);
        save(h.fatigue_source); save(h.published_fatigue_min_damage); save(h.event.bus);
        save(h.event_limit);
    }
};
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
            for (const auto& write : image_->writes) write();
            s.sides[0].input.source = player;
            s.sides[1].input.source = opponent;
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
};
} // namespace static_v1::kernel_runner
