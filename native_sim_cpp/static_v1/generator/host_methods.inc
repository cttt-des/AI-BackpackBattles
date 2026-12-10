// Included INSIDE static_v1::kernel::Runtime,after rules.hpp is included.
// Initial Wave1 Host bridge: source CoreItem/Item/Bag atoms,not item rules.
// Item bodies and leaf overrides are generated from the frozen AST.
// Entrance must certify generated::body_closed for every item/gem before ready.
// reset_generated_rules() runs once after BattleState.begin and before assembly.
// Source-ready RNG is already owned by lifecycle::create_item;do not repeat it.
// Current whole-item admission remains false until ROOT's runtime integration
// and semantic fixtures accept these boundaries. No native result is asserted.

#include "serpent_mana_stack_atoms.inc"

ActiveStorage<DamageId> generated_source_handles;
using Construction::rule;

// Source getAffectedItems returns a fresh array before prepare,but a borrowed
// cached array afterwards. Copies preserve immutable-view semantics;fresh
// results own only their actual matching entities,never a maximum-sized pool.
struct RuleItemView {
    std::span<const EntityId> borrowed{};
    std::vector<EntityId> owned;
    bool owns=false;
    RuleItemView()=default;
    RuleItemView(std::span<const EntityId> values):borrowed(values){}
    std::size_t size() const { return owns?owned.size():borrowed.size(); }
    EntityId operator[](std::size_t index) const { return owns?owned[index]:borrowed[index]; }
};
template<class N> EntityId rule_item_view_index(const RuleItemView& view,N key) const {
    I64 index=numeric::as_int(key);
    const I64 length=static_cast<I64>(view.size());
    if(index<0)index=numeric::add(index,length);
    // These are the source Array.get_idx semantics,not a redundant domain scan.
    if(index<0||static_cast<std::uint64_t>(index)>=view.size())return no_entity;
    return view[static_cast<std::size_t>(index)];
}

void reset_generated_rules() {
    generated_source_handles.reset(s.items.size(),[](DamageId& value,std::size_t) { value=no_damage; });
}

