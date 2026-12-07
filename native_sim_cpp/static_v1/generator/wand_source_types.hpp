#pragma once
#include "../runtime/types.hpp"
#include "scalar_views.hpp"
#include "nullable_i64.hpp"
#include <type_traits>

namespace static_v1::wand_source {
// Only the original three Int-valued ready Dictionary. Source starts Null;
// this physical backing is unobservable until the complete ready publication.
struct Buffs { I64 mana=0,lucky=0,regeneration=0; };
inline constexpr I64 ordered_keys[]={105,101,102};
constexpr I64EnumView keys() noexcept {return {ordered_keys,3};}
constexpr I64Choice at(Buffs value,I64Choice key) noexcept {
    // True Null and missing Int keys stay absent,never an Int0 amount.
    if(!key.present)return I64Choice::none();
    switch(key.value) {
    case 105:return I64Choice::some(value.mana);
    case 101:return I64Choice::some(value.lucky);
    case 102:return I64Choice::some(value.regeneration);
    }
    return I64Choice::none();
}
static_assert(sizeof(Buffs)==3*sizeof(I64));
static_assert(std::is_trivially_copyable_v<Buffs> && std::is_standard_layout_v<Buffs>);
} // namespace static_v1::wand_source
