// Ported common source: frozen stage0/startup_runtime.hpp; new layout/rule admission is separately gated.
#pragma once
// Frozen engine_wrapper replay/order bridge and CoreCombat prepare/activate
// prefix. The frame module exclusively owns startBattle's reset/countdown,
// training callbacks, outer activation loops and post-activation timer rebuild.
#include "lifecycle.hpp"
#include "visual_runtime.hpp"
// This existing hash-bound file is a pure <utility> sorting template; it has
// no dynamic simulator types or link dependency. Reuse the actual Godot sorter.
#include "../../versions/1.1.10/native_godot_sort.hpp"
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <memory>
#include <span>
#include <type_traits>
#include <vector>

namespace static_v1::startup {
using battle::BattleState;
using battle::EntityId;
inline constexpr std::size_t max_replay_flickers = 256;
inline constexpr std::size_t max_replay_pending = 4096;
inline constexpr std::size_t max_buff_rows = 22;

enum class Status : std::uint8_t {
    ok, invalid_phase, uncommitted_state, invalid_replay, non_finite,
    replay_capacity, input_capacity, invalid_entity, invalid_order,
    priority_domain, geometry_failure, unplaced_item, host_failure
};
enum class Phase : std::uint8_t { Empty, Installed, Ordered, Prepared, ActivationBegun };
struct ReplayPending { std::int64_t order; double left, first_physics; };
struct ReplayFlicker {
    double position, speed, length, limits[4];
    std::int32_t attachment;
    bool playing, loop;
    std::uint16_t pending_offset, pending_count;
};
struct ReplayBuffRow { std::int32_t side, type, current, permanent; };
// Fully owned, pointer-free input; drivers can build/cache this immutable input,
// but must reconstruct battle state and perform this execution chain each run.
struct ReplayConfig {
    bool present;
    // Optional redundant copy of options.rng_state, authenticated on install.
    bool has_rng_state;
    std::uint64_t rng_state;
    bool has_activation_rng_state;
    std::uint64_t activation_rng_state;
    double idle[2], util_time;
    bool scene_delays, has_flickers, has_buff_state;
    visual::EngineReplay engine;
    ReplayBuffRow buffs[max_buff_rows];
    std::uint16_t buff_count, flicker_count, pending_count;
    ReplayFlicker flickers[max_replay_flickers];
    ReplayPending pending[max_replay_pending];
    ReplayConfig() noexcept : present(false),has_rng_state(false),rng_state(0),
        has_activation_rng_state(false),activation_rng_state(0),idle{0,0},util_time(0),
        scene_delays(false),has_flickers(false),has_buff_state(false),engine{},
        buff_count(0),flicker_count(0),pending_count(0) {}
};

// Host contract (all functions execute immediately and preserve shared state):
//   BattleState& state(); bool startup_ok(); int64_t trigger_priority(EntityId);
//   configure_replay_modes(bool native_frame,bool scene_delays,int label_mode,
//                          double stored_util_time);
//     label_mode==-1 preserves the previous mode. stored_util_time is stored;
//     it must NOT overwrite state.time. CoreItem.checkTriggerCount separately
//     adds this replay offset to time; the host retains it for that consumer.
//   restore_engine_rng(const visual::EngineReplay&, bool activating);
//   reset_critical_shake(); bool prepare_hidden_log(span<const EntityId>);
//   character_prepare(uint8 side); item_prepare(EntityId);
//   restore_replay_visual(const visual::ReplayVisual&);
// Optional common item implementation below additionally uses
//   item_before_prepare(id), item_on_prepare(id), item_after_prepare(id).
// Host.item_prepare may delegate to prepare_common_item; do not execute both
// this helper and a second existing common implementation for the same item.
struct Runtime {
    struct ColdReplayBuffers {
        ReplayConfig replay{};
        visual::ReplayFlicker flicker_views[max_replay_flickers]{};
        visual::ReplayPending pending_views[max_replay_pending]{};
    };
    std::unique_ptr<ColdReplayBuffers> cold;
    // Actual logical order,including partial/duplicate recorded entries.
    // Its owning backing is not a trivially-copyable Runtime snapshot.
    battle::ItemList combined;
    Status error;
    Phase phase;
    EntityId error_entity;
    bool track_hidden_log, preordered;

