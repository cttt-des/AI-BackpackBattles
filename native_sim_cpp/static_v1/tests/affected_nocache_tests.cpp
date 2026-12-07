// Actual geometry/store + shared Core atom. Qualification alone is mocked;
// this is not LittleMimic/Scale whole-leaf or C ABI admission acceptance.
#include "../runtime/geometry_runtime.hpp"
#include "../runtime/affected_array_cache.hpp"
#include "../generator/typed_arrays.hpp"
#include <array>
#include <cstdio>
#include <initializer_list>
#include <memory>
#include <stdexcept>
#include <vector>

using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool condition,const char* why) {++checks;if(!condition)throw std::runtime_error(why);}
struct Qualification {EntityId self,target;std::uint8_t color;};
struct Host {
    enum class Domain {unsupported,capacity};
    std::unique_ptr<battle::BattleState> owned=std::make_unique<battle::BattleState>();
    battle::BattleState& s=*owned;
    arrays::Store<EntityId> generated_item_arrays;
    affected_array_cache::Runtime generated_affected_arrays;
    std::vector<Qualification> qualifications;
    unsigned errors=0;
    std::size_t required_headers=1;
    bool mutate_grid=false,change_later_qualification=false,allow_three=true;
    Host() {
        check(s.reset(7),"real battle state active seven Item slots");s.item_count=7;
        check(generated_affected_arrays.reset(7),"real affected-array cache state");
        for(EntityId id=2;id<=8;++id) {
            auto& i=s.item(id);i={};i.id=id;i.item_id=51;i.side=0;i.placed=true;
        }
        s.item(2).item_id=260;
        // Real consumer descriptors have no geometry override/NoRotate recipe.
        check(catalog::kNoRotateRecipes[260]==geometry::Recipe::None&&
              catalog::kNoRotateRecipes[383]==geometry::Recipe::None,"both real leaf geometry recipes are None");
        auto& side=s.sides[0];
        side.cells={{10,0},{11,0},{10,0},{12,0},{14,0},{13,0},{99,0},
                    {20,0},{21,0},{22,0}};
        side.cell_count=static_cast<std::uint32_t>(side.cells.size());
        auto& self=s.item(2);self.affected_cells[0]={0,7};
        self.affected_cells[1]={7,1};self.affected_cells[2]={8,1};self.affected_cells[3]={9,1};
        check(side.filled_cells.push({{10,0},5}),"grid first cell5");
        check(side.filled_cells.push({{11,0},3}),"grid second distinct cell3");
        check(side.filled_cells.push({{12,0},4}),"grid rejected candidate4");
        check(side.filled_cells.push({{14,0},5}),"second occupied cell of same entity5");
        check(side.filled_cells.push({{13,0},6}),"grid contains unplaced target6");s.item(6).placed=false;
        check(side.filled_cells.push({{20,0},7}),"secondary group candidate7");
        check(side.filled_cells.push({{21,0},8}),"tertiary group candidate8");
        check(side.filled_cells.push({{22,0},2}),"self is not silently excluded by grid query");
    }
    void stop(Domain,unsigned,EntityId=no_entity) {++errors;}
    template<class T>T rule_array_value(arrays::Result<T> result) {
        if(!result)++errors;return result.value;
    }
    void rule_array_status(arrays::Status status) {if(status!=arrays::Status::ok)++errors;}
    bool rule_can_affect(EntityId self,EntityId target,std::uint8_t color) {
        // A result header must already exist before the first dispatch.
        check(generated_item_arrays.active_arrays()>=required_headers,"Source fresh result allocation precedes predicate");
        qualifications.push_back({self,target,color});
        if(qualifications.size()==1) {
            if(mutate_grid) {s.sides[s.item(self).placed?s.item(self).side:0].filled_cells.clear();s.item(3).placed=false;}
            if(change_later_qualification)allow_three=false;
        }
        return target!=4&&(target!=3||allow_three);
    }
#include "../generator/affected_nocache_atoms.inc"
};
void values(arrays::ItemArray actual,std::initializer_list<EntityId> expected,const char* why) {
    check(!actual.is_null(),"fresh empty is a real nonnull Array");
    check(actual.node->length==expected.size(),why);
    std::size_t n=0;for(const auto value:expected)check(actual.node->slots[n++]==value,why);
}
void calls(const Host& h,std::initializer_list<EntityId> expected,unsigned color=0) {
    check(h.qualifications.size()==expected.size(),"one qualification per deduplicated placed candidate");
    std::size_t n=0;
    for(const auto id:expected) {
        const auto call=h.qualifications[n++];
        check(call.self==2&&call.target==id&&call.color==color,"predicate Source self/color/order preserved");
    }
}
void fresh_independent_of_published_and_current() {
    Host h;
    const auto cached=h.generated_item_arrays.make(std::array<EntityId,1>{8});
    check(bool(cached),"independent published cache header");
    check(h.generated_affected_arrays.publish(0,0,cached)==arrays::Status::ok,"publish intentionally different cached result");
    check(h.s.item(2).affected[0].push(7),"intentionally different currentAffectedItems");
    h.s.item(2).affected_cached=true;
    h.required_headers=2; // cached header alone must not satisfy the assertion
    const auto first=h.rule_affected_items_nocache(2);
    values(first,{5,3},"fresh geometry first-cell order,dedup,placed check,qualification");calls(h,{5,3,4});
    check(!first.same_storage(cached.value),"nocache never returns published header");
    check(h.generated_affected_arrays.value(0,0).same_storage(cached.value),"published cache identity remains unchanged");
    values(cached.value,{8},"published cache contents remain unchanged");
    check(h.s.item(2).affected[0].count==1&&h.s.item(2).affected[0][0]==7,"current affected membership untouched");
    h.qualifications.clear();const auto second=h.rule_affected_items_nocache(2,0);
    check(!first.same_storage(second),"every repeated query has distinct Source array identity");
    check(arrays::append(first,EntityId{8})==arrays::Status::ok,"mutate saved old alias");
    values(second,{5,3},"old result mutation cannot mutate next result");
    check(arrays::clear(second)==arrays::Status::ok,"clear next result");
    values(first,{5,3,8},"new result mutation cannot mutate old alias");
    check(h.errors==0,"valid fresh query has no runtime rejection");
}
void all_colors_and_empty_identity() {
    Host h;
    for(I64 color=1;color<4;++color) {
        h.qualifications.clear();const auto result=h.rule_affected_items_nocache(2,color);
        const EntityId target=color==1?7:color==2?8:2;
        values(result,{target},"exact independent affected group and no sorting");calls(h,{target},static_cast<unsigned>(color));
    }
    h.s.item(2).affected_cells[0]={0,0};h.qualifications.clear();
    const auto a=h.rule_affected_items_nocache(2),b=h.rule_affected_items_nocache(2);
    values(a,{},"empty geometry still returns empty Array");values(b,{},"repeat empty geometry");
    check(!a.same_storage(b)&&h.qualifications.empty(),"fresh empty headers,zero fake predicate calls");
    const auto before=h.generated_item_arrays.active_arrays();
    check(h.rule_affected_items_nocache(2,-1).is_null(),"negative group explicitly unsupported");
    check(h.rule_affected_items_nocache(2,4).is_null(),"foreign group explicitly unsupported");
    check(h.errors==2&&h.generated_item_arrays.active_arrays()==before,"invalid finite-domain groups reject before allocation/indexing");
}
void snapshot_candidates_but_live_qualification() {
    Host h;h.mutate_grid=true;
    const auto result=h.rule_affected_items_nocache(2);
    values(result,{5,3},"all candidates captured before grid mutation in first qualifier");calls(h,{5,3,4});
    h.qualifications.clear();const auto later=h.rule_affected_items_nocache(2);
    values(later,{},"next query reads live grid afresh");calls(h,{});
    Host live;live.change_later_qualification=true;
    const auto accepted=live.rule_affected_items_nocache(2);
    values(accepted,{5},"later qualification reads mutation made by earlier qualifier");calls(live,{5,3,4});
}
void unplaced_queries_player_grid_not_owner_or_cache() {
    Host h;
    // Opponent-owned unplaced nongem Socket script: source geometry is still
    // its own side's local points; query target is ctx.player's side0 grid.
    auto& self=h.s.item(2);self.side=1;self.owner_type=7;self.placed=false;self.item_id=383;
    auto& own=h.s.sides[1];own.cells={{10,0},{11,0},{12,0}};own.cell_count=3;
    self.affected_cells[0]={0,3};self.affected_cells[1]={0,0};self.affected_cells[2]={0,0};self.affected_cells[3]={0,0};
    check(own.filled_cells.push({{10,0},8}),"different opponent-side grid sentinel");
    check(geometry::cached_points(h.s,2,0).count==0,"unplaced cached-cell Source remains empty");
    const auto fresh=h.rule_affected_items_nocache(2);
    values(fresh,{5,3},"unplaced fresh points query actual player grid,not owner-side entity8");calls(h,{5,3,4});
    // Actual ABI nongem-in-gem child geometry has no affected groups. This
    // explicit empty query still allocates and must not consult parent cache.
    self.affected_cells[0]={0,0};h.qualifications.clear();
    values(h.rule_affected_items_nocache(2),{},"actual socket empty affected groups");calls(h,{});
    check(h.errors==0,"unplaced nongem script query is supported without Character access");
}
}
int main() {
    try {
        fresh_independent_of_published_and_current();all_colors_and_empty_identity();
        snapshot_candidates_but_live_qualification();unplaced_queries_player_grid_not_owner_or_cache();
        std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"real geometry/store and shared nocache atom;mock qualifier only,no whole-leaf/Native acceptance\"}\n",checks);return 0;
    }catch(const std::exception& error) {
        std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,error.what());return 1;
    }
}
