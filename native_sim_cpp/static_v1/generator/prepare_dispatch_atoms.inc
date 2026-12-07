// Actual common CoreItem.prepare body,also included by its narrow pipeline
// component. The cache method has one real Source override (Recombobulator).
void rule_base_prepare(EntityId self) {
    generated::dispatch_cacheAffectedItemsForCombat<Runtime>[s.item(self).item_id](*this,self);
    if(!good())return;
    auto& i=s.item(self);i.chance_rng.reset();i.damage_range_rng.drift=0.0;
    rule_gems(self,[this](EntityId gem){rule_prepare(gem);});
    generated::dispatch_onPrepare<Runtime>[i.item_id](*this,self);
}
