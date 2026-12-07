#include "../runtime/replay_input.hpp"
#include <bit>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <immintrin.h>
#include <limits>
#include <memory>

// Input transport only: no DLL, battle, RNG implementation or Host execution is
// used as an oracle. Layout/order guards are the frozen public wrapper's rules.
// The first two golden rows are existing recorded input, not a simulated result:
// output/_v1110/native_host_rng_phases_new_expand_cpp/fixtures.json
// SHA60807ee2a7fd768dd4696f33cfbebb0ba84fb6a6be21566a906f1f2e4bb96a52
// case run604775_r12_o200195_r12, replay_initial.host_rng_draws.
namespace {
namespace ri = static_v1::replay_input;
namespace startup = static_v1::startup;
unsigned checks = 0;
void check(bool value, const char* reason) {
    ++checks;
    if (!value) {
        std::fprintf(stderr, "replay host input check %u failed: %s\n", checks, reason);
        std::abort();
    }
}
struct Fixture {
    ri::ReplayInitial initial{};
    static_v1::abi::BattleOptions options{};
    ri::ReplayHostDraw raw[3] = {
        {962,1,static_cast<std::uint64_t>(-8929154361627045168LL),
               static_cast<std::uint64_t>(-8724921414233028382LL)},
        {2285,0,7766312962266269005ULL,1046281420242138535ULL},
        // Deliberately invalid trailing storage: count2 must never inspect it.
        {-99,99,0,0}
    };
    ri::Request request;
    std::unique_ptr<startup::ReplayConfig> config = std::make_unique<startup::ReplayConfig>();
    ri::HostDrawTable table;
    Fixture() {
        request.entry=ri::Entry::HostPhases;
        request.initial=&initial;
        request.scene_delays=1;
        request.util_time=123.5;
        request.host_draws=raw;
        request.host_draw_count=2;
    }
    ri::Result convert() { return ri::convert(request,options,*config,&table); }
};

void prefix_bits_and_ownership() {
    Fixture f;
    const auto result=f.convert();
    check(bool(result), "recorded rows convert");
    check(result.modes.host_phases && result.modes.native_clock && result.modes.scene_delays,
          "HostPhases flags preserved");
    check(!result.modes.native_frame_rng, "HostPhases alone does not imply engine RNG mode");
    check(f.table.rows.size()==2 && f.table.view().size()==2, "only actual count copied");
    check(f.table.rows[0].tick==962 && f.table.rows[0].phase==ri::HostPhase::after_tick,
          "phase1 and real combat tick preserved");
    check(f.table.rows[1].tick==2285 && f.table.rows[1].phase==ri::HostPhase::before_idle,
          "phase0 and real combat tick preserved");
    check(f.table.rows[0].before==static_cast<std::uint64_t>(-8929154361627045168LL) &&
          f.table.rows[0].after==static_cast<std::uint64_t>(-8724921414233028382LL),
          "negative JSON seeds transported as unchanged uint64 bits");
    check(f.table.rows[1].before==7766312962266269005ULL &&
          f.table.rows[1].after==1046281420242138535ULL, "positive uint64 state bits");
    f.raw[0]={0,0,0,0};
    check(f.table.rows[0].tick==962 && f.table.rows[0].before!=0, "table owns its prefix");
    f.raw[0]={0,0,0,std::numeric_limits<std::uint64_t>::max()};
    f.request.host_draw_count=1;
    check(bool(f.convert()) && f.table.rows.size()==1, "shrinking reuses output without a stale row");
    check(f.table.rows[0].before==0 && f.table.rows[0].after==std::numeric_limits<std::uint64_t>::max(),
          "input does not rewrite arbitrary PCG words; execution must verify them");
}

void raw_guards_and_atomic_failure() {
    Fixture f;
    f.config->util_time=91.25;
    f.config->pending[startup::max_replay_pending-1]={17,19.5,23.5};
    f.table.rows.push_back({12,ri::HostPhase::before_idle,31,41});
    f.raw[1].phase=2;
    auto result=f.convert();
    check(result.error==ri::Error::host_draw_domain && result.host_draw==1, "unknown phase rejected with row index");
    check(f.config->util_time==91.25 && f.table.rows.size()==1 && f.table.rows[0].before==31,
          "failed conversion leaves both outputs unchanged");
    f.raw[1].phase=0;f.raw[1].tick=961;
    check(f.convert().error==ri::Error::host_draw_domain, "decreasing ticks rejected");
    f.raw[0].tick=-1;
    check(f.convert().error==ri::Error::host_draw_domain, "negative tick rejected");
    f.raw[0].tick=962;f.raw[1].tick=2285;f.raw[0].phase=-1;
    check(f.convert().error==ri::Error::host_draw_domain, "negative phase rejected");
    f.raw[0].phase=1;f.request.host_draw_count=-1;
    check(f.convert().error==ri::Error::negative_count, "negative count rejected before pointer access");
    f.request.host_draw_count=2;f.request.host_draws=nullptr;
    check(f.convert().error==ri::Error::null_host_draws, "nonempty prefix requires pointer");
    f.request.host_draws=f.raw;
    check(ri::convert(f.request,f.options,*f.config).error==ri::Error::unsupported_host_draws,
          "legacy bridge cannot silently drop a nonempty table");
    f.request.entry=ri::Entry::NativeClock;
    check(f.convert().error==ri::Error::unexpected_argument, "rows cannot leak into another replay entry");
    f.request.entry=ri::Entry::HostPhases;
    ri::ReplayEngineRng engine{};engine.prepare_offset=8192;f.request.engine=&engine;
    check(f.convert().error==ri::Error::engine_domain, "later core validation still rejects before output commit");
    check(f.table.rows[0].before==31 && f.config->util_time==91.25, "core failure leaves host output intact");
    f.request.engine=nullptr;
    check(bool(f.convert()), "valid data succeeds after failures");
    check(f.config->pending[startup::max_replay_pending-1].order==17 &&
          f.config->pending[startup::max_replay_pending-1].left==19.5,
          "unused ReplayConfig fixed-array tail untouched");
}

void source_order_and_empty_reset() {
    Fixture f;
    f.raw[0]={4,1,1,2};f.raw[1]={4,0,3,4};
    check(bool(f.convert()), "source header accepts same-tick phase reversal");
    check(f.table.rows[0].phase==ri::HostPhase::after_tick &&
          f.table.rows[1].phase==ri::HostPhase::before_idle,
          "do not sort or repair a schedule that execution will diagnose");
    f.request.host_draw_count=0;f.request.host_draws=nullptr;
    check(bool(f.convert()) && f.table.rows.empty(), "internal empty envelope clears previous actual prefix");
    // This no-op conversion is not public C ABI HostPhases acceptance:
    // engine_wrapper.cpp:1603 and kernel_api.cpp still require count>0.
    f.request.entry=ri::Entry::Plain;f.request.initial=nullptr;
    check(bool(f.convert()) && !f.config->present && f.table.rows.empty(), "plain next call has no stale host input");
}

void fp_classification_and_copy() {
    Fixture f;
    const auto saved=_mm_getcsr();
    const auto selected=(saved & ~0x3fu) | 0x21u;
    _mm_setcsr(selected);
    const auto valid=f.convert();
    const auto after_copy=_mm_getcsr();
    _mm_setcsr(saved);
    check(bool(valid) && after_copy==selected, "host prefix validation/copy adds no FP flags");
    f.initial.player_idle_left=std::bit_cast<double>(std::uint64_t{0x7ff0000000000001ULL});
    _mm_setcsr(selected);
    const auto invalid=f.convert();
    const auto after_nan=_mm_getcsr();
    _mm_setcsr(saved);
    check(invalid.error==ri::Error::non_finite && after_nan==selected,
          "existing nonfinite entrance rejection remains bit-based");
    check(f.table.rows.size()==2 && f.table.rows[0].tick==962,
          "nonfinite replay header does not mutate converted host prefix");
}

void permanent_signed32_transport_and_config() {
    Fixture f;
    ri::PackedReplayBuff rows[]={{0,107,-123,15234},{1,101,123,-1},
        {0,105,17,std::numeric_limits<std::int32_t>::max()},
        {1,106,19,std::numeric_limits<std::int32_t>::min()},
        {0,107,777,7}};
    ri::ReplayBuffState buffs{5,rows};f.request.buffs=&buffs;
    check(bool(f.convert()),"signed32 permanent domain matches public wrapper");
    check(f.config->has_buff_state&&f.config->buff_count==5,"actual buff prefix preserved");
    for(unsigned n=0;n<5;++n) {
        const auto& out=f.config->buffs[n];
        check(out.side==rows[n].side&&out.type==rows[n].type&&
              out.current==rows[n].current&&out.permanent==rows[n].permanent,
              "keep every signed32 value and duplicate row in source order");
    }
    auto battle=std::make_unique<static_v1::battle::BattleState>();
    check(startup::Runtime::validate_config(*f.config,*battle)==startup::Status::ok,
          "install validator accepts the same permanent domain");
    rows[0].side=-1;
    check(f.convert().error==ri::Error::buff_domain,"structural side validation remains");
    check(f.config->buffs[0].permanent==15234,"failed conversion retains prior buff rows");
    f.config->buffs[0].type=99;
    check(startup::Runtime::validate_config(*f.config,*battle)==startup::Status::invalid_replay,
          "install validator still rejects invalid buff type");
    check(static_cast<unsigned>(ri::Error::permanent_domain)==16,
          "retired range error keeps existing error numbering");
}
} // namespace

int main() {
    prefix_bits_and_ownership();
    raw_guards_and_atomic_failure();
    source_order_and_empty_reset();
    fp_classification_and_copy();
    permanent_signed32_transport_and_config();
    std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"replay HostDraw input transport only\","
                "\"native_battles\":0,\"host_execution_validated\":false}\n",checks);
    return 0;
}
