// CardB glue only: real private Counts/atoms,DescriptorRef,ItemArray and RNG.
// Typed Source method entries below are exterior spies,NOT leaf implementations.
#include "../generator/card_counts_types.hpp"
#include "../generator/services_ref.hpp"
#include "../runtime/rng.hpp"
#include <algorithm>
#include <array>
#include <cstdio>
#include <cstring>
#include <limits>
#include <stdexcept>
#include <utility>
#include <vector>
#include <xmmintrin.h>
using namespace static_v1;
namespace generated {
template<class H> inline const auto dispatch_cardCountDuplicates=[] {
    std::array<I64(*)(H&,EntityId,I64),519> table{};
    for(auto& f:table)f=[](H& h,EntityId item,I64 until){return h.prefix_spy(item,until);};
    return table;
}();
template<class H> inline const auto dispatch_cardRevealEffect=[] {
    std::array<void(*)(H&,EntityId),519> table{};
    for(auto& f:table)f=[](H& h,EntityId item){h.reveal_spy(item);};
    return table;
}();
}
namespace {
unsigned checks=0;
void check(bool condition,const char* message){++checks;if(!condition)throw std::runtime_error(message);}
struct Host {
    using Runtime=Host;
    enum class Domain{unsupported};
    struct Item{std::uint16_t item_id=129;};
    struct State{std::array<Item,16> items;RngStreams rng;Item& item(EntityId id){return items[id];}}s;
    std::vector<std::pair<EntityId,I64>> calls;
    std::vector<EntityId> reveals;
    I64 result=0;
    void stop(Domain,int){throw std::runtime_error("outside exact8 Card descriptor domain");}
    I64 prefix_spy(EntityId id,I64 until){calls.emplace_back(id,until);return result;}
    void reveal_spy(EntityId id){reveals.push_back(id);}
#include "../generator/card_counts_atoms.inc"
};
struct Reference {
    std::vector<std::pair<DescriptorRef,I64>> ordered;
    I64 total=0;
    void add(DescriptorRef descriptor){
        auto it=std::find_if(ordered.begin(),ordered.end(),[&](const auto& row){return row.first==descriptor;});
        if(it==ordered.end())ordered.emplace_back(descriptor,I64{1});else ++it->second;
        ++total;
    }
};
void compare(const card_counts::Counts& counts,const Reference& reference){
    check(card_counts::size(counts)==reference.ordered.size(),"first-key count matches fresh Source Dictionary");
    check(card_counts::duplicates(counts)==reference.total-static_cast<I64>(reference.ordered.size()),"PREFIX total minus distinct,not whole Deck duplicates");
    for(std::size_t n=0;n<reference.ordered.size();++n){
        const auto key=card_counts::key_at(counts,n);const auto found=card_counts::find(counts,key);
        check(key==reference.ordered[n].first,"first occurrence order preserves Descriptor identity");
        check(found.present&&found.value==reference.ordered[n].second,"real Int count;no Float count storage");
        // Source Int/Int div and mod: separate passes remain in generated leaf.
        const auto value=found.value;
        check(value/4==reference.ordered[n].second/4&&(value%4)/3==(reference.ordered[n].second%4)/3&&((value%4)%3)/2==((reference.ordered[n].second%4)%3)/2,"exact original Int divmod tags/pairs/triplets/quads");
    }
}
void fixed_keys_prefix_and_independent_values(){
    Host h;auto counts=h.rule_card_counts_empty();Reference reference;
    for(auto key:{373,0,239,373,508,125,461,227,462,0,239,373,373,0,0}){
        const DescriptorRef descriptor{static_cast<std::uint16_t>(key),true};
        counts=h.rule_card_counts_add(CoreUtilRef{},counts,descriptor);reference.add(descriptor);compare(counts,reference);
    }
    auto old=counts;counts=h.rule_card_counts_append(counts,{373,true});check(old.total+1==counts.total,"explicit rebind mutates only local value,not a discarded call temporary");
    check(h.rule_card_counts_present(old,{373,true})+1==h.rule_card_counts_present(counts,{373,true}),"independent local copy;no shared scratch/alias");
    auto empty=h.rule_card_counts_empty();check(empty.total==0&&card_counts::size(empty)==0,"each constructor starts fresh EMPTY,not Bew SourceNull");
    for(auto invalid:{no_descriptor,DescriptorRef{0,false},DescriptorRef{129,true}}){
        const auto before=counts;
        check(!card_counts::add(counts,invalid)&&counts.total==before.total,"Null/placeholder/foreign descriptor never coerces to key0");
        bool rejected=false;try{(void)h.rule_card_counts_append(counts,invalid);}catch(const std::runtime_error&){rejected=true;}
        check(rejected,"private adapter refuses outside proven descriptor domain");
    }
    bool missing=false;try{(void)h.rule_card_counts_present(empty,{0,true});}catch(const std::runtime_error&){missing=true;}
    check(missing,"missing index does not succeed with Int0");
    for(unsigned prefix=0;prefix<=16;++prefix){
        auto value=h.rule_card_counts_empty();Reference expected;
        for(unsigned i=0;i<prefix;++i){DescriptorRef key{card_counts::keys[(i*3)%8],true};value=h.rule_card_counts_append(value,key);expected.add(key);}
        compare(value,expected);check(h.rule_card_counts_duplicates(CoreUtilRef{},value)==expected.total-static_cast<I64>(expected.ordered.size()),"only collected prefix is consumed");
    }
}
void real_header_capture_and_typed_exterior(){
    Host h;arrays::Store<EntityId> store;const auto made=store.make_empty();check(bool(made),"actual ItemArray allocation");auto cards=made.value;auto alias=cards;
    for(EntityId id:{2,3,4,5})check(arrays::append(cards,id)==arrays::Status::ok,"actual fresh header append");
    const auto captured=arrays::capture(cards);check(bool(captured),"actual captured prefix header");
    check(arrays::append(alias,EntityId{6})==arrays::Status::ok,"same header append remains live");
    check(captured.value.length==4&&alias.node->length==5,"capture size once,not appended whole-chain length");
    alias.node->slots[1]=7;check(arrays::captured_at_assume_in_range(captured.value,1)==7,"captured header reads current slot");
    for(auto until:{I64{-1},I64{0},I64{65533},std::numeric_limits<I64>::min(),std::numeric_limits<I64>::max()}){
        h.result=until;const auto value=h.rule_card_prefix_duplicates(2,until);
        check(value.present&&value.value==until&&h.calls.back()==std::pair<EntityId,I64>{2,until},"typed table transports all I64 bits,not Event/Float;Source extreme-loop behavior outside port test");
    }
    const auto count=h.calls.size();const auto none=h.rule_card_prefix_duplicates(no_entity,0);
    check(!none.present&&h.calls.size()==count&&!i64_choice::equal(none,I64{0}),"Null deck result remains None;never Int0");
    h.rule_card_reveal(4);h.rule_card_reveal(no_entity);h.rule_card_reveal(4);
    check(h.reveals==std::vector<EntityId>({4,4}),"no reveal dedup;Null skip after actual arguments exist");
}
void independent_16CSR_and_sticky(){
    const auto saved=_mm_getcsr();
    for(unsigned mode=0;mode<16;++mode)for(unsigned sticky:{0u,5u,0x20u}){
        Host h;h.s.rng.core=RngStream::seeded(41);h.s.rng.math=RngStream::seeded(61);
        const auto core=h.s.rng.core,math=h.s.rng.math;
        const unsigned initial=0x1f80u|((mode&3u)<<13)|((mode&4u)?0x8000u:0u)|((mode&8u)?0x40u:0u)|sticky;
        _mm_setcsr(initial);auto counts=h.rule_card_counts_empty();
        for(unsigned n=0;n<65533;++n)counts=h.rule_card_counts_append(counts,{card_counts::keys[n%8],true});
        const auto value=h.rule_card_counts_present(counts,{0,true});const auto duplicates=h.rule_card_counts_duplicates(CoreUtilRef{},counts);
        const auto actual=_mm_getcsr();check(actual==initial,"new integer-only glue preserves full16CSR including independent FTZ/DAZ and sticky");
        check(value==8192&&duplicates==65525,"max admitted Item prefix beyond64/8192;exact Int counts");
        check(std::memcmp(&core,&h.s.rng.core,sizeof(core))==0&&std::memcmp(&math,&h.s.rng.math,sizeof(math))==0,"count and forwarding glue draws no random numbers;original choice remains Source");
    }
    _mm_setcsr(saved);
}
}
int main(){try{
    fixed_keys_prefix_and_independent_values();real_header_capture_and_typed_exterior();independent_16CSR_and_sticky();
    std::printf("{\"passed\":true,\"checks\":%u,\"mxcsr_modes\":16,\"scope\":\"CardB glue only;real Counts DescriptorRef ItemArray;typed Source entries exterior spies;not whole leaves or original choice engines\"}\n",checks);return 0;
}catch(const std::exception& error){std::fprintf(stderr,"%s\n",error.what());return 1;}}
