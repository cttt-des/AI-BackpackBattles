// Include inside Runtime. Only the authenticated RangerBag not/if condition
// may consume this Truth projection;generic Array.empty remains unchanged.
bool rule_bag_null_empty_truth(arrays::ItemArray values) const noexcept {
    // Source Null.empty() returns Null,whose truth is false. A real empty
    // Array returns Bool true;an existing nonempty Array returns Bool false.
    return !values.is_null() && values.node->length==0;
}
