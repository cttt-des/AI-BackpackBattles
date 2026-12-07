// Actual cold lifecycle/storage/spatial algorithms. Business ready/added and
// predicates are explicit inert test endpoints;not a leaf/battle certificate.
#include "../runtime/lifecycle.hpp"
#include <array>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <vector>
using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool v,const char* s){++checks;if(!v){std::fprintf(stderr,"capacity assembly:%s\n",s);std::abort();}}
struct Hooks {
    bool good()const{return true;}
    bool visual_rng_enabled()const{return false;}
    battle::Result ready(battle::BattleState&,EntityId){return battle::success();}
    battle::Result added(battle::BattleState&,EntityId){return battle::success();}
    battle::Result affected_added(battle::BattleState&,EntityId,EntityId,std::uint8_t){return battle::success();}
    bool can_affect(EntityId,EntityId,std::uint8_t){return false;}
    void item_added(EntityId,EntityId){}
    void gem_attached(EntityId,std::uint8_t,EntityId){}
    void crafted_effects(EntityId,std::span<const abi::PackedEffect>){}
};
}
int main(){
    auto state=std::make_unique<battle::BattleState>();
    std::array<bool,catalog::kItemCount> supported{};supported[119]=true;
    std::vector<abi::PackedItem> items(69);std::vector<std::int16_t> cells;
    for(std::size_t n=0;n<items.size();++n){
        auto& i=items[n];i.item_id=119;i.crafted=-1;i.n_sockets=0;
        i.occupied_off=i.collision_off=std::uint16_t(cells.size()/2);i.n_occupied=i.n_collision=16;
        for(int k=0;k<16;++k){cells.push_back(std::int16_t(n*16+k));cells.push_back(0);}
    }
    std::vector<std::int32_t> order(70001,68);
    abi::PackedSide side{};side.char_class=1;side.health=170;side.stamina=5;
    side.base_max_stamina=5;side.regen=1;side.snapshot_stamina=-1;
    side.n_items=std::int32_t(items.size());side.items=items.data();side.cells_xy=cells.data();
    side.n_activation_order=std::int32_t(order.size());side.activation_order=order.data();
    auto empty=side;empty.n_items=0;empty.items=nullptr;empty.n_activation_order=0;
    abi::BattleOptions options{};options.seed=42;options.custom_health_multiplier=100;
    input::SceneView view;
    check(bool(input::validate_c_api(&side,&empty,&options,{supported,catalog::kDefaultSockets},{},view)),"69-item certification");
    check(bool(battle::begin(view,*state,true)),"actual object allocation");Hooks hooks;
    check(bool(battle::assemble(view,*state,hooks)),"real assembly with inert leaf endpoints");
    check(state->item_count==69&&state->sides[0].inventory.size()==69,"all69 placed objects retained");
    check(state->sides[0].filled_cells.size()==1104,"spatial table beyond1024");
    check(state->sides[0].ordered.size()==70001&&state->sides[0].ordered[70000]==70,"partial duplicate order beyond65535");
    const auto inventory=std::span<const EntityId>(state->sides[0].inventory.values,69);
    const auto* backing=inventory.data();
    check(state->sides[0].inventory.reserve(69)&&inventory.data()==backing,"certified inventory reserve retains borrowed backing");
    battle::ItemList found;
    // Lifecycle appends occupied and collision spans separately. Query the
    // actual complete runtime stream;its duplicates must collapse by identity.
    check(bool(battle::items_in_cells(*state,0,{0,state->sides[0].cell_count},found))&&found.size()==69,"fresh geometry beyond64 entities");
    for(std::size_t n=0;n<found.size();++n)check(found[n]==n+2,"first-occurrence geometry order");
    for(int n=0;n<1104;++n)check(battle::spatial_set(state->sides[0].bag_cells,{std::int16_t(n),1},EntityId(2+n%69)),"bag spatial growth");
    check(state->sides[0].bag_cells.size()==1104,"independent bag map beyond1024");
    // Referenced uint16 offset+count can expose more than65535 distinct keys.
    // Fill directly to test lookup/update width without quadratic insertion.
    battle::SideState wide;
    check(wide.filled_cells.reserve(65537),"wide spatial allocation");
    for(std::uint32_t n=0;n<65537;++n)
        check(wide.filled_cells.push({{std::int16_t(n&32767),std::int16_t(n>>15)},2}),"wide spatial key prefix");
    const battle::Cell last{0,2};
    check(battle::spatial_set(wide.filled_cells,last,69)&&wide.filled_cells.size()==65537,
        "spatial update reaches existing key beyond65535 without wrapping");
    check(battle::spatial_lookup(wide,last)==69&&geometry::spatial_lookup(wide,{0.0,2.0})==69,
        "both lifecycle and F64 geometry lookups reach wide tail");
    check(bool(battle::begin(view,*state,true))&&state->sides[0].inventory.size()==0,"new battle clears logical inventory");
    check(bool(battle::assemble(view,*state,hooks))&&state->sides[0].ordered.size()==70001,"repeat assembly reuses owners without duplicate stale members");
    std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"actual cold lifecycle/storage/spatial;inert leaf endpoints,not battle\"}\n",checks);
}
