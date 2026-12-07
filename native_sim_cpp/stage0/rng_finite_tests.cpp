// New Phase 0 finite-business contract. Old out-of-domain diagnostic is retained.
// Reuse its actual-DLL oracle, state-bit comparison, safe diagnostics and module
// identity helpers. The renamed legacy entry is never called. Freeze this include
// dependency's SHA alongside rng.hpp and this file in a NEW managed raw scope.
#define main stage0_preserved_rng_diagnostic_entry
#include "rng_tests.cpp"
#undef main

namespace fr = stage0::finite_rng;
static uint64_t rejection_checks = 0;

static bool same_stream(const stage0::RngStream& a, const stage0::RngStream& b) {
    return a.pcg.state == b.pcg.state && a.pcg.inc == b.pcg.inc &&
        a.current_seed == b.current_seed && a.inc == b.inc && a.randomized_flag == b.randomized_flag;
}
static bool same_adapter(const stage0::BalancedRng& a, const stage0::BalancedRng& b) {
    return bits(a.expected_wins) == bits(b.expected_wins) && a.wins == b.wins &&
        bits(a.balancedness) == bits(b.balancedness) && a.last_result == b.last_result &&
        bits(a.extra_luck) == bits(b.extra_luck) && bits(a.last_target) == bits(b.last_target) &&
        bits(a.accumulated_chance) == bits(b.accumulated_chance);
}

__attribute__((noinline)) static Value finite_stream_step(void* pointer, gd::BattleCtx&, const Operation& op) {
    auto& stream = *static_cast<stage0::RngStream*>(pointer);
    switch (op.op) {
        case Op::randi: { const auto r = fr::randi(stream); require(r.status == fr::Status::ok, "finite randi rejected"); return {2u, r.value}; }
        case Op::randf: { const auto r = fr::randf(stream); require(r.status == fr::Status::ok, "finite randf rejected"); return {3u, bits(r.value)}; }
        case Op::randd: { const auto r = fr::randd(stream); require(r.status == fr::Status::ok, "finite randd rejected"); return {3u, bits(r.value)}; }
        case Op::real_range: { const auto r = fr::randf_range(stream, op.a, op.b); require(r.status == fr::Status::ok, "finite range rejected"); return {3u, bits(r.value)}; }
        case Op::integer_range: { const auto r = fr::randi_range(stream, op.x, op.y); require(r.status == fr::Status::ok, "integer range rejected"); return {2u, static_cast<uint64_t>(r.value)}; }
        case Op::seed: require(fr::seed(stream, static_cast<uint64_t>(op.x)) == fr::Status::ok, "seed rejected"); break;
        case Op::state: require(fr::state(stream, static_cast<uint64_t>(op.x)) == fr::Status::ok, "state rejected"); break;
        case Op::randomize: require(fr::randomize(stream) == fr::Status::ok, "randomize rejected"); break;
    }
    return {0u, 0};
}
static void finite_stream_case(gd::BattleCtx& ctx, gd::GdRng& native, stage0::RngStream& scalar, const Operation& op) {
    const auto a = observe(oracle_step, &native, ctx, op);
    const auto b = observe(finite_stream_step, &scalar, ctx, op);
    require(a.value.kind == b.value.kind && a.value.payload == b.value.payload && a.csr == b.csr,
        "finite stream result/MXCSR differs");
    require((a.csr & ~63u) == 0x1f80u, "finite stream changed FP controls");
    compare_state(native, scalar); ++checks;
}
static void finite_stream_tests(gd::BattleCtx& ctx) {
    for (const uint64_t seed : {uint64_t{0}, uint64_t{42}, uint64_t{12028974}, uint64_t{20261202}, UINT64_MAX}) {
        current_case = "finite stream seed=" + std::to_string(seed);
        gd::GdRng core, math;
        stage0::RngStreams pair{stage0::RngStream::seeded(), stage0::RngStream::seeded()};
        finite_stream_case(ctx, core, pair.core, {Op::seed, 0, 0, signed_bits(seed)});
        finite_stream_case(ctx, math, pair.math, {Op::seed, 0, 0, signed_bits(seed ^ 42u)});
        for (unsigned index = 0; index < 4096; ++index) {
            finite_stream_case(ctx, core, pair.core, {Op::randf});
            finite_stream_case(ctx, math, pair.math, {Op::randd});
            finite_stream_case(ctx, core, pair.core, {Op::real_range, 0.2, -0.2});
            finite_stream_case(ctx, math, pair.math, {Op::integer_range, 0, 0, 0, 7});
            if ((index & 127u) == 0) {
                finite_stream_case(ctx, core, pair.core, {Op::real_range, -30, 30});
                finite_stream_case(ctx, math, pair.math, {Op::integer_range, 0, 0, 7, 0});
            }
        }
        // One-draw zero proto and all CLZ buckets remain finite.
        for (unsigned bit = 0; bit <= 32; ++bit)
            for (const auto method : {Op::randf, Op::randd}) {
                const uint64_t state = bit == 32 ? 0 : uint64_t{1} << (bit + 27);
                finite_stream_case(ctx, core, pair.core, {Op::state, 0, 0, signed_bits(state)});
                finite_stream_case(ctx, core, pair.core, {method});
            }
        finite_stream_case(ctx, core, pair.core, {Op::randomize});
        for (const auto endpoints : {std::array<double, 2>{-0.0, 0.0}, {-1'000'000.0, 1'000'000.0},
                {1'000'000.0, -1'000'000.0}, {1'000'000.0, 1'000'000.0}})
            finite_stream_case(ctx, core, pair.core, {Op::real_range, endpoints[0], endpoints[1]});
        require(fr::validate(pair) == fr::Status::ok, "two-stream state rejected");
        compare_state(core, pair.core); compare_state(math, pair.math);
    }
}

