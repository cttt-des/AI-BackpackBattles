#include "../runtime/types.hpp"
#include <array>
#include <cstdio>
#include <stdexcept>
#include <string>
#include <vector>
using namespace static_v1;
namespace static_v1::generated {
template<class H> inline constexpr std::array<void(*)(H&,EntityId),1> dispatch_cacheAffectedItemsForCombat{
    [](H& h,EntityId item){h.cache_override(item);}};
template<class H> inline constexpr std::array<void(*)(H&,EntityId),1> dispatch_onPrepare{
    [](H& h,EntityId item){h.on_prepare(item);}};
}
namespace {
unsigned checks=0;
void check(bool value,const char* label) {++checks;if(!value)throw std::runtime_error(label);}
struct Host {
    using Runtime=Host;
    std::vector<std::string> trace;
    struct Chance {
        std::vector<std::string>* trace;
        void reset() {trace->push_back("reset");}
    };
    struct Item {unsigned item_id=0;Chance chance_rng;struct {double drift=7.0;}damage_range_rng;};
    struct State {Item value;Item& item(EntityId self){check(self==2,"actual owner retained");return value;}} s;
    bool ok=true,fail_cache=false;
    Host():s{{0,{&trace},{7.0}}} {}
    bool good() const {return ok;}
    void cache_override(EntityId self) {
        check(self==2&&s.value.damage_range_rng.drift==7.0,"actual cache entry runs before reset");
        trace.push_back("cache");if(fail_cache)ok=false;
    }
    template<class Fn>void rule_gems(EntityId self,Fn&& fn) {
        check(self==2&&s.value.damage_range_rng.drift==0.0,"damage range reset precedes gem preparation");
        fn(EntityId{9});
    }
    void rule_prepare(EntityId gem) {
        check(gem==9&&trace==std::vector<std::string>({"cache","reset"}),"gem sees cache and chance reset completed");
        trace.push_back("gem");
    }
    void on_prepare(EntityId self) {
        check(self==2&&trace==std::vector<std::string>({"cache","reset","gem"}),"actual onPrepare dispatch follows gem prepare");
        trace.push_back("onPrepare");
    }
#include "../generator/prepare_dispatch_atoms.inc"
};
}
int main() {
    try {
        Host success;success.rule_base_prepare(2);
        check(success.trace==std::vector<std::string>({"cache","reset","gem","onPrepare"}),"real production include pipeline order");
        Host failure;failure.fail_cache=true;failure.rule_base_prepare(2);
        check(failure.trace==std::vector<std::string>({"cache"})&&failure.s.value.damage_range_rng.drift==7.0,
              "cache failure stops before either reset or callback");
        std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"actual common prepare include;mock dispatch/cache/gem endpoints,not full battle\"}\n",checks);return 0;
    }catch(const std::exception& e){std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,e.what());return 1;}
}