template<Field F> typename FieldTraits<F>::type& field(EntityId self) {
    static_assert(F==Field::damage_source,"unbound generated field");
    return generated_source_handles[self-2];
}
catalog::ItemKind rule_kind(EntityId self) const {
    return static_cast<catalog::ItemKind>(s.item(self).item_id);
}
EntityId rule_entity_emitter(EntityId entity) const { return event.bus.entity_emitter(entity); }
void rule_bus_emit_item(CoreBusRef,EntityId source,SignalKey signal,EntityId payload) {
    EventArgs args;args.origin=payload;
    // CoreEventBus.emitSignal retains delayed logging/dispatch ordering and
    // Source Null emitter semantics;do not bypass it through bus.impl.emit.
    event.emit(*this,source,signal,no_event,args);
    if(event.error!=events::Error::none)stop(Domain::event,unsigned(event.error),source);
}
void rule_bus_emit_damage(CoreBusRef,EntityId source,SignalKey signal,DamageId payload) {
    EventArgs args;args.damage=payload;
    event.emit(*this,source,signal,no_event,args);
    if(event.error!=events::Error::none)stop(Domain::event,unsigned(event.error),source);
}
void rule_bus_emit_event(CoreBusRef,EntityId source,SignalKey signal,EventId payload) {
    EventArgs args;args.event=payload;
    event.emit(*this,source,signal,no_event,args);
    if(event.error!=events::Error::none)stop(Domain::event,unsigned(event.error),source);
}
EntityId rule_combat_emitter() const { return event.bus.combat_emitter(); }
EntityId rule_context_emitter() const { return event.bus.context_emitter(); }
void rule_connect_for_combat(EntityId self,EntityId emitter,SignalKey key,MethodId method) {
    // Source receiver is self;emitter's object domain was resolved separately
    // by typed lowering. A literal Null maps to the reserved Null slot,not to
    // legacy no_entity/combat. Preserve duplicate connections and first-key ID.
    if(!event.bus.connect(emitter,key,self,method))stop(Domain::event,unsigned(event.bus.error),self);
}
void rule_connect_opponent_debuff(EntityId self,EntityId first,EntityId second,
                                  SignalKey key,MethodId method) {
    // This Source helper is admitted only during preparation with a real
    // second opponent:Null.getStackChangedSignalName is not a fixed name.
    if(s.phase!=battle::Phase::Prepare||second==no_entity) {
        stop(Domain::unsupported,850,self);return;
    }
    rule_connect_for_combat(self,rule_entity_emitter(first),key,method);
}
rule_timers::TimerId rule_new_item_timer(EntityId self,rule_timers::NameKey name,MethodId method,bool multi=false) {
    const auto result=generated_timers.new_item_timer(*this,self,name,method,multi);
    if(!result) {stop(Domain::rule,230+unsigned(result.status),self);return rule_timers::no_timer;}
    return result.id;
}
rule_timers::TimerId rule_get_timer(EntityId self,rule_timers::NameKey name) {
    const auto id=generated_timers.get_timer(self,name);
    if(generated_timers.status()!=rule_timers::Status::ok)
        stop(Domain::rule,230+unsigned(generated_timers.status()),self);
    return id; // missing lookup is source Null,not an error or timer0
}
void rule_check_timer_status(rule_timers::Status status) {
    if(status!=rule_timers::Status::ok)stop(Domain::rule,230+unsigned(status));
}
void rule_timer_start(rule_timers::TimerId timer) {
    if(timer!=rule_timers::no_timer)rule_check_timer_status(generated_timers.start(*this,timer));
}
template<class N> void rule_timer_start(rule_timers::TimerId timer,N duration) {
    // A null receiver skips callee argument coercion. Caller expression effects
    // have already run in ANF;do not invent a Float conversion for call(Null).
    if(timer!=rule_timers::no_timer)
        rule_check_timer_status(generated_timers.start(*this,timer,numeric::as_float(duration)));
}
void rule_timer_start_null(rule_timers::TimerId timer) {
    if(timer!=rule_timers::no_timer)rule_check_timer_status(generated_timers.start_null(*this,timer));
}
void rule_timer_stop(rule_timers::TimerId timer) {
    if(timer!=rule_timers::no_timer)rule_check_timer_status(generated_timers.stop(*this,timer));
}
template<class N> void rule_timer_set_wait_time(rule_timers::TimerId timer,N duration) {
    if(timer!=rule_timers::no_timer)
        rule_check_timer_status(generated_timers.set_wait_time(timer,numeric::as_float(duration)));
}
const rule_timers::Timer* rule_timer_state(rule_timers::TimerId timer) {
    const auto* state=generated_timers.state(timer);
    // Null.getter returns source Null,not a numeric/bool value. That nullable
    // result domain is not admitted by these fixed-result getter signatures.
    if(!state)stop(Domain::unsupported,238);
    return state;
}
F64 rule_timer_get_time_left(rule_timers::TimerId timer) {
    const auto* state=rule_timer_state(timer);
    return state?rule_timers::Runtime::get_time_left(*state):0.0; // failed run only
}
bool rule_timer_is_stopped(rule_timers::TimerId timer) {
    const auto* state=rule_timer_state(timer);
    return state?rule_timers::Runtime::is_stopped(*state):false;
}
bool rule_timer_is_finished(rule_timers::TimerId timer) {
    const auto* state=rule_timer_state(timer);
    return state?rule_timers::Runtime::is_finished(*state):false;
}
const damage::Result* rule_damage_result_state(DamageId result) {
    if(!damage_storage.results.valid(result)) {
        stop(Domain::damage,unsigned(damage::Error::InvalidHandle));return nullptr;
    }
    return &damage_storage.results.get(result);
}
EventId rule_damage_result_event(DamageId result) {
    // get_prop(Null,"event") is Null,which has the exact EventId sentinel.
    if(result==no_damage)return no_event;
    const auto* row=rule_damage_result_state(result);return row?row->event:no_event;
}
I64 rule_damage_result_damage(DamageId result) {
    const auto* row=rule_damage_result_state(result);return row?row->damage:I64{0};
}
template<class N> void rule_set_damage_value(DamageId result,N value) {
    if(!damage_storage.results.valid(result)) {
        stop(Domain::damage,unsigned(damage::Error::InvalidHandle));return;
    }
    // Source CoreDamageResult.set_prop coerces this annotated Int field at
    // the setter. Do not retain a reference across RHS effects or store F64.
    damage_storage.results.get(result).damage=numeric::as_int(value);
}
I64 rule_damage_result_health_damage(DamageId result) {
    const auto* row=rule_damage_result_state(result);return row?row->health_damage:I64{0};
}
I64 rule_damage_result_reduction(DamageId result) {
    const auto* row=rule_damage_result_state(result);return row?row->damage_reduction:I64{0};
}
bool rule_damage_result_hit(DamageId result) {
    const auto* row=rule_damage_result_state(result);return row&&row->hit;
}
bool rule_damage_result_critical(DamageId result) {
    const auto* row=rule_damage_result_state(result);return row&&row->critical;
}
bool rule_damage_was_critical(DamageId result) {
    const auto* row=rule_damage_result_state(result);return row&&row->was_critical();
}
I64 rule_damage_can_trigger_items(DamageId result) {
    const auto* row=rule_damage_result_state(result);
    return row?I64(row->source.flags&std::uint32_t(damage::TriggerItems)):I64{0};
}
bool rule_damage_trigger_on_hit(DamageId result) {
    const auto* row=rule_damage_result_state(result);return row&&row->trigger_on_hit();
}
bool rule_damage_trigger_on_damaged(DamageId result) {
    const auto* row=rule_damage_result_state(result);return row&&row->trigger_on_damaged();
}
bool rule_damage_trigger_on_melee_attacked(DamageId result) {
    const auto* row=rule_damage_result_state(result);return row&&row->trigger_on_melee_attacked();
}
bool rule_damage_trigger_on_attacked(DamageId result) {
    const auto* row=rule_damage_result_state(result);return row&&row->trigger_on_attacked();
}
bool rule_damage_can_trigger_spikes(DamageId result) {
    const auto* row=rule_damage_result_state(result);return row&&row->trigger_spikes();
}
bool rule_damage_can_trigger_vampirism(DamageId result) {
    const auto* row=rule_damage_result_state(result);return row&&row->trigger_vampirism();
}
// Base CoreItem.character returns the setup-injected character_,even before
// placed=true. Gem.character is a distinct override and is generated or rejected.
EntityId rule_base_character(EntityId self) const { return static_cast<EntityId>(char_side(self)); }
EntityId rule_base_opponent(EntityId self) const {
    // engine_wrapper can construct all player items before the opponent
    // character when reseed_after_player_character is enabled. Its context
    // opponent is then null;the lifecycle's pending link retains no_entity.
    return s.characters[char_side(self)].opponent;
}
bool rule_base_has_type(EntityId self,I64 type) const {
    // ItemState.types is descriptor.types union dynamicTypes;isWeapon below
    // deliberately uses the descriptor's Weapon membership instead.
    return type>=0&&type<64&&(s.item(self).types&(std::uint64_t{1}<<type))!=0;
}
bool rule_base_is_weapon(EntityId self) const { return s.meta(self).is_weapon; }
bool rule_base_is_bag(EntityId) const { return false; } // Bag's true override remains AST
bool rule_base_is_owned_by_opponent(EntityId self) const { return s.item(self).owner_type==3; }
bool rule_base_can_damage(EntityId self) const { return s.meta(self).min_damage>0.0||(s.meta(self).tags&1)!=0; }
bool rule_base_can_activate(EntityId self) const { return s.meta(self).can_activate; }
bool rule_base_is_battle_rage_item(EntityId self) const { return s.meta(self).has_battle_rage_effect; }
bool rule_base_has_cooldown(EntityId self) const { return s.meta(self).cooldown!=0.0; }
bool rule_base_can_be_empowered(EntityId self) { return rule_base_is_weapon(self)&&rule_can_damage(self); }

EntityId rule_character(EntityId self) {
    if (s.item(self).host == no_entity) return rule_base_character(self);
    return generated::dispatch_character<Runtime>[s.item(self).item_id](*this,self);
}
EntityId rule_opponent(EntityId self) { return rule_base_opponent(self); }
bool rule_has_type(EntityId self,I64 type) {
    const auto kind=s.item(self).item_id;
    if (kind==273||kind==459) return generated::dispatch_hasType<Runtime>[kind](*this,self,type);
    return rule_dynamic_base_has_type(self,type);
}
bool rule_is_weapon(EntityId self) { return rule_base_is_weapon(self); }
bool rule_is_bag(EntityId self) { return generated::dispatch_isBag<Runtime>[s.item(self).item_id](*this,self); }
bool rule_is_owned_by_opponent(EntityId self) {
    if (s.item(self).host == no_entity) return rule_base_is_owned_by_opponent(self);
    return generated::dispatch_isOwnedByOpponent<Runtime>[s.item(self).item_id](*this,self);
}
bool rule_can_damage(EntityId self) { return generated::dispatch_canDamage<Runtime>[s.item(self).item_id](*this,self); }
bool rule_can_activate(EntityId self) { return rule_base_can_activate(self); }
bool rule_can_be_empowered(EntityId self) { return rule_base_can_be_empowered(self); }
bool rule_has_cooldown(EntityId self) {
    const auto& item=s.item(self);
    if (item.host==no_entity && item.item_id!=273 && item.item_id!=459 &&
        item.item_id!=27 && item.item_id!=151 && item.item_id!=399) {
        return rule_base_has_cooldown(self);
    }
    return generated::dispatch_hasCooldown<Runtime>[item.item_id](*this,self);
}
F64 rule_base_get_cooldown(EntityId self) const {
    const auto& item=s.item(self);
    const F64 value=item.stat_display_overrides[4];
    return (item.stat_display_override_mask&16)&&numeric::truth(value)?value:item.base_cooldown_override;
}
F64 rule_get_cooldown(EntityId self) {
    if (generated_backend) return rule_base_get_cooldown(self);
    return generated::dispatch_getCooldown<Runtime>[s.item(self).item_id](*this,self);
}
F64 rule_adjust_cooldown(EntityId self) {
    const F64 cooldown=rule_get_cooldown(self); // evaluate virtual getter BEFORE RNG
    // Public native ABI has no lobbies option: CoreContext.lobbies_mode remains
    // its source default false in this admitted domain. Socket owner7 never
    // receives the opponent-owner3 bias merely because it is on that side.
    const F64 low=s.item(self).owner_type==3&&s.options.below_master?.975:.95;
    return numeric::mul(cooldown,uniform(low,1.05)); // draw even when cooldown==0
}

