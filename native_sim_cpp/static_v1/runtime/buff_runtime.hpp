// Ported common source: frozen stage0/buff_runtime.hpp; new layout/rule admission is separately gated.
#pragma once
// CoreBuff finite-domain transitions for v0.6.3/3539. Authoritative source:
// versions/1.1.10/gen/shards/shard_00.cpp:6413-7352, NOT the older GD timer.
// The host supplies synchronous event dispatch, labels (including their RNG),
// metrics and the current timer-pass flags. No dynamic runtime fallback exists.
#include "battle_state.hpp"
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>
#include <span>
#include <type_traits>
#include <vector>

namespace static_v1::buffs {
using battle::BattleState;
using battle::EntityId;
using battle::EventId;
inline constexpr EntityId no_entity = battle::kNoEntity;
inline constexpr EventId no_event = battle::kNoEvent;

enum class Status : std::uint8_t {
    ok, invalid_side, invalid_type, invalid_item, integer_domain, non_finite,
    state_domain, temporary_capacity, invalid_timer, event_failure,
    random_index, callback_limit
};
enum class EventKind : std::uint8_t { Stack, Temporary, Resist, Protect, Timeout };
enum class Change : std::uint8_t { Added, Removed, Used };
enum class LabelKind : std::uint8_t { Reflect, Resisted, Protected, Item };
struct StackEvent {
    EventKind kind;
    std::uint8_t side;
    std::int32_t type;
    EntityId item;
    EventId parent;
    std::int64_t amount; // negative for ordinary loss/use/timeout
    double duration;
    bool used, reflected;
};
struct Label {
    LabelKind kind;
    std::uint8_t side; // Reflect labels are on the opposite character.
    std::int32_t type;
    EntityId item;
    std::int64_t amount;
    bool applied_to_opponent;
};
struct Outcome {
    Status status;
    EventId event;
    explicit operator bool() const noexcept { return status == Status::ok; }
};
struct Temporary {
    std::int64_t amount;
    double timeout;
    EntityId item;
};
struct Aux {
    std::vector<Temporary> temporary;
    std::int32_t next_timeout;
};
struct Picked {
    struct Entry { std::int32_t type; std::int64_t amount; };
    Entry entries[11];
    std::uint8_t count;
    void add(std::int32_t type, std::int64_t amount) noexcept {
        for (std::uint8_t n = 0; n < count; ++n) if (entries[n].type == type) {
            entries[n].amount += amount; return;
        }
        entries[count++] = {type, amount};
    }
};
constexpr bool valid_type(std::int32_t type) noexcept { return type >= 100 && type <= 110; }
constexpr bool is_buff(std::int32_t type) noexcept { return type >= 100 && type <= 107; }
inline constexpr std::int32_t debuffs[] = {108, 109, 110};

// Host contract:
//   BattleState& state(); bool in_timer_pass(), native_frame_rng();
//   bool flip_percent(double); size_t random_index(size_t count);
//   double amplification_chance(EntityId,int type); int item_side(EntityId);
//   void buff_counter(side,type);
//   void stack_metric(item,type,signed_delta,bool is_player,Change);
//   EventId create_stack_event(const StackEvent&); // create only; never logs
//   void log_stack_event(EventId); // Resist/Protect only, no signal dispatch
//   void emit_stack_changed(side,type,signed_delta,event); // original emitEvent,
//       including logging and synchronous live listeners, subject to fightEnded
//   void buff_label(const Label&); // Reflect/Resisted/Protected: pos(2)+dir(1);
//       Item: getNextFreeLabelPosition(2). Preserve configured label gates.
//   void begin_delayed_logging(), flush_logging();
// Host failures invalidate the complete battle. Runtime's error is sticky so a
// nested Buff failure is also visible when the outer synchronous emit returns.
struct Runtime {
    Aux aux[2][11];
    Status error;
    std::int16_t error_side;
    std::int32_t error_type;

