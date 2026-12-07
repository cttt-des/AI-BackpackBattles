#include "../runtime/numeric.hpp"
#include "../runtime/rng.hpp"
#include "../../versions/1.1.10/native_godot_sort.hpp"
#include <array>
#include <cstdio>
#include <functional>
#include <stdexcept>
#include <vector>

using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool value,const char* label) {++checks;if(!value)throw std::runtime_error(label);}
struct Applied {EntityId target;std::int32_t type;I64 amount;EventId parent;
    bool operator==(const Applied&)const=default;};
struct Host {
    struct {RngStreams rng;} s;
    std::array<std::array<I64,7>,2> counts{};
    std::vector<std::int32_t> reads;
    std::vector<Applied> applied;
    std::vector<char> trace;
    EntityId target=0;
    unsigned character_calls=0;
    std::function<void()> callback;
    Host() {s.rng.core=RngStream::seeded(991);s.rng.math=RngStream::seeded(12345);}
    EntityId rule_character(EntityId) {++character_calls;return target;}
    I64 rule_character_stack(EntityId side,std::int32_t type) {
        reads.push_back(type);return counts[side][std::size_t(type-101)];
    }
    void begin_delayed_logging() {trace.push_back('D');}
    void flush_logging() {trace.push_back('F');}
    EventId rule_random_stack_give(EntityId self,EntityId receiver,std::int32_t type,I64 amount,EventId parent) {
        // Endpoint is deliberately a mock. Existing shared giveStacks owns
        // buff-power multiplication/round/gain,not this selection component.
        check(self==2,"actual item origin forwarded");
        trace.push_back('G');applied.push_back({receiver,type,amount,parent});
        if(callback)callback();
        return no_event;
    }
#include "../generator/buff_fraction_atoms.inc"
};
template<class Result>
void amounts(const Result& got,std::array<I64,7> expected,const char* label) {
    check(!got.is_null,label);
    for(std::size_t index=0;index<7;++index)check(got.amounts[index]==expected[index],label);
}
void zero_and_null_selection() {
    Host zero;const auto core=zero.s.rng.core.get_state(),math=zero.s.rng.math.get_state();
    zero.rule_multiply_buffs_limit_default(2,0.5,1000);
    check(zero.reads==std::vector<std::int32_t>{101,102,103,104,105,106,107},"zero still snapshots seven ordered current stacks");
    check(zero.s.rng.math.get_state()==math&&zero.s.rng.core.get_state()==core,"round0 has no Math/Core draws");
    check(zero.trace.empty()&&zero.applied.empty(),"round0 neither delays nor flushes logging");
    Host null;null.target=no_entity;
    null.rule_multiply_buffs_limit_default(2,0.5,1000);
    check(null.reads.empty()&&null.trace.empty(),"Null getStacks never becomes a numeric stack read/application");
    check(null.s.rng.math.get_state()==math,"Null sum early return draws nothing");
    Host below_half;below_half.counts[0][0]=1;
    below_half.rule_multiply_buffs_limit_default(2,0.49999999999999994,1000);
    check(below_half.trace.empty()&&below_half.s.rng.math.get_state()==math,"finite round boundary below half retains early Null");
}
void ties_and_capping() {
    Host tied;tied.counts[0].fill(1);const auto core=tied.s.rng.core.get_state();
    const auto chosen=tied.rule_default_buff_fraction(0,0.5,1000);
    // Source half-away round(7*.5)=4. Seed12345's six frozen Math words are
    // 1321476956,17539747,3348728241,2863338820,85463406,1024873269.
    // reverse shuffle keys107,105,104,101,106,102,103;seven equal remainders
    // retain that order under the actual Godot SortArray insertion path.
    amounts(chosen,{1,0,0,1,1,0,1},"equal remainders retain actual shuffled Godot order");
    check(tied.s.rng.math.get_state()==560928343928037253ULL,"exact six Math draws,including final i1");
    check(tied.s.rng.core.get_state()==core,"selection never draws from Core chain");
    Host capped;capped.counts[0]={2,4,6,8,10,12,14};
    amounts(capped.rule_default_buff_fraction(0,0.5,10),{0,1,1,1,2,2,3},"capped largest remainder allocation and Int guarantees");
    Host uncapped;uncapped.counts[0]=capped.counts[0];
    amounts(uncapped.rule_default_buff_fraction(0,0.5,1000),{1,2,3,4,5,6,7},"uncapped exact integers remain original key order");
    check(uncapped.s.rng.math.get_state()==560928343928037253ULL,"zero overflow count still performs six Math draws and sort");
    Host negative;negative.counts[0].fill(1);
    amounts(negative.rule_default_buff_fraction(0,-0.5,1000),{1,1,1,1,1,1,1},"negative overflow counter uses Source equality break without invented clamp");
}
void delayed_application_and_reentry() {
    Host h;h.counts[0]={2,4,6,8,10,12,14};
    h.callback=[&] {if(h.applied.size()==1) {h.target=1;h.counts[0].fill(900);h.counts[1].fill(800);}};
    h.rule_multiply_buffs_limit_default(2,0.5,1000);
    check(h.character_calls==8,"one snapshot plus seven independently resolved live receivers");
    check(h.trace==std::vector<char>{'D','G','G','G','G','G','G','G','F'},"private complete selection precedes delayed row applications and flush");
    check(h.applied==std::vector<Applied>{{0,101,1,no_event},{1,102,2,no_event},{1,103,3,no_event},
          {1,104,4,no_event},{1,105,5,no_event},{1,106,6,no_event},{1,107,7,no_event}},
          "callback changes live receiver but cannot change copied selection;Source insertion order and Null parents stay fixed");
    Host limit_zero;limit_zero.counts[0].fill(1);
    limit_zero.rule_multiply_buffs_limit_default(2,0.5,0);
    check(limit_zero.s.rng.math.get_state()==560928343928037253ULL,"limit0 nonNull map still draws six times");
    check(limit_zero.trace.size()==9&&limit_zero.trace.front()=='D'&&limit_zero.trace.back()=='F',"limit0 nonNull allzero map keeps logging flush");
    check(limit_zero.applied.size()==7,"all seven zero-amount giveStacks calls still occur");
    for(const auto row:limit_zero.applied)check(row.amount==0,"limit0 does not grant invented stacks");
}
}
int main() {
    try {
        zero_and_null_selection();ties_and_capping();delayed_application_and_reentry();
        std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"default Buff fraction selection with real RNG/Godot sort;mock give/log endpoints,not battle admission\"}\n",checks);
        return 0;
    } catch(const std::exception& error) {
        std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,error.what());return 1;
    }
}