// Read the descriptor cell at its SOURCE setup phase. Internal wire kind is
// already known in the constructor but descriptor is still null at that point.
DescriptorRef rule_item_descriptor(EntityId self) const {
    if(self==no_entity)return no_descriptor; // frozen get_prop(Null,descriptor) -> Null
    const auto key=s.item(self).descriptor_kind;
    return key==no_descriptor_key?no_descriptor:DescriptorRef{key,true};
}
static bool rule_descriptor_equal(DescriptorRef a,DescriptorRef b) { return a==b; }
template<std::uint16_t Kind,std::uint16_t LiteralToken> DescriptorRef rule_book_descriptor() const {
    static_assert(Kind<catalog::kItemCount,"unknown literal descriptor key");
    static_assert(LiteralToken!=no_descriptor_key,"literal token collides with null");
    return s.descriptor_registered(Kind)?DescriptorRef{Kind,true}:DescriptorRef{LiteralToken,false};
}
template<catalog::ParamKey P> F64 rule_descriptor_param(DescriptorRef descriptor) {
    if(descriptor.is_null()) {
        stop(Domain::unsupported,220);return 0.0;
    }
    // The only placeholder getter admitted here is getP: empty namedParams
    // returns Float +0.0. Other placeholder defaults are NOT all zero (e.g.
    // accuracy=100,canActivate=true) and require separate source bindings.
    if(!descriptor.full)return 0.0;
    if(descriptor.key>=catalog::kItemCount) {stop(Domain::unsupported,220);return 0.0;}
    return catalog::param(static_cast<catalog::ItemKind>(descriptor.key),P);
}
bool rule_is_type_in_inventory(EntityId self,DescriptorRef descriptor) {
    const auto side=rule_is_owned_by_opponent(self)?1u:0u;
    if(side==1u&&s.characters[0].opponent==no_entity)return false;
    const auto matches=[&](EntityId id) {
        if(id==no_entity||rule_item_descriptor(id)!=descriptor)return false;
        const auto owner=s.item(id).owner_type;
        return side==1u||owner==1||owner==7;
    };
    // CoreGrid.getItemsAndGems duplicates all top items FIRST,then appends
    // each top's nonnull gems in inventory order. Do not interleave the two.
    for(const auto id:s.sides[side].inventory)if(matches(id))return true;
    for(const auto id:s.sides[side].inventory)
        for(const auto gem:gems(id))if(matches(gem))return true;
    return false;
}
I64 rule_character_stack(EntityId target,unsigned type) {
    if(target>1||type<100||type>110) {stop(Domain::unsupported,221,target);return I64{0};}
    return s.characters[target].buff[type-100].amount;
}
template<class N> void rule_character_give_stamina_regeneration(EntityId target,N amount) {
    if(target>1) {stop(Domain::unsupported,222,target);return;}
    auto& character=s.characters[target];
    character.stamina_regen=numeric::add(character.stamina_regen,amount);
    des_dirty_side_stamina(static_cast<std::uint8_t>(target));
    // CoreCombatLog.snapshotCharacterStat delegates to CoreHooks;the latter
    // is empty in frozen shard14:737 (the log wrapper itself is not empty).
    // No labels,sounds,events or RNG draws are introduced by this wrapper.
}
void rule_character_change_base_max_stamina(EntityId target) {
    if(target>1) {stop(Domain::unsupported,223,target);return;}
    // The wrapper's playerId 0 is character0;opponent character1 does not queue.
    // flush_deferred owns the source recalculate callback and resets this flag.
    auto& character=s.characters[target];
    if(target==0&&!character.stamina_update_queued)character.stamina_update_queued=true;
}
template<class Amount,class Maximum>
F64 rule_give_mana_capped(EntityId self,Amount amount,Maximum maximum,EventId parent=no_event) {
    // Preserve source AST order and arithmetic. In particular do not rearrange
    // this into clamp(cur+amount-cap),which changes rounding/callback boundaries.
    const F64 rounded=numeric::round(numeric::mul(amount,s.item(self).buff_power[5]));
    const auto first_target=rule_character(self);
    if(first_target>1) {stop(Domain::unsupported,224,self);return 0.0;}
    const I64 current=rule_character_stack(first_target,105);
    if(numeric::gt(maximum,current)) {
        const auto missing=numeric::sub(maximum,current);
        const F64 given=numeric::min(rounded,missing);
        const auto second_target=rule_character(self);
        if(second_target>1) {stop(Domain::unsupported,225,self);return 0.0;}
        // CoreCharacter.gainMana's int argument truncates BEFORE CoreBuff.gain.
        const I64 count=numeric::as_int(given);
        if(count>0) {
            const auto result=stacks.gain(*this,static_cast<std::uint8_t>(second_target),105,count,-1.0,self,parent);
            if(!result)stop(Domain::buff,unsigned(result.status),self);
        }
        return numeric::sub(rounded,given);
    }
    return rounded;
}

// The only factory form admitted by compile_rules is the single ready-owned
// `damageSource=CoreDamageSource.new().setItem(self)`. Its SourceId is self,
// independent of DamageResult IDs. SourceId's null remains no_damage (-1).
DamageId rule_create_damage_source(EntityId self) {
    auto& source=s.item(self).damage_source;
    source={};source.origin=no_entity;source.flags=63;source.accuracy=100.0;
    return static_cast<DamageId>(self);
}
DamageId rule_set_damage_source_item(DamageId handle,EntityId self) {
    if (handle!=static_cast<DamageId>(self)) {
        stop(Domain::unsupported,200,self);return no_damage;
    }
    auto& i=s.item(self);auto& source=i.damage_source;
    // CoreDamageSource.setItem: append Ranged,then Melee,then Effect.
    if (battle::has_type(s,self,20)) source.types[source.type_count++]=1;
    if (battle::has_type(s,self,19)) source.types[source.type_count++]=0;
    if (battle::has_type(s,self,21)) source.types[source.type_count++]=2;
    if (!source.type_count) source.types[source.type_count++]=2;
    bool physical=false;
    for (std::uint8_t n=0;n<source.type_count;++n)
        physical=physical||source.types[n]==0||source.types[n]==1;
    source.flags=physical?63:41;source.origin=self;
    // At ready no inventory/character modifiers are active. These are the
    // actual ceil -> round -> max bounds,not cached combat damage rolls.
    const double low=std::max(std::round(std::ceil(i.damage_min+i.bonus_min_damage)*i.bonus_damage_factor),0.0);
    const double high=std::max(std::round(std::ceil(i.damage_max+i.bonus_max_damage)*i.bonus_damage_factor),0.0);
    source.min_damage=low;source.max_damage=high!=0.0?high:low;
    source.accuracy=i.accuracy+i.bonus_accuracy;source.initialized=true;
    return handle;
}

