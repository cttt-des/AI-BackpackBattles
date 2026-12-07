// Minimal real Compiler closure of WoodenSword/LightningPotion consume and
// Potion.activate. The generated section is mechanically copied from CppEmitter.
// Real BattleState and synchronous EventBus;Core.activate is an exterior spy
// (including its cap/terminal return),not a whole combat/Activation acceptance.
#include "../runtime/battle_state.hpp"
#include "../runtime/event_bus.hpp"
#include "../runtime/numeric.hpp"
#include "../generator/context_ref.hpp"
#include "../generator/services_ref.hpp"
#include "../catalog/signals.hpp"
#include <array>
#include <cstdio>
#include <memory>
#include <stdexcept>
#include <vector>
#include <xmmintrin.h>
using namespace static_v1;
namespace static_v1::generated {
// BEGIN NORMAL COMPILER OUTPUT
template<class Host>
inline void rule_WoodenSword_4cf58ba8cc__consume(Host& h, EntityId self) {
    const DamageId t1 = no_damage;
    DamageId v_damageRes = t1;
    const bool t2 = true;
    bool v_playCombatAni = t2;
    const DamageId t3 = v_damageRes;
    const bool t4 = v_playCombatAni;
    const bool t5 = true;
    const EventId t6 = h.rule_activate(self, t3, t5, t4);
    const bool t7 = true;
    h.state().item(self).consumed = t7;
}

template<class Host>
inline void rule_WoodenSword_4197bb3b9c__consume(Host& h, EntityId self, DamageId v___argument_0, bool v___argument_1) {
    const DamageId t1 = v___argument_0;
    DamageId v_damageRes = t1;
    const bool t2 = v___argument_1;
    bool v_playCombatAni = t2;
    const DamageId t3 = v_damageRes;
    const bool t4 = v_playCombatAni;
    const bool t5 = true;
    const EventId t6 = h.rule_activate(self, t3, t5, t4);
    const bool t7 = true;
    h.state().item(self).consumed = t7;
}

template<class Host>
inline void rule_LightningPotion_2b54ddedbf__activate(Host& h, EntityId self, DamageId v___argument_0, bool v___argument_1, bool v___argument_2) {
    const DamageId t1 = v___argument_0;
    DamageId v_damageRes = t1;
    const bool t2 = v___argument_1;
    bool v_playCombatAni = t2;
    const bool t3 = v___argument_2;
    bool v_consume = t3;
    const bool t4 = true;
    bool v_emitSignal = t4;
    const DamageId t5 = v_damageRes;
    const bool t6 = v_playCombatAni;
    const bool t7 = v_consume;
    const EventId t8 = h.rule_activate(self, t5, t7, t6);
    const bool t9 = v_emitSignal;
    if (numeric::truth(t9)) {
        const EntityId t10 = self;
        const EntityId t11 = self;
        const static_v1::ContextRef t12 = h.rule_item_context(self);
        const static_v1::CoreBusRef t13 = h.rule_context_bus(t12);
        h.rule_bus_emit_item(t13, t10, 118, t11);
    } else {
    }
}

template<class Host>
inline void rule_LightningPotion_4cc16b31dc__consume(Host& h, EntityId self, DamageId v___argument_0, bool v___argument_1) {
    const DamageId t1 = v___argument_0;
    DamageId v_damageRes = t1;
    const bool t2 = v___argument_1;
    bool v_playCombatAni = t2;
    const DamageId t3 = v_damageRes;
    const bool t4 = v_playCombatAni;
    const bool t5 = true;
    rule_LightningPotion_2b54ddedbf__activate(h, self, t3, t4, t5);
    const bool t6 = true;
    h.state().item(self).consumed = t6;
}
// END NORMAL COMPILER OUTPUT
template<class H> inline constexpr auto dispatch_consume=[] {
    std::array<void(*)(H&,EntityId,DamageId,bool),catalog::kItemCount> table{};
    // BEGIN NORMAL COMPILER TABLE
    table[516] = &rule_WoodenSword_4197bb3b9c__consume<H>;
    table[257] = &rule_LightningPotion_4cc16b31dc__consume<H>;
    // END NORMAL COMPILER TABLE
    return table;
}();
}
namespace {
unsigned checks=0;
void check(bool value,const char* why){++checks;if(!value)throw std::runtime_error(why);}
struct Observation { bool consumed;DamageId result;bool play,consume; };
struct Host {
    using Runtime=Host;
    std::unique_ptr<battle::BattleState> owner=std::make_unique<battle::BattleState>();
    battle::BattleState& s=*owner;
    EventBus bus;
    bool good=true,nest=false,nested=false,terminal_listener=false;
    unsigned attempts=0,activation_count=0,potion_attempts=0,callbacks=0;
    std::vector<Observation> activations;
    std::vector<bool> seen_consumed;
    std::vector<EntityId> origins;
    std::vector<unsigned> after_order;
    Host(){
        check(s.reset(2),"real active ItemState storage");s.item_count=2;
        s.item(2).id=2;s.item(2).item_id=516;s.item(2).consumed=false;
        s.item(3).id=3;s.item(3).item_id=257;s.item(3).consumed=false;
        check(bus.reset(4,119),"real synchronous bus reset");
        bus.connect(3,118,2,1);
    }
    battle::BattleState& state(){return s;}
    bool fight_ended()const{return s.fight_ended||!good;}
    ContextRef rule_item_context(EntityId){return {};}
    CoreBusRef rule_context_bus(ContextRef){return {};}
    EventId rule_activate(EntityId id,DamageId result,bool consume,bool play){
        ++attempts;activations.push_back({s.item(id).consumed,result,play,consume});
        if(fight_ended()||activation_count>=3)return no_event;
        ++activation_count;return static_cast<EventId>(activation_count);
    }
    void rule_bus_emit_item(CoreBusRef,EntityId emitter,SignalKey key,EntityId item){
        ++potion_attempts;check(key==118,"generated actual Potion signal key");
        EventArgs args{};args.origin=item;bus.emit(*this,emitter,key,args);
    }
    void dispatch(EntityId,MethodId method,const EventArgs& args){
        check(method==1,"fixture listener endpoint");++callbacks;
        seen_consumed.push_back(s.item(3).consumed);origins.push_back(args.origin);
        if(nest&&!nested){nested=true;rule_consume(3,9,false);seen_consumed.push_back(s.item(3).consumed);}
        if(terminal_listener)s.fight_ended=true;
    }
    void set_cooldown_active(EntityId,bool active){check(!active,"afterEffect deactivates first");after_order.push_back(1);}
    void show_cooldown(EntityId,F64 value,bool smooth){check(value==0.0&&smooth,"afterEffect original display args");after_order.push_back(2);}
#include "../generator/consume_dispatch_atoms.inc"
};
void cases(){
    {Host h;h.rule_consume(2,7,false);
     check(h.attempts==1&&h.potion_attempts==0,"base consume uses base activation only");
     check(h.activations[0].result==7&&!h.activations[0].play&&h.activations[0].consume,"result/play/consume forwarding");
     check(!h.activations[0].consumed&&h.s.item(2).consumed,"base tail store after activation");}
    {Host h;h.rule_consume(3);
     check(h.callbacks==1&&h.potion_attempts==1&&h.origins[0]==3,"real Potion generated callback payload");
     check(!h.seen_consumed[0]&&h.s.item(3).consumed,"listener observes pre-tail value");
     check(h.activations[0].result==no_damage&&h.activations[0].play,"actual runtime default damage/play");}
    {Host h;h.activation_count=3;h.rule_consume(3,4,false);
     check(h.activation_count==3&&h.potion_attempts==1&&h.callbacks==1,"base cap return must not swallow Potion signal");
     check(!h.seen_consumed[0]&&h.s.item(3).consumed,"capped activation retains Source tail order");}
    {Host h;h.s.fight_ended=true;h.rule_consume(3);
     check(h.potion_attempts==1&&h.callbacks==0&&h.s.item(3).consumed,"derived emit attempted after base terminal return;real Bus suppresses listeners");}
    {Host h;h.nest=true;h.rule_consume(3,8,true);
     check(h.callbacks==2&&h.attempts==2,"synchronous nested consume executes original body twice");
     check(h.seen_consumed.size()==3&&!h.seen_consumed[0]&&!h.seen_consumed[1]&&h.seen_consumed[2],"inner tail can publish before outer listener resumes");
     check(h.activations[0].result==8&&h.activations[1].result==9&&!h.activations[1].play,"nested parameters remain isolated");}
    {Host h;h.terminal_listener=true;h.rule_consume(3);
     check(h.s.fight_ended&&h.s.item(3).consumed,"callback terminal does not bypass consume tail store");}
    {Host h;h.rule_after_effect_finished(3,false);
     check(h.after_order==std::vector<unsigned>({1,2})&&h.attempts==0&&!h.s.item(3).consumed,"false afterEffect preserves deactivate/display and skips consume");
     h.rule_after_effect_finished(3);
     check(h.after_order==std::vector<unsigned>({1,2,1,2})&&h.callbacks==1&&h.s.item(3).consumed,"default afterEffect reaches generated consume");}
}
}
int main(){
    const unsigned saved=_mm_getcsr();
    try{
        for(unsigned mode=0;mode<16;++mode){
            const unsigned csr=(saved&~(0x6000u|0x8040u|0x3fu))|((mode&3u)<<13)|((mode&4u)?0x8000u:0)|((mode&8u)?0x40u:0);
            _mm_setcsr(csr);cases();check(_mm_getcsr()==csr,"consume dispatch adds no arithmetic FP work");
        }
        _mm_setcsr(saved);std::printf("{\"passed\":true,\"checks\":%u}\n",checks);return 0;
    }catch(const std::exception& e){_mm_setcsr(saved);std::printf("{\"passed\":false,\"checks\":%u,\"error\":\"%s\"}\n",checks,e.what());return 1;}
}
