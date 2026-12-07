// Standalone Phase 0 input tests; never links or loads the dynamic simulator.
// The primary driver compiles/runs this through the existing managed launcher.
// Optional fixture wire format (all native blocks are frozen Win64 little-endian):
//   "S0PACK01"[8], u32 version=1, u32 sides=2, BattleOptions[80];
//   twice: PackedSide[96] with four null pointer fields, four u32 backing lengths
//   (items, cell_pairs, affected_groups, activation_order), then those backing
//   arrays in that order. Geometry has 2*cell_pairs int16 values. No trailing data.
#include "packed_input.hpp"
#include <array>
#include <bit>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>

namespace input = stage0::packed_input;
static_assert(std::endian::native == std::endian::little, "Fixture wire format is little-endian");

static unsigned checks = 0;
static void check(bool condition, const char* message) {
    ++checks;
    if (!condition) throw std::runtime_error(message);
}
static bool equal_bytes(const void* a, const void* b, std::size_t count) {
    return count == 0 || std::memcmp(a, b, count) == 0;
}
static bool cleared(const input::Scene& scene) {
    const auto* bytes = reinterpret_cast<const unsigned char*>(&scene);
    for (std::size_t i = 0; i < sizeof(scene); ++i) if (bytes[i]) return false;
    return true;
}
static void set_bits(double& value, std::uint64_t bits) { std::memcpy(&value, &bits, sizeof(value)); }

struct OwnedSide {
    input::PackedSide side{};
    input::BackingSizes backing{};
    input::PackedItem items[input::kMaxItems]{};
    std::int16_t cells[2 * input::kMaxCellPairs]{};
    input::PackedAffectedGroup groups[input::kMaxAffectedGroups]{};
    std::int32_t order[input::kMaxActivationOrder]{};

    void attach() {
        side.items = items;
        side.cells_xy = cells;
        side.affected_groups = groups;
        side.activation_order = order;
    }
    input::InputView view() const { return {&side, backing}; }
    OwnedSide() {
        attach();
        side.char_class = input::kReaperClass;
        side.health = 170.; side.stamina = 6.; side.base_max_stamina = 5.;
        side.regen = 1.; side.snapshot_stamina = -1.;
        side.n_items = 2; side.n_activation_order = 2;
        backing = {2, 8, 3, 2};
        for (auto& item : items) {
            item.item_id = 251; item.n_sockets = 0;
            item.charge_frame_x = item.charge_frame_y = -1;
            for (auto& gem : item.gems) gem = input::kEmptyGem;
        }
        items[0].n_occupied = 2; items[0].n_collision = 2; items[0].collision_off = 2;
        items[0].n_affected_groups = 2;
        items[1].item_id = 128; items[1].rotation = 270; items[1].crafted = 1;
        items[1].n_occupied = 2; items[1].occupied_off = 4;
        items[1].n_collision = 2; items[1].collision_off = 6;
        items[1].n_affected_groups = 1; items[1].affected_group_off = 2;
        items[1].charge_frame_x = 0; items[1].charge_frame_y = -2;
        items[1].n_sockets = 3; items[1].n_gems = 3; items[1].gems[1] = input::kChippedSapphire;
        for (std::size_t i = 0; i < 16; ++i) cells[i] = static_cast<std::int16_t>(static_cast<int>(i) - 8);
        cells[0] = std::numeric_limits<std::int16_t>::min();
        cells[1] = std::numeric_limits<std::int16_t>::max();
        // Deliberately not sorted by color; coordinates can be shared/overlap.
        groups[0] = {2, 1, 0}; groups[1] = {0, 1, 4}; groups[2] = {2, 2, 6};
        order[0] = 1; order[1] = 0;
    }
};

static input::BattleOptions options() {
    input::BattleOptions result{};
    result.seed = 12028974; result.round_id = 11;
    result.custom_health_multiplier = 100.; result.label_rng_enabled = 1;
    result.reseed_after_player_character = 1; result.formal_ev_gate = 500000;
    result.max_ticks = 20000; result.max_time = 90.;
    result.rng_state = 14818986684720253967ULL; result.has_rng_state = 1;
    return result;
}