// `Item._readyInit`'s parent CoreItem ready (flicker/connector/gem draws) is
// performed by create_item immediately before Hooks.ready. The Item tail sets
// has_method flags;catalog froze them from the actual source hierarchy.
void rule_base_ready(EntityId self) {
    auto& i=s.item(self);const auto& m=s.meta(self);
    i.pre_damage_early=m.pre_damage_early;i.pre_damage_late=m.pre_damage_late;
    i.dealt_damage=m.dealt_damage;i.charge_received=m.charge_received;i.charge_left=m.charge_left;
}
void rule_base_bag_ready(EntityId self) { rule_base_ready(self); }

// All function tables are full registry indexed and the cold entrance has
// rejected their null slots. A missing table is never routed to another engine.
void rule_ready(EntityId self) { generated::dispatch__readyInit<Runtime>[s.item(self).item_id](*this,self); }
void rule_prepare(EntityId self) { generated::dispatch_prepare<Runtime>[s.item(self).item_id](*this,self); }
void rule_pre_combat_start(EntityId self) { generated::dispatch_preCombatStart<Runtime>[s.item(self).item_id](*this,self); }
void rule_combat_start(EntityId self) { generated::dispatch_combatStart<Runtime>[s.item(self).item_id](*this,self); }
void rule_post_combat_start(EntityId self) { rule_base_post_combat_start(self); }
void rule_combat_end(EntityId self) { generated::dispatch_combatEnd<Runtime>[s.item(self).item_id](*this,self); }
void rule_cooldown(EntityId self) { generated::dispatch_doCooldownEffect<Runtime>[s.item(self).item_id](*this,self); }
I64 rule_trigger_priority(EntityId self) { return generated::dispatch_getTriggerPriority<Runtime>[s.item(self).item_id](*this,self); }
void rule_on_add_to_inventory(EntityId self) { generated::dispatch_onAddToInventory<Runtime>[s.item(self).item_id](*this,self); }
bool rule_can_apply_inside(EntityId self,EntityId target) {
    const auto fn=generated::dispatch_canApplyEffect<Runtime>[s.item(self).item_id];
    // This query is only valid for a bag,whose canApplyEffect entry exists.
    return fn(*this,self,target);
}
bool rule_can_affect(EntityId self,EntityId target,std::uint8_t color) {
    const auto kind=std::size_t(s.item(self).item_id);
    switch(color) {
        case 0:return generated::dispatch_canAffect<Runtime>[kind](*this,self,target);
        case 1:return generated::dispatch_canAffect_secondary<Runtime>[kind](*this,self,target);
        case 2:return generated::dispatch_canAffect_tertiary<Runtime>[kind](*this,self,target);
        default:return generated::dispatch_canAffect_lightning<Runtime>[kind](*this,self,target);
    }
}
bool rule_is_item_affected(EntityId self,EntityId target,std::uint8_t color) {
    if(s.meta(target).is_bag||!rule_can_affect(self,target,color))return false;
    return geometry::intersects(geometry::cached_points(s,self,color),s.sides[s.item(self).side],s.item(target).occupied);
}
void rule_affected_added(EntityId self,EntityId target,std::uint8_t color) {
    generated::dispatch_onAffectedItemAdded<Runtime>[s.item(self).item_id](*this,self,target,static_cast<I64>(color));
}
void rule_base_item_added(EntityId self,EntityId target) {
    auto& i=s.item(self);bool add[4];
    // Query all four colors BEFORE the first synchronous callback.
    for(std::uint8_t color=0;color<4;++color)
        add[color]=geometry::cached_points(s,self,color).count!=0&&!i.affected[color].contains(target)&&rule_is_item_affected(self,target,color);
    for(std::uint8_t color=0;color<4;++color)if(add[color]) {
        if(!i.affected[color].push_unique(target)){stop(Domain::capacity,201,self);return;}
        rule_affected_added(self,target,color);
    }
}
void rule_base_item_removed(EntityId self,EntityId target) {
    auto& i=s.item(self);const auto& side=s.sides[i.side];
    for(std::uint8_t color=0;color<4;++color) {
        auto& list=i.affected[color];
        for(std::uint16_t n=0;n<list.count;++n)if(list[n]==target) {
            for(std::uint16_t k=n+1;k<list.count;++k)list.values[k-1]=list.values[k];
            --list.count;break;
        }
        // canAffectDraggedItem has no `target.isBag` exclusion. At this
        // entrance dragged=false,so its remaining query is this intersection.
        if(rule_can_affect(self,target,color)&&geometry::intersects(geometry::cached_points(s,self,color),side,s.item(target).occupied))
            generated::dispatch_onAffectedItemRemoved<Runtime>[i.item_id](*this,self,target,static_cast<I64>(color));
    }
}
bool rule_bag_contains(EntityId self,EntityId target) {
    // Same Source getter/header as a saved derived field,including a fresh
    // grid Array whenever the canonical cache has been cleared to empty.
    const auto& bag=s.item(self);
    if(!bag.inside_cached) {
        const auto& other=s.item(target);
        if(!bag.placed||!other.placed||bag.side!=other.side||s.meta(target).is_bag)return false;
        return battle::cell_intersection(s.sides[bag.side],bag.occupied,other.occupied);
    }
    return rule_array_value(arrays::contains(rule_bag_get_items_inside(self),target));
}
void rule_bag_item_added(EntityId self,EntityId target) {
    rule_base_item_added(self,target);
    if(rule_bag_contains(self,target)&&rule_can_apply_inside(self,target))
        generated::dispatch_onAffectedItemInsideAdded<Runtime>[s.item(self).item_id](*this,self,target);
}
void rule_bag_item_removed(EntityId self,EntityId target) {
    rule_base_item_removed(self,target);
    if(rule_bag_contains(self,target)&&rule_can_apply_inside(self,target))
        generated::dispatch_onAffectedItemInsideRemoved<Runtime>[s.item(self).item_id](*this,self,target);
}
void rule_item_added(EntityId self,EntityId target) {
    generated::dispatch_onItemAdded<Runtime>[s.item(self).item_id](*this,self,target);
}
void rule_item_removed(EntityId self,EntityId target) {
    generated::dispatch_onItemRemoved<Runtime>[s.item(self).item_id](*this,self,target);
}

