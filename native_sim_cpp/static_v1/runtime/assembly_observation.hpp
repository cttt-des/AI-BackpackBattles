#pragma once
// Candidate-side diagnostic projection. This is not in the normal include
// closure until its container/identity projection is integrated and verified.
#include "assembly_schema.hpp"
#include "core_runtime.hpp"
#include <cstring>
#include <vector>
#include <type_traits>
#include <bit>
#include <immintrin.h>

namespace static_v1::assembly::candidate {
inline Value null_value() {Value v{};v.identity=none();return v;}
template<class T> Value scalar(T value) {
    Value v=null_value();
    if constexpr(std::is_same_v<T,bool>) {
        v.kind=std::uint32_t(Kind::Bool);v.payload[0]=value?1:0;
    } else if constexpr(std::is_integral_v<T>) {
        v.kind=std::uint32_t(Kind::Int);const I64 word=value;
        std::memcpy(v.payload,&word,sizeof(word));
    } else {
        static_assert(std::is_same_v<T,F64>);
        v.kind=std::uint32_t(Kind::Float);std::memcpy(v.payload,&value,sizeof(value));
    }
    return v;
}
inline Value object(Identity identity) {
    Value v=null_value();
    if(identity.domain) {v.kind=std::uint32_t(Kind::Obj);v.identity=identity;}
    return v;
}
inline Value container(Kind kind,std::size_t count) {
    Value v=null_value();v.kind=std::uint32_t(kind);v.payload[0]=count;return v;
}
inline Value cell(battle::Cell cell) {
    Value value=null_value();value.kind=std::uint32_t(Kind::Vec2);
    const auto bits=[](std::int16_t coordinate)->std::uint64_t {
        if(!coordinate)return 0;
        const auto magnitude=std::uint64_t(coordinate<0?-std::int32_t(coordinate):coordinate);
        const auto highest=std::bit_width(magnitude)-1;
        return (std::uint64_t(coordinate<0)<<63)|(std::uint64_t(highest+1023)<<52)|
            ((magnitude<<(52-highest))&((std::uint64_t{1}<<52)-1));
    };
    // Packed int16 coordinates are exact doubles. Encode their bits with
    // integer instructions instead of introducing observer FP conversions.
    value.payload[0]=bits(cell.x);value.payload[1]=bits(cell.y);return value;
}
inline Value cell(CellF64 coordinate) {
    Value value=null_value();value.kind=std::uint32_t(Kind::Vec2);
    std::memcpy(&value.payload[0],&coordinate.x,sizeof(F64));
    std::memcpy(&value.payload[1],&coordinate.y,sizeof(F64));return value;
}
struct Writer {
    std::uint32_t phase=0,status=0;
    std::vector<Row> rows;
    std::vector<Identity> entities;
    void row(Field field,Identity owner,Value value,std::int32_t index=-1,
            std::int32_t subindex=-1,Value key=null_value()) {
        if(rows.size()>=1000000){status|=capacity;return;}
        rows.push_back({phase,std::uint32_t(field),owner,index,subindex,key,value});
    }
    Identity entity(EntityId id) {
        if(id==no_entity)return none();
        if(std::size_t(id)>=entities.size()) {status|=unknown_object;return none();}
        return entities[id];
    }
    void register_entities(const kernel::Runtime& h) {
        entities.clear();entities.push_back(character(0));entities.push_back(character(1));
        // Same constructor order as the wrapper,including unattachable extras.
        for(unsigned side=0;side<2;++side) {
            std::int32_t input_index=0;
            for(const auto& packed:h.s.sides[side].input.items) {
                if(!packed.storage) {
                    entities.push_back(item(side,input_index));
                    for(std::int32_t slot=0;slot<packed.n_gems;++slot)
                        if(packed.gems[slot]>=0)entities.push_back(item(side,input_index,slot));
                }
                ++input_index;
            }
        }
        if(entities.size()!=h.s.items.size()+2)status|=invalid_registration;
    }
    void character_fields(const kernel::Runtime& h,unsigned side) {
        const auto& value=h.s.characters[side];const auto owner=character(side);
#define STATIC_ASSEMBLY_CAPTURE(name,source,target) row(Field::name,owner,scalar(value.target));
        STATIC_ASSEMBLY_CHARACTER_FIELDS(STATIC_ASSEMBLY_CAPTURE)
#undef STATIC_ASSEMBLY_CAPTURE
        row(Field::CharOpponent,owner,object(entity(value.opponent)));
        row(Field::CharInventory,owner,object(inventory(side)));
        row(Field::CharInvulnerabilityItem,owner,object(entity(value.invulnerability_item)));
        row(Field::CharAutoRageItem,owner,object(entity(value.auto_rage_item)));
    }
    void item_fields(const kernel::Runtime& h,EntityId id) {
        const auto& value=h.s.item(id);const auto owner=entity(id);
#define STATIC_ASSEMBLY_CAPTURE(name,source,target) row(Field::name,owner,scalar(value.target));
        STATIC_ASSEMBLY_ITEM_FIELDS(STATIC_ASSEMBLY_CAPTURE)
#undef STATIC_ASSEMBLY_CAPTURE
        row(Field::ItemDescriptor,owner,object(value.descriptor_kind==no_descriptor_key?
            none():descriptor(value.descriptor_kind)));
        // Raw CoreItem.character_ is the setup-injected side,not virtual
        // Gem.character(),which may resolve through the host or player.
        row(Field::ItemCharacter,owner,object(character(value.side)));
        row(Field::ItemInventory,owner,object(value.placed?inventory(value.side):none()));
        // This field observes the declared Gem.socket property. A non-Gem
        // script may occupy a packed gem slot;its structural parent is not
        // the Source Gem subclass field and the reference projects Null.
        row(Field::ItemGemHost,owner,object(entity(h.s.meta(id).is_gem?value.host:no_entity)));
        row(Field::ItemGems,owner,container(Kind::Arr,value.socket_count));
        for(unsigned slot=0;slot<value.socket_count;++slot)
            row(Field::ItemGems,owner,object(entity(value.gems[slot])),slot);
        for(unsigned type=0;type<11;++type) {
            row(Field::ItemBuffPower,owner,scalar(value.buff_power[type]),100+type);
            row(Field::ItemBuffAmplification,owner,scalar(value.buff_amplification[type]),100+type);
        }
    }
    template<class List> void item_list(Field field,Identity owner,const List& items) {
        row(field,owner,container(Kind::Arr,items.count));
        for(std::uint32_t i=0;i<items.count;++i)row(field,owner,object(entity(items[i])),i);
    }
    void cells(const kernel::Runtime& h,Field field,Identity owner,unsigned side,battle::Span span) {
        row(field,owner,container(Kind::Arr,span.count));
        for(std::uint32_t i=0;i<span.count;++i)row(field,owner,cell(h.s.sides[side].cells[span.offset+i]),i);
    }
    void adjacency(const kernel::Runtime& h,EntityId id) {
        const auto& value=h.s.item(id);const auto owner=entity(id);
        cells(h,Field::ItemOccupied,owner,value.side,value.occupied);
        cells(h,Field::ItemCollision,owner,value.side,value.collision);
        for(const auto field:{Field::ItemAffectedCells,Field::ItemCurrentAffected,Field::ItemCachedAffected}) {
            if(field==Field::ItemCachedAffected&&h.generated_backend) {
                const auto& cache=h.generated_affected_arrays;
                row(field,owner,container(Kind::Dict,cache.dictionary_size(id-2)));
                std::int32_t index=0;
                for(unsigned color=0;color<4;++color)if(cache.has_color(id-2,color)) {
                    const auto key=scalar(I64(color));const auto array=cache.value(id-2,color);
                    if(array.is_null())row(field,owner,null_value(),index,-1,key);
                    else {
                        const auto count=array.node->length;
                        row(field,owner,container(Kind::Arr,count),index,-1,key);
                        for(std::uint32_t n=0;n<count;++n)
                            row(field,owner,object(entity(array.node->slots[n])),index,static_cast<std::int32_t>(n),key);
                    }
                    ++index;
                }
                continue;
            }
            const unsigned colors=field==Field::ItemAffectedCells?(value.placed?4:0):
                field==Field::ItemCachedAffected?(value.affected_cached?4:0):4;
            row(field,owner,container(Kind::Dict,colors));
            for(unsigned color=0;color<colors;++color) {
                const auto key=scalar(I64(color));
                const auto points=geometry::cached_points(h.s,id,static_cast<std::uint8_t>(color));
                const auto count=field==Field::ItemAffectedCells?points.count:value.affected[color].count;
                row(field,owner,container(Kind::Arr,count),color,-1,key);
                for(std::uint32_t n=0;n<count;++n) {
                    const auto element=field==Field::ItemAffectedCells?
                        cell(points[n]):
                        object(entity(value.affected[color][n]));
                    row(field,owner,element,color,n,key);
                }
            }
        }
        if(h.s.meta(id).is_bag) {
            if(h.generated_backend) {
                // Latent initial cache means the Source's declared empty
                // Array. After prepare,this is the very Node saved by fields
                // and returned by ordinary getItemsInside,not a stale list.
                const auto inside=h.generated_bag_arrays.observed_inside(id-2);
                const bool published_null=value.inside_cached&&h.generated_bag_arrays.inside(id-2).is_null();
                if(published_null) {
                    row(Field::ItemBagInside,owner,null_value());
                    // Only the Source Bag socket actor's post-prepare Null
                    // shape is opened. Initial lazy empty remains Arr0.
                    if(phase!=3||owner.domain!=static_cast<std::int32_t>(Domain::gem)||
                            owner.slot<0||value.placed)status|=invalid_shape;
                } else {
                    row(Field::ItemBagInside,owner,container(Kind::Arr,inside.size()));
                    for(std::size_t n=0;n<inside.size();++n)
                        row(Field::ItemBagInside,owner,object(entity(inside[n])),static_cast<std::int32_t>(n));
                }
                const auto affected=h.generated_bag_arrays.observed_affected_inside(id-2);
                row(Field::ItemBagAffectedInside,owner,container(Kind::Arr,affected.size()));
                for(std::size_t n=0;n<affected.size();++n)
                    row(Field::ItemBagAffectedInside,owner,object(entity(affected[n])),static_cast<std::int32_t>(n));
            } else {
                item_list(Field::ItemBagInside,owner,value.inside_items);
                item_list(Field::ItemBagAffectedInside,owner,value.affected_inside_items);
            }
        }
    }
    void buff_fields(const kernel::Runtime& h,unsigned side,unsigned type) {
        const auto& b=h.s.characters[side].buff[type-100];
        const auto& auxiliary=h.stacks.aux[side][type-100];
        const auto owner=buff(side,type);
        row(Field::BuffType,owner,scalar(I64(type)));
        row(Field::BuffCurrent,owner,scalar(b.amount));
        row(Field::BuffPermanent,owner,scalar(b.permanent_stacks));
        row(Field::BuffResistChance,owner,scalar(b.resist_chance_percent));
        row(Field::BuffResistStacks,owner,scalar(b.resist_stacks));
        row(Field::BuffReflectChance,owner,scalar(b.reflect_chance_percent));
        row(Field::BuffCleanseProtection,owner,scalar(b.cleanse_protection_chance_percent));
        row(Field::BuffMax,owner,scalar(b.max_stacks));
        row(Field::BuffNextTemporary,owner,scalar(auxiliary.next_timeout));
        row(Field::BuffTimerLeft,owner,scalar(b.timer.time_left));
        row(Field::BuffTimerActive,owner,scalar(b.timer.active));
        row(Field::BuffTimerWait,owner,scalar(b.timer.wait_time));
        row(Field::BuffTimerFirst,owner,scalar(b.timer_first_pass));
        row(Field::BuffTimerMember,owner,scalar(b.timer_member_epoch));
        row(Field::BuffCharacter,owner,object(character(side)));
        row(Field::BuffTemporary,owner,container(Kind::Arr,auxiliary.temporary.size()));
        for(std::size_t index=0;index<auxiliary.temporary.size();++index) {
            const auto& entry=auxiliary.temporary[index];
            row(Field::BuffTemporaryAmount,owner,scalar(entry.amount),index);
            row(Field::BuffTemporaryTimeout,owner,scalar(entry.timeout),index);
            row(Field::BuffTemporaryItem,owner,object(entity(entry.item)),index);
        }
    }
};
struct State {bool enabled=false;std::uint32_t phase_mask=0;Writer writer;};
#ifdef STATIC_V1_EXTERN_TEMPLATES
extern thread_local State state;
#else
inline thread_local State state;
#endif
inline void enable(bool on) noexcept {
    state.enabled=on;state.phase_mask=0;state.writer.status=0;state.writer.rows.clear();state.writer.entities.clear();
}
inline void begin_run() noexcept {
    if(state.enabled){state.phase_mask=0;state.writer.status=0;state.writer.rows.clear();state.writer.entities.clear();}
}
inline void capture(const kernel::Runtime& h,std::uint32_t phase) noexcept {
    if(!state.enabled)return;
    const auto before=_mm_getcsr();
    if(phase<1||phase>3){state.writer.status|=invalid_shape;return;}
    const auto bit=1u<<(phase-1);
    if(state.phase_mask&bit){state.writer.status|=duplicate_phase;return;}
    state.phase_mask|=bit;auto& writer=state.writer;writer.phase=phase;
    try {
        writer.register_entities(h);
        for(unsigned side=0;side<2;++side) {
            writer.character_fields(h,side);
            writer.row(Field::BuffOrder,character(side),container(Kind::Dict,11));
            for(unsigned type=100;type<=110;++type) {
                writer.row(Field::BuffOrder,character(side),object(buff(side,type)),type-100,-1,scalar(I64(type)));
                writer.buff_fields(h,side,type);
            }
        }
        for(std::size_t n=0;n<h.s.items.size();++n) {
            const auto id=static_cast<EntityId>(n+2);
            writer.item_fields(h,id);writer.adjacency(h,id);
        }
    } catch(...) {writer.status|=allocation_failure;}
    if(_mm_getcsr()!=before) {writer.status|=observer_changed_mxcsr;_mm_setcsr(before);}
}
inline std::int32_t copy(std::uint32_t index,Row* output,std::uint32_t bytes) noexcept {
    if(!output||bytes!=sizeof(Row)||index>=state.writer.rows.size())return 0;
    std::memcpy(output,&state.writer.rows[index],sizeof(Row));return 1;
}
} // namespace static_v1::assembly::candidate
