#pragma once
#include "typed_arrays.hpp"
#include <cstddef>
#include <cstdint>
#include <limits>
#include <memory>
#include <new>
#include <stdexcept>
#include <type_traits>
#include <vector>

// Sealed flat dictionaries for Item->Item,I64->F64,Item->I64,Item->Bool
// and the private Rope Context Item->F64 ledger. The five internal families
// share storage algorithms without value-tag coercion. Item->F64 has no
// generic Source dictionary binding.
// No compiler/Host
// binding, item admission, dictionary equality or arbitrary key coercion is
// provided here. EntityId=no_entity is a LEGAL object-Null key/value.
//
// Frozen versions/1.1.10/gd_rt.cpp SHA256:
// 4b1ed4ea1fff8b3fd4d4d9d20fcb95ff7bf50f7ee5da2dfe422ed3aa86e76167
// GdDict::get/set:1065-1110; erase:1112-1129; clear:1131-1134;
// keys:1136-1140; gd_iter_seq_slow:797-799; Dict dispatch:1781-1800.
// Existing-key set replaces only its value. Erase shifts the ordered prefix;
// clear shortens it. keys()/foreach own a NEW Array of key values, not a view
// of live Dict entries. Source erase returns Bool true even for an absent key.
// The source also has hash fast paths: this small-family implementation uses
// linear lookup (O(n)), ordered erase (O(n)) and fresh O(n) key snapshots. No
// performance equivalence/improvement is asserted by this component.
namespace static_v1::dicts {

template<class K,class V> concept Family =
    (std::is_same_v<K,EntityId> && std::is_same_v<V,EntityId>) ||
    (std::is_same_v<K,I64> && std::is_same_v<V,F64>) ||
    (std::is_same_v<K,EntityId> && std::is_same_v<V,I64>) ||
    (std::is_same_v<K,EntityId> && std::is_same_v<V,bool>) ||
    (std::is_same_v<K,EntityId> && std::is_same_v<V,F64>);

enum class Status : std::uint8_t { ok, null_result, missing_key, allocation_failure, capacity };
template<class T> struct Result {
    Status status=Status::ok;
    T value{}; // A failed result's payload is NEVER a source-language value.
    explicit constexpr operator bool() const noexcept { return status==Status::ok; }
};

struct Limits {
    std::size_t nodes=std::numeric_limits<std::size_t>::max();
    std::uint32_t entries_per_node=std::numeric_limits<std::uint32_t>::max();
};

namespace detail {
template<class K,class V> requires Family<K,V> struct Entry { K key{}; V value{}; };
template<class K,class V> requires Family<K,V> struct Node {
    // Initialized high-water storage. No Entry pointer/reference is exposed
    // across insertions/callbacks; Ref points to the stable header instead.
    std::vector<Entry<K,V>> slots;
    std::uint32_t length=0;
    std::uint32_t entry_limit=std::numeric_limits<std::uint32_t>::max();
};
template<class K,class V> requires Family<K,V>
std::uint32_t index(const Node<K,V>& node,K key) noexcept {
    for(std::uint32_t i=0;i<node.length;++i)if(node.slots[i].key==key)return i;
    return node.length;
}
} // namespace detail

template<class K,class V> requires Family<K,V> struct Ref {
    detail::Node<K,V>* node=nullptr;
    constexpr bool is_null() const noexcept { return node==nullptr; }
    // Internal storage identity, not a source Dict content-equality binding.
    constexpr bool same_storage(Ref other) const noexcept { return node==other.node; }
};
using ItemDict=Ref<EntityId,EntityId>;
using FloatDict=Ref<I64,F64>;
using ItemIndexDict=Ref<EntityId,I64>;
using ItemBoolDict=Ref<EntityId,bool>;
using ItemFloatDict=Ref<EntityId,F64>;
static_assert(std::is_trivially_copyable_v<ItemDict> && std::is_standard_layout_v<ItemDict>);
static_assert(std::is_trivially_copyable_v<FloatDict> && sizeof(FloatDict)==sizeof(void*));
static_assert(std::is_trivially_copyable_v<ItemIndexDict> && std::is_standard_layout_v<ItemIndexDict>);
static_assert(std::is_trivially_copyable_v<ItemBoolDict> && sizeof(ItemBoolDict)==sizeof(void*));
static_assert(std::is_trivially_copyable_v<ItemFloatDict> && sizeof(ItemFloatDict)==sizeof(void*));

template<class K,class V> requires Family<K,V> class Store {
    std::vector<std::unique_ptr<detail::Node<K,V>>> nodes_;
    std::size_t active_=0;
    Limits limits_;
public:
    explicit Store(Limits limits={}) noexcept:limits_(limits){}
    Store(const Store&)=delete;
    Store& operator=(const Store&)=delete;
    Store(Store&&)=delete;
    Store& operator=(Store&&)=delete;
    // All refs expire at battle reset. This is an integration lifetime
    // obligation, not a hot generation/foreign-handle validation scheme.
    void reset() noexcept {
        for(std::size_t n=0;n<active_;++n)nodes_[n]->length=0;
        active_=0;
    }
    std::size_t active_dicts() const noexcept { return active_; }
    std::size_t retained_headers() const noexcept { return nodes_.size(); }
    Result<Ref<K,V>> make_empty() noexcept {
        if(active_>=limits_.nodes)return {Status::capacity,{}};
        try {
            if(active_==nodes_.size())nodes_.push_back(std::make_unique<detail::Node<K,V>>());
            auto* node=nodes_[active_].get();
            node->length=0;
            node->entry_limit=limits_.entries_per_node;
            ++active_;
            return {Status::ok,{node}};
        } catch(const std::bad_alloc&) { return {Status::allocation_failure,{}}; }
          catch(const std::length_error&) { return {Status::capacity,{}}; }
    }
};
using ItemStore=Store<EntityId,EntityId>;
using FloatStore=Store<I64,F64>;
using ItemIndexStore=Store<EntityId,I64>;
using ItemBoolStore=Store<EntityId,bool>;
using ItemFloatStore=Store<EntityId,F64>;

template<class K,class V> requires Family<K,V>
Status set(Ref<K,V> dict,K key,V value) noexcept {
    // ANF/caller has already evaluated key and value. Null void mutation only
    // suppresses the method body. Copying V performs no numeric arithmetic.
    if(dict.is_null())return Status::ok;
    auto& node=*dict.node;
    const auto found=detail::index(node,key);
    if(found<node.length) { node.slots[found].value=value;return Status::ok; }
    if(node.length==node.entry_limit)return Status::capacity;
    const auto next=std::size_t(node.length)+1;
    try {
        if(node.slots.size()<next)node.slots.resize(next);
        node.slots[node.length]={key,value};
        ++node.length; // Publish only after successful allocation and copy.
        return Status::ok;
    } catch(const std::bad_alloc&) { return Status::allocation_failure; }
      catch(const std::length_error&) { return Status::capacity; }
}

// Checked lookup preserves absence separately from a stored object Null. A
// missing F64 NEVER succeeds with 0.0. Callers must check the status before
// reading value; numeric Null arithmetic is outside this component's domain.
template<class K,class V> requires Family<K,V>
Result<V> lookup(Ref<K,V> dict,K key) noexcept {
    if(dict.is_null())return {Status::null_result,{}};
    const auto& node=*dict.node;
    const auto found=detail::index(node,key);
    if(found==node.length)return {Status::missing_key,{}};
    return {Status::ok,node.slots[found].value};
}
// Dict.get(key,default) uses default only on a REAL Dict missing the key. Null
// receiver produces source Null, not the default; fixed V reports that here.
template<class K,class V> requires Family<K,V>
Result<V> get_or(Ref<K,V> dict,K key,V default_value) noexcept {
    auto result=lookup(dict,key);
    if(result.status==Status::missing_key)return {Status::ok,default_value};
    return result;
}
// Item Null is representable without losing numeric type information. This
// source .get(key)/index projection is distinct from checked lookup/contains.
inline Result<EntityId> get_item(ItemDict dict,EntityId key) noexcept {
    const auto result=lookup(dict,key);
    if(result.status==Status::missing_key||result.status==Status::null_result)
        return {Status::ok,no_entity};
    return result;
}
template<class K,class V> requires Family<K,V>
Result<bool> contains(Ref<K,V> dict,K key) noexcept {
    if(dict.is_null())return {Status::null_result,false};
    return {Status::ok,detail::index(*dict.node,key)<dict.node->length};
}
template<class K,class V> requires Family<K,V>
Result<I64> size(Ref<K,V> dict) noexcept {
    if(dict.is_null())return {Status::null_result,0};
    return {Status::ok,I64{dict.node->length}};
}
template<class K,class V> requires Family<K,V>
Result<bool> empty(Ref<K,V> dict) noexcept {
    if(dict.is_null())return {Status::null_result,false};
    return {Status::ok,dict.node->length==0};
}
template<class K,class V> requires Family<K,V>
Result<bool> erase(Ref<K,V> dict,K key) noexcept {
    if(dict.is_null())return {Status::null_result,false};
    auto& node=*dict.node;
    const auto found=detail::index(node,key);
    if(found<node.length) {
        for(std::uint32_t n=found+1;n<node.length;++n)node.slots[n-1]=node.slots[n];
        --node.length; // Retain initialized tail, as the frozen memmove does.
    }
    return {Status::ok,true}; // Actual Dict method returns true even if absent.
}
template<class K,class V> requires Family<K,V>
Status clear(Ref<K,V> dict) noexcept {
    if(!dict.is_null())dict.node->length=0;
    return Status::ok;
}

template<class K,class V> requires Family<K,V>
Result<arrays::Ref<K>> keys(Ref<K,V> dict,arrays::Store<K>& destination) noexcept {
    // Null iteration is not opened here. A future gd_iter_seq(Null) projection
    // needs its own source binding; it must not make Null.size/get succeed.
    if(dict.is_null())return {Status::null_result,{}};
    auto made=destination.make_empty();
    if(!made)return {made.status==arrays::Status::allocation_failure?
        Status::allocation_failure:Status::capacity,{}};
    auto* snapshot=made.value.node;
    const auto& node=*dict.node;
    try {
        if(snapshot->slots.size()<node.length)snapshot->slots.resize(node.length);
        for(std::uint32_t n=0;n<node.length;++n)snapshot->slots[n]=node.slots[n].key;
        snapshot->length=node.length;
        return {Status::ok,made.value};
    } catch(const std::bad_alloc&) { return {Status::allocation_failure,{}}; }
      catch(const std::length_error&) { return {Status::capacity,{}}; }
    // A failed snapshot is not published. Its empty header can remain charged
    // to destination until reset; no partially copied Array escapes as success.
}

// No duplicate/deep copy, values()/items views, Dict equality, arbitrary mixed
// keys, nested Dict/Array values, strings, reflection, cross-battle refs or
// numeric-missing coercion. Adding a family needs a separate source contract.
} // namespace static_v1::dicts
