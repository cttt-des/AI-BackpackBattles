// Actual setter include and existing stable ResultPool; no leaf bodies or
// whole take_damage loop are reimplemented in this component.
#include "../runtime/damage_runtime.hpp"
#include "../runtime/numeric.hpp"
#include <cstdio>
#include <stdexcept>

using namespace static_v1;
using DamageId=damage::DamageId;
namespace {
unsigned checks=0;
void check(bool ok,const char* what) {++checks;if(!ok)throw std::runtime_error(what);}
struct Host {
    enum class Domain { damage };
    damage::RuntimeState<4> damage_storage;
    unsigned failures=0,last=0;
    void stop(Domain,unsigned error) {++failures;last=error;}
#include "../generator/damage_hit_atoms.inc"
};
void same_live_row_and_nested_allocation() {
    Host h;
    auto source=damage::source(EntityId{2},damage::Type::Melee,damage::All,3.0);
    const auto outer=h.damage_storage.results.allocate(source,1);
    const auto alias=outer;
    h.damage_storage.results.get(outer).damage=7;
    check(!h.damage_storage.results.get(alias).has_hit(),"fresh result has not hit");
    const auto inner=h.damage_storage.results.allocate(source,0);
    h.rule_set_damage_hit(alias,true);
    check(h.damage_storage.results.get(outer).has_hit(),"same outer result observes forced hit");
    check(!h.damage_storage.results.get(inner).has_hit(),"nested result is not overwritten");
    check(h.damage_storage.results.get(outer).damage==7,"hit setter does not overwrite damage");
    check(h.damage_storage.results.get(outer).source.origin==2,"source copy origin remains intact");
    check(h.damage_storage.results.get(outer).source.flags==damage::All,"source flags remain intact");
    h.rule_set_damage_hit(inner,I64{-2});
    check(h.damage_storage.results.get(inner).has_hit(),"Int annotation coercion uses truth");
    h.rule_set_damage_hit(inner,F64{-0.0});
    check(!h.damage_storage.results.get(inner).has_hit(),"negative zero annotation coercion is false");
    h.rule_set_damage_hit(inner,F64{0.125});
    check(h.damage_storage.results.get(inner).has_hit(),"nonzero Float annotation coercion is true");
    h.rule_set_damage_hit(outer,false);
    check(!h.damage_storage.results.get(alias).has_hit(),"all aliases observe false write as well");
    check(h.failures==0,"valid callback handles do not fail");
}
void null_and_invalid_stay_outside_supported_domain() {
    Host h;
    auto source=damage::source(EntityId{2},damage::Type::Melee,damage::All,1.0);
    const auto id=h.damage_storage.results.allocate(source,1);
    h.rule_set_damage_hit(damage::no_damage,true);
    check(h.failures==1&&h.last==unsigned(damage::Error::InvalidHandle),"Null result is explicit unsupported");
    h.rule_set_damage_hit(DamageId{3},true);
    check(h.failures==2,"unallocated handle is unsupported");
    check(!h.damage_storage.results.get(id).has_hit(),"rejected setters cannot alter live result");
}
}
int main() {
    try {
        same_live_row_and_nested_allocation();null_and_invalid_stay_outside_supported_domain();
        std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"actual setter include/stable pool aliasing;not full take_damage or actual Molten battle\"}\n",checks);
        return 0;
    } catch(const std::exception& error) {
        std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,error.what());return 1;
    }
}