    bool replay_present() const noexcept { return cold && cold->replay.present; }
    ColdReplayBuffers& ensure_cold() {
        if (!cold) cold = std::make_unique<ColdReplayBuffers>();
        return *cold;
    }
    void reset() noexcept {
        if (cold) cold->replay.present = false;
        combined.clear();error=Status::ok;phase=Phase::Empty;error_entity=battle::kNoEntity;
        track_hidden_log=preordered=false;
    }
    bool good() const noexcept { return error == Status::ok; }
    Status fail(Status status, EntityId entity = battle::kNoEntity) noexcept {
        if (good()) { error = status; error_entity = entity; }
        return error;
    }
    template<class Host> bool check_host(Host& h, EntityId id = battle::kNoEntity) {
        if (!h.startup_ok()) fail(Status::host_failure, id);
        return good();
    }
    std::span<const EntityId> ordered_items() const noexcept { return {combined.values, combined.count}; }

    static Status validate_config(const ReplayConfig& c, const BattleState& b) noexcept {
        if (c.buff_count > max_buff_rows || c.flicker_count > max_replay_flickers || c.pending_count > max_replay_pending)
            return Status::replay_capacity;
        if (c.has_rng_state && (!b.options.has_rng_state || c.rng_state != b.options.rng_state))
            return Status::invalid_replay;
        if (!c.present && (c.has_activation_rng_state || c.engine.present || c.has_flickers ||
                           c.has_buff_state || c.buff_count || c.flicker_count || c.pending_count))
            return Status::invalid_replay;
        if (!std::isfinite(c.util_time) || !std::isfinite(c.idle[0]) || !std::isfinite(c.idle[1]))
            return Status::non_finite;
        if (c.engine.present && (c.engine.prepare_draws >= 8192 || c.engine.activation_draws >= 8192 ||
                                c.engine.label_mode < 0 || c.engine.label_mode > 3))
            return Status::invalid_replay;
        if ((!c.has_flickers && c.flicker_count) || (!c.has_buff_state && c.buff_count))
            return Status::invalid_replay;
        for (std::uint16_t n = 0; n < c.buff_count; ++n) {
            const auto& row = c.buffs[n];
            if (row.side < 0 || row.side > 1 || row.type < 100 || row.type > 110)
                return Status::invalid_replay;
            // Permanent replay is signed32 transport,not a gain operation;
            // retain negative and above-MAX values exactly as the wrapper does.
            // current is retained/authenticated but is NOT restored by 3539's
            // CoreContext.restoreReplayBuffs: only permanentStacks is written.
        }
        for (std::uint16_t n = 0; n < c.flicker_count; ++n) {
            const auto& f = c.flickers[n];
            if (f.attachment < 0 || f.attachment > 2 ||
                std::size_t(f.pending_offset) + f.pending_count > c.pending_count)
                return Status::invalid_replay;
            if (!std::isfinite(f.position) || !std::isfinite(f.speed) || !std::isfinite(f.length))
                return Status::non_finite;
            for (const double limit : f.limits) if (!std::isfinite(limit)) return Status::non_finite;
        }
        for (std::uint16_t n = 0; n < c.pending_count; ++n)
            if (!std::isfinite(c.pending[n].left) || !std::isfinite(c.pending[n].first_physics))
                return Status::non_finite;
        return Status::ok;
    }
    template<class Host> Status install_empty(Host& h) {
        if (!good()) return error;
        auto& b = h.state();
        if (phase != Phase::Empty || b.phase != battle::Phase::AfterAssembly)
            return fail(Status::invalid_phase);
        if (b.schema_version != 1) return fail(Status::uncommitted_state);
        if (cold) cold->replay.present = false;
        if (b.options.has_rng_state) b.rng.core.set_state(b.options.rng_state);
        if (!check_host(h)) return error;
        b.phase = battle::Phase::ReplayInstall;
        phase = Phase::Installed;
        return error;
    }
    template<class Host> Status install_replay(Host& h, const ReplayConfig& config) {
        if (!good()) return error;
        auto& b = h.state();
        if (phase != Phase::Empty || b.phase != battle::Phase::AfterAssembly)
            return fail(Status::invalid_phase);
        if (b.schema_version != 1) return fail(Status::uncommitted_state);
        const auto status = validate_config(config, b);
        if (status != Status::ok) return fail(status);
        if (!config.present) {
            if (cold) cold->replay.present = false;
            if (b.options.has_rng_state) b.rng.core.set_state(b.options.rng_state);
            if (!check_host(h)) return error;
            b.phase = battle::Phase::ReplayInstall;
            phase = Phase::Installed;
            return error;
        }
        auto& replay = ensure_cold().replay;
        replay.present=config.present;replay.has_rng_state=config.has_rng_state;replay.rng_state=config.rng_state;
        replay.has_activation_rng_state=config.has_activation_rng_state;replay.activation_rng_state=config.activation_rng_state;
        replay.idle[0]=config.idle[0];replay.idle[1]=config.idle[1];replay.util_time=config.util_time;
        replay.scene_delays=config.scene_delays;replay.has_flickers=config.has_flickers;replay.has_buff_state=config.has_buff_state;
        replay.engine=config.engine;replay.buff_count=config.buff_count;replay.flicker_count=config.flicker_count;
        replay.pending_count=config.pending_count;
        for(std::uint16_t n=0;n<config.buff_count;++n)replay.buffs[n]=config.buffs[n];
        for(std::uint16_t n=0;n<config.flicker_count;++n)replay.flickers[n]=config.flickers[n];
        for(std::uint16_t n=0;n<config.pending_count;++n)replay.pending[n]=config.pending[n];
        // Ordinary options injection precedes setReplayInitial, even without a
        // ReplayInitial. Assembly deliberately stopped before this source point.
        if (b.options.has_rng_state) b.rng.core.set_state(b.options.rng_state);
        h.configure_replay_modes(replay.engine.present, replay.scene_delays,
                                replay.engine.present ? replay.engine.label_mode : -1,
                                replay.util_time);
        if (!check_host(h)) return error;
        b.phase = battle::Phase::ReplayInstall;
        phase = Phase::Installed;
        return error;
    }

