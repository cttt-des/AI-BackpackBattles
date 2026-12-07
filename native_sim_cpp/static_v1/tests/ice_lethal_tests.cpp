// Real production numeric/Result pool/getters and Buff/Event/visual/RNG.
// Hand-driven expression stimuli,not generated whole419 or a Session test.
#define main ice_unused_priority_component_main
#include "priority_steal_tests.cpp"
#undef main
#include "../runtime/damage_runtime.hpp"
#include <bit>
#include <limits>

#if defined(_MSC_VER)
#define ICE_NOINLINE __declspec(noinline)
#else
#define ICE_NOINLINE __attribute__((noinline))
#endif

namespace {
struct IceHost : Host {
    enum class Domain { buff,damage,unsupported };
    damage::RuntimeState<64> damage_storage;
    bool failed=false;
    struct LabelAt {buffs::Label value;std::size_t position;};
    std::vector<LabelAt> labels_seen;
    IceHost() {
        s.item(2).item_id=419;
        for(EntityId side=0;side<2;++side)
            check(event.bus.connect(side,cold_signal(),2,1),"actual symbolic Cold changed registration");
    }
    static SignalKey cold_signal(){return static_cast<SignalKey>(catalog::signals::Key::character_cold_changed);}
    void stop(Domain,unsigned,EntityId=no_entity){failed=true;}
    void stack_metric(EntityId item,int type,I64,bool,buffs::Change){check(item==2&&type==110,"actual Cold metric exterior");trace+='m';}
    void emit_stack_changed(std::uint8_t side,int type,I64 amount,EventId id) {
        check(type==110,"actual Cold emit type");trace+='s';EventArgs args;args.event=id;args.integer=amount;args.origin=side;
        event.emit(*this,side,cold_signal(),id,args);
    }
    void dispatch(EntityId,MethodId,const EventArgs& args){++callbacks;trace+='x';dispatched.push_back(args.event);if(listener)listener(args);}
    void buff_label(const buffs::Label& value){labels_seen.push_back({value,trace.size()});Host::buff_label(value);}
    void flush_logging(){++flushes;trace+='F';event.flush(*this);}

// BEGIN FROZEN_GETTER 0
const damage::Result* rule_damage_result_state(DamageId result) {
    if(!damage_storage.results.valid(result)) {
        stop(Domain::damage,unsigned(damage::Error::InvalidHandle));return nullptr;
    }
    return &damage_storage.results.get(result);
}
// END FROZEN_GETTER 0

// BEGIN FROZEN_GETTER 1
I64 rule_damage_result_damage(DamageId result) {
    const auto* row=rule_damage_result_state(result);return row?row->damage:I64{0};
}
// END FROZEN_GETTER 1

// BEGIN FROZEN_GETTER 2
EventId rule_damage_result_event(DamageId result) {
    // get_prop(Null,"event") is Null,which has the exact EventId sentinel.
    if(result==no_damage)return no_event;
    const auto* row=rule_damage_result_state(result);return row?row->event:no_event;
}
// END FROZEN_GETTER 2

// BEGIN FROZEN_GETTER 3
I64 rule_character_stack(EntityId target,unsigned type) {
    if(target>1||type<100||type>110) {stop(Domain::unsupported,221,target);return I64{0};}
    return s.characters[target].buff[type-100].amount;
}
// END FROZEN_GETTER 3

// BEGIN FROZEN_GETTER 6
bool rule_character_require_scalar_result(EntityId character) {
    if(character!=no_entity)return true;
    // A method on source Null returns Null. Fixed F64/I64/Bool getters cannot
    // silently accept it as zero/false;these payloads belong to a rejected run.
    stop(Domain::unsupported,968);
    return false;
}
// END FROZEN_GETTER 6

// BEGIN FROZEN_GETTER 7
F64 rule_character_current_health(EntityId character) {
    if(!rule_character_require_scalar_result(character))return 0.0;
    return s.characters[character].cur_health;
}
// END FROZEN_GETTER 7

#include "../generator/ice_lethal_atoms.inc"
};

// Frozen gd_add(Float health,Int block),then gd_ge(Int damage,Float sum)
// =gd_le(sum,damage). Volatile values force exactly these existing conversions
// and operations. There is no reference arithmetic on either Null path.
ICE_NOINLINE bool frozen_scalar_reference(bool null_result,bool null_character,I64 damage,F64 health,I64 block) {
    if(null_result)return false; // original AttrCall Null result ->if truth false
    if(null_character)return false; // original Null+Null and gd_le_slow ->false
    volatile F64 converted_block=static_cast<F64>(block);
    volatile F64 total=health+converted_block;
    volatile F64 converted_damage=static_cast<F64>(damage);
    return total<=converted_damage;
}
ICE_NOINLINE bool actual_predicate(IceHost& h,DamageId result,EntityId character) {
    return h.rule_ice_will_be_lethal(result,character);
}

void numeric_and_null_flags_16csr() {
    IceHost h;
    const auto id=h.damage_storage.results.allocate(damage::Source{},0);
    check(id!=no_damage,"real stable Result allocation");
    const auto saved=_mm_getcsr();
    const auto core=h.s.rng.core.get_state(),math=h.s.rng.math.get_state();
    constexpr std::uint64_t health_bits[]={0,0x8000000000000000ULL,1,0x8000000000000001ULL,
        0x3fe0000000000000ULL,0x3ff8000000000000ULL,0x4340000000000000ULL,
        0x7ff0000000000000ULL,0xfff0000000000000ULL,0x7ff8000000000011ULL,0x7ff0000000000011ULL};
    constexpr I64 amounts[]={std::numeric_limits<I64>::min(),-1,0,1,9007199254740993LL,std::numeric_limits<I64>::max()};
    constexpr I64 blocks[]={-1,0,1,9007199254740993LL,std::numeric_limits<I64>::max()};
    for(unsigned mode=0;mode<16;++mode)for(const auto bits:health_bits)for(const auto damage:amounts)for(const auto block:blocks) {
        volatile I64 runtime_damage=damage,runtime_block=block;
        volatile F64 runtime_health=std::bit_cast<F64>(bits);
        h.damage_storage.results.get(id).damage=runtime_damage;
        h.s.characters[0].cur_health=runtime_health;h.buff(0,100).amount=runtime_block;
        const unsigned initial=0x1f80u|((mode&3u)<<13)|((mode&4u)?0x8000u:0u)|((mode&8u)?0x40u:0u);
        _mm_setcsr(initial);const bool actual=actual_predicate(h,id,0);const auto actual_csr=_mm_getcsr();
        _mm_setcsr(initial);const bool expected=frozen_scalar_reference(false,false,runtime_damage,runtime_health,runtime_block);const auto expected_csr=_mm_getcsr();
        _mm_setcsr(saved);
        check(actual==expected&&!h.failed,"real numeric predicate result including ordered NaN behavior");
        check(actual_csr==expected_csr,"strict full MXCSR equality for original add/conversions/comparison");
    }
    for(unsigned mode=0;mode<16;++mode)for(unsigned nulls=1;nulls<4;++nulls) {
        h.damage_storage.results.get(id).damage=std::numeric_limits<I64>::max();
        h.s.characters[0].cur_health=std::bit_cast<F64>(std::uint64_t{0x7ff0000000000011ULL});
        h.buff(0,100).amount=std::numeric_limits<I64>::max();
        const unsigned initial=0x1f80u|((mode&3u)<<13)|((mode&4u)?0x8000u:0u)|((mode&8u)?0x40u:0u)|0x20u;
        _mm_setcsr(initial);
        const bool actual=actual_predicate(h,(nulls&1)?no_damage:id,(nulls&2)?no_entity:EntityId{0});
        const auto flags=_mm_getcsr();_mm_setcsr(saved);
        check(!actual&&!h.failed&&flags==initial,"Null is false without getter0 substitution,casts,NaN add or compare");
    }
    check(h.s.rng.core.get_state()==core&&h.s.rng.math.get_state()==math,"lethal predicate has zero Core/Math RNG");
    check(h.trace.empty()&&h.event.events.count==0&&h.labels_seen.empty(),"no predicate event/label/callback");
    _mm_setcsr(saved);
}

void live_values_and_result_lifetime() {
    IceHost h;const auto outer=h.damage_storage.results.allocate(damage::Source{},0);
    h.damage_storage.results.get(outer).damage=10;h.s.characters[0].cur_health=7.5;h.buff(0,100).amount=2;
    check(actual_predicate(h,outer,0),"fractional health plus current block used");
    h.buff(0,100).amount=3;check(!actual_predicate(h,outer,0),"next call reads live block");
    h.s.characters[0].cur_health=6.5;check(actual_predicate(h,outer,0),"next call reads live health");
    const auto inner=h.damage_storage.results.allocate(damage::Source{},1);
    h.damage_storage.results.get(inner).damage=1;
    h.damage_storage.results.get(outer).damage=9;
    check(!actual_predicate(h,outer,0),"next call reads actual mutated outer Int damage");
    check(h.damage_storage.results.get(inner).damage==1&&h.damage_storage.results.get(outer).damage==9,
        "nested allocation leaves stable independent Result rows");
    check(!actual_predicate(h,no_damage,0),"Null Result does not pass zero-health comparison");
}

EventId direct_original_cold_loss(IceHost& h,EntityId target,I64 amount,EntityId self,EventId parent) {
    if(target==no_entity)return no_event;
    const auto result=h.stacks.lose(h,static_cast<std::uint8_t>(target),110,amount,self,parent,false);
    check(bool(result),"real reference CoreBuff loss");return result.event;
}

void ordinary_loss_real_engine_16csr() {
    const auto saved=_mm_getcsr();
    for(unsigned mode=0;mode<16;++mode)for(F64 protection:{F64{0},F64{50},F64{100}}) {
        IceHost candidate,reference;
        for(auto* h:{&candidate,&reference}){h->seed(1,110,4);h->buff(1,110).cleanse_protection_chance_percent=protection;h->buff(1,110).resist_stacks=1;}
        const auto parent=candidate.event.events.create(0,99,events::Origin::none());
        const auto reference_parent=reference.event.events.create(0,99,events::Origin::none());
        check(parent==reference_parent,"same real parent event");
        const unsigned initial=0x1f80u|((mode&3u)<<13)|((mode&4u)?0x8000u:0u)|((mode&8u)?0x40u:0u);
        _mm_setcsr(initial);const auto actual=candidate.rule_ice_lose_cold(1,4,2,parent);const auto actual_csr=_mm_getcsr();
        _mm_setcsr(initial);const auto expected=direct_original_cold_loss(reference,1,4,2,reference_parent);const auto expected_csr=_mm_getcsr();
        _mm_setcsr(saved);
        check(actual==expected&&candidate.buff(1,110).amount==reference.buff(1,110).amount&&
            candidate.buff(1,110).resist_stacks==reference.buff(1,110).resist_stacks,"ordinary actual protection/count/result parity");
        check(actual_csr==expected_csr&&candidate.trace==reference.trace,"real protection/labels/callback and full CSR parity");
        check(candidate.s.rng.core.get_state()==reference.s.rng.core.get_state()&&candidate.s.rng.math.get_state()==reference.s.rng.math.get_state(),"full actual Core/Math RNG state");
        for(EventId id=parent+1;id<=candidate.event.events.count;++id) {
            const auto* e=candidate.event.events.get(id);
            check(e&&e->parent==parent&&!e->was_used,"every protection/loss event retains original parent and used=false");
        }
        check(!candidate.failed&&!reference.failed,"no hidden engine error");
    }
    _mm_setcsr(saved);
}

void parent_capture_null_and_synchronous_label_order() {
    IceHost h;h.seed(1,110,4);h.buff(1,110).resist_stacks=1;
    const auto damage=h.damage_storage.results.allocate(damage::Source{},0);
    const auto old=h.event.events.create(0,99,events::Origin::none());
    const auto next=h.event.events.create(0,99,events::Origin::none());
    h.damage_storage.results.get(damage).event=old;
    // NonNull parent is a transport stress fixture. Actual fresh pre-take-late
    // currently precedes the Result.event assignment. No new CABI claim.
    const auto captured=h.rule_damage_result_event(damage);
    h.opponent_hook=[&](unsigned){h.damage_storage.results.get(damage).event=next;};
    const auto target=h.rule_opponent(2);std::size_t listener_at=0;
    h.listener=[&](const EventArgs& args){check(args.integer==-3,"actual post-protection changed count");listener_at=h.trace.size()-1;};
    const auto lost=h.rule_ice_lose_cold(target,4,2,captured);
    check(lost!=no_event&&h.event.events.get(lost)->parent==old&&h.damage_storage.results.get(damage).event==next,"captured argument parent survives later live receiver resolution");
    bool protected_before=false,loss_after=false;
    for(const auto& row:h.labels_seen) {
        if(row.value.kind==buffs::LabelKind::Protected&&row.value.amount==1)protected_before=row.position<listener_at;
        if(row.value.kind==buffs::LabelKind::Item&&row.value.amount==-3)loss_after=row.position>listener_at;
    }
    check(protected_before&&loss_after,"exact Protected before listener,exact negative Item label after listener");
    const auto core=h.s.rng.core.get_state(),math=h.s.rng.math.get_state();const auto trace=h.trace;
    check(h.rule_ice_lose_cold(no_entity,1,2,old)==no_event&&h.trace==trace,"Null receiver skips ordinary loss without parent0 substitution");
    check(h.s.rng.core.get_state()==core&&h.s.rng.math.get_state()==math,"Null loss adds no RNG");
}

void old_delayed_queue_and_nested_loss_remain_open() {
    IceHost h;h.labels=false;h.seed(1,110,2);h.seed(0,110,1);
    h.begin_delayed_logging();
    const auto first=h.rule_ice_lose_cold(1,1,2,no_event);
    const auto second=h.rule_ice_lose_cold(1,1,2,no_event);
    check(first!=no_event&&second!=no_event&&h.callbacks==0&&h.event.pending.size()==2,"bridge appends to existing delayed queue without flushing");
    bool nested=false;EventId nested_id=no_event;
    h.listener=[&](const EventArgs& args){if(args.event==first&&!nested){nested=true;nested_id=h.rule_ice_lose_cold(0,1,2,args.event);}};
    h.flush_logging();
    check(nested&&h.dispatched==std::vector<EventId>{first,nested_id,second},"old captured queue permits synchronous nested loss before future outer record");
    check(h.event.events.get(nested_id)->parent==first&&h.event.mode==events::Logging::instant&&h.event.pending.empty(),"nested original parent and real open flush mode/lifetime");
}
} // namespace

int main() {
    try {
        numeric_and_null_flags_16csr();live_values_and_result_lifetime();ordinary_loss_real_engine_16csr();
        parent_capture_null_and_synchronous_label_order();old_delayed_queue_and_nested_loss_remain_open();
        std::printf("{\"passed\":true,\"checks\":%u,\"mxcsr_modes\":16,\"scope\":\"exact private expression primitives and production getter slices;not wholeleaf or Session\"}\n",checks);
        return 0;
    } catch(const std::exception& e){std::fprintf(stderr,"Ice primitive: %s\n",e.what());return 1;}
}
