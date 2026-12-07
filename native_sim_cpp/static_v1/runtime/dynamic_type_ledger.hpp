#pragma once
#include "../generator/typed_arrays.hpp"
#include <cstddef>
#include <cstdint>
#include <limits>
#include <memory>
#include <new>
#include <span>
#include <stdexcept>
#include <type_traits>
#include <utility>
#include <vector>

// Canonical, sealed CoreItem.dynamicTypes storage, NOT a business wrapper.
// Source: versions/1.1.10/gen/shards/shard_00.cpp:3176-3210 and
// shard_07.cpp:1974-2000 (CoreUtil.dictAppend/dictErase); gd_rt.cpp:1112-1140.
// Frozen SHA256: shard_00 1861ed466b996863cb8bceff4b51b54002ff570adde15d750a15c1d3d4cb927b
//                shard_07 e04cd30a7943699b237e4146ea0a4d457243c2888e885c5ca05947dccb3cfff2
//                gd_rt    4b1ed4ea1fff8b3fd4d4d9d20fcb95ff7bf50f7ee5da2dfe422ed3aa86e76167
// Every type key owns an ORDERED grantor array. Append does not deduplicate;
// remove erases only the first equal grantor and deletes the key when empty.
// Erase/re-add appends the key at the end. Clear never emits a notification.
//
// Owner is an already-certified item-local slot, not a foreign EntityId API.
// Grantors are closed current-battle Item identities (or Source Null mapped
// to no_entity); the original instance-id is used ONLY for identity equality.
// No numeric instance-id observation, Character grantor, reflection or escaping
// dynamicTypes/grantor-Array alias is opened. No epoch/range scan is performed
// on those internal handles. Caller must reset(actual owners) before use.
//
// Sparse owner Node materialization elides unobserved empty Dict allocations:
// an untouched owner is a REAL SOURCE EMPTY ledger, NOT a Source Null Dict.
// No dictionary object-identity API is exposed. Owner Nodes remain stable
// through pool/entry growth and clear/last-remove. Observation spans expire at
// ANY mutation/reset; only keys() provides the independent Source snapshot.
//
// Lookup/removal are linear in actual keys/grants. Allocations occur only on
// actual owner/key/grant high-water growth; reset touches old materialized
// owners and newly introduced owner slots, never the unused retained tail.
// No descriptor/static-type rule, mask, RNG, FP operation, signal, callback,
// phase check or currentAffected/cache update belongs to this component.
namespace static_v1::dynamic_types {

enum class Status : std::uint8_t { ok, capacity, allocation_failure };
template<class T> struct Result {
    Status status=Status::ok;
    T value{}; // Failed payload is not a successful Source mutation/result.
    explicit constexpr operator bool() const noexcept { return status==Status::ok; }
};
struct Limits {
    std::size_t owners=std::numeric_limits<std::size_t>::max();
    std::uint32_t materialized_owners=std::numeric_limits<std::uint32_t>::max();
    std::uint32_t types_per_owner=std::numeric_limits<std::uint32_t>::max();
    std::uint32_t grants_per_type=std::numeric_limits<std::uint32_t>::max();
};
struct AddFacts {
    bool created_key=false,materialized_owner=false;
    std::uint32_t grant_count=0; // ==1 is the Source add notification predicate.
};
struct RemoveFacts {
    bool removed_grant=false,erased_key=false;
    std::uint32_t remaining_grants=0;
};
struct ClearFacts { std::uint32_t keys_removed=0; };
namespace detail {
struct TypeEntry {
    I64 key=0;
    std::vector<EntityId> grants; // initialized high-water cells
    std::uint32_t length=0;
};
static_assert(std::is_nothrow_move_constructible_v<TypeEntry>);
struct OwnerNode {
    std::size_t owner=0;
    std::vector<TypeEntry> entries;
    std::uint32_t length=0;
};
inline std::uint32_t index(const OwnerNode& node,I64 type) noexcept {
    for(std::uint32_t i=0;i<node.length;++i)if(node.entries[i].key==type)return i;
    return node.length;
}
} // namespace detail

// Cold observation only. Do not use this as a Source foreach/Array alias.
struct OwnerView {
    const detail::OwnerNode* node=nullptr;
    std::uint32_t size() const noexcept {return node?node->length:0;}
    const void* storage_identity() const noexcept {return node;}
    I64 key(std::size_t index) const noexcept {return node->entries[index].key;}
    std::span<const EntityId> grants(std::size_t index) const noexcept {
        const auto& entry=node->entries[index];return {entry.grants.data(),entry.length};
    }
};

class Runtime {
    // One-based pool index, zero = this owner's unmaterialized empty ledger.
    std::vector<std::uint32_t> owner_slots_;
    std::vector<std::unique_ptr<detail::OwnerNode>> nodes_;
    std::size_t active_=0;
    Limits limits_;
    detail::OwnerNode* node(std::size_t owner) noexcept {
        const auto slot=owner_slots_[owner];return slot?nodes_[slot-1].get():nullptr;
    }
    const detail::OwnerNode* node(std::size_t owner) const noexcept {
        const auto slot=owner_slots_[owner];return slot?nodes_[slot-1].get():nullptr;
    }
public:
    explicit Runtime(Limits limits={}) noexcept:limits_(limits){}
    Runtime(const Runtime&)=delete;Runtime& operator=(const Runtime&)=delete;
    Runtime(Runtime&&)=delete;Runtime& operator=(Runtime&&)=delete;

