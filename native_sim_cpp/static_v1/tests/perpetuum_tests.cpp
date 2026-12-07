// Actual new predicate;actual Source-generated three methods inserted below.
// Existing FloatStore/numeric tags/Buff/Event/Bus/visual/RNG are real.
// Actor/descriptor/listener endpoints and prepare storage setup are fixture
// exterior,not whole312/ready/virtual table or canonical battle acceptance.
#include "../runtime/buff_runtime.hpp"
#include "../runtime/event_runtime.hpp"
#include "../runtime/visual_runtime.hpp"
#include "../runtime/numeric_value.hpp"
#include "../generator/typed_dicts.hpp"
#include "../generator/descriptor_ref.hpp"
#include <array>
#include <bit>
#include <cstdio>
#include <memory>
#include <stdexcept>
#include <vector>
#include <xmmintrin.h>
using namespace static_v1;
namespace d=static_v1::dicts;
namespace a=static_v1::arrays;
namespace nv=static_v1::numeric_value;
namespace probe {
// BEGIN ACTUAL SOURCE EMITTER
template<class Host>
inline void rule_PerpetuumMobile_c47776c5fd__onStaminaUsed(Host& h, EntityId self, F64 v_amount) {
    auto& t1 = h.spent;
    const numeric_value::Value t2 = t1;
    const F64 t3 = v_amount;
    t1 = numeric_value::Value::from_float(numeric_value::add(t2, t3));
}

template<class Host>
inline void rule_PerpetuumMobile_c47776c5fd__onBuffChanged(Host& h, EntityId self, I64 v_amount, EventId v_event) {
    const I64 t1 = v_amount;
    const I64 t2 = I64{0};
    const bool t3 = numeric::lt(t1, t2);
    bool t4 = numeric::truth(t3);
    if (t4) {
        const EventId t5 = v_event;
        const bool t6 = h.rule_event_used_param(t5);
        t4 = numeric::truth(t6);
    }
    if (numeric::truth(t4)) {
        const I64 t7 = v_amount;
        const I64 t8 = numeric::neg(t7);
        I64 v_used = t8;
        const EventId t9 = v_event;
        const I64 t10 = h.rule_event_type(t9);
        I64 v_buffType = t10;
        const dicts::FloatDict t11 = h.buckets;
        const I64 t12 = v_buffType;
        const I64 t13 = v_used;
        const F64 t14 = h.rule_dict_lookup(t11, t12);
        const F64 t15 = numeric::add(t14, t13);
        h.rule_dict_set(t11, t12, t15);
    } else {
    }
}

template<class Host>
inline void rule_PerpetuumMobile_c47776c5fd__doCooldownEffect(Host& h, EntityId self) {
    const dicts::FloatDict t1 = h.buckets;
    const arrays::IntArray t2 = h.rule_dict_keys(t1);
    const auto t5 = h.rule_array_capture(t2);
    const std::uint32_t t3 = t5.length;
    for (std::uint32_t t4 = 0; t4 < t3; ++t4) {
        I64 v_buffType = arrays::captured_at_assume_in_range(t5, t4);
        const dicts::FloatDict t6 = h.buckets;
        const I64 t7 = v_buffType;
        const F64 t8 = h.rule_dict_lookup(t6, t7);
        const F64 t9 = h.buff_scale;
        const F64 t10 = numeric::mul(t8, t9);
        const F64 t11 = numeric::round(t10);
        const I64 t12 = numeric::as_int(t11);
        I64 v_toRefund = t12;
        const I64 t13 = v_toRefund;
        const I64 t14 = I64{0};
        const bool t15 = numeric::gt(t13, t14);
        if (numeric::truth(t15)) {
            const dicts::FloatDict t16 = h.buckets;
            const I64 t17 = v_buffType;
            const I64 t18 = v_toRefund;
            const F64 t19 = h.rule_dict_lookup(t16, t17);
            const F64 t20 = numeric::sub(t19, t18);
            h.rule_dict_set(t16, t17, t20);
            const EntityId t21 = h.rule_base_character(self);
            const I64 t22 = v_buffType;
            const I64 t23 = v_toRefund;
            const EventId t24 = h.rule_give_stacks(self, t21, t22, t23, no_event);
        } else {
        }
    }
    const numeric_value::Value t25 = h.spent;
    const F64 t26 = h.stamina_scale;
    const F64 t27 = numeric_value::mul(t25, t26);
    h.rule_give_stamina(self, t27);
    const I64 t28 = I64{0};
    const numeric_value::Value t29 = numeric_value::Value::from_int(t28);
    h.spent = t29;
    const EventId t30 = h.rule_activate(self);
}

// END ACTUAL SOURCE EMITTER
}
namespace {
unsigned checks=0;
void check(bool ok,const char* why){++checks;if(!ok)throw std::runtime_error(why);}
bool same_rng(const RngStream& a,const RngStream& b){return a.pcg.state==b.pcg.state&&a.pcg.inc==b.pcg.inc&&a.current_seed==b.current_seed&&a.inc==b.inc&&a.randomized_flag==b.randomized_flag;}
struct Host {
    enum class Domain{buff,unsupported};
    std::unique_ptr<battle::BattleState> owner=std::make_unique<battle::BattleState>();
    battle::BattleState& s=*owner;
    buffs::Runtime stacks;events::Runtime event;
    std::unique_ptr<visual::Runtime> visual_owner=std::make_unique<visual::Runtime>();
    visual::Runtime& visuals=*visual_owner;
    d::FloatStore maps;a::Store<I64> keys;
    d::FloatDict buckets{};
    nv::Value spent=nv::Value::from_float(F64{0.0});
    F64 buff_scale=0.3,stamina_scale=0.3;
    EntityId receiver=0;
    I64 descriptor_classes=64;
    DescriptorRef descriptor{312,true};
    unsigned descriptor_reads=0,scalar_reads=0,characters=0,activations=0,callbacks=0;
    unsigned query_errors=0,last_error=0;
    bool mutate_future=false;
    bool retain_visual_rng=true;
    std::vector<I64> observed_types;
    Host(){
        check(s.reset(1),"one actual ItemState");s.item_count=1;s.item(2).id=2;s.item(2).side=0;s.item(2).item_id=312;
        for(auto& power:s.item(2).buff_power)power=1.0;
        for(auto& c:s.characters){c.max_stamina=100.0;for(auto& b:c.buff){b.max_stacks=10000;b.timer.wait_time=1.0;b.timer.time_left=-1.0;b.timer_member_epoch=-1;}}
        s.rng.core=RngStream::seeded(42);s.rng.math=RngStream::seeded(49);
        stacks.reset();event.reset(3);visuals.initialize(true,false);
        auto made=maps.make_empty();check(bool(made),"fresh actual FloatDict");buckets=made.value;
    }
    static SignalKey signal(int type){
        constexpr SignalKey rows[]={static_cast<SignalKey>(catalog::signals::Key::character_lucky_changed),
          static_cast<SignalKey>(catalog::signals::Key::character_regeneration_changed),
          static_cast<SignalKey>(catalog::signals::Key::character_vampirism_changed),
          static_cast<SignalKey>(catalog::signals::Key::character_spikes_changed),
          static_cast<SignalKey>(catalog::signals::Key::character_mana_changed),
          static_cast<SignalKey>(catalog::signals::Key::character_empower_changed),
          static_cast<SignalKey>(catalog::signals::Key::character_heat_changed)};
        return rows[type-101];
    }
    // Storage/registration setup only. Actual prepare body remains Source and
    // needs Root's full entry probe. This checks real Bus duplicate semantics.
    void setup_prefix(){
        for(int type=101;type<=107;++type)check(event.bus.connect(0,signal(type),2,1),"register seven callbacks without emission");
        for(I64 type=101;type<=107;++type)rule_dict_set(buckets,type,F64{0.0});
        spent=nv::Value::from_int(I64{0});
    }
    DescriptorRef rule_item_descriptor(EntityId){++descriptor_reads;return descriptor;}
    template<auto Member,class N>N rule_descriptor_scalar(DescriptorRef ref,N default_value){
        ++scalar_reads;return ref.full?static_cast<N>(descriptor_classes):default_value;
    }
#include "../generator/perpetuum_atoms.inc"
    template<class N>void rule_dict_set(d::FloatDict dict,I64 type,N value){check(d::set(dict,type,value)==d::Status::ok,"actual typed set");}
    F64 rule_dict_lookup(d::FloatDict dict,I64 type){auto result=d::lookup(dict,type);check(bool(result),"present Float bucket");return result.value;}
    a::IntArray rule_dict_keys(d::FloatDict dict){auto result=d::keys(dict,keys);check(bool(result),"fresh ordered keys");return result.value;}
    a::Capture<I64> rule_array_capture(a::IntArray list){auto result=a::capture(list);check(bool(result),"captured keys length");return result.value;}
    EntityId rule_base_character(EntityId self){check(self==2,"actual origin for live fixture actor");++characters;return receiver;}
    EntityId rule_character(EntityId self){return rule_base_character(self);}
    EventId rule_activate(EntityId){++activations;return no_event;}
    battle::BattleState& state(){return s;}
    bool in_timer_pass(){return false;}bool native_frame_rng(){return true;}
    bool flip_percent(F64 chance){return s.rng.core.flip(chance/100.0);}
    F64 amplification_chance(EntityId,int){return 0.0;}
    int item_side(EntityId id){return s.item(id).side;}
    void buff_counter(unsigned,int){}
    void stack_metric(EntityId,int,I64,bool,buffs::Change){}
    bool fight_ended()const{return false;}
    void on_log(const events::Event&){}
    EventId create_stack_event(const buffs::StackEvent& value){
        auto id=event.events.create(s.time,value.type,events::Origin::item(value.item),value.parent,value.side);
        auto* row=event.events.get(id);row->params=events::amount_int|events::used|events::reflected;
        row->integer=value.amount;row->was_used=value.used;row->was_reflected=value.reflected;
        if(value.kind==buffs::EventKind::Protect){row->params|=events::protected_stack;row->was_protected=true;}
        if(value.kind==buffs::EventKind::Resist){row->params|=events::resisted;row->was_resisted=true;}
        return id;
    }
    void log_stack_event(EventId id){event.emit(*this,no_entity,no_signal,id,{});}
    void emit_stack_changed(std::uint8_t side,int type,I64 amount,EventId id){EventArgs args;args.integer=amount;args.event=id;args.origin=side;event.emit(*this,side,signal(type),id,args);}
    void dispatch(EntityId,MethodId,const EventArgs& args){
        ++callbacks;const auto* row=event.events.get(args.event);observed_types.push_back(row->type);
        check(row->parent==no_event&&row->origin.entity==2,"refund uses original defaultNull parent and self origin");
        if(mutate_future&&row->type==101){
            check(rule_dict_lookup(buckets,101)==F64{7.0},"current bucket subtracted BEFORE synchronous gain listener");
            // Source foreach captured keys,not values: mutate next bucket and
            // actor. Next generated iteration must observe both live values.
            rule_dict_set(buckets,I64{102},F64{20.0});receiver=1;
        }
    }
    void buff_label(const buffs::Label& value){
        if(value.kind==buffs::LabelKind::Item)check(visuals.item_label(s,value.item)==visual::Status::ok,"real item label RNG");
        else{visual::Point point{};check(visuals.buff_label_position(s,point)==visual::Status::ok,"real Buff label");(void)visuals.buff_label_direction(s);}
    }
    void stop(Domain,unsigned,EntityId){throw std::runtime_error("actual Buff transition failure");}
    void stop(Domain domain,unsigned code){check(domain==Domain::unsupported,"query domain");++query_errors;last_error=code;}
#include "../generator/event_query_atoms.inc"
// Exact required gain templates extracted from temporary_stack_atoms.inc.
// Unused max-stamina/health-to-block APIs are outside this component scope.
template<bool Temporary,class Key,class Amount,class Duration>
EventId rule_item_stack_gain(EntityId self,EntityId target,Key raw_type,
        Amount amount,Duration duration,EventId parent=no_event) {
    static_assert(numeric::is_scalar<Key>&&numeric::is_scalar<Amount>&&numeric::is_scalar<Duration>);
    I64 key;
    if constexpr(std::is_same_v<Key,F64>) {
        // Keep the explicit Float->Int annotation before even a non-positive
        // amount return;the conversion can carry source FP flags.
        volatile I64 converted=numeric::as_int(raw_type);key=converted;
    } else key=numeric::as_int(raw_type);
    if(!numeric::gt(amount,I64{0}))return no_event;
    if(key<I64{100}||key>I64{110}) {
        // The closed source buffPowers dictionary has only these Int keys.
        // Missing power:amount*Null -> Null,round(Null) -> Float+0. Do NOT
        // multiply amount by numeric0 (different FP work). Missing target
        // Buff then returns Null;its duration annotation is never executed.
        (void)numeric::round(F64{0.0});
        return no_event;
    }
    const auto type=static_cast<std::int32_t>(key);
    volatile F64 evaluated_round=numeric::round(numeric::mul(amount,s.item(self).buff_power[type-100]));
    const F64 rounded=evaluated_round;
    // Source still computed multiplication/round above on a Null receiver.
    if(target==no_entity)return no_event;
    const I64 count=numeric::as_int(rounded); // Character.gainStacks[Temporary]
    F64 actual_duration=-1.0;
    if constexpr(Temporary) {
        // The valid Buff callee enters its Float annotation even count<=0.
        volatile F64 converted=numeric::as_float(duration);actual_duration=converted;
    }
    const auto result=stacks.gain(*this,static_cast<std::uint8_t>(target),type,count,actual_duration,self,parent);
    if(!result)stop(Domain::buff,unsigned(result.status),self);
    return result.event;
}

template<class Key,class Amount>
EventId rule_give_stacks(EntityId self,EntityId target,Key type,Amount amount,EventId parent=no_event) {
    return rule_item_stack_gain<false>(self,target,type,amount,F64{-1.0},parent);
}
    EventId create_event(int type,events::Origin origin,EventId parent,int target){return event.events.create(s.time,type,origin,parent,target);}
    void log_event(EventId id){event.emit(*this,no_entity,no_signal,id,{});}
    void checked_visual(visual::Status status){check(status==visual::Status::ok,"actual visual status");}
// BEGIN ACTUAL STAMINA HELPER EXTRACT
template<class N> void rule_give_stamina(EntityId self,N amount,EventId parent=no_event) {
    const auto target=rule_character(self);if(target==no_entity)return;
    auto& c=s.characters[target];c.cur_stamina=numeric::add(c.cur_stamina,amount);
    if(!c.allow_stamina_overflow)c.cur_stamina=std::clamp(c.cur_stamina,0.0,c.max_stamina+c.temp_max_stamina);
    const auto ev=create_event(13,events::Origin::item(self),parent,target);
    if(auto* row=event.events.get(ev)) {
        row->params=events::stamina_float;
        row->real=numeric::div(numeric::floor(numeric::mul(amount,I64{10})),F64{10.0});
    }
    log_event(ev);s.item(self).item_metrics[8]+=numeric::as_float(amount);
    if(retain_visual_rng)checked_visual(visuals.item_label(s,self));
}
// END ACTUAL STAMINA HELPER EXTRACT
};
void predicate_and_FP(unsigned saved){
    for(unsigned mode=0;mode<16;++mode){
        const unsigned csr=(saved&~(0x6000u|0x8040u|0x3fu))|((mode&3u)<<13)|((mode&4u)?0x8000u:0)|((mode&8u)?0x40u:0);
        for(I64 mask:{I64{0},I64{127},I64{64},I64{6},I64{65},I64{1}}){
            Host h;h.descriptor_classes=mask;auto core=h.s.rng.core,math=h.s.rng.math;
            _mm_setcsr(csr);const auto actual=h.rule_perpetuum_engineer_truth(2);auto after=_mm_getcsr();_mm_setcsr(saved);
            check(actual==(mask!=0&&mask!=127&&(mask&64)!=0),"Engineer ordinal6 is fixedbit64,shortcircuit excludes Neutral/None");
            check(h.descriptor_reads==(mask==0||mask==127?1u:2u)&&h.scalar_reads==h.descriptor_reads,"two descriptor evaluations only after class shortcircuit");
            check(after==csr&&same_rng(core,h.s.rng.core)&&same_rng(math,h.s.rng.math),"new Int predicate has no FP/RNG");
        }
    }
    Host h;check(!h.rule_perpetuum_engineer_truth(no_entity)&&h.descriptor_reads==0,"legal ItemNull projects original Native truthfalse");
    h.descriptor=no_descriptor;check(!h.rule_perpetuum_engineer_truth(2)&&h.scalar_reads==0,"Null descriptor shortcircuits without fixed scalar getter");
    h.descriptor={312,false};check(!h.rule_perpetuum_engineer_truth(2),"real named placeholder classes0");
}
#if defined(__GNUC__) && !defined(__clang__)
#define PM_ENTRY __attribute__((noinline,noipa))
#elif defined(_MSC_VER)
#define PM_ENTRY __declspec(noinline)
#else
#define PM_ENTRY __attribute__((noinline))
#endif
PM_ENTRY void spend_entry(Host& h,F64 amount){probe::rule_PerpetuumMobile_c47776c5fd__onStaminaUsed(h,2,amount);}
PM_ENTRY void cooldown_entry(Host& h){probe::rule_PerpetuumMobile_c47776c5fd__doCooldownEffect(h,2);}
PM_ENTRY void buff_callback_entry(Host& h,I64 amount,EventId event){probe::rule_PerpetuumMobile_c47776c5fd__onBuffChanged(h,2,amount,event);}
void callback_domain_and_shortcircuit(){
    Host h;h.setup_prefix();
    buff_callback_entry(h,I64{0},no_event);buff_callback_entry(h,I64{2},no_event);
    check(h.query_errors==0,"actual Source amount>=0 shortcircuit NEVER reads legal NullEvent");
    const auto valid=h.event.events.create(0,101,events::Origin::item(2));
    auto* row=h.event.events.get(valid);row->params=events::amount_int|events::used;row->integer=-2;row->was_used=true;
    buff_callback_entry(h,I64{-2},valid);
    check(h.rule_dict_lookup(h.buckets,101)==2.0,"actual callback adds originalIntused to Floatbucket");
    row=h.event.events.get(valid);row->was_used=false;buff_callback_entry(h,I64{-2},valid);
    check(h.rule_dict_lookup(h.buckets,101)==2.0,"usedfalse does not accumulate");
    // Outside closed registered-producer input domain;this asserts strict
    // failure,NOT equivalence to Source Null.getParam returning Null.
    buff_callback_entry(h,I64{-2},no_event);
    check(h.query_errors==1&&h.last_error==876&&h.rule_dict_lookup(h.buckets,101)==2.0,
          "unadmitted negativeamount+NullEvent stays existing strictquery failure");
}
void field_identity_and_source_cooldown(){
    Host h;check(!h.spent.is_int()&&h.spent.floating()==0.0,"actual declaredFloat0 ctor tag");
    auto header=h.buckets;h.setup_prefix();check(h.spent.is_int()&&h.spent.integer()==0,"prepareInt0 tag");
    auto key_array=h.rule_dict_keys(h.buckets);auto snapshot=h.rule_array_capture(key_array);
    check(snapshot.length==7,"seven present initialized buckets");
    for(std::uint32_t i=0;i<7;++i)check(a::captured_at_assume_in_range(snapshot,i)==I64{101}+i,"insertion order101..107");
    auto other=h.maps.make_empty();check(bool(other)&&!other.value.same_storage(h.buckets),"peritem freshDict distinct identity");
    volatile F64 amount=1.25;spend_entry(h,amount);check(!h.spent.is_int()&&h.spent.floating()==1.25,"real Source writer promotes toFloat");
    h.setup_prefix();check(header.same_storage(h.buckets)&&h.spent.is_int(),"repeatprepare retains same header and resetsInt0");
    h.rule_dict_set(h.buckets,I64{101},F64{10.0});h.rule_dict_set(h.buckets,I64{102},F64{10.0});
    spend_entry(h,amount);h.mutate_future=true;
    const auto math=h.s.rng.math;auto expected_core=h.s.rng.core;
    cooldown_entry(h);
    check(h.s.characters[0].buff[1].amount==3,"first refund to first live actor");
    check(h.s.characters[1].buff[2].amount==6,"listener changed futurebucket before lookup and live actor before nextgive");
    check(h.rule_dict_lookup(h.buckets,102)==14.0,"future bucket was read20 then actual subtract6");
    check(h.spent.is_int()&&h.spent.integer()==0&&h.activations==1&&h.characters==3,"Source resets after stamina refund then activates,three live actor calls");
    check(h.callbacks==2&&h.observed_types==std::vector<I64>{101,101},"repeat registration preserved duplicate synchronous listeners");
    const auto* stamina=h.event.events.get(h.event.events.count);
    check(stamina&&stamina->type==13&&stamina->parent==no_event&&stamina->target==1,"stamina event uses final live actor and defaultNull parent");
    for(int draw=0;draw<6;++draw)(void)expected_core.randf_range(0.0,1.0);
    check(same_rng(h.s.rng.core,expected_core)&&same_rng(h.s.rng.math,math),"real twoBuff labels+stamina label consume exactly6Core,zeroMath draws");
    check(header.same_storage(h.buckets)&&a::captured_at_assume_in_range(snapshot,1)==102,"cooldown retains header and old keys snapshot");
    Host empty;empty.setup_prefix();cooldown_entry(empty);check(empty.spent.is_int()&&empty.activations==1,"no-spend Int0 refund path staysInt reset and activates");
}
}
int main(){auto saved=_mm_getcsr();try{predicate_and_FP(saved);callback_domain_and_shortcircuit();field_identity_and_source_cooldown();_mm_setcsr(saved);
    std::printf("{\"passed\":true,\"checks\":%u,\"predicate_mxcsr_modes\":16,\"scope\":\"actual312 emitted three methods+real Dict/numeric/Buff/Event/visual/RNG;fixture actor/descriptor/prepare exterior,not whole312\"}\n",checks);return 0;
}catch(const std::exception& e){_mm_setcsr(saved);std::fprintf(stderr,"%s\n",e.what());return 1;}}
