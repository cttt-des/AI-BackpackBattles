#pragma once
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>

namespace static_v1::workers {
// GetLogicalProcessorInformationEx(RelationProcessorCore) returns a sequence
// of variable-length records. Only the two DWORDs preceding the union have
// fixed offsets. The last core may be smaller than the union itself.
inline int count_cores(const unsigned char* bytes, std::size_t length) noexcept {
    if (!bytes) return 0;
    int cores = 0;
    while (length) {
        std::uint32_t header[2];
        if (length < sizeof(header)) return 0;
        std::memcpy(header, bytes, sizeof(header));
        const auto size = header[1];
        if (header[0] != 0 || size < sizeof(header) || size > length ||
            cores == std::numeric_limits<int>::max()) return 0;
        ++cores;
        bytes += size;
        length -= size;
    }
    return cores;
}

inline int batch_workers(int requested, int count, int physical) noexcept {
    const int limit = count <= 16 ? std::max(1, count / 4)
                                  : 2 * std::clamp(physical, 1, 32);
    return std::min(std::min(requested, count), limit);
}
} // namespace static_v1::workers
