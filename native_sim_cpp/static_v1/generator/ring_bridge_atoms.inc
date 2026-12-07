// Typed cold input and flat IntArray operations. Ring callbacks stay generated.
I64 rule_ring_packed_trigger(abi::PackedEffect value) const noexcept {return I64{value.trigger_type};}
I64 rule_ring_packed_stack(abi::PackedEffect value) const noexcept {return I64{value.stack_type};}
bool rule_ring_inventory_present(InventoryRef inventory) const noexcept {return inventory.side!=-1;}
void rule_ring_inventory_type_changed(InventoryRef inventory,EntityId changed) {
    // The original field is the changed self's sole installed side grid.
    // A Source Null void receiver skips the call after arguments evaluated.
    if(inventory.side<0)return;
    rule_dynamic_inventory_type_changed(changed);
}
I64 rule_ring_stack_type(I64 stack) {
    if(stack<101||stack>110){stop(Domain::unsupported,1150);return 0;}
    return ring_effects::source_stack_types[std::size_t(stack-101)];
}
bool rule_ring_int_contains(arrays::IntArray values,I64 value) {
    return rule_array_value(arrays::contains(values,value));
}
arrays::IntArray rule_ring_int_concat(arrays::IntArray left,arrays::IntArray right) {
    // Both original operands are fresh/annotated non-null Arrays in this exact
    // Source method. Preserve ordering and duplicates in a distinct header.
    const auto first=arrays::capture(left);
    if(!first){(void)rule_array_value(first);return {};}
    const auto second=arrays::capture(right);
    if(!second){(void)rule_array_value(second);return {};}
    const auto made=generated_int_arrays.make_empty();
    if(!made){(void)rule_array_value(made);return {};}
    const auto result=made.value;
    for(std::uint32_t i=0;i<first.value.length;++i) {
        const auto status=arrays::append(result,arrays::captured_at_assume_in_range(first.value,i));
        if(status!=arrays::Status::ok){rule_array_status(status);return {};}
    }
    for(std::uint32_t i=0;i<second.value.length;++i) {
        const auto status=arrays::append(result,arrays::captured_at_assume_in_range(second.value,i));
        if(status!=arrays::Status::ok){rule_array_status(status);return {};}
    }
    return result;
}
