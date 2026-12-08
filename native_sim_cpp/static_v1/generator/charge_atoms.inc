// Optional Runtime members;ROOT owns the one global ordered motion queue.
// Required bridge:rule_register_charge_motion(self,ref). It must append among
// character motions BEFORE this send's synchronous first-cell callback.
charge::Store generated_charge_storage;
void reset_charge_runtime() noexcept {generated_charge_storage.reset();}
EntityId rule_charge_last(ChargeRef charge) const noexcept {
    return charge.value?charge.value->last_charged_item:no_entity;
}
EntityId rule_charge_current(ChargeRef charge) const noexcept {
    return charge.value?charge.value->cur_charged_item:no_entity;
}

CellF64 rule_rotate_charge_cell(CellF64 value,I64 turns) const noexcept {
    turns=turns%I64{4};if(turns<I64{0})turns+=I64{4};
    if(turns==I64{1})return {-value.y,value.x};
    if(turns==I64{2})return {-value.x,-value.y};
    if(turns==I64{3})return {value.y,-value.x};
    return value;
}
void rule_charge_inventory_cells(EntityId self,CellView cells,std::vector<CellF64>& output) {
    const auto& item=s.item(self);const auto& side=s.sides[item.side];
    CellF64 top{std::numeric_limits<F64>::infinity(),std::numeric_limits<F64>::infinity()};
    // Source getTopLeftCell starts at INF and evaluates min(cell,top) per axis.
    // Current senders are placed,nonempty Packed geometry;no UI fallback opened.
    for(std::uint32_t i=0;i<item.occupied.count;++i) {
        const auto cell=side.cells[item.occupied.offset+i];
        top.x=numeric::min(static_cast<F64>(cell.x),top.x);
        top.y=numeric::min(static_cast<F64>(cell.y),top.y);
    }
    const auto frame=item.charge_frame[std::size_t(item.face_direction%4)];
    for(std::size_t i=0;i<cells.count;++i) {
        const auto rotated=rule_rotate_charge_cell(cells[i],item.face_direction);
        // Preserve Source Vector2 add then subtract for EVERY cell. The Grid
        // getCellsForGlobalPositions body is identity;no floor/narrow is added.
        output.push_back({numeric::sub(numeric::add(top.x,rotated.x),static_cast<F64>(frame.x)),
                          numeric::sub(numeric::add(top.y,rotated.y),static_cast<F64>(frame.y))});
    }
}
EntityId rule_charge_item_at(EntityId self,CellF64 cell) const noexcept {
    // Source keys are Vec2 F64;derived coordinates can lie outside int16.
    // Compare actual keys directly instead of narrowing/wrapping the query.
    for(const auto& entry:s.sides[s.item(self).side].filled_cells)
        if(static_cast<F64>(entry.cell.x)==cell.x&&static_cast<F64>(entry.cell.y)==cell.y)return entry.entity;
    return no_entity;
}
void rule_charge_received(EntityId self,ChargeRef charge) {
    if(self==no_entity)return; // actual void call on Source Null
    auto& item=s.item(self);item.num_charges=numeric::add(item.num_charges,I64{1});
    if(item.charge_received) {
        des_dirty_entity(self);
        if(const auto callback=generated::dispatch_onChargeReceived<Runtime>[item.item_id])callback(*this,self,charge);
    }
}
void rule_charge_left(EntityId self,ChargeRef charge) {
    if(self==no_entity)return;
    auto& item=s.item(self);item.num_charges=numeric::sub(item.num_charges,I64{1});
    if(item.charge_left) {
        des_dirty_entity(self);
        if(const auto callback=generated::dispatch_onChargeLeft<Runtime>[item.item_id])callback(*this,self,charge);
    }
}
void rule_charge_enter(EntityId self,ChargeRef charge,I64 cell_index) {
    // Only send/new and tick produce this nonnull handle and1..len index.
    auto* const state=charge.value;
    state->last_charged_item=state->cur_charged_item;
    if(numeric::eq(cell_index,static_cast<I64>(state->inventory_cells.size())))state->cur_charged_item=no_entity;
    else state->cur_charged_item=rule_charge_item_at(self,state->inventory_cells[std::size_t(cell_index)]);
    if(const auto callback=generated::dispatch_onChargeEnteredCell<Runtime>[s.item(self).item_id])
        callback(*this,self,charge,cell_index);
    // Every access after a callback is live;no vector element reference survives
    // nested registration,gain/damage callbacks or another sendCharge.
    if(rule_charge_current(charge)!=rule_charge_last(charge)) {
        if(rule_charge_last(charge)!=no_entity)rule_charge_left(rule_charge_last(charge),charge);
        if(rule_charge_current(charge)!=no_entity) {
            rule_charge_received(rule_charge_current(charge),charge);
            const auto current=rule_charge_current(charge);
            if(current!=no_entity&&s.item(current).charge_received)(void)uniform(4.0,4.02);
        }
    }
}
template<class N> F64 rule_charge_float_argument(N value) const noexcept {
    if constexpr(numeric_value::is_value<N>)return numeric_value::as_float(value);
    else if constexpr(std::is_same_v<N,std::nullptr_t>)return F64{0.0};
    else {static_assert(numeric::is_scalar<N>);return numeric::as_float(value);}
}
template<class D,class S>
void rule_send_charge(EntityId self,D raw_duration,CellView cells,S raw_speed,EventId event_id) {
    // Original annotated parameters coerce duration first,speed second,after
    // AST argument evaluation. Num reads only its active payload;Null->Float0
    // is permitted here solely because these two parameters are annotated.
    const F64 dur_per_tile=rule_charge_float_argument(raw_duration);
    const F64 speed_factor=rule_charge_float_argument(raw_speed);
    const I64 segments=numeric::sub(static_cast<I64>(cells.count),I64{1});
    const F64 duration=numeric::mul(dur_per_tile,segments);
    std::vector<CellF64> mapped;
    rule_charge_inventory_cells(self,cells,mapped);
    const auto charge=generated_charge_storage.make();
    charge.value->inventory_cells=std::move(mapped);
    // Do not cancel these divides against duration:the original stores rounded
    // callback delays after TWO additions per segment andf32 conversion.
    const F64 half=numeric::div(numeric::mul(F64{0.5},numeric::div(duration,speed_factor)),segments);
    F64 delay=0.0;
    for(I64 i=0;i<segments;++i) {
        delay=numeric::add(delay,half);delay=numeric::add(delay,half);
        charge.value->callback_delays.push_back(numeric::f32_d(delay));
    }
    rule_register_charge_motion(self,charge);
    rule_charge_enter(self,charge,I64{1});
    // Installed CoreHooks.sendCharge is empty,but its duration argument still
    // divides AFTER synchronous entry callbacks. Preserve that FP work.
    volatile F64 observed_duration=numeric::div(duration,speed_factor);(void)observed_duration;
    (void)event_id;
    (void)uniform(-12.0,-5.0);
    (void)uniform(0.7,1.3);
}
void rule_change_charged_stat(EntityId self,ChargeRef charge,I64 cell_index,F64 flat,F64 per_tile) {
    // Actual six sender callbacks supplyF64 values;other mixed/Null forms stay
    // unbound until their own typed callback signature is explicitly certified.
    const F64 previous=numeric::add(flat,numeric::mul(numeric::sub(cell_index,I64{2}),per_tile));
    const F64 next=numeric::add(previous,per_tile);
    // native_trace_diag_enabled is false in this fixed public-CABI domain.
    const auto callback=generated::dispatch_chargedItemStatChange<Runtime>[s.item(self).item_id];
    if(rule_charge_last(charge)!=no_entity) {
        if(rule_charge_current(charge)==no_entity) {
            if(callback)callback(*this,self,rule_charge_last(charge),numeric::neg(previous));
        } else if(rule_charge_current(charge)==rule_charge_last(charge)) {
            if(callback)callback(*this,self,rule_charge_current(charge),per_tile);
        } else {
            if(callback)callback(*this,self,rule_charge_last(charge),numeric::neg(previous));
            if(callback)callback(*this,self,rule_charge_current(charge),next);
        }
    } else if(rule_charge_current(charge)!=no_entity) {
        if(callback)callback(*this,self,rule_charge_current(charge),next);
    }
}
void rule_tick_charge_path(EntityId self,ChargeRef charge,F64 delta) {
    auto* const state=charge.value;
    state->elapsed=numeric::f32_d(numeric::add(state->elapsed,delta));
    while(numeric::le(state->next_cell,static_cast<I64>(state->inventory_cells.size()))) {
        const auto index=numeric::sub(state->next_cell,I64{2});
        if(numeric::lt(state->elapsed,state->callback_delays[std::size_t(index)]))return;
        rule_charge_enter(self,charge,state->next_cell);
        state->next_cell=numeric::add(state->next_cell,I64{1});
    }
    state->active=false;
    state->last_charged_item=state->cur_charged_item=no_entity;
}