__attribute__((noinline)) static bool finite_balanced_scalar(BalancedInput& input) {
    fr::Status status = fr::Status::ok;
    switch (input.op) {
        case BalancedOp::initialize: status = fr::initialize(*input.scalar, input.stream, input.value); break;
        case BalancedOp::initialize_null: status = fr::initialize(*input.scalar, nullptr, input.value); break;
        case BalancedOp::reset: status = fr::reset(*input.scalar); break;
        case BalancedOp::bias: status = fr::set_bias(*input.scalar, input.value); break;
        default: {
            const auto method = input.op == BalancedOp::roll ? fr::RollMethod::roll :
                input.op == BalancedOp::percent ? fr::RollMethod::percent :
                input.op == BalancedOp::roll1 ? fr::RollMethod::roll1 : fr::RollMethod::roll2;
            const auto result = fr::roll(*input.scalar, *input.stream, method, input.value);
            require(result.status == fr::Status::ok, "finite Balanced roll rejected");
            return result.value;
        }
    }
    require(status == fr::Status::ok, "finite Balanced operation rejected"); return false;
}
static void finite_balanced_case(BalancedInput input) {
    checked_balanced_input(input);
    _mm_setcsr(0x1f80u); barrier();
    const bool original = balanced_oracle(input);
    barrier(); const unsigned original_csr = _mm_getcsr();
    checked_balanced_input(input);
    _mm_setcsr(0x1f80u); barrier();
    const bool scalar = finite_balanced_scalar(input);
    barrier(); const unsigned scalar_csr = _mm_getcsr();
    const auto native_stream = *checked_balanced_input(input);
    const auto scalar_stream = *input.stream;
    _mm_setcsr(0x1f80u);
    if (original != scalar || original_csr != scalar_csr || !balanced_state_equal(*input.native, *input.scalar)) {
        std::cout << "{\"type\":\"finite_counterexample\",\"operation\":" << static_cast<unsigned>(input.op)
            << ",\"argument_bits\":" << bits(input.value) << ",\"checks\":" << checks
            << ",\"oracle_mxcsr\":" << original_csr << ",\"scalar_mxcsr\":" << scalar_csr << ",\"oracle\":";
        print_native_balanced(*input.native); std::cout << ",\"scalar\":"; print_scalar_balanced(*input.scalar);
        std::cout << "}\n"; require(false, "finite Balanced result/state/MXCSR differs");
    }
    require((original_csr & ~63u) == 0x1f80u, "finite Balanced changed FP controls");
    compare_state(native_stream, scalar_stream); ++checks;
}
static void finite_balanced_tests(gd::BattleCtx& ctx) {
    const double targets[] = {0.0, 0.01, 0.05, 0.10, 0.20, 0.30, 0.39999999999999997,
        0.40, 0.50, 0.60, 0.6000000000000001, 0.75, 0.90, 0.99, 1.0};
    for (const int64_t seed : {int64_t{0}, int64_t{42}, int64_t{12028974}, int64_t{20261202}, int64_t{-1}})
        for (const double bias : {-0.2, 0.0, 0.2})
            for (const auto method : {BalancedOp::roll, BalancedOp::percent, BalancedOp::roll1, BalancedOp::roll2}) {
                current_case = "finite Balanced seed=" + std::to_string(seed) + " method=" + std::to_string(static_cast<unsigned>(method));
                const auto* core_class = gd::find_class_by_id(CLS_Gd__gd_core__CoreRng);
                const auto* balanced_class = gd::find_class_by_id(CLS_Gd__gd_core__CoreRng__INNER__BalancedRng);
                require(core_class && balanced_class, "DLL RNG classes not registered");
                const auto seed_arg = GdVal::from_int(seed);
                const auto core_value = gd::construct_class(ctx, core_class, &seed_arg, 1);
                require(core_value.kind == GdVal::Kind::Obj && core_value.obj, "DLL CoreRng factory failed");
                auto& core = *static_cast<Gd__gd_core__CoreRng*>(core_value.obj);
                core.f_oracle_trace = GdVal::from_bool(false); core.f__stacktrace = GdVal::from_bool(false);
                auto stream = stage0::RngStream::core_initialized(seed);
                const auto balanced_value = gd::construct_class(ctx, balanced_class, nullptr, 0);
                require(balanced_value.kind == GdVal::Kind::Obj && balanced_value.obj, "DLL BalancedRng factory failed");
                auto& native = *static_cast<NativeBalanced*>(balanced_value.obj);
                auto scalar = stage0::BalancedRng::defaults();
                compare_state(*core.f_rng.rng, stream); compare_balanced(native, scalar);
                finite_balanced_case({&native, &scalar, &core, &stream, BalancedOp::initialize, bias});
                finite_balanced_case({&native, &scalar, &core, &stream, BalancedOp::reset, 0});
                finite_balanced_case({&native, &scalar, &core, &stream, BalancedOp::bias, bias});
                for (unsigned index = 0; index < 8192; ++index) {
                    const double probability = targets[(index * 7u + index / 31u) % std::size(targets)];
                    const double target = method == BalancedOp::percent ? probability * 100.0 : probability;
                    finite_balanced_case({&native, &scalar, &core, &stream, method, target});
                }
                // Preserve native finite edge behavior beyond normalized bounds.
                for (const double target : {-0.0, -1.0, 2.0, 100.0, 150.0, 1'000'000.0})
                    finite_balanced_case({&native, &scalar, &core, &stream, method, target});
                finite_balanced_case({&native, &scalar, &core, &stream, BalancedOp::initialize_null, bias});
                finite_balanced_case({&native, &scalar, &core, &stream, BalancedOp::initialize, bias});
                native.f_balancedness = GdVal::from_float(4.5); scalar.balancedness = 4.5;
                finite_balanced_case({&native, &scalar, &core, &stream, BalancedOp::reset, 0});
            }
}

