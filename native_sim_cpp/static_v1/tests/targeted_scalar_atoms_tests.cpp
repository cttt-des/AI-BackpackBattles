// The exact production bridges with explicit mock generated table endpoints.
// This does not implement ManaOrb/Garlic business fields or stand for battle proof.
#include "../runtime/types.hpp"
#include <array>
#include <cstdio>
#include <limits>
#include <stdexcept>
#include <vector>
#include <xmmintrin.h>

namespace static_v1::generated {
template<class H> inline std::array<void(*)(H&,EntityId,I64),3> dispatch_addBonusRandomBuffs{};
template<class H> inline std::array<void(*)(H&,EntityId,I64),3> dispatch_addBonusBlock{};
}
using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool ok,const char* why) { ++checks;if(!ok)throw std::runtime_error(why); }
struct Call {
    unsigned method;EntityId receiver;I64 amount;
    bool operator==(const Call&)const=default;
};
struct Host {
    using Runtime=Host;
    struct State {
        struct Item {std::uint16_t item_id=2;};
        std::array<Item,5> items{};
        unsigned reads=0;
        Item& item(EntityId entity) { ++reads;return items[entity]; }
    } s;
    std::vector<Call> calls;
    // No event or RNG API is provided to the two bridges.
#include "../generator/targeted_scalar_atoms.inc"
};
}

int main() {
    Host h;h.calls.reserve(8);
    // Deliberately opposite entity/kind order:receiver2 is Garlic-like kind1,
    // receiver3 is ManaOrb-like kind0. Kind2 declares neither fixed method.
    h.s.items[2].item_id=1;h.s.items[3].item_id=0;h.s.items[4].item_id=2;
    generated::dispatch_addBonusRandomBuffs<Host>[0]=+[](Host& host,EntityId id,I64 amount) {
        host.calls.push_back({1,id,amount});
    };
    generated::dispatch_addBonusBlock<Host>[1]=+[](Host& host,EntityId id,I64 amount) {
        host.calls.push_back({2,id,amount});
    };
    h.rule_external_add_bonus_random_buffs(no_entity,7);
    h.rule_external_add_bonus_block(no_entity,-9);
    check(h.s.reads==0&&h.calls.empty(),"Null receiver returns before table/state access");
    h.rule_external_add_bonus_random_buffs(4,7);
    h.rule_external_add_bonus_block(4,9);
    check(h.calls.empty()&&h.s.reads==2,"known method absence discards Source Null");
    h.rule_external_add_bonus_random_buffs(2,3);
    h.rule_external_add_bonus_block(3,4);
    check(h.calls.empty(),"not a caller/self or other-method dispatch");

    const unsigned saved=_mm_getcsr();const unsigned input=(saved&~0x3fu)|1u;
    _mm_setcsr(input);
    h.rule_external_add_bonus_random_buffs(3,std::numeric_limits<I64>::max());
    h.rule_external_add_bonus_block(2,std::numeric_limits<I64>::min());
    h.rule_external_add_bonus_random_buffs(3,I64{0});
    h.rule_external_add_bonus_block(2,I64{-3});
    const unsigned output=_mm_getcsr();_mm_setcsr(saved);
    check(output==input,"bridge transports I64 without FP work/MXCSR changes");
    check(h.calls==std::vector<Call>{{1,3,std::numeric_limits<I64>::max()},
          {2,2,std::numeric_limits<I64>::min()},{1,3,0},{2,2,-3}},
          "actual receiver table,exact full-width arguments and call order");
    check(h.s.reads==8,"one actual target lookup per nonnull call,no repeated invocation");
    check(generated::dispatch_addBonusRandomBuffs<Host>[1]==nullptr&&
          generated::dispatch_addBonusBlock<Host>[0]==nullptr,"missing target method is not synthesized");
    std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"two fixed target scalar bridges only,not AST or battle admission\"}\n",checks);
}
