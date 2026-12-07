// Optional Runtime member. Caller lowering supplies two separate VIRTUAL
// character() results,then connects immediately,before the next two getters.
void rule_connect_character_buff(EntityId self,EntityId first,EntityId second,
                                 SignalKey key,MethodId callback) {
    // Only the authenticated Prepare domain has fixed Buff.signalName fields.
    // The second receiver selects that name;Null cannot be replaced with a
    // fabricated constant. The first receiver still keeps independent identity.
    if(s.phase!=battle::Phase::Prepare || second==no_entity) {
        stop(Domain::unsupported,851,self);return;
    }
    // Preserve duplicate append,first-registration SignalID,and Null emitter
    // registration using the existing Source-equivalent connection primitive.
    rule_connect_for_combat(self,rule_entity_emitter(first),key,callback);
}
