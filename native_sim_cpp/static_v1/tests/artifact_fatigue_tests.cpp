// Pending Root's REAL shared publisher. Python test mechanically compares
// marked slices with that publisher and existing primitives before compilation.
// Uses real frame/state/numeric transport;damage/Bus exterior observers are
// spies. This is NOT a whole23,whole fatigue engine or CABI survival witness.
#include "../runtime/frame_runtime.hpp"
#include "../runtime/damage_runtime.hpp"
#include "../runtime/numeric.hpp"
#include <bit>
#include <cstdio>
#include <span>
#include <stdexcept>
#include <vector>
#include <immintrin.h>
#if defined(__GNUC__) && !defined(__clang__)
#define AF_NOINLINE __attribute__((noinline,noipa))
#elif defined(_MSC_VER)
#define AF_NOINLINE __declspec(noinline)
#else
#define AF_NOINLINE __attribute__((noinline))
#endif
namespace {
using namespace static_v1;
using battle::EntityId;
unsigned checks=0;
void check(bool b,const char* m){++checks;if(!b)throw std::runtime_error(m);}
struct Host {
    enum class Domain {unsupported};
    battle::BattleState s;
    frame::FrameState frames;
    damage::Source fatigue_source{};
    I64 published_fatigue_min_damage=0;
    unsigned error=0,actor_reads=0,animations=0,changed=0,takes=0;
    EntityId actor=1,last_taken=no_entity;
    I64 observed_bonus=0,observed_published=0;
    F64 observed_physical=0;
    bool change_actor_in_listener=false;
    std::vector<int> order;
    Host(){check(s.reset(0),"actual state header reset");order.reserve(64);}
    void reset_publication() {
        // This component covers the new reset endpoint only. Full Runtime
        // reset body and original reset-zero order remain Source-policy pins.
        published_fatigue_min_damage=0;fatigue_source={};
    }
// BEGIN SETTER
void set_fatigue_damage(std::int64_t amount) {
    published_fatigue_min_damage=amount;
    fatigue_source.min_damage=fatigue_source.max_damage=double(amount);
}
// END SETTER
    void stop(Domain,unsigned n){error=n;}
// BEGIN NULL_NUMERIC
bool rule_character_require_scalar_result(EntityId character) {
    if(character!=no_entity)return true;
    // A method on source Null returns Null. Fixed F64/I64/Bool getters cannot
    // silently accept it as zero/false;these payloads belong to a rejected run.
    stop(Domain::unsupported,968);
    return false;
}
// END NULL_NUMERIC
#include "../generator/artifact_fatigue_atoms.inc"
// BEGIN INFLICT
void rule_item_inflict_fatigue(EntityId self,I64 increment) {
    rule_character_add_fatigue_damage(rule_opponent(self),increment);
    // addFatigueDamage synchronously emits101. Resolve the virtual opponent
    // again AFTER that fanout, then take the CURRENT shared Source.
    rule_character_take_fatigue(rule_opponent(self),self);
}
// END INFLICT
    // Only these actor/Bus/damage exteriors are spies. Original shared atom
    // above is exact;do not infer real damage result,parent or full fanout from
    // this small ordering witness (their existing components remain separate).
    EntityId rule_opponent(EntityId){++actor_reads;order.push_back(10);return actor;}
    void rule_character_add_fatigue_damage(EntityId target,I64 amount) {
        order.push_back(20);if(target==no_entity)return;
        auto& value=s.characters[target].bonus_fatigue_damage;
        value=numeric::as_int(numeric::add(value,amount));
        order.push_back(101);observed_bonus=value;
        if(change_actor_in_listener){actor=0;set_fatigue_damage(7);}
    }
    void rule_character_take_fatigue(EntityId target,EntityId) {
        order.push_back(30);if(target==no_entity)return;
        ++takes;last_taken=target;observed_physical=fatigue_source.min_damage;
    }
    battle::BattleState& state(){return s;}
    frame::FrameState& frame_state(){return frames;}
    std::span<const EntityId> ordered_items(){return {};}
    void frame_fail(frame::Error){throw std::runtime_error("unexpected frame failure");}
    void fatigue_animation(frame::FatigueAnimation){++animations;}
    void fatigue_sound(){order.push_back(1000);}
    void fatigue_start_signal(){order.push_back(100);}
    void fatigue_changed_signal(){++changed;observed_published=rule_artifact_fatigue_min();order.push_back(101);}
    void damage_fatigue(std::uint8_t side){order.push_back(200+side);}
    void combat_end_signal(int){order.push_back(1);}
    void round_result_signal(){order.push_back(2);}
    void disconnect_all(){order.push_back(3);}
    void character_end(std::uint8_t side){order.push_back(4+side);check(rule_artifact_fatigue_min()==observed_published,"publication retained through character end");}
    void health_ui(std::uint8_t){}
    void item_end(EntityId){throw std::runtime_error("empty order unexpectedly invoked item");}
    void clear_end_lists(){order.push_back(9);check(rule_artifact_fatigue_min()==0,"publication zero before list clear");}
};
AF_NOINLINE void actual_publish(Host& h,I64 amount){h.set_fatigue_damage(amount);}
AF_NOINLINE F64 old_physical_publish(I64 amount){return double(amount);}
AF_NOINLINE I64 actual_read(Host& h){return h.rule_artifact_fatigue_min();}
AF_NOINLINE I64 actual_bonus(Host& h,EntityId target){return h.rule_artifact_bonus_fatigue(target);}

void exact_publication_and_getters_16_controls() {
    const auto saved=_mm_getcsr();Host h;
    volatile I64 values[]={0,1,5,9007199254740993LL,9800916917681155LL,18014398509481983LL};
    for(unsigned mode=0;mode<16;++mode){
        const unsigned control=0x1f80u|((mode&3)<<13)|((mode&4)?0x8000u:0u)|((mode&8)?0x40u:0u);
        for(unsigned i=0;i<6;++i){
            const I64 input=values[i];
            _mm_setcsr(control);actual_publish(h,input);const auto actual_csr=_mm_getcsr();
            const auto actual_bits=std::bit_cast<std::uint64_t>(h.fatigue_source.min_damage);
            _mm_setcsr(control);const auto reference=old_physical_publish(input);const auto reference_csr=_mm_getcsr();
            check(actual_bits==std::bit_cast<std::uint64_t>(reference),"old physicalDouble conversion value unchanged");
            check(actual_csr==reference_csr,"old physicalDouble conversion full CSR unchanged");
            check(h.fatigue_source.min_damage==h.fatigue_source.max_damage,"old min/max same converted value");
            const auto rng=h.s.rng.core.get_state();
            _mm_setcsr(control);const I64 exact=actual_read(h);const auto read_csr=_mm_getcsr();
            check(exact==input,"exact published I64 including odd >2^53");
            check(read_csr==control,"Int publication getter adds no FP flags/control change");
            check(h.s.rng.core.get_state()==rng,"publication getter consumes no RNG");
            h.s.characters[0].bonus_fatigue_damage=input;h.s.characters[1].bonus_fatigue_damage=-input;
            _mm_setcsr(control);const I64 left=actual_bonus(h,0),right=actual_bonus(h,1);const auto bonus_csr=_mm_getcsr();
            check(left==input&&right==-input,"two real Character I64 members,not a shared scratch value");
            check(bonus_csr==control&&h.error==0,"nonnull bonus getter adds no FP or errors");
            _mm_setcsr(control|0x20u);check(actual_read(h)==input,"preexisting precision sticky exact read");
            check(_mm_getcsr()==(control|0x20u),"getter preserves preexisting precision sticky");
        }
    }
    _mm_setcsr(saved);
    check(h.actor_reads==0&&h.takes==0&&h.animations==0,"getters introduce no actor lookup/visual/damage");
    (void)actual_bonus(h,no_entity);check(h.error==968,"Null bonus result is rejected,not successful Int0");
    h.error=0;h.reset_publication();check(actual_read(h)==0,"new battle publication endpoint zero");
}

void actual_frame_publication_restart_end_and_shared_inflict_order() {
    Host h;h.set_fatigue_damage(9007199254740993LL);h.frames.fatigue_counter=12;
    frame::start_fatigue(h);
    check(h.frames.fatigue_counter==0&&h.rule_artifact_fatigue_min()==9007199254740993LL,"actual start resets counter but preserves Source publication");
    frame::advance_time(h,1.0);
    check(h.frames.fatigue_counter==0&&h.rule_artifact_fatigue_min()==9007199254740993LL,"actual repeated start preserves last publication");
    h.order.clear();h.frames.combat_time=20;frame::fatigue_damage(h);
    check(h.changed==1&&h.observed_published==1&&h.rule_artifact_fatigue_min()==1,"actual setter publishes before changed signal");
    check(h.order==std::vector<int>({1000,100,101,201,200}),"actual fatigue signal then both sides ordering");
    h.order.clear();h.s.winner=0;frame::flush_combat_end(h);
    check(h.rule_artifact_fatigue_min()==0&&h.order==std::vector<int>({1,2,3,4,5,9}),"actual end callbacks precede original Source set0 and clear");
    h.order.clear();h.actor=1;h.change_actor_in_listener=true;
    h.rule_item_inflict_fatigue(EntityId{2},I64{1});
    check(h.actor_reads==2&&h.observed_bonus==1&&h.s.characters[1].bonus_fatigue_damage==1,"defaultInt1 and first actor add before synchronous spy listener");
    check(h.last_taken==0&&h.observed_physical==7&&h.order==std::vector<int>({10,20,101,10,30}),"real shared inflict resolves second actor/current Source after fanout");
    h.actor=no_entity;h.change_actor_in_listener=false;const auto taken=h.takes;h.order.clear();
    h.rule_item_inflict_fatigue(EntityId{2},I64{1});
    check(h.actor_reads==4&&h.takes==taken&&h.order==std::vector<int>({10,20,10,30}),"Null actor exterior keeps both calls without fabricated damage");
}
} // namespace
int main(){
    try{
        exact_publication_and_getters_16_controls();actual_frame_publication_restart_end_and_shared_inflict_order();
        const char* scope="new publication/getters plus real frame/shared inflict;exterior observers mocked;not whole23";
        std::printf("{\"passed\":true,\"checks\":%u,\"mxcsr_modes\":16,\"scope\":\"%s\"}\n",checks,scope);return 0;
    }catch(const std::exception& e){std::fprintf(stderr,"artifact_fatigue checks=%u: %s\n",checks,e.what());return 1;}
}
