// Exact Descriptor collection construction and the single Set membership
// consumer. No Item/numeric coercion, general Dict or runtime type dispatch.
descriptor_collections::DescriptorArray rule_descriptor_array_empty() {
    return rule_array_value(generated_descriptor_collections.make_array());
}
descriptor_collections::DescriptorSet rule_descriptor_set_empty() {
    return rule_array_value(generated_descriptor_collections.make_set());
}
void rule_descriptor_array_append(descriptor_collections::DescriptorArray array,DescriptorRef value) {
    rule_array_status(generated_descriptor_collections.append(array,value));
}
void rule_descriptor_set_insert(descriptor_collections::DescriptorSet set,DescriptorRef value) {
    rule_array_status(generated_descriptor_collections.append(set,value));
}
bool rule_descriptor_set_membership(DescriptorRef value,descriptor_collections::DescriptorSet set) {
    // Source `value in Null` is false. This does not open Null.has()/size().
    if(set.is_null())return false;
    return rule_array_value(descriptor_collections::has(set,value));
}
