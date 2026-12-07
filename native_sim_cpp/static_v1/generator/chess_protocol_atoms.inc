// Inside Runtime;real method bodies and canonical field tables are generated.
I64 rule_chess_piece_color(EntityId item) {
    return generated::dispatch_chessFieldColor<Runtime>[s.item(item).item_id](*this,item);
}
I64 rule_chess_piece_captures(EntityId item) {
    return generated::dispatch_chessFieldCaptures<Runtime>[s.item(item).item_id](*this,item);
}
EntityId rule_chess_piece_board(EntityId item) {
    if(item==no_entity)return no_entity;
    return generated::dispatch_chessFieldBoard<Runtime>[s.item(item).item_id](*this,item);
}
void rule_chess_set_board(EntityId item,EntityId board) {
    if(item==no_entity)return;
    generated::dispatch_chessSetBoard<Runtime>[s.item(item).item_id](*this,item,board);
}
chess_cells::Cells rule_chess_get_move_cells(EntityId item) {
    if(item==no_entity)return {};
    return generated::dispatch_chessGetMoveCells<Runtime>[s.item(item).item_id](*this,item);
}
chess_cells::Cells rule_chess_get_capture_cells(EntityId item) {
    if(item==no_entity)return {};
    return generated::dispatch_chessGetCaptureCells<Runtime>[s.item(item).item_id](*this,item);
}
bool rule_chess_can_be_blocked_truth(EntityId item) {
    if(item==no_entity)return false; // Only original if truth consumer.
    return generated::dispatch_chessCanBeBlocked<Runtime>[s.item(item).item_id](*this,item);
}
bool rule_chess_can_affect_truth(EntityId item,EntityId target) {
    if(item==no_entity)return false;
    return generated::dispatch_canAffect<Runtime>[s.item(item).item_id](*this,item,target);
}
void rule_chess_piece_moved(EntityId item,chess_cells::CellChoice cell) {
    if(item==no_entity)return;
    generated::dispatch_chessOnPieceMoved<Runtime>[s.item(item).item_id](*this,item,cell);
}
void rule_chess_piece_captured(EntityId item,EntityId victim,EventId parent) {
    if(item==no_entity)return;
    generated::dispatch_chessOnPieceCaptured<Runtime>[s.item(item).item_id](*this,item,victim,parent);
}
void rule_chess_eliminated(EntityId item,EntityId capturer,EventId parent) {
    if(item==no_entity)return;
    generated::dispatch_chessOnEliminatedBy<Runtime>[s.item(item).item_id](*this,item,capturer,parent);
}
void rule_chess_state_cell(EntityId self,chess_cells::CellChoice value,bool with_next=false,EventId parent=no_event) {
    // Same original snapshotItemState character() evaluation before callback.
    // Actual installed hook is empty;neither a generic state nor Event0 exists.
    (void)rule_character(self);(void)with_next;(void)parent;
    generated::dispatch_chessOnStateChangedCell<Runtime>[s.item(self).item_id](*this,self,value);
}
void rule_chess_emit_pair(CoreBusRef,EntityId source,EntityId first,EntityId second) {
    EventArgs args;args.origin=first;args.secondary=second;
    event.emit(*this,source,SignalKey{117},no_event,args);
    if(event.error!=events::Error::none)stop(Domain::event,unsigned(event.error),source);
}
void rule_chess_capture_sound_pick(CoreRngRef) {
    // Frozen CoreRng.pickRandomEngine -> pick_random_array freshNull[3]:
    // exactly math.randi()%3,then Null. Modulo/result are unobserved,draw is not.
    (void)s.rng.math.randi();
}
chess_protocol::AffectedTiles rule_chess_affected_tiles(EntityId self) const {
    if(self==no_entity)return {};
    const auto& item=s.item(self);const auto cells=item.affected_cells[0];
    return {static_cast<std::uint8_t>(item.side),cells.offset,cells.count};
}
chess_cells::CellChoice rule_chess_affected_at(chess_protocol::AffectedTiles view,std::size_t index) const {
    const auto cell=s.sides[view.side].cells[view.offset+index];
    return chess_cells::CellChoice::from_xy(static_cast<F64>(cell.x),static_cast<F64>(cell.y));
}
