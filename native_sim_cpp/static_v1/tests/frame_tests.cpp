// Actual ordered_pass and activate scheduler with a same owning-list header.
// Mock endpoints are item/character/replay callbacks. No whole frame::tick,
// Array-variable replacement,leaf behavior or DLL equivalence claim.
#include "../runtime/frame_runtime.hpp"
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
struct Failure:std::runtime_error {
    frame::Error error;
    explicit Failure(frame::Error e):std::runtime_error("explicit frame rejection"),error(e){}
};
struct Host {
    std::unique_ptr<battle::BattleState> owned=std::make_unique<battle::BattleState>();
    battle::BattleState& s=*owned;
    frame::FrameState frames{};
    battle::ItemList order;
    std::vector<EntityId> pre,start,post,rebuild;
    std::vector<unsigned> characters;
    std::function<void(EntityId)> on_pre,on_start,on_post;
    unsigned activate_calls=0,combat_calls=0;
    Host(){
        check(s.reset(2),"actual two constructed ItemState records");s.item_count=2;
        s.item(2).id=2;s.item(2).side=0;s.item(3).id=3;s.item(3).side=1;
        s.rng.core=RngStream::seeded(42);s.rng.math=RngStream::seeded(99);
    }
    battle::BattleState& state(){return s;}
    frame::FrameState& frame_state(){return frames;}
    std::span<const EntityId> ordered_items()const{return {order.values,order.count};}
    [[noreturn]] void frame_fail(frame::Error e){throw Failure(e);}
    void activate_begin(){++activate_calls;}
    void combat_started(){++combat_calls;}
    void character_start(std::uint8_t side){characters.push_back(side);}
    void item_pre_start(EntityId id){pre.push_back(id);if(on_pre)on_pre(id);}
    void item_start(EntityId id){start.push_back(id);if(on_start)on_start(id);}
    void item_post_start(EntityId id){post.push_back(id);if(on_post)on_post(id);}
    void rebuild_timer_seen(EntityId id){rebuild.push_back(id);}
};
void passes_over128_capture_length_and_read_live_relocated_slots() {
    for(unsigned count:{129u,138u,70001u}){
        Host h;for(unsigned n=0;n<count;++n)check(h.order.push(2),"actual wide duplicate ordered list");
        const auto before=h.order.values;std::vector<EntityId> seen;bool first=true;
        const auto core=h.s.rng.core,math=h.s.rng.math;
        frame::ordered_pass(h,[&](EntityId id){
            seen.push_back(id);
            if(first){
                first=false;h.order[count-1]=3;
                const auto beyond=h.order.capacity()+1;
                while(h.order.count<beyond)check(h.order.push(2),"same-header append until actual relocation");
                check(h.order.values!=before,"actual backing changed,not a reserved no-op append");
                h.s.fight_ended=true; // The pass itself does not add a terminal shortcut.
            }
        });
        check(seen.size()==count&&seen.back()==3,"captured count excludes appended tail;future slot live after reallocation");
        check(h.order.count>count,"new tail remains available to future passes");
        check(same_rng(h.s.rng.core,core)&&same_rng(h.s.rng.math,math),"ordered traversal adds no RNG or sorting");
    }
}
void activation_captures_each_full_pass_independently() {
    Host h;for(unsigned n=0;n<138;++n)check(h.order.push(2),"actual >128 activation order");
    bool once=false;h.on_pre=[&](EntityId){if(!once){once=true;h.order[137]=3;check(h.order.push(3),"append after first pass captures count");}};
    frame::activate(h);
    check(h.activate_calls==1&&h.combat_calls==1&&h.characters==std::vector<unsigned>({0,1}),"unchanged activation prefix and Character order");
    check(h.pre.size()==138&&h.pre.back()==3,"first pass has captured old length and live final slot");
    check(h.start.size()==139&&h.start.back()==3&&h.post.size()==139,"second and third activation passes independently capture new length");
    check(h.rebuild.size()==141&&h.rebuild[0]==0&&h.rebuild[1]==1&&h.rebuild.back()==3,"both Character caches then complete grown Item order");
    check(h.s.activated&&h.frames.fatigue_next==14.0,"business activation/fatigue prefix retained");
}
void invalid_entity_gate_retained_and_empty_pass_is_empty() {
    Host h;unsigned callbacks=0;frame::ordered_pass(h,[&](EntityId){++callbacks;});
    check(callbacks==0,"empty actual order has no callbacks");
    check(h.order.push(2)&&h.order.push(no_entity),"invalid-ID fixture");
    bool rejected=false;try{frame::ordered_pass(h,[&](EntityId){++callbacks;});}
    catch(const Failure& f){rejected=f.error==frame::Error::InvalidEntity;}
    check(rejected&&callbacks==1,"existing ID domain rejection occurs at original bad slot");
}
void ordered_integer_path_preserves_fp16(unsigned saved) {
    for(unsigned mode=0;mode<16;++mode){
        Host h;for(unsigned n=0;n<138;++n)check(h.order.push(static_cast<EntityId>(2+n%2)),"FP order fixture");
        const auto core=h.s.rng.core,math=h.s.rng.math;
        const auto csr=((saved|0x1f80u)&~(0x6000u|0x8040u|0x3fu))|((mode&3)<<13)|(((mode>>2)&1)<<15)|(((mode>>3)&1)<<6)|0x21u;
        unsigned count=0;_mm_setcsr(csr);frame::ordered_pass(h,[&](EntityId){++count;});const auto after=_mm_getcsr();_mm_setcsr(saved);
        check(count==138&&after==csr,"wide integer ordered pass preserves full MXCSR in16 modes");
        check(same_rng(h.s.rng.core,core)&&same_rng(h.s.rng.math,math),"all Core/Math stream fields unchanged");
    }
}
}
int main(){const auto saved=_mm_getcsr();try{
    passes_over128_capture_length_and_read_live_relocated_slots();activation_captures_each_full_pass_independently();
    invalid_entity_gate_retained_and_empty_pass_is_empty();ordered_integer_path_preserves_fp16(saved);_mm_setcsr(saved);
    std::printf("{\"passed\":true,\"checks\":%u,\"mxcsr_modes\":16,\"scope\":\"actual frame ordered/activation passes,same owning-list header;mock callbacks,not frame tick/leaves/DLL\"}\n",checks);return 0;
}catch(const std::exception& e){_mm_setcsr(saved);std::printf("{\"passed\":false,\"checks\":%u,\"error\":\"%s\"}\n",checks,e.what());return 1;}}
