// Optional members INSIDE kernel::Runtime. Exact flat families;
// fixed Family constraints do not admit mixed dictionaries or numeric coercion.

void rule_dict_status(dicts::Status status) {
    if(status==dicts::Status::ok)return;
    // One sticky failure covers all Stores and key-snapshot allocation.
    // Subsequent operations cannot clear it or allocate more headers.
    if(generated_dict_status==dicts::Status::ok)generated_dict_status=status;
    const auto first=generated_dict_status;
    const bool resource=first==dicts::Status::allocation_failure||first==dicts::Status::capacity;
    stop(resource?Domain::capacity:Domain::unsupported,860+unsigned(first));
}
template<class T> static T rule_dict_failure_payload() {
    // Failure-only return;Runtime.good() is false. In particular never invent
    // Character0 as an object result after a failed resource operation.
    if constexpr(std::is_same_v<T,EntityId>)return no_entity;
    else return T{};
}
template<class T> T rule_dict_value(dicts::Result<T> result) {
    if(generated_dict_status!=dicts::Status::ok)return rule_dict_failure_payload<T>();
    if(!result) {rule_dict_status(result.status);return rule_dict_failure_payload<T>();}
    return result.value;
}
bool rule_dict_ready() const noexcept {return generated_dict_status==dicts::Status::ok;}

void reset_generated_dict_runtime() {
    // Store.reset does not free retained capacity or clear spare slots. All
    // Source Refs expire at this per-battle boundary,without a hot epoch check.
    context_cube_advanced={};
    context_rope_speedups={};
    generated_item_dicts.reset();generated_float_dicts.reset();
    generated_item_index_dicts.reset();generated_item_bool_dicts.reset();
    generated_rope_float_dicts.reset();
    generated_dict_status=dicts::Status::ok;
    context_cube_advanced=rule_dict_value(generated_item_dicts.make_empty());
}
const dicts::ItemDict rule_context_cube_advanced(ContextRef) const noexcept {
    return context_cube_advanced;
}
dicts::ItemFloatDict rule_rope_ledger_ref() {
    // An unmaterialized private header represents the Context's fresh empty
    // Dictionary. Only exact Rope bridges may observe it;there is no generic
    // Null-as-empty dictionary rule. The closed Source has no escaping alias,
    // identity/iteration observer or other writer. Unused battles allocate no
    // Rope header or per-item ledger entries.
    if(context_rope_speedups.is_null()&&rule_dict_ready())
        context_rope_speedups=rule_dict_value(generated_rope_float_dicts.make_empty());
    return context_rope_speedups;
}
void clear_context_rope_speedups() {
    // In-place clear after all item ends,including Rope's timer stop/target
    // reset. Preserve the actual Context header until the next battle reset.
    rule_dict_clear(context_rope_speedups);
}

dicts::ItemDict rule_item_dict_empty() {
    if(!rule_dict_ready())return {};
    return rule_dict_value(generated_item_dicts.make_empty());
}
dicts::FloatDict rule_float_dict_empty() {
    if(!rule_dict_ready())return {};
    return rule_dict_value(generated_float_dicts.make_empty());
}

dicts::ItemIndexDict rule_item_index_dict_empty() {
    if(!rule_dict_ready())return {};
    return rule_dict_value(generated_item_index_dicts.make_empty());
}
dicts::ItemBoolDict rule_item_bool_dict_empty() {
    if(!rule_dict_ready())return {};
    return rule_dict_value(generated_item_bool_dicts.make_empty());
}

dicts::ItemIndexDict rule_array_as_index_dict(CoreUtilRef,arrays::ItemArray array) {
    // CoreUtil.gd:225-230 / frozen shard_07.cpp:2097-2112. A NEW Dictionary
    // precedes size evaluation. The range bound is captured once;each indexed
    // read observes the current Array header. There are no callbacks in set.
    auto result=rule_item_index_dict_empty();
    if(!rule_dict_ready())return {};
    // Null.size() is Source Null and gd_iter_seq(Null) is empty. This exact
    // producer still returns a fresh Dict;it does not open Null Array getters.
    const std::uint32_t count=array.is_null()?0u:array.node->length;
    for(std::uint32_t index=0;index<count;++index) {
        // ItemArray indexing always has a typed result,including source Null.
        const EntityId key=arrays::at(array,I64{index}).value;
        rule_dict_set(result,key,I64{index});
        if(!rule_dict_ready())return {}; // Explicit resource failure,not a partial success.
    }
    return result;
}

