// Scope: mechanically extracted current F64 production helper vs independent
// ordinary Source-return reference. I64 is PROPOSED ONLY until Root installs
// it and mechanically checks the body/tag. No Rainbow leaf/callback generated.
// The old F64 Point-DCE probe is intentionally allowed to fail strict MXCSR.
#include "../runtime/visual_runtime.hpp"
#include "../runtime/event_runtime.hpp"
#include "../runtime/compact_events.hpp"
#include "../runtime/numeric.hpp"
#include <array>
#include <bit>
#include <cstddef>
#include <cstdio>
#include <limits>
#include <memory>
#include <stdexcept>
#include <vector>
#include <xmmintrin.h>
using namespace static_v1;
namespace {
unsigned checks=0;
constexpr std::uint32_t proposed_stamina_int=16384u; // not yet a production enum
void check(bool ok,const char* why){++checks;if(!ok)throw std::runtime_error(why);}
bool bits(F64 a,F64 b){return std::bit_cast<std::uint64_t>(a)==std::bit_cast<std::uint64_t>(b);}
bool rng_same(const RngStream& a,const RngStream& b){return a.pcg.state==b.pcg.state&&a.pcg.inc==b.pcg.inc&&a.current_seed==b.current_seed&&a.inc==b.inc&&a.randomized_flag==b.randomized_flag;}
struct Restore{unsigned saved=_mm_getcsr();~Restore(){_mm_setcsr(saved);}};
struct Port {unsigned stage;unsigned csr;std::uint64_t temp,cur,metric;friend bool operator==(const Port&,const Port&)=default;};
struct Host;
__attribute__((noinline,noipa)) void source_entry(Host&,F64,EventId,bool);
__attribute__((noinline,noipa)) void source_entry(Host&,I64,EventId,bool);
struct Host {
    std::unique_ptr<battle::BattleState> storage=std::make_unique<battle::BattleState>();
    battle::BattleState& s=*storage;
    std::unique_ptr<visual::Runtime> visual_storage=std::make_unique<visual::Runtime>();
    visual::Runtime& visuals=*visual_storage;
    events::Runtime event;
    bool retain_visual_rng=true,ended=false,reference=false,nest=false;
    unsigned characters=0,labels=0,dispatches=0;
    EntityId target=0;
    std::vector<Port> ports;
    Host(){
        check(s.reset(1),"real active ItemState prefix");s.item_count=1;
        auto& item=s.item(2);item.id=2;item.side=0;item.item_id=360;item.meta_index=360;
        s.time=0.125;s.combat_time=0.125;
        s.rng.core=RngStream::seeded(42);s.rng.math=RngStream::seeded(99);
        for(auto& c:s.characters){c.temp_max_stamina=0.0;c.cur_stamina=2.0;}
        item.item_metrics[8]=0.0;for(auto& slot:item.buff_label_timestamps)slot=0.0;
        visuals.initialize(true,false);event.reset(3);
    }
    void port(unsigned stage){const auto& c=s.characters[0];ports.push_back({stage,_mm_getcsr(),std::bit_cast<std::uint64_t>(c.temp_max_stamina),std::bit_cast<std::uint64_t>(c.cur_stamina),std::bit_cast<std::uint64_t>(s.item(2).item_metrics[8])});}
    EntityId rule_character(EntityId self){check(self==2,"actual self-origin Item");++characters;port(characters);return target;}
    EventId create_event(int type,events::Origin origin,EventId parent=no_event,int side=-999){
        port(10);auto id=event.events.create(s.combat_time,type,origin,parent,side);
        check(id!=no_event,"bounded real EventStore creation");return id;
    }
    bool fight_ended()const{return ended;}
    void on_log(const events::Event&){port(20);}
    void log_event(EventId id){port(15);EventArgs args;args.event=id;auto* row=event.events.get(id);args.origin=row?row->origin.entity:no_entity;event.emit(*this,no_entity,no_signal,id,args);}
    void checked_visual(visual::Status status){check(status==visual::Status::ok,"real visual status");++labels;port(30);}
    void dispatch(EntityId,std::uint16_t,const EventArgs&);
// BEGIN ACTUAL_F64_EXTRACT
void rule_give_max_stamina_temporary(EntityId self,F64 amount,EventId parent=no_event,bool filled=true) {
    // Only F64 amount is opened:the source event stores raw "stamina" tag;
    // current Event transport has no staminaInt/staminaBool parameter bit.
    const auto target=rule_character(self);
    if(target==no_entity)return;
    if(numeric::eq(amount,I64{0}))return;
    auto& character=s.characters[target];
    character.temp_max_stamina=numeric::as_float(numeric::add(character.temp_max_stamina,amount));
    if(filled&&numeric::gt(amount,I64{0}))
        character.cur_stamina=numeric::as_float(numeric::add(character.cur_stamina,amount));
    // No immediate clamp for negative/overflowing current stamina. The source
    // shared physics consumer handles later clamping at its original phase.
    const auto event_id=create_event(20,events::Origin::item(self),parent);
    if(auto* row=event.events.get(event_id)) {row->params=events::stamina_float;row->real=amount;}
    // Factory snapshots resolve virtual item.character twice BEFORE logEvent.
    (void)rule_character(self);
    (void)rule_character(self);
    log_event(event_id);
    if(filled) {
        // staminaChanged(amount:Float,Added_Player:Int0):fixed metric index8,
        // but its character() argument is still evaluated before addMetric.
        (void)rule_character(self);
        s.item(self).item_metrics[8]=numeric::add(s.item(self).item_metrics[8],amount);
        // snapshotItemMetric is the installed empty NativeHook.
    }
    // Negative amount and filled=false still get the source label slot2draws.
    if(retain_visual_rng)checked_visual(visuals.item_label(s,self));
    // Native spawnLabelOnItem/onMaxStaminaChangedUI add no state/RNG.
}
// END ACTUAL_F64_EXTRACT
// BEGIN PROPOSED_I64_NOT_INSTALLED
void rule_give_max_stamina_temporary_proposed_int(EntityId self,I64 amount,EventId parent=no_event,bool filled=true) {
    const auto target=rule_character(self);
    if(target==no_entity)return;
    if(numeric::eq(amount,I64{0}))return;
    auto& character=s.characters[target];
    character.temp_max_stamina=numeric::as_float(numeric::add(character.temp_max_stamina,amount));
    if(filled&&numeric::gt(amount,I64{0}))
        character.cur_stamina=numeric::as_float(numeric::add(character.cur_stamina,amount));
    const auto event_id=create_event(20,events::Origin::item(self),parent);
    if(auto* row=event.events.get(event_id)) {row->params=proposed_stamina_int;row->integer=amount;}
    (void)rule_character(self);
    (void)rule_character(self);
    log_event(event_id);
    if(filled) {
        // Source annotated staminaChanged entry BEFORE its character() arg.
        volatile F64 metric_amount=numeric::as_float(amount);
        (void)rule_character(self);
        s.item(self).item_metrics[8]=numeric::add(s.item(self).item_metrics[8],F64(metric_amount));
    }
    if(retain_visual_rng)checked_visual(visuals.item_label(s,self));
}
// END PROPOSED_I64_NOT_INSTALLED
};
// Ordinary Source-return boundary: same real CoreRng primitive, not the
// candidate item_label wrapper. Return cannot disappear across noipa call.
__attribute__((noinline,noipa))
F64 source_range_return(RngStream& rng,F64 from,F64 to){return rng.randf_range(from,to);}
void source_label(Host& h){
    auto& slots=h.s.item(2).buff_label_timestamps;
    for(auto& until:slots)if(h.s.time>=until){
        until=h.s.time+0.5;
        (void)source_range_return(h.s.rng.core,-10.0,10.0);
        (void)source_range_return(h.s.rng.core,-10.0,10.0);
        h.checked_visual(visual::Status::ok);return;
    }
    (void)source_range_return(h.s.rng.core,-30.0,30.0);
    (void)source_range_return(h.s.rng.core,-30.0,30.0);
    h.checked_visual(visual::Status::ok);
}
// Independent Source scalar operators. Runtime two-operand calls preserve
// gd_gt(Int,Int)'s Double comparison, not an optimized sign-only replacement.
__attribute__((noinline,noipa)) bool source_gt(I64 a,I64 b){return static_cast<F64>(a)>static_cast<F64>(b);}
__attribute__((noinline,noipa)) bool source_gt(F64 a,I64 b){return a>static_cast<F64>(b);}
__attribute__((noinline,noipa))
void source_stamina_changed(Host& h,F64 amount){
    // The C++ Float parameter is the Source annotation boundary; no synthetic
    // flag writes. getMultiMetricIndex(Added_Player,Stamina) gives Int8.
    (void)h.rule_character(2);
    h.s.item(2).item_metrics[8]=h.s.item(2).item_metrics[8]+amount;
}
template<class Amount>
void source_body(Host& h,Amount amount,EventId parent,bool filled){
    const auto target=h.rule_character(2);
    if(target==no_entity)return; // call on Null never enters Character
    if(amount==Amount{0})return;
    auto& c=h.s.characters[target];
    c.temp_max_stamina=c.temp_max_stamina+static_cast<F64>(amount);
    if(filled&&source_gt(amount,I64{0}))c.cur_stamina=c.cur_stamina+static_cast<F64>(amount);
    const auto id=h.create_event(20,events::Origin::item(2),parent);
    auto* row=h.event.events.get(id);
    if constexpr(std::is_same_v<Amount,I64>){row->params=proposed_stamina_int;row->integer=amount;}
    else{row->params=events::stamina_float;row->real=amount;}
    // Actual two snapshotCharacterStat arguments; installed hooks are Pass.
    (void)h.rule_character(2);(void)h.rule_character(2);
    h.log_event(id);
    if(filled)source_stamina_changed(h,static_cast<F64>(amount));
    source_label(h); // getNextFreeLabelPosition ordinary return, then empty UI
}
__attribute__((noinline,noipa)) void source_entry(Host& h,F64 amount,EventId parent,bool filled){source_body(h,amount,parent,filled);}
__attribute__((noinline,noipa)) void source_entry(Host& h,I64 amount,EventId parent,bool filled){source_body(h,amount,parent,filled);}
__attribute__((noinline,noipa)) void actual_entry(Host& h,F64 amount,EventId parent,bool filled){h.rule_give_max_stamina_temporary(2,amount,parent,filled);}
__attribute__((noinline,noipa)) void actual_entry(Host& h,I64 amount,EventId parent,bool filled){h.rule_give_max_stamina_temporary_proposed_int(2,amount,parent,filled);}
void Host::dispatch(EntityId,std::uint16_t,const EventArgs& args){
    ++dispatches;port(40);
    if(nest){nest=false;
        if(reference)source_entry(*this,F64{2.0},args.event,true);
        else rule_give_max_stamina_temporary(2,F64{2.0},args.event,true);
    }
}
bool same_event(const events::Event& a,const events::Event& b){
    return bits(a.timestamp,b.timestamp)&&a.id==b.id&&a.parent==b.parent&&a.type==b.type&&a.target==b.target&&a.origin.kind==b.origin.kind&&a.origin.entity==b.origin.entity&&a.origin.stack==b.origin.stack&&a.params==b.params&&a.integer==b.integer&&bits(a.real,b.real)&&a.was_reflected==b.was_reflected&&a.was_used==b.was_used&&a.was_protected==b.was_protected&&a.was_resisted==b.was_resisted&&a.parameter_item==b.parameter_item;
}
void equal(const Host& a,const Host& b){
    for(unsigned side=0;side<2;++side){check(bits(a.s.characters[side].temp_max_stamina,b.s.characters[side].temp_max_stamina),"tempMax original Float store");check(bits(a.s.characters[side].cur_stamina,b.s.characters[side].cur_stamina),"curStamina original Float store");}
    check(bits(a.s.item(2).item_metrics[8],b.s.item(2).item_metrics[8]),"late annotated Float metric store");
    check(a.characters==b.characters&&a.labels==b.labels&&a.dispatches==b.dispatches,"4getter/label/no invented callback count");
    check(a.ports==b.ports,"operation order and FP/three-fields at actual snapshot/log/getter/label ports");
    for(unsigned n=0;n<5;++n)check(bits(a.s.item(2).buff_label_timestamps[n],b.s.item(2).buff_label_timestamps[n]),"all actual label slots");
    check(rng_same(a.s.rng.core,b.s.rng.core)&&rng_same(a.s.rng.math,b.s.rng.math),"full Core/Math RNG state");
    check(a.visuals.status()==b.visuals.status(),"visual status");
    check(a.event.events.count==b.event.events.count&&a.event.events.logged==b.event.events.logged,"event creation and actual log order");
    for(unsigned n=0;n<a.event.events.count;++n)check(same_event(a.event.events.values[n],b.event.events.values[n]),"all Event fields/tag including unused payload");
    check(a.event.mode==b.event.mode&&a.event.pending.size()==b.event.pending.size(),"caller logging mode and pending batch retained");
    for(unsigned n=0;n<a.event.pending.size();++n){const auto& x=a.event.pending[n];const auto& y=b.event.pending[n];check(x.emitter==y.emitter&&x.signal==y.signal&&x.event==y.event&&x.arguments.event==y.arguments.event&&x.arguments.origin==y.arguments.origin,"pending event identities unchanged");}
}
unsigned csr_mode(unsigned original,unsigned mode,unsigned sticky){return(original&~0xe07fu)|0x1f80u|((mode&3u)<<13)|((mode&4u)?0x8000u:0u)|((mode&8u)?0x40u:0u)|sticky;}
template<class Amount>
void matrix(const char* tag,const std::array<Amount,9>& amounts){
    Restore restore;
    for(unsigned mode=0;mode<16;++mode)for(unsigned sticky:{0u,0x20u})for(Amount raw:amounts)for(unsigned scenario=0;scenario<8;++scenario){
        Host a,b;b.reference=true;
        const bool filled=scenario!=2;
        for(Host* h:{&a,&b}){
            if(scenario==1)for(auto& slot:h->s.item(2).buff_label_timestamps)slot=10.0;
            if(scenario==3)h->target=no_entity;
            if(scenario==4){h->s.characters[0].temp_max_stamina=0x1p54;h->s.characters[0].cur_stamina=-0.25;h->s.item(2).item_metrics[8]=0x1p54;}
            if(scenario==5)h->event.mode=events::Logging::delayed;
            if(scenario==6)h->event.mode=events::Logging::none;
            if(scenario==7)h->ended=true;
        }
        volatile Amount runtime_amount=raw;const Amount amount=runtime_amount;
        const unsigned initial=csr_mode(restore.saved,mode,sticky);
        _mm_setcsr(initial);actual_entry(a,amount,no_event,filled);const unsigned acsr=_mm_getcsr();
        _mm_setcsr(initial);source_entry(b,amount,no_event,filled);const unsigned bcsr=_mm_getcsr();
        _mm_setcsr(restore.saved);
        if(acsr!=bcsr)std::fprintf(stderr,"temporary_stamina tag=%s mode=%u sticky=%02x scenario=%u amount=%016llx initial=%08x actual=%08x reference=%08x xor=%08x\n",tag,mode,sticky,scenario,(unsigned long long)std::bit_cast<std::uint64_t>(amount),initial,acsr,bcsr,acsr^bcsr);
        // Check final fullCSR first so the first Point-DCE counterexample has
        // a direct diagnostic,not merely a later unequal port-vector error.
        check(acsr==bcsr,"strict full MXCSR matches ordinary Source-return label and scalar sequence");
        check((acsr&sticky)==sticky,"incoming precision sticky retained");equal(a,b);
        if(a.target==no_entity||amount==Amount{0})check(a.characters==1&&a.event.events.count==0&&a.labels==0,"Null/zero after first virtual getter,no payload cast/label/event");
        else{check(a.characters==(filled?4u:3u),"outer+2snapshot+late metric getter count");check(a.dispatches==0,"TemporaryMaxStamina logs only,never emits signal");check(a.event.events.values[0].target==-999,"source defaultNull target retained");}
    }
}
void old_queue_and_repeat(){
    Restore restore;Host a,b;b.reference=true;
    const unsigned initial=csr_mode(restore.saved,0,0x20u);
    // Both paths get the same incoming CSR for each operation. Comparisons
    // and the preceding actual call may not seed the reference path's flags.
    auto pair=[&](auto actual,auto reference){
        _mm_setcsr(initial);actual();const auto acsr=_mm_getcsr();
        _mm_setcsr(initial);reference();const auto bcsr=_mm_getcsr();
        _mm_setcsr(restore.saved);check(acsr==bcsr,"queue/repeat strictCSR independent entry");equal(a,b);
    };
    const auto key=std::uint16_t(catalog::signals::Key::character_lucky_changed);
    for(Host* h:{&a,&b}){
        check(h->event.bus.connect(0,key,2,1),"real old listener");
        const auto old=h->event.events.create(h->s.combat_time,105,events::Origin::item(2));
        EventArgs args;args.event=old;h->event.mode=events::Logging::delayed;h->event.emit(*h,0,key,old,args);h->nest=true;
    }
    pair([&]{actual_entry(a,F64{1.0},no_event,true);},[&]{source_entry(b,F64{1.0},no_event,true);});
    check(a.dispatches==0&&a.event.pending.size()==2,"no helper flush of oldqueue");
    const auto* stable=&a.event.events.values[1];const auto original=*stable;
    pair([&]{a.event.flush(a);},[&]{b.event.flush(b);});
    check(stable==&a.event.events.values[1]&&same_event(*stable,original),"outer event stable across old callback nested creation");
    check(a.event.events.logged==std::vector<EventId>{1,3,2},"old event then nested event then captured outer log");
    for(unsigned n=0;n<7;++n)pair([&]{actual_entry(a,F64{1.0},no_event,true);},[&]{source_entry(b,F64{1.0},no_event,true);});
    check(a.labels==9,"repeated labels exhaust5slots then busy range");
}
void codec_and_layout(){
    static_assert(sizeof(events::Event)==64&&offsetof(events::Event,params)==32&&offsetof(events::Event,integer)==40&&offsetof(events::Event,real)==48);
    static_assert((proposed_stamina_int&(events::amount_int|events::amount_float|events::damage_int|events::duration_float|events::reflected|events::used|events::protected_stack|events::resisted|events::damage_float|events::item_name|events::timeout|events::stamina_float|events::duration_int|events::health_int))==0);
    Restore restore;
    for(unsigned mode=0;mode<16;++mode)for(unsigned sticky:{0u,0x20u})for(I64 amount:{I64{0},I64{1},I64{-1},std::numeric_limits<I64>::min(),std::numeric_limits<I64>::max()}){
        events::Event row{};row.id=1;row.parent=no_event;row.type=20;row.target=-999;row.origin=events::Origin::item(2);row.parameter_item=no_entity;row.params=proposed_stamina_int;row.integer=amount;
        compact_events::Writer<256> writer(true);events::Event decoded{};
        const unsigned initial=csr_mode(restore.saved,mode,sticky);_mm_setcsr(initial);
        const auto w=writer.write(row);compact_events::Reader reader(writer.data(),writer.size());const auto rd=reader.read(decoded);const unsigned after=_mm_getcsr();_mm_setcsr(restore.saved);
        check(w==compact_events::Status::ok&&rd==compact_events::Status::ok&&reader.at_end(),"real compact v1 accepts newmask and exact Int64 slot");check(same_event(row,decoded),"all semantic fields codec roundtrip");check(after==initial,"integer storage/codec adds zero FP or clears sticky");
    }
}
}
int main(){
    try{
        const std::array<F64,9> legacy{{0.0,-0.0,1.0,-1.0,3.0,0x1.0000000000001p53,-0x1.0000000000001p53,0x1p63,-0x1p63}};
        matrix("actual_legacy_F64",legacy); // priority: genuine old-helper probe
        const std::array<I64,9> proposed{{0,1,-1,3,9007199254740993LL,-9007199254740993LL,18014398509481985LL,std::numeric_limits<I64>::max(),std::numeric_limits<I64>::min()}};
        matrix("proposed_I64_NOT_INSTALLED",proposed);old_queue_and_repeat();codec_and_layout();
        std::printf("{\"passed\":true,\"checks\":%u,\"mxcsr_modes\":16,\"precision_sticky\":true,\"scope\":\"actual extracted F64 helper;proposed I64 only;real stores/RNG/visual/codec;not installed I64 or whole360\"}\n",checks);return 0;
    }catch(const std::exception& e){std::fprintf(stderr,"%s\n",e.what());std::printf("{\"passed\":false,\"checks\":%u}\n",checks);return 1;}
}
