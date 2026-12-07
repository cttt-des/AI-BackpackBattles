#include "../runtime/geometry_runtime.hpp"
#include "../runtime/affected_array_cache.hpp"
#include "../runtime/numeric.hpp"
#include <array>
#include <cstdio>
#include <memory>
#include <stdexcept>
using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool ok,const char* why){++checks;if(!ok)throw std::runtime_error(why);}
struct Host {
    std::unique_ptr<battle::BattleState> owned=std::make_unique<battle::BattleState>();
    battle::BattleState& s=*owned;
    arrays::Store<EntityId> generated_item_arrays;
    affected_array_cache::Runtime generated_affected_arrays;
    enum class Domain {unsupported,capacity};
    unsigned failures=0,predicates=0;
    void stop(Domain,unsigned,EntityId){++failures;}
    void rule_array_status(arrays::Status status){if(status!=arrays::Status::ok)++failures;}
    arrays::ItemArray rule_array_value(arrays::Result<arrays::ItemArray> value){rule_array_status(value.status);return value.value;}
    bool rule_can_affect(EntityId,EntityId,unsigned){++predicates;return false;}
    I64 rule_modifier_price(EntityId){return 19;}
#include "../generator/recombobulator_atoms.inc"
#include "../generator/geometry_query_atoms.inc"
    Host(){
        check(s.reset(5)&&generated_affected_arrays.reset(5),"five real item/cache slots");s.item_count=5;
        for(EntityId id=2;id<7;++id){auto& i=s.item(id);i.id=id;i.side=0;i.placed=true;i.item_id=432;i.meta_index=432;}
        s.item(5).placed=false;
        auto& side=s.sides[0];side.cells={{2,0},{1,0},{3,0},{2,0},{4,0}};side.cell_count=5;
        s.item(2).affected_cells[0]={0,5};
        check(side.filled_cells.push({{1,0},3})&&side.filled_cells.push({{2,0},4})&&
              side.filled_cells.push({{3,0},3})&&side.filled_cells.push({{4,0},5}),"real grid maps repeat hits and unplaced object");
    }
    void base_four_snapshots(){
        for(unsigned color=0;color<4;++color){
            auto& list=s.item(2).affected[color];
            const auto value=generated_item_arrays.make(std::span<const EntityId>{list.values,list.count});
            check(generated_affected_arrays.publish(0,color,value)==arrays::Status::ok,"actual cache base API publishes each fresh color");
        }
    }
};
void content(arrays::ItemArray a,std::initializer_list<EntityId> expected,const char* why){
    check(!a.is_null()&&a.node->length==expected.size(),why);unsigned n=0;
    for(auto value:expected)check(a.node->slots[n++]==value,why);
}
void aliases_order_repeat_and_gold(){
    Host h;check(h.s.item(2).affected[0].count==0,"source predicate false leaves current Primary empty");
    check(h.s.item(2).affected[1].push(6),"separate secondary current set");
    h.base_four_snapshots();std::array<arrays::ItemArray,4> old{};
    for(unsigned color=0;color<4;++color)old[color]=h.generated_affected_arrays.value(0,color);
    auto raw=h.rule_items_in_affected_cells_cached(2);content(raw,{4,3},"raw query uses first cell hit order,unique entities,placed-only");
    check(h.predicates==0,"raw query calls no canAffect predicate");
    h.rule_recomb_publish_primary(2,raw);
    check(h.generated_affected_arrays.dictionary_size(0)==4,"four color dictionary retained");
    check(h.generated_affected_arrays.value(0,0).same_storage(raw),"Primary aliases actual returned fresh array");
    for(unsigned color=1;color<4;++color)check(h.generated_affected_arrays.value(0,color).same_storage(old[color]),"other three headers unchanged");
    content(old[0],{},"old empty Primary alias lives after replacement");content(old[1],{6},"secondary header is independent");
    check(arrays::append(raw,EntityId{6})==arrays::Status::ok,"saved raw header remains mutable alias");
    content(h.generated_affected_arrays.value(0,0),{4,3,6},"canonical Primary sees alias mutation");
    h.base_four_snapshots();auto next=h.rule_items_in_affected_cells_cached(2);h.rule_recomb_publish_primary(2,next);
    check(!next.same_storage(raw),"repeated prepare creates new Primary header");
    content(raw,{4,3,6},"old raw alias survives repeated four-cache replacement");content(next,{4,3},"new snapshot ignores old alias mutation");
    for(unsigned color=0;color<4;++color)check(!h.generated_affected_arrays.value(0,color).same_storage(old[color]),"repeat replaces all four base headers");
    check(h.rule_query_affected_gold(2)==0&&h.predicates==2,"actual independent fresh gold query filters both raw candidates");
    content(h.generated_affected_arrays.value(0,0),{4,3},"gold query does not overwrite raw Primary cache");
    h.s.item(2).placed=false;auto unplaced=h.rule_items_in_affected_cells_cached(2);content(unplaced,{},"pre-placement cached cells yield a real empty fresh Array");
    check(!unplaced.same_storage(next),"empty pre-placement result is fresh");
    check(!h.rule_item_can_start_new_recipe(2)&&h.rule_item_bonded_base_ref(2)==no_entity,"actual recipe false/bond Null facts");
    check(h.failures==0,"all accepted real calls succeed");
    h.rule_item_can_start_new_recipe(no_entity);h.rule_recomb_publish_primary(2,{});
    check(h.failures==2,"Null predicate receiver/Null raw producer are rejected domains");
}
}
int main(){try{aliases_order_repeat_and_gold();std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"actual new atoms with existing geometry/array/cache/gold mechanisms;prepare sequencing harnessed,not battle acceptance\"}\n",checks);return 0;}
catch(const std::exception& e){std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,e.what());return 1;}}