static void finite_rejection_tests() {
    const uint64_t nonfinite[] = {0x7ff0000000000000ULL, 0xfff0000000000000ULL,
        0x7ff8000000001234ULL, 0xfff8000000004321ULL, 0x7ff0000000001234ULL};
    for (const auto pattern : nonfinite) {
        const double value = std::bit_cast<double>(pattern);
        auto stream = stage0::RngStream::seeded(42); const auto saved_stream = stream;
        auto adapter = stage0::BalancedRng::defaults(); const auto saved_adapter = adapter;
        for (const auto method : {fr::RollMethod::roll, fr::RollMethod::percent, fr::RollMethod::roll1, fr::RollMethod::roll2}) {
            require(fr::roll(adapter, stream, method, value).status == fr::Status::non_finite_argument, "nonfinite roll accepted");
            require(same_stream(stream, saved_stream) && same_adapter(adapter, saved_adapter), "rejected roll mutated state"); ++rejection_checks;
        }
        require(fr::set_bias(adapter, value) == fr::Status::non_finite_argument, "nonfinite bias accepted");
        require(fr::initialize(adapter, &stream, value) == fr::Status::non_finite_argument, "nonfinite init bias accepted");
        require(fr::randf_range(stream, value, 1.0).status == fr::Status::non_finite_argument, "nonfinite from accepted");
        require(fr::randf_range(stream, 0.0, value).status == fr::Status::non_finite_argument, "nonfinite to accepted");
        require(fr::flip(stream, value).status == fr::Status::non_finite_argument, "nonfinite flip accepted");
        require(same_stream(stream, saved_stream) && same_adapter(adapter, saved_adapter), "rejection consumed RNG/mutated adapter");
        rejection_checks += 5;
        for (auto field : {&stage0::BalancedRng::expected_wins, &stage0::BalancedRng::balancedness,
                &stage0::BalancedRng::extra_luck, &stage0::BalancedRng::last_target, &stage0::BalancedRng::accumulated_chance}) {
            auto bad = saved_adapter; bad.*field = value; const auto before = bad;
            require(fr::roll(bad, stream, fr::RollMethod::roll, 0.5).status == fr::Status::invalid_balanced_state, "nonfinite state accepted");
            require(fr::reset(bad) == fr::Status::invalid_balanced_state, "reset hid invalid state");
            require(same_stream(stream, saved_stream) && same_adapter(bad, before), "bad-state rejection mutated state"); rejection_checks += 2;
        }
    }
    auto stream = stage0::RngStream::seeded(42); auto adapter = stage0::BalancedRng::defaults();
    const auto saved_stream = stream; const auto saved_adapter = adapter;
    require(fr::roll(adapter, stream, fr::RollMethod::roll, 1'000'001.0).status == fr::Status::argument_out_of_domain, "oversized finite target accepted");
    require(fr::randf_range(stream, 1'000'001.0, 0).status == fr::Status::argument_out_of_domain, "oversized range accepted");
    require(fr::set_bias(adapter, 1.01) == fr::Status::argument_out_of_domain, "oversized bias accepted");
    require(fr::randi_range(stream, std::numeric_limits<int64_t>::min(), std::numeric_limits<int64_t>::max()).status ==
        fr::Status::argument_out_of_domain, "source-undefined full integer range accepted");
    require(same_stream(stream, saved_stream) && same_adapter(adapter, saved_adapter), "finite rejection mutated state"); rejection_checks += 3;
    ++rejection_checks;
    auto reject_bad_adapter = [&](stage0::BalancedRng bad) {
        const auto before = bad;
        require(fr::roll(bad, stream, fr::RollMethod::roll, 0.5).status == fr::Status::invalid_balanced_state, "finite invalid state accepted");
        require(same_stream(stream, saved_stream) && same_adapter(bad, before), "finite bad-state rejection mutated state");
        ++rejection_checks;
    };
    auto bad = saved_adapter; bad.wins = -1; reject_bad_adapter(bad);
    bad = saved_adapter; bad.wins = fr::wins_limit + 1; reject_bad_adapter(bad);
    for (const double invalid_balance : {0.0, -1.0, 0.0000001, 1'000'001.0}) {
        bad = saved_adapter; bad.balancedness = invalid_balance; reject_bad_adapter(bad);
    }
    for (auto field : {&stage0::BalancedRng::expected_wins, &stage0::BalancedRng::extra_luck,
            &stage0::BalancedRng::accumulated_chance}) {
        bad = saved_adapter; bad.*field = 1'000'001.0; reject_bad_adapter(bad);
    }
    for (const double invalid_target : {-0.01, 1.01}) {
        bad = saved_adapter; bad.last_target = invalid_target; reject_bad_adapter(bad);
    }
    stream.pcg.inc ^= 2u; const auto bad_stream = stream;
    require(fr::roll(adapter, stream, fr::RollMethod::roll, 0.5).status == fr::Status::invalid_stream_state, "inconsistent stream accepted");
    require(fr::randf(stream).status == fr::Status::invalid_stream_state, "invalid stream drew randf");
    require(same_stream(stream, bad_stream) && same_adapter(adapter, saved_adapter), "invalid stream rejection mutated state"); rejection_checks += 2;
}

