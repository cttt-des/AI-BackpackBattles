// Particle fragment only. Uses the existing real State and Math RNG;ordinary
// Lovers fields/stealLife/regeneration/activation and whole leaves are outside.
#include "../generator/lovers_source_types.hpp"
#include "../runtime/rng.hpp"
#include "../runtime/visual_runtime.hpp"
#include "../generator/context_ref.hpp"
#include "../generator/typed_arrays.hpp"
#include "../../versions/1.1.10/gd_rt.hpp"
#include <array>
#include <cstdio>
#include <cstring>
#include <memory>
#include <stdexcept>
#include <vector>
#include <xmmintrin.h>
using namespace static_v1;
// Only real numeric gd_ge is used. Non-numeric fallback is an explicit
// exterior rejection port,not a replacement for the numeric Source helper.
namespace gd {bool gd_le_slow(const GdVal&,const GdVal&){throw std::runtime_error("nonnumeric ge outside component domain");}}
namespace {
unsigned checks=0;
void check(bool value,const char* message){++checks;if(!value)throw std::runtime_error(message);}
struct ChunkHost {
    enum class Domain{unsupported};
    battle::BattleState s;
    visual::Runtime visuals;
    arrays::Store<I64> generated_int_arrays;
    ChunkHost(){visuals.initialize(true,false);s.rng.core=RngStream::seeded(51);s.rng.math=RngStream::seeded(79);}
    void checked_visual(visual::Status status){if(status!=visual::Status::ok)throw std::runtime_error("real visual Math draw rejected");}
    void stop(Domain,int){throw std::runtime_error("real particle status rejected");}
    template<class V>V rule_array_value(arrays::Result<V> value){if(!value)throw std::runtime_error("actual IntArray creation failed");return value.value;}
    // Actual installed Runtime code,not a math_draws or callback spy.
#include "../generator/particle_draws_atoms.inc"
#include "../generator/lovers_source_atoms.inc"
};
bool rng_equal(const RngStream& a,const RngStream& b){return a.pcg.state==b.pcg.state&&a.pcg.inc==b.pcg.inc&&a.current_seed==b.current_seed&&a.inc==b.inc&&a.randomized_flag==b.randomized_flag;}
void direct_source_draws(RngStream& stream,I64 count){for(I64 i=0;i<count;++i)(void)stream.randi();}
struct Ref {
    std::vector<I64> ring=std::vector<I64>(15,0);
    I64 frame=0,pending=0,before=0;
    void change(std::span<const I64> values,I64 start,I64 phase,I64 direction,bool after){
        if(phase==2&&start==frame&&after)before+=direction*10;
        for(I64 i=frame-start;i<static_cast<I64>(values.size());++i){
            I64 count=values[static_cast<std::size_t>(i)];if(i==0&&phase==2)count-=10;
            ring[static_cast<std::size_t>((start+i)%15)]+=direction*count;pending+=direction*count;
        }
    }
    I64 restart(I64 previous,I64 phase,bool visible,bool after){
        const I64 redraw=after?2:1;const bool pending_redraw=previous==frame&&phase==redraw;
        // Actual frozen ordinary gd_ge with observable Bool branch result.
        if(gd::gd_ge(gd::GdVal::from_int(previous),gd::GdVal::from_int(0))){
            if(phase==0)change(lovers_particles::visible_restart,previous,phase,-1,after);
            else change(lovers_particles::fresh,previous,phase,-1,after);
        }
        if(visible&&!pending_redraw){change(lovers_particles::visible_restart,frame,0,1,after);return 0;}
        change(lovers_particles::fresh,frame,redraw,1,after);return redraw;
    }
    template<class Draw>void begin(Draw&& draw){if(before>0){draw(before);before=0;}}
    template<class Draw>void step(Draw&& draw){if(pending<=0)return;const auto index=static_cast<std::size_t>(frame%15);const auto count=ring[index];ring[index]=0;++frame;pending-=count;if(count>0)draw(count);}
};
void same(const particle_draws::State& actual,const Ref& reference){
    check(actual.frame==reference.frame&&actual.pending==reference.pending&&actual.before_physics==reference.before,"same shared frame/pending/phase carry");
    for(std::size_t n=0;n<15;++n)check(actual.ring[n]==reference.ring[n],"same15 ring cells after cancellation/restart/Mega coexistence");
}
void draws(RngStream& rng,I64 count,std::vector<I64>& trace){trace.push_back(count);for(I64 n=0;n<count;++n)(void)rng.randi();}
void scenario(unsigned mode,unsigned sticky){
    particle_draws::State actual;Ref reference;
    RngStream ar=RngStream::seeded(73),rr=ar;std::vector<I64> at,rt;
    const unsigned initial=0x1f80u|((mode&3u)<<13)|((mode&4u)?0x8000u:0u)|((mode&8u)?0x40u:0u)|sticky;
    I64 previous=-1,phase=0;bool after=true;
    for(unsigned pass=0;pass<36;++pass){
        // Original same-frame Joker repeats,visible restart,cross-phase redraw,
        // age beyond the14/15 schedule and naturally frozen empty frame.
        if(pass%3==0||pass<2){
            const bool visible=pass>0&&pass<28;
            _mm_setcsr(initial);const I64 ap=lovers_particles::restart(actual,previous,phase,visible,after);const auto acsr=_mm_getcsr();
            _mm_setcsr(initial);const I64 rp=reference.restart(previous,phase,visible,after);const auto rcsr=_mm_getcsr();
            check(ap==rp&&acsr==rcsr,"restart return Int phase/fullCSR matches Source scalar reference");previous=actual.frame;phase=ap;same(actual,reference);
            if(pass==0){
                const auto before=actual.pending;const auto carry=actual.before_physics;
                const auto again=lovers_particles::restart(actual,previous,phase,true,after);const auto again_ref=reference.restart(previous,phase,true,after);
                check(again==again_ref&&actual.pending==before&&actual.before_physics==carry,"same-frame pending redraw cancels and readds;no duplicate schedule");phase=again;same(actual,reference);
            }
        }
        if(pass==1||pass==7){
            check(actual.schedule(particle_draws::mega_schedule,true,true,after)==particle_draws::Status::ok,"actual existing Mega scheduling");
            reference.change(particle_draws::mega_schedule,reference.frame,after?2:1,1,after);same(actual,reference);
        }
        actual.begin([&](I64 n){draws(ar,n,at);});reference.begin([&](I64 n){draws(rr,n,rt);});after=false;same(actual,reference);
        if(pass==2){
            const auto p=lovers_particles::restart(actual,previous,phase,true,after);const auto q=reference.restart(previous,phase,true,after);check(p==q&&p==0,"visible cross-phase restart uses phase0 after carry already drawn");previous=actual.frame;phase=p;same(actual,reference);
        }
        check(actual.step([&](I64 n){draws(ar,n,at);})==particle_draws::Status::ok,"actual existing step");reference.step([&](I64 n){draws(rr,n,rt);});after=true;same(actual,reference);
    }
    check(at==rt&&std::memcmp(&ar,&rr,sizeof(ar))==0,"actual Math RNG draw trace/state matches independent schedule reference");
    actual.reset();check(actual.pending==0&&actual.frame==0&&actual.before_physics==0,"battle reset reuses actual existing State");for(auto cell:actual.ring)check(cell==0,"reset clears all ring contributions");
}
void aggregate_and_frame_boundaries(){
    static_assert(sizeof(particle_draws::State)==144);
    static_assert(particle_draws::max_aggregate_count==lovers_particles::aggregate_bound);
    particle_draws::State s;
    for(I64 item=0;item<65533;++item)(void)lovers_particles::restart(s,-1,0,false,true);
    check(s.pending+s.before_physics==9'174'620&&s.before_physics==655330,"65533 independent Lovers:one remaining140 each,phase carry is not extra work");
    check(s.schedule(particle_draws::mega_schedule,true,true,true)==particle_draws::Status::ok,"new validLovers occupancy does not consume old Mega1M domain");
    check(s.pending+s.before_physics==9'174'710,"existing Mega sum90 composes with allLovers in shared ring");
    const auto old=s;const std::array<I64,1> too_large{particle_draws::max_count+1};
    check(s.schedule(too_large,true,true,true)==particle_draws::Status::count_domain,"old per-request guard unchanged");
    check(s.pending==old.pending&&s.ring==old.ring&&s.before_physics==old.before_physics,"old preflight rejection remains atomic");
    const auto saved=_mm_getcsr();
    // Packed max_ticks is Int32;frame starts0 and the only step increments once
    // per bounded driver tick. No replay setter injects this private counter.
    // These are legal counter-domain endpoints,not observed billion-tick cases.
    for(I64 previous:{I64{-1},I64{0},I64{1},I64{2147483632},I64{2147483646},I64{2147483647}}){
        for(unsigned mode=0;mode<16;++mode){
            particle_draws::State actual;Ref reference;const I64 frame=previous<0?0:previous;actual.frame=frame;reference.frame=frame;
            if(previous>=0){(void)lovers_particles::restart(actual,-1,0,false,false);(void)reference.restart(-1,0,false,false);}
            volatile I64 runtime_previous=previous;
            const unsigned initial=0x1f80u|((mode&3u)<<13)|((mode&4u)?0x8000u:0u)|((mode&8u)?0x40u:0u)|0x20u;
            _mm_setcsr(initial);const auto ap=lovers_particles::restart(actual,runtime_previous,1,true,false);const auto acsr=_mm_getcsr();
            _mm_setcsr(initial);const auto rp=reference.restart(runtime_previous,1,true,false);const auto rcsr=_mm_getcsr();
            check(ap==rp&&acsr==rcsr&&acsr==initial,"actual Int32 frame-domain ge reference preserves full16CSR/sticky");same(actual,reference);
        }
    }
    _mm_setcsr(saved);
}
void actual_particle_atoms_chunk_pipeline(){
    auto host=std::make_unique<ChunkHost>();const auto seed=RngStream::seeded(79);const auto core=host->s.rng.core;
    // Preserve the PUBLIC guard. Only authenticated particle callbacks compose
    // requests;no change to visual::Runtime::math_draws itself is acceptable.
    check(host->visuals.math_draws(host->s,visual::max_shakes+1)==visual::Status::outside_domain,"public visual1M guard unchanged");
    check(rng_equal(host->s.rng.math,seed),"public oversized request rejects before draw");
    host->visuals.initialize(true,false);
    for(I64 count:{I64{-1},I64{0},I64{1},visual::max_shakes-1,visual::max_shakes,visual::max_shakes+1,visual::max_shakes*2+17}){
        host->s.rng.math=seed;auto reference=seed;
        host->rule_particle_math_draws(count);direct_source_draws(reference,count);
        check(host->visuals.good()&&rng_equal(host->s.rng.math,reference),"private chunk count boundary matches original individual Math.randi transitions");
    }
    const auto saved=_mm_getcsr();
    for(unsigned mode=0;mode<16;++mode)for(unsigned sticky:{0u,5u,0x20u}){
        const unsigned initial=0x1f80u|((mode&3u)<<13)|((mode&4u)?0x8000u:0u)|((mode&8u)?0x40u:0u)|sticky;
        host->s.rng.math=seed;auto reference=seed;
        _mm_setcsr(initial);host->rule_particle_math_draws(visual::max_shakes+1);const auto actual_csr=_mm_getcsr();
        _mm_setcsr(initial);direct_source_draws(reference,visual::max_shakes+1);const auto reference_csr=_mm_getcsr();
        check(actual_csr==reference_csr&&actual_csr==initial&&rng_equal(host->s.rng.math,reference),"actual particle chunk path full independent16CSR/sticky and complete fixed Math RNG state");
        check(rng_equal(host->s.rng.core,core),"particle chunks do not touch Core RNG");
    }
    _mm_setcsr(saved);
    // begin port's oversized carry is a synthetic transport boundary,not a
    // claimed realCABI carry witness (actual actor union carry<=655330).
    host->rule_particle_reset();host->s.rng.math=seed;auto reference=seed;
    host->particle_draw_state.before_physics=visual::max_shakes+7;
    host->rule_particle_begin();direct_source_draws(reference,visual::max_shakes+7);
    check(host->particle_draw_state.before_physics==0&&rng_equal(host->s.rng.math,reference),"actual begin callback delegates chunk helper and clears carry after all real draws");
    // A genuine fixed-schedule mixed pool:65532 Lovers plus oneMega,shared65533
    // actor bound. Its first idle cell exceeds1M without invented schedules.
    host->rule_particle_reset();host->visuals.critical_after_idle=false;host->s.rng.math=seed;reference=seed;
    for(I64 actor=0;actor<65532;++actor)(void)host->rule_lovers_restart(ContextRef{},-1,0,false);
    const auto mega=host->rule_context_mega_particle_schedule(ContextRef{});
    host->rule_schedule_particle_draws(ContextRef{},mega);
    const auto first=host->particle_draw_state.ring[0],pending=host->particle_draw_state.pending;
    check(first==1'310'660&&first>visual::max_shakes&&pending==65532*I64{140}+I64{90},"actual shared schedule mixedSource boundary contains Mega90,not100");
    host->rule_particle_step();direct_source_draws(reference,first);
    check(host->particle_draw_state.frame==1&&host->particle_draw_state.ring[0]==0&&host->particle_draw_state.pending==pending-first&&rng_equal(host->s.rng.math,reference),"actual step callback chunks1M+ while retaining Source frame/pending/draw order");
}
}
int main(){try{const auto saved=_mm_getcsr();for(unsigned mode=0;mode<16;++mode)for(unsigned sticky:{0u,5u,0x20u})scenario(mode,sticky);aggregate_and_frame_boundaries();actual_particle_atoms_chunk_pipeline();_mm_setcsr(saved);
    std::printf("{\"passed\":true,\"checks\":%u,\"mxcsr_modes\":16,\"scope\":\"Lovers fixed particle glue plus actual existing State/Math RNG;not whole leaf or ordinary heal/damage business\"}\n",checks);return 0;
}catch(const std::exception& error){std::fprintf(stderr,"%s\n",error.what());return 1;}}
