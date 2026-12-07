#pragma once
#include "typed_arrays.hpp"
#include <type_traits>

namespace static_v1 {
// A narrow result of IntArray random selection. No numeric conversion,truth,
// ordering,arithmetic,field union or generic dynamic-value API is supplied.
struct I64Choice {
    I64 value=0;
    bool present=false;
    static constexpr I64Choice some(I64 value) noexcept {return {value,true};}
    static constexpr I64Choice none() noexcept {return {};}
};
namespace i64_choice {
constexpr bool equal(I64Choice choice,I64 value) noexcept {
    return choice.present&&choice.value==value;
}
constexpr bool equal(I64 value,I64Choice choice) noexcept {return equal(choice,value);}
inline I64Choice at(arrays::IntArray values,I64 index) noexcept {
    // arrays::at has exactly ok/null_result here;Null payload is not an I64.
    const auto result=arrays::at(values,index);
    return result?I64Choice::some(result.value):I64Choice::none();
}
inline arrays::Status erase(arrays::IntArray values,I64Choice choice) noexcept {
    // IntArray contains only true I64 elements. Source erase(Null) cannot
    // match Int0 (or any other Int);present values use the shared first erase.
    return choice.present?arrays::erase_first(values,choice.value):arrays::Status::ok;
}
} // namespace i64_choice
static_assert(std::is_trivially_copyable_v<I64Choice>);
static_assert(!std::is_convertible_v<I64Choice,I64> && !std::is_convertible_v<I64Choice,bool>);
} // namespace static_v1