    Status reset(std::size_t actual_owners) noexcept {
        if(actual_owners>limits_.owners)return Status::capacity;
        try {
            // Do the only throwing work BEFORE expiring old live state. Fresh
            // slots are zeroed only on growth; old untouched slots stay zero.
            if(actual_owners>owner_slots_.size())owner_slots_.resize(actual_owners,0);
        } catch(const std::bad_alloc&) {return Status::allocation_failure;}
          catch(const std::length_error&) {return Status::capacity;}
        for(std::size_t n=0;n<active_;++n) {
            auto& old=*nodes_[n];
            owner_slots_[old.owner]=0; // BEFORE shrinking: includes old high owners.
            old.length=0;
        }
        owner_slots_.resize(actual_owners);
        active_=0;
        return Status::ok;
    }
    std::size_t owner_count() const noexcept {return owner_slots_.size();}
    std::size_t materialized_owners() const noexcept {return active_;}
    std::size_t retained_nodes() const noexcept {return nodes_.size();}
    OwnerView observe(std::size_t owner) const noexcept {return {node(owner)};}
    std::uint32_t key_count(std::size_t owner) const noexcept {return observe(owner).size();}
    bool has_type(std::size_t owner,I64 type) const noexcept {
        const auto* current=node(owner);return current&&detail::index(*current,type)<current->length;
    }
    std::uint32_t grant_count(std::size_t owner,I64 type) const noexcept {
        const auto* current=node(owner);if(!current)return 0;
        const auto key=detail::index(*current,type);
        return key<current->length?current->entries[key].length:0;
    }
    bool has_grant(std::size_t owner,I64 type,EntityId grantor) const noexcept {
        const auto* current=node(owner);if(!current)return false;
        const auto key=detail::index(*current,type);if(key==current->length)return false;
        const auto& entry=current->entries[key];
        for(std::uint32_t i=0;i<entry.length;++i)if(entry.grants[i]==grantor)return true;
        return false;
    }
    Result<AddFacts> add(std::size_t owner,I64 type,EntityId grantor) noexcept {
        auto* current=node(owner);const bool fresh=current==nullptr;
        if(fresh&&(active_>=limits_.materialized_owners||limits_.types_per_owner==0))
            return {Status::capacity,{}};
        if(limits_.grants_per_type==0)return {Status::capacity,{}};
        try {
            if(fresh) {
                if(active_==nodes_.size())nodes_.push_back(std::make_unique<detail::OwnerNode>());
                current=nodes_[active_].get(); // Not yet published as owner state.
            }
            const auto key=detail::index(*current,type);
            const bool created=key==current->length;
            if(created) {
                if(current->length==limits_.types_per_owner)return {Status::capacity,{}};
                if(current->entries.size()<=key)current->entries.resize(std::size_t(key)+1);
                auto& entry=current->entries[key];
                if(entry.grants.empty())entry.grants.resize(1);
                entry.grants[0]=grantor;entry.key=type;entry.length=1;
                ++current->length; // No throwing work after logical publication.
            } else {
                auto& entry=current->entries[key];
                if(entry.length==limits_.grants_per_type)return {Status::capacity,{}};
                if(entry.grants.size()<=entry.length)entry.grants.resize(std::size_t(entry.length)+1);
                entry.grants[entry.length]=grantor;++entry.length;
            }
            if(fresh) {
                current->owner=owner;
                owner_slots_[owner]=static_cast<std::uint32_t>(++active_);
            }
            return {Status::ok,{created,fresh,current->entries[key].length}};
        } catch(const std::bad_alloc&) {return {Status::allocation_failure,{}};}
          catch(const std::length_error&) {return {Status::capacity,{}};}
        // Allocation failure may retain an UNUSED empty spare Node/entry.
        // No owner mapping,key or grant count is partially published.
    }
    Result<RemoveFacts> remove(std::size_t owner,I64 type,EntityId grantor) noexcept {
        auto* current=node(owner);if(!current)return {Status::ok,{}};
        const auto key=detail::index(*current,type);if(key==current->length)return {Status::ok,{}};
        auto& entry=current->entries[key];
        std::uint32_t found=0;
        while(found<entry.length&&entry.grants[found]!=grantor)++found;
        if(found==entry.length)return {Status::ok,{false,false,entry.length}};
        for(std::uint32_t i=found+1;i<entry.length;++i)entry.grants[i-1]=entry.grants[i];
        --entry.length; // Retain old initialized grantor tail,not a live value.
        if(entry.length)return {Status::ok,{true,false,entry.length}};
        // Moving vector headers is noexcept; no copy/allocation of grantors.
        for(std::uint32_t i=key+1;i<current->length;++i)
            std::swap(current->entries[i-1],current->entries[i]);
        --current->length;
        return {Status::ok,{true,true,0}};
    }
    Result<ClearFacts> clear(std::size_t owner) noexcept {
        auto* current=node(owner);const auto previous=current?current->length:0;
        if(current)current->length=0; // Keep canonical owner Node/identity.
        return {Status::ok,{previous}};
    }
    Result<arrays::IntArray> keys(std::size_t owner,arrays::Store<I64>& destination) const noexcept {
        auto result=destination.make_empty();
        if(!result)return {result.status==arrays::Status::allocation_failure?
            Status::allocation_failure:Status::capacity,{}};
        auto* output=result.value.node;
        const auto* current=node(owner);const auto count=current?current->length:0;
        try {
            if(output->slots.size()<count)output->slots.resize(count);
            for(std::uint32_t i=0;i<count;++i)output->slots[i]=current->entries[i].key;
            output->length=count;
            return {Status::ok,result.value};
        } catch(const std::bad_alloc&) {return {Status::allocation_failure,{}};}
          catch(const std::length_error&) {return {Status::capacity,{}};}
        // Unpublished failed snapshot header remains charged until Array reset.
    }
};
} // namespace static_v1::dynamic_types
