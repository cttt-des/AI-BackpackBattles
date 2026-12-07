// Actual-DLL semantic oracle fixture, not a timing executable.
// Link the v0.6.3 import library; emit the already-loaded module's actual path.
// Required: C++20, -fno-fast-math -ffp-contract=off -frounding-math
// -ftrapping-math -fsignaling-nans; preserve the frozen ISA/build contract.
#pragma STDC FENV_ACCESS ON
#pragma STDC FP_CONTRACT OFF
#define NOMINMAX
#include "rng.hpp"
#include <windows.h>
#include "gd_rt.hpp"
#include "gen/hdrs/Gd__gd_core__CoreRng.hpp"
#include "gen/hdrs/Gd__gd_core__CoreRng__INNER__BalancedRng.hpp"
#include <immintrin.h>
#include <array>
#include <bit>
#include <cfenv>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>

extern "C" void gd_sim_init();

using gd::GdVal;
using NativeBalanced = Gd__gd_core__CoreRng__INNER__BalancedRng;
static uint64_t checks = 0;
static std::string current_case;
static void require(bool ok, const char* message) {
    if (!ok) throw std::runtime_error(current_case + ": " + message);
}
static uint64_t bits(double value) { return std::bit_cast<uint64_t>(value); }
static int64_t signed_bits(uint64_t value) { return std::bit_cast<int64_t>(value); }
static void barrier() { asm volatile("" ::: "memory"); }

static void print_oracle_module() {
    // This observes the import-loaded module; never load another copy.
    const HMODULE module = GetModuleHandleW(L"libgdcore.dll");
    require(module != nullptr, "import-loaded libgdcore.dll missing");
    wchar_t path[32768];
    const DWORD length = GetModuleFileNameW(module, path, 32768);
    require(length && length < 32768, "cannot read oracle module path");
    std::cout << "{\"type\":\"oracle_module\",\"path_ascii\":\"";
    for (DWORD index = 0; index < length; ++index) {
        require(path[index] >= 32 && path[index] <= 126, "managed fixture requires an ASCII module path");
        const char value = static_cast<char>(path[index]);
        if (value == '\\' || value == '"') std::cout << '\\';
        std::cout << value;
    }
    std::cout << "\"}\n";
}

enum class Op { randi, randf, randd, real_range, integer_range, seed, state, randomize };
struct Operation { Op op; double a = 0, b = 0; int64_t x = 0, y = 0; };
struct Value { unsigned kind; uint64_t payload; };
struct Observed { Value value; unsigned csr; };

