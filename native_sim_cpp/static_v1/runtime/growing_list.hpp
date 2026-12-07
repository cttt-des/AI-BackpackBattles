#pragma once
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <new>
#include <type_traits>
#include <utility>

namespace static_v1 {
// Owning initialized-prefix list. Spare storage is raw and never initialized;
// growth copies only count elements. Borrowed values pointers expire on reserve.
// All data members are public so embedded battle records stay standard-layout.
template<class T> struct GrowingList {
    static_assert(std::is_trivially_copyable_v<T> && std::is_trivially_destructible_v<T>);
    static constexpr std::size_t storage_alignment=std::max(alignof(T),alignof(std::max_align_t));
    T* values=nullptr;
    std::uint32_t count=0;
    std::size_t capacity_=0;

    GrowingList() noexcept=default;
    GrowingList(const GrowingList&)=delete;
    GrowingList& operator=(const GrowingList&)=delete;
    GrowingList(GrowingList&& other) noexcept
        :values(std::exchange(other.values,nullptr)),count(std::exchange(other.count,0)),
         capacity_(std::exchange(other.capacity_,0)) {}
    GrowingList& operator=(GrowingList&& other) noexcept {
        if(this!=&other) {
            release();values=std::exchange(other.values,nullptr);
            count=std::exchange(other.count,0);capacity_=std::exchange(other.capacity_,0);
        }
        return *this;
    }
    ~GrowingList(){release();}
    void release() noexcept {
        ::operator delete(values,std::align_val_t{storage_alignment});
        values=nullptr;count=0;capacity_=0;
    }
    std::size_t capacity() const noexcept{return capacity_;}
    bool reserve(std::size_t requested) noexcept {
        if(requested<=capacity_)return true;
        const auto limit=std::min<std::size_t>(std::numeric_limits<std::uint32_t>::max(),
            std::numeric_limits<std::size_t>::max()/sizeof(T));
        if(requested>limit)return false;
        auto* replacement=static_cast<T*>(::operator new(requested*sizeof(T),
            std::align_val_t{storage_alignment},std::nothrow));
        if(!replacement)return false;
        if(count)std::memcpy(replacement,values,std::size_t(count)*sizeof(T));
        ::operator delete(values,std::align_val_t{storage_alignment});
        values=replacement;capacity_=requested;return true;
    }
    void clear() noexcept{count=0;}
    bool copy_active_from(const GrowingList& other) noexcept {
        if(this==&other)return true;
        if(!reserve(other.count))return false;
        if(other.count)std::memcpy(values,other.values,std::size_t(other.count)*sizeof(T));
        count=other.count;return true;
    }
    std::size_t size() const noexcept{return count;}
    bool push(T value) noexcept {
        if(count==std::numeric_limits<std::uint32_t>::max())return false;
        if(std::size_t(count)==capacity_) {
            const auto limit=std::min<std::size_t>(std::numeric_limits<std::uint32_t>::max(),
                std::numeric_limits<std::size_t>::max()/sizeof(T));
            const auto grown=capacity_>limit/2?limit:std::min(limit,std::max<std::size_t>(8,capacity_*2));
            if(!reserve(std::max(std::size_t(count)+1,grown)))return false;
        }
        values[count++]=value;return true;
    }
    bool contains(T value) const noexcept {
        for(std::uint32_t i=0;i<count;++i)if(values[i]==value)return true;
        return false;
    }
    bool push_unique(T value) noexcept{return contains(value)||push(value);}
    T* begin() noexcept{return values;}
    T* end() noexcept{return count?values+count:values;}
    const T* begin() const noexcept{return values;}
    const T* end() const noexcept{return count?values+count:values;}
    T& operator[](std::size_t index) noexcept{return values[index];}
    const T& operator[](std::size_t index) const noexcept{return values[index];}
};
} // namespace static_v1
