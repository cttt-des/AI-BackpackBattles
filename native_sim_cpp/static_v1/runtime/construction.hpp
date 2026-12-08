// Ported common source: frozen stage0/construction.hpp; new layout/rule admission is separately gated.
#pragma once
#include "lifecycle.hpp"
#include "item_rules.hpp"
#include "visual_runtime.hpp"
#include "geometry_runtime.hpp"
#include <cstdint>

namespace static_v1::kernel {
using battle::EntityId;
template<class Visuals = visual::Runtime>
struct ConstructionBase {
    battle::BattleState& s;
    item_rules::RuleState* rules;
    Visuals& visuals;
    bool valid = true;
    item_rules::Error rule_error{};
    EntityId failed_entity = battle::kNoEntity;
    bool retain_visual_rng = true;
    bool visual_rng_enabled() const { return retain_visual_rng; }

    item_rules::Kind kind(EntityId id) const { return static_cast<item_rules::Kind>(s.item(id).item_id); }
    item_rules::RuleState& rule(EntityId id) { return rules[id - 2]; }
    double p(EntityId id, unsigned index) const {
        if (index >= 10) return 0.0;
        return s.meta(id).p[index]; // getP is raw; getP_m separately applies the base-name group.
    }
    int owner_type(EntityId id) const { return s.item(id).owner_type; }
    int char_side(EntityId id) const { return id < 2 ? id : s.item(id).side; }
    void fail(item_rules::Error error, EntityId id) {
        if (valid) { valid = false; rule_error = error; failed_entity = id; }
    }
    void create_item_timer(EntityId id, item_rules::Callback callback) {
        auto& i = s.item(id);
        if (i.timer_count >= battle::kMaxTimers) { fail(item_rules::Error::IdentityCapacity, id); return; }
        i.timers[i.timer_count++] = {-1.0, 1.0, false, false, true, id, static_cast<std::uint16_t>(callback)};
    }
    void recalculate_stamina_later(int side) { s.characters[side].stamina_update_queued = true; }
    bool can_affect(EntityId source,EntityId target,std::uint8_t color) const {
        return battle::can_affect(s,source,target,color);
    }
    bool can_apply_inside(EntityId bag,EntityId target) const { return battle::can_apply_inside(s,bag,target); }
    void item_added(EntityId source,EntityId target) {
        if(s.meta(target).is_bag)return; // Only this legacy base body returns.
        auto& observer=s.item(source);bool added[4]{};
        for(std::uint8_t color=0;color<4;++color)
            if(!observer.affected[color].contains(target)&&can_affect(source,target,color))
                added[color]=geometry::intersects(geometry::cached_points(s,source,color),s.sides[observer.side],s.item(target).occupied);
        for(std::uint8_t color=0;color<4;++color)if(added[color]) {
            if(!observer.affected[color].push_unique(target)){fail(item_rules::Error::IdentityCapacity,source);return;}
            (void)affected_added(s,source,target,color);
        }
    }
    void crafted_effects(EntityId,std::span<const abi::PackedEffect>) {} // No admitted anchor kind owns this method.
    void gem_attached(EntityId,std::uint8_t,EntityId) {} // Sapphire inherits base setGem tail.
    battle::Result ready(battle::BattleState&, EntityId id) {
        if (retain_visual_rng && visuals.accept_item_flicker(s, id) != visual::Status::ok)
            return battle::item_failure(s, battle::Error::HookRejected, battle::Phase::Ready, id);
        item_rules::ready(*this, id);
        return valid ? battle::success(battle::Phase::Ready)
                     : battle::item_failure(s, battle::Error::HookRejected, battle::Phase::Ready, id);
    }
    battle::Result added(battle::BattleState&, EntityId id) {
        item_rules::added_to_inventory(*this, id);
        return valid ? battle::success(battle::Phase::Placement)
                     : battle::item_failure(s, battle::Error::HookRejected, battle::Phase::Placement, id);
    }
    battle::Result affected_added(battle::BattleState&, EntityId source, EntityId, std::uint8_t) {
        // Every selected subclass inherits the empty onAffectedItemAdded hook;
        // class-specific setup and all real affected lists still execute.
        return item_rules::known(kind(source)) ? battle::success(battle::Phase::Placement)
            : battle::item_failure(s, battle::Error::UnknownItem, battle::Phase::Placement, source);
    }
};
using Construction = ConstructionBase<visual::Runtime>;
}
