#pragma once
#pragma STDC FP_CONTRACT OFF

// Stage 0 scalar RNG state. No runtime object/Variant dependencies.
// Sources: versions/1.1.10/gd_rt.hpp:543-641 and generated
// CoreRng/BalancedRng in shard_03.cpp and shard_04.cpp:373-583.
// Compile with the frozen FP contract (no fast math, no FMA contraction).
// These are typed state transitions, not replacements for public Variant setters,
// trace-enabled CoreRng wrappers, BalancedRange, or object initialization order.
#include <cmath>
#include <bit>
#include <cstdint>
#include <limits>
#include <type_traits>

namespace stage0 {

struct Pcg32 {
    static constexpr uint64_t multiplier = 6364136223846793005ULL;
    static constexpr uint64_t default_inc = 1442695040888963407ULL;
    uint64_t state;
    uint64_t inc;

    uint32_t next_u32() {
        const uint64_t old = state;
        state = old * multiplier + inc;
        const uint32_t shifted = static_cast<uint32_t>(((old >> 18u) ^ old) >> 27u);
        const uint32_t rotation = static_cast<uint32_t>(old >> 59u);
        return (shifted >> rotation) | (shifted << ((0u - rotation) & 31u));
    }
    void srandom(uint64_t initial_state, uint64_t initial_sequence) {
        state = 0;
        inc = (initial_sequence << 1ULL) | 1ULL;
        next_u32();
        state += initial_state;
        next_u32();
    }
};

struct RngStream {
    static constexpr uint64_t default_seed = 12047754176567800795ULL;
    Pcg32 pcg;
    uint64_t current_seed;
    uint64_t inc; // Seed sequence argument; distinct from pcg.inc.
    bool randomized_flag;

    // Aggregate zero-initialization alone is not a seeded RNG. Use seeded().
    static RngStream seeded(uint64_t seed = default_seed,
                            uint64_t sequence = Pcg32::default_inc) {
        RngStream result{};
        result.inc = sequence;
        result.set_seed(seed);
        return result;
    }
    void set_seed(uint64_t seed) {
        current_seed = seed;
        pcg.srandom(current_seed, inc);
        // Like GdRng, reseeding does not clear randomized_flag.
    }
    uint64_t get_seed() const { return current_seed; }
    void set_state(uint64_t value) { pcg.state = value; }
    uint64_t get_state() const { return pcg.state; }
    uint32_t randi() { return pcg.next_u32(); }

