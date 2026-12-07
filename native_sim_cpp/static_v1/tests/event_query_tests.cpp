#include "../runtime/event_runtime.hpp"
#include <cstdio>
#include <stdexcept>
#include <xmmintrin.h>
using namespace static_v1;
namespace {
struct Host {
    struct Events { events::EventStore events; } event;
    enum class Domain { unsupported };
    bool failed=false;
    void stop(Domain,unsigned){failed=true;}
#include "../generator/event_query_atoms.inc"
};
unsigned checks=0;
void check(bool value,const char* label){++checks;if(!value)throw std::runtime_error(label);}
}
int main(){
    try {
        Host h;const auto id=h.event.events.create(0.0,106,events::Origin::none());
        auto* row=h.event.events.get(id);
        const auto before=_mm_getcsr();
        check(h.rule_event_type(id)==I64{106}&&!h.failed,"Int type getter");
        row->was_used=true;check(!h.rule_event_used_param(id),"absent key uses literalfalse even with stale payload");
        row->params=events::used;row->was_used=false;
        check(!h.rule_event_used_param(id)&&!h.failed,"stored Boolfalse");
        row->was_used=true;check(h.rule_event_used_param(id),"stored Booltrue");
        row->params=events::reflected;check(!h.rule_event_used_param(id),"unrelated key does not imply used");
        const auto other=h.event.events.create(0.0,0,events::Origin::item(EntityId{2}));
        check(h.rule_event_type(other)==I64{0}&&!h.rule_event_used_param(other),"different event and zero type are real values");
        check(_mm_getcsr()==before,"pure reads do not change FP control or flags");
        h.failed=false;check(h.rule_event_type(no_event)==0&&h.failed,"Null type is a failed result not successfulzero");
        h.failed=false;check(!h.rule_event_used_param(no_event)&&h.failed,"Null param is a failed result not successfulfalse");
        std::printf("{\"passed\":true,\"kind\":\"event_query_fragment_component\",\"checks\":%u,\"battles\":0,\"actual_fragment_included\":true,\"complete_battle\":false}\n",checks);return 0;
    } catch(const std::exception& e) {
        std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,e.what());return 1;
    }
}