template<class Function> void rule_gems(EntityId self,Function fn) {
    const auto& i=s.item(self);EntityId selected[8];std::uint8_t count=0;
    for(std::uint8_t slot=0;slot<i.socket_count;++slot)
        if(i.gems[slot]!=no_entity)selected[count++]=i.gems[slot];
    // getGemsNoNull creates a distinct snapshot before the first callback.
    for(std::uint8_t n=0;n<count;++n)fn(selected[n]);
}
void rule_cache_affected_items_for_combat(EntityId self) {
    auto& i=s.item(self);
    // Source currentAffectedItems[color].keys() creates and publishes a NEW
    // Array per color. Do not mutate old headers or atomically swap all four.
    // The FixedLists here remain the CURRENT adjacency dictionaries only.
    for(unsigned color=0;color<4;++color) {
        auto keys=generated_item_arrays.make(std::span<const EntityId>{i.affected[color].values,i.affected[color].count});
        const auto status=generated_affected_arrays.publish(self-2,color,keys);
        if(status!=arrays::Status::ok){rule_array_status(status);return;}
        i.affected_cached=true;
    }
}
#include "prepare_dispatch_atoms.inc"
void rule_bag_prepare(EntityId self) {
    auto& i=s.item(self);
    const auto result=generated_bag_arrays.prepare_inside(self-2,i.inside_cached,
        [this,self]{return rule_bag_fresh_inside(self);});
    if(!result){(void)rule_array_value(result);return;}
    i.inside_cached=true;
    const auto affected=generated_bag_arrays.prepare_affected_inside(self-2,
        [this]{return generated_item_arrays.make_empty();});
    if(!affected){(void)rule_array_value(affected);return;}
    // Source does not clear the previous affected cache here. A repeated
    // prepare appends in original inside-item order,including duplicates.
    // The cached header can be changed/reallocated by canApplyEffect. Capture
    // only its original length,and read each current physical slot by value.
    const auto captured=rule_array_capture(result.value);
    for(std::uint32_t n=0;n<captured.length;++n) {
        const auto target=arrays::captured_at_assume_in_range(captured,n);
        if(rule_can_apply_inside(self,target)) {
            const auto status=arrays::append(affected.value,target);
            if(status!=arrays::Status::ok){rule_array_status(status);return;}
        }
    }
    rule_base_prepare(self);
}
arrays::Result<arrays::ItemArray> rule_bag_fresh_inside(EntityId self) {
    const auto& item=s.item(self);
    // Source's empty cache always queries the live grid;do not return an empty
    // cached array merely because a prior prepare has run. A fresh query must
    // not overwrite the array captured by an outer iterator/caller.
    if(!item.placed)return {arrays::Status::ok,{}}; // Source inventory-Null method-call result.
    battle::ItemList actual;actual.count=0;
    if(!battle::items_in_cells(s,item.side,item.occupied,actual)) {
        stop(Domain::capacity,227,self);return {arrays::Status::capacity,{}};
    }
    return generated_item_arrays.make(std::span<const EntityId>{actual.values,actual.count});
}
arrays::ItemArray rule_bag_get_items_inside(EntityId self) {
    // Generated fights have one canonical cachedInsideItems header. The
    // FixedList inside_items remains exclusively the old nineteen-kind path.
    return rule_array_value(generated_bag_arrays.get_inside(self-2,s.item(self).inside_cached,
        [this,self]{return rule_bag_fresh_inside(self);}));
}
arrays::Result<arrays::ItemArray> rule_bag_fresh_affected_inside(EntityId self,bool placed) {
    // Source allocates its fresh result BEFORE obtaining the inside sequence.
    auto fresh=generated_item_arrays.make_empty();
    if(!fresh||!placed)return fresh;
    const auto inside=rule_bag_get_items_inside(self);
    const auto captured=rule_array_capture(inside);
    for(std::uint32_t n=0;n<captured.length;++n) {
        const auto target=arrays::captured_at_assume_in_range(captured,n);
        if(rule_can_apply_inside(self,target)) {
            const auto status=arrays::append(fresh.value,target);
            if(status!=arrays::Status::ok)return {status,{}};
        }
    }
    return fresh;
}
arrays::ItemArray rule_affected_inside(EntityId self) {
    // This cache has its OWN header. Empty cached results are recomputed from
    // the current inside Array;nonempty cached results intentionally stay stale.
    return rule_array_value(generated_bag_arrays.get_affected_inside(self-2,s.item(self).placed,
        [this,self](bool placed){return rule_bag_fresh_affected_inside(self,placed);}));
}
arrays::Result<arrays::ItemArray> rule_fresh_affected_items(EntityId self,unsigned color) {
    const auto& i=s.item(self);
    // Source var items=[] precedes the geometry query and predicate calls.
    auto fresh=generated_item_arrays.make_empty();
    if(!fresh)return fresh;
    // cacheAffectedCells has not run before first placement. The source's
    // cached-cell query is empty even though Packed input already has geometry.
    if(!i.placed)return fresh;
    battle::ItemList candidates;candidates.count=0;
    const auto result=geometry::items_in_points(s,i.side,geometry::cached_points(s,self,static_cast<std::uint8_t>(color)),candidates);
    if(!result){stop(Domain::unsupported,208,self);return {arrays::Status::null_result,{}};}
    // Snapshot all geometry candidates BEFORE the first canAffect callback.
    for(const auto target:candidates)
        if(rule_can_affect(self,target,static_cast<std::uint8_t>(color))) {
            const auto status=arrays::append(fresh.value,target);
            if(status!=arrays::Status::ok)return {status,{}};
        }
    return fresh;
}
arrays::ItemArray rule_base_affected_items(EntityId self,I64 color=0) {
    // Existing typed caller domain is exactly CoreConst's four colors.
    if(color<0||color>=4){stop(Domain::unsupported,207,self);return {};}
    return rule_array_value(generated_affected_arrays.get(self-2,static_cast<unsigned>(color),
        [this,self,color]{return rule_fresh_affected_items(self,static_cast<unsigned>(color));}));
}
arrays::ItemArray rule_affected_items(EntityId self,I64 color=0) {
    return generated::dispatch_getAffectedItems<Runtime>[s.item(self).item_id](*this,self,color);
}
I64 rule_num_affected_items(EntityId self,I64 color=0) {
    // Null.size() remains an unsupported scalar result,not a successful0.
    return rule_array_value(arrays::size(rule_affected_items(self,color)));
}
I64 rule_num_affected_type(EntityId self,I64 type,I64 color=0) {
    const auto captured=rule_array_capture(rule_affected_items(self,color));I64 count=0;
    for(std::uint32_t n=0;n<captured.length;++n)
        count=numeric::add(count,rule_modifier_type_multiplicity(
            arrays::captured_at_assume_in_range(captured,n),type));
    return count;
}
void rule_base_pre_combat_start(EntityId self) {
    rule_gems(self,[this](EntityId gem){rule_pre_combat_start(gem);});
    if(rule_has_cooldown(self)) {
        auto& i=s.item(self);i.iteration_cooldown=adjust_cooldown(self);
        i.trigger_time=i.iteration_cooldown;activate_cooldown(self);snapshot_cooldown(self,no_event);
    }
    generated::dispatch_onPreCombatStart<Runtime>[s.item(self).item_id](*this,self);
}
void rule_base_combat_start(EntityId self) {
    rule_gems(self,[this](EntityId gem){rule_combat_start(gem);});
    if(rule_has_start_of_battle(self))
        generated::dispatch_onCombatStart<Runtime>[s.item(self).item_id](*this,self);
}
void rule_base_post_combat_start(EntityId self) {
    rule_gems(self,[this](EntityId gem){rule_post_combat_start(gem);});
    generated::dispatch_onPostCombatStart<Runtime>[s.item(self).item_id](*this,self);
}
void rule_base_combat_end(EntityId self) {
    set_cooldown_active(self,false);
    // Frame.end has already disconnected the common event bus. These four
    // hierarchies never connect via CoreItem.combatConnections (signal API).
    rule_gems(self,[this](EntityId gem){rule_combat_end(gem);});
    generated::dispatch_onCombatEnd<Runtime>[s.item(self).item_id](*this,self);
}

