#include "../runtime/buff_runtime.hpp"
#include "../runtime/numeric.hpp"
#include "../generator/typed_arrays.hpp"
#include <array>
#include <cstdio>
#include <functional>
#include <initializer_list>
#include <limits>
#include <stdexcept>
#include <vector>

using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool ok,const char* why) { ++checks;if(!ok)throw std::runtime_error(why); }
struct Transition {unsigned status=0;EventId event=91;explicit operator bool()const{return status==0;}};
struct Calls {
    char kind;EntityId target;I64 type,amount;EventId parent;
    bool operator==(const Calls&)const=default;
};
struct SharedStacks {
    template<class H> Transition lose(H& h,std::uint8_t target,std::int32_t type,I64 amount,
                                      EntityId item,EventId parent,bool used) {
        check(!used&&item==2,"loss is not usedStacks and retains self origin");
        h.trace.push_back('L');h.transitions.push_back({'L',target,type,amount,parent});
        if(h.after_loss)h.after_loss();return {}; // model protected successful no-removal
    }
    template<class H> Transition gain(H& h,std::uint8_t target,std::int32_t type,I64 amount,
                                      F64 duration,EntityId item,EventId parent) {
        check(duration==-1.0&&item==2,"real shared give helper carries permanent duration/self");
        h.trace.push_back('G');h.transitions.push_back({'G',target,type,amount,parent});return {};
    }
};
struct Host {
    enum class Domain {buff};
    struct State {
        struct Item { std::array<F64,11> buff_power;Item(){buff_power.fill(1.0);} } value;
        Item& item(EntityId) {return value;}
    } s;
    SharedStacks stacks;
    std::array<std::array<I64,11>,2> counts{};
    std::vector<I64> choices;
    std::size_t cursor=0;
    std::vector<std::array<I64,2>> bounds;
    std::vector<I64> reads;
    std::vector<char> trace;
    std::vector<Calls> transitions;
    std::function<void()> after_loss;
    EntityId opponent_target=1,character_target=0;
    unsigned opponent_calls=0,character_calls=0,delayed=0,flushed=0;
    EntityId rule_opponent(EntityId) {++opponent_calls;return opponent_target;}
    EntityId rule_character(EntityId) {++character_calls;return character_target;}
    I64 rule_character_stack(EntityId side,std::int32_t type) {
        reads.push_back(type);return counts[side][std::size_t(type-100)];
    }
    I64 integer(I64 first,I64 last) {
        trace.push_back('R');bounds.push_back({first,last});
        if(cursor>=choices.size())throw std::runtime_error("unexpected extra RNG draw");
        const I64 selected=choices[cursor++];
        if(selected<first||selected>last)throw std::runtime_error("scripted RNG outside bound");return selected;
    }
    void begin_delayed_logging(){++delayed;trace.push_back('D');}
    void flush_logging(){++flushed;trace.push_back('F');}
    void stop(Domain,unsigned,EntityId){throw std::runtime_error("shared transition failure");}
#include "../generator/random_stack_atoms.inc"
#include "../generator/steal_buff_selected_atoms.inc"
};
arrays::IntArray list(arrays::Store<I64>& store,std::initializer_list<I64> values) {
    auto made=store.make(std::span<const I64>{values.begin(),values.size()});
    if(!made)throw std::runtime_error("fixture array allocation");return made.value;
}