int main() {
    const unsigned saved_csr = _mm_getcsr();
    struct RestoreFinite { unsigned value; ~RestoreFinite() { _mm_setcsr(value); } } restore{saved_csr};
    std::cout << std::unitbuf;
    try {
        require((saved_csr & ~63u) == 0x1f80u && std::fegetround() == FE_TONEAREST, "finite fixture requires default FP controls");
        print_oracle_module(); gd_sim_init();
        gd::BattleCtx ctx(1u << 16);
        finite_stream_tests(ctx);
        std::cout << "{\"type\":\"finite_rng_progress\",\"stage\":\"stream_complete\",\"checks\":" << checks << "}\n";
        finite_balanced_tests(ctx);
        std::cout << "{\"type\":\"finite_rng_progress\",\"stage\":\"balanced_complete\",\"checks\":" << checks << "}\n";
        finite_rejection_tests();
        std::cout << "{\"type\":\"finite_rng_progress\",\"stage\":\"rejection_complete\",\"checks\":" << rejection_checks << "}\n";
        std::cout << "{\"type\":\"finite_rng_result\",\"passed\":true,\"finite_checks\":" << checks
            << ",\"rejection_checks\":" << rejection_checks
            << ",\"scope\":\"Phase0_finite_business_numbers_default_FP_trace_disabled\""
            << ",\"old_NaN_diagnostic_superseded\":false,\"whole_battle_validated\":false}\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        std::cout << "{\"type\":\"finite_rng_result\",\"passed\":false,\"finite_checks_before_stop\":" << checks << "}\n";
        return 2;
    }
}
