// Protocol/FIFO test only. Source method entries and canonical field getter
// entries below are typed exterior spies,NOT handwritten Card business bodies.
// Root's normal Compiler/ScalarStorage accessor comparison+finite is separate.
#include "../generator/card_chain_types.hpp"
#include "../generator/typed_arrays.hpp"
#include "../generator/context_ref.hpp"
#include "../generator/origin_ref.hpp"
#include "../runtime/rng.hpp"
#include <array>
#include <cstdio>
#include <functional>
#include <stdexcept>
#include <vector>
#include <limits>
#include <xmmintrin.h>
using namespace static_v1;
namespace generated {
template<class H> inline const auto dispatch_cardFieldDeck=[] {std::array<EntityId(*)(H&,EntityId),519>a{};for(auto& f:a)f=[](H& h,EntityId id){return h.canonical[id].deck;};return a;}();
template<class H> inline const auto dispatch_cardFieldPosition=[] {std::array<I64(*)(H&,EntityId),519>a{};for(auto& f:a)f=[](H& h,EntityId id){return h.canonical[id].position;};return a;}();
template<class H> inline const auto dispatch_deckFieldCards=[] {std::array<arrays::ItemArray(*)(H&,EntityId),519>a{};for(auto& f:a)f=[](H& h,EntityId id){return h.canonical[id].cards;};return a;}();
template<class H> inline const auto dispatch_cardNotifyChainPosition=[] {std::array<void(*)(H&,EntityId,EntityId,I64,I64),519>a{};for(auto& f:a)f=[](H& h,EntityId id,EntityId deck,I64 pos,I64 len){h.notify_spy(id,deck,pos,len);};return a;}();
template<class H> inline const auto dispatch_cardGetNext=[] {std::array<EntityId(*)(H&,EntityId),519>a{};for(auto& f:a)f=[](H& h,EntityId id){return h.next[id];};return a;}();
template<class H> inline const auto dispatch_cardStartActivation=[] {std::array<void(*)(H&,EntityId),519>a{};for(auto& f:a)f=[](H& h,EntityId id){h.start_spy(id);};return a;}();
}
namespace {
unsigned checks=0;
void check(bool x,const char* text){++checks;if(!x)throw std::runtime_error(text);}
struct Host {
    using Runtime=Host;
    enum class Domain{capacity};
    struct Item {std::uint16_t item_id=0;};
    struct State {std::array<Item,16> items;Item& item(EntityId id){return items[id];}}s;
    // ONE fixture field record:the actual atoms have no parallel copy.
    struct Fields {EntityId deck=no_entity;I64 position=-1;arrays::ItemArray cards;};
    std::array<Fields,16> canonical;
    std::array<EntityId,16> next;
    arrays::Store<EntityId> array_store;
    card_chain::Starts card_deferred_starts;
    std::vector<std::array<I64,4>> notifications;
    std::vector<EntityId> starts;
    std::function<void(EntityId)> listener;
    OriginRef origin=OriginRef::item(4);
    bool failed=false;
    RngStreams rng;
    Host(){next.fill(no_entity);s.items[2].item_id=129;s.items[3].item_id=0;s.items[4].item_id=125;s.items[5].item_id=461;canonical[2].cards=array_store.make_empty().value;}
    void stop(Domain,int,EntityId){failed=true;}
    OriginRef rule_event_origin(EventId)const{return origin;} // producer/real EventPool is OUTSIDE this port test.
    void notify_spy(EntityId item,EntityId deck,I64 pos,I64 length){notifications.push_back({item,deck,pos,length});canonical[item].deck=deck;canonical[item].position=pos;}
    void start_spy(EntityId item){starts.push_back(item);if(listener)listener(item);}
#include "../generator/card_chain_atoms.inc"
};
void typed_tables_same_field_and_array_header() {
    Host h;check(h.rule_card_deck(3)==no_entity&&h.rule_card_position(3)==-1,"actual fixture initial nullabledeck/Int-1");
    h.rule_card_notify(3,2,-1,65533);check(h.notifications.back()==std::array<I64,4>{3,2,-1,65533},"three separate Item/I64/I64 args no Event or Float transport");
    h.rule_card_notify(3,2,std::numeric_limits<I64>::max(),std::numeric_limits<I64>::min());
    check(h.rule_card_position(3)==std::numeric_limits<I64>::max()&&h.notifications.back()[3]==std::numeric_limits<I64>::min(),"protocol preserves all I64 bits;not claiming Source notify arithmetic on extreme inputs");
    check(h.rule_card_deck(3)==2&&h.canonical[3].deck==2,"foreigngetter and callback reference same sole field record");
    const auto a=h.rule_deck_cards(2);check(!a.is_null()&&a.same_storage(h.canonical[2].cards),"getter returns original fresh canonical ItemArray header");
    check(arrays::append(h.canonical[2].cards,EntityId{3})==arrays::Status::ok,"real header append");
    check(a.node->length==1&&arrays::captured_at_assume_in_range(arrays::capture(a).value,0)==3,"alias observes same live header");
    check(h.rule_deck_cards(no_entity).is_null()&&h.rule_card_deck(no_entity)==no_entity,"Null properties remain actualNull handles");
    const auto before=h.notifications.size();h.rule_card_notify(no_entity,2,0,1);check(h.notifications.size()==before,"Null target skips after typed arguments exist");
    h.next[3]=4;check(h.rule_card_next(3)==4&&h.rule_card_next(no_entity)==no_entity,"real typed item result/Null transport");
    check(h.rule_card_activated_origin(1)==4,"Item/Gem entity preserved by exact producer port,not mapped to host");
}
void FIFO_duplicates_nested_and_reset() {
    Host h;h.rule_card_defer_start(ContextRef{},3);h.rule_card_defer_start(ContextRef{},no_entity);h.rule_card_defer_start(ContextRef{},3);h.rule_card_defer_start(ContextRef{},4);
    check(h.card_deferred_starts.size()==4,"record duplicates andNull row without dedup");h.rule_card_flush_starts();
    check(h.starts==std::vector<EntityId>({3,3,4})&&h.card_deferred_starts.size()==0,"FIFO source order and Null skip");
    h.starts.clear();bool first=true;h.listener=[&](EntityId id){if(id==3&&first){first=false;h.rule_card_defer_start(ContextRef{},5);}};
    h.rule_card_defer_start(ContextRef{},3);h.rule_card_defer_start(ContextRef{},4);h.rule_card_flush_starts();check(h.starts==std::vector<EntityId>({3,4,5}),"nested enqueues drain sameflush after captured oldbatch");
    h.starts.clear();first=true;h.listener=[&](EntityId id){if(id==3&&first){first=false;h.rule_card_defer_start(ContextRef{},5);h.rule_card_flush_starts();}};
    h.rule_card_defer_start(ContextRef{},3);h.rule_card_defer_start(ContextRef{},4);h.rule_card_flush_starts();check(h.starts==std::vector<EntityId>({3,5,4}),"recursiveflush drains newpending before outerbatch resumes");
    h.listener={};h.starts.clear();h.rule_card_defer_start(ContextRef{},3);h.card_deferred_starts.reset();h.rule_card_flush_starts();check(h.starts.empty(),"battle reset invalidates queued identities");
    for(unsigned n=0;n<1025;++n)h.rule_card_defer_start(ContextRef{},3);h.rule_card_flush_starts();check(h.starts.size()==1025&&!h.failed,"normal growingFIFO not arbitrary fixedcount cap");
}
void integer_glue_FP_and_rng() {
    const auto saved=_mm_getcsr();
    for(unsigned mode=0;mode<16;++mode)for(unsigned sticky:{0u,5u,0x20u}) {
        Host h;h.rng.core=RngStream::seeded(73);h.rng.math=RngStream::seeded(91);const auto core=h.rng.core,math=h.rng.math;
        const auto input=0x1f80u|((mode&3u)<<13)|((mode&4u)?0x8000u:0u)|((mode&8u)?0x40u:0u)|sticky;
        _mm_setcsr(input);h.rule_card_defer_start(ContextRef{},3);h.rule_card_notify(3,2,-1,65533);h.rule_card_flush_starts();const auto actual=_mm_getcsr();
        check(actual==input,"typed queue/table glue preserves independent16CSR and sticky bits");
        check(h.rng.core.pcg.state==core.pcg.state&&h.rng.math.pcg.state==math.pcg.state,"glue does not draw Core/Math");
    }
    _mm_setcsr(saved);
}
}
int main(){const auto csr=_mm_getcsr();try{typed_tables_same_field_and_array_header();FIFO_duplicates_nested_and_reset();integer_glue_FP_and_rng();_mm_setcsr(csr);std::printf("{\"passed\":true,\"checks\":%u,\"mxcsr_modes\":16,\"scope\":\"Card protocol and FIFO only;field/method/Origin exterior spies;not whole7\"}\n",checks);return 0;}catch(const std::exception& e){_mm_setcsr(csr);std::fprintf(stderr,"%s\n",e.what());return 1;}}