    // False means unsupported: the source's signed endpoint subtraction would
    // overflow (including a full-width range). No draw/state change on rejection.
    // For supported bounds this preserves reversed/equal bounds and modulo bias.
    bool randi_range(int64_t from, int64_t to, int64_t& result) {
        const int64_t low = to < from ? to : from;
        const int64_t high = to < from ? from : to;
        const uint64_t distance = static_cast<uint64_t>(high) - static_cast<uint64_t>(low);
        if (distance > static_cast<uint64_t>(std::numeric_limits<int64_t>::max())) return false;
        const uint32_t draw = pcg.next_u32();
        result = distance == 0 ? low : static_cast<int64_t>(draw % (distance + 1ULL)) + low;
        return true;
    }
    double randf() {
        const uint32_t proto = pcg.next_u32();
        if (proto == 0u) return 0.0;
        const int leading_zeros = __builtin_clz(proto);
        const float mantissa = static_cast<float>(pcg.next_u32() | 0x80000001u);
        static constexpr float power2[32] = {
            0x1.0p-32f, 0x1.0p-33f, 0x1.0p-34f, 0x1.0p-35f,
            0x1.0p-36f, 0x1.0p-37f, 0x1.0p-38f, 0x1.0p-39f,
            0x1.0p-40f, 0x1.0p-41f, 0x1.0p-42f, 0x1.0p-43f,
            0x1.0p-44f, 0x1.0p-45f, 0x1.0p-46f, 0x1.0p-47f,
            0x1.0p-48f, 0x1.0p-49f, 0x1.0p-50f, 0x1.0p-51f,
            0x1.0p-52f, 0x1.0p-53f, 0x1.0p-54f, 0x1.0p-55f,
            0x1.0p-56f, 0x1.0p-57f, 0x1.0p-58f, 0x1.0p-59f,
            0x1.0p-60f, 0x1.0p-61f, 0x1.0p-62f, 0x1.0p-63f};
        return static_cast<double>(mantissa * power2[leading_zeros]);
    }
    double randd() {
        const uint32_t proto = pcg.next_u32();
        if (proto == 0u) return 0.0;
        const int leading_zeros = __builtin_clz(proto);
        const uint64_t high = pcg.next_u32();
        const uint64_t low = pcg.next_u32();
        const uint64_t significand = ((high << 32u) | low) | 0x8000000000000001ULL;
        return std::ldexp(static_cast<double>(significand), -64 - leading_zeros);
    }
    double randf_range(double from, double to) {
        const float draw = static_cast<float>(randf());
        const float first = static_cast<float>(from);
        const float last = static_cast<float>(to);
        const float distance = last - first;
        const float product = draw * distance;
        const float result = product + first;
        return static_cast<double>(result);
    }
    void randomize() {
        randomized_flag = true;
        set_seed(0x9e3779b97f4a7c15ULL ^ (pcg.state + 1));
    }
    // CoreRng._init constructs a fresh default GdRng, then treats seed zero as
    // randomize(). This differs from underlying GdRng.set_seed(0).
    static RngStream core_initialized(int64_t seed) {
        auto result = seeded();
        if (seed == 0) result.randomize();
        else result.set_seed(static_cast<uint64_t>(seed));
        return result;
    }
    // CoreRng.flip always draws, including probabilities outside [0,1].
    bool flip(double chance) { return randf() <= chance; }
};

// Keep streams separate. The driver chooses/restores each at its source-defined
// lifecycle point; no shared seed/state or implicit synchronization is introduced.
struct RngStreams { RngStream core; RngStream math; };

struct BalancedRng {
    double expected_wins;
    int64_t wins;
    double balancedness;
    bool last_result;
    double extra_luck;
    double last_target;
    double accumulated_chance;