    static void shuffle_math(BattleState& b, battle::ItemList& order) noexcept {
        for (std::int64_t n = static_cast<std::int64_t>(order.count) - 1; n > 0; --n) {
            const auto index = b.rng.math.randi() % static_cast<std::uint32_t>(n + 1);
            const auto old = order[static_cast<std::size_t>(n)];
            order[static_cast<std::size_t>(n)] = order[index]; order[index] = old;
        }
    }
    static void shuffle_core(BattleState& b, battle::ItemList& order) noexcept {
        // CoreRng.shuffle is FORWARD Fisher-Yates, not Array.shuffle's reverse.
        for (std::uint32_t n = 0; n + 1 < order.count; ++n) {
            const auto index = n + b.rng.core.randi() % (order.count - n);
            const auto old = order[n]; order[n] = order[index]; order[index] = old;
        }
    }

    // gd_rt.cpp:1413's actual native priority sorter. Its partition stage is
    // deliberately unstable for >16 entries. Stable insertion merely replaces
    // the final pure-int stable_sort, preserving that partition's equal-key order.
    template<class Host> Status sort_native(Host& h, battle::ItemList& order) {
        const auto count=order.count; // Frozen native GdArr logical length.
        if (count < 2) return error;
        struct Pair { std::int64_t key; EntityId id; };
        std::vector<Pair> pairs;
        try { pairs.resize(count); }
        catch(...) { return fail(Status::input_capacity); }
        for (std::uint32_t n = 0; n < count; ++n) {
            const auto priority = h.trigger_priority(order[n]);
            if (priority == std::numeric_limits<std::int64_t>::min())
                return fail(Status::priority_domain, order[n]);
            pairs[n] = {-priority, order[n]};
        }
        using Index=std::ptrdiff_t;
        const auto adjust_heap = [&](Index first, Index hole, Index length, Pair value) {
            const Index start = hole;
            Index right = 2 * hole + 2;
            while (right < length) {
                const Index child = right - (pairs[first + right].key < pairs[first + right - 1].key ? 1 : 0);
                pairs[first + hole] = pairs[first + child]; hole = child; right = 2 * hole + 2;
            }
            if (right == length) { pairs[first + hole] = pairs[first + right - 1]; hole = right - 1; }
            while (hole > start) {
                const Index parent = (hole - 1) / 2;
                if (pairs[first + parent].key >= value.key) break;
                pairs[first + hole] = pairs[first + parent]; hole = parent;
            }
            pairs[first + hole] = value;
        };
        const auto heap_sort = [&](Index first, Index last) {
            const Index length = last - first;
            for (Index hole = (length - 2) / 2; hole >= 0; --hole) adjust_heap(first,hole,length,pairs[first+hole]);
            for (Index end = last - 1; end > first; --end) {
                const auto value = pairs[end]; pairs[end] = pairs[first]; adjust_heap(first,0,end-first,value);
            }
        };
        const auto partition = [&](auto& self, Index first, Index last, int depth) -> void {
            while (last - first > 16) {
                if (depth == 0) { heap_sort(first,last); return; }
                --depth;
                const auto a = pairs[first].key, b = pairs[(first+last)/2].key, c = pairs[last-1].key;
                const auto pivot = a < b ? (b < c ? b : (a < c ? c : a)) : (a < c ? a : (b < c ? c : b));
                Index lo = first, hi = last;
                while (true) {
                    while (pairs[lo].key < pivot) ++lo;
                    --hi; while (pivot < pairs[hi].key) --hi;
                    if (lo >= hi) break;
                    const auto value = pairs[lo]; pairs[lo] = pairs[hi]; pairs[hi] = value; ++lo;
                }
                self(self,lo,last,depth); last = lo;
            }
        };
        int log = 0;
        for (std::uint32_t n = count; n > 1; n >>= 1) ++log;
        if (count > 16) partition(partition,0,count,log*2);
        for (std::uint32_t n = 1; n < count; ++n) {
            const auto value = pairs[n]; auto at = n;
            while (at && pairs[at-1].key > value.key) { pairs[at] = pairs[at-1]; --at; }
            pairs[at] = value;
        }
        for (std::uint32_t n = 0; n < count; ++n) order[n] = pairs[n].id;
        check_host(h);
        return error;
    }
    template<class Host> Status sort_core(Host& h, battle::ItemList& order) {
        if (order.count < 2) return error;
        struct Comparator {
            Host* host;
            bool operator()(EntityId a, EntityId b) const {
                // Original gd_gt converts both priority Int operands to double.
                return static_cast<double>(host->trigger_priority(a)) >
                       static_cast<double>(host->trigger_priority(b));
            }
        };
        gd::godot36::SortArray<EntityId, Comparator> sorter;
        sorter.compare = {&h}; sorter.sort(order.values, order.count);
        check_host(h);
        return error;
    }

