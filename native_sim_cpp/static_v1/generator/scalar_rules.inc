// Generated scalar storage; do not hand-maintain one pool per item.
generated::ScalarStorage scalar_storage;
std::vector<std::uint16_t> scalar_actual_kinds;
template<class Declaring,class Leaf> Declaring& scalar_rule(EntityId self) {
    return scalar_storage.template get<Declaring,Leaf>(self-2);
}
void reset_generated_scalar_rules() {
    scalar_actual_kinds.clear();
    for(const auto& side:s.sides)for(const auto& item:side.input.items) {
        if(item.storage)continue;
        scalar_actual_kinds.push_back(static_cast<std::uint16_t>(item.item_id));
        for(std::int32_t slot=0;slot<item.n_gems;++slot)if(item.gems[slot]>=0)
            scalar_actual_kinds.push_back(static_cast<std::uint16_t>(item.gems[slot]));
    }
    if(!scalar_storage.reset(scalar_actual_kinds))stop(Domain::capacity,207);
}
void initialize_generated_scalar_rules(EntityId self) {
    const auto kind=std::size_t(s.item(self).item_id);
    if(kind>=generated::scalar_initializers<Runtime>.size()||!generated::scalar_initializers<Runtime>[kind]) {
        stop(Domain::unsupported,208,self);return;
    }
    generated::scalar_initializers<Runtime>[kind](*this,self);
}

