#pragma once
#include "../runtime/types.hpp"
#include <vector>
#include <new>
#include <stdexcept>
#include <utility>

namespace static_v1::card_chain {
// Only exact Context.defer(Item,"startActivation",fresh[]) commands. Item
// identity is captured now;there is no reflected method or argument Array.
class Starts {
    std::vector<EntityId> pending_;
public:
    void reset() noexcept {pending_.clear();}
    std::size_t size() const noexcept {return pending_.size();}
    bool enqueue(EntityId target) noexcept {
        try {pending_.push_back(target);return true;}
        catch(const std::bad_alloc&) {return false;}
        catch(const std::length_error&) {return false;}
    }
    template<class Apply> void flush(Apply&& apply) {
        while(!pending_.empty()) {
            // Each recursive flush sees only new pending. The captured outer
            // batch remains owned and stable if a callback allocates/enqueues.
            std::vector<EntityId> batch;batch.swap(pending_);
            const auto count=batch.size();
            for(std::size_t n=0;n<count;++n)if(batch[n]!=no_entity)apply(batch[n]);
            if(pending_.empty()) {
                batch.clear();
                if(batch.capacity()>pending_.capacity())pending_.swap(batch);
            }
        }
    }
};
} // namespace static_v1::card_chain
