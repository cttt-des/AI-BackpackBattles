// Inside Runtime after generated::dispatch_consume is declared. The generated
// function is the ACTUAL CoreItem.consume AST with normal virtual resolution.
void rule_consume(EntityId self,DamageId result=no_damage,bool play_animation=true) {
    generated::dispatch_consume<Runtime>[s.item(self).item_id](*this,self,result,play_animation);
}
void rule_after_effect_finished(EntityId self,bool consume_item=true) {
    set_cooldown_active(self,false);show_cooldown(self,0.0,true);
    if(consume_item)rule_consume(self);
}
