// Typed flat arrays in this battle's arena. The generator binds only the two
// certified element families;no arbitrary value/Dict/reflection API is opened.

I64 rule_cell_table_size(CellTableView values) const noexcept {
    return static_cast<I64>(values.count);
}
CellView rule_cell_table_index(CellTableView values,I64 key) {
    const I64 count=static_cast<I64>(values.count);
    if(key<0)key+=count;
    if(key<0||key>=count) {
        // The Source Array returns Null outside its bounds. That value cannot
        // enter an admitted CellView sender;the empty payload is failure-only.
        stop(Domain::unsupported,849);return {};
    }
    return values.data[static_cast<std::size_t>(key)];
}
template<class T> T rule_array_value(arrays::Result<T> value) {
    if(!value) {
        const auto resource=value.status==arrays::Status::allocation_failure||
                            value.status==arrays::Status::capacity;
        stop(resource?Domain::capacity:Domain::unsupported,840+unsigned(value.status));
    }
    return value.value;
}
void rule_array_status(arrays::Status status) {
    if(status!=arrays::Status::ok) {
        const auto resource=status==arrays::Status::allocation_failure||status==arrays::Status::capacity;
        stop(resource?Domain::capacity:Domain::unsupported,840+unsigned(status));
    }
}
arrays::ItemArray rule_item_array_empty() {return rule_array_value(generated_item_arrays.make_empty());}
arrays::IntArray rule_int_array_empty() {return rule_array_value(generated_int_arrays.make_empty());}
arrays::IntArray rule_array_copy_int_view(I64EnumView values) {
    return rule_array_value(generated_int_arrays.make(std::span<const I64>{values.values,values.count}));
}
arrays::ItemArray rule_array_duplicate(arrays::ItemArray values) {
    return rule_array_value(generated_item_arrays.duplicate(values));
}
arrays::IntArray rule_array_duplicate(arrays::IntArray values) {
    return rule_array_value(generated_int_arrays.duplicate(values));
}
template<arrays::Element T> void rule_array_append(arrays::Ref<T> values,T value) {
    rule_array_status(arrays::append(values,value));
}
template<arrays::Element T> void rule_array_erase(arrays::Ref<T> values,T value) {
    rule_array_status(arrays::erase_first(values,value));
}
template<arrays::Element T> void rule_array_clear(arrays::Ref<T> values) {rule_array_status(arrays::clear(values));}
EntityId rule_item_array_pop_front(arrays::ItemArray values) {
    return rule_array_value(arrays::pop_front(values));
}
EntityId rule_item_array_pop_back(arrays::ItemArray values) {
    return rule_array_value(arrays::pop_back(values));
}
template<arrays::Element T> I64 rule_array_size(arrays::Ref<T> values) {return rule_array_value(arrays::size(values));}
template<arrays::Element T> bool rule_array_empty(arrays::Ref<T> values) {return rule_array_value(arrays::empty(values));}
template<arrays::Element T> bool rule_array_contains(arrays::Ref<T> values,T value) {
    return rule_array_value(arrays::contains(values,value));
}
template<arrays::Element T,class N> T rule_array_at(arrays::Ref<T> values,N key) {
    static_assert(numeric::is_scalar<N>);
    return rule_array_value(arrays::at(values,numeric::as_int(key)));
}
arrays::Capture<EntityId> rule_array_capture(arrays::ItemArray values) {
    // gd_iter_seq(Null) is an empty sequence. This foreach-only overload does
    // not change Null.size/empty or the numeric Array capture domain.
    return affected_array_cache::source_item_capture(values);
}
template<arrays::Element T> arrays::Capture<T> rule_array_capture(arrays::Ref<T> values) {
    return rule_array_value(arrays::capture(values));
}
