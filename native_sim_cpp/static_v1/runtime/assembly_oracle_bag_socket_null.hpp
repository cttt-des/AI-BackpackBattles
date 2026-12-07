#pragma once
// Copied beside gd_rt.hpp ONLY in an isolated diagnostic source tree.
// Source-side canonical projection;not linked into the production simulator.
#include "gd_rt.hpp"
#include "assembly_schema.hpp"
#include "gen/hdrs/Gd__gd_core__CoreCharacter.hpp"
#include "gen/hdrs/Gd__gd_core__CoreBuff.hpp"
#include "gen/hdrs/Gd__gd_core__CoreBuff__INNER__TemporaryStacks.hpp"
#include "gen/hdrs/Gd__gd_core__CoreItem.hpp"
#include "gen/hdrs/Gd__gd_core_items__Bag.hpp"
#include "gen/hdrs/Gd__gd_core_items__Gems__Gem.hpp"
#include <cstring>
#include <immintrin.h>
#include <new>
#include <vector>

namespace gd::assembly_oracle {
namespace schema=static_v1::assembly;
using schema::Identity;using schema::Value;using schema::Row;using schema::Field;
struct Binding {
    Gd__gd_core__CoreItem* object;
    Identity identity;
    std::int32_t wire;
    bool bag,gem;
};
struct BuffBinding { Gd__gd_core__CoreBuff* object;Identity identity; };
struct State {
    bool enabled=false;
    std::uint32_t status=0,phase_mask=0,phase=0;
    std::vector<Row> rows;
    std::vector<Binding> items;
    std::vector<BuffBinding> buffs;
    Gd__gd_core__CoreCharacter* characters[2]{};
};
inline thread_local State state;
struct PreserveMxcsr {
    unsigned saved=_mm_getcsr();
    ~PreserveMxcsr() {
        if(_mm_getcsr()!=saved)state.status|=schema::observer_changed_mxcsr;
        _mm_setcsr(saved);
    }
};
inline void enable(bool enabled) {
    PreserveMxcsr guard;
    state.enabled=enabled;state.status=state.phase_mask=state.phase=0;
    state.rows.clear();state.items.clear();state.buffs.clear();
    state.characters[0]=state.characters[1]=nullptr;
}
inline void begin_run() {
    if(!state.enabled)return;
    PreserveMxcsr guard;
    state.status=state.phase_mask=state.phase=0;
    state.rows.clear();state.items.clear();state.buffs.clear();
    state.characters[0]=state.characters[1]=nullptr;
}
inline bool inherits(const GdClassMeta* cls,const GdClassMeta* base) noexcept {
    // Prototype metadata reads only,not an item getter/virtual callback.
    for(;cls;cls=cls->base)if(cls==base)return true;
    return false;
}
inline void note_item(GdObj* object,const GdClassMeta* cls,std::int32_t side,
                      std::int32_t top,std::int32_t slot,std::int32_t wire) noexcept {
    if(!state.enabled)return;
    PreserveMxcsr guard;
    if(!object||side<0||side>1||top<0||slot< -1||wire<0||wire>=519||
       !inherits(cls,&META_Gd__gd_core__CoreItem)) {
        state.status|=schema::invalid_registration;return;
    }
    try {
        for(const auto& item:state.items)if(item.object==object ||
            (item.identity.side==side&&item.identity.top==top&&item.identity.slot==slot)) {
            state.status|=schema::invalid_registration;return;
        }
        state.items.push_back({static_cast<Gd__gd_core__CoreItem*>(object),
            schema::item(side,top,slot),wire,
            inherits(cls,&META_Gd__gd_core_items__Bag),
            inherits(cls,&META_Gd__gd_core_items__Gems__Gem)});
    } catch(...) {state.status|=schema::allocation_failure;}
}
inline Identity identity(GdObj* object) noexcept {
    if(!object)return schema::none();
    for(std::int32_t side=0;side<2;++side) {
        const auto* character=state.characters[side];
        if(object==character)return schema::character(side);
        if(character&&character->f_inventory.kind==GdVal::Kind::Obj&&object==character->f_inventory.obj)
            return schema::inventory(side);
    }
    for(const auto& item:state.items) {
        if(object==item.object)return item.identity;
        const auto& descriptor=item.object->f_descriptor;
        if(descriptor.kind==GdVal::Kind::Obj&&object==descriptor.obj)return schema::descriptor(item.wire);
    }
    for(const auto& buff:state.buffs)if(object==buff.object)return buff.identity;
    state.status|=schema::unknown_object;
    return schema::none();
}
inline Value value(const GdVal& source) noexcept {
    Value result{};result.identity=schema::none();result.kind=static_cast<std::uint32_t>(source.kind);
    switch(source.kind) {
        case GdVal::Kind::Null:break;
        case GdVal::Kind::Bool:result.payload[0]=source.b?1:0;break;
        case GdVal::Kind::Int:std::memcpy(&result.payload[0],&source.i,8);break;
        case GdVal::Kind::Float:std::memcpy(&result.payload[0],&source.f,8);break;
        case GdVal::Kind::Vec2:
            std::memcpy(&result.payload[0],&source.v2.x,8);
            std::memcpy(&result.payload[1],&source.v2.y,8);break;
        case GdVal::Kind::Obj:result.identity=identity(source.obj);break;
        case GdVal::Kind::Arr:
            if(source.arr)result.payload[0]=source.arr->len;
            else state.status|=schema::invalid_shape;
            break;
        case GdVal::Kind::Dict:
            if(source.dict)result.payload[0]=source.dict->len;
            else state.status|=schema::invalid_shape;
            break;
        default:state.status|=schema::unsupported_kind;result.flags=1;break;
    }
    return result;
}
inline Value null_value() noexcept { return value(GdVal::null()); }
inline void encoded_row(Identity owner,Field field,Value source,std::int32_t index,
                        std::int32_t subindex,Value key) {
    if(state.rows.size()>=1000000){state.status|=schema::capacity;return;}
    state.rows.push_back({state.phase,static_cast<std::uint32_t>(field),owner,index,subindex,key,source});
}
inline void row(Identity owner,Field field,const GdVal& source,std::int32_t index=-1,
                std::int32_t subindex=-1,const GdVal& key=GdVal::null()) {
    encoded_row(owner,field,value(source),index,subindex,value(key));
}
inline void array(Identity owner,Field field,const GdVal& source) {
    row(owner,field,source);
    if(source.kind!=GdVal::Kind::Arr||!source.arr) {state.status|=schema::invalid_shape;return;}
    for(std::uint32_t i=0;i<source.arr->len;++i)row(owner,field,source.arr->data[i],static_cast<std::int32_t>(i));
}
inline void color_arrays(Identity owner,Field field,const GdVal& source) {
    row(owner,field,source);
    if(source.kind!=GdVal::Kind::Dict||!source.dict){state.status|=schema::invalid_shape;return;}
    for(std::uint32_t i=0;i<source.dict->len;++i) {
        const auto& entry=source.dict->entries[i];
        if(entry.key.kind!=GdVal::Kind::Int||entry.key.i<0||entry.key.i>3)state.status|=schema::invalid_shape;
        row(owner,field,entry.val,static_cast<std::int32_t>(i),-1,entry.key);
        if(entry.val.kind!=GdVal::Kind::Arr||!entry.val.arr){state.status|=schema::invalid_shape;continue;}
        for(std::uint32_t j=0;j<entry.val.arr->len;++j)
            row(owner,field,entry.val.arr->data[j],static_cast<std::int32_t>(i),static_cast<std::int32_t>(j),entry.key);
    }
}
inline void current_affected_keys(Identity owner,const GdVal& source) {
    constexpr auto field=Field::ItemCurrentAffected;
    row(owner,field,source);
    if(source.kind!=GdVal::Kind::Dict||!source.dict){state.status|=schema::invalid_shape;return;}
    for(std::uint32_t i=0;i<source.dict->len;++i) {
        const auto& entry=source.dict->entries[i];
        if(entry.key.kind!=GdVal::Kind::Int||entry.key.i<0||entry.key.i>3)state.status|=schema::invalid_shape;
        if(entry.val.kind!=GdVal::Kind::Dict||!entry.val.dict){state.status|=schema::invalid_shape;continue;}
        // Explicit semantic projection of Source currentAffectedItems[color].keys().
        // Read active ordered keys directly;do not allocate/call Source keys().
        auto projected=value(entry.val);projected.kind=static_cast<std::uint32_t>(schema::Kind::Arr);
        encoded_row(owner,field,projected,static_cast<std::int32_t>(i),-1,value(entry.key));
        for(std::uint32_t j=0;j<entry.val.dict->len;++j)
            row(owner,field,entry.val.dict->entries[j].key,static_cast<std::int32_t>(i),static_cast<std::int32_t>(j),entry.key);
    }
}
inline GdVal stack_scalar(const GdVal& dictionary,std::int64_t key,bool power) noexcept {
    // Exact Int key lookup,with no hash,coercion,getter or FP calculation.
    if(dictionary.kind!=GdVal::Kind::Dict||!dictionary.dict) {
        state.status|=schema::invalid_shape;return GdVal::null();
    }
    for(std::uint32_t i=0;i<dictionary.dict->len;++i) {
        const auto& entry=dictionary.dict->entries[i];
        if(entry.key.kind!=GdVal::Kind::Int){state.status|=schema::invalid_shape;continue;}
        if(entry.key.i==key)return entry.val;
    }
    return GdVal::from_float(power?1.0:0.0);
}
inline void collect_buffs(Gd__gd_core__CoreCharacter* character,std::int32_t side) {
    const auto& table=character->f_buffs;
    if(table.kind!=GdVal::Kind::Dict||!table.dict||table.dict->len!=11) {
        state.status|=schema::invalid_shape;return;
    }
    bool seen[11]{};
    for(std::uint32_t i=0;i<table.dict->len;++i) {
        const auto& entry=table.dict->entries[i];
        if(entry.key.kind!=GdVal::Kind::Int||entry.key.i<100||entry.key.i>110||
            entry.val.kind!=GdVal::Kind::Obj||!entry.val.obj) {state.status|=schema::invalid_shape;continue;}
        const auto slot=static_cast<std::size_t>(entry.key.i-100);
        if(seen[slot])state.status|=schema::invalid_shape;
        seen[slot]=true;
        // Exact objects are constructed by CoreCharacter._init;ReplayBuffState
        // mutates their scalars,never installs foreign Buff objects.
        state.buffs.push_back({static_cast<Gd__gd_core__CoreBuff*>(entry.val.obj),
            schema::buff(side,static_cast<std::int32_t>(entry.key.i))});
    }
}
inline void capture_character(Gd__gd_core__CoreCharacter* source,std::int32_t side) {
    const auto owner=schema::character(side);
#define STATIC_ASSEMBLY_CHAR_ROW(name,member,candidate) row(owner,Field::name,source->f_##member);
    STATIC_ASSEMBLY_CHARACTER_FIELDS(STATIC_ASSEMBLY_CHAR_ROW)
#undef STATIC_ASSEMBLY_CHAR_ROW
    row(owner,Field::CharOpponent,source->f_opponent);
    row(owner,Field::CharInventory,source->f_inventory);
    row(owner,Field::CharInvulnerabilityItem,source->f_invulnerabilityItem);
    row(owner,Field::CharAutoRageItem,source->f_autoRageItem);
    const auto& table=source->f_buffs;row(owner,Field::BuffOrder,table);
    if(table.kind==GdVal::Kind::Dict&&table.dict)
        for(std::uint32_t i=0;i<table.dict->len;++i)
            row(owner,Field::BuffOrder,table.dict->entries[i].val,static_cast<std::int32_t>(i),-1,table.dict->entries[i].key);
}
inline void capture_buff(const BuffBinding& binding) {
    const auto owner=binding.identity;const auto* source=binding.object;
#define STATIC_ASSEMBLY_BUFF_ROW(name,member,candidate) row(owner,Field::name,source->f_##member);
    STATIC_ASSEMBLY_BUFF_FIELDS(STATIC_ASSEMBLY_BUFF_ROW)
#undef STATIC_ASSEMBLY_BUFF_ROW
    row(owner,Field::BuffCharacter,source->f_character);
    const auto& temporary=source->f_temporaryStacks;row(owner,Field::BuffTemporary,temporary);
    if(temporary.kind!=GdVal::Kind::Arr||!temporary.arr){state.status|=schema::invalid_shape;return;}
    for(std::uint32_t i=0;i<temporary.arr->len;++i) {
        const auto& object=temporary.arr->data[i];
        if(object.kind!=GdVal::Kind::Obj||!object.obj){state.status|=schema::invalid_shape;continue;}
        const auto* entry=static_cast<Gd__gd_core__CoreBuff__INNER__TemporaryStacks*>(object.obj);
        row(owner,Field::BuffTemporaryAmount,entry->f_amount,static_cast<std::int32_t>(i));
        row(owner,Field::BuffTemporaryTimeout,entry->f_timeout,static_cast<std::int32_t>(i));
        row(owner,Field::BuffTemporaryItem,entry->f_item,static_cast<std::int32_t>(i));
    }
}
#include "assembly_bag_socket_null_guard.inc"
inline void capture_item(const Binding& binding) {
    const auto owner=binding.identity;const auto* source=binding.object;
#define STATIC_ASSEMBLY_ITEM_ROW(name,member,candidate) row(owner,Field::name,source->f_##member);
    STATIC_ASSEMBLY_ITEM_FIELDS(STATIC_ASSEMBLY_ITEM_ROW)
#undef STATIC_ASSEMBLY_ITEM_ROW
    row(owner,Field::ItemDescriptor,source->f_descriptor);
    row(owner,Field::ItemCharacter,source->f_character_);
    row(owner,Field::ItemInventory,source->f_inventory);
    const auto socket=binding.gem?static_cast<const Gd__gd_core_items__Gems__Gem*>(source)->f_socket:GdVal::null();
    row(owner,Field::ItemGemHost,socket);
    array(owner,Field::ItemGems,source->f_gems);
    array(owner,Field::ItemOccupied,source->f_occupiedCells);
    array(owner,Field::ItemCollision,source->f_collisionCells);
    color_arrays(owner,Field::ItemAffectedCells,source->f_affectedCellsCache);
    current_affected_keys(owner,source->f_currentAffectedItems);
    color_arrays(owner,Field::ItemCachedAffected,source->f_cachedAffectedItems);
    if(binding.bag) {
        const auto* bag=static_cast<const Gd__gd_core_items__Bag*>(source);
        if(bag_socket_null_inside_allowed(binding,*source,*bag,state.phase))
            row(owner,Field::ItemBagInside,bag->f_cachedInsideItems);
        else
            array(owner,Field::ItemBagInside,bag->f_cachedInsideItems);
        array(owner,Field::ItemBagAffectedInside,bag->f_cachedAffectedInsideItems);
    }
    for(std::int32_t type=100;type<=110;++type) {
        row(owner,Field::ItemBuffPower,stack_scalar(source->f_buffPowers,type,true),type);
        row(owner,Field::ItemBuffAmplification,stack_scalar(source->f_buffAmplificationChances,type,false),type);
    }
}
inline void capture(std::uint32_t phase,Gd__gd_core__CoreCharacter* player,
                    Gd__gd_core__CoreCharacter* opponent) noexcept {
    if(!state.enabled)return;
    PreserveMxcsr guard;
    if(phase<1||phase>3||!player||!opponent){state.status|=schema::invalid_shape;return;}
    const auto mask=1u<<(phase-1);
    if(state.phase_mask&mask){state.status|=schema::duplicate_phase;return;}
    state.phase=phase;state.phase_mask|=mask;
    state.characters[0]=player;state.characters[1]=opponent;
    try {
        state.buffs.clear();collect_buffs(player,0);collect_buffs(opponent,1);
        capture_character(player,0);capture_character(opponent,1);
        for(const auto& binding:state.buffs)capture_buff(binding);
        // Construction registration preserves player tops/gems then opponent
        // tops/gems,including constructed but unattached excess-slot gems.
        for(const auto& binding:state.items)capture_item(binding);
    } catch(...) {state.status|=schema::allocation_failure;}
}
inline std::int32_t copy(std::uint32_t index,Row* output,std::uint32_t bytes) noexcept {
    PreserveMxcsr guard;
    if(!output||bytes!=sizeof(Row)||index>=state.rows.size())return 0;
    std::memcpy(output,&state.rows[index],sizeof(Row));return 1;
}
} // namespace gd::assembly_oracle
