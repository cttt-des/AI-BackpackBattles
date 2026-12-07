// Reuse the real Buff/EventStore/Bus/visual/Core+Math RNG fixture, not a second
// mock stack engine. Its old test functions are compiled but never invoked.
// This component checks new transport/glue, not either complete Source leaf.
#define main random_stacks_unused_priority_component_main
#include "priority_steal_tests.cpp"
#undef main
#include "../generator/random_stacks_ref.hpp"

namespace {
struct RandomHost : Host {
    enum class Domain { buff,unsupported };
    std::function<void(unsigned)> character_hook;
    struct LabelObservation { buffs::Label value;std::size_t trace_index; };
    std::vector<LabelObservation> label_observations;
    RandomHost(unsigned kind=103) : Host() {
        s.item(2).item_id=static_cast<std::uint16_t>(kind);
        for(EntityId side=0;side<2;++side)for(int type=108;type<=110;++type)
            check(event.bus.connect(side,signal(type),2,1),"real debuff registrations");
    }
    static SignalKey signal(int type) {
        if(type<=107)return Host::signal(type);
        constexpr SignalKey keys[]={static_cast<SignalKey>(catalog::signals::Key::character_poison_changed),
            static_cast<SignalKey>(catalog::signals::Key::character_blind_changed),
            static_cast<SignalKey>(catalog::signals::Key::character_cold_changed)};
        return keys[type-108];
    }
    I64 integer(I64 first,I64 last) {
        trace+='R';bounds.push_back({first,last});I64 value=0;
        check(s.rng.core.randi_range(first,last,value),"real Core selector range");return value;
    }
    EntityId rule_character(EntityId self) {
        check(self==2,"actual self in live Character dispatch");trace+='C';++characters;
        if(character_hook)character_hook(characters);return receiver;
    }
    I64EnumView rule_core_const_buffs(){return scalar_views::buffs();}
    void stack_metric(EntityId item,int type,I64,bool,buffs::Change) {
        check(item==2&&type>=101&&type<=110,"real finite stack metric exterior");trace+='m';
    }
    void emit_stack_changed(std::uint8_t side,int type,I64 amount,EventId id) {
        trace+='s';EventArgs args;args.event=id;args.integer=amount;args.origin=side;
        event.emit(*this,side,signal(type),id,args);
    }
    void dispatch(EntityId,MethodId,const EventArgs& args) {
        ++callbacks;trace+='x';dispatched.push_back(args.event);if(listener)listener(args);
    }
    void buff_label(const buffs::Label& value) {
        // Preserve the real visual allocator and RNG exactly once. The old
        // one-character trace did not distinguish pre-loss Protected labels
        // from the later Item label belonging to the actual loss event.
        label_observations.push_back({value,trace.size()});
        Host::buff_label(value);
    }
    void flush_logging(){++flushes;trace+='F';event.flush(*this);}
    void stop(Domain,unsigned,EntityId=no_entity){throw std::runtime_error("random-stack component failure");}
    // Reinstantiate actual templates with this real fixture's ten-signal
    // exterior. Do not inherit Host-specialized Buff callbacks for debuffs.
#include "../generator/random_stack_atoms.inc"
#include "../generator/character_tail_atoms.inc"
#include "../generator/random_stacks_atoms.inc"
};

void snapshot_null_zero_negative_and_value_lifetime() {
    RandomHost h;h.labels=false;h.seed(0,108,3);h.seed(0,110,1);
    const auto initial=h.s.rng.core.get_state();
    for(I64 number:{I64{0},I64{-3}}) {
        const auto result=h.rule_pick_positive_stacks_enum(scalar_views::debuffs(),number,0);
        check(result.count==0,"nonpositive Int request returns fresh empty picks");
    }
    check(h.reads==std::vector<I64>{108,109,110,108,109,110},"snapshot occurs even for nonpositive request");
    check(h.bounds.empty()&&h.s.rng.core.get_state()==initial,"nonpositive draws none");
    const auto empty=h.rule_pick_positive_stacks_enum(scalar_views::debuffs(),5,no_entity);
    check(empty.count==0&&h.reads.size()==6,"Null positive-filter skips strict Int getter");
    const auto first=h.rule_pick_positive_stacks_enum(scalar_views::debuffs(),2,0);
    const auto saved=first;h.seed(0,108,0);h.seed(0,110,0);
    const auto second=h.rule_pick_positive_stacks_enum(scalar_views::debuffs(),2,0);
    check(second.count==0&&first.count==saved.count,"nested/second selection cannot overwrite local result");
    for(unsigned n=0;n<first.count;++n)
        check(h.rule_stack_picks_amount(first,first.entries[n].type)==saved.entries[n].amount,"private readonly count lookup");
}

void existing_selector_glue_singleton_exhaustion() {
    RandomHost h;h.labels=false;h.seed(0,109,2);auto core=h.s.rng.core;
    const auto picked=h.rule_pick_positive_stacks_enum(scalar_views::debuffs(),7,0);
    check(picked.count==1&&picked.entries[0].type==109&&picked.entries[0].amount==2,"existing selector aggregates two singleton choices");
    check(h.bounds==std::vector<std::array<I64,2>>{{0,0},{0,0}},"singleton draws then exhaustion suppresses remaining draws");
    I64 unused=0;check(core.randi_range(0,0,unused)&&core.randi_range(0,0,unused),"reference real singleton draws");
    check(core.get_state()==h.s.rng.core.get_state(),"snapshot wrapper adds no RNG draw");
}

void actual_loss_amount_parent_and_synchronous_gain_state() {
    RandomHost h;h.seed(0,108,4);h.buff(0,108).resist_stacks=1;
    const auto picked=h.rule_pick_positive_stacks_enum(scalar_views::debuffs(),4,0);
    EventId observed_loss=no_event;
    std::size_t loss_listener_at=std::string::npos;
    h.listener=[&](const EventArgs& args) {
        if(args.integer<0) {
            observed_loss=args.event;loss_listener_at=h.trace.size()-1;
            h.s.item(2).buff_power[8]=2.0;
        }
    };
    const auto loss=h.rule_character_lose_buff_tail(0,108,h.rule_stack_picks_amount(picked,108),2);
    check(loss!=no_event,"partial protection still yields actual loss event");
    const I64 removed=numeric::neg(h.rule_stack_loss_event_amount(loss));
    check(removed==3&&h.buff(0,108).amount==1,"raw Int event reports actual3,not snapshot4");
    const auto gain=h.rule_random_stack_give(2,h.rule_opponent(2),108,removed,loss);
    check(gain!=no_event&&h.buff(1,108).amount==6,"listener-updated live buffPower applies to actual amount");
    check(h.event.events.get(gain)->parent==loss,"gain parent is actual loss event");
    check(!h.event.events.get(loss)->was_used&&h.event.events.get(loss)->integer==-3,"ordinary loss uses Int amount and used=false");
    std::size_t loss_label_at=std::string::npos,protected_label_at=std::string::npos;
    unsigned loss_labels=0;
    for(const auto& observation:h.label_observations) {
        const auto& value=observation.value;
        if(value.side!=0||value.type!=108||value.item!=2)continue;
        if(value.kind==buffs::LabelKind::Item&&value.amount==-3) {
            ++loss_labels;loss_label_at=observation.trace_index;
        }
        if(value.kind==buffs::LabelKind::Protected&&value.amount==1)
            protected_label_at=observation.trace_index;
    }
    const bool ordered=observed_loss==loss&&loss_labels==1&&
        loss_listener_at!=std::string::npos&&loss_listener_at<loss_label_at;
    if(!ordered) {
        std::fprintf(stderr,"loss-label trace=%s loss=%u observed=%u listener=%zu loss_label=%zu protected_label=%zu loss_labels=%u\n",
            h.trace.c_str(),unsigned(loss),unsigned(observed_loss),loss_listener_at,loss_label_at,protected_label_at,loss_labels);
        for(const auto& observation:h.label_observations)
            std::fprintf(stderr,"label kind=%u side=%u type=%d item=%u amount=%lld at=%zu\n",
                unsigned(observation.value.kind),unsigned(observation.value.side),observation.value.type,
                unsigned(observation.value.item),static_cast<long long>(observation.value.amount),observation.trace_index);
    }
    check(ordered,"synchronous listener precedes its exact Item loss label");
    check(protected_label_at!=std::string::npos&&protected_label_at<loss_listener_at,
        "pre-loss Protected label is separately identified,not mistaken for the loss label");
    check(h.batches==0&&h.flushes==0,"103 glue never starts/flushed a logging batch");
}

void zero_protected_loss_and_future_bucket_mutation() {
    RandomHost protected_host;protected_host.seed(0,110,1);
    protected_host.buff(0,110).cleanse_protection_chance_percent=100.0;
    const auto missing=protected_host.rule_character_lose_buff_tail(0,110,1,2);
    check(missing==no_event&&protected_host.buff(0,110).amount==1,"fully protected loss has no transferable event");
    RandomHost h;h.labels=false;h.seed(0,108,1);h.seed(0,110,1);
    const auto picked=h.rule_pick_positive_stacks_enum(scalar_views::debuffs(),2,0);
    check(picked.count==2,"two-key local plan");
    const auto first=picked.entries[0].type,second=picked.entries[1].type;
    h.listener=[&](const EventArgs& args){if(args.integer<0)h.seed(0,second,0);};
    check(h.rule_character_lose_buff_tail(0,first,1,2)!=no_event,"first real loss invokes listener");
    check(h.rule_stack_picks_amount(picked,second)==1,"listener does not mutate private picked snapshot");
    check(h.rule_character_lose_buff_tail(0,second,h.rule_stack_picks_amount(picked,second),2)==no_event,"future live bucket loss observes callback change");
}

void ghost_empty_preserves_old_queue_and_outer_null() {
    RandomHost h(199);h.event.mode=events::Logging::delayed;
    const auto old=h.event.events.create(0,101,events::Origin::item(2));
    EventArgs args;args.event=old;args.integer=1;
    h.event.emit(h,0,RandomHost::signal(101),old,args);
    const auto rng=h.s.rng.core.get_state();const auto result=h.rule_use_one_random_buff(2,1);
    check(!result.present&&result.first==no_event,"no picked buff returns outer Null");
    check(h.event.pending.size()==1&&h.event.mode==events::Logging::delayed&&h.flushes==0,"empty early return neither flushes old queue nor changes mode");
    check(h.s.rng.core.get_state()==rng&&h.characters==1,"empty still snapshots live actor,without draws");
    RandomHost null_target(199);null_target.receiver=no_entity;
    check(!null_target.rule_use_one_random_buff(2,1).present,"Null target has no positive candidates");
}

void ghost_present_null_element_and_nested_open_flush() {
    RandomHost null_element(199);null_element.labels=false;null_element.seed(0,105,1);
    null_element.character_hook=[&](unsigned n){if(n==2)null_element.receiver=no_entity;};
    const auto null_result=null_element.rule_use_one_random_buff(2,1);
    check(null_result.present&&null_result.first==no_event&&null_element.flushes==1,"present Array with Null element is distinct from outer Null");
    // Mutable actor exterior above tests representation,not a claim that this
    // transition occurs in Ghost's sealed readonly Core.character producer.
    RandomHost h(199);h.seed(0,105,2);h.buff(0,105).resist_stacks=10;
    h.s.characters[0].buff_protect_stacks=10;
    const auto old=h.event.events.create(0,101,events::Origin::item(2));
    EventArgs args;args.event=old;args.integer=1;h.event.mode=events::Logging::delayed;
    h.event.emit(h,0,RandomHost::signal(101),old,args);
    EventId nested=no_event;
    h.listener=[&](const EventArgs& current) {
        if(current.event==old) {
            h.receiver=1;h.seed(1,107,1);
            const auto result=h.rule_use_one_random_buff(2,1);nested=result.first;
            check(result.present,"old-queue callback can reenter a new independent use");
        }
    };
    const auto result=h.rule_use_one_random_buff(2,1);
    check(result.present&&result.first!=no_event&&nested!=no_event,"outer and nested event ids survive real deque growth");
    const auto* outer=h.event.events.get(result.first);
    check(outer->type==105&&outer->integer==-1&&outer->was_used&&outer->parent==no_event,"use skips removal protection and preserves default Null parent");
    check(h.buff(0,105).amount==1&&h.buff(0,105).resist_stacks==10&&h.s.characters[0].buff_protect_stacks==10,"used=true leaves resistance/protection intact");
    check(h.event.events.logged==std::vector<EventId>{old,nested,result.first},"old queue and nested flush remain live/open in Source order");
    check(h.rule_character(2)==1&&h.event.mode==events::Logging::instant,"callbacks finish before caller's later live heal actor lookup");
}

void new_snapshot_transport_is_integer_only() {
    const auto saved=_mm_getcsr();
    for(unsigned mode=0;mode<16;++mode) {
        RandomHost h;h.labels=false;h.seed(0,108,2);
        const unsigned initial=0x1f80u|((mode&3u)<<13)|((mode&4u)?0x8000u:0u)|((mode&8u)?0x40u:0u);
        _mm_setcsr(initial);
        const auto picked=h.rule_pick_positive_stacks_enum(scalar_views::debuffs(),1,0);
        const auto amount=h.rule_stack_picks_amount(picked,108);const auto actual=_mm_getcsr();
        _mm_setcsr(saved);
        check(amount==1&&actual==initial,"new snapshot/count glue preserves complete MXCSR in16 modes");
    }
    RandomHost sticky;sticky.labels=false;sticky.seed(0,108,2);
    const unsigned initial_sticky=0x1f80u|0x20u;
    _mm_setcsr(initial_sticky);
    const auto picked=sticky.rule_pick_positive_stacks_enum(scalar_views::debuffs(),1,0);
    const auto amount=sticky.rule_stack_picks_amount(picked,108);const auto actual=_mm_getcsr();
    _mm_setcsr(saved);
    check(amount==1&&actual==initial_sticky,"new integer glue separately preserves preexisting precision sticky flag");
}
} // namespace

int main() {
    try {
        snapshot_null_zero_negative_and_value_lifetime();existing_selector_glue_singleton_exhaustion();
        actual_loss_amount_parent_and_synchronous_gain_state();zero_protected_loss_and_future_bucket_mutation();
        ghost_empty_preserves_old_queue_and_outer_null();ghost_present_null_element_and_nested_open_flush();
        new_snapshot_transport_is_integer_only();
        std::printf("{\"passed\":true,\"checks\":%u,\"mxcsr_modes\":16,\"scope\":\"new glue only;real shared engines;not whole leaves\"}\n",checks);return 0;
    } catch(const std::exception& error) {std::fprintf(stderr,"%s\n",error.what());return 1;}
}
