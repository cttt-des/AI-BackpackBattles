#pragma once
#include "../runtime/types.hpp"
#include <array>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <memory>
#include <new>
#include <span>
#include <stdexcept>
#include <type_traits>
#include <vector>

// Sealed MagicRing object/container representation, not a Variant facility.
// No Ring callback, RNG, stack dispatch, parameter lookup or leaf is here.
namespace static_v1::ring_effects {
enum class Status : std::uint8_t {
    ok, null_result, invalid_ref, key_domain, invalid_capture, allocation_failure, capacity
};
template<class T> struct Result {
    Status status=Status::ok;
    T value{}; // A failure payload is never a source value.
    explicit constexpr operator bool() const noexcept { return status==Status::ok; }
};
template<class T> concept ExactInt=std::is_same_v<std::remove_cvref_t<T>,I64>;

struct EffectRef {
    std::uint32_t id=std::numeric_limits<std::uint32_t>::max();
    constexpr bool is_null() const noexcept { return id==std::numeric_limits<std::uint32_t>::max(); }
    constexpr bool operator==(const EffectRef&) const noexcept=default;
};
struct Record { I64 stack=0; I64 trigger=0; };
static_assert(sizeof(EffectRef)==4 && sizeof(Record)==16);
static_assert(std::is_trivially_copyable_v<EffectRef> && std::is_standard_layout_v<EffectRef>);
static_assert(!std::is_convertible_v<EntityId,EffectRef> && !std::is_convertible_v<I64,EffectRef>);

struct Limits {
    std::size_t records=std::numeric_limits<std::uint32_t>::max();
    std::size_t arrays=std::numeric_limits<std::size_t>::max();
    std::size_t maps=std::numeric_limits<std::size_t>::max();
    std::uint32_t elements_per_array=std::numeric_limits<std::uint32_t>::max();
};
class EffectStore {
    std::vector<Record> records_;
    std::size_t active_=0;
    Limits limits_;
public:
    explicit EffectStore(Limits limits={}) noexcept:limits_(limits){}
    EffectStore(const EffectStore&)=delete;
    EffectStore& operator=(const EffectStore&)=delete;
    // IDs survive vector growth. No Record pointer/reference crosses a call.
    // All old IDs expire at reset; they are NOT external/foreign handles.
    void reset() noexcept { active_=0; }
    std::size_t active_records() const noexcept { return active_; }
    std::size_t retained_records() const noexcept { return records_.size(); }
    Result<EffectRef> make() noexcept {
        if(active_>=limits_.records || active_>=std::numeric_limits<std::uint32_t>::max())
            return {Status::capacity,{}};
        try {
            if(active_==records_.size())records_.push_back({});
            else records_[active_]={};
            return {Status::ok,EffectRef{static_cast<std::uint32_t>(active_++)}};
        } catch(const std::bad_alloc&) { return {Status::allocation_failure,{}}; }
          catch(const std::length_error&) { return {Status::capacity,{}}; }
    }
    Result<I64> stack(EffectRef ref) const noexcept {
        if(ref.is_null())return {Status::null_result,0};
        if(ref.id>=active_)return {Status::invalid_ref,0};
        return {Status::ok,records_[ref.id].stack};
    }
    Result<I64> trigger(EffectRef ref) const noexcept {
        if(ref.is_null())return {Status::null_result,0};
        if(ref.id>=active_)return {Status::invalid_ref,0};
        return {Status::ok,records_[ref.id].trigger};
    }
    template<ExactInt T> Status set_stack(EffectRef ref,T value) noexcept {
        if(ref.is_null())return Status::ok;
        if(ref.id>=active_)return Status::invalid_ref;
        records_[ref.id].stack=value;return Status::ok;
    }
    template<ExactInt T> Status set_trigger(EffectRef ref,T value) noexcept {
        if(ref.is_null())return Status::ok;
        if(ref.id>=active_)return Status::invalid_ref;
        records_[ref.id].trigger=value;return Status::ok;
    }
};

namespace detail {
struct ArrayNode {
    // Initialized high-water cells; clear/remove never destroy the old tail.
    std::vector<EffectRef> slots;
    std::uint32_t length=0;
    std::uint32_t limit=std::numeric_limits<std::uint32_t>::max();
};
}
struct EffectArray {
    detail::ArrayNode* node=nullptr;
    constexpr bool is_null() const noexcept { return node==nullptr; }
    constexpr bool same_storage(EffectArray other) const noexcept { return node==other.node; }
};
static_assert(sizeof(EffectArray)==sizeof(void*) && std::is_trivially_copyable_v<EffectArray>);

class ArrayStore {
    std::vector<std::unique_ptr<detail::ArrayNode>> nodes_;
    std::size_t active_=0;
    Limits limits_;
public:
    explicit ArrayStore(Limits limits={}) noexcept:limits_(limits){}
    ArrayStore(const ArrayStore&)=delete;
    ArrayStore& operator=(const ArrayStore&)=delete;
    void reset() noexcept {
        for(std::size_t n=0;n<active_;++n)nodes_[n]->length=0;
        active_=0;
    }
    std::size_t active_arrays() const noexcept { return active_; }
    std::size_t retained_headers() const noexcept { return nodes_.size(); }
    Result<EffectArray> make_empty() noexcept {
        if(active_>=limits_.arrays)return {Status::capacity,{}};
        try {
            if(active_==nodes_.size())nodes_.push_back(std::make_unique<detail::ArrayNode>());
            auto* node=nodes_[active_++].get();node->length=0;node->limit=limits_.elements_per_array;
            return {Status::ok,{node}};
        } catch(const std::bad_alloc&) { return {Status::allocation_failure,{}}; }
          catch(const std::length_error&) { return {Status::capacity,{}}; }
    }
    Result<EffectArray> make(std::span<const EffectRef> values) noexcept {
        if(values.size()>limits_.elements_per_array)return {Status::capacity,{}};
        auto made=make_empty();if(!made)return made;
        try {
            auto& node=*made.value.node;
            if(node.slots.size()<values.size())node.slots.resize(values.size());
            for(std::size_t n=0;n<values.size();++n)node.slots[n]=values[n];
            node.length=static_cast<std::uint32_t>(values.size());return made;
        } catch(const std::bad_alloc&) { --active_;return {Status::allocation_failure,{}}; }
          catch(const std::length_error&) { --active_;return {Status::capacity,{}}; }
    }
    Result<EffectArray> duplicate(EffectArray source) noexcept {
        if(source.is_null())return {Status::ok,{}};
        return make({source.node->slots.data(),source.node->length});
    }
};
inline Status append(EffectArray array,EffectRef value) noexcept {
    // ANF evaluates receiver/value first; a Null void receiver skips only body.
    if(array.is_null())return Status::ok;
    auto& n=*array.node;if(n.length==n.limit)return Status::capacity;
    try {
        const auto next=std::size_t(n.length)+1;
        if(n.slots.size()<next)n.slots.resize(next);
        n.slots[n.length++]=value;return Status::ok;
    } catch(const std::bad_alloc&) { return Status::allocation_failure; }
      catch(const std::length_error&) { return Status::capacity; }
}
inline Status append_array(EffectArray target,EffectArray source) noexcept {
    if(target.is_null() || source.is_null())return Status::ok;
    auto& dst=*target.node;
    const auto old=dst.length, count=source.node->length;
    const std::uint64_t total=std::uint64_t(old)+count;
    if(total>dst.limit)return Status::capacity;
    try {
        if(dst.slots.size()<total)dst.slots.resize(static_cast<std::size_t>(total));
        // Header is stable even when source==target and resize reallocates.
        for(std::uint32_t k=0;k<count;++k)dst.slots[std::size_t(old)+k]=source.node->slots[k];
        dst.length=static_cast<std::uint32_t>(total);return Status::ok;
    } catch(const std::bad_alloc&) { return Status::allocation_failure; }
      catch(const std::length_error&) { return Status::capacity; }
}
inline Status clear(EffectArray array) noexcept {
    if(!array.is_null())array.node->length=0;
    return Status::ok;
}
template<ExactInt T> Status remove_at(EffectArray array,T index) noexcept {
    // Frozen Array.remove does NOT translate negative indices.
    if(array.is_null() || index<0 || std::uint64_t(index)>=array.node->length)return Status::ok;
    auto& n=*array.node;
    for(std::uint32_t k=static_cast<std::uint32_t>(index)+1;k<n.length;++k)n.slots[k-1]=n.slots[k];
    --n.length;return Status::ok;
}
template<ExactInt T> Result<EffectRef> at(EffectArray array,T index) noexcept {
    if(array.is_null())return {Status::ok,{}};
    const auto& n=*array.node;
    if(index<0)index+=static_cast<I64>(n.length);
    if(index<0 || std::uint64_t(index)>=n.length)return {Status::ok,{}};
    return {Status::ok,n.slots[static_cast<std::size_t>(index)]};
}
inline Result<I64> size(EffectArray array) noexcept {
    if(array.is_null())return {Status::null_result,0};
    return {Status::ok,static_cast<I64>(array.node->length)};
}
inline Result<bool> empty(EffectArray array) noexcept {
    if(array.is_null())return {Status::null_result,false};
    return {Status::ok,array.node->length==0};
}
inline Result<bool> contains(EffectArray array,EffectRef value) noexcept {
    // This is the array method, not generic gd_in(needle,Null).
    if(array.is_null())return {Status::null_result,false};
    for(std::uint32_t i=0;i<array.node->length;++i)if(array.node->slots[i]==value)return {Status::ok,true};
    return {Status::ok,false};
}
struct Capture { EffectArray array{}; std::uint32_t length=0; };
inline Result<Capture> capture(EffectArray array) noexcept {
    // Dedicated Source gd_iter_seq(Null) boundary, never Null.size/empty.
    return {Status::ok,{array,array.is_null()?0:array.node->length}};
}
inline EffectRef captured_at_assume_in_range(Capture capture,std::uint32_t index) noexcept {
    // Successful capture and index<captured.length are producer obligations.
    // Re-read header after callbacks; return a value, never a slot reference.
    return capture.array.node->slots[index];
}
inline Result<EffectRef> captured_at(Capture capture,std::uint32_t index) noexcept {
    if(capture.array.is_null() || index>=capture.length)return {Status::invalid_capture,{}};
    return {Status::ok,captured_at_assume_in_range(capture,index)};
}

namespace detail {
struct MapNode { std::array<EffectArray,4> buckets{}; std::uint8_t presence=0; };
}
struct EffectMap {
    detail::MapNode* node=nullptr;
    constexpr bool is_null() const noexcept { return node==nullptr; }
    constexpr bool same_storage(EffectMap other) const noexcept { return node==other.node; }
};
static_assert(sizeof(EffectMap)==sizeof(void*) && std::is_trivially_copyable_v<EffectMap>);
class MapStore {
    std::vector<std::unique_ptr<detail::MapNode>> nodes_;
    std::size_t active_=0;
    Limits limits_;
public:
    explicit MapStore(Limits limits={}) noexcept:limits_(limits){}
    MapStore(const MapStore&)=delete;
    MapStore& operator=(const MapStore&)=delete;
    void reset() noexcept {
        for(std::size_t n=0;n<active_;++n)*nodes_[n]={};
        active_=0;
    }
    std::size_t active_maps() const noexcept { return active_; }
    std::size_t retained_headers() const noexcept { return nodes_.size(); }
    Result<EffectMap> make_empty() noexcept {
        if(active_>=limits_.maps)return {Status::capacity,{}};
        try {
            if(active_==nodes_.size())nodes_.push_back(std::make_unique<detail::MapNode>());
            auto* node=nodes_[active_++].get();*node={};return {Status::ok,{node}};
        } catch(const std::bad_alloc&) { return {Status::allocation_failure,{}}; }
          catch(const std::length_error&) { return {Status::capacity,{}}; }
    }
};
template<ExactInt T> Result<bool> map_contains(EffectMap map,T key) noexcept {
    if(key<0 || key>3)return {Status::key_domain,false};
    // Exact Source `key in effectDict`: gd_in returns Boolfalse for Null.
    if(map.is_null())return {Status::ok,false};
    return {Status::ok,bool(map.node->presence & (1u<<unsigned(key)))};
}
template<ExactInt T> Result<EffectArray> map_get(EffectMap map,T key) noexcept {
    if(key<0 || key>3)return {Status::key_domain,{}};
    if(map.is_null() || !(map.node->presence & (1u<<unsigned(key))))return {Status::ok,{}};
    return {Status::ok,map.node->buckets[static_cast<std::size_t>(key)]};
}
template<ExactInt T> Status map_set(EffectMap map,T key,EffectArray bucket) noexcept {
    if(key<0 || key>3)return Status::key_domain;
    if(map.is_null())return Status::ok;
    map.node->buckets[static_cast<std::size_t>(key)]=bucket;
    map.node->presence|=static_cast<std::uint8_t>(1u<<unsigned(key));return Status::ok;
}
inline Status clear(EffectMap map) noexcept {
    // Drop map-owned references/keys, never clear any old bucket Array.
    if(!map.is_null())*map.node={};
    return Status::ok;
}
template<ExactInt T> Status dict_append(EffectMap map,T key,EffectRef value,ArrayStore& arrays) noexcept {
    const auto has=map_contains(map,key);if(!has)return has.status;
    if(has.value)return append(map_get(map,key).value,value);
    // Exact Util.dictAppend missing branch creates a fresh [value]. A Null
    // map still evaluates/allocates that RHS before the ignored index write.
    const auto made=arrays.make(std::span<const EffectRef>{&value,1});
    if(!made)return made.status;
    return map_set(map,key,made.value);
}
// No map equality/iteration/key snapshots, external IDs, tag coercion, nested
// arbitrary values, Array index-write binding, cross-battle refs or threads.
} // namespace static_v1::ring_effects
