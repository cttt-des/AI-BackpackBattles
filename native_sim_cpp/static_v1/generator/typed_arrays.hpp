#pragma once
#include "../runtime/types.hpp"
#include <cstddef>
#include <cstdint>
#include <limits>
#include <memory>
#include <new>
#include <span>
#include <stdexcept>
#include <type_traits>
#include <vector>

// Minimal flat arrays for the source-bound battle domain. This header is not
// currently a compiler/Host binding and does not certify any item admission.
// Frozen gd_rt.cpp (4b1ed4ea1fff8b3fd4d4d9d20fcb95ff7bf50f7ee5da2dfe422ed3aa86e76167):
// remove_at:899-902 shifts and shortens WITHOUT clearing the tail;clear:1733
// only sets len=0. Generated foreach captures len once,then reads current
// GdArr::data[index]. Consequently ordinary indexing and captured reads differ.
// pop_front:882-889 returns Null when empty,otherwise shifts the live prefix
// and also retains the initialized old tail. Only ItemArray exposes it here.
// duplicate:949 copies the live prefix;objects remain aliases. The only element
// types here are flat EntityId and I64,so there are no nested deep-copy rules.
// Annotated Array without an initializer is NOT a Null array:the actual frozen
// PotionBelt init_fields (shard14:4129) and ManaOrb (shard00:10600) call
// GdArr::create directly. Their lifecycle must call Store::make_empty.
namespace static_v1::arrays {

template<class T> struct ElementExtension : std::false_type {};
template<class T> concept Element = std::is_same_v<T,EntityId> || std::is_same_v<T,I64> || ElementExtension<T>::value;
enum class Status : std::uint8_t { ok, null_result, allocation_failure, capacity, invalid_capture };

template<class T> struct Result {
    Status status = Status::ok;
    T value{};
    explicit constexpr operator bool() const noexcept { return status==Status::ok; }
};

namespace detail {
template<Element T> struct Node {
    // slots.size() is initialized high-water storage,not source Array.len.
    // Keeping these trivial cells alive avoids C++ reads beyond vector.size().
    std::vector<T> slots;
    std::uint32_t length=0;
};
} // namespace detail

template<Element T> struct Ref {
    // Internal sealed arena pointer,never an external/reflective handle API.
    // A copy aliases the same header. No ownership/refcount work per copy.
    detail::Node<T>* node=nullptr;
    constexpr bool is_null() const noexcept { return node==nullptr; }
    // Storage identity is useful for integration assertions. It is NOT GD
    // Array equality (which compares contents);no source == binding is opened.
    constexpr bool same_storage(Ref other) const noexcept { return node==other.node; }
};
using ItemArray=Ref<EntityId>;
using IntArray=Ref<I64>;
static_assert(std::is_trivially_copyable_v<ItemArray> && std::is_standard_layout_v<ItemArray>);
static_assert(std::is_trivially_copyable_v<IntArray> && sizeof(IntArray)==sizeof(void*));

template<Element T> class Store {
    std::vector<std::unique_ptr<detail::Node<T>>> nodes_;
    std::size_t active_=0;
public:
    Store()=default;
    Store(const Store&)=delete;
    Store& operator=(const Store&)=delete;
    Store(Store&&)=delete;
    Store& operator=(Store&&)=delete;
    // One Store per element family in the single-threaded battle workspace.
    // All old refs/captures become invalid at reset;producers/fields may not
    // escape the battle. This is a lifecycle obligation,not a hot epoch check.
    void reset() noexcept {
        for(std::size_t n=0;n<active_;++n)nodes_[n]->length=0;
        active_=0;
    }
    std::size_t active_arrays() const noexcept { return active_; }
    std::size_t retained_headers() const noexcept { return nodes_.size(); }

    Result<Ref<T>> make_empty() noexcept {
        try {
            if(active_==nodes_.size())nodes_.push_back(std::make_unique<detail::Node<T>>());
            auto* node=nodes_[active_].get();
            node->length=0;
            ++active_;
            return {Status::ok,Ref<T>{node}};
        } catch(const std::bad_alloc&) { return {Status::allocation_failure,{}}; }
          catch(const std::length_error&) { return {Status::capacity,{}}; }
    }
    Result<Ref<T>> make(std::span<const T> values) noexcept {
        if(values.size()>std::numeric_limits<std::uint32_t>::max())return {Status::capacity,{}};
        auto result=make_empty();
        if(!result)return result;
        auto* node=result.value.node;
        try {
            if(node->slots.size()<values.size())node->slots.resize(values.size());
            for(std::size_t n=0;n<values.size();++n)node->slots[n]=values[n];
            node->length=static_cast<std::uint32_t>(values.size());
            return result;
        } catch(const std::bad_alloc&) {
            --active_;return {Status::allocation_failure,{}};
        } catch(const std::length_error&) {
            --active_;return {Status::capacity,{}};
        }
    }
    Result<Ref<T>> duplicate(Ref<T> source) noexcept {
        // Null.duplicate() is still Null;it is not a newly allocated empty Array.
        if(source.is_null())return {Status::ok,{}};
        return make(std::span<const T>{source.node->slots.data(),source.node->length});
    }
};

template<Element T> Status append(Ref<T> array,T value) noexcept {
    // Argument expressions were already evaluated by the AST/caller. A Null
    // void receiver suppresses only the method body,never those expressions.
    if(array.is_null())return Status::ok;
    auto& node=*array.node;
    if(node.length==std::numeric_limits<std::uint32_t>::max())return Status::capacity;
    const auto next=std::size_t(node.length)+1;
    try {
        if(node.slots.size()<next)node.slots.resize(next);
        node.slots[node.length]=value;
        ++node.length;
        return Status::ok;
    } catch(const std::bad_alloc&) { return Status::allocation_failure; }
      catch(const std::length_error&) { return Status::capacity; }
}
template<Element T> Status clear(Ref<T> array) noexcept {
    if(!array.is_null())array.node->length=0;
    return Status::ok;
}
template<Element T> Status erase_first(Ref<T> array,T value) noexcept {
    if(array.is_null())return Status::ok;
    auto& node=*array.node;
    for(std::uint32_t n=0;n<node.length;++n)if(node.slots[n]==value) {
        for(std::uint32_t k=n+1;k<node.length;++k)node.slots[k-1]=node.slots[k];
        --node.length; // retain the old initialized tail cell
        break;
    }
    return Status::ok;
}
inline Result<EntityId> pop_front(ItemArray array) noexcept {
    // Object Null is already an exact typed identity. Both a Null receiver and
    // a real empty Array return it successfully,without changing any old slot.
    if(array.is_null()||array.node->length==0)return {Status::ok,no_entity};
    auto& node=*array.node;
    const EntityId first=node.slots[0];
    for(std::uint32_t n=1;n<node.length;++n)node.slots[n-1]=node.slots[n];
    --node.length; // Do not clear/pop_back slots:captured source loops read it.
    return {Status::ok,first};
}

inline Result<EntityId> pop_back(ItemArray array) noexcept {
    // Frozen gd_rt.cpp:891-895 returns the last initialized cell and only
    // decrements len. Old captures retain their bound and physical tail.
    if(array.is_null()||array.node->length==0)return {Status::ok,no_entity};
    auto& node=*array.node;
    return {Status::ok,node.slots[--node.length]};
}
template<Element T> Result<I64> size(Ref<T> array) noexcept {
    if(array.is_null())return {Status::null_result,0};
    return {Status::ok,static_cast<I64>(array.node->length)};
}
template<Element T> Result<bool> empty(Ref<T> array) noexcept {
    if(array.is_null())return {Status::null_result,false};
    return {Status::ok,array.node->length==0};
}
template<Element T> Result<bool> contains(Ref<T> array,T value) noexcept {
    if(array.is_null())return {Status::null_result,false};
    const auto& node=*array.node;
    for(std::uint32_t n=0;n<node.length;++n)if(node.slots[n]==value)return {Status::ok,true};
    return {Status::ok,false};
}
template<Element T> Result<T> missing_element() noexcept {
    // Object-element Null is already a typed identity;numeric Null has no I64
    // representation. A zero payload accompanying failure is never a result.
    if constexpr(std::is_same_v<T,EntityId>)return {Status::ok,no_entity};
    else return {Status::null_result,0};
}
template<Element T> Result<T> at(Ref<T> array,I64 index) noexcept {
    if(array.is_null())return missing_element<T>();
    const auto& node=*array.node;
    if(index<0)index+=static_cast<I64>(node.length);
    if(index<0||static_cast<std::uint64_t>(index)>=node.length)return missing_element<T>();
    return {Status::ok,node.slots[static_cast<std::size_t>(index)]};
}

template<Element T> struct Capture {
    Ref<T> array{};
    std::uint32_t length=0;
};
template<Element T> Result<Capture<T>> capture(Ref<T> array) noexcept {
    // Null iteration is not opened by this Array interface. A future compiler
    // gd_iter_seq(Null) projection needs its own exact source proof;do not make
    // Null.size/empty succeed merely to obtain a zero-length loop here.
    if(array.is_null())return {Status::null_result,{}};
    return {Status::ok,{array,array.node->length}};
}
template<Element T> T captured_at_assume_in_range(Capture<T> captured,std::uint32_t index) noexcept {
    // Producer:successful capture;loop condition:index<captured.length. Store
    // never shrinks slots during the battle. No duplicate validity/length scan.
    // Re-read through the stable header after append/reentrant reallocation.
    // Return a VALUE,never an element reference held across a callback.
    return captured.array.node->slots[index];
}
template<Element T> Result<T> captured_at(Capture<T> captured,std::uint32_t index) noexcept {
    if(captured.array.is_null())return {Status::null_result,{}};
    if(index>=captured.length)return {Status::invalid_capture,{}};
    return {Status::ok,captured_at_assume_in_range(captured,index)};
}

// Not provided:heterogeneous/nested arrays,Dict,string/reflection,arbitrary
// key coercions,index assignment,numeric-pop/pop_back/insert/sort/shuffle,deep container copies,
// timers/watch side effects,external handles,cross-battle refs or concurrency.
} // namespace static_v1::arrays
