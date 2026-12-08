#pragma once
// Cold debug adapter to the existing native event-line/origin C ABI. It never
// changes a numeric state or draws RNG. Current admitted rule sets keep origin
// owners/cells stable; future moving-owner rules must snapshot the line at log.
#include "kernel_result.hpp"
#include <algorithm>
#include <bit>
#include <cstdio>
#include <string>

namespace static_v1::debug {
inline std::string bits(double x) {
    char out[17];std::snprintf(out,sizeof(out),"%016llx",
        static_cast<unsigned long long>(std::bit_cast<std::uint64_t>(x)));
    return out;
}
inline bool top_left(const battle::BattleState& state,EntityId entity,std::int32_t* xy) {
    const auto& item=state.item(entity);
    if(!item.occupied.count)return false;
    const auto& side=state.sides[item.side];
    auto first=side.cells[item.occupied.offset];xy[0]=first.x;xy[1]=first.y;
    for(std::uint32_t i=1;i<item.occupied.count;++i) {
        const auto cell=side.cells[item.occupied.offset+i];
        xy[0]=std::min(xy[0],std::int32_t(cell.x));xy[1]=std::min(xy[1],std::int32_t(cell.y));
    }
    return true;
}
template<class Host>
inline int item_origin(const Host& h,const events::Event& event,
                       const char** identifier,std::int32_t* cell) {
    if(event.origin.kind!=events::OriginKind::entity||!h.s.valid_item(event.origin.entity))return 0;
    const auto id=event.origin.entity;const auto& item=h.s.item(id);
    if(item.owner_type==7)return 0;
    const auto name=h.s.meta(id).identifier;
    if(name.empty()||!top_left(h.s,id,cell+1))return -2;
    *identifier=name.data();cell[0]=item.owner_type;return 1;
}
template<class Host>
inline int gem_origin(const Host& h,const events::Event& event,
                      const char** gem,const char** host,std::int32_t* coords) {
    if(event.origin.kind!=events::OriginKind::entity||!h.s.valid_item(event.origin.entity))return 0;
    const auto id=event.origin.entity;const auto& item=h.s.item(id);
    if(item.owner_type!=7)return 0;
    if(!h.s.valid_item(item.host))return -1;
    const auto& parent=h.s.item(item.host);int slot=-1;
    for(std::uint8_t i=0;i<parent.socket_count;++i)if(parent.gems[i]==id){slot=i;break;}
    const auto name=h.s.meta(id).identifier,host_name=h.s.meta(item.host).identifier;
    if(slot<0||name.empty()||host_name.empty()||!top_left(h.s,item.host,coords+1))return -1;
    *gem=name.data();*host=host_name.data();coords[0]=parent.owner_type;coords[3]=slot;return 1;
}
template<class Host>
inline std::string line(const Host& h,const events::Event& event) {
    using namespace events;
    std::string out="ts=f:"+bits(event.timestamp)+"|type="+std::to_string(event.type)+
        "|id="+std::to_string(event.id)+"|tgt="+std::to_string(event.target)+
        "|parent="+std::to_string(event.parent)+"|origin=";
    if(event.origin.kind==OriginKind::entity&&h.s.valid_item(event.origin.entity)) {
        const auto id=event.origin.entity;
        out+="o:item:";out+=h.s.meta(id).identifier;out+='#';out+=std::to_string(h.s.item(id).owner_type);
    } else if(event.origin.kind==OriginKind::stack)out+="i:"+std::to_string(event.origin.stack);
    else if(event.origin.kind==OriginKind::entity&&event.origin.entity<2)out+="o:cls:CoreCharacter";
    else out+='n';
    out+="|params=d:{";bool first=true;
    const auto value=[&](const char* name,const std::string& encoded) {
        if(!first)out+=',';first=false;out+=name;out+='=';out+=encoded;
    };
    if(event.params&amount_int)value("amount","i:"+std::to_string(event.integer));
    if(event.params&amount_float)value("amount","f:"+bits(event.real));
    if(event.params&damage_int)value("damage","i:"+std::to_string(event.integer));
    if(event.params&damage_float)value("damage","f:"+bits(event.real));
    if(event.params&duration_int)value("duration","i:"+std::to_string(event.integer));
    if(event.params&duration_float)value("duration","f:"+bits(event.real));
    if(event.params&health_int)value("health","i:"+std::to_string(event.integer));
    if(event.params&item_name)value("item","s:"+std::string(h.s.valid_item(event.parameter_item)?h.s.meta(event.parameter_item).name:std::string_view{}));
    if(event.params&protected_stack)value("protected",event.was_protected?"b:1":"b:0");
    if(event.params&reflected)value("reflected",event.was_reflected?"b:1":"b:0");
    if(event.params&resisted)value("resisted",event.was_resisted?"b:1":"b:0");
    if(event.params&stamina_int)value("stamina","i:"+std::to_string(event.integer));
    if(event.params&stamina_float)value("stamina","f:"+bits(event.real));
    if(event.params&timeout)value("timeout","b:1");
    if(event.params&used)value("used",event.was_used?"b:1":"b:0");
    out+='}';return out;
}
} // namespace static_v1::debug