__attribute__((noinline)) static Value oracle_step(void* pointer, gd::BattleCtx& ctx, const Operation& op) {
    auto receiver = GdVal::from_rng(static_cast<gd::GdRng*>(pointer));
    gd::SymId method = gd::SYM_NONE;
    GdVal args[2]; int count = 0;
    switch (op.op) {
        case Op::randi: method = gd::SYM_randi; break;
        case Op::randf: method = gd::SYM_randf; break;
        case Op::randd: method = gd::SYM_randd; break;
        case Op::real_range:
            method = gd::SYM_randf_range; args[0] = GdVal::from_float(op.a); args[1] = GdVal::from_float(op.b); count = 2; break;
        case Op::integer_range:
            method = gd::SYM_randi_range; args[0] = GdVal::from_int(op.x); args[1] = GdVal::from_int(op.y); count = 2; break;
        case Op::seed: method = gd::SYM_set_seed; args[0] = GdVal::from_int(op.x); count = 1; break;
        case Op::state: method = gd::SYM_set_state; args[0] = GdVal::from_int(op.x); count = 1; break;
        case Op::randomize: method = gd::SYM_randomize; break;
    }
    // This exported operation performs the RNG transition inside the linked DLL.
    const auto value = gd::call_method(ctx, receiver, method, args, count);
    if (value.kind == GdVal::Kind::Float) return {3u, bits(value.f)};
    if (value.kind == GdVal::Kind::Int) return {2u, static_cast<uint64_t>(value.i)};
    require(value.kind == GdVal::Kind::Null, "unexpected oracle result kind");
    return {0u, 0};
}
__attribute__((noinline)) static Value scalar_step(void* pointer, gd::BattleCtx&, const Operation& op) {
    auto& stream = *static_cast<stage0::RngStream*>(pointer);
    switch (op.op) {
        case Op::randi: return {2u, stream.randi()};
        case Op::randf: return {3u, bits(stream.randf())};
        case Op::randd: return {3u, bits(stream.randd())};
        case Op::real_range: return {3u, bits(stream.randf_range(op.a, op.b))};
        case Op::integer_range: {
            int64_t result = 0;
            require(stream.randi_range(op.x, op.y, result), "defined integer range rejected");
            return {2u, static_cast<uint64_t>(result)};
        }
        case Op::seed: stream.set_seed(static_cast<uint64_t>(op.x)); break;
        case Op::state: stream.set_state(static_cast<uint64_t>(op.x)); break;
        case Op::randomize: stream.randomize(); break;
    }
    return {0u, 0};
}
using Step = Value (*)(void*, gd::BattleCtx&, const Operation&);
__attribute__((noinline)) static Observed observe(Step function, void* state,
        gd::BattleCtx& ctx, const Operation& op) {
    _mm_setcsr(0x1f80u); barrier();
    const auto value = function(state, ctx, op);
    barrier(); const auto csr = _mm_getcsr();
    _mm_setcsr(0x1f80u); barrier();
    return {value, csr};
}
static void compare_state(const gd::GdRng& original, const stage0::RngStream& scalar) {
    if (original.pcg.state != scalar.pcg.state || original.pcg.inc != scalar.pcg.inc ||
            original.current_seed != scalar.current_seed || original.inc != scalar.inc ||
            original.randomized_flag != scalar.randomized_flag) {
        std::cout << "{\"counterexample\":\"stream_state\",\"oracle_state\":" << original.pcg.state
            << ",\"scalar_state\":" << scalar.pcg.state << ",\"oracle_pcg_inc\":" << original.pcg.inc
            << ",\"scalar_pcg_inc\":" << scalar.pcg.inc << ",\"oracle_seed\":" << original.current_seed
            << ",\"scalar_seed\":" << scalar.current_seed << ",\"oracle_inc\":" << original.inc
            << ",\"scalar_inc\":" << scalar.inc << ",\"oracle_randomized\":" << original.randomized_flag
            << ",\"scalar_randomized\":" << scalar.randomized_flag << "}\n";
    }
    require(original.pcg.state == scalar.pcg.state, "PCG state differs");
    require(original.pcg.inc == scalar.pcg.inc, "PCG increment differs");
    require(original.current_seed == scalar.current_seed, "current_seed differs");
    require(original.inc == scalar.inc, "seed-sequence increment differs");
    require(original.randomized_flag == scalar.randomized_flag, "randomized flag differs");
}
static void step(gd::BattleCtx& ctx, gd::GdRng& original, stage0::RngStream& scalar, const Operation& op) {
    const auto a = observe(oracle_step, &original, ctx, op);
    const auto b = observe(scalar_step, &scalar, ctx, op);
    if (a.value.kind != b.value.kind || a.value.payload != b.value.payload || a.csr != b.csr) {
        std::cout << "{\"counterexample\":\"stream\",\"operation\":" << static_cast<unsigned>(op.op)
            << ",\"a_bits\":" << bits(op.a) << ",\"b_bits\":" << bits(op.b)
            << ",\"x\":" << op.x << ",\"y\":" << op.y
            << ",\"oracle_kind\":" << a.value.kind << ",\"scalar_kind\":" << b.value.kind
            << ",\"oracle_payload\":" << a.value.payload << ",\"scalar_payload\":" << b.value.payload
            << ",\"oracle_mxcsr\":" << a.csr << ",\"scalar_mxcsr\":" << b.csr << "}\n";
        require(false, "stream output/MXCSR differs");
    }
    require((a.csr & ~63u) == 0x1f80u, "operation changed FP controls");
    compare_state(original, scalar); ++checks;
}

