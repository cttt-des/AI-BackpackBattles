#pragma once
// CoreEventBus's synchronous live-array semantics, without dynamic values.
// Production references: versions/1.1.10/gen/shards/shard_12.cpp:554-573,
// 747-804; array erase shifts its suffix (gd_rt.cpp:897-907).
#include "types.hpp"
#include <cstddef>
#include <cstdint>
#include <limits>
#include <stdexcept>
#include <vector>

namespace static_v1 {

class EventBus {
    struct Connection { EntityId receiver; MethodId method; };
    struct List { std::vector<Connection> values; };
    struct Entry { std::uint64_t epoch = 0; std::size_t list = 0; };
    struct Registration { std::uint64_t epoch = 0; std::int32_t id = -1; };

    // Storage survives battles. Only a newly required prefix is constructed;
    // reset neither fills the dense index nor visits the retained list storage.
    std::vector<Entry> index_;
    std::vector<Registration> registrations_;
    std::vector<List> lists_;
    std::size_t entity_count_ = 0, signal_key_count_ = 0, list_count_ = 0;
    std::uint64_t connection_epoch_ = 0, battle_epoch_ = 0;
    std::int32_t signal_count_ = 0;

    bool configured(EntityId emitter, SignalKey key) const noexcept {
        return emitter < entity_count_ && key < signal_key_count_;
    }
    Entry& entry(EntityId emitter, SignalKey key) noexcept {
        return index_[std::size_t(emitter) * signal_key_count_ + key];
    }
    const Entry& entry(EntityId emitter, SignalKey key) const noexcept {
        return index_[std::size_t(emitter) * signal_key_count_ + key];
    }
    static void advance(std::uint64_t& epoch) {
        // Exhaustion is an explicit resource failure, never an epoch collision
        // or an unexpected full-capacity sweep. It cannot occur in the bounded
        // business execution domain.
        if (epoch == std::numeric_limits<std::uint64_t>::max())
            throw std::overflow_error("EventBus epoch exhausted");
        ++epoch;
    }

public:
    // Call only at the battle entrance, outside every active emit(). Entity IDs
    // are dense [0,entity_count); SignalKey is a generated, bounded key, NOT the
    // first-connect signalID. No listener/list handle survives a battle reset.
    bool reset(std::size_t entity_count, std::size_t signal_key_count) {
        constexpr auto key_limit = std::size_t(std::numeric_limits<SignalKey>::max()) + 1;
        if (entity_count > std::size_t(no_entity) || signal_key_count > key_limit ||
            (signal_key_count && entity_count > std::numeric_limits<std::size_t>::max() / signal_key_count))
            return false;
        const auto needed = entity_count * signal_key_count;
        if (index_.size() < needed) index_.resize(needed);
        if (registrations_.size() < signal_key_count) registrations_.resize(signal_key_count);
        advance(connection_epoch_);
        advance(battle_epoch_);
        entity_count_ = entity_count;
        signal_key_count_ = signal_key_count;
        list_count_ = 0;
        signal_count_ = 0;
        return true;
    }

    // Production internal entry:literal SignalKey and all entity/object-domain
    // slots are authenticated before execution. No per-connect domain recheck.
    bool connect(EntityId emitter, SignalKey key, EntityId receiver, MethodId method) {
        auto& registration = registrations_[key];
        if (registration.epoch != battle_epoch_) {
            registration = {battle_epoch_, signal_count_++};
        }
        auto& mapping = entry(emitter, key);
        if (mapping.epoch != connection_epoch_) {
            const auto id = list_count_;
            if (id == lists_.size()) lists_.emplace_back();
            else lists_[id].values.clear();
            ++list_count_;
            mapping = {connection_epoch_, id};
        }
        // No duplicate suppression: every source connect creates a fresh pair.
        lists_[mapping.list].values.push_back({receiver, method});
        return true;
    }

    // Explicit cold/diagnostic entry for callers that intentionally supply
    // foreign IDs. Production never calls this and has no checked fallback.
    bool connect_checked(EntityId emitter, SignalKey key, EntityId receiver, MethodId method) {
        if (!configured(emitter, key) || receiver >= entity_count_) return false;
        return connect(emitter, key, receiver, method);
    }

    void disconnect_all() {
        // Production clears only the connections dictionary. Both the signalID
        // registry and any arrays captured by active emit loops remain alive.
        advance(connection_epoch_);
    }

    // Production CoreEventBus exposes disconnectAll only. These two typed
    // mutation helpers model its publicly reachable listener Array's operations,
    // not an invented production disconnect method. disconnect erases the FIRST
    // matching pair; remove_at reproduces GdArr::remove_at, including invalid-index
    // no-op and suffix movement. They address the CURRENT mapping, as a fresh
    // connections[emissionID] lookup would, never an old captured array.
    bool disconnect(EntityId emitter, SignalKey key, EntityId receiver, MethodId method) {
        if (!configured(emitter, key)) return false;
        const auto mapping = entry(emitter, key);
        if (mapping.epoch != connection_epoch_) return false;
        auto& values = lists_[mapping.list].values;
        for (std::size_t i = 0; i < values.size(); ++i) {
            if (values[i].receiver == receiver && values[i].method == method) {
                values.erase(values.begin() + static_cast<std::ptrdiff_t>(i));
                return true;
            }
        }
        return false;
    }
    void remove_at(EntityId emitter, SignalKey key, std::int64_t index) {
        if (!configured(emitter, key) || index < 0) return;
        const auto mapping = entry(emitter, key);
        if (mapping.epoch != connection_epoch_) return;
        auto& values = lists_[mapping.list].values;
        if (static_cast<std::uint64_t>(index) >= values.size()) return;
        values.erase(values.begin() + static_cast<std::ptrdiff_t>(index));
    }

    std::int32_t signal_id(SignalKey key) const noexcept {
        if (key >= signal_key_count_ || registrations_[key].epoch != battle_epoch_) return -1;
        return registrations_[key].id;
    }
    std::int32_t registered_signal_count() const noexcept { return signal_count_; }
    std::size_t listener_count(EntityId emitter, SignalKey key) const noexcept {
        if (!configured(emitter, key)) return 0;
        const auto mapping = entry(emitter, key);
        return mapping.epoch == connection_epoch_ ? lists_[mapping.list].values.size() : 0;
    }
    bool has_listeners(EntityId emitter, SignalKey key) const noexcept {
        if (emitter == no_entity || !configured(emitter, key)) return false;
        const auto mapping = entry(emitter, key);
        return mapping.epoch == connection_epoch_ && !lists_[mapping.list].values.empty();
    }

    template<class Host>
    void emit(Host& host, EntityId emitter, SignalKey key, const EventArgs& arguments) {
        if (emitter == no_entity) return; // Source's null-emitter business branch.
        // Configuration/ID domains are certified at the native entrance.
        // Do not turn that invariant into a per-emission assert in normal
        // builds;Source Null/epoch/live-array business branches remain below.
        const auto mapping = entry(emitter, key);
        if (mapping.epoch != connection_epoch_) return;
        const auto captured = mapping.list;
        for (std::size_t i = 0; i < lists_[captured].values.size(); ++i) {
            const Connection pair = lists_[captured].values[i];
            if (host.fight_ended()) return;
            host.dispatch(pair.receiver, pair.method, arguments);
            // Do not retain references across dispatch. It can synchronously
            // reenter, append/reallocate this array, erase/move its suffix, or
            // clear/recreate the map and grow/reallocate lists_. The SOURCE's
            // index still increments once; removing the current slot therefore
            // skips the element shifted into it. Appended elements are live.
        }
    }
};

} // namespace static_v1
