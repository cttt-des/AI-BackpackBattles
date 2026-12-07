// Optional members INSIDE kernel::Runtime. Requires the canonical ledger and
// complete actual-kind tables described in dynamic_type_atoms_contract.json.
// This fragment does not grant admission to MagicRing or derived Armor bodies.
const catalog::ItemMetadata* rule_dynamic_descriptor(EntityId self) {
    const auto kind=s.item(self).descriptor_kind;
    if(kind==no_entity){stop(Domain::unsupported,880,self);return nullptr;}
    return &catalog::item_meta(static_cast<catalog::ItemKind>(kind));
}
static bool rule_dynamic_static_has_type(const catalog::ItemMetadata& meta,I64 type) {
    // Avoid narrowing a full Source Int into catalog.has_type(int32).
    return type>=0&&type<64&&(meta.types&(std::uint64_t{1}<<unsigned(type)))!=0;
}
bool rule_dynamic_status(dynamic_types::Status value,EntityId self) {
    if(value==dynamic_types::Status::ok)return true;
    stop(Domain::capacity,881+unsigned(value),self);return false;
}
void rule_dynamic_refresh_mask(EntityId self,const catalog::ItemMetadata& meta) {
    auto& mask=s.item(self).types;mask=meta.types;
    const auto view=generated_dynamic_types.observe(self-2);
    for(std::uint32_t i=0;i<view.size();++i) {
        const auto type=view.key(i);
        if(type>=0&&type<64)mask|=std::uint64_t{1}<<unsigned(type);
    }
    // Derived accelerator ONLY: never read it back into canonical keys,never
    // include MagicRing.ringTypes,never use it as getTypes()/multiplicity.
}
bool rule_dynamic_base_has_type(EntityId self,I64 type) {
    if(self==no_entity){stop(Domain::unsupported,884);return false;}
    const auto* meta=rule_dynamic_descriptor(self);if(!meta)return false;
    return rule_dynamic_static_has_type(*meta,type)||generated_dynamic_types.has_type(self-2,type);
}
bool rule_dynamic_has_type_from(EntityId self,I64 type,EntityId grantor) {
    if(self==no_entity){stop(Domain::unsupported,885);return false;}
    // Null fromItem.get_instance_id() is Source Null: test that exact grantor,
    // not whether ANY grantor owns this key. No foreign instance-id API.
    return generated_dynamic_types.has_grant(self-2,type,grantor);
}
arrays::IntArray rule_dynamic_base_get_types(EntityId self) {
    const auto* meta=rule_dynamic_descriptor(self);if(!meta)return {};
    auto made=generated_dynamic_types.keys(self-2,generated_int_arrays);
    if(!rule_dynamic_status(made.status,self))return {};
    const auto result=made.value;
    for(std::uint32_t i=0;i<meta->raw_types.count;++i) {
        const auto status=arrays::append(result,I64{catalog::kRawTypes[meta->raw_types.offset+i]});
        if(status!=arrays::Status::ok){rule_array_status(status);return {};}
    }
    // Source keys()+descriptor.types creates a second fresh Array. The first
    // keys Array never escapes this exact expression;appending to that private
    // fresh header removes only an unobservable intermediate allocation.
    return result;
}
arrays::IntArray rule_dynamic_get_types(EntityId self) {
    if(self==no_entity)return {}; // Null.getTypes() -> Null,not a real empty Array.
    return generated::dispatch_getTypes<Runtime>[s.item(self).item_id](*this,self);
}
void rule_dynamic_inventory_type_changed(EntityId changed) {
    // Called only with a constructed nonnull Item. Capture the INVENTORY
    // object and length once;read its live slot at every iteration,not ordered
    // activation items,not itemsAndGems,not a copied list or delayed queue.
    auto& items=s.sides[s.item(changed).side].inventory;
    const auto count=items.count;
    for(std::uint32_t i=0;i<count;++i) {
        const auto receiver=items.values[i];
        generated::dispatch_onItemTypeChanged<Runtime>[s.item(receiver).item_id](*this,receiver,changed);
    }
}
void rule_dynamic_add_type(EntityId self,I64 type,EntityId grantor) {
    if(self==no_entity)return; // Source Null void receiver;args already evaluated.
    const auto* meta=rule_dynamic_descriptor(self);if(!meta)return;
    if(rule_dynamic_static_has_type(*meta,type))return;
    const auto result=generated_dynamic_types.add(self-2,type,grantor);
    if(!rule_dynamic_status(result.status,self))return;
    if(result.value.created_key)rule_dynamic_refresh_mask(self,*meta);
    if(result.value.grant_count==1&&s.item(self).placed)rule_dynamic_inventory_type_changed(self);
}
void rule_dynamic_remove_type(EntityId self,I64 type,EntityId grantor) {
    if(self==no_entity)return;
    const auto* meta=rule_dynamic_descriptor(self);if(!meta)return;
    const auto result=generated_dynamic_types.remove(self-2,type,grantor);
    if(!rule_dynamic_status(result.status,self))return;
    if(result.value.erased_key) {
        rule_dynamic_refresh_mask(self,*meta);
        if(s.item(self).placed)rule_dynamic_inventory_type_changed(self);
    }
}
void rule_dynamic_clear_types(EntityId self) {
    if(self==no_entity)return;
    const auto* meta=rule_dynamic_descriptor(self);if(!meta)return;
    const auto result=generated_dynamic_types.clear(self-2);
    if(!rule_dynamic_status(result.status,self))return;
    rule_dynamic_refresh_mask(self,*meta);
    // Source clearDynamicTypes does NOT notify inventory or change caches.
}
bool rule_dynamic_base_react(EntityId,EntityId) {
    // Frozen CABI never installs _behavior;reactToItemTypeChange is excluded
    // from SELF_BEHAVIOR_METHODS. Only the qualified CoreItem body is true.
    // Actual derived reactions MUST remain generated AST in the global table.
    return true;
}
bool rule_dynamic_current_affected_contains(EntityId self,EntityId target,I64 color) const {
    // Caller proof:Source Primary literal0 or the common four-color loop.
    return s.item(self).affected[std::size_t(color)].contains(target);
}
bool rule_dynamic_current_affected_erase(EntityId self,EntityId target,I64 color) {
    auto& current=s.item(self).affected[std::size_t(color)];
    for(std::uint32_t i=0;i<current.count;++i)if(current.values[i]==target) {
        for(std::uint32_t j=i+1;j<current.count;++j)current.values[j-1]=current.values[j];
        --current.count;break;
    }
    return true; // Source Dictionary.erase returns true even for missing key.
}
void rule_dynamic_base_on_item_type_changed(EntityId self,EntityId changed) {
    if(changed==no_entity){stop(Domain::unsupported,886,self);return;}
    const auto kind=s.item(self).item_id;
    if(!generated::dispatch_reactToItemTypeChange<Runtime>[kind](*this,self,changed))return;
    for(std::uint8_t color=0;color<4;++color) {
        auto& current=s.item(self).affected[color];
        if(current.contains(changed)) {
            if(!rule_can_affect(self,changed,color)) {
                (void)rule_dynamic_current_affected_erase(self,changed,I64{color});
                generated::dispatch_onAffectedItemRemoved<Runtime>[kind](*this,self,changed,I64{color});
            }
        } else {
            // Use the REAL virtual getter,including its already-published OLD
            // cached Array. Source `item in Null` is false,not .has() success.
            const auto candidates=generated::dispatch_getAffectedItems<Runtime>[kind](*this,self,I64{color});
            const bool contains=!candidates.is_null()&&rule_array_value(arrays::contains(candidates,changed));
            if(contains) {
                if(!current.push_unique(changed)){stop(Domain::capacity,887,self);return;}
                generated::dispatch_onAffectedItemAdded<Runtime>[kind](*this,self,changed,I64{color});
            }
        }
    }
    // Source playAffectedPlacedAnimation(self,addedToAffected) is an exact
    // empty CoreHooks method in this fixed CABI. Its bool bookkeeping/args
    // have no FP/RNG/event effect. No hook injection/override is admitted.
    // NEVER invalidate/rewrite generated_affected_arrays or geometry here.
}
