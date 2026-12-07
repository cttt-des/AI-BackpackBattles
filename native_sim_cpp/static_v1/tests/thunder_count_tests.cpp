// Real geometry/state/ItemIndexStore and production bridge. This is not a
// generated Thunder leaf or a full battle. Source scalar reference covers
// ONLY Float/Int/Null multiplication,+/-,annotated Float coercion.
#include "../runtime/lifecycle.hpp"
#include "../runtime/affected_array_cache.hpp"
#include "../runtime/numeric.hpp"
#include "../generator/typed_dicts.hpp"
#include <array>
#include <bit>
#include <cstdio>
#include <functional>
#include <memory>
#include <stdexcept>
#include <vector>
#include <xmmintrin.h>
using namespace static_v1;
namespace d=static_v1::dicts;
namespace {
unsigned checks=0;
void check(bool ok,const char* why){++checks;if(!ok)throw std::runtime_error(why);}
bool bits(F64 a,F64 b){return std::bit_cast<std::uint64_t>(a)==std::bit_cast<std::uint64_t>(b);}
bool same_rng(const RngStream&a,const RngStream&b){return a.pcg.state==b.pcg.state&&a.pcg.inc==b.pcg.inc&&a.current_seed==b.current_seed&&a.inc==b.inc&&a.randomized_flag==b.randomized_flag;}
struct Host {
    enum class Domain{capacity,unsupported};
    std::unique_ptr<battle::BattleState> owner=std::make_unique<battle::BattleState>();
    battle::BattleState& s=*owner;
    d::ItemIndexStore generated_item_index_dicts;
    d::Status generated_dict_status=d::Status::ok;
    arrays::Store<EntityId> generated_item_arrays;
    affected_array_cache::Runtime generated_affected_arrays;
    d::ItemIndexDict current{};
    bool failed=false;unsigned last_error=0,snapshots=0;
    std::vector<EntityId> snapshot_receivers;
    std::function<void()> on_first_snapshot;
    explicit Host(d::Limits limits={}):generated_item_index_dicts(limits){
        check(s.reset(12),"real owning ItemState storage");s.item_count=12;
        check(generated_affected_arrays.reset(12),"actual affected-array cache");
        s.rng.core=RngStream::seeded(42);s.rng.math=RngStream::seeded(49);
        for(EntityId id=2;id<14;++id){auto& i=s.item(id);i.id=id;i.item_id=516;i.side=id<8?0:1;i.placed=false;}
        s.item(2).item_id=470;
        current=rule_item_index_dict_empty(); // real Source constructor header
    }
    void stop(Domain,unsigned code,EntityId=no_entity){failed=true;last_error=code;}
    void rule_array_status(arrays::Status status){check(status==arrays::Status::ok,"actual Array allocation");}
// BEGIN PRODUCTION DICT HELPERS
void rule_dict_status(dicts::Status status) {
    if(status==dicts::Status::ok)return;
    // One sticky failure covers all Stores and key-snapshot allocation.
    // Subsequent operations cannot clear it or allocate more headers.
    if(generated_dict_status==dicts::Status::ok)generated_dict_status=status;
    const auto first=generated_dict_status;
    const bool resource=first==dicts::Status::allocation_failure||first==dicts::Status::capacity;
    stop(resource?Domain::capacity:Domain::unsupported,860+unsigned(first));
}

template<class T> static T rule_dict_failure_payload() {
    // Failure-only return;Runtime.good() is false. In particular never invent
    // Character0 as an object result after a failed resource operation.
    if constexpr(std::is_same_v<T,EntityId>)return no_entity;
    else return T{};
}

template<class T> T rule_dict_value(dicts::Result<T> result) {
    if(generated_dict_status!=dicts::Status::ok)return rule_dict_failure_payload<T>();
    if(!result) {rule_dict_status(result.status);return rule_dict_failure_payload<T>();}
    return result.value;
}

bool rule_dict_ready() const noexcept {return generated_dict_status==dicts::Status::ok;}

dicts::ItemIndexDict rule_item_index_dict_empty() {
    if(!rule_dict_ready())return {};
    return rule_dict_value(generated_item_index_dicts.make_empty());
}

template<class K,class V> requires dicts::Family<K,V>
void rule_dict_set(dicts::Ref<K,V> dict,K key,V value) {
    // Source operands have ALREADY been evaluated by generated ANF. Exact V
    // copy here performs no I64->F64 coercion,rounding,FP arithmetic or RNG.
    if(rule_dict_ready())rule_dict_status(dicts::set(dict,key,value));
}
// END PRODUCTION DICT HELPERS
    EntityId rule_character(EntityId self){
        ++snapshots;snapshot_receivers.push_back(self);
        if(snapshots==1&&on_first_snapshot)on_first_snapshot();return s.item(self).side;
    }
// BEGIN PRODUCTION SPEED HELPERS
bool finite(double,EntityId=no_entity) const { return true; }

void add_speed(EntityId id, double amount) { if (finite(amount, id)) s.item(id).speed_scale += amount; }

template<class N> void rule_gem_item_add_speed(EntityId object,N amount) {
    if(object==no_entity)return;
    add_speed(object,numeric::as_float(amount));
}

template<class N>
void rule_scalar_reduce_speed(EntityId self,N amount) {
    static_assert(numeric::is_scalar<N>);
    if(self==no_entity)return;
    auto& item=s.item(self);
    item.speed_scale=numeric::sub(item.speed_scale,amount);
    // The two default-player tooltip snapshots each resolve virtual character
    // AFTER mutation. Their remaining playerId/eventNum reads and empty hook
    // have no state, numeric operation, RNG or emitted event in this domain.
    (void)rule_character(self);
    (void)rule_character(self);
}
// END PRODUCTION SPEED HELPERS
#include "../generator/thunder_count_atoms.inc"
    // Only qualification/dispatch endpoints are fixture. These actual base
    // adjacency functions are copied from host_methods;their tokens are pinned.
    bool rule_can_affect(EntityId self,EntityId target,std::uint8_t color){return s.item(self).item_id==470&&color==3&&s.meta(target).cooldown>0;}
    void rule_affected_added(EntityId,EntityId,std::uint8_t){}
    bool rule_is_item_affected(EntityId self,EntityId target,std::uint8_t color) {
    if(s.meta(target).is_bag||!rule_can_affect(self,target,color))return false;
    return geometry::intersects(geometry::cached_points(s,self,color),s.sides[s.item(self).side],s.item(target).occupied);
}
    void rule_base_item_added(EntityId self,EntityId target) {
    auto& i=s.item(self);bool add[4];
    // Query all four colors BEFORE the first synchronous callback.
    for(std::uint8_t color=0;color<4;++color)
        add[color]=!i.affected[color].contains(target)&&rule_is_item_affected(self,target,color);
    for(std::uint8_t color=0;color<4;++color)if(add[color]) {
        if(!i.affected[color].push_unique(target)){stop(Domain::capacity,201,self);return;}
        rule_affected_added(self,target,color);
    }
}
    void rule_cache_affected_items_for_combat(EntityId self) {
    auto& i=s.item(self);
    // Source currentAffectedItems[color].keys() creates and publishes a NEW
    // Array per color. Do not mutate old headers or atomically swap all four.
    // The FixedLists here remain the CURRENT adjacency dictionaries only.
    for(unsigned color=0;color<4;++color) {
        auto keys=generated_item_arrays.make(std::span<const EntityId>{i.affected[color].values,i.affected[color].count});
        const auto status=generated_affected_arrays.publish(self-2,color,keys);
        if(status!=arrays::Status::ok){rule_array_status(status);return;}
        i.affected_cached=true;
    }
}
    bool can_affect(EntityId self,EntityId target,std::uint8_t color){return rule_can_affect(self,target,color);}
    battle::Result affected_added(battle::BattleState&,EntityId,EntityId,std::uint8_t){return battle::success(battle::Phase::Placement);}
    battle::Result added(battle::BattleState&,EntityId){return battle::success(battle::Phase::Placement);}
    void item_added(EntityId self,EntityId target){rule_base_item_added(self,target);}
};
#if defined(__GNUC__) && !defined(__clang__)
#define TH_ENTRY __attribute__((noinline,noipa))
#elif defined(_MSC_VER)
#define TH_ENTRY __declspec(noinline)
#else
#define TH_ENTRY __attribute__((noinline))
#endif
// Scalar-domain projection of frozen gd_mul/gd_add/sub slow Null branches,
// and gd_coerce_float. No GdCtx/Variant/scene equivalence is claimed here.
struct SourceArg {bool is_null;F64 number;};
TH_ENTRY SourceArg source_product(F64 scale,bool present,I64 count){
    if(!present)return {true,0.0};return {false,scale*static_cast<F64>(count)};
}
TH_ENTRY void reference(Host& h,bool reduce,F64 scale,d::ItemIndexDict dict,EntityId key,EntityId target){
    const auto value=d::lookup(dict,key);
    const SourceArg arg=source_product(scale,bool(value),value.value);
    if(target==no_entity)return;
    auto& speed=h.s.item(target).speed_scale;
    if(arg.is_null)speed=0.0;
    else if(reduce)speed=speed-arg.number;
    else speed=speed+arg.number;
    (void)h.rule_character(target);(void)h.rule_character(target);
}
TH_ENTRY void actual(Host& h,bool reduce,F64 scale,d::ItemIndexDict dict,EntityId key,EntityId target){
    if(reduce)h.rule_thunder_count_speed<true>(scale,dict,key,target);
    else h.rule_thunder_count_speed<false>(scale,dict,key,target);
}
void csr_matrix(unsigned saved){
    for(unsigned mode=0;mode<16;++mode){
        const unsigned csr=(saved&~(0x6000u|0x8040u|0x3fu))|((mode&3u)<<13)|((mode&4u)?0x8000u:0)|((mode&8u)?0x40u:0);
        for(bool reduce:{false,true})for(bool present:{false,true})for(EntityId target:{EntityId{3},no_entity})
        for(F64 before:{-3.25,0x1p53,0x1p-1022,-0.0})for(F64 raw_scale:{0.2,-0.2,0.0,-0.0,0x1p-1074}){
            Host a,b;a.s.item(3).speed_scale=b.s.item(3).speed_scale=before;
            if(present){a.rule_dict_set(a.current,EntityId{3},I64{3});b.rule_dict_set(b.current,EntityId{3},I64{3});}
            volatile F64 scale=raw_scale;
            const auto core=a.s.rng.core,math=a.s.rng.math;
            _mm_setcsr(csr);actual(a,reduce,scale,a.current,3,target);const auto acsr=_mm_getcsr();
            _mm_setcsr(csr);reference(b,reduce,scale,b.current,3,target);const auto bcsr=_mm_getcsr();
            check(acsr==bcsr,"whole CSR matches exact scalar/Null chain,including Null-target argument FP");
            check(bits(a.s.item(3).speed_scale,b.s.item(3).speed_scale),"Float field bits match after present/missing");
            check(a.snapshots==b.snapshots&&a.snapshots==(target==no_entity?0u:2u),"two live snapshots after store only");
            check(same_rng(core,a.s.rng.core)&&same_rng(math,a.s.rng.math)&&!a.failed,"bridge consumes no RNG/false errors");
        }
    }
    _mm_setcsr(saved);
}
void count_and_aliases(){
    Host h;auto initial=h.current;check(!initial.is_null()&&d::size(initial).value==0,"fresh Source ctor header");
    auto& side=h.s.sides[0];side.cells={{0,0},{1,0},{2,0},{1,0},{9,9},{2,0}};
    h.s.item(2).placed=true;h.s.item(2).affected_cells[3]={1,5};
    check(battle::spatial_set(side.filled_cells,{1,0},3)&&battle::spatial_set(side.filled_cells,{2,0},4),"actual spatial map");
    // target3 deliberately has no cooldown:count producer has NO qualification.
    h.s.item(3).item_id=101;
    auto first=h.rule_thunder_count(2);check(!first.same_storage(initial),"prepare allocates new header");
    check(first.node->length==2&&first.node->slots[0].key==3&&first.node->slots[1].key==4,"first successful cell key order");
    check(d::lookup(first,EntityId{3}).value==2&&d::lookup(first,EntityId{4}).value==2,"duplicate/multicell counts,spatial miss skipped");
    h.current=first;auto second=h.rule_thunder_count(2);check(!second.same_storage(first)&&d::lookup(first,EntityId{3}).value==2,"repeat rebind leaves old alias unchanged");
    h.s.item(2).placed=false;h.s.item(2).side=1;
    auto empty=h.rule_thunder_count(2);check(!empty.is_null()&&empty.node->length==0&&!empty.same_storage(second),"unplaced actor fresh empty,not opponent fresh packed span");
    // Supplemental geometry-protocol stress,not an assertion that Source470
    // currently materializes an unplaced None-recipe record:if a cached record
    // exists,the original unplaced fallback selects PLAYER,not its own side.
    auto& record=h.s.sides[1].computed_geometry.emplace_back();
    record.cache_materialized=true;record.cached_points[3]={{1.0,0.0}};
    h.s.item(2).computed_geometry_slot=static_cast<std::uint32_t>(h.s.sides[1].computed_geometry.size());
    check(battle::spatial_set(h.s.sides[1].filled_cells,{1,0},8),"different opponent spatial value");
    auto player_fallback=h.rule_thunder_count(2);
    check(d::lookup(player_fallback,EntityId{3}).value==1&&d::lookup(player_fallback,EntityId{8}).status==d::Status::missing_key,"unplaced cached geometry uses player grid fallback");
    Host fail_nodes(d::Limits{1,10});auto old=fail_nodes.current;check(fail_nodes.rule_thunder_count(2).is_null()&&fail_nodes.failed&&!old.is_null(),"sticky header failure,no partial success");
    Host fail_entries(d::Limits{10,1});fail_entries.s.item(2).placed=true;fail_entries.s.item(2).affected_cells[3]={0,2};
    fail_entries.s.sides[0].cells={{1,0},{2,0}};
    check(battle::spatial_set(fail_entries.s.sides[0].filled_cells,{1,0},3)&&battle::spatial_set(fail_entries.s.sides[0].filled_cells,{2,0},4),"entry resource setup");
    check(fail_entries.rule_thunder_count(2).is_null()&&fail_entries.failed,"partial internal count not returned as success");
    // Read current field per call;first pair of snapshots can rebind it. The
    // following independent call observes new header and new scalar value.
    Host live;live.rule_dict_set(live.current,EntityId{3},I64{2});auto prior=live.current;
    auto replacement=live.rule_item_index_dict_empty();live.rule_dict_set(replacement,EntityId{4},I64{3});
    F64 scale=0.2;live.on_first_snapshot=[&]{live.current=replacement;scale=0.5;};
    actual(live,false,scale,live.current,3,3);check(live.s.item(3).speed_scale==0.4,"first old header product");
    actual(live,false,scale,live.current,3,3);check(bits(live.s.item(3).speed_scale,0.0),"live rebind missing resets nonzero to +0");
    actual(live,false,scale,live.current,4,4);check(live.s.item(4).speed_scale==1.5&&d::lookup(prior,EntityId{3}).value==2,"later present recovers,old alias intact");
}
void overlapping_cabi_counterexample(){
    std::array<bool,catalog::kItemCount> support{};support.fill(true); // input validator only,not backend admission
    std::array<abi::PackedItem,3> items{};
    for(auto& i:items){i.crafted=-1;i.n_sockets=-1;i.n_occupied=i.n_collision=1;for(auto& g:i.gems)g=-1;}
    items[0].item_id=470;items[0].n_affected_groups=1;items[1].item_id=items[2].item_id=516;
    items[1].occupied_off=items[2].occupied_off=1;
    std::array<std::int16_t,4> xy{0,0,1,0};abi::PackedAffectedGroup group{3,1,1};
    abi::PackedSide side{},other{};side.char_class=other.char_class=0;
    side.health=other.health=10000;side.stamina=other.stamina=100;
    side.base_max_stamina=other.base_max_stamina=100;side.snapshot_stamina=other.snapshot_stamina=-1;
    side.items=items.data();side.n_items=3;side.cells_xy=xy.data();side.affected_groups=&group;
    abi::BattleOptions options{};options.seed=1;options.max_time=90;options.custom_health_multiplier=100;
    input::SceneView view;
    check(bool(input::validate_scene({&side,{3,2,1,0}},{&other,{}},&options,{support,catalog::kDefaultSockets},{},view)),"actual legal CABI has no overlap rejection");
    Host h;auto& cells=h.s.sides[0].cells;cells={{0,0},{1,0}};
    for(EntityId id:{EntityId{2},EntityId{3},EntityId{4}}){h.s.item(id).occupied={id==2?0u:1u,1};h.s.item(id).collision={0,1};}
    h.s.item(2).affected_cells[3]={1,1};
    for(EntityId id:{EntityId{2},EntityId{3},EntityId{4}})check(bool(battle::place_item(h.s,id,h)),"actual lifecycle placement with duplicate occupied cells");
    check(h.s.item(2).affected[3].count==2&&h.s.item(2).affected[3][0]==3&&h.s.item(2).affected[3][1]==4,"Source adjacency retains both overlapping actors");
    h.rule_cache_affected_items_for_combat(2);auto array=h.generated_affected_arrays.value(0,3);auto capture=arrays::capture(array).value;
    check(capture.length==2&&arrays::captured_at_assume_in_range(capture,0)==3,"actual cached array preserves old target");
    h.current=h.rule_thunder_count(2);
    check(d::lookup(h.current,EntityId{3}).status==d::Status::missing_key&&d::lookup(h.current,EntityId{4}).value==1,"count map contains only final spatial winner");
    h.s.item(3).speed_scale=4.0;actual(h,false,0.2,h.current,3,3);
    check(bits(h.s.item(3).speed_scale,0.0)&&!h.failed,"legal missing key is Null chain,not count0 or error");
    auto old_array=array;h.rule_cache_affected_items_for_combat(2);
    check(!old_array.same_storage(h.generated_affected_arrays.value(0,3))&&arrays::captured_at_assume_in_range(capture,1)==4,"cached-array aliases survive repeat publication");
}
}
int main(){const auto saved=_mm_getcsr();try{csr_matrix(saved);count_and_aliases();overlapping_cabi_counterexample();_mm_setcsr(saved);
    std::printf("{\"passed\":true,\"checks\":%u,\"mxcsr_modes\":16,\"scope\":\"real count/Dict/geometry and two scalar bridges;mock actor/qualification,not whole470\"}\n",checks);return 0;
}catch(const std::exception& e){_mm_setcsr(saved);std::fprintf(stderr,"%s\n",e.what());return 1;}}
