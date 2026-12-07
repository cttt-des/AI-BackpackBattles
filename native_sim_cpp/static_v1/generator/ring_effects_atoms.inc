// Include INSIDE Runtime; ring_effects.hpp must be included outside Runtime.
// These pools are one battle workspace. Old refs/captures expire on reset.
ring_effects::EffectStore generated_ring_effect_records;
ring_effects::ArrayStore generated_ring_effect_arrays;
ring_effects::MapStore generated_ring_effect_maps;

void rule_ring_effects_reset() noexcept {
    generated_ring_effect_maps.reset();
    generated_ring_effect_arrays.reset();
    generated_ring_effect_records.reset();
}
template<class T> T rule_ring_effect_value(ring_effects::Result<T> result) {
    if(!result) {
        const auto resource=result.status==ring_effects::Status::allocation_failure ||
                            result.status==ring_effects::Status::capacity;
        stop(resource?Domain::capacity:Domain::unsupported,1130+unsigned(result.status));
    }
    return result.value;
}
void rule_ring_effect_status(ring_effects::Status status) {
    if(status!=ring_effects::Status::ok) {
        const auto resource=status==ring_effects::Status::allocation_failure || status==ring_effects::Status::capacity;
        stop(resource?Domain::capacity:Domain::unsupported,1130+unsigned(status));
    }
}
ring_effects::EffectRef rule_ring_effect_new() {return rule_ring_effect_value(generated_ring_effect_records.make());}
I64 rule_ring_effect_stack(ring_effects::EffectRef effect) {return rule_ring_effect_value(generated_ring_effect_records.stack(effect));}
I64 rule_ring_effect_trigger(ring_effects::EffectRef effect) {return rule_ring_effect_value(generated_ring_effect_records.trigger(effect));}
void rule_ring_effect_set_stack(ring_effects::EffectRef effect,I64 value) {rule_ring_effect_status(generated_ring_effect_records.set_stack(effect,value));}
void rule_ring_effect_set_trigger(ring_effects::EffectRef effect,I64 value) {rule_ring_effect_status(generated_ring_effect_records.set_trigger(effect,value));}
ring_effects::EffectArray rule_ring_effect_array_empty() {return rule_ring_effect_value(generated_ring_effect_arrays.make_empty());}
ring_effects::EffectArray rule_ring_effect_array_duplicate(ring_effects::EffectArray values) {return rule_ring_effect_value(generated_ring_effect_arrays.duplicate(values));}
void rule_ring_effect_array_append(ring_effects::EffectArray values,ring_effects::EffectRef value) {rule_ring_effect_status(ring_effects::append(values,value));}
void rule_ring_effect_array_append_array(ring_effects::EffectArray values,ring_effects::EffectArray source) {rule_ring_effect_status(ring_effects::append_array(values,source));}
void rule_ring_effect_array_remove(ring_effects::EffectArray values,I64 index) {rule_ring_effect_status(ring_effects::remove_at(values,index));}
void rule_ring_effect_array_clear(ring_effects::EffectArray values) {rule_ring_effect_status(ring_effects::clear(values));}
ring_effects::EffectRef rule_ring_effect_array_at(ring_effects::EffectArray values,I64 index) {return rule_ring_effect_value(ring_effects::at(values,index));}
I64 rule_ring_effect_array_size(ring_effects::EffectArray values) {return rule_ring_effect_value(ring_effects::size(values));}
bool rule_ring_effect_array_empty_test(ring_effects::EffectArray values) {return rule_ring_effect_value(ring_effects::empty(values));}
bool rule_ring_effect_array_contains(ring_effects::EffectArray values,ring_effects::EffectRef value) {return rule_ring_effect_value(ring_effects::contains(values,value));}
ring_effects::Capture rule_ring_effect_array_capture(ring_effects::EffectArray values) {return rule_ring_effect_value(ring_effects::capture(values));}
ring_effects::EffectMap rule_ring_effect_map_empty() {return rule_ring_effect_value(generated_ring_effect_maps.make_empty());}
bool rule_ring_effect_map_contains(ring_effects::EffectMap values,I64 key) {return rule_ring_effect_value(ring_effects::map_contains(values,key));}
ring_effects::EffectArray rule_ring_effect_map_get(ring_effects::EffectMap values,I64 key) {return rule_ring_effect_value(ring_effects::map_get(values,key));}
void rule_ring_effect_map_clear(ring_effects::EffectMap values) {rule_ring_effect_status(ring_effects::clear(values));}
void rule_ring_effect_dict_append(ring_effects::EffectMap values,I64 key,ring_effects::EffectRef effect) {
    rule_ring_effect_status(ring_effects::dict_append(values,key,effect,generated_ring_effect_arrays));
}
