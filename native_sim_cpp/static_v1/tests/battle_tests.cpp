#include "../runtime/kernel_result.hpp"
#include <array>
#include <bit>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <vector>

namespace {
using namespace static_v1;
unsigned checks=0;
void check(bool yes,const char* reason) {
    ++checks;if(!yes){std::fprintf(stderr,"battle check %u: %s\n",checks,reason);std::abort();}
}
bool same_event(const events::Event& a,const events::Event& b) {
    return std::bit_cast<std::uint64_t>(a.timestamp)==std::bit_cast<std::uint64_t>(b.timestamp)&&
        a.id==b.id&&a.parent==b.parent&&a.type==b.type&&a.target==b.target&&
        a.origin.kind==b.origin.kind&&a.origin.entity==b.origin.entity&&a.origin.stack==b.origin.stack&&
        a.params==b.params&&a.integer==b.integer&&std::bit_cast<std::uint64_t>(a.real)==std::bit_cast<std::uint64_t>(b.real)&&
        a.was_reflected==b.was_reflected&&a.was_used==b.was_used&&a.was_protected==b.was_protected&&
        a.was_resisted==b.was_resisted&&a.parameter_item==b.parameter_item;
}
struct Snapshot {
    abi::BattleResult result{};
    std::array<std::uint64_t,10> rng;
    std::vector<events::Event> events;
};
Snapshot run(battle::BattleState& state,std::unique_ptr<kernel::Runtime>& host,std::uint64_t seed,bool with_gem) {
    std::array<bool,catalog::kItemCount> supported{};
    for(auto kind:item_rules::selected_kinds)supported[std::size_t(kind)]=true;
    abi::PackedSide side{};side.char_class=1;side.health=170;side.stamina=5;side.base_max_stamina=5;
    side.regen=1;side.snapshot_stamina=-1;
    abi::PackedItem bag{};bag.item_id=251;bag.crafted=-1;bag.n_sockets=1;
    for(auto& gem:bag.gems)gem=-1;
    bag.gems[0]=94;bag.n_gems=1;bag.n_occupied=bag.n_collision=1;
    std::int16_t cells[2]{0,0};
    if(with_gem){side.n_items=1;side.items=&bag;side.cells_xy=cells;}
    abi::BattleOptions options{};options.seed=seed;options.max_time=180;options.custom_health_multiplier=100;
    options.label_rng_enabled=1;options.native_activation_order=1;options.reseed_after_player_character=1;
    options.record_per_item=1;
    input::SceneView view;
    const auto certified=input::validate_c_api(&side,&side,&options,{supported,catalog::kDefaultSockets},input::Limits{},view);
    check(bool(certified),"entrance certification");
    check(bool(battle::begin(view,state,true)),"active state begin");
    if(!host)host=std::make_unique<kernel::Runtime>(state);else host->reset();
    host->visuals.initialize(true,true,0);
    check(bool(battle::assemble(view,state,*host)),"direct lifecycle assembly");
    check(state.item_count==(with_gem?4:0),"only actual placed and constructed gem objects");
    host->install(startup::ReplayConfig{});frame::start(*host);
    const auto outcome=frame::run(*host);
    if(!host->good())std::fprintf(stderr,"domain=%u code=%u entity=%u frame=%lld\n",
        unsigned(host->failure.domain),host->failure.code,unsigned(host->failure.entity),
        static_cast<long long>(host->failure.frame));
    check(host->good()&&outcome.natural,"strict frame natural ending");
    Snapshot snap;snap.result=kernel::extract(*host);
    unsigned n=0;
    for(const auto* rng:{&state.rng.core,&state.rng.math}) {
        snap.rng[n++]=rng->pcg.state;snap.rng[n++]=rng->pcg.inc;snap.rng[n++]=rng->current_seed;
        snap.rng[n++]=rng->inc;snap.rng[n++]=rng->randomized_flag;
    }
    for(auto id:host->event.events.logged)snap.events.push_back(*host->event.events.get(id));
    return snap;
}

}
int main() {
    auto state=std::make_unique<static_v1::battle::BattleState>();
    std::unique_ptr<static_v1::kernel::Runtime> host;
    const auto first=run(*state,host,42,false);
    const auto grown=run(*state,host,20261202,true);
    const auto repeated=run(*state,host,42,false);
    check(std::memcmp(&first.result,&repeated.result,sizeof(first.result))==0,"400B repeat after different active inventory");
    check(first.rng==repeated.rng,"two RNG streams repeat after reset");
    check(first.events.size()==repeated.events.size(),"event count repeat");
    for(std::size_t i=0;i<first.events.size();++i)check(same_event(first.events[i],repeated.events[i]),"every event field repeat");
    std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"strict A lifecycle/reset integration smoke\","
        "\"fights\":3,\"empty_ticks\":%d,\"gem_ticks\":%d,\"actual_dll_differential\":false,\"wave_accepted\":false}\n",
        checks,first.result.ticks,grown.result.ticks);
}
