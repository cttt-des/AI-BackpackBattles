// Private transports + REAL countTypes/shared Buff/RNG/chance helper bodies.
// Exterior descriptor/getTypes/event/signal ports are fixture wiring; no full
// generated Bewitchment leaf, Source runtime DLL or scene acceptance is claimed.
#include "../generator/bewitchment_ref.hpp"
#include "../generator/scalar_views.hpp"
#include "../runtime/buff_runtime.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <cstdio>
#include <functional>
#include <memory>
#include <stdexcept>
#include <utility>
#include <vector>
#include <xmmintrin.h>
using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool value,const char* message){++checks;if(!value)throw std::runtime_error(message);}
struct State:battle::BattleState {
 struct ChanceMeta {F64 chance=10.0,chance2=0.0;} descriptor;
 const ChanceMeta& meta(EntityId)const{return descriptor;} // readonly descriptor port only.
};
struct Host {
 enum class Domain {buff,unsupported};
 std::unique_ptr<State> owned=std::make_unique<State>();State& s=*owned;
 buffs::Runtime stacks;
 arrays::Store<EntityId> item_store;arrays::Store<I64> type_store;
 std::array<arrays::IntArray,8> type_arrays{};
 std::vector<EntityId> type_visits;
 std::vector<std::pair<I64,I64>> bounds;
 std::vector<buffs::StackEvent> events;
 std::vector<buffs::Label> labels;
 std::function<void(std::uint8_t,int,I64,EventId)> callback;
 unsigned amplification_calls=0,opponent_calls=0;
 Host(){
  check(s.reset(1),"actual ItemState allocation");s.item_count=1;
  auto& item=s.item(2);item.id=2;item.side=0;item.chance_rng=BalancedRng::defaults();item.chance_rng.reset();
  for(auto& value:item.buff_power)value=1.0;
  s.rng.core=RngStream::seeded(42);s.rng.math=RngStream::seeded(43);
  for(auto& character:s.characters)for(auto& buff:character.buff){
   buff.max_stacks=10000;buff.timer.wait_time=1.0;buff.timer.time_left=-1.0;buff.timer_member_epoch=-1;
  }
  stacks.reset();
 }
 battle::BattleState& state(){return s;}
 I64 rule_character_stack(EntityId side,int type){return s.characters[side].buff[type-100].amount;}
 EntityId rule_character(EntityId){return 0;}
 EntityId rule_opponent(EntityId){++opponent_calls;return 1;}
 I64 integer(I64 lo,I64 hi){bounds.emplace_back(lo,hi);I64 result=0;check(s.rng.core.randi_range(lo,hi,result),"exact RNG range");return result;}
 bool roll_percent(BalancedRng& balanced,F64 target){return balanced.roll_percent(s.rng.core,target);}
 bool in_timer_pass(){return false;}bool native_frame_rng(){return true;}
 bool flip_percent(F64 chance){return s.rng.core.flip(chance/100.0);}
 F64 amplification_chance(EntityId,int){++amplification_calls;return 0.0;}
 int item_side(EntityId id){return s.item(id).side;}
 void buff_counter(unsigned,int){}
 void stack_metric(EntityId,int,I64,bool,buffs::Change){}
 EventId create_stack_event(const buffs::StackEvent& row){events.push_back(row);return static_cast<EventId>(events.size());}
 void log_stack_event(EventId){}
 void buff_label(const buffs::Label& row){labels.push_back(row);}
 void emit_stack_changed(std::uint8_t side,int type,I64 amount,EventId event){if(callback)callback(side,type,amount,event);}
 void begin_delayed_logging(){throw std::runtime_error("Bewitchment must inherit immediate mode");}
 void flush_logging(){throw std::runtime_error("Bewitchment must not flush delayed mode");}
 void stop(Domain,unsigned,EntityId){throw std::runtime_error("real stack helper failure");}
 arrays::IntArray rule_dynamic_get_types(EntityId item){type_visits.push_back(item);return item==no_entity?arrays::IntArray{}:type_arrays[item];}
#include "../generator/type_count_atoms.inc"
#include "../generator/random_stack_atoms.inc"
// Verbatim Host helper SHA256 ea264fc180644a1fbb6d821248726c93979be39837fbd68aa583ca1d0862accf
F64 rule_base_get_chance(EntityId self,unsigned index=1) const {
    const auto& i=s.item(self);const unsigned slot=index==1?7:8;
    const auto override=i.stat_display_overrides[slot];
    if((i.stat_display_override_mask&(1u<<slot))&&override!=0.0)return override;
    const double base=index==1?s.meta(self).chance:s.meta(self).chance2;
    const double additive=index==1?i.bonus_chance_additive1:i.bonus_chance_additive2;
    return std::clamp((base+additive)*((100.0+i.bonus_chance_mult)/100.0),0.0,100.0);
}
// Verbatim Host helper SHA256 8df2798967bdc6ab84d1509f87564e39a43f314c88756389eb363748afb1356e
template<class N> bool rule_roll_chance(EntityId self,N chance) {
    const auto& i=s.item(self);
    // Source rollChance uses un-clamped applyBonusChance,not getChance's
    // tooltip override/clamp. BalancedRng owns its exact draw behavior.
    const auto target=numeric::mul(numeric::add(chance,i.bonus_chance_additive1),
                                  numeric::div(numeric::add(I64{100},i.bonus_chance_mult),F64{100.0}));
    return roll_percent(s.item(self).chance_rng,target);
}
// Verbatim Host helper SHA256 99f3d3d0baf41f45627446fcc7024e04202bf0328394b9bf7d3d3b37e6fc980f
bool rule_roll_chance(EntityId self) { return rule_roll_chance(self,s.meta(self).chance); }
#include "../generator/bewitchment_atoms.inc"
};
#if defined(__GNUC__)
#define BEW_OPAQUE __attribute__((noinline,noipa))
#else
#define BEW_OPAQUE __declspec(noinline)
#endif
// Reference boundary models frozen getChance function call, not invented
// extra FP expressions. No forced status bits or duplicate arithmetic.
BEW_OPAQUE F64 source_get_chance(Host& h){return h.rule_base_get_chance(2);}
BEW_OPAQUE bool reference_roll(Host& h,bewitchment::Counts counts){
 const auto original=source_get_chance(h);
 if(!counts.present)return h.rule_roll_chance(2); // Source numeric*Null has no numeric product.
 return h.rule_roll_chance(2,numeric::mul(original,counts.values[0]));
}
BEW_OPAQUE bool actual_roll(Host& h,bewitchment::Counts counts){
 return h.rule_bewitchment_roll<0>(2,h.rule_base_get_chance(2),counts);
}
struct CsrRestore{unsigned value=_mm_getcsr();~CsrRestore(){_mm_setcsr(value);}};
unsigned controls(unsigned old,unsigned mode){return(old&~(0x6000u|0x8000u|0x40u|0x3fu))|((mode&3u)<<13)|((mode&4u)?0x8000u:0u)|((mode&8u)?0x40u:0u);}
void cap_ties_and_Null_fourth_real_gain(){
 Host h;
 for(int type=108;type<=110;++type){
  auto event=h.rule_random_stack_give(2,1,type,I64{10000},EventId{17});
  check(event!=no_event&&h.s.characters[1].buff[type-100].amount==10000,"real shared gain reaches Source cap10000,no replay.current shortcut");
 }
 h.bounds.clear();auto expected=h.s.rng.core;
 for(I64 count:{I64{3},I64{2},I64{1},I64{0}}){I64 out=0;check(expected.randi_range(0,count-1,out),"reference exact selector range");}
 auto picked=h.rule_bewitchment_least(4,1,scalar_views::debuffs());
 check(h.bounds==std::vector<std::pair<I64,I64>>{{0,2},{0,1},{0,0},{0,-1}},"all10000 ties:3/2/1/empty API sites preserved");
 check(h.s.rng.core.get_state()==expected.get_state(),"actual shared RNG state after exact ranges");
 check(picked.size()==4&&!picked[3].present&&picked.at(I64Choice::none())==1,"real Null inserted fourth after3 saturated local priors");
 for(int type=108;type<=110;++type)check(picked.at(I64Choice::some(type))==1,"each cap key chosen once");
 const auto old=picked;auto updated=h.rule_bewitchment_add(picked,108,2);
 check(old.at(I64Choice::some(108))==1&&updated.at(I64Choice::some(108))==3&&updated.size()==4&&!updated[3].present,"copyAdd updates value;retains order,Null and old snapshot");
 Host empty;auto none=empty.rule_bewitchment_least(4,no_entity,scalar_views::debuffs());
 check(none.size()==1&&!none[0].present&&none.at(I64Choice::none())==4,"Null target is not defaultself;local realNull count accumulates");
 check(empty.bounds==std::vector<std::pair<I64,I64>>{{0,-1},{0,0},{0,0},{0,0}},"inserted Null prior participates after empty first draw");
}
void closed_twelve_key_value(){
 bewitchment::Picks p;
 for(I64 n=100;n<=110;++n)p.add(I64Choice::some(n),n-99);
 p.add(I64Choice::none(),7);
 check(p.size()==12&&!p[11].present,"all11Int keys plus realNull fit distinct12slot storage");
 for(I64 n=100;n<=110;++n)check(p.at(I64Choice::some(n))==n-99,"closed trueInt counts");
 p.add(I64Choice::none(),1);check(p.size()==12&&p.at(I64Choice::none())==8,"Null re-add preserves slot and first insertion");
}
void true_count_snapshot(){
 Host h;auto types=h.type_store.make(std::array<I64,4>{26,25,26,28});check(bool(types),"real type Array");h.type_arrays[2]=types.value;
 auto items=h.item_store.make(std::array<EntityId,2>{2,2});check(bool(items),"real Item Array");
 bewitchment::Counts initial{};check(!initial.present,"Source initialNull,not presentzero");
 auto count=h.rule_bewitchment_counts(2,items.value);
 check(count.present&&count.values==std::array<I64,3>{4,2,2}&&h.type_visits==std::vector<EntityId>{2,2},"real countTypes traversal includes duplicate types/occurrences");
 check(arrays::append(types.value,I64{26})==arrays::Status::ok,"mutate producer after snapshot");
 check(count.values[0]==4,"private value does not alias later getTypes header");
 auto published=h.rule_bewitchment_counts(2,{});check(published.present&&published.values==std::array<I64,3>{0,0,0},"countTypes(Null iterable) publishes real presentzero;not initialNull");
}
void Null_key_full_boundary_and_parent(){
 Host h;const auto core=h.s.rng.core.get_state(),math=h.s.rng.math.get_state();
 CsrRestore restore;_mm_setcsr(controls(restore.value,0));const auto csr=_mm_getcsr();
 auto target=h.rule_opponent(2);
 check(h.rule_bewitchment_give(2,target,I64Choice::none(),4,73)==no_event,"real Null key full shared guard/round closure");
 check(h.opponent_calls==1&&h.amplification_calls==0&&h.events.empty()&&h.labels.empty(),"caller resolvedtarget;missingBuff never reaches amp/labels/event");
 check(h.s.rng.core.get_state()==core&&h.s.rng.math.get_state()==math&&_mm_getcsr()==csr,"Null multiply/round has no spurious FP/RNG");
 h.rule_bewitchment_give(2,no_entity,I64Choice::none(),1,73);
 h.rule_bewitchment_give(2,1,I64Choice::none(),0,73);
 bewitchment::Picks p; p.add(I64Choice::none(),4);p.add(I64Choice::some(108),2);p.add(I64Choice::some(109),1);
 const auto outer=p;bool nested=false;
 h.callback=[&](std::uint8_t,int,I64,EventId){if(!nested){nested=true;auto local=h.rule_bewitchment_least(1,1,scalar_views::debuffs());check(local.size()==1,"real synchronous callback can nest selector");}};
 for(std::size_t n=0,len=p.size();n<len;++n){const auto key=p[n];const auto receiver=h.rule_opponent(2);h.rule_bewitchment_give(2,receiver,key,p.at(key),73);}
 check(h.events.size()==2&&h.events[0].type==108&&h.events[1].type==109&&h.events[0].parent==73&&h.events[1].parent==73,"following valid keys use real gain,original parent and order");
 check(p.values==outer.values&&p.order==outer.order&&nested,"unique local survives nested selector,not mutable temporary alias");
}
void nullable_probability16csr(){
 CsrRestore restore;
 for(unsigned mode=0;mode<16;++mode)for(unsigned scenario=0;scenario<4;++scenario){
  Host actual,reference;
  for(auto* h:{&actual,&reference}){
   h->s.item(2).bonus_chance_additive1=scenario==3?0.1:5.0;
   h->s.item(2).bonus_chance_mult=scenario==3?0.3:0.0;
   if(scenario==2){h->s.item(2).stat_display_override_mask=1u<<7;h->s.item(2).stat_display_overrides[7]=42.0;}
  }
  bewitchment::Counts counts;counts.present=scenario!=0;counts.values={scenario==1?I64{0}:I64{1},0,0};
  _mm_setcsr(controls(restore.value,mode));auto a=actual_roll(actual,counts);auto ac=_mm_getcsr();
  _mm_setcsr(controls(restore.value,mode));auto r=reference_roll(reference,counts);auto rc=_mm_getcsr();
  check(a==r&&ac==rc,"whole actual nullable caller matches opaque Source-expression FP and Bool16CSR");
  const auto& x=actual.s.item(2).chance_rng;const auto& y=reference.s.item(2).chance_rng;
  check(x.expected_wins==y.expected_wins&&x.wins==y.wins&&x.last_result==y.last_result&&actual.s.rng.core.get_state()==reference.s.rng.core.get_state(),"BalancedRng history and actual Core stream preserved");
 }
 _mm_setcsr(controls(restore.value,0));
 Host absent,present0,present1;for(auto* h:{&absent,&present0,&present1})h->s.item(2).bonus_chance_additive1=5.0;
 bewitchment::Counts zero;zero.present=true;bewitchment::Counts one=zero;one.values[0]=1;
 actual_roll(absent,{});actual_roll(present0,zero);actual_roll(present1,one);
 check(absent.s.item(2).chance_rng.expected_wins==0.15&&present0.s.item(2).chance_rng.expected_wins==0.05&&present1.s.item(2).chance_rng.expected_wins==0.20,"absent rawbase15 differs from present0->5 and present1->20;not secondgetChance");
}
} // namespace
int main(){try{
 cap_ties_and_Null_fourth_real_gain();closed_twelve_key_value();true_count_snapshot();Null_key_full_boundary_and_parent();nullable_probability16csr();
 std::printf("{\"passed\":true,\"checks\":%u,\"mxcsr_modes\":16,\"scope\":\"private value/real countTypes+shared Buff/RNG+verbatim chance;exterior ports;not whole36\"}\n",checks);return 0;
}catch(const std::exception& e){std::fprintf(stderr,"bewitchment:%s checks=%u\n",e.what(),checks);return 1;}}
