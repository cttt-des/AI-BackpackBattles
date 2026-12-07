#include "../runtime/visual_runtime.hpp"
#include <cstdio>
#include <memory>
#include <stdexcept>
#include <vector>

using namespace static_v1;
namespace {
unsigned checks=0;
void check(bool yes,const char* label) {++checks;if(!yes)throw std::runtime_error(label);}
void mixed_order_and_appended_tail() {
    auto b=std::make_unique<battle::BattleState>();
    auto v=std::make_unique<visual::Runtime>();v->initialize(true,false);
    charge::Store store;auto a=store.make(),c=store.make(),d=store.make();
    v->register_charge_motion(10,a);
    v->begin_motion(*b,0,1,1.,0.,1.,1.);
    v->register_charge_motion(11,c);
    std::vector<EntityId> seen;
    v->tick_motions(*b,0.125,[&](EntityId id,ChargeRef,double delta) {
        seen.push_back(id);check(delta==0.125,"delta unchanged");
        if(id==10) {
            check(b->characters[0].visual_elapsed==0.,"charge before character");
            v->register_charge_motion(12,d);return false;
        }
        check(b->characters[0].visual_elapsed==0.125,"character before second charge");
        return true;
    });
    check(seen==std::vector<EntityId>{10,11},"captured length excludes appended charge");
    check(v->motion_count==3,"stable keep plus appended tail");
    check(v->motions[0].kind==visual::MotionKind::character&&v->motions[1].subject==11&&v->motions[2].subject==12,"mixed compacted order");
    seen.clear();
    v->tick_motions(*b,0.125,[&](EntityId id,ChargeRef,double) {seen.push_back(id);return false;});
    check(seen==std::vector<EntityId>{11,12},"appended charge runs next pass");
    check(v->motion_count==1&&v->motions[0].kind==visual::MotionKind::character,"dead charges removed");
}
void character_generation_reentry() {
    auto b=std::make_unique<battle::BattleState>();
    auto v=std::make_unique<visual::Runtime>();v->initialize(true,false);
    charge::Store store;auto a=store.make();v->register_charge_motion(10,a);
    v->begin_motion(*b,0,1,1.,0.,1.,1.);
    v->tick_motions(*b,0.125,[&](EntityId,ChargeRef,double) {
        v->begin_motion(*b,0,1,2.,0.,1.,1.);return false;
    });
    check(b->characters[0].visual_elapsed==0.,"replaced old character token not ticked");
    check(v->motion_count==1&&v->motions[0].generation==2,"new generation preserved in append tail");
    check(v->tick_motions(*b,0.125)==visual::Status::ok,"character-only compatibility overload");
    check(b->characters[0].visual_elapsed==0.125,"new generation ticks next pass");
}
}
int main() {
    try {mixed_order_and_appended_tail();character_generation_reentry();
        std::printf("{\"passed\":true,\"checks\":%u,\"scope\":\"mixed ordered motion queue only\"}\n",checks);return 0;
    } catch(const std::exception& e) {std::fprintf(stderr,"%s\n",e.what());return 1;}
}
