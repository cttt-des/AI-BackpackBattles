#pragma once
#include "../runtime/particle_draws_runtime.hpp"
#include <array>
#include <span>

namespace static_v1::lovers_particles {
inline constexpr std::array<I64,14> fresh{20,10,10,10,10,10,10,10,10,0,10,10,10,10};
inline constexpr std::array<I64,15> visible_restart{10,10,10,10,10,10,10,10,10,10,0,10,10,10,10};
inline constexpr I64 max_items=65533;
inline constexpr I64 remaining_per_actor=140;
inline constexpr I64 source_remaining_bound=max_items*remaining_per_actor;
inline constexpr I64 aggregate_bound=I64{1'000'000}+source_remaining_bound;

// Exact two-constant Context.changeParticleDraws fragment. The SAME existing
// State is shared with MegaClover and existing begin/step/reset. No new queue,
// allocation, per-actor mirror or draw callback is introduced here.
inline void change(particle_draws::State& state,std::span<const I64> schedule,
                   I64 start,I64 phase,I64 direction,bool after_idle) noexcept {
    if(phase==2&&start==state.frame&&after_idle)state.before_physics+=direction*I64{10};
    const I64 age=state.frame-start;
    for(I64 i=age;i<static_cast<I64>(schedule.size());++i){
        // Source start+i is nonnegative in the admitted frame domain. Reduce
        // before addition,as the existing ring does,to avoid new signed UB.
        const auto index=static_cast<std::size_t>((start%I64{15}+i)%I64{15});
        I64 count=schedule[static_cast<std::size_t>(i)];
        if(i==0&&phase==2)count-=10;
        state.ring[index]+=direction*count;
        state.pending+=direction*count;
    }
}
inline I64 restart(particle_draws::State& state,I64 previous_frame,I64 previous_phase,
                   bool visible,bool after_idle) noexcept {
    const I64 redraw_phase=after_idle?2:1;
    const bool pending_redraw=previous_frame==state.frame&&previous_phase==redraw_phase;
    // Frozen gd_ge coerces even Int/Int to Float. Keep this actual conversion
    // live for large frame counters;do not silently replace it by an Int test.
    const volatile F64 previous_as_float=static_cast<F64>(previous_frame);
    if(previous_as_float>=F64{0.0}){
        if(previous_phase==0)change(state,visible_restart,previous_frame,previous_phase,-1,after_idle);
        else change(state,fresh,previous_frame,previous_phase,-1,after_idle);
    }
    if(visible&&!pending_redraw){change(state,visible_restart,state.frame,0,1,after_idle);return 0;}
    change(state,fresh,state.frame,redraw_phase,1,after_idle);return redraw_phase;
}
static_assert(source_remaining_bound==9'174'620&&aggregate_bound==10'174'620);
static_assert(sizeof(particle_draws::State)==144);
} // namespace static_v1::lovers_particles
