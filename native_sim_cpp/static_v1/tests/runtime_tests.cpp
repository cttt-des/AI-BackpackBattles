#include "../runtime/numeric.hpp"
#include "../runtime/active_storage.hpp"
#include "../runtime/rng.hpp"
#include "../runtime/param_runtime.hpp"
#include "../runtime/item_rules.hpp"
#include "../runtime/battle_state.hpp"
#include <array>
#include <bit>
#include <cfenv>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <limits>
#include <type_traits>
#include <utility>

namespace {
using namespace static_v1;
namespace n = static_v1::numeric;
unsigned checks = 0;
struct Failure { const char* reason; };
void check(bool value, const char* reason) {
    ++checks;
    if (!value) throw Failure{reason};
}
std::uint64_t bits(F64 value) { return std::bit_cast<std::uint64_t>(value); }

// Tags disappear from the hot path, but these return TYPES are still semantic.
static_assert(std::is_same_v<decltype(n::add(I64{}, I64{})), I64>);
static_assert(std::is_same_v<decltype(n::sub(I64{}, I64{})), I64>);
static_assert(std::is_same_v<decltype(n::mul(I64{}, I64{})), I64>);
static_assert(std::is_same_v<decltype(n::div(I64{}, I64{})), I64>);
static_assert(std::is_same_v<decltype(n::mod(I64{}, I64{})), I64>);
static_assert(std::is_same_v<decltype(n::add(true, I64{})), F64>);
static_assert(std::is_same_v<decltype(n::add(true, false)), F64>);
static_assert(std::is_same_v<decltype(n::div(I64{}, F64{})), F64>);
static_assert(std::is_same_v<decltype(n::mod(F64{}, I64{})), F64>);
static_assert(std::is_same_v<decltype(n::neg(true)), I64>);
static_assert(std::is_same_v<decltype(n::pos(true)), bool>);
static_assert(std::is_same_v<decltype(n::abs(true)), F64>);
static_assert(std::is_same_v<decltype(n::sign(true)), F64>);
static_assert(std::is_same_v<decltype(n::sign(I64{})), I64>);
static_assert(std::is_same_v<decltype(n::min(I64{}, I64{})), I64>);
static_assert(std::is_same_v<decltype(n::max(true, I64{})), F64>);
static_assert(std::is_same_v<decltype(n::clamp(I64{}, F64{}, I64{})), F64>);
static_assert(std::is_same_v<decltype(n::floor(I64{})), F64>);
static_assert(std::is_same_v<decltype(n::eq(true, I64{})), bool>);
static_assert(std::is_same_v<decltype(n::truth(F64{})), bool>);
template<class T> concept HasLegacyParameters=requires(T& value) {value.param_mult[0];value.param_add[0];};
static_assert(!HasLegacyParameters<battle::ItemState> && HasLegacyParameters<item_rules::RuleState>);

void legacy_parameter_storage_cases() {
    using Legacy=item_rules::RuleState;
    ActiveStorage<Legacy> storage;
    check(storage.reserve(8)&&storage.reset(2),"legacy actual-prefix construction");
    for(std::size_t entity=0;entity<2;++entity)for(std::size_t slot=0;slot<12;++slot)
        check(bits(storage[entity].param_mult[slot])==bits(1.0)&&
              bits(storage[entity].param_add[slot])==bits(0.0),"only legacy states own default parameter groups");
    storage[0].param_mult[0]=-0.0;storage[0].param_add[0]=3.25;
    storage[0].cached[0]=7.0;storage[0].gem_power=9.0;storage[0].affected_weapon=2;
    item_rules::reset_ready_state(storage[0]);
    check(bits(storage[0].param_mult[0])==bits(-0.0)&&storage[0].param_add[0]==3.25,
          "ready resets subclass fields without resetting moved parameter bits");
    check(storage[0].cached[0]==0.0&&storage[0].gem_power==1.0&&storage[0].affected_weapon==no_entity,
          "ready keeps the original subclass defaults");
    storage[1].param_mult[0]=4.5;storage[1].param_add[11]=-0.0;
    std::array<std::byte,sizeof(Legacy)> tail{};std::memcpy(tail.data(),storage.data()+1,tail.size());
    check(storage.reset(1)&&bits(storage[0].param_mult[0])==bits(1.0)&&storage[0].param_add[0]==0.0,
          "next legacy battle resets its actual parameter prefix");
    check(std::memcmp(tail.data(),storage.data()+1,tail.size())==0,"shrinking does not clear old legacy tail");
    storage.clear();
    check(storage.size()==0&&storage.capacity()==8&&std::memcmp(tail.data(),storage.data()+1,tail.size())==0,
          "generated-mode clear creates no legacy objects or parameter stores");
    check(storage.reset(2)&&storage[1].param_mult[0]==1.0&&bits(storage[1].param_add[11])==bits(0.0),
          "legacy regrowth cannot revive prior parameter writes");
}

void numeric_cases() {
    check(n::div(I64{7}, I64{3}) == 2 && n::div(I64{-7}, I64{3}) == -2 &&
          n::div(I64{7}, I64{-3}) == -2, "integer division truncates toward zero");
    check(n::div(I64{-7}, I64{0}) == 0 && n::mod(I64{7}, I64{0}) == 0,
          "integer zero denominators return Int zero");
    check(n::mod(I64{-7}, I64{3}) == -1 && n::mod(I64{7}, I64{-3}) == 1,
          "integer remainder keeps numerator sign");
    check(n::add(I64{9}, F64{0.25}) == 9.25 && n::sub(true, I64{2}) == -1.0 &&
          n::mul(I64{3}, F64{0.5}) == 1.5 && n::div(I64{7}, F64{2}) == 3.5 &&
          n::mod(F64{-7.5}, I64{2}) == -1.5, "mixed numeric operations are f64");
    check(n::eq(true, I64{1}) && !n::eq(false, I64{1}) && n::eq(true, F64{1}) &&
          n::lt(false, true) && n::ge(I64{1}, true), "Bool and Int numeric comparisons");
    check(n::as_int(F64{-3.75}) == -3 && n::as_float(I64{3}) == 3.0 &&
          n::as_int(true) == 1 && n::neg(true) == -1 && n::pos(true), "coercions and unary result values");
    constexpr I64 exact = 9007199254740992LL;
    constexpr I64 next = exact + 1;
    check(!n::lt(exact, next) && !n::gt(next, exact) && n::le(next, exact) && n::ge(exact, next),
          "two-Int ordering converts through double");
    check(!n::eq(exact, next) && n::eq(next, F64{9007199254740992.0}) &&
          n::min(next, exact) == exact && n::max(next, exact) == next,
          "Int equality and Int min/max remain exact despite ordering conversion");
    const F64 positive = 0.0, negative = -0.0;
    check(bits(n::min(negative, positive)) == bits(positive) && bits(n::min(positive, negative)) == bits(negative) &&
          bits(n::max(negative, positive)) == bits(positive) && bits(n::max(positive, negative)) == bits(negative),
          "min/max equal-zero ties select the second operand");
    check(bits(n::clamp(negative, positive, F64{1})) == bits(negative) &&
          bits(n::clamp(positive, negative, positive)) == bits(positive), "clamp retains value signed zero on in-range ties");
    check(bits(n::neg(positive)) == bits(negative) && bits(n::abs(negative)) == bits(positive) &&
          !n::truth(negative) && n::eq(negative, positive), "signed-zero unary/truth/equality");
    check(n::round(F64{-2.5}) == -3.0 && n::round(F64{2.5}) == 3.0 &&
          n::floor(F64{-2.25}) == -3.0 && n::ceil(F64{-2.25}) == -2.0, "rounding operation definitions");
    check(std::fegetround() == FE_TONEAREST, "fixture requires default nearest FP rounding");
    volatile F64 source = 1.0 + 0x1p-25;
    check(n::as_float(F64(source)) == 1.0 + 0x1p-25 && n::f32_d(source) == 1.0,
          "float coercion retains f64 while explicit f32_d rounds");
    check(bits(n::f32_d(negative)) == bits(negative) && n::f32_d(0x1.234568p-4) == 0x1.234568p-4,
          "f32_d preserves negative zero and exactly representable float");
}

struct Entry { I64 integer; F64 real; };
static_assert(sizeof(Entry) == 16 && offsetof(Entry, real) == 8);
struct alignas(64) AlignedEntry { I64 integer; };
void storage_cases() {
    ActiveStorage<Entry> storage;
    check(storage.size() == 0 && storage.capacity() == 0 && storage.data() == nullptr, "empty storage");
    check(storage.reserve(16) && storage.size() == 0 && storage.capacity() == 16, "reserve does not create live prefix");
    std::size_t initialized = 0;
    check(storage.reset(6, [&](Entry& entry, std::size_t i) {
        check(entry.integer == 0 && bits(entry.real) == bits(0.0), "only new live object value initialization");
        check(i == initialized++, "initializer visits ordered live prefix");
        entry = {I64(100 + i), i == 0 ? -0.0 : F64(i) + 0.25};
    }) && initialized == 6 && storage.size() == 6, "exact live initializer count");
    std::array<Entry, 4> tail;
    std::memcpy(tail.data(), storage.data() + 2, sizeof(tail));
    auto* before = storage.data();
    initialized = 0;
    check(storage.reset(2, [&](Entry& entry, std::size_t i) {
        ++initialized; entry = {I64(900 + i), F64(i + 1)};
    }) && initialized == 2 && storage.data() == before && storage.capacity() == 16, "shrinking resets only actual prefix");
    check(std::memcmp(tail.data(), storage.data() + 2, sizeof(tail)) == 0, "shrink never writes formerly-live tail");
    const auto& constant = storage;
    check(storage.span().size() == 2 && constant.span().size() == 2 && constant.span().data() == storage.data(),
          "mutable and const views expose only live prefix");
    check(storage.reserve(64) && storage.capacity() == 64 && storage.size() == 2 &&
          storage[0].integer == 900 && storage[1].integer == 901 && storage[0].real == 1.0 && storage[1].real == 2.0,
          "growth copies active prefix before freeing old allocation");
    before = storage.data();
    check(!storage.reserve(std::numeric_limits<std::size_t>::max() / sizeof(Entry) + 1) &&
          storage.data() == before && storage.size() == 2 && storage[1].integer == 901,
          "size overflow rejects without changing storage");
    initialized = 0;
    check(storage.reset(0, [&](Entry&, std::size_t) { ++initialized; }) && initialized == 0 &&
          storage.size() == 0 && storage.data() == before && storage.capacity() == 64, "empty reset retains allocation without initializing tail");
    check(storage.reset(3, [](Entry& entry, std::size_t i) { entry = {I64(700 + i), F64(i)}; }), "move setup");
    ActiveStorage<Entry> moved(std::move(storage));
    check(moved.data() == before && moved.size() == 3 && moved[2].integer == 702 && storage.data() == nullptr &&
          storage.size() == 0 && storage.capacity() == 0, "move construction transfers allocation and live prefix");
    ActiveStorage<Entry> destination;
    check(destination.reset(1), "move assignment destination setup");
    destination = std::move(moved);
    check(destination.data() == before && destination.size() == 3 && destination[1].integer == 701 &&
          moved.data() == nullptr && moved.size() == 0 && moved.capacity() == 0, "move assignment releases old and transfers new ownership");
    auto& same = destination;
    destination = std::move(same);
    check(destination.data() == before && destination.size() == 3, "self move preserves ownership");
    destination.clear();
    check(destination.size() == 0 && destination.data() == before && destination.capacity() == 64, "clear retains spare capacity");
    check(storage.reset(1) && storage[0].integer == 0 && storage[0].real == 0.0, "moved-from storage is reusable");
    ActiveStorage<AlignedEntry> aligned;
    check(aligned.reset(2) && reinterpret_cast<std::uintptr_t>(aligned.data()) % alignof(AlignedEntry) == 0 &&
          aligned[0].integer == 0 && aligned[1].integer == 0, "overaligned live storage");
}
struct LargeVisual { std::array<std::uint64_t, 4096> values; };
template<class T> concept HasVisual = requires(T& storage) { storage.visual; };
static_assert(!HasVisual<ModeStorage<false, LargeVisual>>);
static_assert(HasVisual<ModeStorage<true, LargeVisual>>);
static_assert(std::is_empty_v<ModeStorage<false, LargeVisual>>);
static_assert(sizeof(ModeStorage<false, LargeVisual>) < sizeof(LargeVisual));
static_assert(sizeof(ModeStorage<true, LargeVisual>) >= sizeof(LargeVisual));
static_assert(std::is_same_v<Pcg32, stage0::Pcg32>);
static_assert(std::is_same_v<RngStream, stage0::RngStream>);
static_assert(std::is_same_v<RngStreams, stage0::RngStreams>);
static_assert(std::is_same_v<BalancedRng, stage0::BalancedRng>);
static_assert(std::is_same_v<rng_entry::Status, stage0::finite_rng::Status>);

void parameter_cases() {
    namespace c=static_v1::catalog;
    abi::PackedItem items[4]{};
    items[0].item_id=15; // Angel Crystal: regen and regen_holy share a base.
    items[1].item_id=213; // Healing Herbs has no named parameter group.
    items[2].item_id=439;
    items[3].item_id=15;items[3].storage=1;
    struct Side { input::SideView input; } sides[2]{};
    sides[0].input.items={items,4};
    parameters::Runtime params;
    params.reset(sides,3);
    check(params.entity_count()==3&&params.modifier_count()==4,
          "modifier allocation follows constructed items and actual group count;storage omitted");
    check(params.modified<c::ParamKey::regen>(2)==3.0&&params.modified<c::ParamKey::regen_holy>(2)==2.0,
          "two full parameter names keep separate raw values");
    params.change<c::ParamGroup::regen,true>(2,0.25);
    params.change<c::ParamGroup::regen,false>(2,0.5);
    check(params.modified<c::ParamKey::regen>(2)==4.875&&params.modified<c::ParamKey::regen_holy>(2)==3.375,
          "base-group aliases share mutable add/mult in source evaluation order");
    params.change<c::ParamGroup::regen,true>(3,100.0);
    check(bits(params.modified<c::ParamKey::regen>(3))==bits(0.0)&&
          params.modified<c::ParamKey::regen>(2)==4.875,
          "missing full-name null group keeps defaults and isolates entity state");
    check(params.extra_modifier_count()==1,"absent named group writes retain sparse rounded state");
    sides[0].input.items={items,1};params.reset(sides,1);
    check(params.entity_count()==1&&params.modifier_count()==3&&params.extra_modifier_count()==0&&
          params.modified<c::ParamKey::regen>(2)==3.0,
          "next battle shrinks active modifiers and resets previous changes");
    sides[0].input.items={items,4};params.reset(sides,3);
    check(params.entity_count()==3&&params.modifier_count()==4&&params.modified<c::ParamKey::regen_holy>(2)==2.0,
          "grow after shrink has no stale group state");
}
} // namespace

int main() {
    try {
        numeric_cases(); storage_cases();parameter_cases();legacy_parameter_storage_cases();
        std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"static_v1 numeric active-storage type aliases\","
                    "\"actual_dll_differential\":false,\"complete_battle\":false,\"wave_accepted\":false}\n", checks);
        return 0;
    } catch (const Failure& failure) {
        std::fprintf(stderr, "%s\n", failure.reason);
        std::printf("{\"passed\":false,\"checks\":%u,\"failure\":\"%s\"}\n", checks, failure.reason);
        return 1;
    } catch (...) {
        std::printf("{\"passed\":false,\"checks\":%u,\"failure\":\"unexpected exception\"}\n", checks);
        return 2;
    }
}
