#pragma once
#include "chess_cells_types.hpp"
#include <cstdint>

namespace static_v1::chess_protocol {
// Private snapshot of the original range(1,length) only. The original Float
// endpoint is coerced once at builtin entry;body sees true I64 values1..end-1.
struct LoopRange {
    I64 first=1,last=1;
    std::size_t size() const noexcept {return last>first?static_cast<std::size_t>(last-first):0;}
    I64 at(std::size_t n) const noexcept {return first+static_cast<I64>(n);}
};
inline LoopRange range_one(F64 end) noexcept {return {I64{1},static_cast<I64>(end)};}
// Original primary affectedTileCells span,in fixture order. No position mirror
// or cache:the loop has no callback/Side.cells growth;super.prepare is later.
struct AffectedTiles {std::uint8_t side=255;std::uint32_t offset=0,count=0;};
static_assert(std::is_trivially_copyable_v<LoopRange> && std::is_trivially_copyable_v<AffectedTiles>);
} // namespace static_v1::chess_protocol
