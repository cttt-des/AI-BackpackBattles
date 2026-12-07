#include "../runtime/numeric.hpp"
#include <array>
#include <cstdio>
#include <stdexcept>

using namespace static_v1;
namespace {
struct Buff { I64 resist_stacks=0; };
struct Character { std::array<Buff,11> buff{}; };
struct Host {
    struct State { std::array<Character,2> characters{}; } s;
#include "../generator/resist_stack_atoms.inc"
};
unsigned checks=0;
void check(bool result,const char* label){++checks;if(!result)throw std::runtime_error(label);}
}
int main(){
    try {
        Host h;auto& cold=h.s.characters[0].buff[10].resist_stacks;
        cold=3;h.rule_character_change_resist_stacks(EntityId{0},I64{110},F64{2.9});
        check(cold==5,"Float add then Int assignment");
        cold=3;h.rule_character_change_resist_stacks(EntityId{0},I64{110},F64{-0.25});
        check(cold==2,"fraction is not truncated before addition");
        h.rule_character_change_resist_stacks(EntityId{0},I64{110},F64{-9.5});
        check(cold==0,"lower clamp before Int assignment");
        h.rule_character_change_resist_stacks(EntityId{0},I64{110},I64{12});
        check(cold==12,"Int amount");
        h.rule_character_change_resist_stacks(EntityId{0},I64{110},I64{-3});
        check(cold==9,"negative Int amount");
        cold=I64{9007199254740993LL};
        h.rule_character_change_resist_stacks(EntityId{0},I64{110},I64{2});
        check(cold==I64{9007199254740995LL},"Int path stays exact above2^53");
        h.rule_character_change_resist_stacks(EntityId{0},I64{110},F64{0.0});
        check(cold==I64{9007199254740996LL},"Float operand promotes old Int before max");
        const auto before=cold;
        h.rule_character_change_resist_stacks(EntityId{0},I64{99},I64{7});
        h.rule_character_change_resist_stacks(EntityId{0},I64{111},F64{8.5});
        h.rule_character_change_resist_stacks(no_entity,I64{110},F64{8.5});
        check(cold==before,"missing Buff and Null receiver are noops");
        h.rule_character_change_resist_stacks(EntityId{1},I64{100},I64{4});
        check(h.s.characters[1].buff[0].resist_stacks==4,"other side and Block key");
        check(h.s.characters[0].buff[0].resist_stacks==0,"other Buff untouched");
        h.s={};check(h.s.characters[1].buff[0].resist_stacks==0,"ordinary state reset owns field");
        std::printf("{\"passed\":true,\"kind\":\"resist_stack_fragment_component\",\"checks\":%u,\"battles\":0,\"actual_fragment_included\":true,\"complete_battle\":false}\n",checks);return 0;
    } catch(const std::exception& e) {
        std::printf("{\"passed\":false,\"checks\":%u,\"reason\":\"%s\"}\n",checks,e.what());return 1;
    }
}
