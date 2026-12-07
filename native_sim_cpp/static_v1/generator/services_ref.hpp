#pragma once
#include "../runtime/types.hpp"
#include <type_traits>
namespace static_v1 {
// Installed per-battle services. These tags carry no pool or dynamic object.
struct CombatLogRef {};
struct CoreUtilRef {};
struct CoreBusRef {};
struct LoggingModeRef {};
struct ItemBookRef {};
struct InventoryRef { I64 side=-1; };
static_assert(std::is_trivially_copyable_v<CombatLogRef>);
} // namespace static_v1
