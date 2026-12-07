#pragma once
#include "../runtime/types.hpp"
#include <cstddef>
#include <type_traits>

namespace static_v1 {
// Pure class receiver marker only;the compiler must prove the Source class
// identity before lowering a static call. This tag is not a dynamic object.
struct CoreConstClassRef {};

// Only bound producers return the three nonempty constexpr enum lists below.
// Source Array identity/mutation/index/reflection are not operations of this
// type. A copied view always refers to static storage,never an initializer_list.
struct I64EnumView {
    const I64* values=nullptr;
    std::size_t count=0;
    constexpr I64 size() const noexcept {return static_cast<I64>(count);}
    constexpr bool empty() const noexcept {return count==0;}
    constexpr I64 operator[](std::size_t index) const noexcept {return values[index];}
};
namespace scalar_views {
inline constexpr I64 kBuffs[]={101,102,103,104,105,106,107};
inline constexpr I64 kDebuffs[]={108,109,110};
inline constexpr I64 kStacks[]={100,101,102,103,104,105,106,107,108,109,110};
constexpr I64EnumView buffs() noexcept {return {kBuffs,7};}
constexpr I64EnumView debuffs() noexcept {return {kDebuffs,3};}
constexpr I64EnumView stacks() noexcept {return {kStacks,11};}
static_assert(buffs().size()==7&&debuffs().size()==3&&stacks().size()==11);
static_assert(buffs()[0]==101&&buffs()[6]==107&&stacks()[0]==100&&stacks()[10]==110);
} // namespace scalar_views
static_assert(std::is_trivially_copyable_v<I64EnumView>);
static_assert(std::is_trivially_copyable_v<CoreConstClassRef>);
} // namespace static_v1
