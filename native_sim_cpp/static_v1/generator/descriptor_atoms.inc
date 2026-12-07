// Optional readonly CoreItemData scalar fragment. Include INSIDE Runtime after
// host_methods.inc. Descriptor identity/registration stays in the existing
// DescriptorRef helpers; no object allocation, string lookup or mutable view.

template<auto Member,class Scalar>
Scalar rule_descriptor_scalar(DescriptorRef descriptor,Scalar placeholder_default) {
    static_assert(numeric::is_scalar<Scalar>);
    // get_prop(Null,field) is source Null. A fixed scalar result must fail,
    // never turn this placeholder return payload into an accepted numeric zero.
    if(descriptor.is_null()) {
        stop(Domain::unsupported,967);
        return placeholder_default;
    }
    // An unregistered named Book descriptor is a REAL nonnull CoreItemData
    // object made by new().fromDict({name,identifier}). It has the exact source
    // defaults,not the metadata of the currently unregistered wire kind.
    if(!descriptor.full)return placeholder_default;
    // Full keys are sealed registered wire kinds. No repeated key/range/finite
    // guards belong here. Registry mutation/reflection is outside this view.
    const auto& metadata=catalog::item_meta(static_cast<catalog::ItemKind>(descriptor.key));
    // minDam/maxDam/block are Int32 registrations exactly stored as catalog
    // Double;only those three require an exact representable Double->I64 cast.
    // Other attributes retain their source Int/Float/Bool tag via Scalar.
    return static_cast<Scalar>(metadata.*Member);
}