    void reset() noexcept {
        for(auto& side:aux)for(auto& slot:side){slot.temporary.clear();slot.next_timeout=0;}
        error=Status::ok;error_side=-1;error_type=0;
    }
    bool good() const noexcept { return error == Status::ok; }
    Outcome fail(Status value, std::int16_t side = -1, std::int32_t type = 0) noexcept {
        if (good()) { error = value; error_side = side; error_type = type; }
        return {error, no_event};
    }
    Outcome success(EventId event = no_event) const noexcept { return {error, event}; }

    template<class Host> bool validate(Host& h, std::uint8_t side, std::int32_t type,
                                       EntityId item = no_entity) {
        // side/type/entity domains are source-bound at the typed call or the
        // public replay entrance. Production does not revalidate mutable Buff
        // fields on every tick/gain/loss;keep source arithmetic and predicates.
        return good();
    }
    template<class Host> Outcome start_timer(Host& h, std::uint8_t side,
                                              std::int32_t type, double duration) {
        if (!validate(h, side, type)) return success();
        auto& b = h.state().characters[side].buff[type - 100];
        if (duration > 0.0) {
            b.timer.wait_time = static_cast<double>(static_cast<float>(duration));
        }
        b.timer.time_left = b.timer.wait_time;
        if (!b.timer.active) {
            const auto epoch = h.state().timer_pass_epoch;
            if (epoch == std::numeric_limits<std::int64_t>::max())
                return fail(Status::integer_domain, side, type);
            b.timer_first_pass = epoch + 1;
            if (h.in_timer_pass() && b.timer_member_epoch == epoch) b.timer_first_pass = epoch;
        }
        b.timer.active = true;
        if constexpr (requires { h.des_dirty_entity(EntityId{}); }) h.des_dirty_entity(static_cast<EntityId>(side));
        return success();
    }
    template<class Host> Outcome stop_timer(Host& h, std::uint8_t side, std::int32_t type) {
        if (!validate(h, side, type)) return success();
        auto& b = h.state().characters[side].buff[type - 100];
        b.timer_member_epoch = -1;
        if (h.in_timer_pass() && b.timer.active && b.timer_first_pass <= h.state().timer_pass_epoch)
            b.timer_member_epoch = h.state().timer_pass_epoch;
        b.timer.active = false; b.timer.time_left = -1.0;
        if constexpr (requires { h.des_dirty_entity(EntityId{}); }) h.des_dirty_entity(static_cast<EntityId>(side));
        return success();
    }
    static void erase(Aux& a, std::int32_t index) noexcept {
        // GdArr.remove_at rejects a negative index; it does NOT normalize -1.
        if (index < 0 || static_cast<std::uint32_t>(index) >= a.temporary.size()) return;
        a.temporary.erase(a.temporary.begin()+index);
    }
    template<class Host> Outcome change_current(Host& h, std::uint8_t side, std::int32_t type,
        std::int64_t amount, EntityId item, EventId parent, bool used, bool timeout) {
        auto& b = h.state().characters[side].buff[type - 100];
        const auto change = b.amount < amount ? b.amount : amount;
        if (change <= 0) return success();
        b.amount -= change;
        // An empty regen/poison clock advances passively. Retire its queued
        // second tick before any callback (including the no-item return).
        if ((type == 102 || type == 108) && b.amount == 0) {
            if constexpr (requires { h.des_dirty_entity(EntityId{}); }) h.des_dirty_entity(static_cast<EntityId>(side));
        }
        if (type == 107 || type == 110) {
            if constexpr (requires { h.des_dirty_side_speed(std::uint8_t{}); }) h.des_dirty_side_speed(side);
            else if constexpr (requires { h.des_dirty_side(std::uint8_t{}); }) h.des_dirty_side(side);
        }
        h.buff_counter(side, type);
        if (item == no_entity) return success();
        bool is_player = side == 0;
        if (!used && is_buff(type)) is_player = !is_player;
        h.stack_metric(item, type, -change, is_player, used ? Change::Used : Change::Removed);
        const auto event = h.create_stack_event({timeout ? EventKind::Timeout : EventKind::Stack,
            side, type, item, parent, -change, 0.0, used, false});
        if (event == no_event) return fail(Status::event_failure, side, type);
        // Loss/use/timeout emits BEFORE acquiring the item label position.
        h.emit_stack_changed(side, type, -change, event);
        if (!good()) return success();
        h.buff_label({LabelKind::Item, side, type, item, -change, side != h.item_side(item)});
        return success(event);
    }

