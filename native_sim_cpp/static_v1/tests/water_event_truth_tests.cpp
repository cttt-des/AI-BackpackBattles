// Actual EventStore and unchanged event_query primitive. No arbitrary integer
// EventId is called: nonNull validity is a typed producer/lifetime prerequisite.
// This is the comparison component,not Water498 leaf/battle/DLL acceptance.
#include "../runtime/event_runtime.hpp"
#include <cstdio>
#include <stdexcept>
#include <xmmintrin.h>
using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool ok,const char* why){++checks;if(!ok)throw std::runtime_error(why);}
struct Host {
    enum class Domain{unsupported};
    events::Runtime event;
    unsigned stops=0,argument_calls=0;
    Host(){event.reset(3);}
    void stop(Domain,unsigned){++stops;}
    EventId argument(EventId id){++argument_calls;return id;}
#include "../generator/event_query_atoms.inc"
#include "../generator/water_event_truth_atoms.inc"
};
void null_valid_types_and_existing_strict_getter(){
    Host h;
    const auto mana=h.event.events.create(0.0,105,events::Origin::none());
    const auto regen=h.event.events.create(0.0,102,events::Origin::none());
    const auto activation=h.event.events.create(0.0,0,events::Origin::none());
    check(!h.rule_water_event_is_mana(no_event)&&h.stops==0,"Null.type==Mana false,without strict getter stop875");
    check(h.rule_water_event_is_mana(h.argument(mana))&&h.argument_calls==1,"valid Int105 true,argument evaluated once");
    check(!h.rule_water_event_is_mana(regen)&&!h.rule_water_event_is_mana(activation),"other original Int types remain false");
    check(h.rule_event_type(mana)==105&&h.rule_event_type(regen)==102,"unchanged strict primitive reads actual EventStore rows");
    check(h.rule_event_type(no_event)==0&&h.stops==1,"original fixed scalar getter still rejects its Null domain");
    // A no_log observation mode does not replace a live EventId by Null.
    h.event.mode=events::Logging::none;
    check(h.rule_water_event_is_mana(mana),"LoggingNone leaves the EventStore identity/type intact");
    const auto* old=h.event.events.get(mana);
    for(unsigned n=0;n<1024;++n)(void)h.event.events.create(0.0,109,events::Origin::none());
    check(old==h.event.events.get(mana)&&old->type==105&&h.rule_water_event_is_mana(mana),"real deque EventStore keeps old row through nested creation");
}
void exact_integer_only_atom_preserves_full_csr(){
    Host h;const auto id=h.event.events.create(0.0,105,events::Origin::none());
    const unsigned before=_mm_getcsr();
    const bool a=h.rule_water_event_is_mana(id),b=h.rule_water_event_is_mana(no_event);
    const unsigned after=_mm_getcsr();
    check(a&&!b&&before==after,"integer comparison adds no FP/CSR work");
    check(h.stops==0&&h.event.events.count==1,"comparison allocates no event and publishes no signal");
}
}
int main(){try{
    null_valid_types_and_existing_strict_getter();exact_integer_only_atom_preserves_full_csr();
    std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"real EventStore/query primitive+exact nullable comparison;no arbitrary integer handles or whole498 Native acceptance\"}\n",checks);return 0;
}catch(const std::exception& e){std::printf("{\"passed\":false,\"reason\":\"%s\"}\n",e.what());return 1;}}
