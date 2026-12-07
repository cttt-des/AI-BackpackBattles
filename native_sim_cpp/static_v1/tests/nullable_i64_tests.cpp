#include "../generator/nullable_i64.hpp"
#include "../generator/context_ref.hpp"
#include "../generator/services_ref.hpp"
#include "../runtime/numeric.hpp"
#include "../runtime/rng.hpp"
#include <array>
#include <cstdio>
#include <limits>
#include <stdexcept>

namespace {
unsigned checks=0;
void check(bool value,const char* label) {++checks;if(!value)throw std::runtime_error(label);}
}
namespace static_v1 {
struct ChoiceHost {
    RngStream raw{};
    unsigned calls=0;
    I64 low=0,high=0;
    I64 rule_core_rng_randi_range(CoreRngRef,I64 from,I64 to) {
        ++calls;low=from;high=to;I64 out=0;
        if(!raw.randi_range(from,to,out))throw std::runtime_error("range domain");
        return out;
    }
    void rule_array_status(arrays::Status status) {
        if(status!=arrays::Status::ok)throw std::runtime_error("array operation");
    }
#include "../generator/array_choice_atoms.inc"
};
}
using namespace static_v1;
namespace {
void equality_and_erase() {
    const auto none=I64Choice::none();
    check(!i64_choice::equal(none,I64{0})&&!i64_choice::equal(I64{0},none),"Null never equals Int0");
    for(const I64 value:std::array<I64,5>{0,-1,9007199254740993LL,std::numeric_limits<I64>::min(),std::numeric_limits<I64>::max()}) {
        const auto choice=I64Choice::some(value);
        check(choice.present&&choice.value==value,"present full I64 payload");
        check(i64_choice::equal(choice,value)&&i64_choice::equal(value,choice),"exact equality both orders");
        check(!i64_choice::equal(none,value),"Null differs from every Int");
    }
    check(!i64_choice::equal(I64Choice::some(9007199254740993LL),I64{9007199254740992LL}),"no float equality rounding");
    arrays::Store<I64> store;
    const std::array<I64,3> data{0,5,0};auto made=store.make(data);check(bool(made),"make IntArray");
    auto values=made.value,alias=values;auto captured=arrays::capture(values);
    check(i64_choice::erase(values,none)==arrays::Status::ok&&values.node->length==3,"erase Null leaves real Int0");
    check(i64_choice::erase(alias,I64Choice::some(0))==arrays::Status::ok,"erase present uses shared first erase");
    check(values.node->length==2&&values.node->slots[0]==5&&values.node->slots[1]==0,"erase alias shift and first match");
    check(captured.value.length==3&&arrays::captured_at_assume_in_range(captured.value,2)==0,"erase preserves captured old tail");
    check(i64_choice::erase(arrays::IntArray{},I64Choice::some(0))==arrays::Status::ok,"Null Array erase present is source noop");
}
void random_selection() {
    arrays::Store<I64> store;ChoiceHost host;
    const auto run=[&](arrays::IntArray values,I64 expected_high,bool util) {
        auto oracle=host.raw;I64 index=0;
        check(oracle.randi_range(0,expected_high,index),"expected bounded primitive");
        const auto expected=i64_choice::at(values,index);const auto old=host.calls;
        const auto result=util?host.rule_util_random_i64_choice(CoreUtilRef{},values):host.rule_core_random_i64_choice(CoreRngRef{},values);
        check(host.calls==old+1&&host.low==0&&host.high==expected_high,"exactly one range call and source bounds");
        check(host.raw.get_state()==oracle.get_state(),"same raw RNG transition");
        check(result.present==expected.present&&(!result.present||result.value==expected.value),"live Array I64-or-Null result");
    };
    run({},0,false); // Null.size-1 -> Null -> Int0
    auto empty=store.make_empty();check(bool(empty),"make real empty");run(empty.value,-1,true);
    const std::array<I64,1> zero{0};auto singleton=store.make(zero);check(bool(singleton),"singleton");run(singleton.value,0,false);
    const std::array<I64,3> full{std::numeric_limits<I64>::min(),9007199254740993LL,std::numeric_limits<I64>::max()};
    auto many=store.make(full);check(bool(many),"full range payload values");
    for(unsigned n=0;n<12;++n)run(many.value,2,n%2==0);
}
}
int main() {
    try {
        equality_and_erase();random_selection();
        std::printf("{\"status\":\"passed\",\"passed\":true,\"kind\":\"nullable_i64_component\",\"checks\":%u,\"battles\":0,\"source_equivalence_claimed\":false}\n",checks);
        return 0;
    } catch(const std::exception& error) {
        std::printf("{\"status\":\"failed\",\"checks\":%u,\"reason\":\"%s\"}\n",checks,error.what());return 1;
    }
}