    template<class Host> bool prepare_start(Host& h) {
        if (!good()) return false;
        if (phase != Phase::Installed) { fail(Status::invalid_phase); return false; }
        auto& b = h.state();
        const bool recorded = !b.sides[0].input.activation_order.empty() || !b.sides[1].input.activation_order.empty();
        preordered = recorded || b.options.native_activation_order || b.training_start;
        for (std::uint8_t side = 0; side < 2; ++side) {
            auto& s = b.sides[side];
            s.ordered.clear();
            for (const auto id : s.inventory)
                if (!b.valid_item(id) || b.item(id).side != side) { fail(Status::invalid_entity,id); return false; }
            if (recorded && !s.input.activation_order.empty()) {
                for(const auto index:s.input.activation_order)if(!s.ordered.push(s.inventory[std::size_t(index)])) {
                    fail(Status::input_capacity);return false;
                }
            } else if(!s.ordered.copy_active_from(s.inventory)) {
                fail(Status::input_capacity);return false;
            }
        }
        if (recorded) {
            b.rng.math = RngStream::seeded(b.options.seed); // bind_battle
            for (std::uint8_t side = 0; side < 2; ++side)
                for (std::int64_t n = static_cast<std::int64_t>(b.sides[side].ordered.count) - 1; n > 0; --n)
                    (void)(b.rng.math.randi() % static_cast<std::uint32_t>(n+1));
        } else if (preordered) {
            if (!b.training_start) b.rng.math = RngStream::seeded(b.options.seed);
            for (std::uint8_t side = 0; side < 2; ++side) {
                shuffle_math(b,b.sides[side].ordered); sort_native(h,b.sides[side].ordered);
                if (!good()) return false;
            }
        } else {
            for (std::uint8_t side = 0; side < 2; ++side) {
                shuffle_core(b,b.sides[side].ordered); sort_core(h,b.sides[side].ordered);
                if (!good()) return false;
            }
        }
        if (preordered) b.global_chain_open = true;
        combined.clear();
        for (std::uint8_t side = 0; side < 2; ++side) {
            if(!b.ordered_items[side].copy_active_from(b.sides[side].ordered)) {
                fail(Status::input_capacity);return false;
            }
            for (const auto id : b.sides[side].ordered)if(!combined.push(id)) {
                fail(Status::input_capacity);return false;
            }
        }
        // These are CoreCombat.startBattle points, after all ordering and before
        // training callDelayed registration and prepareItems in the frame module.
        h.restore_engine_rng(replay_present() ? cold->replay.engine : visual::EngineReplay{},false);
        h.reset_critical_shake();
        if (!check_host(h)) return false;
        track_hidden_log = h.prepare_hidden_log(ordered_items());
        if (!check_host(h)) return false;
        b.phase = battle::Phase::Prepare; phase = Phase::Ordered;
        return track_hidden_log;
    }