bool rule_is_crafted(EntityId self) const {
    const auto& i=s.item(self);
    return i.crafted>=0?i.crafted==1:s.meta(self).originating_recipes.count!=0;
}
F64 rule_base_get_chance(EntityId self,unsigned index=1) const {
    const auto& i=s.item(self);const unsigned slot=index==1?7:8;
    const auto override=i.stat_display_overrides[slot];
    if((i.stat_display_override_mask&(1u<<slot))&&override!=0.0)return override;
    const double base=index==1?s.meta(self).chance:s.meta(self).chance2;
    const double additive=index==1?i.bonus_chance_additive1:i.bonus_chance_additive2;
    return std::clamp((base+additive)*((100.0+i.bonus_chance_mult)/100.0),0.0,100.0);
}
template<class N> bool rule_roll_chance(EntityId self,N chance) {
    const auto& i=s.item(self);
    // Source rollChance uses un-clamped applyBonusChance,not getChance's
    // tooltip override/clamp. BalancedRng owns its exact draw behavior.
    const auto target=numeric::mul(numeric::add(chance,i.bonus_chance_additive1),
                                  numeric::div(numeric::add(I64{100},i.bonus_chance_mult),F64{100.0}));
    return roll_percent(s.item(self).chance_rng,target);
}
bool rule_roll_chance(EntityId self) { return rule_roll_chance(self,s.meta(self).chance); }
bool rule_roll_chance2(EntityId self) {
    const auto& i=s.item(self);
    return roll_percent(s.item(self).chance_rng,(s.meta(self).chance2+i.bonus_chance_additive2)*((100.0+i.bonus_chance_mult)/100.0));
}
template<class N> void rule_set_state(EntityId self,N value,bool with_next=false,EventId parent=no_event) {
    static_assert(std::is_same_v<N,I64>||std::is_same_v<N,F64>||std::is_same_v<N,bool>);
    // CoreCombatLog.snapshotItemState reads character().playerId then calls
    // CoreHooks.snapshotItemState. NativeBattleHooks inherits that genuinely
    // empty hook. It stores no generic state and creates no log/event/RNG draw.
    (void)rule_character(self);(void)with_next;(void)parent;
    if constexpr(std::is_same_v<N,bool>)generated::dispatch_onStateChanged_bool<Runtime>[s.item(self).item_id](*this,self,value);
    else if constexpr(std::is_same_v<N,I64>)generated::dispatch_onStateChanged_i64<Runtime>[s.item(self).item_id](*this,self,value);
    else generated::dispatch_onStateChanged_f64<Runtime>[s.item(self).item_id](*this,self,value);
}
void rule_deactivate_cooldown(EntityId self) { set_cooldown_active(self,false); }
I64 rule_get_block(EntityId self) const {
    // CoreItemData.block is annotated Int. Registered metadata values are
    // exact Int32 values even though the shared catalog column is Double.
    // Preserve that Source tag before mixed-state arithmetic or Host dispatch.
    return numeric::as_int(s.meta(self).block);
}
template<class N> EventId rule_give_block(EntityId self,N amount,bool can_trigger=true,EventId parent=no_event) {
    if(!numeric::gt(amount,I64{0}))return no_event;
    const auto target=rule_character(self);
    if(target==no_entity)return no_event;
    const auto count=static_cast<I64>(std::round(numeric::mul(amount,s.item(self).buff_power[0])));
    if(count<=0)return no_event;
    const auto result=stacks.gain(*this,static_cast<std::uint8_t>(target),100,count,-1.0,self,parent);
    if(!result){stop(Domain::buff,unsigned(result.status),self);return no_event;}
    if(result.event!=no_event) {
        if(can_trigger) {
            constexpr auto sig=static_cast<std::uint16_t>(catalog::signals::SignalKey::gave_block);
            if(event.bus.has_listeners(self,sig)) {
                const auto* row=event.events.get(result.event);
                event.bus.emit(*this,self,sig,integer_arguments(result.event,row?row->integer:I64{0}));
            }
        } else log_event(result.event);
    }
    return result.event;
}
EventId rule_give_block(EntityId self) { return rule_give_block(self,rule_get_block(self)); }
EventId rule_give_block_default(EntityId self,bool can_trigger=true,EventId parent=no_event) {
    return rule_give_block(self,rule_get_block(self),can_trigger,parent);
}
template<class N> void rule_heal(EntityId self,N amount,EventId parent=no_event) {
    const auto truncated=numeric::as_int(amount); // explicit Item.heal boundary
    const auto target=rule_character(self);if(target==no_entity)return;
    (void)damage::heal(*this,static_cast<std::uint8_t>(target),static_cast<F64>(truncated),damage::Origin::entity(self),parent);
}
void rule_heal_default(EntityId self,EventId parent=no_event) {
    const auto amount=this->template modified_param<catalog::ParamKey::heal>(self);
    const auto target=rule_character(self);if(target==no_entity)return;
    (void)damage::heal(*this,static_cast<std::uint8_t>(target),amount,damage::Origin::entity(self),parent);
}
template<class N> void rule_give_max_health(EntityId self,N amount,EventId parent=no_event) {
    const auto target=rule_character(self);if(target==no_entity)return;
    auto& c=s.characters[target];
    const auto gained=std::round(numeric::mul(amount,c.temp_max_health_gain));
    if(gained<=0.0)return;
    if constexpr(IsStrictA)s.item(self).item_metrics[6]+=gained;
    c.temp_max_health+=gained;c.cur_health+=gained;
    const auto ev=create_event(19,events::Origin::item(self),parent);
    if(auto* row=event.events.get(ev)){row->params=events::amount_float;row->real=gained;}
    emit(target,static_cast<std::uint16_t>(catalog::signals::SignalKey::temporary_max_health_changed),ev);
    if(visual_rng_enabled())checked_visual(visuals.item_label(s,self));
}
void rule_give_max_health_default(EntityId self,EventId parent=no_event) {
    rule_give_max_health(self,this->template modified_param<catalog::ParamKey::maxhealth>(self),parent);
}
template<class N> void rule_give_stamina(EntityId self,N amount,EventId parent=no_event) {
    const auto target=rule_character(self);if(target==no_entity)return;
    auto& c=s.characters[target];c.cur_stamina=numeric::add(c.cur_stamina,amount);
    if(!c.allow_stamina_overflow)c.cur_stamina=std::clamp(c.cur_stamina,0.0,c.max_stamina+c.temp_max_stamina);
    des_dirty_side_stamina(static_cast<std::uint8_t>(target));
    const auto ev=create_event(13,events::Origin::item(self),parent,target);
    if(auto* row=event.events.get(ev)) {
        row->params=events::stamina_float;
        row->real=numeric::div(numeric::floor(numeric::mul(amount,I64{10})),F64{10.0});
    }
    log_event(ev);if constexpr(IsStrictA)s.item(self).item_metrics[8]+=numeric::as_float(amount);
    if(visual_rng_enabled())checked_visual(visuals.item_label(s,self));
}
template<class N> void rule_add_bonus_damage(EntityId self,N damage,bool removable=true) {
    if(numeric::eq(damage,I64{0}))return;
    auto& i=s.item(self);i.bonus_min_damage=numeric::add(i.bonus_min_damage,damage);
    i.bonus_max_damage=numeric::add(i.bonus_max_damage,damage);
    if(removable) {
        i.removable_damage=numeric::add(i.removable_damage,damage);
        if(visual_rng_enabled()) {
            visual::Point point{};
            const auto status=visuals.next_item_label_position(s,self,point);
            const volatile F64 x=point.x,y=point.y;
            (void)x;(void)y;
            checked_visual(status);
        }
    }
}
void rule_external_add_bonus_damage(EntityId receiver,I64 amount,bool removable) {
    if(receiver==no_entity)return;
    rule_add_bonus_damage(receiver,amount,removable);
}
void rule_external_add_bonus_damage(EntityId receiver,F64 amount,bool removable) {
    if(receiver==no_entity)return; // Source Null void receiver,after caller ANF.
    rule_add_bonus_damage(receiver,amount,removable);
}
void rule_external_trigger_potion(EntityId receiver,EventId parent=no_event) {
    if(receiver==no_entity)return;
    // Fixed known method name,actual receiver kind. Source missing method
    // returns Null and callers discard it;all real target entries are gated.
    if(const auto method=generated::dispatch_triggerPotion<Runtime>[s.item(receiver).item_id])
        method(*this,receiver,parent);
}
void rule_external_mini_activate(EntityId) const noexcept {
    // Fixed NativeHooks domain:CoreItem's mini hook is empty;the sole Gem
    // override adds Item.playActivationAnimation_Scale(Float1.5),also empty.
    // This is not Item.playActivationAnimation's explicit Squash path.
}
void rule_change_amplification_all(EntityId self,F64 chance) {
    // CoreConst.getBuffs is Lucky101 through Heat107,excluding Block100.
    for(unsigned buff=101;buff<=107;++buff)s.item(self).buff_amplification[buff-100]+=chance;
}
F64 rule_base_stamina_cost(EntityId self) {
    const auto& i=s.item(self);
    const F64 override=i.stat_display_overrides[2];
    return (i.stat_display_override_mask&4)&&override!=0.0?override:s.meta(self).stamina_cost*i.stamina_factor;
}
I64 rule_use_stamina(EntityId self) {
    // The generated table retains real leaf overrides (e.g.Greatsword).
    // Legacy nineteen-kind fights remain a separately selected whole backend.
    const F64 cost=generated_backend?
        generated::dispatch_getStaminaCost<Runtime>[s.item(self).item_id](*this,self):
        rule_base_stamina_cost(self);
    return rule_use_stamina_cost(self,cost);
}
I64 rule_use_stamina_cost(EntityId self,F64 cost) {
    auto& i=s.item(self);auto& c=s.characters[i.side];
    if(event.bus.has_listeners(i.side,96)) {
        c.allow_stamina_overflow=true;event.bus.emit(*this,i.side,96,arguments(no_event,cost));c.allow_stamina_overflow=false;
    }
    const bool sufficient=c.cur_stamina>=cost;
    if(sufficient)c.cur_stamina=std::max(c.cur_stamina-cost,0.0);
    c.cur_stamina=std::clamp(c.cur_stamina,0.0,c.max_stamina+c.temp_max_stamina);
    des_dirty_side_stamina(i.side);
    if(sufficient) {
        if(event.bus.has_listeners(i.side,97))event.bus.emit(*this,i.side,97,arguments(no_event,cost));
        if(event.bus.has_listeners(self,98))event.bus.emit(*this,self,98,arguments(no_event,cost));
        if constexpr(IsStrictA)i.item_metrics[12]+=cost;
        return I64{0};
    }
    if constexpr(IsStrictA)i.item_metrics[7]+=1;
    log_event(create_event(15,events::Origin::item(self),no_event,i.side));
    snapshot_cooldown(self,no_event);
    if(i.owner_type==1)++score.out_of_stamina;
    return I64{1};
}
// CoreItem.dealDamage: updateItem accuracy -> character attack animation ->
// takeDamage/vampirism -> attacked signal. It does NOT spend stamina or activate.
DamageId rule_deal_damage(EntityId self,EventId parent=no_event) { return damage::item_attack(*this,self,parent); }
template<item_rules::Buff Type> EventId rule_give_buff(EntityId self,F64 amount,EventId parent=no_event) {
    static_assert(unsigned(Type)>=101&&unsigned(Type)<=107,"seven positive buffs only");
    // giveX first evaluates virtual character(),then enters giveStacks' amount
    // guard. Do not substitute char_side(self): inactive Gem.character differs.
    const auto target=rule_character(self);
    if(amount<=0.0)return no_event;
    const auto count=static_cast<I64>(std::round(amount*s.item(self).buff_power[unsigned(Type)-100]));
    // CoreBuff.gainTemporary returns null on a non-positive rounded amount.
    // The common bounded primitive rejects negative inputs,so retain this
    // source guard here,including a negative item buff-power multiplier.
    if(count<=0||target==no_entity)return no_event;
    const auto result=stacks.gain(*this,static_cast<std::uint8_t>(target),unsigned(Type),count,-1.0,self,parent);
    if(result.status!=buffs::Status::ok)stop(Domain::buff,unsigned(result.status),self);
    // No wrapper event,label,roll or visual draw: the common Buff primitive
    // owns the original synchronous log/emit/label/amplification sequence.
    return result.event;
}
void rule_behavior_damage(EntityId self,damage::Behavior behavior,DamageId result) {
    const auto kind=std::size_t(s.item(self).item_id);
    switch(behavior) {
        case damage::Behavior::PreDealEarly:generated::dispatch_onPreDealDamage_early<Runtime>[kind](*this,self,result);break;
        case damage::Behavior::PreDealLate:generated::dispatch_onPreDealDamage_late<Runtime>[kind](*this,self,result);break;
        case damage::Behavior::Dealt:generated::dispatch_onDealtDamage<Runtime>[kind](*this,self,result);break;
    }
}
void rule_remove_block(EntityId self,F64 amount) {
    const auto result=stacks.lose(*this,1-char_side(self),100,numeric::as_int(amount),self,no_event,false);
    if(!result){stop(Domain::buff,unsigned(result.status),self);return;}
    if constexpr(IsStrictA) {
        if(const auto* row=event.events.get(result.event))s.item(self).item_metrics[0]+=-static_cast<double>(row->integer);
    }
}
EventId rule_activate(EntityId self,DamageId result=no_damage,bool consume_animation=false,bool play_animation=true) {
    auto& i=s.item(self);
    if(s.time>i.last_activation_time){i.activations_this_frame=1;i.last_activation_time=s.time;}
    else if(++i.activations_this_frame>3)return no_event;
    EventId activation=no_event;
    if(!s.fight_ended) {
        if(!s.meta(self).is_bag) {
            if constexpr (!IsStrictA) {
                if (!event.events.record_logged && !event.bus.has_listeners(self, unsigned(Signal::Activated))) {
                    if (++event.events.logged_count > event_limit) stop(Domain::capacity, 1);
                } else {
                    activation=create_event(0,events::Origin::item(self));emit(self,unsigned(Signal::Activated),activation);
                }
                if(s.options.record_per_item)i.item_metrics[4]+=1;
            } else {
                activation=create_event(0,events::Origin::item(self));emit(self,unsigned(Signal::Activated),activation);
                i.item_metrics[4]+=1;
            }
        }
        if(rule_has_cooldown(self))snapshot_cooldown(self,activation);
    }
    // consume_animation is passed to the source UI-only animation hook;its
    // retained native RNG is the same scene/sound path for these four kinds.
    (void)consume_animation;
    if(visual_rng_enabled()) {
        generated::dispatch_playActivationSound<Runtime>[i.item_id](*this,self);
        if(play_animation&&s.meta(self).animation_scene)checked_visual(visuals.item_activation_scene(s));
        if(result!=no_damage)checked_visual(visuals.play_activate(s,char_side(self)));
    }
    return activation;
}
void rule_base_drop_sound(EntityId) {
    if(visual_rng_enabled())checked_visual(visuals.drop_sound(s));
}
#include "consume_dispatch_atoms.inc"

