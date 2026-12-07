// Actual startup runtime + actual frozen gd_rt priority-sort function below.
// Mock endpoints are typed priority/item callbacks and replay hooks,not leaves.
// No DLL/equivalence claim. Root alone compiles/runs this component.
#include "../runtime/startup_runtime.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <cstdio>
#include <functional>
#include <memory>
#include <stdexcept>
#include <vector>
#include <xmmintrin.h>
using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool ok,const char* why){++checks;if(!ok)throw std::runtime_error(why);}
bool same_rng(const RngStream& a,const RngStream& b){return a.pcg.state==b.pcg.state&&a.pcg.inc==b.pcg.inc&&
    a.current_seed==b.current_seed&&a.inc==b.inc&&a.randomized_flag==b.randomized_flag;}
struct Host {
    std::unique_ptr<battle::BattleState> storage=std::make_unique<battle::BattleState>();
    battle::BattleState& s=*storage;
    std::unique_ptr<startup::Runtime> startup_owner=std::make_unique<startup::Runtime>();
    startup::Runtime& runtime=*startup_owner;
    std::vector<I64> priorities;
    std::vector<EntityId> priority_reads,hidden,prepared;
    std::vector<unsigned> character_order;
    std::function<void(EntityId)> on_prepare;
    bool okay=true;
    unsigned restores=0,critical=0;
    explicit Host(std::size_t allocated):priorities(allocated+2) {
        check(s.reset(allocated),"actual ItemState owner allocation");s.schema_version=1;s.phase=battle::Phase::AfterAssembly;
        s.options.seed=42;s.options.custom_health_multiplier=100;
        s.rng.core=RngStream::seeded(77);s.rng.math=RngStream::seeded(99);runtime.reset();
    }
    EntityId add(unsigned side){
        const auto id=static_cast<EntityId>(s.item_count+2);check(s.item_count<s.items.size(),"actual prefix not max-sized fixture");++s.item_count;
        battle::initialize_item_defaults(s.item(id),id);s.item(id).side=static_cast<std::uint8_t>(side);s.item(id).placed=true;s.item(id).meta_index=0;
        check(s.sides[side].inventory.push(id),"growing inventory push");return id;
    }
    battle::BattleState& state(){return s;}
    bool startup_ok(){return okay;}
#if defined(__GNUC__)
    __attribute__((noinline))
#endif
    I64 trigger_priority(EntityId id){priority_reads.push_back(id);return priorities[id];}
    void configure_replay_modes(bool,bool,int,F64){}
    void restore_engine_rng(const visual::EngineReplay&,bool){++restores;}
    void reset_critical_shake(){++critical;}
    bool prepare_hidden_log(std::span<const EntityId> values){hidden.assign(values.begin(),values.end());return true;}
    void character_prepare(std::uint8_t side){character_order.push_back(side);}
    void item_prepare(EntityId id){prepared.push_back(id);if(on_prepare)on_prepare(id);}
    void install(){startup::ReplayConfig replay;check(runtime.install_replay(*this,replay)==startup::Status::ok,"real replay-install phase");}
};
namespace frozen_priority {
// Mock only GdVal's already-admitted Int priority/Item identity endpoints.
// timer_watch is Null for this ordering Array;there is no watched timer mutation.
struct GdVal {I64 integer=0;EntityId value=no_entity;I64 as_int()const{return integer;}};
struct GdArr {std::uint32_t len;GdVal* data;void* timer_watch=nullptr;};
struct BattleCtx {Host* host;};
struct NativeTimerMutation {explicit NativeTimerMutation(void*){}};
inline constexpr int SYM_getTriggerPriority=0;
GdVal call_method(BattleCtx& c,const GdVal& item,int,const GdVal*,int){return {c.host->trigger_priority(item.value),no_entity};}
// BEGIN exact frozen gd_rt.cpp::godot_sort_custom_items. UTF8/LF SHA256:
// fb3376ca7fd126f26d5ffe7048cea5a7da085d55daec12ce88cf0e90859793c2
void godot_sort_custom_items(BattleCtx& ctx, GdArr* arr) {
    NativeTimerMutation native_mutation(arr?arr->timer_watch:nullptr);
    if (!arr || arr->len < 2) return;
    const uint32_t n = arr->len;
    struct Pair { int64_t key; GdVal val; };
    std::vector<Pair> pairs(n);
    for (uint32_t i = 0; i < n; ++i) {
        GdVal res = call_method(ctx, arr->data[i], SYM_getTriggerPriority, nullptr, 0);
        pairs[i] = {-res.as_int(), arr->data[i]};
    }
    if (n <= 16) {
        std::stable_sort(pairs.begin(), pairs.end(), [](const Pair& a, const Pair& b) { return a.key < b.key; });
        for (uint32_t i = 0; i < n; ++i) arr->data[i] = pairs[i].val;
        return;
    }

    auto adjust_heap = [&](int first, int hole, int length, Pair value) {
        int start = hole;
        int right = 2 * hole + 2;
        while (right < length) {
            int child = right - (pairs[first + right].key < pairs[first + right - 1].key ? 1 : 0);
            pairs[first + hole] = pairs[first + child];
            hole = child;
            right = 2 * hole + 2;
        }
        if (right == length) {
            pairs[first + hole] = pairs[first + right - 1];
            hole = right - 1;
        }
        while (hole > start) {
            int parent = (hole - 1) / 2;
            if (pairs[first + parent].key >= value.key) break;
            pairs[first + hole] = pairs[first + parent];
            hole = parent;
        }
        pairs[first + hole] = value;
    };

    auto heap_sort = [&](int first, int last) {
        int length = last - first;
        for (int hole = (length - 2) / 2; hole >= 0; --hole) {
            adjust_heap(first, hole, length, pairs[first + hole]);
        }
        for (int end = last - 1; end > first; --end) {
            Pair value = pairs[end];
            pairs[end] = pairs[first];
            adjust_heap(first, 0, end - first, value);
        }
    };

    auto partition_fn = [&](auto& self_fn, int first, int last, int depth) -> void {
        while (last - first > 16) {
            if (depth == 0) {
                heap_sort(first, last);
                return;
            }
            depth--;
            int64_t a = pairs[first].key;
            int64_t b = pairs[(first + last) / 2].key;
            int64_t c = pairs[last - 1].key;
            int64_t pivot = a < b ? (b < c ? b : (a < c ? c : a)) : (a < c ? a : (b < c ? c : b));
            int lo = first, hi = last;
            while (true) {
                while (pairs[lo].key < pivot) ++lo;
                --hi;
                while (pivot < pairs[hi].key) --hi;
                if (lo >= hi) break;
                std::swap(pairs[lo], pairs[hi]);
                ++lo;
            }
            self_fn(self_fn, lo, last, depth);
            last = lo;
        }
    };

    int bit_len = 32 - __builtin_clz(n);
    partition_fn(partition_fn, 0, static_cast<int>(n), (bit_len - 1) * 2);
    std::stable_sort(pairs.begin(), pairs.end(), [](const Pair& a, const Pair& b) { return a.key < b.key; });
    for (uint32_t i = 0; i < n; ++i) arr->data[i] = pairs[i].val;
}

// END exact frozen function. Its native partition is intentionally unstable.
std::vector<EntityId> sort(Host& host,const std::vector<EntityId>& input){
    std::vector<GdVal> values;values.reserve(input.size());for(auto id:input)values.push_back({0,id});
    GdArr array{static_cast<std::uint32_t>(values.size()),values.data(),nullptr};BattleCtx c{&host};
    godot_sort_custom_items(c,&array);std::vector<EntityId> result;result.reserve(values.size());for(const auto& value:values)result.push_back(value.value);return result;
}
}
std::vector<EntityId> view(const battle::ItemList& list){return {list.begin(),list.end()};}
void fill(battle::ItemList& list,const std::vector<EntityId>& values){list.clear();for(auto id:values)check(list.push(id),"actual dynamic order append");}
void native_sort_exact_frozen_and_wide() {
    for(unsigned count:{16u,17u,64u,65u,69u,70001u}){
        Host actual(69),reference(69);for(unsigned i=0;i<69;++i){actual.add(0);reference.add(0);}
        for(unsigned pattern=0;pattern<3;++pattern){
            std::vector<EntityId> input;input.reserve(count);
            for(unsigned i=0;i<count;++i)input.push_back(static_cast<EntityId>(2+(i*17u)%69u));
            for(unsigned id=2;id<71;++id){
                const I64 key=pattern==0?I64{0}:pattern==1?I64(id%7)-3:I64{9007199254740992LL}+I64(id%4);
                actual.priorities[id]=reference.priorities[id]=key;
            }
            actual.priority_reads.clear();reference.priority_reads.clear();battle::ItemList order;fill(order,input);
            const auto expected=frozen_priority::sort(reference,input);
            check(actual.runtime.sort_native(actual,order)==startup::Status::ok,"native sorter actual order capacity");
            check(view(order)==expected,"native keys/equal-key partition exactly match real frozen function at65/69/70001");
            check(actual.priority_reads==reference.priority_reads&&actual.priority_reads.size()==count,"one Source priority lookup per captured logical row");
        }
    }
    Host fail(2);fail.add(0);fail.add(0);fail.priorities[2]=std::numeric_limits<I64>::min();battle::ItemList order;
    check(order.push(2)&&order.push(3),"priority-domain fixture");
    check(fail.runtime.sort_native(fail,order)==startup::Status::priority_domain,"old Intmin negation domain retained");
}
void shuffles_preserve_full_streams_above64() {
    for(unsigned count:{65u,69u,70001u}){
        Host h(2);h.add(0);h.add(0);std::vector<EntityId> input;input.reserve(count);
        for(unsigned i=0;i<count;++i)input.push_back(static_cast<EntityId>(2+(i%2)));
        battle::ItemList order;fill(order,input);auto expected=input;auto core=h.s.rng.core,math=h.s.rng.math;
        for(std::int64_t i=static_cast<std::int64_t>(expected.size())-1;i>0;--i){const auto at=math.randi()%static_cast<std::uint32_t>(i+1);std::swap(expected[static_cast<std::size_t>(i)],expected[at]);}
        startup::Runtime::shuffle_math(h.s,order);check(view(order)==expected,"Math reverse shuffle exact above64");
        check(same_rng(h.s.rng.math,math)&&same_rng(h.s.rng.core,core),"Math stream full fields,Core untouched");
        fill(order,input);expected=input;core=h.s.rng.core;math=h.s.rng.math;
        for(std::uint32_t i=0;i+1<count;++i){const auto at=i+core.randi()%(count-i);std::swap(expected[i],expected[at]);}
        startup::Runtime::shuffle_core(h.s,order);check(view(order)==expected,"Core forward shuffle no uint16 wrap at70001");
        check(same_rng(h.s.rng.core,core)&&same_rng(h.s.rng.math,math),"Core stream full fields,Math untouched");
    }
}
void recorded_partial_duplicates_and_combined_wide() {
    Host h(2);h.add(0);h.add(1);std::vector<std::int32_t> p(70001,0),o(70003,0);
    h.s.sides[0].input.activation_order=p;h.s.sides[1].input.activation_order=o;
    auto core=h.s.rng.core;auto math=RngStream::seeded(h.s.options.seed);
    for(std::size_t i=0;i<p.size()-1+o.size()-1;++i)(void)math.randi();h.install();
    check(h.runtime.prepare_start(h),"recorded repeated AO larger than entities/65535");
    check(h.runtime.combined.count==140004&&h.s.ordered_items[0].count==70001&&h.s.ordered_items[1].count==70003,"no side/combined128 or uint16 truncation");
    check(h.hidden.size()==140004&&h.hidden[70000]==2&&h.hidden[70001]==3,"Player then Opponent exact duplicated order");
    check(h.priority_reads.empty()&&same_rng(h.s.rng.core,core)&&same_rng(h.s.rng.math,math),"recorded path binds/discards both n-1 shuffles,never sorts/Coredraws");
    const auto captured=h.runtime.combined.count;bool once=false;h.on_prepare=[&](EntityId){if(!once){
        once=true;h.runtime.combined[1]=3;const auto old=h.runtime.combined.values;const auto needed=h.runtime.combined.capacity()+1;
        while(h.runtime.combined.count<needed)check(h.runtime.combined.push(2),"prepare callback append");
        check(h.runtime.combined.values!=old,"actual owner backing reallocated");
    }};
    check(h.runtime.prepare_items(h)==startup::Status::ok,"actual prepare loop with wide captured count");
    check(h.prepared.size()==captured&&h.prepared[1]==3,"prepare captures length but future live slots read relocated same header");
    check(h.character_order==std::vector<unsigned>({0,1}),"both characters before ordered prepare");
    const auto capacity=h.runtime.combined.capacity();h.runtime.reset();
    check(h.runtime.combined.count==0&&h.runtime.combined.capacity()==capacity,"reset clears active prefix,retains actual capacity");
    Host partial(69);for(unsigned i=0;i<69;++i)partial.add(0);std::vector<std::int32_t> only{68,0,68};partial.s.sides[0].input.activation_order=only;partial.install();
    check(partial.runtime.prepare_start(partial)&&partial.hidden==std::vector<EntityId>({70,2,70}),"partial/duplicate AO not strengthened to permutation");
    check(partial.s.sides[0].inventory.count==69&&partial.s.sides[0].inventory[68]==70,"inventory unaffected by short recorded order");
}
void native_and_core_prepare65_69_and_fp(unsigned saved) {
    for(unsigned mode=0;mode<16;++mode){
        const auto csr=((saved|0x1f80u)&~(0x6000u|0x8040u|0x3fu))|((mode&3)<<13)|(((mode>>2)&1)<<15)|(((mode>>3)&1)<<6);
        Host a(69),b(69);for(unsigned i=0;i<69;++i){a.add(0);b.add(0);a.priorities[i+2]=b.priorities[i+2]=9007199254740992LL+I64(i%4);}
        battle::ItemList actual;check(actual.copy_active_from(a.s.sides[0].inventory),"Core sort actual clone");auto expected=view(actual);
        struct Compare {Host* h;bool operator()(EntityId x,EntityId y)const{return static_cast<F64>(h->trigger_priority(x))>static_cast<F64>(h->trigger_priority(y));}};
        gd::godot36::SortArray<EntityId,Compare> reference;reference.compare={&b};
        _mm_setcsr(csr);a.runtime.sort_core(a,actual);const auto actual_fp=_mm_getcsr();
        _mm_setcsr(csr);reference.sort(expected.data(),static_cast<int>(expected.size()));const auto expected_fp=_mm_getcsr();_mm_setcsr(saved);
        check(view(actual)==expected&&a.priority_reads==b.priority_reads,"Core uses real Godot sorter and exact FP comparator read order");
        check(actual_fp==expected_fp,"Core priority Int->F64 comparison full MXCSR matches in16 modes");
    }
    for(unsigned count:{65u,69u})for(bool native:{false,true}){
        Host h(count);for(unsigned i=0;i<count;++i)h.add(0);h.s.options.native_activation_order=native;const auto core=h.s.rng.core;auto math=h.s.rng.math;h.install();
        check(h.runtime.prepare_start(h)&&h.runtime.combined.count==count,"actual65/69 unsupplied order path");
        if(native){math=RngStream::seeded(42);for(unsigned i=1;i<count;++i)(void)math.randi();check(same_rng(h.s.rng.math,math)&&same_rng(h.s.rng.core,core),"native binds Math only,Core preserved");}
        else {auto expected=core;for(unsigned i=1;i<count;++i)(void)expected.randi();check(same_rng(h.s.rng.core,expected)&&same_rng(h.s.rng.math,math),"Core branch full stream draw count,Math preserved");}
    }
    static_assert(startup::max_replay_flickers==256&&startup::max_replay_pending==4096&&startup::max_buff_rows==22);
    static_assert(std::is_trivially_copyable_v<startup::ReplayConfig>);
    static_assert(!std::is_trivially_copyable_v<startup::Runtime>);
    Host h(0);startup::ReplayConfig replay;replay.flicker_count=257;
    check(startup::Runtime::validate_config(replay,h.s)==startup::Status::replay_capacity,"independent Replay cap not expanded by item capacity");
}
}
int main(){const auto saved=_mm_getcsr();try{
    native_sort_exact_frozen_and_wide();shuffles_preserve_full_streams_above64();recorded_partial_duplicates_and_combined_wide();native_and_core_prepare65_69_and_fp(saved);_mm_setcsr(saved);
    std::printf("{\"passed\":true,\"checks\":%u,\"mxcsr_modes\":16,\"scope\":\"actual startup/order and frozen priority-sort;mock typed leaf/replay endpoints,not DLL\"}\n",checks);return 0;
}catch(const std::exception& e){_mm_setcsr(saved);std::printf("{\"passed\":false,\"checks\":%u,\"error\":\"%s\"}\n",checks,e.what());return 1;}}