    template<class Host> Status prepare_common_item(Host& h, EntityId id) {
        if (!good()) return error;
        auto& b = h.state();
        if (!b.valid_item(id)) return fail(Status::invalid_entity,id);
        auto& item = b.item(id);
        if (b.meta(id).is_bag) {
            if (!item.inside_cached) {
                const auto result = battle::items_in_cells(b,item.side,item.occupied,item.inside_items);
                if (!result) return fail(Status::geometry_failure,id);
            }
            item.affected_inside_items.count = 0;
            for (const auto target : item.inside_items)
                if (h.can_apply_inside(id,target) && !item.affected_inside_items.push(target))
                    return fail(Status::input_capacity,id);
            item.inside_cached = true;
        }
        h.item_before_prepare(id); // King/Goobert wrappers, before common base.
        if (!check_host(h,id)) return error;
        item.affected_cached = true;
        item.chance_rng.reset(); item.damage_range_rng.drift = 0.0;
        EntityId gems[8]; std::uint8_t count = 0;
        for (std::uint8_t slot = 0; slot < item.socket_count; ++slot)
            if (item.gems[slot] != battle::kNoEntity) gems[count++] = item.gems[slot];
        for (std::uint8_t n = 0; n < count; ++n) {
            prepare_common_item(h,gems[n]);
            if (!good()) return error;
        }
        h.item_on_prepare(id);
        if (!check_host(h,id)) return error;
        h.item_after_prepare(id); // Food speed is after its base prepare.
        check_host(h,id);
        return error;
    }
    template<class Host> Status prepare_items(Host& h) {
        if (!good()) return error;
        if (phase != Phase::Ordered) return fail(Status::invalid_phase);
        auto& b = h.state();
        // Every top-level object from the static assembly must already be placed.
        // The source's generic missing-context/grid repair is outside this closed
        // input domain and must not silently bypass real placement work.
        for (std::uint32_t n = 0; n < combined.count; ++n)
            if (!b.valid_item(combined[n]) || !b.item(combined[n]).placed)
                return fail(Status::unplaced_item,combined[n]);
        h.character_prepare(0); if (!check_host(h,0)) return error;
        h.character_prepare(1); if (!check_host(h,1)) return error;
        const auto length = combined.count;
        for (std::uint32_t n = 0; n < length; ++n) {
            h.item_prepare(combined[n]);
            if (!check_host(h,combined[n])) return error;
        }
        phase = Phase::Prepared;
        return error;
    }

    template<class Host> Status activate_begin(Host& h) {
        if (!good()) return error;
        if (phase != Phase::Prepared) return fail(Status::invalid_phase);
        auto& b = h.state(); b.phase = battle::Phase::Activate;
        h.restore_engine_rng(replay_present() ? cold->replay.engine : visual::EngineReplay{},true);
        if (!check_host(h)) return error;
        if (replay_present()) {
            const auto& replay = cold->replay;
            auto* flicker_views = cold->flicker_views;
            auto* pending_views = cold->pending_views;
            if (replay.has_buff_state) {
                for (std::uint8_t side = 0; side < 2; ++side)
                    for (std::uint16_t n = 0; n < replay.buff_count; ++n) if (replay.buffs[n].side == side)
                        b.characters[side].buff[replay.buffs[n].type-100].permanent_stacks = replay.buffs[n].permanent;
            }
            if (replay.has_activation_rng_state) b.rng.core.set_state(replay.activation_rng_state);
            for (std::uint16_t n = 0; n < replay.pending_count; ++n)
                pending_views[n] = {replay.pending[n].order,replay.pending[n].left,replay.pending[n].first_physics};
            for (std::uint16_t n = 0; n < replay.flicker_count; ++n) {
                const auto& f = replay.flickers[n]; auto& view = flicker_views[n];
                for (unsigned k = 0; k < 4; ++k) view.limits[k] = f.limits[k];
                view.position = f.position; view.speed = f.speed; view.length = f.length;
                view.playing = f.playing; view.inside_tree = f.attachment != 0;
                view.loop = f.loop; view.opponent = f.attachment == 2;
                view.pending = pending_views + f.pending_offset; view.pending_count = f.pending_count;
            }
            h.restore_replay_visual({true,replay.has_flickers,{replay.idle[0],replay.idle[1]},
                                     flicker_views,replay.flicker_count});
            if (!check_host(h)) return error;
        }
        // combat_started, clocks/fatigue reset, char start, three item passes and
        // timer rebuild are performed once by frame::activate, after this prefix.
        phase = Phase::ActivationBegun;
        return error;
    }
};

static_assert(std::is_trivially_copyable_v<ReplayConfig> && std::is_standard_layout_v<ReplayConfig>);
} // namespace static_v1::startup
