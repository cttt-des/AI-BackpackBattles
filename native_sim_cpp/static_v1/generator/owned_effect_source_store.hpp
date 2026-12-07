#pragma once
#include "../runtime/battle_state.hpp"
#include "../runtime/growing_list.hpp"
#include <cstdint>
#include <limits>
#include <type_traits>

namespace static_v1::thor_sources {
// A private identity family, never a DamageId/EntityId or a general SourceRef.
struct Ref {
    std::uint32_t index=std::numeric_limits<std::uint32_t>::max();
    friend constexpr bool operator==(Ref,Ref)=default;
};
inline constexpr Ref null{};
static_assert(std::is_trivially_copyable_v<Ref>);
static_assert(!std::is_convertible_v<Ref,battle::EntityId>);
static_assert(!std::is_convertible_v<Ref,std::int32_t>);

struct Row { battle::DamageSourceState source; battle::EntityId owner; };
struct Store {
    GrowingList<Row> rows;
    std::uint32_t ready_limit=0;
    Store() noexcept=default;
    Store(const Store&)=delete;
    Store& operator=(const Store&)=delete;
    Store(Store&& other) noexcept
        :rows(std::move(other.rows)),ready_limit(std::exchange(other.ready_limit,0)) {}
    Store& operator=(Store&& other) noexcept {
        if(this!=&other) {
            rows=std::move(other.rows);ready_limit=std::exchange(other.ready_limit,0);
        }
        return *this;
    }
    // Called before any generated ready. Reserve does not allocate a logical
    // Source identity; no row is initialized until the original new() executes.
    bool begin_battle(std::uint32_t actual_thors) noexcept {
        reset();
        if(!rows.reserve(actual_thors))return false;
        ready_limit=actual_thors;return true;
    }
    void reset() noexcept {
        for(std::uint32_t n=0;n<rows.count;++n)rows[n]=Row{};
        rows.clear();ready_limit=0;
    }
    Ref create(battle::EntityId owner) noexcept {
        // No growth after ready reservation. Failure is reported to the Host;
        // a stale/wrong construction count cannot silently move borrowed rows.
        if(rows.count>=ready_limit)return null;
        Row row{};row.owner=owner;
        row.source.origin=battle::kNoEntity;
        row.source.flags=63;row.source.accuracy=100.0;
        const Ref ref{rows.count};
        if(!rows.push(row))return null;
        return ref;
    }
    battle::DamageSourceState& assume_valid(Ref ref) noexcept {
        return rows[ref.index].source;
    }
    const battle::DamageSourceState& assume_valid(Ref ref)const noexcept {
        return rows[ref.index].source;
    }
};
inline std::uint32_t count_ready(const battle::BattleState& state) noexcept {
    std::uint32_t count=0;
    for(const auto& side:state.sides)for(const auto& packed:side.input.items) {
        if(packed.storage)continue;
        count+=packed.item_id==469;
        for(std::uint8_t slot=0;slot<packed.n_gems;++slot)count+=packed.gems[slot]==469;
    }
    return count;
}
// Ref indices survive Store moves. No row pointer or Ref survives battle reset.
static_assert(std::is_nothrow_move_constructible_v<Store>);
static_assert(!std::is_copy_constructible_v<Store>);
} // namespace static_v1::thor_sources
