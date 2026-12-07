#pragma once
#include "types.hpp"
#include <array>
#include <cstddef>
#include <limits>
#include <span>

// CoreContext's integer particle ring,not a TimedCall/seconds queue.
// Only nonnegative Int schedules of length <=15 and bounded aggregate counts
// are admitted. Source negative entries/Null/long arrays are explicitly outside
// this interface. Empty/zero arrays retain the unusual phase2 -10/+10 split.
namespace static_v1::particle_draws {
inline constexpr std::size_t ring_size=15;
inline constexpr I64 max_count=1'000'000;
// Prior Mega domain plus at most65533 Lovers,each retaining<=140 draws.
inline constexpr I64 max_aggregate_count=max_count+I64{65533}*I64{140};
inline constexpr std::array<I64,9> mega_schedule{20,10,10,10,10,10,0,10,10};
enum class Status : unsigned char {ok,null_schedule,negative_count,too_long,count_domain,capacity,frame_overflow};
struct State {
    std::array<I64,ring_size> ring{};
    I64 frame=0,pending=0,before_physics=0;
    void reset() noexcept {ring.fill(0);frame=pending=before_physics=0;}
    Status schedule(std::span<const I64> counts,bool nonnull,bool native_frame_rng,bool after_idle) noexcept {
        if(!native_frame_rng)return Status::ok; // Source return precedes all schedule reads.
        if(!nonnull)return Status::null_schedule;
        if(counts.size()>ring_size)return Status::too_long;
        // Reject before mutation. These once-per-emitter checks also make all
        // following signed arithmetic provably bounded;there is no per-draw guard.
        for(const auto count:counts) {
            if(count<0)return Status::negative_count;
            if(count>max_count)return Status::count_domain;
        }
        const I64 extra=after_idle?10:0;
        if(before_physics>max_aggregate_count-extra)return Status::capacity;
        const auto start=static_cast<std::size_t>(frame%I64{ring_size});
        I64 next_pending=pending;
        for(std::size_t i=0;i<counts.size();++i) {
            const I64 count=counts[i]-(i==0?extra:0);
            const I64 next=ring[(start+i)%ring_size]+count;
            if(next < -max_aggregate_count || next > max_aggregate_count)return Status::capacity;
            // pending equals the sum of the15 bounded ring cells,including
            // Source phase2's possible negative first cells. Preflight adds
            // at most15 more bounded entries:well inside I64 even after steps.
            next_pending+=count;
        }
        if(next_pending < -max_aggregate_count || next_pending > max_aggregate_count)return Status::capacity;
        before_physics+=extra;
        for(std::size_t i=0;i<counts.size();++i)
            ring[(start+i)%ring_size]+=counts[i]-(i==0?extra:0);
        pending=next_pending;
        return Status::ok;
    }
    // DrawCount executes count individual actual Math RNG randi transitions.
    // begin is before critical_after_idle=false;step is before it becomes true
    // and before critical shake draws. Neither routine changes that shared flag.
    template<class DrawCount> void begin(DrawCount&& draw) {
        if(before_physics>0) {draw(before_physics);before_physics=0;}
    }
    template<class DrawCount> Status step(DrawCount&& draw) {
        if(pending<=0)return Status::ok; // In particular,freeze frame at pending0.
        if(frame==std::numeric_limits<I64>::max())return Status::frame_overflow;
        const auto index=static_cast<std::size_t>(frame%I64{ring_size});
        const I64 count=ring[index];ring[index]=0;++frame;
        pending-=count;
        if(count>0)draw(count); // Source range(negative/0) performs no draw.
        return Status::ok;
    }
};
static_assert(sizeof(State)==144);
} // namespace static_v1::particle_draws
