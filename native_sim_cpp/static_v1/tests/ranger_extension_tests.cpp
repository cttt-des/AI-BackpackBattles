#include "../runtime/ranger_extension_geometry.hpp"
#include "../runtime/affected_array_cache.hpp"
#include <array>
#include <cstdio>
#include <memory>
#include <stdexcept>
#include <vector>

using namespace static_v1;
namespace g=static_v1::geometry;
namespace {
unsigned checks=0;
void check(bool value,const char* why) {++checks;if(!value)throw std::runtime_error(why);}
struct Fixture {
    std::unique_ptr<battle::BattleState> state=std::make_unique<battle::BattleState>();
    std::array<abi::PackedItem,1> packed{};
    std::vector<std::int16_t> raw_cells;
    std::vector<abi::PackedAffectedGroup> groups;
    Fixture() {
        check(state->reset(4),"component allocates actual four Item slots");
        state->item_count=4;
        state->rng.core=RngStream::seeded(17);state->rng.math=RngStream::seeded(19);
        for(EntityId id=2;id<=5;++id) {
            auto& item=state->item(id);item.id=id;item.item_id=2;item.meta_index=2;
            item.side=0;item.owner_type=1;item.input_index=0;item.host=no_entity;item.placed=true;
            item.computed_geometry_slot=0;
            check(state->sides[0].inventory.push(id),"inventory insertion order");
        }
        auto& side=state->sides[0];
        side.cells={{1,0},{2,0}};side.cell_count=2;
        state->item(2).affected_cells[0]={0,1};state->item(2).affected_cells[1]={1,1};
        check(state->item(2).affected[0].push(3),"placement current set contains original entity3");
        for(EntityId id=3;id<=5;++id)check(side.filled_cells.push({{static_cast<std::int16_t>(id-2),0},id}),"live grid cells");
        packed[0].item_id=2;
        bind();
    }
    void bind() {
        packed[0].affected_group_off=0;packed[0].n_affected_groups=static_cast<std::uint16_t>(groups.size());
        auto& input=state->sides[0].input;
        input.items=packed;input.cells_xy=raw_cells.data();input.affected_groups=groups.data();
    }
    void extension(std::vector<abi::PackedAffectedGroup> next,std::vector<std::int16_t> cells) {
        groups=std::move(next);raw_cells=std::move(cells);bind();
    }
};
template<std::size_t N>void points(g::Points actual,const std::array<CellF64,N>& expected,const char* why) {
    check(actual.count==N,why);
    for(std::size_t n=0;n<N;++n)check(actual[n].x==expected[n].x&&actual[n].y==expected[n].y,why);
}
void presence_last_assignment_and_gem_factory() {
    Fixture f;auto& s=*f.state;
    check(!g::ranger_has_group8(s,2),"missing group8 is absent");
    check(s.sides[0].computed_geometry.empty(),"presence query allocates no sparse geometry");
    f.extension({{8,1,0},{3,1,1},{8,0,0}},{3,0,2,0});
    const auto selected=g::ranger_group8(s,2);
    check(selected.present&&selected.cells.count==0,"empty final group8 overrides an earlier nonempty group8");
    check(g::ranger_apply_group8_and_cache(s,2)==g::RangerExtensionStatus::ok,"apply present empty Source group");
    points(g::cached_points(s,2,0),std::array<CellF64,0>{},"present empty clears primary;does not fall back to old primary");
    points(g::cached_points(s,2,1),std::array<CellF64,1>{{{2,0}}},"other source colors preserved");
    auto& gem=s.item(3);gem.owner_type=7;gem.input_index=0;gem.item_id=2; // Real non-Gem script in a Gem factory slot.
    check(!g::ranger_has_group8(s,3),"Gem factory has no raw groups;never borrows top host group8");
    check(gem.computed_geometry_slot==0,"Gem presence check does not create an override");
}
void order_duplicates_repeat_and_source_separation() {
    Fixture f;auto& s=*f.state;
    f.extension({{8,1,0},{8,3,1}},{1,0,3,0,2,0,3,0});
    const auto raw_before=f.raw_cells;
    const auto cells_before=s.sides[0].cells.size();
    const auto core=s.rng.core.get_state(),math=s.rng.math.get_state();
    points(g::cached_points(s,2,0),std::array<CellF64,1>{{{1,0}}},"ordinary placement cache precedes Ranger prepare");
    check(g::ranger_has_group8(s,2),"last nonempty group8 is present");
    check(g::ranger_apply_group8_and_cache(s,2)==g::RangerExtensionStatus::ok,"apply exact adjacent assignment/cache pair");
    const std::array<CellF64,3> expected{{{3,0},{2,0},{3,0}}};
    points(g::cached_points(s,2,0),expected,"cached source point order and duplicate points survive");
    const auto fresh=g::fresh_points(s,2,0);
    points(fresh.view(),expected,"fresh source query sees effective Primary after replacement");
    check(s.item(2).affected[0].count==1&&s.item(2).affected[0][0]==3,"geometry replacement leaves placement currentAffectedItems unchanged");
    check(f.raw_cells==raw_before&&s.sides[0].cells.size()==cells_before,"immutable borrowed groups and compact original cell backing remain unchanged");
    for(unsigned count=0;count<32;++count)check(g::ranger_apply_group8_and_cache(s,2)==g::RangerExtensionStatus::ok,"repeated prepare replaces one sparse record");
    check(s.sides[0].computed_geometry.size()==1&&s.item(2).computed_geometry_slot==1,"repeated prepare never appends records/cell snapshots to a growing pool");
    g::cache_affected_cells(s,2);
    points(g::cached_points(s,2,0),expected,"later ordinary cache call preserves effective None-recipe points");
    check(s.rng.core.get_state()==core&&s.rng.math.get_state()==math,"geometry atom does not draw either RNG chain");
}
void local_fresh_array_before_base_cache_publication() {
    Fixture f;auto& s=*f.state;
    f.extension({{8,3,0}},{3,0,2,0,3,0});
    check(g::ranger_apply_group8_and_cache(s,2)==g::RangerExtensionStatus::ok,"prepare geometry for actual query component");
    arrays::Store<EntityId> array_store;
    affected_array_cache::Runtime cache;check(cache.reset(4),"real affected Array cache for four actual items");
    const auto fresh=[&]() {
        battle::ItemList found;
        const auto result=g::items_in_points(s,0,g::cached_points(s,2,0),found);
        check(bool(result),"real spatial lookup succeeds");
        return array_store.make(std::span<const EntityId>{found.values,found.count});
    };
    const auto local=cache.get(0,0,fresh);
    check(bool(local)&&local.value.node->length==2&&local.value.node->slots[0]==5&&local.value.node->slots[1]==4,
          "pre-super local affectedItems uses extended cell order and first-entity dedup");
    // This is the existing Core cache's keys() producer,not a new Ranger rule:
    // Source base prepare publishes placement-current sets AFTER local query.
    for(unsigned color=0;color<4;++color) {
        const auto& current=s.item(2).affected[color];
        const auto keys=array_store.make(std::span<const EntityId>{current.values,current.count});
        check(cache.publish(0,color,keys)==arrays::Status::ok,"base publishes each fresh current keys Array");
    }
    const auto global=cache.get(0,0,fresh);
    check(bool(global)&&global.value.node->length==1&&global.value.node->slots[0]==3,"post-super getter returns original placement-current cache");
    check(!local.value.same_storage(global.value)&&local.value.node->length==2,"local extended Array remains independent after base publication");
    check(g::ranger_apply_group8_and_cache(s,2)==g::RangerExtensionStatus::ok,"repeat geometry after item cache already published");
    const auto repeated=cache.get(0,0,fresh);
    check(repeated.value.same_storage(global.value),"geometry atom never clears/rebuilds published cachedAffectedItems");
}
void opposite_side_and_reset() {
    Fixture f;auto& s=*f.state;
    f.extension({{8,1,0}},{3,0});
    s.sides[1].input=s.sides[0].input;s.sides[1].cells=s.sides[0].cells;
    auto& collar=s.item(2);collar.side=1;collar.owner_type=3;
    check(g::ranger_apply_group8_and_cache(s,2)==g::RangerExtensionStatus::ok,"opponent collar uses opponent borrowed view");
    check(s.sides[0].computed_geometry.empty()&&s.sides[1].computed_geometry.size()==1,"geometry record belongs to actual side");
    check(s.reset(1),"battle reset expires sparse override state");
    check(s.sides[0].computed_geometry.empty()&&s.sides[1].computed_geometry.empty(),"reset clears only materialized per-side records");
}
}
int main() {
    try {
        presence_last_assignment_and_gem_factory();order_duplicates_repeat_and_source_separation();
        local_fresh_array_before_base_cache_publication();opposite_side_and_reset();
        std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"real Ranger geometry/SideView and affected Array cache;fixture wiring,not battle admission\"}\n",checks);
        return 0;
    } catch(const std::exception& error) {
        std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,error.what());return 1;
    }
}
