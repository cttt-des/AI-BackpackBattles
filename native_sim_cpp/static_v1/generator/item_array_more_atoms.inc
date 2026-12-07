// Include INSIDE Runtime after array_atoms.inc. Item-only flat arrays;Source
// NativeTimerMutation watch effects stay outside the existing typed-array domain.
arrays::ItemArray rule_item_view_duplicate_more(const RuleItemView& values,bool deep=false) {
    (void)deep; // Frozen duplicate(deep) recursively copies only Array/Dict,not Item objects.
    const std::span<const EntityId> source=values.owns?
        std::span<const EntityId>(values.owned.data(),values.owned.size()):values.borrowed;
    return rule_array_value(generated_item_arrays.make(source));
}
arrays::ItemArray rule_item_array_duplicate_more(arrays::ItemArray values,bool deep) {
    (void)deep;
    return rule_array_duplicate(values); // Null stays Null;fresh live-prefix header otherwise.
}

void rule_item_array_append_more(arrays::ItemArray target,arrays::ItemArray source) {
    if(target.is_null()||source.is_null()||source.node->length==0)return;
    const auto old_length=target.node->length;
    const auto source_length=source.node->length; // self-append captures old prefix once
    const std::uint64_t combined=std::uint64_t(old_length)+source_length;
    if(combined>std::numeric_limits<std::uint32_t>::max()) {
        rule_array_status(arrays::Status::capacity);return;
    }
    try {
        // Only initialize new highwater slots;never shrink/clear an old tail.
        if(target.node->slots.size()<combined)target.node->slots.resize(static_cast<std::size_t>(combined));
        // Source header is stable even when target==source and resize moves
        // its buffer. Read through it after growth;never retain a stale data ptr.
        for(std::uint32_t n=0;n<source_length;++n)
            target.node->slots[std::size_t(old_length)+n]=source.node->slots[n];
        target.node->length=static_cast<std::uint32_t>(combined);
    } catch(const std::bad_alloc&) {rule_array_status(arrays::Status::allocation_failure);}
      catch(const std::length_error&) {rule_array_status(arrays::Status::capacity);}
}
void rule_item_array_append_view_more(arrays::ItemArray target,const RuleItemView& source) {
    if(target.is_null()||source.size()==0)return;
    // Materialize the readonly-view prefix before possible target growth.
    // This also remains safe if a future certified view aliases target slots.
    // It is one real extra private copy/header,not a claimed optimization.
    const auto snapshot=rule_item_view_duplicate_more(source);
    if(!good())return;
    rule_item_array_append_more(target,snapshot);
}
void rule_item_array_append_null_more(arrays::ItemArray) noexcept {}

void rule_item_array_math_shuffle_more(arrays::ItemArray values) {
    if(values.is_null()||values.node->length<2)return;
    // Frozen gd_rt.cpp shuffle_array:reverse Fisher-Yates on Math::rand.
    // CoreRng.shuffle is a different FORWARD/Core algorithm and is not bound.
    for(std::uint32_t i=values.node->length-1;i>0;--i) {
        const std::uint32_t j=s.rng.math.randi()%(i+1);
        std::swap(values.node->slots[i],values.node->slots[j]);
    }
}
void rule_core_shuffle_engine_item_more(CoreRngRef,arrays::ItemArray values) {
    // shuffleEngine calls exactly Array.shuffle,then only disabled trace work.
    // Explicit nonliteral tags are not admitted by the companion contract.
    rule_item_array_math_shuffle_more(values);
}
