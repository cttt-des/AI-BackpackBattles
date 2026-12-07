#pragma once
// Frozen 3539 source domains only; no dynamic value, object pool or reflection.
#include "../runtime/event_runtime.hpp"
#include "../catalog/catalog.hpp"
#include <array>
#include <cstdint>
#include <type_traits>

namespace static_v1 {
using OriginRef = events::Origin;

// The names denote exact frozen source classes, not same-named compatibility
// classes in gd_core/. New class tests need an explicit source-bound extension.
enum class OriginClass : std::uint8_t {
    core_item, item, card, chess_piece, dragon_egg, dagger, goobert, core_character
};
inline constexpr std::uint8_t origin_class_bit(OriginClass cls) noexcept {
    return static_cast<std::uint8_t>(1u << static_cast<unsigned>(cls));
}

namespace origin_detail {
// Filled from the frozen catalog's C++ inheritance chains. ItemKind is the
// validated registry wire index; Source class checks do not compare strings.
inline constexpr auto item_class_masks = [] {
    std::array<std::uint8_t,catalog::kItemCount> result{};
    for (auto& mask:result)
        mask=origin_class_bit(OriginClass::core_item)|origin_class_bit(OriginClass::item);
    for(const auto kind:std::array<std::uint16_t,8>{0,125,227,239,373,461,462,508})
        result[kind]|=origin_class_bit(OriginClass::card);
    for(const auto kind:std::array<std::uint16_t,12>{40,41,42,43,44,45,502,503,504,505,506,507})
        result[kind]|=origin_class_bit(OriginClass::chess_piece);
    for(const auto kind:std::array<std::uint16_t,4>{3,152,378,381})
        result[kind]|=origin_class_bit(OriginClass::dragon_egg);
    for(const auto kind:std::array<std::uint16_t,7>{50,117,120,121,288,326,416})
        result[kind]|=origin_class_bit(OriginClass::dagger);
    for(const auto kind:std::array<std::uint16_t,20>{47,66,79,86,89,115,206,207,245,256,328,352,353,354,355,356,357,358,438,476})
        result[kind]|=origin_class_bit(OriginClass::goobert);
    return result;
}();
}

inline constexpr bool origin_is_null(OriginRef origin) noexcept {
    // Some common producers pass nullable Item to Origin::item without
    // canonicalizing the sentinel. That representation still means source Null.
    return origin.kind==events::OriginKind::none ||
        (origin.kind==events::OriginKind::entity && origin.entity==no_entity);
}
inline constexpr OriginRef origin_normalize(OriginRef origin) noexcept {
    return origin_is_null(origin)?OriginRef::none():origin;
}
inline constexpr bool origin_truth(OriginRef origin) noexcept {
    // Entity0 is the live player Character and is true, not integer zero.
    return (origin.kind==events::OriginKind::entity && origin.entity!=no_entity) ||
        (origin.kind==events::OriginKind::stack && origin.stack!=0);
}
inline constexpr bool origin_is_item(OriginRef origin) noexcept {
    return origin.kind==events::OriginKind::entity && origin.entity>=EntityId{2} && origin.entity!=no_entity;
}
inline constexpr bool origin_equal_entity(OriginRef origin,EntityId entity) noexcept {
    if(entity==no_entity)return origin_is_null(origin);
    return origin.kind==events::OriginKind::entity && origin.entity==entity;
}
inline constexpr bool origin_equal(OriginRef left,OriginRef right) noexcept {
    left=origin_normalize(left);right=origin_normalize(right);
    if(left.kind!=right.kind)return false;
    switch(left.kind) {
        case events::OriginKind::none:return true;
        case events::OriginKind::entity:return left.entity==right.entity;
        case events::OriginKind::stack:return left.stack==right.stack;
    }
    return false;
}
inline constexpr bool origin_item_kind_is(std::uint16_t kind,OriginClass cls) noexcept {
    // Trusted generated/packed item kind only, never a reflective caller index.
    return (origin_detail::item_class_masks[kind]&origin_class_bit(cls))!=0;
}
inline constexpr EntityId origin_as_item_assume_guard(OriginRef origin) noexcept {
    // The compiler must prove a dominating successful Item/subclass test of
    // this same immutable Origin value. This is deliberately NOT a Null cast.
    return origin.entity;
}

static_assert(catalog::kItemCount==519);
static_assert(std::is_trivially_copyable_v<OriginRef>);
static_assert(!origin_truth(OriginRef::none()));
static_assert(origin_truth(OriginRef::item(EntityId{0})));
static_assert(origin_truth(OriginRef::item(EntityId{1})));
static_assert(!origin_truth(OriginRef::buff(0)));
static_assert(!origin_truth(OriginRef::item(no_entity)));
static_assert(!origin_equal_entity(OriginRef::buff(0),no_entity));
static_assert(origin_equal_entity(OriginRef::none(),no_entity));
} // namespace static_v1
