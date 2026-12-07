// The exact omitted-own-Source getMinDamage consumer. Both placed and socket
// nongem factory objects retain Source hasCharacter=placed (setup is nonnull).
I64 rule_dark_lantern_min_damage(EntityId self) {
    const auto& item=s.item(self);
    if(item.placed)return damage::item_damage_bound(*this,self,item.damage_source,false);
    return damage::item_damage_bound_with_character<false>(*this,self,item.damage_source,false);
}
