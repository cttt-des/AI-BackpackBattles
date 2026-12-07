#pragma once
#include "descriptor_ref.hpp"
#include "typed_arrays.hpp"
#include <cstddef>
#include <cstdint>
#include <limits>
#include <type_traits>

// Minimal storage,not a general Array/Dictionary or item-admission binding.
// Array and Set have DISTINCT opaque logical handles;neither exposes IntArray.
// Their backing is the existing tested stable-header Array Store<I64>. A cell
// is an internal identity code (key<<1)|full,never a source numeric value.
// This reuses allocation/alias/reset machinery at a cost of 8 bytes per cell,
// rather than sizeof(DescriptorRef);no performance improvement is asserted.
namespace static_v1::descriptor_collections {
using Status=arrays::Status;
template<class T> using Result=arrays::Result<T>;
enum class Kind : std::uint8_t { Array, Set };
namespace detail { struct Access; }
class Store;

template<Kind K> class Ref {
    arrays::IntArray storage_{};
    explicit constexpr Ref(arrays::IntArray storage) noexcept:storage_(storage){}
    friend class Store;
    friend struct detail::Access;
public:
    constexpr Ref() noexcept=default; // actual source Null header,not []/{}
    constexpr bool is_null() const noexcept {return storage_.is_null();}
    constexpr bool same_storage(Ref other) const noexcept {return storage_.same_storage(other.storage_);}
};
using DescriptorArray=Ref<Kind::Array>;
using DescriptorSet=Ref<Kind::Set>;
static_assert(std::is_trivially_copyable_v<DescriptorArray> && std::is_standard_layout_v<DescriptorArray>);
static_assert(std::is_trivially_copyable_v<DescriptorSet> && std::is_standard_layout_v<DescriptorSet>);
static_assert(!std::is_convertible_v<DescriptorArray,DescriptorSet>);
static_assert(!std::is_convertible_v<DescriptorArray,arrays::IntArray>);

namespace detail {
// Producer domain:full keys are validated registered kinds;placeholder keys
// are literal-name tokens 0..65534 (including 519);canonical descriptor Null
// is {no_descriptor_key=65535,false}. Do not fold full/placeholder by key.
// This codec preserves ALL u16/bool bits without endorsing forged descriptors.
// It performs no floating-point work or repeated registry/range validation.
inline constexpr std::uint32_t max_code=(std::uint32_t{std::numeric_limits<std::uint16_t>::max()}<<1)|1u;
static_assert(no_descriptor_key==std::numeric_limits<std::uint16_t>::max());
static_assert(max_code==131071 && max_code<=std::uint64_t(std::numeric_limits<I64>::max()));
constexpr I64 encode(DescriptorRef value) noexcept {
    return static_cast<I64>((std::uint32_t{value.key}<<1)|std::uint32_t{value.full});
}
constexpr DescriptorRef decode(I64 code) noexcept {
    const auto bits=static_cast<std::uint32_t>(code); // sealed encode output
    return {static_cast<std::uint16_t>(bits>>1),(bits&1u)!=0};
}
struct Access {
    template<Kind K> static constexpr arrays::IntArray storage(Ref<K> value) noexcept {return value.storage_;}
};
// Internal readonly prefix inspection for order tests/integration. Not a
// Source Array index/Dict keys() binding,not a mutable element reference.
// Out-of-prefix failure is NOT decoded into a successful descriptor key0.
template<Kind K> Result<DescriptorRef> ordered_at(Ref<K> value,std::uint32_t index) noexcept {
    const auto raw=arrays::at(Access::storage(value),static_cast<I64>(index));
    if(!raw)return {raw.status,no_descriptor};
    return {Status::ok,decode(raw.value)};
}
} // namespace detail

template<Kind K> Result<I64> size(Ref<K> value) noexcept {
    return arrays::size(detail::Access::storage(value));
}
template<Kind K> Result<bool> has(Ref<K> value,DescriptorRef key) noexcept {
    return arrays::contains(detail::Access::storage(value),detail::encode(key));
}
// Null size/has have null_result,never successful 0/false. A separately proven
// Source `key in Null` Host projection may check is_null() and return false.
// No generic Source .has/size/truth/index/iteration/equality is opened here.

struct Limits {
    std::size_t nodes=std::numeric_limits<std::size_t>::max();
    std::uint32_t elements_per_node=std::numeric_limits<std::uint32_t>::max();
};

class Store {
    arrays::Store<I64> storage_;
    Limits limits_;
    template<Kind K> Result<Ref<K>> make() noexcept {
        if(storage_.active_arrays()>=limits_.nodes)return {Status::capacity,{}};
        const auto made=storage_.make_empty();
        if(!made)return {made.status,{}};
        return {Status::ok,Ref<K>{made.value}};
    }
    template<Kind K> Status append_new(Ref<K> target,DescriptorRef value) noexcept {
        // This is a construction primitive,not a Source Null void-call API.
        if(target.is_null())return Status::null_result;
        const auto raw=detail::Access::storage(target);
        if(raw.node->length>=limits_.elements_per_node)return Status::capacity;
        return arrays::append(raw,detail::encode(value));
    }
public:
    explicit Store(Limits limits={}) noexcept:limits_(limits){}
    Store(const Store&)=delete;
    Store& operator=(const Store&)=delete;
    Store(Store&&)=delete;
    Store& operator=(Store&&)=delete;

    Result<DescriptorArray> make_array() noexcept {return make<Kind::Array>();}
    Result<DescriptorSet> make_set() noexcept {return make<Kind::Set>();}
    Status append(DescriptorArray target,DescriptorRef value) noexcept {return append_new(target,value);}
    Status append(DescriptorSet target,DescriptorRef value) noexcept {
        if(target.is_null())return Status::null_result;
        const auto present=has(target,value);
        if(!present)return present.status;
        if(present.value)return Status::ok; // replacing true does not change first insertion order
        return append_new(target,value);
    }
    // All refs/aliases belong to this one single-threaded battle Store.
    // Reset invalidates EVERY old ref;it clears only the materialized active
    // header prefix and retains high-water slots. No per-capacity zeroing and
    // no old alias use across battles is allowed. Array/Set headers share this
    // prefix but stay distinct handles at every public interface.
    void reset() noexcept {storage_.reset();}
    std::size_t active_collections() const noexcept {return storage_.active_arrays();}
    std::size_t retained_headers() const noexcept {return storage_.retained_headers();}
};
// Whole-field assignment is ordinary Ref copying:make_* supplies a FRESH
// header,so assigning it does not overwrite prior aliases of the old header.
// No erase/clear/key snapshots/map values/general mutation API is provided.
} // namespace static_v1::descriptor_collections