    static BalancedRng defaults() { return {0.0, 0, 3.0, false, 0.0, 0.0, 0.0}; }
    void initialize(RngStream* rng, double start_bias = 0.0) {
        expected_wins = rng ? rng->randf_range(0.2, -0.2) : 0.0;
        expected_wins = expected_wins + start_bias;
    }
    void reset() {
        expected_wins = 0.0; wins = 0; last_result = false;
        extra_luck = 0.0; accumulated_chance = 0.0; last_target = 0.0;
        // balancedness and the externally selected backing stream are unchanged.
    }
    void set_bias(double bias) { expected_wins = expected_wins + bias; }
    bool roll_percent(RngStream& rng, double target) { return roll(rng, target / 100.0); }
    bool roll(RngStream& rng, double target) {
        if (target <= 0) return false;
        if (target >= 1) return true;
        double chance = target;
        const double difference = expected_wins - static_cast<double>(wins);
        if (difference > 0.3) chance = chance * (balancedness * minimum(1.0, difference));
        else if (difference < -0.3) chance = chance / (balancedness * minimum(1.0, -difference));
        expected_wins = expected_wins + target;
        if (last_result && target < 0.4) chance = chance * 0.5;
        else if (!last_result && target > 0.6) chance = chance * 2.0;
        last_result = rng.flip(chance);
        if (last_result) { wins = wins + 1; return true; }
        return false;
    }
    bool roll2(RngStream& rng, double target) {
        if (target <= 0) return false;
        if (target >= 1) return true;
        const double chance = target + extra_luck * 0.3;
        if (rng.flip(chance)) { extra_luck = extra_luck - (1.0 - target); return true; }
        extra_luck = extra_luck + target;
        return false;
    }
    bool roll1(RngStream& rng, double target) {
        if (target <= 0) return false;
        if (target >= 1) return true;
        accumulated_chance = accumulated_chance + (target - last_target);
        extra_luck = extra_luck + (clamp01(accumulated_chance) - target);
        last_target = target;
        if (rng.flip(accumulated_chance)) { accumulated_chance = target - extra_luck; return true; }
        accumulated_chance = accumulated_chance + 0.2;
        return false;
    }
private:
    // Ordered ternaries mirror gd_min/gd_clamp, including unordered operands.
    static double minimum(double a, double b) { return a < b ? a : b; }
    static double clamp01(double value) { return value < 0.0 ? 0.0 : (value > 1.0 ? 1.0 : value); }
};

static_assert(std::is_trivial_v<RngStream> && std::is_standard_layout_v<RngStream>);
static_assert(std::is_trivial_v<RngStreams> && std::is_standard_layout_v<RngStreams>);
static_assert(std::is_trivial_v<BalancedRng> && std::is_standard_layout_v<BalancedRng>);

// Revised Phase 0 business-domain entry points. Raw operations above are kept
// unchanged for the preserved out-of-domain diagnostic. Host code must check
// Status before using a result; rejection neither mutates state nor draws RNG.
namespace finite_rng {

enum class Status : uint8_t {
    ok, non_finite_argument, argument_out_of_domain, invalid_stream_state, invalid_balanced_state
};
enum class RollMethod : uint8_t { roll, percent, roll1, roll2 };
template<typename T> struct Result { Status status; T value; };

// These are explicit Phase 0 support limits, not changes to general DLL semantics.
inline constexpr double scalar_limit = 1'000'000.0;
inline constexpr double bias_limit = 1.0;
inline constexpr double minimum_balancedness = 0.000001;
inline constexpr int64_t wins_limit = 1'000'000;

static_assert(sizeof(double) == sizeof(uint64_t) && std::numeric_limits<double>::is_iec559 &&
    std::numeric_limits<double>::digits == 53);
// Representation inspection is classification only: do not operate on NaN or
// fabricate any FP result. Integer guards also leave MXCSR flags untouched for
// valid subnormal values in otherwise unused adapter fields.
inline uint64_t magnitude(double value) { return std::bit_cast<uint64_t>(value) & 0x7fffffffffffffffULL; }
inline bool finite(double value) { return magnitude(value) < 0x7ff0000000000000ULL; }
inline bool bounded(double value, double limit) { return magnitude(value) <= std::bit_cast<uint64_t>(limit); }
inline bool nonnegative(double value) {
    return !(std::bit_cast<uint64_t>(value) >> 63) || magnitude(value) == 0;
}
inline Status argument(double value, double limit = scalar_limit) {
    if (!finite(value)) return Status::non_finite_argument;
    return bounded(value, limit) ? Status::ok : Status::argument_out_of_domain;
}
inline Status validate(const RngStream& stream) {
    // Exactly the relation established by native srandom/set_seed. Native
    // set_state changes only pcg.state and preserves this relation. Any seed,
    // sequence, or PCG state is permitted; no nonzero-state/even-sequence rule.
    return stream.pcg.inc == ((stream.inc << 1ULL) | 1ULL) ? Status::ok : Status::invalid_stream_state;
}
inline Status validate(const BalancedRng& value) {
    if (!bounded(value.expected_wins, scalar_limit) || !bounded(value.extra_luck, scalar_limit) ||
        !bounded(value.accumulated_chance, scalar_limit) || !bounded(value.last_target, 1.0) ||
        !nonnegative(value.last_target) || !bounded(value.balancedness, scalar_limit) ||
        !nonnegative(value.balancedness) || magnitude(value.balancedness) < std::bit_cast<uint64_t>(minimum_balancedness) ||
        value.wins < 0 || value.wins > wins_limit) return Status::invalid_balanced_state;
    return Status::ok;
}
inline Status validate(const RngStreams& value) {
    const auto core = validate(value.core);
    return core == Status::ok ? validate(value.math) : core;
}
inline Status seed(RngStream& stream, uint64_t value) {
    const auto status = validate(stream); if (status != Status::ok) return status;
    stream.set_seed(value); return Status::ok;
}
inline Status state(RngStream& stream, uint64_t value) {
    const auto status = validate(stream); if (status != Status::ok) return status;
    stream.set_state(value); return Status::ok;
}
inline Status randomize(RngStream& stream) {
    const auto status = validate(stream); if (status != Status::ok) return status;
    stream.randomize(); return Status::ok;
}
inline Result<uint32_t> randi(RngStream& stream) {
    const auto status = validate(stream); if (status != Status::ok) return {status, 0};
    return {Status::ok, stream.randi()};
}
inline Result<double> randf(RngStream& stream) {
    const auto status = validate(stream); if (status != Status::ok) return {status, 0.0};
    return {Status::ok, stream.randf()};
}
inline Result<double> randd(RngStream& stream) {
    const auto status = validate(stream); if (status != Status::ok) return {status, 0.0};
    return {Status::ok, stream.randd()};
}
inline Result<double> randf_range(RngStream& stream, double from, double to) {
    auto status = argument(from); if (status != Status::ok) return {status, 0.0};
    status = argument(to); if (status != Status::ok) return {status, 0.0};
    status = validate(stream); if (status != Status::ok) return {status, 0.0};
    return {Status::ok, stream.randf_range(from, to)};
}
inline Result<int64_t> randi_range(RngStream& stream, int64_t from, int64_t to) {
    const auto status = validate(stream); if (status != Status::ok) return {status, 0};
    int64_t result = 0;
    if (!stream.randi_range(from, to, result)) return {Status::argument_out_of_domain, 0};
    return {Status::ok, result};
}
inline Result<bool> flip(RngStream& stream, double chance) {
    auto status = argument(chance); if (status != Status::ok) return {status, false};
    status = validate(stream); if (status != Status::ok) return {status, false};
    return {Status::ok, stream.flip(chance)};
}
inline Status initialize(BalancedRng& value, RngStream* stream, double bias = 0.0) {
    auto status = argument(bias, bias_limit); if (status != Status::ok) return status;
    status = validate(value); if (status != Status::ok) return status;
    if (stream) { status = validate(*stream); if (status != Status::ok) return status; }
    value.initialize(stream, bias); return Status::ok;
}
inline Status reset(BalancedRng& value) {
    const auto status = validate(value); if (status != Status::ok) return status;
    value.reset(); return Status::ok;
}
inline Status set_bias(BalancedRng& value, double bias) {
    auto status = argument(bias, bias_limit); if (status != Status::ok) return status;
    status = validate(value); if (status != Status::ok) return status;
    value.set_bias(bias); return Status::ok;
}
inline Result<bool> roll(BalancedRng& value, RngStream& stream, RollMethod method, double target) {
    auto status = argument(target); if (status != Status::ok) return {status, false};
    status = validate(stream); if (status != Status::ok) return {status, false};
    status = validate(value); if (status != Status::ok) return {status, false};
    switch (method) {
        case RollMethod::roll: return {Status::ok, value.roll(stream, target)};
        case RollMethod::percent: return {Status::ok, value.roll_percent(stream, target)};
        case RollMethod::roll1: return {Status::ok, value.roll1(stream, target)};
        case RollMethod::roll2: return {Status::ok, value.roll2(stream, target)};
    }
    return {Status::argument_out_of_domain, false};
}

// Within the entry limits, double intermediates stay below about 8e6; the
// division branch has denominator >= 3e-7. FP32 range intermediates are below
// about 3e6. wins+1 cannot overflow int64. A transition may exceed an entry
// magnitude/count bound by a small amount; the next checked call rejects it.
// Host ingestion must reject invalid bool encodings/pointers before constructing
// typed state. No public Variant setters or backing-stream ownership is modeled.
} // namespace finite_rng

} // namespace stage0
