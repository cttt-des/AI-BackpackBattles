// Include INSIDE Runtime after array_atoms.inc. Source Array + Array creates
// one fresh header; readonly views are copied left then right into that header.
arrays::ItemArray rule_item_view_concat(const RuleItemView& left,const RuleItemView& right) {
    const std::uint64_t left_length=left.size();
    const std::uint64_t right_length=right.size();
    const std::uint64_t combined=left_length+right_length;
    // Entry-certified source is the two top-level inventories (at most64 each).
    const auto result=rule_item_array_empty(); // fresh even when both inputs empty
    if(result.is_null())return {};
    try {
        auto& slots=result.node->slots;
        if(slots.size()<combined)slots.resize(static_cast<std::size_t>(combined));
        // Result is a fresh node; no input storage is mutated or invalidated.
        // Preserve every entity, including duplicates and typed Null elements.
        for(std::size_t n=0;n<left_length;++n)slots[n]=left[n];
        for(std::size_t n=0;n<right_length;++n)slots[left_length+n]=right[n];
        result.node->length=static_cast<std::uint32_t>(combined);
    } catch(const std::bad_alloc&) {rule_array_status(arrays::Status::allocation_failure);}
      catch(const std::length_error&) {rule_array_status(arrays::Status::capacity);}
    return result;
}
