#include "../runtime/des_cache_key.hpp"
#include <cassert>
#include <cstdio>
#include <vector>

using namespace static_v1::kernel_runner::des_snapshot_detail;
using namespace static_v1::abi;

int main() {
    static_assert(sizeof(PairExtent) == 48);
    PackedItem item{};
    std::int16_t cells[4]{1, 2, 3, 4};
    item.n_occupied = 1;
    PackedSide rows[2]{};
    rows[0].items = &item;
    rows[0].n_items = 1;
    rows[0].cells_xy = cells;
    std::memcpy(rows + 1, rows, sizeof(*rows));
    const auto initial = PairExtent::prepare(rows, 0, nullptr);
    assert(initial.cell_pairs == 1);
    auto marker = initial;
    marker.digest ^= 1;
    assert(PairExtent::prepare(rows, 1, &marker).digest == marker.digest);
    assert(PairExtent::prepare(rows, 0, &marker).digest == initial.digest);
    // Even a scalar change invisible to numeric equality invalidates reuse.
    rows[1].health = -0.0;
    SideExtent expected;
    assert(compute_side_extent(rows[1], expected));
    assert(expected.digest != initial.digest);
    assert(PairExtent::prepare(rows, 1, &initial).digest == expected.digest);
    rows[1].health = 0.0;
    auto other = item;
    other.item_id++;
    rows[1].items = &other;
    assert(compute_side_extent(rows[1], expected));
    assert(expected.digest != initial.digest);
    assert(PairExtent::prepare(rows, 1, &initial).digest == expected.digest);
    // A new call may mutate the original backing without changing the header.
    cells[0]++;
    assert(PairExtent::prepare(rows, 0, nullptr).digest != initial.digest);
    item.occupied_off = 1;
    PairExtent sparse{PairExtent::prepare(rows, 0, nullptr), initial};
    SideExtent p, o;
    assert(!sparse.valid() && !sparse.player.digest);
    assert(!read_extents(rows[0], rows[1], &sparse, p, o));
    assert(!read_extents(rows[0], rows[1], nullptr, p, o));
    rows[0].items = nullptr;
    assert(PairExtent::prepare(rows, 0, nullptr).cell_pairs == PairExtent::invalid);
    PairExtent zero{};
    assert(zero.valid());
    std::vector<PairExtent> table;
    for (int n : {200, 65535, 65536, 200}) {
        table.clear();
        table.resize(n);
        assert(table.capacity() <= 65536);
    }
    std::printf("{\"passed\":true,\"row_bytes\":%zu,\"retained_bytes\":%zu}\n",
                sizeof(PairExtent), sizeof(PairExtent) * table.capacity());
}
