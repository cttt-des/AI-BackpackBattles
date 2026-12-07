#include "../runtime/frame_runtime.hpp"
#include "../runtime/numeric.hpp"
#include "../generator/combat_service_ref.hpp"
#include <bit>
#include <cstdio>
#include <stdexcept>
using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool ok,const char* message) {++checks;if(!ok)throw std::runtime_error(message);}
struct Host {
    frame::FrameState frames;
    struct State {double fatigue_counter=0.0;} s;
    unsigned starts=0;
    frame::FrameState& frame_state() {return frames;}
    State& state() {return s;}
    void frame_fail(frame::Error) {throw std::runtime_error("unexpected frame failure");}
    void fatigue_animation(frame::FatigueAnimation kind) {
        check(kind==frame::FatigueAnimation::Start,"actual start animation endpoint");++starts;
    }
#include "../generator/combat_service_atoms.inc"
};
}
int main() {
    try {
        Host h;CombatServiceRef service;
        check(!h.rule_combat_has_fatigue(service),"initial counter zero is false");
        h.frames.fatigue_started=true;
        check(!h.rule_combat_has_fatigue(service),"started flag does not imply positive counter");
        h.frames.fatigue_counter=1;
        check(h.rule_combat_has_fatigue(service),"first damage counter is true");
        h.frames.fatigue_counter=0;h.frames.fatigue_started=false;h.frames.fatigue_next=10.125;
        h.rule_combat_advance_time(service,2.25);
        check(h.frames.time_advance==2.25&&h.frames.fatigue_next==7.875&&h.starts==0,"before-boundary advance retains real F32 timer path");
        h.rule_combat_advance_time(service,7.875);
        check(h.starts==1&&h.frames.fatigue_started&&h.frames.fatigue_next==3.0,"equality starts fatigue and replaces timer by start delay");
        check(h.frames.fatigue_counter==0&&h.s.fatigue_counter==0&&!h.rule_combat_has_fatigue(service),"start resets both counters and query remains false");
        h.rule_combat_advance_time(service,1.0);
        check(h.starts==2&&h.frames.fatigue_next==3.0&&h.frames.time_advance==11.125,"already-started Source calls start again on positive advance");
        h.rule_combat_advance_time(service,-0.25);
        check(h.starts==2&&h.frames.fatigue_next==0.25&&h.frames.time_advance==10.875,"negative amount follows actual new_time positive branch");
        Host precision;precision.frames.fatigue_next=1.0000001;
        precision.rule_combat_advance_time(service,0.1);
        const F64 expected=F64(F32(F64(F32(1.0000001))-0.1));
        check(std::bit_cast<std::uint64_t>(precision.frames.fatigue_next)==std::bit_cast<std::uint64_t>(expected),"timer coerces F32 before subtraction and after assignment");
        std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"new thin Combat bridges with real frame functions;animation and state endpoints mocked,not battle acceptance\"}\n",checks);return 0;
    }catch(const std::exception& e){std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,e.what());return 1;}
}