static void stream_tests(gd::BattleCtx& ctx) {
    const uint64_t seeds[] = {0, 1, 42, 12028974, 20261202, 0x8000000000000000ULL, UINT64_MAX};
    const uint64_t sequences[] = {0, 1, stage0::Pcg32::default_inc, UINT64_MAX};
    for (const auto seed : seeds) for (const auto sequence : sequences) {
        current_case = "stream seed=" + std::to_string(seed) + " sequence=" + std::to_string(sequence);
        gd::GdRng original;
        original.inc = sequence;
        auto scalar = stage0::RngStream::seeded(seed, sequence);
        step(ctx, original, scalar, {Op::seed, 0, 0, signed_bits(seed)});
        for (unsigned index = 0; index < 512; ++index) {
            step(ctx, original, scalar, {Op::randi});
            step(ctx, original, scalar, {Op::randf});
            step(ctx, original, scalar, {Op::randd});
            step(ctx, original, scalar, {Op::real_range, 0.2, -0.2});
            step(ctx, original, scalar, {Op::integer_range, 0, 0, -11, 17});
            step(ctx, original, scalar, {Op::integer_range, 0, 0, 17, -11});
        }
        // Proto zero exits after one draw; remaining states cover every CLZ bucket.
        for (unsigned bit = 0; bit <= 32; ++bit) {
            const uint64_t state = bit == 32 ? 0 : (uint64_t{1} << (bit + 27));
            for (const auto method : {Op::randf, Op::randd}) {
                step(ctx, original, scalar, {Op::state, 0, 0, signed_bits(state)});
                step(ctx, original, scalar, {method});
            }
        }
        const uint64_t float_bits[] = {0, 0x8000000000000000ULL, 1, 0x8000000000000001ULL,
            0x0010000000000000ULL, 0x3ff0000000000000ULL, 0xbff0000000000000ULL,
            0x7fefffffffffffffULL, 0x7ff0000000000000ULL, 0xfff0000000000000ULL,
            0x7ff8000000001234ULL, 0xfff8000000004321ULL, 0x7ff0000000001234ULL};
        for (const auto a : float_bits) for (const auto b : float_bits)
            step(ctx, original, scalar, {Op::real_range, std::bit_cast<double>(a), std::bit_cast<double>(b)});
        const int64_t lo = std::numeric_limits<int64_t>::min(), hi = std::numeric_limits<int64_t>::max();
        for (const auto pair : {std::array<int64_t, 2>{0, 0}, {lo, lo + 1}, {hi - 1, hi}, {lo, -1}, {0, hi}}) {
            step(ctx, original, scalar, {Op::integer_range, 0, 0, pair[0], pair[1]});
            step(ctx, original, scalar, {Op::integer_range, 0, 0, pair[1], pair[0]});
        }
        step(ctx, original, scalar, {Op::randomize});
        step(ctx, original, scalar, {Op::seed, 0, 0, signed_bits(seed)});
        compare_state(original, scalar);
        auto saved = scalar;
        int64_t unused = 0;
        require(!scalar.randi_range(lo, hi, unused), "source-undefined full range accepted");
        require(!scalar.randi_range(hi, lo, unused), "source-undefined reversed range accepted");
        require(scalar.pcg.state == saved.pcg.state, "unsupported range consumed a draw");
    }
    // Interleave two independent streams; one stream's reseed cannot advance the other.
    gd::GdRng core, math;
    stage0::RngStreams pair{stage0::RngStream::seeded(), stage0::RngStream::seeded()};
    current_case = "two_stream_interleaving";
    for (unsigned index = 0; index < 256; ++index) {
        step(ctx, core, pair.core, {Op::randf});
        step(ctx, math, pair.math, {Op::randd});
        if ((index & 31u) == 0) step(ctx, core, pair.core, {Op::seed, 0, 0, static_cast<int64_t>(index)});
        compare_state(math, pair.math); compare_state(core, pair.core);
    }
}

enum class BalancedOp { initialize, initialize_null, reset, bias, roll, percent, roll1, roll2 };
struct BalancedInput { NativeBalanced* native; stage0::BalancedRng* scalar;
    Gd__gd_core__CoreRng* core; stage0::RngStream* stream; BalancedOp op; double value; };
