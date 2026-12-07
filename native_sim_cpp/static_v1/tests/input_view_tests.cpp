#include "../runtime/input_view.hpp"
#include "../catalog/catalog.hpp"
#include <array>
#include <bit>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <type_traits>
#include <vector>

namespace {
using namespace static_v1;
using namespace static_v1::input;
unsigned checks = 0;
void check(bool value, const char* reason) {
    ++checks;
    if (!value) { std::fprintf(stderr, "input_view check %u failed: %s\n", checks, reason); std::abort(); }
}
struct Fixture {
    std::array<bool, registry_size> supported;
    std::array<abi::PackedItem, 3> items{};
    std::array<std::int16_t, 12> cells{-3,4, 5,-6, 7,8, 9,10, 11,12, 13,14};
    std::array<abi::PackedAffectedGroup, 2> groups{{{99,1,2}, {-7,1,4}}};
    std::array<std::int32_t, 3> order{1,0,1};
    abi::PackedSide side{};
    abi::PackedSide empty{};
    abi::BattleOptions options{};
    Fixture() {
        supported.fill(true);
        for (auto& i : items) { i.item_id = 0; i.crafted = -1; i.n_sockets = -1; for (auto& g : i.gems) g = -1; }
        side.char_class = 6; side.health = -1; side.stamina = -1;
        side.base_max_stamina = -4; side.regen = -3; side.snapshot_stamina = -2;
        side.n_items = 3; side.items = items.data(); side.cells_xy = cells.data(); side.affected_groups = groups.data();
        empty = side; empty.n_items = 0; empty.items = nullptr; empty.cells_xy = nullptr; empty.affected_groups = nullptr;
        items[0].rotation = -91; items[0].n_occupied = 2; items[0].collision_off = 2; items[0].n_collision = 1;
        items[0].n_affected_groups = 2; items[0].n_sockets = 1;
        items[0].n_gems = 3; items[0].gems[0] = 518; items[0].gems[1] = -2; items[0].gems[2] = 10;
        items[0].n_effects = 1; items[0].n_placement_effects = 2;
        items[0].effects[0] = {-1, -2}; items[0].effects[1] = {3,4}; items[0].effects[2] = {5,6};
        items[1].storage = 2; items[1].n_occupied = 65535; items[1].occupied_off = 65535;
        items[1].n_gems = 255; items[1].n_effects = 255; // Production never touches these dead fields.
        side.n_activation_order = 3; side.activation_order = order.data();
        options.seed = 0xffffffffffffffffULL; options.rng_state = 0xfedcba9876543210ULL;
        options.has_rng_state = -1; options.max_time = -9; options.max_ticks = -1;
        options.custom_health_multiplier = -2;
    }
    CatalogView catalog() const { return {supported, static_v1::catalog::kDefaultSockets}; }
    SourceSide source() const { return {&side, {items.size(), cells.size()/2, groups.size(), order.size()}}; }
    Result run(SceneView& out, const Limits& limits = {}) const {
        return validate_scene(source(), {&empty, {}}, &options, catalog(), limits, out);
    }
};
void borrowed_and_production_edges() {
    Fixture f; SceneView view;
    check(bool(f.run(view)), "complete borrowed input");
    f.items[1].item_id=-999;
    check(bool(f.run(view)), "storage ID and payload skipped before rule lookup as in build_side_items");
    check(view.validated && view.options == &f.options && view.sides[0].source == &f.side &&
          view.sides[0].items.data() == f.items.data() && view.sides[0].cells_xy == f.cells.data() &&
          view.sides[0].affected_groups == f.groups.data(), "no Scene/item/geometry copies");
    check(view.sides[0].placed_count == 2 && view.sides[0].created_gems == 2 &&
          view.sides[0].attached_gems == 1 && view.entity_count == 6, "unattached gem construction retained");
    check(view.sides[0].referenced.cell_pairs == 5 && view.sides[0].referenced.affected_groups == 2,
          "only actual referenced geometry prefixes");
    const auto cell = view.sides[0].occupied(f.items[0])[0];
    check(cell.x == -3 && cell.y == 4 && view.sides[0].affected(f.items[0])[0].color == 99,
          "geometry/extensions remain exact input data");
    check(view.sides[0].activation_order.size() == 3 && view.sides[0].activation_order[2] == 1,
          "duplicate/partial-compatible placed-array order");
    check(view.sides[0].items[0].n_effects == 1 && view.sides[0].items[0].n_placement_effects == 2,
          "saved and placement effects need not have equal counts");
    check(view.options->seed == ~std::uint64_t{0} && view.options->rng_state == 0xfedcba9876543210ULL &&
          view.options->max_time == -9 && view.sides[0].source->base_max_stamina == -4,
          "seed/state bits and negative sentinels unchanged");
    check(bool(validate_c_api(&f.side, &f.empty, &f.options, f.catalog(), Limits{}, view)), "public unsized ABI adapter");
    f.side.n_activation_order = 1;
    check(bool(f.run(view)), "partial activation order");
    f.items[0].n_sockets = -27;
    check(bool(f.run(view)) && effective_sockets(f.items[0], f.catalog()) == catalog::kDefaultSockets[0],
          "every negative socket override uses descriptor default");
    f.items[0].n_gems = 0;
    f.items[0].gems[7] = 9999;
    check(bool(f.run(view)), "unused inline gem bytes are not observed");
    f.side = f.empty;
    check(bool(f.run(view)) && view.entity_count == 2, "valid empty inventory");
}
void rejection_and_commit() {
    Fixture f; SceneView view;
    const auto reject = [&](Error error, const char* label) {
        check(f.run(view).error == error && !view.validated && view.options == nullptr &&
              view.sides[0].source == nullptr, label);
    };
    f.side.char_class = 7; reject(Error::character, "unknown character"); f.side.char_class = 0;
    f.items[0].item_id = 519; reject(Error::unknown_kind, "registry ID upper bound"); f.items[0].item_id = 0;
    f.supported[0] = false; reject(Error::unsupported_kind, "catalog existence is not Wave support"); f.supported[0] = true;
    f.items[0].gems[0] = 519; reject(Error::unknown_kind, "gem registry ID"); f.items[0].gems[0] = 518;
    f.supported[518] = false; reject(Error::unsupported_kind, "gem rule support"); f.supported[518] = true;
    f.items[0].n_gems = 9; reject(Error::gem_capacity, "inline gem bound"); f.items[0].n_gems = 3;
    f.items[0].n_placement_effects = 8; reject(Error::effect_capacity, "combined effect segments bound"); f.items[0].n_placement_effects = 2;
    f.items[0].n_occupied = 7; reject(Error::cell_backing, "occupied range length"); f.items[0].n_occupied = 2;
    f.side.cells_xy = nullptr; reject(Error::null_cells, "referenced null geometry"); f.side.cells_xy = f.cells.data();
    f.items[0].n_affected_groups = 3; reject(Error::group_backing, "affected group span"); f.items[0].n_affected_groups = 2;
    f.groups[0].offset = 6; reject(Error::cell_backing, "affected cells span"); f.groups[0].offset = 2;
    f.side.affected_groups = nullptr; reject(Error::null_groups, "referenced null groups"); f.side.affected_groups = f.groups.data();
    f.order[0] = 2; reject(Error::activation_index, "order indexes compact placed array"); f.order[0] = 1;
    f.side.activation_order = nullptr; reject(Error::null_activation, "referenced null order"); f.side.activation_order = f.order.data();
    f.side.n_items = -1; reject(Error::item_count, "negative item count"); f.side.n_items = 3;
    f.side.health = std::numeric_limits<double>::infinity(); reject(Error::non_finite, "infinite health"); f.side.health = -1;
    f.options.max_time = std::bit_cast<double>(std::uint64_t{0x7ff8000000001234});
    reject(Error::non_finite, "NaN options"); f.options.max_time = -9;
    Limits limits; limits.entities = 5;
    check(f.run(view, limits).error == Error::entity_capacity && !view.validated, "actual constructed entity budget");
    limits = {}; limits.items_per_side = 2;
    check(f.run(view, limits).error == Error::item_count, "explicit owner item capacity");
    limits = {}; limits.cell_pairs = 4;
    check(f.run(view, limits).error == Error::cell_capacity, "explicit owner geometry capacity");
    check(validate_scene({nullptr,{}}, {&f.empty,{}}, &f.options, f.catalog(), {}, view).error == Error::null_side,
          "null side");
    check(validate_scene(f.source(), {&f.empty,{}}, nullptr, f.catalog(), {}, view).error == Error::null_options,
          "null options");
}
void unused_backing_and_signed_zero() {
    Fixture f; SceneView view;
    f.side = f.empty;
    f.side.health = -0.0; f.side.base_max_stamina = -0.0; f.options.max_time = -0.0;
    check(bool(validate_scene({&f.side,{999999,999999,999999,999999}}, {&f.empty,{}},
                             &f.options, f.catalog(), {}, view)), "unused backing need not fit caps or be non-null");
    check(std::bit_cast<std::uint64_t>(view.sides[0].source->health) == 0x8000000000000000ULL &&
          std::bit_cast<std::uint64_t>(view.options->max_time) == 0x8000000000000000ULL, "signed zero is borrowed bit-exact");
    f.side.n_items = 1; f.side.items = f.items.data(); f.side.n_activation_order = 0;
    f.items[0] = {}; f.items[0].item_id = 518; f.items[0].n_sockets = -2;
    f.items[0].occupied_off = 65535; f.items[0].collision_off = 65535; f.items[0].affected_group_off = 65535;
    check(bool(validate_scene({&f.side,{1,0,0,0}}, {&f.empty,{}}, &f.options, f.catalog(), {}, view)),
          "empty spans do not dereference ignored offsets");
    for (std::int32_t character = 0; character < character_count; ++character) {
        f.side.char_class = character;
        check(bool(validate_scene({&f.side,{1,0,0,0}}, {&f.empty,{}}, &f.options, f.catalog(), {}, view)), "all real character IDs");
    }
}
void actual_quantity_capacity() {
    Fixture f;SceneView view;
    // Raw input includes storage;dead fields do not consume EntityIds or need
    // valid backing. A long duplicate order is not a permutation restriction.
    std::vector<abi::PackedItem> items(65534,f.items[1]);
    for(std::size_t n=0;n<69;++n) {
        items[n]={};items[n].item_id=0;items[n].n_sockets=0;
    }
    std::vector<std::int32_t> order(70001,68);
    f.side.n_items=std::int32_t(items.size());f.side.items=items.data();
    f.side.n_activation_order=std::int32_t(order.size());f.side.activation_order=order.data();
    check(bool(validate_scene({&f.side,{items.size(),0,0,order.size()}},{&f.empty,{}},
        &f.options,f.catalog(),{},view))&&view.entity_count==71&&
        view.sides[0].activation_order.size()==70001,"69 actual items,raw storage beyond entity range and long duplicate order");
    check(bool(validate_c_api(&f.side,&f.empty,&f.options,f.catalog(),{},view)),
        "unsized C ABI uses transport count range rather than prototype64");
    for(auto& item:items){item={};item.item_id=0;item.n_sockets=0;}
    check(validate_scene({&f.side,{items.size(),0,0,order.size()}},{&f.empty,{}},
        &f.options,f.catalog(),{},view).error==Error::entity_capacity&&!view.validated,
        "actual constructed objects still respect EntityId sentinel budget");
}
} // namespace
int main() {
    actual_quantity_capacity();
    static_assert(std::is_same_v<abi::PackedItem, stage0::packed_input::PackedItem>);
    static_assert(sizeof(abi::BattleResult) == 400 && sizeof(abi::PackedSide) == 96);
    borrowed_and_production_edges(); rejection_and_commit(); unused_backing_and_signed_zero();
    std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"borrowed ABI input certification\",\"actual_dll_differential\":false}\n", checks);
}
