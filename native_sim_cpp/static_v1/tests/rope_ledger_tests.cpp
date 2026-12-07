// Real private ledger atoms, typed Store and epoch MultiTimer runtime.
// The small driver below follows Rope's Source order, but is NOT generated
// Rope code: prepare selection, add/reduceSpeed and miniActivate are mock
// wiring. The pure actual376 target covers generated leaf/callback closure;
// this component does not prove a complete battle, placement or EventBus.
#include "../generator/typed_dicts.hpp"
#include "../generator/context_ref.hpp"
#include "../generator/services_ref.hpp"
#include "../generator/origin_ref.hpp"
#include "../runtime/numeric.hpp"
#include "../runtime/rule_timers.hpp"
#include <array>
#include <bit>
#include <cstdio>
#include <immintrin.h>
#include <limits>
#include <span>
#include <stdexcept>
#include <vector>

using namespace static_v1;
namespace d=static_v1::dicts;
namespace a=static_v1::arrays;
namespace rt=static_v1::rule_timers;
namespace {
unsigned checks=0;
void check(bool result,const char* why) {++checks;if(!result)throw std::runtime_error(why);}
std::uint64_t bits(F64 value) {return std::bit_cast<std::uint64_t>(value);}
struct RestoreMxcsr {unsigned saved=_mm_getcsr();~RestoreMxcsr(){_mm_setcsr(saved);}};

struct Host {
    enum class Domain {none,capacity,unsupported};
    d::ItemStore generated_item_dicts;
    d::FloatStore generated_float_dicts;
    d::ItemIndexStore generated_item_index_dicts;
    d::ItemBoolStore generated_item_bool_dicts;
    d::ItemFloatStore generated_rope_float_dicts;
    d::Status generated_dict_status=d::Status::ok;
    d::ItemDict context_cube_advanced{};
    d::ItemFloatDict context_rope_speedups{};
    a::Store<EntityId> generated_item_arrays;
    a::Store<I64> generated_int_arrays;
    bool valid=true;
    Domain domain=Domain::none;
    unsigned reason=0;
    rt::Runtime timers;
    rt::Context clock{};
    struct Rope {
        EntityId target=no_entity;
        F64 per=0.125,cap=0.25;
        rt::TimerId timer=rt::no_timer;
    };
    std::array<Rope,2> ropes;
    std::array<F64,6> added_speed{};
    std::vector<EntityId> fired;
    std::vector<F64> timeout_ledger,timeout_speed;
    unsigned mini_activations=0;
    explicit Host(d::Limits limits={}):generated_rope_float_dicts(limits){reset();}
    void stop(Domain d,unsigned code){if(valid){domain=d;reason=code;}valid=false;}
    void reset() {
        valid=true;domain=Domain::none;reason=0;clock={};
        generated_item_arrays.reset();generated_int_arrays.reset();
        reset_generated_dict_runtime();
        check(timers.reset(added_speed.size())==rt::Status::ok,"timer reset");
        added_speed.fill(0.0);fired.clear();timeout_ledger.clear();timeout_speed.clear();mini_activations=0;
        for(EntityId owner=0;owner<ropes.size();++owner) {
            ropes[owner]={};
            const auto timer=timers.new_item_timer(*this,owner,rt::NameKey{1},MethodId{7},true);
            check(bool(timer),"ready creates owner-bound MultiTimer");ropes[owner].timer=timer.id;
        }
    }
    rt::Context timer_context() const{return clock;}
#include "../generator/dict_atoms.inc"
#include "../generator/rope_ledger_atoms.inc"
    // Mock exterior selection/Item speed receiver. Last secondary wins;
    // an empty repeated prepare keeps the old target, exactly as Source does.
    void prepare(EntityId owner,std::span<const EntityId> secondaries) {
        for(const auto item:secondaries)ropes[owner].target=item;
    }
    void trigger(EntityId owner) {
        auto& rope=ropes[owner];
        const F64 current=rule_rope_ledger_get(rope.target,0.0);
        const F64 left=numeric::sub(rope.cap,current);
        if(numeric::gt(left,I64{0})&&rope.target!=no_entity)
            added_speed[rope.target]=numeric::add(added_speed[rope.target],numeric::min(left,rope.per));
        (void)rule_rope_ledger_add(rope.target,rope.per);
        check(timers.start(*this,rope.timer,0.25)==rt::Status::ok,"Source trigger starts timer after full ledger add");
        ++mini_activations;
    }
    void dispatch_timer(EntityId owner,MethodId callback) {
        check(owner<ropes.size()&&callback==7,"timer dispatch retains Rope owner and zero-arg method");
        auto& rope=ropes[owner];
        (void)rule_rope_ledger_sub(rope.target,rope.per);
        const F64 current=rule_rope_ledger_get(rope.target,0.0);
        const F64 left=numeric::sub(rope.cap,current);
        if(numeric::gt(left,I64{0})&&rope.target!=no_entity)
            added_speed[rope.target]=numeric::sub(added_speed[rope.target],numeric::min(left,rope.per));
        fired.push_back(owner);timeout_ledger.push_back(current);
        timeout_speed.push_back(rope.target==no_entity?0.0:added_speed[rope.target]);
    }
    void tick(F64 delta) {
        ++clock.epoch;clock.in_pass=true;clock.time=numeric::add(clock.time,delta);
        for(EntityId owner=0;owner<ropes.size();++owner)
            check(timers.tick_owner(*this,owner,delta)==rt::Status::ok,"Source-order timer owner traversal");
        clock.in_pass=false;
    }
    void end_items() {
        for(auto& rope:ropes){check(timers.stop(*this,rope.timer)==rt::Status::ok,"item end stops timer");rope.target=no_entity;}
    }
};

void lazy_header_null_key_raw_float_and_order() {
    Host h;
    check(h.context_rope_speedups.is_null()&&h.generated_rope_float_dicts.active_dicts()==0,
          "unused battle allocates no private Rope header");
    check(bits(h.rule_rope_ledger_get(no_entity,-0.0))==bits(-0.0),"missing get preserves Float default including signed zero");
    const auto alias=h.rule_rope_ledger_ref();
    check(!alias.is_null()&&alias.same_storage(h.rule_rope_ledger_ref()),"one stable Context header");
    check(h.rule_rope_ledger_add(no_entity,0.125)==0.125,"Null object is a legitimate key,missing base is Int0");
    check(h.rule_rope_ledger_add(EntityId{4},0.25)==0.25,"different Item key");
    check(h.rule_rope_ledger_add(no_entity,0.125)==0.25,"present Float RMW accumulates full amount");
    check(alias.node->length==2&&alias.node->slots[0].key==no_entity&&alias.node->slots[1].key==4,
          "replacement preserves insertion order and key identity");
    check(h.rule_rope_ledger_sub(no_entity,0.375)==-0.125,"sub returns raw negative Float,not annotated Int");
    check(d::lookup(alias,no_entity).status==d::Status::missing_key&&d::size(alias).value==1,"nonpositive sub erases and compacts");
    check(h.rule_rope_ledger_sub(EntityId{5},0.125)==-0.125&&d::size(alias).value==1,"missing sub computes Float then absent erase succeeds");
    check(d::set(alias,EntityId{4},-0.0)==d::Status::ok,"seed actual Float negative zero");
    check(bits(h.rule_rope_ledger_sub(EntityId{4},0.0))==bits(-0.0),"erased sub still returns Float negative zero");
    check(h.valid&&d::size(alias).value==0,"zero erase leaves valid empty header");
}

void clipped_speed_full_ledger_two_ropes_and_multi_queue() {
    Host h;
    const std::array<EntityId,2> secondary{3,2};
    h.prepare(0,secondary);h.prepare(1,std::span<const EntityId>(secondary).last(1));
    check(h.ropes[0].target==2&&h.ropes[1].target==2,"last secondary wins;two owners share one target key");
    h.trigger(0);h.trigger(0);h.trigger(1);
    check(h.added_speed[2]==0.25&&h.rule_rope_ledger_get(2,0.0)==0.375,
          "speed is clipped but every activation adds full requested amount");
    check(h.mini_activations==3&&h.timers.state(h.ropes[0].timer)->pending()==1,"clipped trigger still queues MultiTimer and miniActivates");
    h.tick(0.25);check(h.fired.empty(),"timer expiry is strictly negative,not zero");
    h.tick(0.25);
    check(h.fired==std::vector<EntityId>({0,0,1}),"real MultiTimer drains same-owner pending entry before next owner");
    check(h.timeout_ledger==std::vector<F64>({0.25,0.125,0.0}),"each callback subtracts full amount before get");
    check(h.timeout_speed==std::vector<F64>({0.25,0.125,0.0}),"callback clip uses shared remaining ledger");
    check(h.added_speed[2]==0.0&&d::size(h.rule_rope_ledger_ref()).value==0,"last timeout erases ledger key and removes final speed");
}

void live_reprepare_and_end_clear_reset() {
    Host h;const std::array<EntityId,1> a_target{2},b_target{3};
    h.prepare(0,a_target);h.trigger(0);h.prepare(0,b_target);h.prepare(0,{});
    check(h.ropes[0].target==3,"empty reprepare retains live target after prior last-wins update");
    h.tick(0.5);
    check(h.added_speed[2]==0.125&&h.added_speed[3]==-0.125&&h.rule_rope_ledger_get(2,0.0)==0.125,
          "timeout uses live target,does not snapshot original target or migrate its ledger");
    h.trigger(1); // Null target can be represented as the legal dictionary Null key.
    const auto alias=h.rule_rope_ledger_ref();
    h.end_items();h.clear_context_rope_speedups();
    check(alias.same_storage(h.rule_rope_ledger_ref())&&d::size(alias).value==0,"end global clear empties same header after item ends");
    const auto fired=h.fired.size();h.tick(1.0);
    check(h.fired.size()==fired&&h.ropes[0].target==no_entity&&h.ropes[1].target==no_entity,"end stop prevents pending callbacks after target Null reset");
    const auto retained=h.generated_rope_float_dicts.retained_headers();
    h.reset();
    // No old alias is read after reset: its cross-battle lifetime is invalid.
    check(h.context_rope_speedups.is_null()&&h.generated_rope_float_dicts.active_dicts()==0&&
          h.generated_rope_float_dicts.retained_headers()==retained,"new battle resets active prefix and latent header,retains capacity");
    check(h.rule_rope_ledger_get(2,0.0)==0.0&&h.generated_rope_float_dicts.active_dicts()==1,"first next-battle read materializes fresh empty ledger");
}

void failures_and_unused_arithmetic() {
    Host no_header(d::Limits{0,8});
    (void)no_header.rule_rope_ledger_add(2,0.125);
    check(!no_header.valid&&no_header.domain==Host::Domain::capacity&&no_header.generated_rope_float_dicts.active_dicts()==0,
          "header capacity failure is sticky,not successful empty fallback");
    (void)no_header.rule_rope_ledger_get(2,0.0);
    check(no_header.generated_rope_float_dicts.active_dicts()==0,"failed ledger does not retry allocation");
    Host no_entry(d::Limits{1,0});(void)no_entry.rule_rope_ledger_add(2,0.125);
    check(!no_entry.valid&&no_entry.generated_dict_status==d::Status::capacity,"entry capacity failure rejects partial success");
    // Finite arithmetic stress of the PRIVATE primitive,not a claim that the
    // parameter catalog generates maxFloat amounts. Ignore the return exactly
    // as Source ExprStmt does; volatile materialization preserves FP work.
    Host h;auto ref=h.rule_rope_ledger_ref();
    check(d::set(ref,EntityId{2},std::numeric_limits<F64>::max())==d::Status::ok,"finite stress seed");
    RestoreMxcsr restore;_mm_setcsr((restore.saved|0x1f80u)&~0x3fu);
    volatile F64 finite=std::numeric_limits<F64>::max();
    (void)h.rule_rope_ledger_add(2,finite);
    check((_mm_getcsr()&0x28u)==0x28u,"unused add return still performs finite overflow and precision work");
    check(h.valid,"IEEE Float result remains actual primitive value,not an allocation failure");
}
}

int main() {
    try {
        lazy_header_null_key_raw_float_and_order();
        clipped_speed_full_ledger_two_ropes_and_multi_queue();
        live_reprepare_and_end_clear_reset();
        failures_and_unused_arithmetic();
        std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"actual private atoms+Store+MultiTimer;mock leaf exterior\"}\n",checks);
        return 0;
    }catch(const std::exception& e){std::printf("{\"passed\":false,\"checks\":%u,\"error\":\"%s\"}\n",checks,e.what());return 1;}
}