static void check_side_copy(const OwnedSide& source, const input::SideInput& copied) {
    check(copied.char_class == source.side.char_class, "character was changed");
    check(equal_bytes(&copied.health, &source.side.health, 5 * sizeof(double)), "scalar FP bits were changed");
    check(copied.n_items == source.side.n_items, "logical item count changed");
    check(copied.n_activation_order == source.side.n_activation_order, "logical activation count changed");
    check(equal_bytes(&copied.backing, &source.backing, sizeof(source.backing)), "backing sizes changed");
    check(equal_bytes(copied.items, source.items, source.backing.items * sizeof(input::PackedItem)), "item bytes/order changed");
    check(equal_bytes(copied.cells_xy, source.cells, 2 * source.backing.cell_pairs * sizeof(std::int16_t)), "geometry bytes/order changed");
    check(equal_bytes(copied.affected_groups, source.groups, source.backing.affected_groups * sizeof(input::PackedAffectedGroup)), "affected rows/order changed");
    check(equal_bytes(copied.activation_order, source.order, source.backing.activation_order * sizeof(std::int32_t)), "activation order changed");
}

static void synthetic_tests() {
    OwnedSide player, opponent;
    auto opts = options();
    input::Scene scene{};
    check(static_cast<bool>(input::copy_scene(player.view(), opponent.view(), &opts, scene)), "valid input rejected");
    check(scene.schema_version == 1, "success not committed");
    check_side_copy(player, scene.sides[0]); check_side_copy(opponent, scene.sides[1]);
    check(equal_bytes(&scene.options, &opts, sizeof(opts)), "options bytes changed");
    check(scene.sides[0].items[1].gems[0] == -1 && scene.sides[0].items[1].gems[1] == 94 &&
          scene.sides[0].items[1].gems[2] == -1, "empty socket slots were compacted");

    // These are bit transport checks, not permission to change FP battle rules.
    set_bits(player.side.health, 0x7ff0000000001234ULL);
    set_bits(player.side.stamina, 0xfff8000000004321ULL);
    set_bits(player.side.base_max_stamina, 0x8000000000000000ULL);
    set_bits(opts.max_time, 0x7ff8000000001234ULL);
    check(static_cast<bool>(input::copy_scene(player.view(), opponent.view(), &opts, scene)), "FP input transport rejected");
    check_side_copy(player, scene.sides[0]);
    check(equal_bytes(&scene.options, &opts, sizeof(opts)), "options NaN payload changed");

    input::Scene snapshot{}; std::memcpy(&snapshot, &scene, sizeof(scene));
    player.items[0].rotation = 90; player.cells[0] = 9; player.groups[0].offset = 2;
    player.order[0] = 0; player.side.health = 1.; opts.seed = 7;
    check(equal_bytes(&scene, &snapshot, sizeof(scene)), "scene aliases its input storage");

    const auto expect_bad = [&](input::Error expected, auto mutate) {
        OwnedSide bad;
        mutate(bad);
        input::Scene destination{};
        std::memset(&destination, 0xa5, sizeof(destination));
        const auto status = input::copy_scene(opponent.view(), bad.view(), &opts, destination);
        check(status.error == expected && status.side == 1, input::error_name(expected));
        check(cleared(destination), "failure published a partial scene");
    };
    expect_bad(input::Error::UnsupportedCharacter, [](auto& s){ s.side.char_class = 2; });
    expect_bad(input::Error::NegativeItemCount, [](auto& s){ s.side.n_items = -1; });
    expect_bad(input::Error::ItemsCapacity, [](auto& s){ s.side.n_items = 65; });
    expect_bad(input::Error::ItemsCapacity, [](auto& s){ s.backing.items = 0xffffffffu; });
    expect_bad(input::Error::ItemBackingTooSmall, [](auto& s){ s.backing.items = 1; });
    expect_bad(input::Error::NullItems, [](auto& s){ s.side.items = nullptr; });
    expect_bad(input::Error::GeometryCapacity, [](auto& s){ s.backing.cell_pairs = input::kMaxCellPairs + 1; });
    expect_bad(input::Error::NullCells, [](auto& s){ s.side.cells_xy = nullptr; });
    expect_bad(input::Error::GroupsCapacity, [](auto& s){ s.backing.affected_groups = input::kMaxAffectedGroups + 1; });
    expect_bad(input::Error::NullGroups, [](auto& s){ s.side.affected_groups = nullptr; });
    expect_bad(input::Error::NegativeActivationCount, [](auto& s){ s.side.n_activation_order = -1; });
    expect_bad(input::Error::ActivationCapacity, [](auto& s){ s.side.n_activation_order = 65; });
    expect_bad(input::Error::ActivationCapacity, [](auto& s){ s.backing.activation_order = 65; });
    expect_bad(input::Error::ActivationBackingTooSmall, [](auto& s){ s.backing.activation_order = 1; });
    expect_bad(input::Error::NullActivation, [](auto& s){ s.side.activation_order = nullptr; });
    expect_bad(input::Error::InvalidActivationCount, [](auto& s){ s.side.n_activation_order = 1; });
    expect_bad(input::Error::ActivationIndexOutOfRange, [](auto& s){ s.order[0] = -1; });
    expect_bad(input::Error::ActivationIndexOutOfRange, [](auto& s){ s.order[0] = 2; });
    expect_bad(input::Error::ActivationDuplicate, [](auto& s){ s.order[1] = 1; });
    expect_bad(input::Error::UnknownItem, [](auto& s){ s.items[0].item_id = -1; });
    expect_bad(input::Error::UnknownItem, [](auto& s){ s.items[0].item_id = 520; });
    expect_bad(input::Error::InvalidStorageFlag, [](auto& s){ s.items[0].storage = 2; });
    expect_bad(input::Error::UnsupportedStorage, [](auto& s){ s.items[0].storage = 1; });
    expect_bad(input::Error::InvalidRotation, [](auto& s){ s.items[0].rotation = 45; });
    expect_bad(input::Error::InvalidCrafted, [](auto& s){ s.items[0].crafted = 2; });
    expect_bad(input::Error::TooManyGems, [](auto& s){ s.items[1].n_gems = 9; });
    expect_bad(input::Error::InvalidSocketCount, [](auto& s){ s.items[1].n_sockets = -2; });
    expect_bad(input::Error::InvalidSocketCount, [](auto& s){ s.items[1].n_sockets = 9; });
    expect_bad(input::Error::GemSocketMismatch, [](auto& s){ s.items[1].n_sockets = 2; });
    expect_bad(input::Error::UnknownGem, [](auto& s){ s.items[1].gems[1] = -2; });
    expect_bad(input::Error::UnknownGem, [](auto& s){ s.items[1].gems[1] = 520; });
    expect_bad(input::Error::UnsupportedGemRole, [](auto& s){ s.items[1].gems[1] = 251; });
    expect_bad(input::Error::InactiveGemSlotNotEmpty, [](auto& s){ s.items[1].gems[7] = 94; });
    expect_bad(input::Error::TooManyEffects, [](auto& s){ s.items[1].n_effects = 9; });
    expect_bad(input::Error::TooManyEffects, [](auto& s){ s.items[1].n_effects = 5; s.items[1].n_placement_effects = 4; });
    expect_bad(input::Error::PlacementEffectMismatch, [](auto& s){ s.items[1].n_effects = 2; s.items[1].n_placement_effects = 1; });
    expect_bad(input::Error::OccupiedSpan, [](auto& s){ s.items[0].occupied_off = 65535; s.items[0].n_occupied = 65535; });
    expect_bad(input::Error::CollisionSpan, [](auto& s){ s.items[0].collision_off = 8; });
    expect_bad(input::Error::AffectedGroupSpan, [](auto& s){ s.items[0].affected_group_off = 65535; });
    expect_bad(input::Error::AffectedCellSpan, [](auto& s){ s.groups[0].offset = 8; });
    expect_bad(input::Error::InvalidAffectedColor, [](auto& s){ s.groups[0].color = 4; });

    auto status = input::copy_scene({nullptr, {}}, opponent.view(), &opts, scene);
    check(status.error == input::Error::NullSide && status.side == 0 && cleared(scene), "null player not rejected atomically");
    status = input::copy_scene(opponent.view(), opponent.view(), nullptr, scene);
    check(status.error == input::Error::NullOptions && cleared(scene), "null options not rejected atomically");

    OwnedSide boundary;
    boundary.side.n_items = static_cast<std::int32_t>(input::kMaxItems);
    boundary.side.n_activation_order = static_cast<std::int32_t>(input::kMaxActivationOrder);
    boundary.backing = {input::kMaxItems, input::kMaxCellPairs, input::kMaxAffectedGroups, input::kMaxActivationOrder};
    for (std::uint32_t i = 0; i < input::kMaxItems; ++i) boundary.order[i] = input::kMaxItems - i - 1;
    check(static_cast<bool>(input::copy_scene(boundary.view(), opponent.view(), &opts, scene)), "exact capacity rejected");
    check_side_copy(boundary, scene.sides[0]);
    OwnedSide optional;
    optional.side.n_activation_order = 0; optional.backing.activation_order = 1; optional.order[0] = -9;
    optional.items[1].n_sockets = 8; // Three represented slots, eight declared sockets.
    optional.items[1].n_effects = 2; optional.items[1].n_placement_effects = 2;
    optional.items[1].effects[0] = {-32768, 32767}; optional.items[1].effects[2] = {7, -8};
    check(static_cast<bool>(input::copy_scene(optional.view(), opponent.view(), &opts, scene)), "optional counts were conflated");
    check_side_copy(optional, scene.sides[0]);
    optional.items[1].n_sockets = -1;
    check(static_cast<bool>(input::copy_scene(optional.view(), opponent.view(), &opts, scene)), "unspecified socket count was changed");
    check(scene.sides[0].items[1].n_sockets == -1, "socket sentinel lost");
    for (const auto id : input::kKnownItemIds) check(input::is_known_item(id), "frozen item mapping incomplete");
}

