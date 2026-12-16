#pragma once
#include "runtime/abi.hpp"
#include "runtime/des_cache_key.hpp"
#include "runtime/compact_events.hpp"
#include "runtime/input_view.hpp"
#include "runtime/replay_input.hpp"
#include <cstdint>
#include <memory>
#include <string>
#include <vector>

namespace static_v1 {
namespace battle {
struct BattleState;
}
namespace kernel_runner {

using Writer = compact_events::Writer<>;

struct DebugRow {
    std::string line;
    std::int32_t item_status = 0, gem_status = 0;
    const char* identifier = nullptr;
    const char* gem = nullptr;
    const char* host = nullptr;
    std::int32_t cell[3]{}, coordinates[4]{};
};

struct HostRunArgs {
    const input::SceneView* scene = nullptr;
    const abi::BattleOptions* options = nullptr;
    abi::BattleResult* output = nullptr;
    const replay_input::Request* request = nullptr;
    replay_input::HostDrawTable* host_draws = nullptr;
    std::unique_ptr<Writer>* log = nullptr;
    std::vector<DebugRow>* debug_rows = nullptr;
    const events::EventStore** events_ptr = nullptr;
    std::uint64_t* des_dispatches = nullptr;
    std::uint64_t* des_refreshes = nullptr;
    std::uint64_t* batch_log_digest = nullptr;
    std::uint64_t* batch_log_bytes = nullptr;
    std::uint64_t* batch_log_events = nullptr;
    bool* encoded = nullptr;
    bool* complete = nullptr;
    bool* has_state = nullptr;
    std::int32_t* last_error = nullptr;
    void** snapshot_slot = nullptr;
    void** snapshot_cache = nullptr;
    const des_snapshot_detail::Lookup* lookup = nullptr;
    const des_snapshot_detail::PairExtent* prepared = nullptr;
    bool skip_seed_restore = false;
    unsigned grid_options = 0;
    bool generated_backend = false;
    bool training = false;
    int mode = 0;
    bool emit_events = false;
    bool require_natural = false;
    bool debug_events_requested = false;
    bool debug_origins_requested = false;
    bool record_logged = true;
    std::int32_t unsupported_numeric_domain = -105;
};

#ifdef STATIC_V1_EXTERN_TEMPLATES
int run_strict_a(void*& slot, battle::BattleState& state, HostRunArgs& args);
int run_des_b1(void*& slot, battle::BattleState& state, HostRunArgs& args);
void destroy_strict_a(void* slot) noexcept;
void destroy_des_b1(void* slot) noexcept;
void destroy_des_snapshot(void* slot) noexcept;
bool match_des_snapshot(const void* slot, const abi::PackedSide* player, const abi::PackedSide* opponent) noexcept;
void destroy_des_snapshot_cache(void* slot) noexcept;
bool match_des_snapshot_cache(const void* slot, const abi::PackedSide* player, const abi::PackedSide* opponent) noexcept;
#endif

} // namespace kernel_runner
} // namespace static_v1
