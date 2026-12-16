// Included inside RuntimeImpl. Only run_grid_des enables these full-frame
// indexes. Never store a borrowed item, timer or snapshot pointer here.
struct GridPassIndex {
    struct Entry { std::uint32_t position; EntityId id; };
    std::vector<Entry> entries;
    std::size_t objects = 0;
    bool valid = false;
};
struct GridFrameIndex {
    GridPassIndex timers[2], cooldowns[2];
    bool enabled = false;

    void begin(bool on) noexcept {
        enabled = on;
        for (auto& index : timers) index.valid = false;
        for (auto& index : cooldowns) index.valid = false;
    }
};
struct NoGridFrameIndex {};
[[no_unique_address]] std::conditional_t<IsStrictA, NoGridFrameIndex, GridFrameIndex> grid_frame{};

struct GridFrameScope {
    Runtime& host;
    explicit GridFrameScope(Runtime& runtime, bool enabled) noexcept : host(runtime) {
        if constexpr (!IsStrictA) host.grid_frame.begin(enabled && host.generated_backend);
    }
    ~GridFrameScope() {
        if constexpr (!IsStrictA) host.grid_frame.begin(false);
    }
    GridFrameScope(const GridFrameScope&) = delete;
    GridFrameScope& operator=(const GridFrameScope&) = delete;
};

// Placement and socket attachment finish in battle::assemble. Use occurrence
// order, not entity numbers or activation order. Preserve repeated attachments
// and exclude constructed gems outside the effective socket count.
template<class Visit> void grid_attached(std::uint8_t side, Visit visit) {
    std::uint32_t position = 0;
    for (auto id : s.sides[side].inventory) {
        visit(position++, id);
        for (auto gem : gems(id)) if (gem != no_entity) visit(position++, gem);
    }
}

template<bool Timers, class Visit>
void grid_visit_index(GridPassIndex& index, std::uint8_t side, Visit tick) {
    // Owner membership changes only on new_item_timer. Even same-name
    // replacement creates a fresh object. Keep stopped timers in the index:
    // another callback can restart one before this owner gets its turn.
    const auto current = [&] {
        if constexpr (Timers) return index.valid && index.objects == generated_timers.object_count()
            && generated_timers.status() == rule_timers::Status::ok;
        else return index.valid;
    };
    if (!current()) {
        index.valid = false;
        index.entries.clear();
        grid_attached(side, [&](std::uint32_t position, EntityId id) {
            if constexpr (Timers) {
                const auto* list = generated_timers.owner_list(id);
                // A null list still needs tick_owner's original error handling.
                if (list && list->empty()) return;
            } else if (!s.item(id).cooldown_active) return;
            index.entries.push_back({position, id});
        });
        index.objects = generated_timers.object_count();
        index.valid = true;
    }
    std::uint32_t first = 0;
    if (current()) {
        for (const auto entry : index.entries) {
            tick(entry.id);
            if (current()) continue;
            // A callback changed membership. Finish the live suffix once.
            // tick_owner itself owns the captured-length/live-list contract
            // for additions and replacements on the current owner.
            first = entry.position + 1;
            break;
        }
        if (!first) return;
    }
    grid_attached(side, [&](std::uint32_t position, EntityId id) {
        if (position >= first) tick(id);
    });
}

template<bool Timers>
void grid_indexed_pass(GridPassIndex& index, std::uint8_t side, double dt) {
    grid_visit_index<Timers>(index, side, [&](EntityId id) {
        if constexpr (Timers) item_timer_tick(id, dt);
        else item_tick(id, dt);
    });
}
