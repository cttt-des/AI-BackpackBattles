#pragma once
#include "active_storage.hpp"
#include "../generator/typed_arrays.hpp"
#include <array>
#include <bit>
#include <span>
#include <utility>

// Source CoreItem.cachedAffectedItems is initially an EMPTY Dictionary.
// Frozen shard_00.cpp:1848-1861 publishes each color's fresh keys() Array in
// CoreConst order0,1,2,3. Repeated caching replaces one header at a time;old
// aliases stay alive. getAffectedItems:5102-5121 tests dictionary emptiness,
// not an individual Array's emptiness. A missing slot in a nonempty dict is
// Source Null;it must not call the geometry producer or invent an empty Array.
namespace static_v1::affected_array_cache {
struct Slot {
    std::array<arrays::ItemArray,4> colors{};
    std::uint8_t published=0;
};
static_assert(std::is_trivially_copyable_v<Slot>);
class Runtime {
    ActiveStorage<Slot> items_;
public:
    bool reset(std::size_t actual_items) {return items_.reset(actual_items);}
    std::size_t active_items() const noexcept {return items_.size();}
    std::span<const Slot> slots() const noexcept {return items_.span();}
    std::uint8_t mask(std::size_t owner) const noexcept {return items_[owner].published;}
    unsigned dictionary_size(std::size_t owner) const noexcept {return std::popcount(mask(owner));}
    bool has_color(std::size_t owner,unsigned color) const noexcept {return mask(owner)&(1u<<color);}
    arrays::ItemArray value(std::size_t owner,unsigned color) const noexcept {return items_[owner].colors[color];}
    template<class FreshQuery> arrays::Result<arrays::ItemArray> get(
            std::size_t owner,unsigned color,FreshQuery&& query) const {
        if(mask(owner))return {arrays::Status::ok,value(owner,color)};
        auto result=std::forward<FreshQuery>(query)();
        // Only the dict lookup above may be a successful Source Null result.
        if(result&&result.value.is_null())return {arrays::Status::null_result,{}};
        return result;
    }
    arrays::Status publish(std::size_t owner,unsigned color,arrays::Result<arrays::ItemArray> result) noexcept {
        if(!result)return result.status; // Earlier colors remain published.
        items_[owner].colors[color]=result.value;
        items_[owner].published|=static_cast<std::uint8_t>(1u<<color);
        return arrays::Status::ok;
    }
};

// Source foreach-only projection:gd_rt.hpp:409-412 passes Arrays through;
// gd_rt.cpp:797-820 maps Null via the final empty-Array fallback. It does not
// make Null.size()/empty() succeed. No body iteration can read this Null ref.
inline arrays::Capture<EntityId> source_item_capture(arrays::ItemArray value) noexcept {
    return {value,value.is_null()?0u:value.node->length};
}
} // namespace static_v1::affected_array_cache