static const gd::GdRng* checked_balanced_input(const BalancedInput& input) {
    require(input.native != nullptr, "null native BalancedRng input");
    require(input.scalar != nullptr, "null scalar BalancedRng input");
    require(input.core != nullptr, "null CoreRng input");
    require(input.stream != nullptr, "null scalar stream input");
    require(input.native->rt_ctx_ != nullptr && input.core->rt_ctx_ != nullptr,
        "native RNG object has no context");
    require(input.core->f_rng.kind == GdVal::Kind::Rng, "CoreRng backing value is not an RNG");
    require(input.core->f_rng.rng != nullptr, "CoreRng backing RNG is null");
    return input.core->f_rng.rng;
}
static uint64_t balanced_operation_number = 0;
static uint64_t balanced_bias_bits = 0;
static unsigned balanced_repeat_index = 0, balanced_target_index = 0;
__attribute__((noinline)) static bool balanced_oracle(BalancedInput& input) {
    const GdVal arg = GdVal::from_float(input.value);
    switch (input.op) {
        case BalancedOp::initialize: case BalancedOp::initialize_null: {
            const GdVal args[] = {input.op == BalancedOp::initialize ? GdVal::from_obj(input.core) : GdVal::null(), arg};
            input.native->fn__init(args, 2); return false;
        }
        case BalancedOp::reset: input.native->fn_reset(nullptr, 0); return false;
        case BalancedOp::bias: input.native->fn_setBias(&arg, 1); return false;
        case BalancedOp::roll: return input.native->fn_roll(&arg, 1).b;
        case BalancedOp::percent: return input.native->fn_rollPercent(&arg, 1).b;
        case BalancedOp::roll1: return input.native->fn_roll1(&arg, 1).b;
        case BalancedOp::roll2: return input.native->fn_roll2(&arg, 1).b;
    }
    throw std::runtime_error("unknown balanced operation");
}
__attribute__((noinline)) static bool balanced_scalar(BalancedInput& input) {
    switch (input.op) {
        case BalancedOp::initialize: input.scalar->initialize(input.stream, input.value); return false;
        case BalancedOp::initialize_null: input.scalar->initialize(nullptr, input.value); return false;
        case BalancedOp::reset: input.scalar->reset(); return false;
        case BalancedOp::bias: input.scalar->set_bias(input.value); return false;
        case BalancedOp::roll: return input.scalar->roll(*input.stream, input.value);
        case BalancedOp::percent: return input.scalar->roll_percent(*input.stream, input.value);
        case BalancedOp::roll1: return input.scalar->roll1(*input.stream, input.value);
        case BalancedOp::roll2: return input.scalar->roll2(*input.stream, input.value);
    }
    throw std::runtime_error("unknown balanced operation");
}
static void compare_balanced(const NativeBalanced& native, const stage0::BalancedRng& scalar) {
    require(native.f_expectedWins.kind == GdVal::Kind::Float && bits(native.f_expectedWins.f) == bits(scalar.expected_wins), "expectedWins differs");
    require(native.f_wins.kind == GdVal::Kind::Int && native.f_wins.i == scalar.wins, "wins differs");
    require(bits(native.f_balancedness.as_float()) == bits(scalar.balancedness), "balancedness differs");
    require(native.f_lastResult.b == scalar.last_result, "lastResult differs");
    require(bits(native.f_extraLuck.as_float()) == bits(scalar.extra_luck), "extraLuck differs");
    require(bits(native.f_lastTarget.as_float()) == bits(scalar.last_target), "lastTarget differs");
    require(bits(native.f_accChance.as_float()) == bits(scalar.accumulated_chance), "accChance differs");
}
static bool balanced_state_equal(const NativeBalanced& native, const stage0::BalancedRng& scalar) {
    return native.f_expectedWins.kind == GdVal::Kind::Float && bits(native.f_expectedWins.f) == bits(scalar.expected_wins) &&
        native.f_wins.kind == GdVal::Kind::Int && native.f_wins.i == scalar.wins &&
        native.f_balancedness.kind == GdVal::Kind::Float && bits(native.f_balancedness.f) == bits(scalar.balancedness) &&
        native.f_lastResult.kind == GdVal::Kind::Bool && native.f_lastResult.b == scalar.last_result &&
        native.f_extraLuck.kind == GdVal::Kind::Float && bits(native.f_extraLuck.f) == bits(scalar.extra_luck) &&
        native.f_lastTarget.kind == GdVal::Kind::Float && bits(native.f_lastTarget.f) == bits(scalar.last_target) &&
        native.f_accChance.kind == GdVal::Kind::Float && bits(native.f_accChance.f) == bits(scalar.accumulated_chance);
}
static void print_scalar_balanced(const stage0::BalancedRng& state) {
    std::cout << "{\"expectedWins_bits\":" << bits(state.expected_wins) << ",\"wins\":" << state.wins
        << ",\"balancedness_bits\":" << bits(state.balancedness) << ",\"lastResult\":" << state.last_result
        << ",\"extraLuck_bits\":" << bits(state.extra_luck) << ",\"lastTarget_bits\":" << bits(state.last_target)
        << ",\"accChance_bits\":" << bits(state.accumulated_chance) << '}';
}
static void print_native_balanced(const NativeBalanced& state) {
    const GdVal fields[] = {state.f_expectedWins, state.f_wins, state.f_balancedness,
        state.f_lastResult, state.f_extraLuck, state.f_lastTarget, state.f_accChance};
    const char* names[] = {"expectedWins", "wins", "balancedness", "lastResult", "extraLuck", "lastTarget", "accChance"};
    std::cout << '{';
    for (unsigned index = 0; index < 7; ++index) {
        if (index) std::cout << ',';
        const auto& value = fields[index];
        const uint64_t payload = value.kind == GdVal::Kind::Float ? bits(value.f) :
            value.kind == GdVal::Kind::Int ? static_cast<uint64_t>(value.i) :
            value.kind == GdVal::Kind::Bool ? static_cast<uint64_t>(value.b) : 0;
        std::cout << '"' << names[index] << "\":{\"kind\":" << static_cast<unsigned>(value.kind)
            << ",\"payload_bits\":" << payload << '}';
    }
    std::cout << '}';
}
static void balanced_step(BalancedInput input) {
    ++balanced_operation_number;
    const auto oracle_rng_before = *checked_balanced_input(input);
    const auto scalar_before = *input.scalar;
    const auto native_expected_before = input.native->f_expectedWins;
    const uint64_t rng_before = input.stream->pcg.state;
    _mm_setcsr(0x1f80u); barrier();
    const bool original = balanced_oracle(input);
    barrier(); const unsigned original_csr = _mm_getcsr();
    const auto oracle_rng_after_original = *checked_balanced_input(input);
    _mm_setcsr(0x1f80u); barrier();
    const bool scalar = balanced_scalar(input);
    barrier(); const unsigned scalar_csr = _mm_getcsr();
    const auto oracle_rng_after = *checked_balanced_input(input);
    const auto scalar_rng_after = *input.stream;
    _mm_setcsr(0x1f80u);
    if (original != scalar || original_csr != scalar_csr || !balanced_state_equal(*input.native, *input.scalar)) {
        std::cout << "{\"counterexample\":\"balanced\",\"operation\":" << static_cast<unsigned>(input.op)
            << ",\"operation_number\":" << balanced_operation_number << ",\"case\":\"" << current_case
            << "\",\"repeat_index\":" << balanced_repeat_index << ",\"target_index\":" << balanced_target_index
            << ",\"bias_bits\":" << balanced_bias_bits
            << ",\"argument_bits\":" << bits(input.value) << ",\"oracle_result\":" << original
            << ",\"scalar_result\":" << scalar << ",\"oracle_mxcsr\":" << original_csr
            << ",\"scalar_mxcsr\":" << scalar_csr
            << ",\"oracle_expectedWins_before_kind\":" << static_cast<unsigned>(native_expected_before.kind)
            << ",\"oracle_expectedWins_before_bits\":" << (native_expected_before.kind == GdVal::Kind::Float ? bits(native_expected_before.f) : 0)
            << ",\"rng_state_before\":" << rng_before << ",\"rng_oracle_state_before\":" << oracle_rng_before.pcg.state
            << ",\"rng_oracle_state_after_original\":" << oracle_rng_after_original.pcg.state
            << ",\"rng_oracle_state_after\":" << oracle_rng_after.pcg.state
            << ",\"rng_scalar_state_after\":" << scalar_rng_after.pcg.state << ",\"scalar_before\":";
        print_scalar_balanced(scalar_before);
        std::cout << ",\"oracle_after\":"; print_native_balanced(*input.native);
        std::cout << ",\"scalar_after\":"; print_scalar_balanced(*input.scalar);
        std::cout << "}\n";
        require(false, "BalancedRng output/state/MXCSR differs");
    }
    require((original_csr & ~63u) == 0x1f80u, "BalancedRng changed FP controls");
    compare_balanced(*input.native, *input.scalar);
    compare_state(oracle_rng_after, scalar_rng_after); ++checks;
}
static void balanced_tests(gd::BattleCtx& ctx) {
    const uint64_t target_bits[] = {0xbff0000000000000ULL, 0x8000000000000000ULL, 0,
        1, 0x3e45798ee2308c3aULL, 0x3fd3333333333333ULL, 0x3fd9999999999999ULL,
        0x3fd999999999999aULL, 0x3fe0000000000000ULL, 0x3fe3333333333333ULL,
        0x3fe3333333333334ULL, 0x3fefffffffffffffULL, 0x3ff0000000000000ULL,
        0x4000000000000000ULL, 0x7ff0000000000000ULL, 0xfff0000000000000ULL,
        0x7ff8000000001234ULL, 0xfff8000000004321ULL, 0x7ff0000000001234ULL};
    for (const int64_t seed : {int64_t{0}, int64_t{42}, int64_t{12028974}, int64_t{-1}}) {
        current_case = "balanced seed=" + std::to_string(seed);
        Gd__gd_core__CoreRng core(&ctx); core.init_fields(ctx);
        const auto seed_arg = GdVal::from_int(seed);
        core.fn__init(&seed_arg, 1); // Actual DLL constructor includes seed-zero randomize.
        core.f_oracle_trace = GdVal::from_bool(false);
        core.f__stacktrace = GdVal::from_bool(false);
        auto stream = stage0::RngStream::core_initialized(seed);
        compare_state(*core.f_rng.rng, stream);
        NativeBalanced native(&ctx); native.init_fields(ctx);
        auto scalar = stage0::BalancedRng::defaults();
        compare_balanced(native, scalar);
        for (const double bias : {-0.2, 0.0, 0.2}) {
            balanced_bias_bits = bits(bias);
            balanced_step({&native, &scalar, &core, &stream, BalancedOp::reset, 0});
            balanced_step({&native, &scalar, &core, &stream, BalancedOp::initialize, bias});
            balanced_step({&native, &scalar, &core, &stream, BalancedOp::reset, 0});
            balanced_step({&native, &scalar, &core, &stream, BalancedOp::bias, bias});
            for (unsigned repeat = 0; repeat < 8; ++repeat) {
                balanced_repeat_index = repeat;
                for (unsigned target_index = 0; target_index < std::size(target_bits); ++target_index) {
                    balanced_target_index = target_index;
                    const auto target = target_bits[target_index];
                    for (const auto op : {BalancedOp::roll, BalancedOp::percent, BalancedOp::roll1, BalancedOp::roll2})
                        balanced_step({&native, &scalar, &core, &stream, op, std::bit_cast<double>(target)});
                }
            }
            // Reset restores poisoned NaN state; initialize(nullptr) changes only expectedWins.
            balanced_step({&native, &scalar, &core, &stream, BalancedOp::reset, 0});
            balanced_step({&native, &scalar, &core, &stream, BalancedOp::initialize_null, bias});
            compare_state(*core.f_rng.rng, stream);
            balanced_step({&native, &scalar, &core, &stream, BalancedOp::initialize, bias});
        }
        // reset must preserve an explicitly changed balancedness parameter.
        native.f_balancedness = GdVal::from_float(4.5); scalar.balancedness = 4.5;
        balanced_step({&native, &scalar, &core, &stream, BalancedOp::reset, 0});
    }
}

int main() {
    const unsigned saved_csr = _mm_getcsr();
    struct Restore { unsigned value; ~Restore() { _mm_setcsr(value); } } restore{saved_csr};
    std::cout << std::unitbuf; // Preserve module/diagnostic lines even if a later native fault occurs.
    try {
        require((saved_csr & ~63u) == 0x1f80u && std::fegetround() == FE_TONEAREST,
            "fixture requires default nearest rounding, masked exceptions, FTZ/DAZ off");
        print_oracle_module();
        gd_sim_init(); // One-time DLL class/symbol setup; no second module or battle.
        gd::BattleCtx ctx(1u << 16);
        stream_tests(ctx); balanced_tests(ctx);
        std::cout << "{\"passed\":true,\"checks\":" << checks
            << ",\"oracle\":\"actual_DLL_call_method_and_CoreRng_BalancedRng_methods\""
            << ",\"scope\":\"typed_state_default_FP_trace_disabled\""
            << ",\"unsupported\":[\"source_undefined_signed_range_overflow\",\"BalancedRange\",\"Variant_setters\",\"trace_enabled_CoreRng\"]}\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        std::cout << "{\"passed\":false,\"checks_before_stop\":" << checks << "}\n";
        return 2;
    }
}
