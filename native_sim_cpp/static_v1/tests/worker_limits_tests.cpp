#ifndef NOMINMAX
#define NOMINMAX
#endif
#ifndef _WIN32_WINNT
#define _WIN32_WINNT 0x0601
#endif
#include <windows.h>
#include "../runtime/worker_limits.hpp"
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <initializer_list>
#include <stdexcept>
#include <vector>

namespace {
using static_v1::workers::batch_workers;
using static_v1::workers::count_cores;
using Bytes = std::vector<unsigned char>;
using Record = SYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX;
unsigned checks = 0;

void check(bool ok, const char* label) {
    ++checks;
    if (!ok) throw std::runtime_error(label);
}

void write32(unsigned char* p, std::uint32_t value) {
    for (int i = 0; i < 4; ++i) p[i] = static_cast<unsigned char>(value >> (8 * i));
}
void append(Bytes& bytes, std::uint32_t length) {
    const auto offset = bytes.size();
    bytes.resize(offset + length, 0xa5);
    write32(bytes.data() + offset, 0);
    write32(bytes.data() + offset + 4, length);
}

void synthetic() {
    check(count_cores(nullptr, 0) == 0 && count_cores(nullptr, 48) == 0, "null");
    Bytes bytes;
    for (int n = 1; n <= 4; ++n) {
        append(bytes, 48);
        check(count_cores(bytes.data(), bytes.size()) == n, "short final core record");
    }
    check(count_cores(bytes.data(), 0) == 0, "empty");
    // Both the starting address and subsequent headers may be unaligned.
    Bytes mixed{0xee};
    for (auto length : {81u, 48u, 264u, 9u, 8u}) append(mixed, length);
    check(count_cores(mixed.data() + 1, mixed.size() - 1) == 5, "mixed record sizes");
    for (std::size_t n = 1; n < 48; ++n) {
        check(count_cores(bytes.data(), n) == 0, "truncated first record");
        check(count_cores(bytes.data(), 48 + n) == 0, "truncated tail invalidates prefix");
    }
    for (auto length : {0u, 1u, 7u, 49u, 0xffffffffu}) {
        auto malformed = bytes;
        write32(malformed.data() + 3 * 48 + 4, length);
        check(count_cores(malformed.data(), malformed.size()) == 0, "invalid record size");
    }
    write32(bytes.data() + 48, 1);
    check(count_cores(bytes.data(), bytes.size()) == 0, "unexpected relationship");
}

void limits() {
    for (int count = 1; count <= 16; ++count) {
        const int expected = count < 8 ? 1 : count < 12 ? 2 : count < 16 ? 3 : 4;
        check(batch_workers(8, count, 4) == expected, "small batch");
        check(batch_workers(1, count, 64) == 1, "serial request");
    }
    check(batch_workers(8, 17, 4) == 8, "small batch cutoff");
    check(batch_workers(64, 17, 64) == 17, "row limit");
    check(batch_workers(8, 200, 3) == 6, "three cores");
    check(batch_workers(8, 200, 4) == 8, "four cores");
    check(batch_workers(3, 200, 4) == 3, "request limit");
    check(batch_workers(8, 200, 0) == 2, "physical lower bound");
    check(batch_workers(128, 65536, 64) == 64, "pool limit");
    check(batch_workers(128, 65536, 31) == 62, "physical limit");
}

Bytes query(LOGICAL_PROCESSOR_RELATIONSHIP kind) {
    DWORD size = 0;
    const auto first = GetLogicalProcessorInformationEx(kind, nullptr, &size);
    check(!first && GetLastError() == ERROR_INSUFFICIENT_BUFFER && size, "topology size");
    Bytes bytes(size);
    check(GetLogicalProcessorInformationEx(kind, reinterpret_cast<Record*>(bytes.data()), &size)
          && size && size <= bytes.size(), "topology records");
    bytes.resize(size);
    return bytes;
}

// Independent reference: walk RelationAll with the SDK's own fields, including
// non-core records. Never dereference a full Record at a short final element.
int reference_count(const Bytes& all) {
    int cores = 0;
    for (std::size_t offset = 0; offset < all.size();) {
        Record header{};
        constexpr auto n = offsetof(Record, Size) + sizeof(DWORD);
        check(all.size() - offset >= n, "reference header");
        std::memcpy(&header, all.data() + offset, n);
        check(header.Size >= n && header.Size <= all.size() - offset, "reference size");
        if (header.Relationship == RelationProcessorCore) ++cores;
        offset += header.Size;
    }
    return cores;
}
} // namespace

int main() {
    try {
        synthetic();
        limits();
        const auto bytes = query(RelationProcessorCore);
        const auto expected = reference_count(query(RelationAll));
        const auto actual = count_cores(bytes.data(), bytes.size());
        check(expected > 0 && actual == expected, "core count against RelationAll");
        const int requested = batch_workers(8, 200, actual);
        check(requested == (expected >= 4 ? 8 : expected * 2), "local batch limit");
        std::printf("{\"passed\":true,\"checks\":%u,\"sdk_record_bytes\":%zu,"
                    "\"core_buffer_bytes\":%zu,\"reference_cores\":%d,\"cores\":%d,"
                    "\"workers_8x200\":%d,\"core_record_sizes\":[",
                    checks, sizeof(Record), bytes.size(), expected, actual, requested);
        for (std::size_t pos = 0; pos < bytes.size();) {
            DWORD n = 0;
            std::memcpy(&n, bytes.data() + pos + offsetof(Record, Size), sizeof(n));
            std::printf("%s%lu", pos ? "," : "", static_cast<unsigned long>(n));
            pos += n;
        }
        std::puts("]}");
        return 0;
    } catch (const std::exception& e) {
        std::fprintf(stderr, "worker limits check %u failed: %s\n", checks, e.what());
        std::printf("{\"passed\":false,\"checks\":%u}\n", checks);
        return 1;
    }
}