void fedora_order_and_reentry() {
    Host h;arrays::Store<I64> arrays;
    auto available=list(arrays,{102,103,104,105,106,107});
    h.counts[1][1]=100;h.counts[1][2]=3;h.counts[1][3]=1;
    h.choices={1,0,0};
    unsigned loss=0;
    h.after_loss=[&] {
        if(++loss==1) {
            h.character_target=1;h.opponent_target=0;
            check(static_v1::arrays::clear(available)==static_v1::arrays::Status::ok,"callback changes original list only after selection");
        }
    };
    h.rule_steal_random_buff_selected(2,3,73,available);
    check(h.reads==std::vector<I64>{102,103,104,105,106,107},"actual Fedora excludes Lucky,keeps six-key order");
    check(h.bounds==std::vector<std::array<I64,2>>{{0,1},{0,0},{0,0}},"singleton still draws,selected exhaustion shifts keys");
    check(h.transitions==std::vector<Calls>{{'L',1,103,1,73},{'G',1,103,1,73},
          {'L',0,102,2,73},{'G',1,102,2,73}},"loss callback changes live receivers;full selected gain and original parent retained");
    check(h.trace==std::vector<char>{'R','R','R','D','L','G','L','G','F'},"all RNG selections precede delayed transitions and final flush");
    check(h.opponent_calls==3&&h.character_calls==2,"snapshot once plus each live application receiver");
}

void duplicate_empty_null_and_exhaustion() {
    arrays::Store<I64> store;
    Host duplicate;duplicate.counts[1][2]=1;duplicate.counts[1][3]=1;duplicate.choices={0,0};
    duplicate.rule_steal_random_buff_selected(2,3,19,list(store,{103,102,103}));
    check(duplicate.reads==std::vector<I64>{103,102,103},"duplicate list entry still performs real snapshot read");
    check(duplicate.bounds==std::vector<std::array<I64,2>>{{0,1},{0,0}},"duplicate key overwrites rather than doubles;exhaustion skips third draw");
    check(duplicate.transitions.size()==4&&duplicate.transitions[0].type==103&&duplicate.transitions[2].type==102,
          "duplicate assignment preserves first key/first selection order");

    Host empty;empty.rule_steal_random_buff_selected(2,5,no_event,list(store,{}));
    check(empty.bounds.empty()&&empty.transitions.empty()&&empty.delayed==1&&empty.flushed==1,
          "empty real list draws nothing but keeps delayed flush");
    Host null_list;null_list.counts[1][1]=1;null_list.choices={0};
    null_list.rule_steal_random_buff_selected(2,1,no_event,{});
    check(null_list.reads==std::vector<I64>{101,102,103,104,105,106,107},"ArrayNull defaults to full ordered Buff list");
    check(null_list.bounds==std::vector<std::array<I64,2>>{{0,0}}&&null_list.transitions[0].type==101,
          "Null list is not empty and singleton consumes a draw");

    Host no_target;no_target.opponent_target=no_entity;
    no_target.rule_steal_random_buff_selected(2,3,7,list(store,{102,103}));
    check(no_target.reads.empty()&&no_target.bounds.empty()&&no_target.delayed==1&&no_target.flushed==1,
          "Null snapshot target has no positive entries,still delayed flush");
    Host negative;negative.counts[1][2]=9;
    negative.rule_steal_random_buff_selected(2,-1,7,list(store,{102,102}));
    check(negative.reads==std::vector<I64>{102,102}&&negative.bounds.empty()&&negative.flushed==1,
          "nonpositive amount does not skip the Source snapshot");
}

void unknown_full_width_keys() {
    Host h;arrays::Store<I64> store;h.counts[1][0]=1;h.choices={0};
    h.rule_steal_random_buff_selected(2,2,37,list(store,{std::numeric_limits<I64>::max(),100,
        std::numeric_limits<I64>::min(),-1,110}));
    check(h.reads==std::vector<I64>{100,110},"unknown full-width Int/Null-buff keys stay missing,not narrowed aliases");
    check(h.bounds==std::vector<std::array<I64,2>>{{0,0}}&&h.transitions.size()==2&&h.transitions[0].type==100,
          "all valid source stack keys supported;unknown missing keys never picked");
}
}
int main() {
    fedora_order_and_reentry();duplicate_empty_null_and_exhaustion();unknown_full_width_keys();
    std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"selected-list steal with actual shared selector/give helpers;mock transition endpoints,not battle admission\"}\n",checks);
}
