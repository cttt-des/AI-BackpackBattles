#include "../runtime/damage_runtime.hpp"
#include "../generator/origin_ref.hpp"
#include "../generator/typed_arrays.hpp"
#include <cstdio>
#include <stdexcept>
using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool value,const char* label) {++checks;if(!value)throw std::runtime_error(label);}
struct Host {
    damage::Source owned{};
    damage::Pool<8> pool;
    EntityId removed=no_entity;I64 amount=0;EventId parent=0;
    // Peripheral handle resolver follows the separately audited existing
    // owned/result protocol. The new getter and real Pool/Array code are used.
    damage::Source& rule_source_handle_state_assume_valid_nonnull(DamageId source) {
        if(source>=2)return owned;
        return pool.get(static_cast<DamageId>(-I64(source)-I64{2})).source;
    }
    void rule_external_remove_block_more(EntityId item,I64 value,EventId event) {removed=item;amount=value;parent=event;}
#include "../generator/source_origin_atoms.inc"
};
}
int main() {
    try {
        Host h;h.owned.origin=2;
        const auto outer=h.pool.allocate(h.owned,0);
        h.owned.origin=3;
        check(origin_equal_entity(h.rule_source_origin_ref(2),3),"owned getter sees current owned Source");
        check(origin_equal_entity(h.rule_source_origin_ref(-2-outer),2),"Result getter reads independent copied Source");
        const auto inner=h.pool.allocate(h.owned,1);h.pool.get(inner).source.origin=4;
        check(origin_equal_entity(h.rule_source_origin_ref(-2-outer),2),"nested Source cannot overwrite outer copy");
        check(origin_equal_entity(h.rule_source_origin_ref(-2-inner),4),"nested Source uses its own copied origin");
        check(origin_is_null(h.rule_source_origin_ref(no_damage)),"Null Source property returns Source Null");
        h.owned.origin=no_entity;check(origin_is_null(h.rule_source_origin_ref(2)),"Null origin normalizes without fabricated Item");
        arrays::Store<EntityId> arrays;
        const EntityId entries[]{2,3,no_entity,2};const auto made=arrays.make(entries);check(bool(made),"actual ItemArray producer");
        check(h.rule_source_origin_in_items(made.value,OriginRef::item(2)),"actual Item identity membership");
        check(!h.rule_source_origin_in_items(made.value,OriginRef::item(4)),"different Item remains absent");
        check(h.rule_source_origin_in_items(made.value,OriginRef::none()),"real Null item element matches Null origin");
        check(!h.rule_source_origin_in_items({},OriginRef::none()),"Null array remains false membership");
        check(!h.rule_source_origin_in_items(made.value,OriginRef::buff(2)),"Int stack2 never aliases Item entity2");
        for(EntityId character=0;character<2;++character) {
            h.owned.origin=character;const auto origin=h.rule_source_origin_ref(2);
            check(origin.kind==events::OriginKind::entity&&origin.entity==character&&origin_truth(origin),"both Characters remain true identities,including zero");
            check(!h.rule_source_origin_in_items(made.value,origin),"Character is not an ItemArray member");
        }
        // Only a real Item-signal projection may call this adapter.
        h.rule_source_origin_remove_block_item_signal(OriginRef::item(3),17);
        check(h.removed==3&&h.amount==17&&h.parent==no_event,"Piercing forwards actual attacker Item,Int amount and Source default Null parent");
        std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"new Source-origin getter/consumers with real Pool and typed Array;peripheral resolver/removeBlock endpoint,not battle admission\"}\n",checks);return 0;
    }catch(const std::exception& e){std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,e.what());return 1;}
}