// Source-bound member fragment;must remain inside Runtime (not rules.hpp's
// global cpp_includes). The contract records the exact fragment and proof SHA.
#include "core_atoms.inc"
#include "stack_atoms.inc"
#include "context_atoms.inc"
#include "combat_service_atoms.inc"
#include "gem_base.inc"
#include "damage_source_atoms.inc"
#include "source_origin_atoms.inc"
#include "services_atoms.inc"
#include "chance_additive_atoms.inc"
#include "inventory_atoms.inc"
#include "inventory_iteration_atoms.inc"
#include "random_stack_atoms.inc"
#include "self_blind_atoms.inc"
#include "scalar_common_atoms.inc"
#include "descriptor_atoms.inc"
#include "character_stun_atoms.inc"
#include "combat_scalar_atoms.inc"
#include "character_scalar_atoms.inc"
#include "behavior_atoms.inc"
#include "item_query_atoms.inc"
#include "item_trait_atoms.inc"
#include "character_extra_atoms.inc"

#include "temporary_stack_atoms.inc"
#include "character_modifier_atoms.inc"

#include "item_modifier_atoms.inc"

#include "damage_result_atoms.inc"
#include "damage_hit_atoms.inc"

#include "scalar_view_atoms.inc"

#include "item_scalar_more_atoms.inc"
#include "geometry_query_atoms.inc"
#include "ranger_extension_atoms.inc"