    template<class Host>
    [[gnu::noinline]] Outcome gain_reflected(Host& h, std::uint8_t side, std::int32_t type,
        std::int64_t amount, double duration, EntityId item, EventId parent) {
        return gain(h, side, type, amount, duration, item, parent, true);
    }

    template<class Host>
    Outcome gain_cold(Host& h, std::uint8_t side, std::int32_t type,
        std::int64_t amount, double duration, EntityId item,
        EventId parent, bool reflected_input, double total_resist) {
        auto& b = h.state().characters[side].buff[type - 100];
        auto& character = h.state().characters[side];
        auto& a = aux[side][type - 100];
        std::int64_t resisted = 0;
        const auto original_amount = amount; // range(amount) length is captured.
        if (total_resist > 0.0) {
            for (std::int64_t n = 0; n < original_amount; ++n) if (h.flip_percent(total_resist)) ++resisted;
        } else if (total_resist < 0.0) {
            for (std::int64_t n = 0; n < original_amount; ++n) if (h.flip_percent(-total_resist)) ++amount;
        }
        auto left = amount - resisted;
        std::int64_t reflected = 0;
        if (!is_buff(type)) {
            if (!reflected_input) {
                if constexpr (!requires { Host::strict_a; } || Host::strict_a) {
                    // Do not skip even 0%/100%: CoreRng.flipPercent always draws.
                    for (std::int64_t n = 0; n < amount; ++n)
                        if (h.flip_percent(b.reflect_chance_percent)) ++reflected;
                } else {
                    if (b.reflect_chance_percent > 0.0) {
                        for (std::int64_t n = 0; n < amount; ++n)
                            if (h.flip_percent(b.reflect_chance_percent)) ++reflected;
                    }
                }
                left -= reflected;
                const auto by_stacks = left > 0 ?
                    (left < character.debuff_reflect_stacks ? left : character.debuff_reflect_stacks) : 0;
                if (by_stacks > 0) {
                    reflected += by_stacks; left -= by_stacks;
                    character.debuff_reflect_stacks -= by_stacks;
                }
                if (reflected > 0) {
                    amount -= reflected;
                    h.buff_label({LabelKind::Reflect, static_cast<std::uint8_t>(1 - side), type, item, reflected, false});
                }
            }
            // Intentionally not clamped: overlapping resist and reflect rolls
            // can make left negative. The source's min then increases resistStacks.
            const auto own_used = left < b.resist_stacks ? left : b.resist_stacks;
            resisted += own_used; left -= own_used; b.resist_stacks -= own_used;
            if (left > 0) {
                const auto character_used = left < character.debuff_resist_stacks ? left : character.debuff_resist_stacks;
                resisted += character_used; character.debuff_resist_stacks -= character_used;
            }
        }
        if (resisted > 0) {
            amount -= resisted;
            h.buff_label({LabelKind::Resisted, side, type, item, resisted, false});
            const auto event = h.create_stack_event({EventKind::Resist, side, type, item, parent,
                resisted, 0.0, false, reflected_input});
            if (event == no_event) return fail(Status::event_failure, side, type);
            h.log_stack_event(event);
        }
        EventId event = no_event;
        if (amount > 0) {
            const auto room = b.max_stacks - b.amount;
            if (amount > room) amount = room;
            // Source returns here, even if a reflected recursive gain is pending.
            if (amount == 0) return success();
            b.amount += amount;
            if (type == 107 || type == 110) {
                if constexpr (requires { h.des_dirty_side_speed(std::uint8_t{}); }) h.des_dirty_side_speed(side);
                else if constexpr (requires { h.des_dirty_side(std::uint8_t{}); }) h.des_dirty_side(side);
            } else if ((type == 102 || type == 108) && b.amount == amount) {
                if constexpr (requires { h.des_dirty_entity(EntityId{}); }) h.des_dirty_entity(static_cast<EntityId>(side));
            }
            h.buff_counter(side, type);
            if (duration < 0.0) b.permanent_stacks += amount;
            else {
                a.temporary.push_back({amount, h.state().time + duration, item});
                if (!b.timer.active) {
                    start_timer(h, side, type, duration); a.next_timeout = 0;
                } else {
                    const double raw_left = b.timer.time_left;
                    const double timer_left = static_cast<double>(static_cast<float>(0.0 > raw_left ? 0.0 : raw_left));
                    if (duration < timer_left) {
                        stop_timer(h, side, type); start_timer(h, side, type, duration);
                        a.next_timeout = a.temporary.size() - 1;
                    }
                }
                if (!good()) return success();
            }
            if (item != no_entity) {
                bool is_player = side == 0;
                if (!is_buff(type)) is_player = !is_player;
                h.stack_metric(item, type, amount, is_player, Change::Added);
                event = h.create_stack_event({duration <= 0.0 ? EventKind::Stack : EventKind::Temporary,
                    side, type, item, parent, amount, duration, false, reflected_input});
                if (event == no_event) return fail(Status::event_failure, side, type);
                // Gain acquires its item label position BEFORE the synchronous emit.
                h.buff_label({LabelKind::Item, side, type, item, amount, side != h.item_side(item)});
                h.emit_stack_changed(side, type, amount, event);
                if (!good()) return success();
            }
        }
        if (reflected > 0) {
            const auto recursive = gain_reflected(h, static_cast<std::uint8_t>(1 - side), type, reflected,
                                                  duration, item, parent);
            if (!recursive) return recursive;
        }
        return success(event);
    }

