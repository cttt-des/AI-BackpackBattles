// Ported common source: frozen stage0/compact_events.hpp; new layout/rule admission is separately gated.
#pragma once
// Lossless bounded transport of every semantic field of events::Event. Padding
// bytes are not part of the wire contract. No FP arithmetic/classification and
// no Gd types. Timestamps/real values are transported as all64 IEEE bits, even
// unused parameter fields, negative zero, infinity and NaN payloads.
//
// v1: "S0E", byte1; then records: control, timestampLE64, zigzag(deltaID),
// zigzag(parent), typeUInt32Bits, zigzag(target), rotatedEntity16,
// zigzag(origin.stack), paramsUInt32, rotatedParameterItem16,
// [zigzag(integer) if nonzero], [realLE64 if rawbits!=0]. All integers are
// canonical unsigned base128 varints. rotate16 maps no_entity65535->0 and
// entity0..65534->1..65535. Control bits0..1=origin kind, bit2=integer present,
// bit3=real present, bits4..7=the four independent bool fields in source order.
// Type uses its uint32 bit representation so common positive type0..110 is1B.
// Expected common records18-24B; unusual/extreme records may use up to63B.
// There is no truncation or size-based semantic fallback.
#include "event_runtime.hpp"
#include <bit>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>

namespace static_v1::compact_events {
using events::Event;
inline constexpr std::size_t header_bytes = 4;
inline constexpr std::size_t max_record_bytes = 63;
inline constexpr std::size_t max_store_bytes = header_bytes + max_record_bytes * events::max_events;
inline constexpr std::uint8_t version = 1;
inline constexpr std::uint8_t header[header_bytes] = {'S', '0', 'E', version};
enum class Status : std::uint8_t {
    ok, end, capacity, invalid_header, unknown_version, truncated,
    noncanonical, overflow, invalid_origin, invalid_state
};
static_assert(sizeof(double) == 8 && std::numeric_limits<double>::is_iec559);

namespace detail {
inline std::uint64_t zigzag(std::int64_t value) {
    return (static_cast<std::uint64_t>(value) << 1) ^
        (std::uint64_t{0} - static_cast<std::uint64_t>(value < 0));
}
inline std::int64_t unzigzag(std::uint64_t value) {
    const auto magnitude = static_cast<std::int64_t>(value >> 1);
    return (value & 1) ? -magnitude - 1 : magnitude;
}
inline std::uint16_t entity_wire(std::uint16_t entity) {
    return static_cast<std::uint16_t>(static_cast<std::uint32_t>(entity) + 1);
}
inline std::uint16_t entity_value(std::uint16_t wire) {
    return static_cast<std::uint16_t>(static_cast<std::uint32_t>(wire) - 1);
}
struct Record {
    std::uint8_t data[max_record_bytes];
    std::size_t size = 0;
    void byte(std::uint8_t value) { data[size++] = value; }
    void variable(std::uint64_t value) {
        do {
            auto part = static_cast<std::uint8_t>(value & 0x7f);
            value >>= 7;
            byte(static_cast<std::uint8_t>(part | (value ? 0x80 : 0)));
        } while (value);
    }
    void fixed64(std::uint64_t bits) {
        for (unsigned i = 0; i < 8; ++i) byte(static_cast<std::uint8_t>(bits >> (8 * i)));
    }
};
struct Cursor {
    const std::uint8_t* data;
    std::size_t length, offset;
    Status error = Status::ok;
    bool byte(std::uint8_t& value) {
        if (error != Status::ok) return false;
        if (offset >= length) { error = Status::truncated; return false; }
        value = data[offset++]; return true;
    }
    bool variable(std::uint64_t& value) {
        value = 0;
        for (unsigned i = 0; i < 10; ++i) {
            std::uint8_t part;
            if (!byte(part)) return false;
            if (i == 9 && part > 1) { error = Status::overflow; return false; }
            value |= std::uint64_t(part & 0x7f) << (7 * i);
            if (!(part & 0x80)) {
                if (i && part == 0) { error = Status::noncanonical; return false; }
                return true;
            }
        }
        error = Status::overflow; return false;
    }
    bool bounded(std::uint64_t& value, std::uint64_t maximum) {
        if (!variable(value)) return false;
        if (value > maximum) { error = Status::overflow; return false; }
        return true;
    }
    bool fixed64(std::uint64_t& bits) {
        bits = 0;
        for (unsigned i = 0; i < 8; ++i) {
            std::uint8_t part;
            if (!byte(part)) return false;
            bits |= std::uint64_t(part) << (8 * i);
        }
        return true;
    }
};
} // namespace detail

template<std::size_t Capacity = max_store_bytes> class Writer {
    // Never zero the unused byte capacity. reset(false) does not write a header
    // or inspect events. The caller can skip even the logged-list loop when off.
    std::uint8_t bytes_[Capacity ? Capacity : 1];
    std::size_t size_;
    std::uint32_t count_;
    std::int32_t previous_id_;
    Status error_;
    bool enabled_;
    Status reject(Status value) { if (error_ == Status::ok) error_ = value; return error_; }
public:
    explicit Writer(bool enabled = false) { reset(enabled); }
    Status reset(bool enabled) {
        enabled_ = enabled; size_ = 0; count_ = 0; previous_id_ = 0; error_ = Status::ok;
        if (enabled) {
            if (Capacity < header_bytes) return reject(Status::capacity);
            std::memcpy(bytes_, header, header_bytes); size_ = header_bytes;
        }
        return error_;
    }
    bool enabled() const { return enabled_; }
    Status status() const { return error_; }
    std::size_t size() const { return size_; }
    std::uint32_t count() const { return count_; }
    const std::uint8_t* data() const { return bytes_; }
    Status write(const Event& event) {
        if (!enabled_) return Status::ok; // no encoding, field reads or appends
        if (error_ != Status::ok) return error_;
        const auto kind = static_cast<std::uint8_t>(event.origin.kind);
        if (kind > static_cast<std::uint8_t>(events::OriginKind::stack)) return reject(Status::invalid_origin);
        if (count_ == std::numeric_limits<std::uint32_t>::max()) return reject(Status::overflow);
        const auto real_bits = std::bit_cast<std::uint64_t>(event.real);
        const auto control = static_cast<std::uint8_t>(kind | (event.integer != 0 ? 4 : 0) |
            (real_bits != 0 ? 8 : 0) | (event.was_reflected ? 16 : 0) | (event.was_used ? 32 : 0) |
            (event.was_protected ? 64 : 0) | (event.was_resisted ? 128 : 0));
        detail::Record record;
        record.byte(control);
        record.fixed64(std::bit_cast<std::uint64_t>(event.timestamp));
        record.variable(detail::zigzag(std::int64_t(event.id) - std::int64_t(previous_id_)));
        record.variable(detail::zigzag(event.parent));
        record.variable(std::bit_cast<std::uint32_t>(event.type));
        record.variable(detail::zigzag(event.target));
        record.variable(detail::entity_wire(event.origin.entity));
        record.variable(detail::zigzag(event.origin.stack));
        record.variable(event.params);
        record.variable(detail::entity_wire(event.parameter_item));
        if (event.integer != 0) record.variable(detail::zigzag(event.integer));
        if (real_bits != 0) record.fixed64(real_bits);
        if (record.size > Capacity - size_) return reject(Status::capacity);
        // Commit only after the complete record fits; failure preserves the
        // preceding valid byte prefix, count and delta-ID state.
        std::memcpy(bytes_ + size_, record.data, record.size);
        size_ += record.size; ++count_; previous_id_ = event.id;
        return error_;
    }
    Status write_logged(const events::EventStore& store) {
        if (!enabled_) return Status::ok;
        if (error_ != Status::ok) return error_;
        if (store.error != events::Error::none || store.count > events::max_events ||
            store.logged_count > events::max_events) return reject(Status::invalid_state);
        for (std::uint32_t i = 0; i < store.logged_count; ++i) {
            const auto* event = store.get(store.logged[i]);
            if (!event) return reject(Status::invalid_state);
            if (write(*event) != Status::ok) return error_;
        }
        return error_;
    }
};

class Reader {
    const std::uint8_t* data_ = nullptr;
    std::size_t length_ = 0, offset_ = 0;
    std::uint32_t count_ = 0;
    std::int32_t previous_id_ = 0;
    Status error_ = Status::ok;
    Status reject(Status value) { if (error_ == Status::ok) error_ = value; return error_; }
public:
    Reader() = default;
    Reader(const std::uint8_t* data, std::size_t length) { reset(data, length); }
    Status reset(const std::uint8_t* data, std::size_t length) {
        data_ = data; length_ = length; offset_ = 0; count_ = 0; previous_id_ = 0; error_ = Status::ok;
        if (!data && length) return reject(Status::invalid_state);
        if (length < header_bytes) return reject(Status::truncated);
        for (unsigned i = 0; i < header_bytes - 1; ++i)
            if (data[i] != header[i]) return reject(Status::invalid_header);
        if (data[header_bytes - 1] != version) return reject(Status::unknown_version);
        offset_ = header_bytes; return error_;
    }
    Status status() const { return error_; }
    std::size_t position() const { return offset_; }
    std::uint32_t count() const { return count_; }
    bool at_end() const { return error_ == Status::ok && offset_ == length_ && length_ >= header_bytes; }
    Status read(Event& output) {
        if (error_ != Status::ok) return error_;
        if (!data_ || length_ < header_bytes) return reject(Status::invalid_state);
        if (offset_ == length_) return Status::end;
        if (count_ == std::numeric_limits<std::uint32_t>::max()) return reject(Status::overflow);
        detail::Cursor cursor{data_, length_, offset_};
        Event value{};
        std::uint8_t control;
        std::uint64_t bits, number;
        if (!cursor.byte(control)) return reject(cursor.error);
        const auto kind = control & 3;
        if (kind > static_cast<unsigned>(events::OriginKind::stack)) return reject(Status::invalid_origin);
        value.origin.kind = static_cast<events::OriginKind>(kind);
        if (!cursor.fixed64(bits)) return reject(cursor.error);
        value.timestamp = std::bit_cast<double>(bits);
        if (!cursor.variable(number)) return reject(cursor.error);
        const auto delta = detail::unzigzag(number);
        const auto low = std::int64_t(std::numeric_limits<std::int32_t>::min()) - previous_id_;
        const auto high = std::int64_t(std::numeric_limits<std::int32_t>::max()) - previous_id_;
        if (delta < low || delta > high) return reject(Status::overflow);
        value.id = static_cast<std::int32_t>(std::int64_t(previous_id_) + delta);
        if (!cursor.bounded(number, UINT32_MAX)) return reject(cursor.error);
        value.parent = static_cast<std::int32_t>(detail::unzigzag(number));
        if (!cursor.bounded(number, UINT32_MAX)) return reject(cursor.error);
        value.type = std::bit_cast<std::int32_t>(static_cast<std::uint32_t>(number));
        if (!cursor.bounded(number, UINT32_MAX)) return reject(cursor.error);
        value.target = static_cast<std::int32_t>(detail::unzigzag(number));
        if (!cursor.bounded(number, UINT16_MAX)) return reject(cursor.error);
        value.origin.entity = detail::entity_value(static_cast<std::uint16_t>(number));
        if (!cursor.bounded(number, UINT32_MAX)) return reject(cursor.error);
        value.origin.stack = static_cast<std::int32_t>(detail::unzigzag(number));
        if (!cursor.bounded(number, UINT32_MAX)) return reject(cursor.error);
        value.params = static_cast<std::uint32_t>(number);
        if (!cursor.bounded(number, UINT16_MAX)) return reject(cursor.error);
        value.parameter_item = detail::entity_value(static_cast<std::uint16_t>(number));
        if (control & 4) {
            if (!cursor.variable(number)) return reject(cursor.error);
            value.integer = detail::unzigzag(number);
            if (value.integer == 0) return reject(Status::noncanonical);
        }
        if (control & 8) {
            if (!cursor.fixed64(bits)) return reject(cursor.error);
            if (bits == 0) return reject(Status::noncanonical);
            value.real = std::bit_cast<double>(bits);
        }
        value.was_reflected = (control & 16) != 0; value.was_used = (control & 32) != 0;
        value.was_protected = (control & 64) != 0; value.was_resisted = (control & 128) != 0;
        output = value; offset_ = cursor.offset; previous_id_ = value.id; ++count_;
        return error_;
    }
};
} // namespace static_v1::compact_events