#include "array_atoms.inc"
#include "item_view_concat_atoms.inc"
#include "buff_fraction_atoms.inc"
#include "sustain_atoms.inc"
#include "stamina_atoms.inc"
#include "charge_atoms.inc"
#include "array_random_atoms.inc"
#include "character_invulnerability_atoms.inc"
#include "fatigue_atoms.inc"
#include "origin_atoms.inc"
#include "activation_animation_atoms.inc"
#include "steal_buff_atoms.inc"
#include "stamina_explicit_atoms.inc"
#include "remove_block_more_atoms.inc"
#include "cooldown_more_atoms.inc"
#include "stack_selection_more_atoms.inc"
#include "item_modifier_more_atoms.inc"
#include "bag_stones_atoms.inc"
#include "array_element_random_atoms.inc"
#include "array_choice_atoms.inc"
#include "stat_display_prefix_atoms.inc"
#include "source_item_class_atoms.inc"
#include "engineer_box_atoms.inc"
#include "class_item_atoms.inc"

#include "item_array_more_atoms.inc"

#include "external_activation_callback_atoms.inc"

#include "descriptor_inventory_atoms.inc"

#include "chance_bonus_atoms.inc"

#include "resist_stack_atoms.inc"

#include "character_buff_fanout_atoms.inc"

#include "light_origin_condition_atoms.inc"

#include "dict_atoms.inc"

#include "event_query_atoms.inc"
#include "event_duration_atoms.inc"
#include "param_base_atoms.inc"

#include "effect_damage_atoms.inc"
#include "thor_source_atoms.inc"

#include "dynamic_type_atoms.inc"

#include "type_count_atoms.inc"

#include "targeted_scalar_atoms.inc"

#include "context_bool_atoms.inc"

#include "metadata_predicate_atoms.inc"

#include "steal_buff_selected_atoms.inc"

#include "source_identifier_atoms.inc"

#include "item_array_membership_atoms.inc"

#include "attack_effect_damage_atoms.inc"

#include "shared_scalar_tail_atoms.inc"

#include "descriptor_collection_atoms.inc"

#include "recombobulator_atoms.inc"

#include "particle_draws_atoms.inc"

#include "character_reincarnate_atoms.inc"

#include "dark_lantern_damage_atoms.inc"

#include "ring_effects_atoms.inc"

#include "ring_param_atoms.inc"

#include "ring_bridge_atoms.inc"

#include "affected_nocache_atoms.inc"

#include "steal_stack_atoms.inc"

#include "bag_null_truth_atoms.inc"

#include "chainsaw_fraction_atoms.inc"

#include "priority_steal_atoms.inc"

#include "water_event_truth_atoms.inc"

#include "character_tail_atoms.inc"

#include "rope_ledger_atoms.inc"

#include "blinding_idle_atoms.inc"

#include "combat_tail_atoms.inc"

#include "mr_struggles_atoms.inc"
#include "artifact_fatigue_atoms.inc"

#include "stamina_capability_atoms.inc"

#include "spike_inventory_atoms.inc"

#include "perpetuum_atoms.inc"

#include "thunder_count_atoms.inc"

#include "thunder_charge_atoms.inc"

#include "random_stacks_atoms.inc"
#include "cupcake_source_atoms.inc"
#include "wand_source_atoms.inc"
#include "strong_vampiric_source_atoms.inc"
#include "card_chain_atoms.inc"
#include "card_counts_atoms.inc"
#include "lovers_source_atoms.inc"
#include "chess_cells_atoms.inc"
#include "chess_spatial_atoms.inc"
#include "chess_protocol_atoms.inc"
#include "bewitchment_atoms.inc"

#include "bomb_stack_atoms.inc"

#include "ice_lethal_atoms.inc"