    template<class Host> Outcome gain(Host& h, std::uint8_t side, std::int32_t type,
        std::int64_t amount, double duration = -1.0, EntityId item = no_entity,
        EventId parent = no_event, bool reflected_input = false) {
        if (!validate(h, side, type, item)) return success();
        if (amount <= 0) return success();
        auto& b = h.state().characters[side].buff[type - 100];
        double total_resist = b.resist_chance_percent;
        if (item != no_entity && !reflected_input) total_resist = total_resist - h.amplification_chance(item, type);
        if (!is_buff(type) || duration >= 0.0 || reflected_input || total_resist != 0.0) {
            return gain_cold(h, side, type, amount, duration, item, parent, reflected_input, total_resist);
        }
        const auto room = b.max_stacks - b.amount;
        if (amount > room) amount = room;
        if (amount == 0) return success();
        b.amount += amount;
        if (type == 107) {
            if constexpr (requires { h.des_dirty_side_speed(std::uint8_t{}); }) h.des_dirty_side_speed(side);
            else if constexpr (requires { h.des_dirty_side(std::uint8_t{}); }) h.des_dirty_side(side);
        } else if (type == 102 && b.amount == amount) {
            if constexpr (requires { h.des_dirty_entity(EntityId{}); }) h.des_dirty_entity(static_cast<EntityId>(side));
        }
        h.buff_counter(side, type);
        b.permanent_stacks += amount;
        EventId event = no_event;
        if (item != no_entity) {
            h.stack_metric(item, type, amount, side == 0, Change::Added);
            event = h.create_stack_event({duration <= 0.0 ? EventKind::Stack : EventKind::Temporary,
                side, type, item, parent, amount, duration, false, false});
            if (event == no_event) return fail(Status::event_failure, side, type);
            h.buff_label({LabelKind::Item, side, type, item, amount, side != h.item_side(item)});
            h.emit_stack_changed(side, type, amount, event);
            if (!good()) return success();
        }
        return success(event);
    }