static void read_exact(std::istream& stream, void* destination, std::size_t size) {
    if (size == 0) return;
    if (!stream.read(static_cast<char*>(destination), static_cast<std::streamsize>(size)))
        throw std::runtime_error("truncated fixture envelope");
}
static std::uint32_t read_u32(std::istream& stream) {
    unsigned char bytes[4]; read_exact(stream, bytes, 4);
    return std::uint32_t(bytes[0]) | (std::uint32_t(bytes[1]) << 8) |
           (std::uint32_t(bytes[2]) << 16) | (std::uint32_t(bytes[3]) << 24);
}
static void read_side(std::istream& stream, OwnedSide& side) {
    std::array<unsigned char, sizeof(input::PackedSide)> header{};
    read_exact(stream, header.data(), header.size());
    for (const auto offset : {std::size_t{56}, std::size_t{64}, std::size_t{72}, std::size_t{88}})
        for (std::size_t i = 0; i < sizeof(void*); ++i)
            check(header[offset + i] == 0, "fixture contains a process pointer");
    std::memcpy(&side.side, header.data(), sizeof(side.side));
    side.backing = {read_u32(stream), read_u32(stream), read_u32(stream), read_u32(stream)};
    check(side.backing.items <= input::kMaxItems && side.backing.cell_pairs <= input::kMaxCellPairs &&
          side.backing.affected_groups <= input::kMaxAffectedGroups &&
          side.backing.activation_order <= input::kMaxActivationOrder, "fixture backing capacity exceeded");
    read_exact(stream, side.items, side.backing.items * sizeof(input::PackedItem));
    read_exact(stream, side.cells, 2 * side.backing.cell_pairs * sizeof(std::int16_t));
    read_exact(stream, side.groups, side.backing.affected_groups * sizeof(input::PackedAffectedGroup));
    read_exact(stream, side.order, side.backing.activation_order * sizeof(std::int32_t));
    side.attach();
}
static int fixture_test(const char* path) {
    std::ifstream stream(path, std::ios::binary);
    check(static_cast<bool>(stream), "cannot open fixture envelope");
    char magic[8]; read_exact(stream, magic, sizeof(magic));
    check(std::memcmp(magic, "S0PACK01", 8) == 0, "unknown fixture magic");
    check(read_u32(stream) == 1 && read_u32(stream) == 2, "unknown fixture version or side count");
    input::BattleOptions opts{}; read_exact(stream, &opts, sizeof(opts));
    OwnedSide player, opponent; read_side(stream, player); read_side(stream, opponent);
    check(stream.peek() == std::char_traits<char>::eof(), "trailing fixture data");
    input::Scene scene{};
    const auto status = input::copy_scene(player.view(), opponent.view(), &opts, scene);
    if (!status) {
        check(cleared(scene), "fixture error published a partial scene");
        std::cout << "{\"passed\":false,\"error\":\"" << input::error_name(status.error)
                  << "\",\"side\":" << status.side << ",\"item\":" << status.item << ",\"index\":" << status.index << "}\n";
        return 2;
    }
    check_side_copy(player, scene.sides[0]); check_side_copy(opponent, scene.sides[1]);
    check(equal_bytes(&scene.options, &opts, sizeof(opts)), "fixture options differ");
    input::Scene detached{}; std::memcpy(&detached, &scene, sizeof(scene));
    // Mutate every source buffer and its headers after copying: Scene owns them.
    std::memset(player.items, 0x5a, sizeof(player.items)); std::memset(opponent.items, 0xa5, sizeof(opponent.items));
    std::memset(player.cells, 0x5a, sizeof(player.cells)); std::memset(opponent.cells, 0xa5, sizeof(opponent.cells));
    std::memset(player.groups, 0x5a, sizeof(player.groups)); std::memset(opponent.groups, 0xa5, sizeof(opponent.groups));
    std::memset(player.order, 0x5a, sizeof(player.order)); std::memset(opponent.order, 0xa5, sizeof(opponent.order));
    std::memset(&player.side, 0, sizeof(player.side)); std::memset(&opponent.side, 0, sizeof(opponent.side));
    std::memset(&opts, 0, sizeof(opts));
    check(equal_bytes(&scene, &detached, sizeof(scene)), "fixture Scene retained input pointers");
    std::cout << "{\"passed\":true,\"fixture_copy_only\":true,\"checks\":" << checks
              << ",\"items\":[" << scene.sides[0].n_items << ',' << scene.sides[1].n_items
              << "],\"cell_pairs\":[" << scene.sides[0].backing.cell_pairs << ',' << scene.sides[1].backing.cell_pairs
              << "],\"scene_bytes\":" << sizeof(scene) << ",\"battle_state_implemented\":false}\n";
    return 0;
}

int main(int argc, char** argv) {
    try {
        if (argc == 3 && std::string(argv[1]) == "--fixture") return fixture_test(argv[2]);
        check(argc == 1, "usage: packed_input_tests [--fixture FILE]");
        synthetic_tests();
        std::cout << "{\"passed\":true,\"checks\":" << checks << ",\"scene_bytes\":" << sizeof(input::Scene)
                  << ",\"abi_sizes\":[" << sizeof(input::PackedSide) << ',' << sizeof(input::PackedItem) << ',' << sizeof(input::BattleOptions)
                  << "],\"battle_state_implemented\":false}\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "packed input test failed: " << error.what() << '\n';
        return 1;
    }
}
