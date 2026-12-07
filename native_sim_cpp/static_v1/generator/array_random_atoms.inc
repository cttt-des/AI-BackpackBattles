// Runtime fragment after array_atoms.inc/random_stack_atoms.inc. These local
// ordered records implement only the three Source stack-list algorithms;
// there is no generic Dictionary,Variant or separately owned Array store.
struct RuleCustomStackKey {
    I64 value=0;bool missing=false;
    friend bool operator==(RuleCustomStackKey,RuleCustomStackKey)=default;
};
struct RuleCustomStackValue {I64 value=0;bool missing=false;};
struct RuleCustomPrior {RuleCustomStackKey key;RuleCustomStackValue count;};
struct RuleCustomPicked {RuleCustomStackKey key;I64 count;};

RuleCustomStackValue rule_custom_stack_current(EntityId target,RuleCustomStackKey key) const noexcept {
    // These are the actual missing-Buff/Null receiver cases,not input guards.
    // Int-1 is a real Int key,distinct from an absent numeric Array element.
    if(target==no_entity||key.missing||key.value<100||key.value>110)return {0,true};
    return {s.characters[target].buff[std::size_t(key.value-100)].amount,false};
}
template<class N> I64 rule_custom_stack_int(N value) const noexcept {
    if constexpr(numeric_value::is_value<N>)return numeric_value::as_int(value);
    else if constexpr(std::is_same_v<N,std::nullptr_t>)return I64{0};
    else {static_assert(numeric::is_scalar<N>);return numeric::as_int(value);}
}
template<class N> F64 rule_custom_stack_float(N value) const noexcept {
    if constexpr(numeric_value::is_value<N>)return numeric_value::as_float(value);
    else if constexpr(std::is_same_v<N,std::nullptr_t>)return F64{0.0};
    else {static_assert(numeric::is_scalar<N>);return numeric::as_float(value);}
}
void rule_custom_pick_add(std::vector<RuleCustomPicked>& picked,RuleCustomStackKey key) {
    for(auto& row:picked)if(row.key==key) {row.count=numeric::add(row.count,I64{1});return;}
    picked.push_back({key,I64{1}});
}
std::vector<RuleCustomPrior> rule_custom_stack_snapshot(EntityId target,arrays::IntArray available) {
    std::vector<RuleCustomPrior> prior;
    // Wrapper ArrayNull means a fresh default101..107 list,not an empty list.
    const auto length=available.is_null()?std::uint32_t{7}:available.node->length;
    const arrays::Capture<I64> captured{available,length};
    for(std::uint32_t i=0;i<length;++i) {
        const I64 type=available.is_null()?I64{101}+i:arrays::captured_at_assume_in_range(captured,i);
        const RuleCustomStackKey key{type,false};
        const auto count=rule_custom_stack_current(target,key);
        bool found=false;
        for(auto& old:prior)if(old.key==key){old.count=count;found=true;break;}
        if(!found)prior.push_back({key,count}); // Dict duplicate overwrites,keeps first position
    }
    return prior;
}
RuleCustomStackKey rule_custom_pick_array(arrays::IntArray available) {
    const I64 length=available.is_null()?I64{7}:static_cast<I64>(available.node->length);
    const I64 index=integer(I64{0},numeric::sub(length,I64{1}));
    // Empty arrays still draw randi_range(0,-1);both possible accesses areNull.
    if(length==I64{0})return {0,true};
    return {available.is_null()?I64{101}+index:available.node->slots[std::size_t(index)],false};
}
void rule_custom_give_stack(EntityId self,EntityId target,RuleCustomStackKey key,I64 amount,EventId parent) {
    if(key.missing||key.value<100||key.value>110) {
        // giveStacks' actual unknown buffPower isNull. Its product isNull and
        // round(Null) isFloat+0;unknown buff receiver produces no event/draw.
        if(numeric::gt(amount,I64{0}))(void)numeric::round(F64{0.0});
        return;
    }
    (void)rule_random_stack_give(self,target,static_cast<std::int32_t>(key.value),amount,parent);
}
template<class N>
void rule_give_random_buffs_array(EntityId self,N raw_amount,EventId parent,arrays::IntArray available,
                                EntityId target=no_entity) {
    // The original numBuffs parameter has Int annotation,before all body reads.
    const I64 number=rule_custom_stack_int(raw_amount);
    if(target==no_entity)target=rule_character(self);
    std::vector<RuleCustomPicked> picked;
    for(I64 i=0;i<number;++i)rule_custom_pick_add(picked,rule_custom_pick_array(available));
    begin_delayed_logging();
    // Every selection is complete before the first synchronous application.
    // Private picked rows cannot alias the original mutable available Array.
    for(std::size_t i=0;i<picked.size();++i) {
        const auto entry=picked[i];rule_custom_give_stack(self,target,entry.key,entry.count,parent);
    }
    flush_logging(); // including no choices/nonpositive number
}
template<class N>
void rule_give_least_buffs_array(EntityId self,N amount,EntityId target,EventId parent,arrays::IntArray available) {
    if constexpr(numeric_value::is_value<N>) {
        numeric_value::visit(amount,[&](auto value){rule_give_least_buffs_array(self,value,target,parent,available);});
    } else {
        if(target==no_entity)target=rule_character(self);
        auto prior=rule_custom_stack_snapshot(target,available);
        std::vector<RuleCustomPicked> picked;
        if constexpr(!std::is_same_v<N,std::nullptr_t>) {
            static_assert(numeric::is_scalar<N>);
            using Counter=decltype(numeric::sub(amount,I64{1}));
            Counter left=amount; // Bool first subtraction isFloat;0/1 promotion is exact
            while(numeric::gt(left,I64{0})) {
                I64 least=10000;std::vector<RuleCustomStackKey> candidates;
                for(const auto entry:prior) {
                    if(entry.count.missing)continue; // Source Null<10000 andNull==10000 false
                    if(numeric::lt(entry.count.value,least)) {
                        least=entry.count.value;candidates.clear();candidates.push_back(entry.key);
                    } else if(numeric::eq(entry.count.value,least))candidates.push_back(entry.key);
                }
                const I64 index=integer(0,I64(candidates.size())-I64{1});
                const auto key=candidates.empty()?RuleCustomStackKey{0,true}:candidates[std::size_t(index)];
                rule_custom_pick_add(picked,key);
                bool found=false;
                for(auto& row:prior)if(row.key==key) {
                    // Null-valued integer keys cannot have been selected. The
                    // newly inserted Null key starts atInt1 via dictAdd'sInt0.
                    row.count={numeric::add(row.count.value,I64{1}),false};found=true;break;
                }
                if(!found)prior.push_back({key,{I64{1},false}});
                left=numeric::sub(left,I64{1});
            }
        }
        // Inherit existing logging mode;Source does NOT start/flush delayed mode.
        for(std::size_t i=0;i<picked.size();++i) {
            const auto entry=picked[i];rule_custom_give_stack(self,target,entry.key,entry.count,parent);
        }
    }
}
template<class N>
EventId rule_remove_most_apply(EntityId self,RuleCustomStackKey key,N amount,bool used,EventId parent) {
    const auto receiver=used?rule_character(self):rule_opponent(self); // Source resolves again
    if(receiver==no_entity)return no_event; // Null call skips callee Int coercion
    const I64 count=rule_custom_stack_int(amount); // before missing-Buff lookup
    if(key.missing||key.value<100||key.value>110)return no_event;
    const auto type=static_cast<std::int32_t>(key.value);
    const auto result=used?stacks.use(*this,static_cast<std::uint8_t>(receiver),type,count,self,parent):
                           stacks.lose(*this,static_cast<std::uint8_t>(receiver),type,count,self,parent,false);
    if(!result)stop(Domain::buff,unsigned(result.status),self);
    return result.event;
}
template<class N>
EventId rule_remove_most_buffs_array(EntityId self,N amount,EventId parent,bool used,arrays::IntArray available) {
    if constexpr(numeric_value::is_value<N>) {
        return numeric_value::visit(amount,[&](auto value){return rule_remove_most_buffs_array(self,value,parent,used,available);});
    } else {
        const auto target=used?rule_character(self):rule_opponent(self);
        const auto prior=rule_custom_stack_snapshot(target,available);
        I64 maximum=0;std::vector<RuleCustomStackKey> candidates;
        for(const auto entry:prior) {
            if(entry.count.missing)continue;
            if(numeric::eq(entry.count.value,maximum))candidates.push_back(entry.key);
            else if(numeric::gt(entry.count.value,maximum)) {
                maximum=entry.count.value;candidates.clear();candidates.push_back(entry.key);
            }
        }
        const I64 index=integer(0,I64(candidates.size())-I64{1});
        const auto key=candidates.empty()?RuleCustomStackKey{0,true}:candidates[std::size_t(index)];
        const auto current=rule_custom_stack_current(target,key); // live Source getStacks
        if(current.missing) {
            // gd_min(any numeric orNull,Null) converts both toFloat. The real
            // missing value isnot anInt0;keep conversion and selectedzero sign.
            const F64 remove=numeric::min(rule_custom_stack_float(amount),F64{0.0});
            if(numeric::eq(remove,I64{0}))return no_event;
            return rule_remove_most_apply(self,key,remove,used,parent);
        }
        if constexpr(std::is_same_v<N,std::nullptr_t>) {
            const F64 remove=numeric::min(F64{0.0},numeric::as_float(current.value));
            if(numeric::eq(remove,I64{0}))return no_event;
            return rule_remove_most_apply(self,key,remove,used,parent);
        } else {
            static_assert(numeric::is_scalar<N>);
            const auto remove=numeric::min(amount,current.value);
            if(numeric::eq(remove,I64{0}))return no_event;
            return rule_remove_most_apply(self,key,remove,used,parent);
        }
    }
}
