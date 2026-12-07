#pragma once
#include "../runtime/buff_runtime.hpp"
#include <type_traits>

namespace static_v1::random_stacks {
// Local value only. It is not an Event Array, a persistent slot or a handle.
// The authenticated literal-one Source consumer cannot append a second row.
struct UseOneBuffResult {
    bool present=false;
    EventId first=no_event;
};
static_assert(std::is_trivially_copyable_v<UseOneBuffResult>);
static_assert(std::is_standard_layout_v<UseOneBuffResult>);
} // namespace static_v1::random_stacks