    template<class Host> Outcome lose(Host& h, std::uint8_t side, std::int32_t type,
        std::int64_t amount, EntityId item = no_entity, EventId parent = no_event, bool used = false) {
        if (!validate(h, side, type, item)) return success();
        auto& b = h.state().characters[side].buff[type - 100];
        auto& c = h.state().characters[side];
        auto& a = aux[side][type - 100];
        if (amount > b.amount) amount = b.amount;
        if (!used) {
            std::int64_t protected_amount = 0;
            const auto limit = amount;
            if (b.cleanse_protection_chance_percent > 0.0) {
                for (std::int64_t n = 0; n < limit; ++n)
                    if (h.flip_percent(b.cleanse_protection_chance_percent)) ++protected_amount;
            } else if (b.cleanse_protection_chance_percent < 0.0) {
                for (std::int64_t n = 0; n < limit; ++n)
                    if (h.flip_percent(-b.cleanse_protection_chance_percent)) --protected_amount;
            }
            amount -= protected_amount;
            if (amount < 0) amount = 0;
            if (amount > b.amount) amount = b.amount;
            if (amount > 0 && b.resist_stacks > 0) {
                const auto own = amount < b.resist_stacks ? amount : b.resist_stacks;
                protected_amount += own; amount -= own; b.resist_stacks -= own;
            }
            if (is_buff(type) && type != 100 && amount > 0 && c.buff_protect_stacks > 0) {
                const auto own = amount < c.buff_protect_stacks ? amount : c.buff_protect_stacks;
                protected_amount += own; amount -= own; c.buff_protect_stacks -= own;
            }
            if (protected_amount > 0) {
                h.buff_label({LabelKind::Protected, side, type, item, protected_amount, false});
                const auto event = h.create_stack_event({EventKind::Protect, side, type, item,
                    parent, protected_amount, 0.0, false, false});
                if (event == no_event) return fail(Status::event_failure, side, type);
                h.log_stack_event(event);
            }
        }
        if (b.permanent_stacks >= amount) b.permanent_stacks -= amount;
        else {
            auto temp_to_cleanse = amount - b.permanent_stacks;
            b.permanent_stacks = 0;
            while (temp_to_cleanse > 0 && a.temporary.size()) {
                double farthest_timeout = 0.0;
                std::int32_t farthest_index = -1;
                for (std::size_t n = 0; n < a.temporary.size(); ++n)
                    if (a.temporary[n].timeout > farthest_timeout) {
                        farthest_timeout = a.temporary[n].timeout; farthest_index = n;
                    }
                // Array indexing normalizes -1, but remove_at(-1) is a no-op.
                auto& farthest = a.temporary[farthest_index < 0 ? a.temporary.size() - 1 : farthest_index];
                if (farthest.amount > temp_to_cleanse) {
                    farthest.amount -= temp_to_cleanse; temp_to_cleanse = 0;
                } else {
                    temp_to_cleanse -= farthest.amount;
                    erase(a, farthest_index);
                    if (!a.temporary.size()) stop_timer(h, side, type);
                }
            }
        }
        return change_current(h, side, type, amount, item, parent, used, false);
    }
    template<class Host> Outcome use(Host& h, std::uint8_t side, std::int32_t type,
        std::int64_t amount, EntityId item = no_entity, EventId parent = no_event) {
        return lose(h, side, type, amount, item, parent, true);
    }

