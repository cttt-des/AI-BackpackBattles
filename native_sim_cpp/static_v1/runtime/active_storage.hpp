#pragma once
#include <algorithm>
#include <cstddef>
#include <cstring>
#include <limits>
#include <memory>
#include <new>
#include <span>
#include <type_traits>
#include <utility>

namespace static_v1 {
// Workspace-owned, uninitialized spare capacity. Growing copies only the live
// prefix; each battle initializes only its actual objects. Indices stay stable
// through growth, while callers must not retain pointers across reserve().
template<class T> class ActiveStorage {
    static_assert(std::is_trivially_copyable_v<T> && std::is_trivially_destructible_v<T>);
    T* data_ = nullptr;
    std::size_t capacity_ = 0;
    std::size_t count_ = 0;
public:
    ActiveStorage() = default;
    ActiveStorage(const ActiveStorage&) = delete;
    ActiveStorage& operator=(const ActiveStorage&) = delete;
    ActiveStorage(ActiveStorage&& other) noexcept
        : data_(std::exchange(other.data_, nullptr)), capacity_(std::exchange(other.capacity_, 0)), count_(std::exchange(other.count_, 0)) {}
    ActiveStorage& operator=(ActiveStorage&& other) noexcept {
        if (this != &other) {
            release(); data_ = std::exchange(other.data_, nullptr);
            capacity_ = std::exchange(other.capacity_, 0); count_ = std::exchange(other.count_, 0);
        }
        return *this;
    }
    ~ActiveStorage() { release(); }
    void release() noexcept {
        ::operator delete(data_, std::align_val_t{alignof(T)});
        data_ = nullptr; capacity_ = count_ = 0;
    }
    bool reserve(std::size_t requested) {
        if (requested <= capacity_) return true;
        if (requested > std::numeric_limits<std::size_t>::max() / sizeof(T)) return false;
        auto* replacement = static_cast<T*>(::operator new(requested * sizeof(T), std::align_val_t{alignof(T)}));
        if (count_) std::memcpy(replacement, data_, count_ * sizeof(T));
        ::operator delete(data_, std::align_val_t{alignof(T)});
        data_ = replacement; capacity_ = requested;
        return true;
    }
    template<class Initialize> bool reset(std::size_t count, Initialize&& initialize) {
        if (!reserve(count)) return false;
        for (std::size_t i = 0; i < count; ++i) {
            std::construct_at(data_ + i);
            initialize(data_[i], i);
        }
        count_ = count;
        return true;
    }
    bool reset(std::size_t count) { return reset(count, [](T&, std::size_t) {}); }
    void clear() noexcept { count_ = 0; }
    T* data() noexcept { return data_; }
    const T* data() const noexcept { return data_; }
    std::size_t size() const noexcept { return count_; }
    std::size_t capacity() const noexcept { return capacity_; }
    T& operator[](std::size_t index) noexcept { return data_[index]; }
    const T& operator[](std::size_t index) const noexcept { return data_[index]; }
    std::span<T> span() noexcept { return {data_, count_}; }
    std::span<const T> span() const noexcept { return {data_, count_}; }
};

// Separate owner-aware storage. Unlike ActiveStorage this NEVER byte-copies
// T objects. T supplies a noexcept reuse reset so nested list capacity survives
// battles. constructed_ includes retained inactive objects; count_ is only the
// current active prefix. New spare storage has no live T objects.
template<class T> class OwnedActiveStorage {
    static_assert(std::is_nothrow_default_constructible_v<T> &&
                  std::is_nothrow_move_constructible_v<T> &&
                  std::is_nothrow_destructible_v<T>);
    static_assert(noexcept(std::declval<T&>().reset_for_reuse()));
    T* data_=nullptr;
    std::size_t capacity_=0,count_=0,constructed_=0;
public:
    OwnedActiveStorage() noexcept=default;
    OwnedActiveStorage(const OwnedActiveStorage&)=delete;
    OwnedActiveStorage& operator=(const OwnedActiveStorage&)=delete;
    OwnedActiveStorage(OwnedActiveStorage&& other) noexcept
        :data_(std::exchange(other.data_,nullptr)),capacity_(std::exchange(other.capacity_,0)),
         count_(std::exchange(other.count_,0)),constructed_(std::exchange(other.constructed_,0)) {}
    OwnedActiveStorage& operator=(OwnedActiveStorage&& other) noexcept {
        if(this!=&other) {
            release();data_=std::exchange(other.data_,nullptr);
            capacity_=std::exchange(other.capacity_,0);count_=std::exchange(other.count_,0);
            constructed_=std::exchange(other.constructed_,0);
        }
        return *this;
    }
    ~OwnedActiveStorage(){release();}
    void release() noexcept {
        while(constructed_)std::destroy_at(data_+--constructed_);
        ::operator delete(data_,std::align_val_t{alignof(T)});
        data_=nullptr;capacity_=count_=0;
    }
    bool reserve(std::size_t requested) noexcept {
        if(requested<=capacity_)return true;
        if(requested>std::numeric_limits<std::size_t>::max()/sizeof(T))return false;
        auto* replacement=static_cast<T*>(::operator new(requested*sizeof(T),
            std::align_val_t{alignof(T)},std::nothrow));
        if(!replacement)return false;
        // Move only active objects. Inactive retained objects are destroyed,
        // NOT silently marked as constructed in the replacement allocation.
        for(std::size_t i=0;i<count_;++i)std::construct_at(replacement+i,std::move(data_[i]));
        const auto live=count_;
        while(constructed_)std::destroy_at(data_+--constructed_);
        ::operator delete(data_,std::align_val_t{alignof(T)});
        data_=replacement;capacity_=requested;constructed_=live;
        return true;
    }
    template<class Initialize>
    bool reset(std::size_t count,Initialize&& initialize)
        noexcept(noexcept(initialize(std::declval<T&>(),std::size_t{}))) {
        if(!reserve(count))return false;
        for(std::size_t i=0;i<count;++i) {
            if(i<constructed_)data_[i].reset_for_reuse();
            else {std::construct_at(data_+i);++constructed_;}
            initialize(data_[i],i);
        }
        count_=count;return true;
    }
    bool reset(std::size_t count) noexcept {
        return reset(count,[](T&,std::size_t) noexcept {});
    }
    bool prepare_for_overwrite(std::size_t count) noexcept {
        if(!reserve(count))return false;
        for(std::size_t i=constructed_;i<count;++i) {
            std::construct_at(data_+i);++constructed_;
        }
        count_=count;return true;
    }
    void clear() noexcept {count_=0;}
    T* data() noexcept{return data_;}
    const T* data() const noexcept{return data_;}
    std::size_t size() const noexcept{return count_;}
    std::size_t capacity() const noexcept{return capacity_;}
    std::size_t constructed_size() const noexcept{return constructed_;}
    T& operator[](std::size_t index) noexcept{return data_[index];}
    const T& operator[](std::size_t index) const noexcept{return data_[index];}
    std::span<T> span() noexcept{return {data_,count_};}
    std::span<const T> span() const noexcept{return {data_,count_};}
};

template<bool Enabled, class Storage> struct ModeStorage {};
template<class Storage> struct ModeStorage<true, Storage> { Storage visual; };
} // namespace static_v1
