#include "../runtime/dynamic_type_ledger.hpp"
#include <cstdio>
#include <limits>
#include <stdexcept>

using namespace static_v1;
namespace l=static_v1::dynamic_types;
namespace a=static_v1::arrays;
namespace {
unsigned checks=0;
void check(bool value,const char* label){++checks;if(!value)throw std::runtime_error(label);}
void duplicate_grants_and_ordered_erase() {
    l::Runtime ledger;check(ledger.reset(3)==l::Status::ok,"reset actual owners");
    check(ledger.materialized_owners()==0&&!ledger.has_type(0,I64{22}),"fresh-empty owners do not materialize Nodes");
    a::Store<I64> arrays;
    auto empty=ledger.keys(0,arrays),empty_again=ledger.keys(0,arrays);
    check(bool(empty)&&!empty.value.is_null()&&a::size(empty.value).value==0,"empty ledger keys is fresh real Array,not Source Null");
    check(!empty.value.same_storage(empty_again.value)&&ledger.materialized_owners()==0,"fresh keys need no owner Node");
    auto first=ledger.add(0,I64{22},EntityId{2});
    check(bool(first)&&first.value.created_key&&first.value.materialized_owner&&first.value.grant_count==1,"first grant facts");
    const auto* token=ledger.observe(0).storage_identity();
    auto duplicate=ledger.add(0,I64{22},EntityId{2});
    check(bool(duplicate)&&!duplicate.value.created_key&&!duplicate.value.materialized_owner&&duplicate.value.grant_count==2,"same grantor duplicate retained");
    ledger.add(0,I64{22},EntityId{3});
    auto grants=ledger.observe(0).grants(0);
    check(grants.size()==3&&grants[0]==2&&grants[1]==2&&grants[2]==3,"grantor append order");
    auto remove=ledger.remove(0,I64{22},EntityId{2});
    check(bool(remove)&&remove.value.removed_grant&&!remove.value.erased_key&&remove.value.remaining_grants==2,"only first duplicate removed");
    grants=ledger.observe(0).grants(0);
    check(grants[0]==2&&grants[1]==3&&ledger.has_grant(0,I64{22},EntityId{2}),"second duplicate still present");
    ledger.remove(0,I64{22},EntityId{2});
    remove=ledger.remove(0,I64{22},EntityId{2});
    check(!remove.value.removed_grant&&!remove.value.erased_key&&remove.value.remaining_grants==1,"absent grant does not remove another instance");
    ledger.add(0,I64{25},EntityId{4});
    auto before=ledger.keys(0,arrays);check(bool(before),"snapshot before erase");
    remove=ledger.remove(0,I64{22},EntityId{3});
    check(remove.value.removed_grant&&remove.value.erased_key&&!ledger.has_type(0,I64{22}),"last grant deletes key");
    check(ledger.observe(0).storage_identity()==token,"last-key erase retains canonical owner Node");
    ledger.add(0,I64{22},EntityId{5});
    auto order=ledger.keys(0,arrays);check(bool(order),"snapshot after re-add");
    check(a::at(order.value,I64{0}).value==25&&a::at(order.value,I64{1}).value==22,"re-added key is appended at end");
    check(a::at(before.value,I64{0}).value==22&&a::at(before.value,I64{1}).value==25,"old key snapshot independent of erase/re-add");
    auto cleared=ledger.clear(0);
    check(bool(cleared)&&cleared.value.keys_removed==2&&ledger.key_count(0)==0,"clear facts only");
    check(ledger.observe(0).storage_identity()==token&&ledger.materialized_owners()==1,"clear preserves owner identity without allocation/reset");
    check(a::size(order.value).value==2,"clear does not mutate old keys Array");
    ledger.add(0,I64{26},EntityId{6});
    check(ledger.key_count(0)==1&&ledger.observe(0).key(0)==26,"clear does not revive old keys/grants");
    check(ledger.clear(2).value.keys_removed==0&&ledger.materialized_owners()==1,"clear untouched owner stays sparse empty");
}
void null_identity_and_full_integer_keys() {
    l::Runtime ledger;ledger.reset(2);
    const I64 low=std::numeric_limits<I64>::min(),high=std::numeric_limits<I64>::max();
    ledger.add(0,low,no_entity);ledger.add(0,low,EntityId{2});ledger.add(0,low,no_entity);
    check(ledger.has_grant(0,low,no_entity)&&ledger.has_grant(0,low,EntityId{2}),"Source Null grantor distinct from Item instance");
    auto removed=ledger.remove(0,low,no_entity);
    check(removed.value.remaining_grants==2&&ledger.has_grant(0,low,no_entity),"Null duplicates obey first-erase too");
    const auto view=ledger.observe(0);
    check(view.grants(0)[0]==2&&view.grants(0)[1]==no_entity,"Null is a value,not a missing slot");
    ledger.add(0,high,EntityId{3});ledger.add(0,I64{0},EntityId{4});
    check(ledger.key_count(0)==3&&ledger.has_type(0,low)&&ledger.has_type(0,high)&&ledger.has_type(0,I64{0}),"full-width I64 keys without a type mask/range guard");
    check(!ledger.has_type(1,low)&&!ledger.has_grant(1,low,no_entity),"other empty owner does not inherit Null grantor");
}
void sparse_nodes_growth_snapshots_and_reset() {
    l::Runtime ledger;check(ledger.reset(1100)==l::Status::ok,"larger actual owner prefix");
    ledger.add(900,I64{22},EntityId{902});
    const auto* token=ledger.observe(900).storage_identity();
    a::Store<I64> arrays;auto old=ledger.keys(900,arrays);
    for(std::size_t owner=0;owner<1024;++owner)if(owner!=900)
        check(bool(ledger.add(owner,I64{25},EntityId(owner+2))),"grow actual sparse Node pool");
    check(ledger.observe(900).storage_identity()==token&&ledger.has_grant(900,I64{22},EntityId{902}),"owner Node stable across pool growth");
    for(I64 type=1000;type<1512;++type)check(bool(ledger.add(900,type,EntityId{903})),"grow actual type entries");
    check(ledger.observe(900).storage_identity()==token&&ledger.grant_count(900,I64{22})==1,"Node stable through entry growth");
    check(a::size(old.value).value==1&&a::at(old.value,I64{0}).value==22,"keys snapshot excludes later keys");
    const auto before=ledger.materialized_owners(),retained=ledger.retained_nodes();
    check(before==1024&&retained==1024,"only touched owners materialize");
    check(ledger.reset(2)==l::Status::ok,"shrink clears ALL old touched owners including 900");
    check(ledger.owner_count()==2&&ledger.materialized_owners()==0&&ledger.retained_nodes()==retained,"reset does not materialize or scan retained spare Nodes");
    check(ledger.key_count(0)==0&&ledger.key_count(1)==0,"new smaller prefix fresh empty");
    check(a::size(old.value).value==1&&a::at(old.value,I64{0}).value==22,"independent keys Array survives ledger-only reset");
    // No old OwnerView/span is dereferenced after ANY mutation/reset.
    check(ledger.reset(1100)==l::Status::ok,"regrow old owner slots");
    check(!ledger.has_type(900,I64{22})&&ledger.grant_count(900,I64{1000})==0,"high old owner cannot resurrect grants");
    auto fresh=ledger.add(900,I64{28},EntityId{904});
    check(fresh.value.created_key&&fresh.value.materialized_owner&&fresh.value.grant_count==1,"new battle logical owner is fresh");
    check(ledger.key_count(900)==1&&!ledger.has_type(900,I64{22}),"reused spare entries stay outside active prefix");
    auto keys=ledger.keys(900,arrays);check(bool(keys),"new key snapshot");
    a::clear(keys.value);
    check(ledger.has_type(900,I64{28})&&a::size(old.value).value==1,"mutating keys Array aliases neither ledger nor prior keys");
    check(ledger.reset(0)==l::Status::ok&&ledger.owner_count()==0&&ledger.materialized_owners()==0,"empty battle clears previous high touched owner");
    check(ledger.reset(1100)==l::Status::ok&&!ledger.has_type(900,I64{28}),"regrow after empty battle cannot revive grants");
}
void resource_failures_do_not_publish_truncation() {
    l::Runtime ledger(l::Limits{4,1,2,2});
    check(ledger.reset(4)==l::Status::ok,"resource test reset");
    ledger.add(0,I64{22},EntityId{2});ledger.add(0,I64{22},EntityId{2});
    a::Store<I64> arrays;auto old=ledger.keys(0,arrays);
    auto failed=ledger.add(0,I64{22},EntityId{3});
    check(!failed&&failed.status==l::Status::capacity&&ledger.grant_count(0,I64{22})==2,"grant capacity returns failure without append/truncation");
    check(!ledger.has_grant(0,I64{22},EntityId{3}),"failed grant not visible");
    check(bool(ledger.add(0,I64{25},EntityId{4})),"second actual key fits");
    failed=ledger.add(0,I64{26},EntityId{5});
    check(!failed&&ledger.key_count(0)==2&&!ledger.has_type(0,I64{26}),"key capacity preserves existing ordered keys");
    failed=ledger.add(1,I64{22},EntityId{6});
    check(!failed&&ledger.materialized_owners()==1&&ledger.key_count(1)==0,"owner capacity publishes no partial owner");
    check(ledger.reset(5)==l::Status::capacity,"oversize reset explicitly fails");
    check(ledger.owner_count()==4&&ledger.key_count(0)==2&&ledger.grant_count(0,I64{22})==2,"failed reset preserves old live state");
    check(a::size(old.value).value==1&&a::at(old.value,I64{0}).value==22,"resource failure does not corrupt prior snapshot");
    ledger.remove(0,I64{22},EntityId{2});
    check(bool(ledger.add(0,I64{22},EntityId{3}))&&ledger.grant_count(0,I64{22})==2,"removed grant releases logical grant capacity");
    ledger.clear(0);
    check(!ledger.add(1,I64{22},EntityId{6}),"clear keeps touched owner header charged");
    check(ledger.reset(2)==l::Status::ok&&bool(ledger.add(1,I64{22},EntityId{6})),"battle reset releases actual owner prefix");
    l::Runtime no_keys(l::Limits{1,1,0,2});no_keys.reset(1);
    check(!no_keys.add(0,I64{0},no_entity)&&no_keys.materialized_owners()==0,"zero key capacity no fake successful owner");
    l::Runtime no_grants(l::Limits{1,1,2,0});no_grants.reset(1);
    check(!no_grants.add(0,I64{0},no_entity)&&no_grants.key_count(0)==0,"zero grant capacity no fake Null grant");
}
} // namespace
int main() {
    try {
        duplicate_grants_and_ordered_erase();null_identity_and_full_integer_keys();
        sparse_nodes_growth_snapshots_and_reset();resource_failures_do_not_publish_truncation();
        std::printf("{\"passed\":true,\"checks\":%u,\"battles\":0,\"source_equivalence_claimed\":false}\n",checks);
        return 0;
    } catch(const std::exception& error) {
        std::fprintf(stderr,"dynamic_type_ledger: %s (checks=%u)\n",error.what(),checks);return 1;
    }
}