    template<class Host> Outcome on_timeout(Host& h, std::uint8_t side, std::int32_t type) {
        if (!validate(h, side, type)) return success();
        auto& a = aux[side][type - 100];
        if (a.next_timeout >= 0 && static_cast<std::uint32_t>(a.next_timeout) < a.temporary.size()) {
            const auto entry = a.temporary[a.next_timeout];
            auto r = change_current(h, side, type, entry.amount, entry.item, no_event, false, true);
            if (!r) return r;
            // Re-read next_timeout AFTER synchronous callbacks, like the source.
            erase(a, a.next_timeout);
        } else if (!h.native_frame_rng()) return success();
        if (a.temporary.size()) {
            double earliest = std::numeric_limits<double>::infinity();
            std::int32_t index = -1;
            for (std::size_t n = 0; n < a.temporary.size(); ++n)
                if (a.temporary[n].timeout < earliest) { earliest = a.temporary[n].timeout; index = n; }
            a.next_timeout = index;
            const double delay = earliest - h.state().time;
            if (delay <= 0.01) on_timeout(h, side, type);
            else start_timer(h, side, type, delay);
        }
        return success();
    }
    template<class Host> Outcome tick(Host& h, std::uint8_t side, std::int32_t type, double delta) {
        if (!validate(h, side, type)) return success();
        auto& b = h.state().characters[side].buff[type - 100];
        if (!b.timer.active || h.state().timer_pass_epoch < b.timer_first_pass) return success();
        b.timer.time_left = b.timer.time_left - delta;
        if (b.timer.time_left < 0.0) {
            b.timer.active = false; b.timer.time_left = -1.0;
            return on_timeout(h, side, type);
        }
        return success();
    }
    template<class Host> Outcome rebuild_timer_seen(Host&, std::uint8_t, std::int32_t) {
        return success(); // Actual C++ CoreBuff.rebuildTimerSeen is empty.
    }
    template<class Host> Outcome reset_buff(Host& h, std::uint8_t side, std::int32_t type) {
        if (!validate(h, side, type)) return success();
        auto& b = h.state().characters[side].buff[type - 100];
        const bool retire_tick = (type == 102 || type == 108) && b.amount > 0;
        b.amount = 0;
        if (retire_tick) {
            if constexpr (requires { h.des_dirty_entity(EntityId{}); }) h.des_dirty_entity(static_cast<EntityId>(side));
        }
        h.buff_counter(side, type);
        b.resist_stacks = 0; b.resist_chance_percent = 0.0;
        b.cleanse_protection_chance_percent = 0.0; b.reflect_chance_percent = 0.0;
        // Source does NOT clear permanent/temporary stacks or stop this timer.
        return success();
    }
    template<class Host> Outcome combat_end(Host& h, std::uint8_t side, std::int32_t type) {
        auto r = stop_timer(h, side, type);
        if (r) aux[side][type - 100].temporary.clear();
        return r;
    }

    template<class Host> Outcome pick_random_stacks(Host& h, std::uint8_t side,
        std::span<const std::int32_t> types, std::int64_t number, Picked& picked,
        std::int32_t priority = -1) {
        picked = {};
        if (!good()) return success();
        if (side > 1) return fail(Status::invalid_side, side);
        Picked remaining{};
        for (const auto type : types) {
            if (!validate(h, side, type)) return success();
            const auto amount = h.state().characters[side].buff[type - 100].amount;
            bool duplicate = false;
            for (std::uint8_t n = 0; n < remaining.count; ++n)
                if (remaining.entries[n].type == type) duplicate = true;
            if (amount > 0 && !duplicate) remaining.add(type, amount);
        }
        if (priority != -1) {
            for (std::uint8_t n = 0; n < remaining.count; ++n) if (remaining.entries[n].type == priority) {
                const auto amount = number < remaining.entries[n].amount ? number : remaining.entries[n].amount;
                if (amount > 0) {
                    picked.add(priority, amount); number -= amount; remaining.entries[n].amount -= amount;
                    if (!remaining.entries[n].amount) {
                        for (std::uint8_t k = n + 1; k < remaining.count; ++k) remaining.entries[k - 1] = remaining.entries[k];
                        --remaining.count;
                    }
                }
                break;
            }
        }
        for (std::int64_t draw = 0; draw < number; ++draw) if (remaining.count) {
            const auto index = h.random_index(remaining.count); // Also for count==1.
            if (index >= remaining.count) return fail(Status::random_index, side);
            auto& entry = remaining.entries[index];
            picked.add(entry.type, 1);
            if (--entry.amount == 0) {
                for (std::uint8_t k = static_cast<std::uint8_t>(index + 1); k < remaining.count; ++k)
                    remaining.entries[k - 1] = remaining.entries[k];
                --remaining.count;
            }
        }
        return success();
    }
    template<class Host> Outcome cleanse_random_debuffs(Host& h, std::uint8_t side,
        std::int64_t number, EntityId item, EventId parent = no_event) {
        Picked picked{};
        auto r = pick_random_stacks(h, side, debuffs, number, picked);
        if (!r) return r;
        h.begin_delayed_logging();
        for (std::uint8_t n = 0; n < picked.count; ++n) {
            r = lose(h, side, picked.entries[n].type, picked.entries[n].amount, item, parent, false);
            if (!r) return r;
        }
        h.flush_logging();
        return success();
    }
};

static_assert(std::is_trivial_v<Temporary> && std::is_standard_layout_v<Temporary>);
} // namespace static_v1::buffs
