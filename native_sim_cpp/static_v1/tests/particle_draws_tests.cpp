#include "../runtime/particle_draws_runtime.hpp"
#include "../runtime/rng.hpp"
#include "../generator/typed_arrays.hpp"
#include <cstdio>
#include <stdexcept>
#include <vector>
#include <xmmintrin.h>
using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool x,const char* why) {++checks;if(!x)throw std::runtime_error(why);}
bool rng_equal(const RngStream& a,const RngStream& b) {
    return a.pcg.state==b.pcg.state&&a.pcg.inc==b.pcg.inc&&a.current_seed==b.current_seed&&
           a.inc==b.inc&&a.randomized_flag==b.randomized_flag;
}
// Direct Source reference:lazy vector,absolute start arithmetic and the actual
// schedule/change/step order. Candidate uses its fixed array/preflight path.
struct Reference {
    std::vector<I64> ring;I64 frame=0,pending=0,before=0;
    void reset() {ring.clear();frame=pending=before=0;}
    void schedule(std::span<const I64> schedule,bool enabled,bool after) {
        if(!enabled)return;
        if(ring.empty())ring.resize(15,0);
        const I64 phase=after?2:1,start=frame;
        if(phase==2&&start==frame&&after)before+=10;
        for(I64 i=frame-start;i<I64(schedule.size());++i) {
            I64 count=schedule[std::size_t(i)];if(i==0&&phase==2)count-=10;
            ring[std::size_t((start+i)%I64(ring.size()))]+=count;pending+=count;
        }
    }
    template<class Draw> void begin(Draw&& draw) {if(before>0) {draw(before);before=0;}}
    template<class Draw> void step(Draw&& draw) {
        if(pending<=0)return;
        const auto n=std::size_t(frame%I64(ring.size()));const I64 count=ring[n];
        ring[n]=0;++frame;pending-=count;if(count>0)draw(count);
    }
};
struct Pair {
    particle_draws::State candidate;
    Reference reference;
    RngStream math=RngStream::seeded(12345,799),ref_math=math,core=RngStream::seeded(998),initial_core=core;
    std::vector<std::uint32_t> words,ref_words;
    void compare() {
        check(candidate.frame==reference.frame&&candidate.pending==reference.pending&&candidate.before_physics==reference.before,"Source integer state");
        for(std::size_t i=0;i<15;++i)check(candidate.ring[i]==(reference.ring.empty()?0:reference.ring[i]),"Source ring cells");
        check(rng_equal(math,ref_math),"full actual RngStream Math identity/state");
        check(rng_equal(core,initial_core),"Core stream untouched");check(words==ref_words,"individual actual Math words preserve order");
    }
    void draw(I64 count) {for(I64 i=0;i<count;++i)words.push_back(math.randi());}
    void ref_draw(I64 count) {for(I64 i=0;i<count;++i)ref_words.push_back(ref_math.randi());}
    void schedule(std::span<const I64> values,bool enabled=true,bool after=false) {
        reference.schedule(values,enabled,after);
        check(candidate.schedule(values,true,enabled,after)==particle_draws::Status::ok,"schedule accepted");compare();
    }
    void begin() {reference.begin([&](I64 n){ref_draw(n);});candidate.begin([&](I64 n){draw(n);});compare();}
    void step() {reference.step([&](I64 n){ref_draw(n);});check(candidate.step([&](I64 n){draw(n);})==particle_draws::Status::ok,"step accepted");compare();}
    void reset() {reference.reset();candidate.reset();compare();}
};
void phases_and_overlap() {
    Pair phase1;phase1.schedule(particle_draws::mega_schedule);check(phase1.words.empty(),"schedule does not draw");
    constexpr I64 expected[]={20,10,10,10,10,10,0,10,10};
    for(auto n:expected) {auto before=phase1.words.size();phase1.begin();phase1.step();check(phase1.words.size()-before==std::size_t(n),"phase1 exact per-frame draws including zero slot");}
    check(phase1.words.size()==90&&phase1.candidate.frame==9,"full emitter90 original draws");
    for(int i=0;i<20;++i)phase1.step();check(phase1.candidate.frame==9,"pending0 freezes particle frame");
    Pair phase2;phase2.schedule(particle_draws::mega_schedule,true,true);phase2.begin();check(phase2.words.size()==10,"afteridle draws10 before next physics");
    phase2.step();check(phase2.words.size()==20,"afteridle first idle draws10");
    for(int i=0;i<8;++i){phase2.begin();phase2.step();}check(phase2.words.size()==90,"afteridle total preserved");
    // Repeat across ring wrap;mix phase1 and phase2 arrivals and idle gaps.
    Pair mixed;
    for(int round=0;round<10;++round) {
        mixed.schedule(particle_draws::mega_schedule,true,(round%2)==0);
        mixed.begin();mixed.step();mixed.schedule(particle_draws::mega_schedule,true,true);
        for(int i=0;i<11;++i){mixed.begin();mixed.step();}
    }
    check(mixed.candidate.frame>15&&mixed.words.size()==1800,"overlap wraps and drains twice per round");
    mixed.schedule(particle_draws::mega_schedule);mixed.step();mixed.reset();
    const auto before=mixed.words.size();mixed.begin();mixed.step();check(mixed.words.size()==before,"prepare reset cancels pending particles");
    mixed.schedule(particle_draws::mega_schedule);mixed.math.set_seed(222);mixed.ref_math.set_seed(222);
    mixed.step(); // activation restores Math state but does not reset schedule.
}
void empty_zero_and_rejection() {
    Pair empty;empty.schedule({},true,true);empty.begin();empty.step();
    check(empty.words.size()==10&&empty.candidate.frame==0,"empty phase2 beforePhysics10 and no step");
    Pair zero;const std::array<I64,2> values{0,20};zero.schedule(values,true,true);zero.begin();zero.step();zero.step();
    check(zero.words.size()==30&&zero.candidate.frame==2,"negative internal first count is not clamped");
    Pair debt;const std::array<I64,1> single_zero{0};debt.schedule(single_zero,true,true);
    debt.begin();debt.step();check(debt.candidate.pending==-10&&debt.candidate.frame==0,"negative pending freezes without clamping");
    debt.schedule(particle_draws::mega_schedule,true,true);debt.begin();debt.step();
    check(debt.candidate.pending==70&&debt.candidate.frame==1,"later schedule resumes exact negative-pending ring debt");
    Pair off;off.schedule(particle_draws::mega_schedule,false,true);off.begin();off.step();check(off.words.empty(),"native_frame_rng false unchanged");
    particle_draws::State s;const std::array<I64,1> negative{-1},large{particle_draws::max_count+1};
    const std::array<I64,16> long_values{};
    check(s.schedule({},false,false,true)==particle_draws::Status::ok,"modefalse returns before Null validation");
    check(s.schedule({},false,true,true)==particle_draws::Status::null_schedule,"Null explicitly outside domain");
    check(s.schedule(negative,true,true,false)==particle_draws::Status::negative_count,"negative explicitly outside domain");
    check(s.schedule(large,true,true,false)==particle_draws::Status::count_domain,"bounded entry domain");
    check(s.schedule(long_values,true,true,false)==particle_draws::Status::too_long,"long array explicitly outside domain");
    check(s.frame==0&&s.pending==0&&s.before_physics==0,"rejection atomic before state mutation");
    const std::array<I64,1> max{particle_draws::max_count};check(s.schedule(max,true,true,false)==particle_draws::Status::ok,"capacity exact boundary");
    check(s.schedule(max,true,true,false)==particle_draws::Status::capacity&&s.pending==particle_draws::max_count,"aggregate capacity rejection atomic");
    s.frame=std::numeric_limits<I64>::max();const auto pending=s.pending;
    check(s.step([](I64){throw std::runtime_error("overflow drew");})==particle_draws::Status::frame_overflow&&s.pending==pending,"frame overflow rejected before mutation/draw");
}
void particle_then_critical() {
    Pair pair;pair.schedule(particle_draws::mega_schedule,true,true);
    pair.begin();pair.step(); // same existing Math stream,then a critical draw.
    pair.ref_words.push_back(pair.ref_math.randi());pair.words.push_back(pair.math.randi());pair.compare();
    pair.schedule(particle_draws::mega_schedule,true,false);pair.step();
}
// Thin endpoint fixture:real array Store/real RngStream;the reused existing
// visual math_draws endpoint is mocked here,not claimed as native-frame proof.
struct ContextRef {};
struct AtomHost {
    enum class Domain {unsupported};
    struct {RngStreams rng;} s;
    struct Visual {
        bool native_frame_rng=true,critical_after_idle=true,retain_rng=true;
        template<class S> int math_draws(S& s,I64 count) {
            if(retain_rng)for(I64 i=0;i<count;++i)(void)s.rng.math.randi();
            return 0;
        }
    } visuals;
    arrays::Store<I64> generated_int_arrays;
    AtomHost() {s.rng.math=RngStream::seeded(12345);s.rng.core=RngStream::seeded(998);}
    void stop(Domain,unsigned) {throw std::runtime_error("atom domain rejected");}
    template<class T>T rule_array_value(arrays::Result<T> result) {check(bool(result),"actual Array store endpoint");return result.value;}
    void checked_visual(int status) {check(status==0,"visual draw endpoint");}
#include "../generator/particle_draws_atoms.inc"
};
void ordinary_array_atom() {
    AtomHost h;h.rule_particle_reset();const auto first=h.rule_context_mega_particle_schedule({});
    const auto second=h.rule_context_mega_particle_schedule({});
    check(first.same_storage(second)&&h.generated_int_arrays.active_arrays()==1,"constant reads retain alias with one ordinary array allocation");
    check(first.node->length==9,"actual nine literal elements");
    for(std::size_t i=0;i<9;++i)check(first.node->slots[i]==particle_draws::mega_schedule[i],"constant Source order");
    auto expected=h.s.rng.math;const auto core=h.s.rng.core;
    h.rule_schedule_particle_draws({},first);h.rule_particle_begin();
    for(int i=0;i<10;++i)(void)expected.randi();
    check(rng_equal(h.s.rng.math,expected)&&rng_equal(h.s.rng.core,core),"atom uses Math stream only at begin");
    h.rule_particle_step();for(int i=0;i<10;++i)(void)expected.randi();
    check(rng_equal(h.s.rng.math,expected),"atom first step draws remaining10");
    h.generated_int_arrays.reset();h.rule_particle_reset();
    check(h.particle_mega_literal.is_null()&&h.particle_draw_state.pending==0,"prepare reset clears arena alias and pending state");
    check(!h.rule_context_mega_particle_schedule({}).is_null()&&h.generated_int_arrays.active_arrays()==1,"fresh battle recreates one ordinary literal");
    h.visuals.native_frame_rng=false;h.rule_schedule_particle_draws({},{});
    h.visuals.native_frame_rng=true;bool failed=false;
    try {h.rule_schedule_particle_draws({},{});}catch(const std::runtime_error&){failed=true;}
    check(failed,"Null admitted only by native_frame_rng=false early return");
    h.rule_particle_reset();h.visuals.retain_rng=false;const auto saved=h.s.rng.math;
    h.rule_schedule_particle_draws({},h.rule_context_mega_particle_schedule({}));h.rule_particle_begin();h.rule_particle_step();
    check(rng_equal(h.s.rng.math,saved)&&h.particle_draw_state.frame==1,"suppressed existing RNG policy still advances particle state");
}
}
int main() {
    const unsigned saved=_mm_getcsr();
    try {
        for(unsigned rounding=0;rounding<4;++rounding)for(unsigned ftz=0;ftz<2;++ftz)for(unsigned daz=0;daz<2;++daz) {
            const unsigned mode=(saved&~0xe040u)|(rounding<<13u)|(ftz<<15u)|(daz<<6u);
            _mm_setcsr(mode);phases_and_overlap();empty_zero_and_rejection();particle_then_critical();ordinary_array_atom();
            check(_mm_getcsr()==mode,"integer particle scheduler preserves full MXCSR in16 modes");
        }
        _mm_setcsr(saved);std::printf("{\"passed\":true,\"checks\":%u,\"modes\":16,\"scope\":\"real Source ring reference and full Math state;mock visual endpoint,not battle acceptance\"}\n",checks);return 0;
    } catch(const std::exception& e) {_mm_setcsr(saved);std::fprintf(stderr,"particle_draws: %s\n",e.what());return 1;}
}
