// Common Host algorithm + actual canonical ledger/cache/Array libraries.
// Endpoints are explicit mock dispatch tables,not hand-written item rules.
#include "../runtime/battle_state.hpp"
#include "../runtime/dynamic_type_ledger.hpp"
#include "../runtime/affected_array_cache.hpp"
#include <array>
#include <cstdio>
#include <functional>
#include <stdexcept>
#include <vector>

namespace static_v1::generated {
template<class H> inline std::array<arrays::IntArray(*)(H&,EntityId),3> dispatch_getTypes{};
template<class H> inline std::array<void(*)(H&,EntityId,EntityId),3> dispatch_onItemTypeChanged{};
template<class H> inline std::array<bool(*)(H&,EntityId,EntityId),3> dispatch_reactToItemTypeChange{};
template<class H> inline std::array<arrays::ItemArray(*)(H&,EntityId,I64),3> dispatch_getAffectedItems{};
template<class H> inline std::array<void(*)(H&,EntityId,EntityId,I64),3> dispatch_onAffectedItemAdded{};
template<class H> inline std::array<void(*)(H&,EntityId,EntityId,I64),3> dispatch_onAffectedItemRemoved{};
}
namespace {
using namespace static_v1;
unsigned checks=0;
void check(bool value,const char* text){++checks;if(!value)throw std::runtime_error(text);}
struct Host {
    using Runtime=Host;
    enum class Domain {capacity,unsupported};
    battle::BattleState s;
    dynamic_types::Runtime generated_dynamic_types;
    arrays::Store<I64> generated_int_arrays;
    arrays::Store<EntityId> generated_item_arrays;
    affected_array_cache::Runtime generated_affected_arrays;
    std::array<std::array<std::vector<EntityId>,4>,3> fresh;
    std::array<std::array<bool,4>,3> allowed{};
    std::vector<EntityId> visits;
    std::vector<int> effects;
    std::function<bool(EntityId,EntityId)> react;
    std::function<void(EntityId,EntityId)> on_visit;
    std::function<void(bool,EntityId,EntityId,I64)> callback;
    bool valid=true;
    unsigned error=0;
    explicit Host(dynamic_types::Limits limits={}):generated_dynamic_types(limits) {
        check(s.reset(3),"actual active State prefix");s.item_count=3;
        check(generated_dynamic_types.reset(3)==dynamic_types::Status::ok,"actual ledger prefix");
        check(generated_affected_arrays.reset(3),"actual cache prefix");
        for(EntityId id=2;id<5;++id) {
            auto& item=s.item(id);item.id=id;item.item_id=id-2;item.side=0;
            item.descriptor_kind=item.meta_index=516; // real Wooden Sword metadata
            item.types=catalog::item_meta(catalog::ItemKind(516)).types;
            s.sides[0].inventory.push(id);
        }
        using namespace generated;
        for(unsigned kind=0;kind<3;++kind) {
            dispatch_getTypes<Host>[kind]=+[](Host& h,EntityId id){return h.rule_dynamic_base_get_types(id);};
            dispatch_onItemTypeChanged<Host>[kind]=+[](Host& h,EntityId id,EntityId target){
                h.visits.push_back(id);if(h.on_visit)h.on_visit(id,target);
                h.rule_dynamic_base_on_item_type_changed(id,target);
            };
            dispatch_reactToItemTypeChange<Host>[kind]=+[](Host& h,EntityId id,EntityId target){
                return h.react?h.react(id,target):h.rule_dynamic_base_react(id,target);
            };
            dispatch_getAffectedItems<Host>[kind]=+[](Host& h,EntityId id,I64 color){
                h.effects.push_back(100+int(color));
                return h.rule_array_value(h.generated_affected_arrays.get(id-2,unsigned(color),[&]{
                    const auto& values=h.fresh[id-2][std::size_t(color)];
                    return h.generated_item_arrays.make(std::span<const EntityId>{values});
                }));
            };
            dispatch_onAffectedItemAdded<Host>[kind]=+[](Host& h,EntityId id,EntityId target,I64 color){
                check(h.s.item(id).affected[std::size_t(color)].contains(target),"append precedes actual added callback");
                h.effects.push_back(200+int(color));if(h.callback)h.callback(true,id,target,color);
            };
            dispatch_onAffectedItemRemoved<Host>[kind]=+[](Host& h,EntityId id,EntityId target,I64 color){
                check(!h.s.item(id).affected[std::size_t(color)].contains(target),"erase precedes actual removed callback");
                h.effects.push_back(300+int(color));if(h.callback)h.callback(false,id,target,color);
            };
        }
    }
    void stop(Domain,unsigned code,EntityId=no_entity){if(valid)error=code;valid=false;}
    template<class T>T rule_array_value(arrays::Result<T> result){if(!result){stop(Domain::capacity,900);return {};}return result.value;}
    void rule_array_status(arrays::Status status){if(status!=arrays::Status::ok)stop(Domain::capacity,901);}
    bool rule_can_affect(EntityId self,EntityId,std::uint8_t color){return allowed[self-2][color];}
#include "../generator/dynamic_type_atoms.inc"
};
void canonical_types_and_null_grantor() {
    Host h;
    h.rule_dynamic_add_type(2,I64{22},no_entity);h.rule_dynamic_add_type(2,I64{25},EntityId{3});
    h.rule_dynamic_add_type(2,I64{22},EntityId{3});
    check(h.visits.empty(),"unplaced mutation does not notify");
    check(h.rule_dynamic_has_type_from(2,I64{22},no_entity)&&h.rule_dynamic_has_type_from(2,I64{22},EntityId{3}),"Null grantor checked exactly");
    h.rule_dynamic_remove_type(2,I64{22},no_entity);
    check(!h.rule_dynamic_has_type_from(2,I64{22},no_entity)&&h.rule_dynamic_base_has_type(2,I64{22}),"Null is not any-grant query");
    auto result=h.rule_dynamic_base_get_types(2);const auto& meta=catalog::item_meta(catalog::ItemKind(516));
    check(arrays::size(result).value==I64{2+meta.raw_types.count},"keys followed by every raw descriptor entry");
    check(arrays::at(result,I64{0}).value==22&&arrays::at(result,I64{1}).value==25,"ordered dynamic prefix,not sorted mask");
    for(std::uint32_t i=0;i<meta.raw_types.count;++i)
        check(arrays::at(result,I64{2+i}).value==I64{catalog::kRawTypes[meta.raw_types.offset+i]},"raw descriptor order retained");
    h.rule_dynamic_clear_types(2);
    check(arrays::at(result,I64{0}).value==22&&!h.rule_dynamic_base_has_type(2,I64{22}),"returned Array snapshot is independent");
    const auto static_type=I64{catalog::kRawTypes[meta.raw_types.offset]};
    h.rule_dynamic_add_type(2,static_type,EntityId{3});
    check(h.generated_dynamic_types.key_count(0)==0,"descriptor type blocks grant before append");
    const I64 wide=(I64{1}<<32)+4;
    check(!h.rule_dynamic_base_has_type(2,wide),"full Int key never narrows into Weapon4");
    h.rule_dynamic_add_type(2,wide,no_entity);
    check(h.rule_dynamic_base_has_type(2,wide),"canonical lookup retains wide type while mask is only accelerator");
    auto& table=generated::dispatch_getTypes<Host>;
    table[1]=+[](Host& host,EntityId){const std::array<I64,1> x{29};return host.rule_array_value(host.generated_int_arrays.make(x));};
    check(arrays::at(h.rule_dynamic_get_types(3),I64{0}).value==29,"foreign item getter selects actual receiver kind");
    check(h.rule_dynamic_get_types(no_entity).is_null(),"Null getter returns Null Array");
}
void mutation_notification_facts_and_live_inventory() {
    Host h;h.s.item(4).placed=true;
    h.react=[](EntityId,EntityId){return false;};
    h.on_visit=[&](EntityId,EntityId target){check(h.rule_dynamic_base_has_type(target,25),"canonical and mask committed before notification");};
    h.rule_dynamic_add_type(4,I64{25},EntityId{2});
    check(h.visits==std::vector<EntityId>({2,3,4}),"inventory insertion order,not activation view");
    h.on_visit={};h.visits.clear();h.rule_dynamic_add_type(4,I64{25},EntityId{2});
    h.rule_dynamic_remove_type(4,I64{25},EntityId{2});
    check(h.visits.empty()&&h.rule_dynamic_has_type_from(4,25,EntityId{2}),"duplicate add and first remove do not notify");
    h.rule_dynamic_remove_type(4,I64{25},EntityId{2});
    check(h.visits==std::vector<EntityId>({2,3,4}),"last grant removal synchronously notifies");
    h.visits.clear();h.rule_dynamic_add_type(4,I64{22},EntityId{2});h.visits.clear();
    h.rule_dynamic_clear_types(4);check(h.visits.empty(),"clear updates truth/mask WITHOUT notification");
    bool shifted=false;h.on_visit=[&](EntityId receiver,EntityId){if(receiver==2&&!shifted){
        shifted=true;auto& items=h.s.sides[0].inventory;items.values[1]=items.values[2];--items.count;
    }};
    h.rule_dynamic_add_type(4,I64{25},EntityId{2});
    check(h.visits==std::vector<EntityId>({2,4,4}),"captured length with live shifted slots/old tail");
}
void current_sets_old_cache_and_reentry() {
    Host h;const EntityId observer=2,changed=4;
    h.s.item(observer).affected[0].push(changed); // will be removed
    h.allowed[0][1]=true; // Nested notification must retain the newly-added key.
    for(unsigned color=0;color<4;++color) {
        const std::array<EntityId,1> one{changed};
        auto array=color==1?h.generated_item_arrays.make(one):h.generated_item_arrays.make_empty();
        check(h.generated_affected_arrays.publish(0,color,array)==arrays::Status::ok,"publish real old cache");
        h.fresh[0][color]={changed}; // deliberately differs from old color2/3
    }
    const auto old=h.generated_affected_arrays.value(0,2);
    bool nested=false;
    h.callback=[&](bool add,EntityId id,EntityId target,I64 color){if(add&&id==2&&color==1&&!nested){
        nested=true;h.s.item(target).placed=true;
        h.rule_dynamic_add_type(target,I64{25},id); // synchronous nested notify
    }};
    h.rule_dynamic_base_on_item_type_changed(observer,changed);
    check(nested&&h.generated_dynamic_types.has_grant(changed-2,25,observer),"callback may reenter canonical mutation/notify");
    check(!h.s.item(observer).affected[0].contains(changed)&&h.s.item(observer).affected[1].contains(changed),"current erase/add reflected");
    check(!h.s.item(observer).affected[2].contains(changed)&&h.generated_affected_arrays.value(0,2).same_storage(old)&&arrays::size(old).value==0,"old published Array not invalidated by live type change");
    check(h.rule_dynamic_current_affected_erase(observer,changed,I64{3}),"Source erase missing is Booltrue");
    h.react=[&](EntityId id,EntityId target){if(id==observer){h.rule_dynamic_current_affected_erase(id,target,I64{1});return false;}return true;};
    h.rule_dynamic_base_on_item_type_changed(observer,changed);
    check(!h.rule_dynamic_current_affected_contains(observer,changed,I64{1}),"actual reaction false skips base re-add");
}
void capacity_and_fixed_null_domains() {
    Host h(dynamic_types::Limits{3,0,1,1});
    h.s.item(2).placed=true;h.rule_dynamic_add_type(2,I64{22},EntityId{3});
    check(!h.valid&&h.visits.empty()&&h.generated_dynamic_types.key_count(0)==0,"failed resource mutation cannot notify or publish truth");
    Host missing;check(!missing.rule_dynamic_has_type_from(no_entity,I64{22},EntityId{3})&&!missing.valid,"Null owner Bool getter is unsupported,not successfulfalse");
    Host null_mutators;null_mutators.rule_dynamic_add_type(no_entity,22,no_entity);null_mutators.rule_dynamic_remove_type(no_entity,22,no_entity);null_mutators.rule_dynamic_clear_types(no_entity);
    check(null_mutators.valid,"Null void receiver remains noop");
}
}
int main(){try{
    canonical_types_and_null_grantor();mutation_notification_facts_and_live_inventory();
    current_sets_old_cache_and_reentry();capacity_and_fixed_null_domains();
    std::printf("{\"passed\":true,\"checks\":%u,\"battles\":0,\"source_equivalence_claimed\":false}\n",checks);return 0;
}catch(const std::exception& e){std::fprintf(stderr,"dynamic_type_atoms: %s (%u)\n",e.what(),checks);return 1;}}
