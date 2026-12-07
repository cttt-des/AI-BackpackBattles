#include "../runtime/event_runtime.hpp"
#include "../runtime/numeric_value.hpp"
#include <bit>
#include <cstdio>
#include <stdexcept>
#include <xmmintrin.h>
using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool value,const char* reason) {++checks;if(!value)throw std::runtime_error(reason);}
enum class Domain {unsupported};
struct Host {
    struct {events::EventStore events;} event;
    bool failed=false;
    void stop(Domain,unsigned) {failed=true;}
#include "../generator/event_duration_atoms.inc"
};
}
int main() {
    try {
        Host h;
        const auto absent=h.event.events.create(0,4,events::Origin::none());
        auto* row=h.event.events.get(absent);row->integer=71;row->real=23.5;
        const auto before=_mm_getcsr();
        auto missing=h.rule_event_duration_param_zero(absent);
        check(missing.is_int()&&missing.integer()==0,"absent duration returns Int0 without consuming other payloads");
        check(_mm_getcsr()==before,"missing lookup does no FP conversion");
        row->params=events::duration_int;row->integer=9007199254740993LL;
        auto integer=h.rule_event_duration_param_zero(absent);
        check(integer.is_int()&&integer.integer()==9007199254740993LL,"present Int keeps full source precision");
        check(_mm_getcsr()==before,"Int transport does not round to Float early");
        row->params=events::duration_float;row->real=-0.0;
        auto zero=h.rule_event_duration_param_zero(absent);
        check(!zero.is_int()&&std::bit_cast<std::uint64_t>(zero.floating())==0x8000000000000000ULL,"Float negative zero retains payload bits");
        row->params=events::amount_int|events::duration_float;row->integer=123;row->real=2.5;
        auto floating=h.rule_event_duration_param_zero(absent);
        check(!floating.is_int()&&floating.floating()==2.5,"unrelated Int payload cannot shadow Float duration");
        check(numeric_value::as_float(floating)==2.5,"annotated Float field conversion happens after read");
        check(!h.failed,"valid current-battle events remain admitted");
        const auto null=h.rule_event_duration_param_zero(no_event);
        check(h.failed&&null.is_int(),"Null Event fails fixed numeric result domain");
        std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"real EventStore duration tags and missing Int0;mock stop endpoint,not battle admission\"}\n",checks);
        return 0;
    } catch(const std::exception& e) {
        std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,e.what());return 1;
    }
}
