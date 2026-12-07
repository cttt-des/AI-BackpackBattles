// Optional members INSIDE kernel::Runtime. Actual target bodies stay AST code.
// The fixed optional tables are complete for every cold-admitted whole kind.
void rule_external_add_bonus_random_buffs(EntityId receiver,I64 amount) {
    if(receiver==no_entity)return;
    if(const auto method=generated::dispatch_addBonusRandomBuffs<Runtime>[s.item(receiver).item_id])
        method(*this,receiver,amount);
}
void rule_external_add_bonus_block(EntityId receiver,I64 amount) {
    if(receiver==no_entity)return;
    if(const auto method=generated::dispatch_addBonusBlock<Runtime>[s.item(receiver).item_id])
        method(*this,receiver,amount);
}
