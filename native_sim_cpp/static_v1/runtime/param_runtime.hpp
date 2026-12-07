#pragma once
#include "active_storage.hpp"
#include "input_view.hpp"
#include "../catalog/catalog.hpp"
#include <vector>

namespace static_v1::parameters {
// CoreItem.getParamModified / modifyParam / modifyParam_add, shard_00:2725-2747.
// Readonly parameter values stay in catalog. Only the actual kind-local groups
// of constructed entities have mutable storage; no 201-slot array per entity.
struct Modifier { F64 add=0.0, mult=1.0; };
struct EntityRange { std::size_t offset=0; catalog::ItemKind kind=catalog::ItemKind::None; };
class Runtime {
    struct ExtraModifier { EntityId entity; catalog::ParamGroup group; Modifier value; };
    ActiveStorage<EntityRange> entities_;
    ActiveStorage<Modifier> modifiers_;
    std::vector<ExtraModifier> extra_;
public:
    void clear() {entities_.clear();modifiers_.clear();extra_.clear();}
    template<class Sides> void reset(const Sides& sides,std::size_t entity_count) {
        entities_.reset(entity_count);
        std::size_t entity=0,total=0;
        const auto add=[&](std::int32_t id) {
            const auto kind=static_cast<catalog::ItemKind>(id);
            entities_[entity++]={total,kind};
            total+=catalog::item_meta(kind).param_group_count;
        };
        for(const auto& side:sides)for(const auto& item:side.input.items) {
            if(item.storage)continue;
            add(item.item_id);
            for(std::int32_t slot=0;slot<item.n_gems;++slot)
                if(item.gems[slot]>=0)add(item.gems[slot]);
        }
        modifiers_.reset(total);
        extra_.clear();
    }
    template<catalog::ParamKey P> F64 modified(EntityId self) const {
        const auto& entity=entities_[self-2];
        const F64 base=catalog::param<P>(entity.kind);
        const auto slot=catalog::param_modifier_slot(entity.kind,P);
        // Missing paramBases[name] is the null dictionary key. The accepted
        // typed group API cannot write that key, so its defaults remain 0/1.
        if(slot==catalog::kNoParamSlot)return (base+0.0)*1.0;
        const auto& modifier=modifiers_[entity.offset+slot];
        return (base+modifier.add)*modifier.mult;
    }
    template<catalog::ParamKey P> F64 modified_from_base(EntityId self,F64 base) const {
        // getParamModified receives an already evaluated baseVal. Only the
        // live parameter group's modifiers are read here;do not reload raw P.
        const auto& entity=entities_[self-2];
        const auto slot=catalog::param_modifier_slot(entity.kind,P);
        if(slot==catalog::kNoParamSlot)return (base+0.0)*1.0;
        const auto& modifier=modifiers_[entity.offset+slot];
        return (base+modifier.add)*modifier.mult;
    }
    template<catalog::ParamGroup G,bool Add> void change(EntityId self,F64 amount) {
        const auto& entity=entities_[self-2];
        const auto slot=catalog::param_group_slot(entity.kind,G);
        // Even absent groups must retain writes: each subsequent addition uses
        // its previous rounded result and can change FP exception state. The
        // sparse tail stores only keys actually written, never all 201 groups.
        Modifier* target=nullptr;
        if(slot==catalog::kNoParamSlot) {
            for(auto& extra:extra_)if(extra.entity==self&&extra.group==G) {target=&extra.value;break;}
            if(!target) {extra_.push_back({self,G,{}});target=&extra_.back().value;}
        } else target=&modifiers_[entity.offset+slot];
        auto& modifier=*target;
        if constexpr(Add)modifier.add=modifier.add+amount;
        else modifier.mult=modifier.mult+amount;
    }
    std::size_t entity_count() const { return entities_.size(); }
    std::size_t modifier_count() const { return modifiers_.size(); }
    std::size_t extra_modifier_count() const { return extra_.size(); }
};
} // namespace static_v1::parameters