template<class V> requires (std::is_same_v<V,I64>||std::is_same_v<V,bool>)
bool rule_item_dict_origin_in(OriginRef origin,dicts::Ref<EntityId,V> dict) {
    // gd_in (gd_rt.cpp:778) is false on a Null haystack. This operator is
    // distinct from a fixed Bool .has() call on Null,which remains unsupported.
    if(!rule_dict_ready()||dict.is_null())return false;
    // An Int-origin never equals an object key,even if its integer happens to
    // equal an EntityId. None may equal the legitimate object-Null key.
    if(origin.kind==events::OriginKind::stack)return false;
    const auto& node=*dict.node;
    for(std::uint32_t index=0;index<node.length;++index)
        if(static_v1::origin_equal_entity(origin,node.slots[index].key))return true;
    return false;
}
template<class K,class V> requires dicts::Family<K,V>
void rule_dict_set(dicts::Ref<K,V> dict,K key,V value) {
    // Source operands have ALREADY been evaluated by generated ANF. Exact V
    // copy here performs no I64->F64 coercion,rounding,FP arithmetic or RNG.
    if(rule_dict_ready())rule_dict_status(dicts::set(dict,key,value));
}
EntityId rule_dict_lookup(dicts::ItemDict dict,EntityId key) {
    if(!rule_dict_ready())return no_entity;
    // Source index/get without default:missing OR Null receiver yields Null.
    return rule_dict_value(dicts::get_item(dict,key));
}
F64 rule_dict_lookup(dicts::FloatDict dict,I64 key) {
    if(!rule_dict_ready())return F64{};
    // A missing Float is Source Null,not F64 zero:fail the admitted run.
    return rule_dict_value(dicts::lookup(dict,key));
}
EntityId rule_dict_get_or(dicts::ItemDict dict,EntityId key,EntityId fallback) {
    if(!rule_dict_ready())return no_entity;
    // Source call(Null,"get",key,fallback) returns Null WITHOUT invoking get.
    // The fallback expression was still evaluated by the caller before this.
    if(dict.is_null())return no_entity;
    return rule_dict_value(dicts::get_or(dict,key,fallback));
}
F64 rule_dict_get_or(dicts::FloatDict dict,I64 key,F64 fallback) {
    if(!rule_dict_ready())return F64{};
    // Only a real Dict missing a key selects the supplied F64 default. A Null
    // receiver cannot enter a successful F64 result;there is no Null=0 rule.
    return rule_dict_value(dicts::get_or(dict,key,fallback));
}
template<class K,class V> requires dicts::Family<K,V>
bool rule_dict_contains(dicts::Ref<K,V> dict,K key) {
    if(!rule_dict_ready())return false;
    return rule_dict_value(dicts::contains(dict,key));
}
template<class K,class V> requires dicts::Family<K,V>
I64 rule_dict_size(dicts::Ref<K,V> dict) {
    if(!rule_dict_ready())return I64{};
    return rule_dict_value(dicts::size(dict));
}
template<class K,class V> requires dicts::Family<K,V>
bool rule_dict_empty(dicts::Ref<K,V> dict) {
    if(!rule_dict_ready())return false;
    return rule_dict_value(dicts::empty(dict));
}
template<class K,class V> requires dicts::Family<K,V>
void rule_dict_clear(dicts::Ref<K,V> dict) {
    if(rule_dict_ready())rule_dict_status(dicts::clear(dict));
}
template<class K,class V> requires dicts::Family<K,V>
bool rule_dict_erase(dicts::Ref<K,V> dict,K key) {
    if(!rule_dict_ready())return false;
    // The frozen real-Dict method returns true even for an absent key. Null
    // yields Source Null,which is not an admitted successful Bool result.
    return rule_dict_value(dicts::erase(dict,key));
}
arrays::ItemArray rule_dict_keys(dicts::ItemDict dict) {
    if(!rule_dict_ready())return {};
    return rule_dict_value(dicts::keys(dict,generated_item_arrays));
}
arrays::IntArray rule_dict_keys(dicts::FloatDict dict) {
    if(!rule_dict_ready())return {};
    return rule_dict_value(dicts::keys(dict,generated_int_arrays));
}
void clear_context_cube_advanced() {
    // Clear content IN PLACE. Any item-held alias sees the same emptied Node;
    // unrelated per-item FloatDict headers survive until next battle reset.
    rule_dict_clear(context_cube_advanced);
}
