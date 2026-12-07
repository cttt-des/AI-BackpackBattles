// Optional members INSIDE kernel::Runtime. Global include:type_count_snapshot.hpp.
// Caller/consumer Source policy admits only fixed enum reads of the value snapshot.
type_counts::Snapshot rule_count_types_snapshot(EntityId self,arrays::ItemArray items) {
    (void)self;
    return type_counts::collect(items,[this](EntityId item) {
        // Actual receiver dispatch,never a mask/multiplicity/base-only shortcut.
        // The existing Null receiver branch returns a Null Array,not fresh[].
        return rule_dynamic_get_types(item);
    });
}
template<I64 Key> I64 rule_type_count_snapshot_at(const type_counts::Snapshot& snapshot) const {
    return type_counts::at<Key>(snapshot);
}
