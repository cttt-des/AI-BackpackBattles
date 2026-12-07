#pragma once
#include "active_storage.hpp"
#include "../generator/typed_arrays.hpp"
#include <span>
#include <utility>

// Canonical Source Array headers,not copies attached to each derived field.
// Scope:Bag's two inside caches/getters/prepare only. Frozen shard_08.cpp
// 1397-1404 returns the nonempty cached header,otherwise a fresh grid query;
// 1464-1480 assigns that result before the captured-length/live-slot traversal.
// A null internal Ref denotes an unmaterialized initial EMPTY cache,not a
// Source Null result. It may only be observed as the original empty Array.
// The strict producer API returns real Arrays. The assigned-bit overloads
// below also model Source Null after prepare; both retain grid order/dedup.
namespace static_v1::item_array_cache {
struct BagSlot {arrays::ItemArray inside{},affected_inside{};};
static_assert(std::is_trivially_copyable_v<BagSlot>);

class Runtime {
    ActiveStorage<BagSlot> bags_;
public:
    // The owning workspace resets its Store before this actual-item prefix.
    // Source refs/captures never escape a battle;no hot epoch is introduced.
    bool reset(std::size_t actual_items) {return bags_.reset(actual_items);}
    std::size_t active_items() const noexcept {return bags_.size();}
    std::span<const BagSlot> slots() const noexcept {return bags_.span();}
    arrays::ItemArray inside(std::size_t owner) const noexcept {return bags_[owner].inside;}
    arrays::ItemArray affected_inside(std::size_t owner) const noexcept {return bags_[owner].affected_inside;}

    template<class FreshQuery> arrays::Result<arrays::ItemArray> get_inside(
            std::size_t owner,FreshQuery&& query) const {
        const auto cached=inside(owner);
        if(!cached.is_null()&&!arrays::empty(cached).value)return {arrays::Status::ok,cached};
        // A getter on an empty cache does NOT assign its fresh result to the
        // cache. Two such getters must therefore have different Array headers.
        auto result=std::forward<FreshQuery>(query)();
        if(result&&result.value.is_null())return {arrays::Status::null_result,{}};
        return result;
    }
    template<class FreshQuery> arrays::Result<arrays::ItemArray> prepare_inside(
            std::size_t owner,FreshQuery&& query) {
        auto result=get_inside(owner,std::forward<FreshQuery>(query));
        if(result)bags_[owner].inside=result.value;
        return result;
    }
    // Source-aware overloads distinguish the lazy initial EMPTY header from
    // the real Null published by Bag.prepare after an inventory-Null query.
    // The caller already owns the publication bit (Item.inside_cached); do
    // not add a second per-item state cell or alter the strict producer API.
    template<class FreshQuery> arrays::Result<arrays::ItemArray> get_inside(
            std::size_t owner,bool assigned,FreshQuery&& query) const {
        const auto cached=inside(owner);
        if(cached.is_null()&&assigned)return {arrays::Status::ok,{}};
        if(!cached.is_null()&&!arrays::empty(cached).value)return {arrays::Status::ok,cached};
        // Source Null.empty() is Null, whose truth is false. Therefore a
        // published Null took the return branch above; an initial empty or
        // non-null empty Array still queries without assigning its result.
        return std::forward<FreshQuery>(query)();
    }
    template<class FreshQuery> arrays::Result<arrays::ItemArray> prepare_inside(
            std::size_t owner,bool assigned,FreshQuery&& query) {
        auto result=get_inside(owner,assigned,std::forward<FreshQuery>(query));
        if(result)bags_[owner].inside=result.value;
        return result;
    }
    template<class EmptyArray> arrays::Result<arrays::ItemArray> prepare_affected_inside(
            std::size_t owner,EmptyArray&& make_empty) {
        auto& cached=bags_[owner].affected_inside;
        if(!cached.is_null())return {arrays::Status::ok,cached};
        auto result=std::forward<EmptyArray>(make_empty)();
        if(result&&result.value.is_null())return {arrays::Status::null_result,{}};
        if(result)cached=result.value;
        return result;
    }
    template<class FreshQuery> arrays::Result<arrays::ItemArray> get_affected_inside(
            std::size_t owner,bool placed,FreshQuery&& query) const {
        const auto cached=affected_inside(owner);
        // Source checks placement before examining even a nonempty cache.
        if(placed&&!cached.is_null()&&!arrays::empty(cached).value)return {arrays::Status::ok,cached};
        auto result=std::forward<FreshQuery>(query)(placed);
        if(result&&result.value.is_null())return {arrays::Status::null_result,{}};
        return result;
    }
    // Observer-only,non-owning live-prefix access with no callbacks during
    // observation. Business foreach uses arrays::Capture instead:holding this
    // span across a mutating callback would not implement Source live slots.
    std::span<const EntityId> observed_inside(std::size_t owner) const noexcept {
        const auto value=inside(owner);
        if(value.is_null())return {};
        return {value.node->slots.data(),value.node->length};
    }
    std::span<const EntityId> observed_affected_inside(std::size_t owner) const noexcept {
        const auto value=affected_inside(owner);
        if(value.is_null())return {};
        return {value.node->slots.data(),value.node->length};
    }
};
} // namespace static_v1::item_array_cache
