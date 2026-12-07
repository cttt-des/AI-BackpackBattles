// Protocol glue only. Method/field entries are exterior spies,not Chess rules.
// Real Cell store/capture,EventBus delayed/live semantics and RNG are reused.
#include "../generator/chess_protocol_types.hpp"
#include "../generator/context_ref.hpp"
#include "../generator/services_ref.hpp"
#include "../runtime/battle_state.hpp"
#include "../runtime/event_runtime.hpp"
#include "../../versions/1.1.10/gd_rt.hpp"
#include <array>
#include <cstdio>
#include <cstring>
#include <functional>
#include <stdexcept>
#include <vector>
#include <xmmintrin.h>
using namespace static_v1;
namespace generated {
#define FIELD(NAME,TYPE,MEMBER) template<class H>inline const auto dispatch_##NAME=[] {std::array<TYPE(*)(H&,EntityId),519>a{};for(auto&f:a)f=[](H&h,EntityId id){return h.fields[id].MEMBER;};return a;}();
FIELD(chessFieldColor,I64,color)
FIELD(chessFieldCaptures,I64,captures)
FIELD(chessFieldBoard,EntityId,board)
FIELD(chessGetMoveCells,chess_cells::Cells,moves)
FIELD(chessGetCaptureCells,chess_cells::Cells,moves)
#undef FIELD
template<class H>inline const auto dispatch_chessSetBoard=[] {std::array<void(*)(H&,EntityId,EntityId),519>a{};for(auto&f:a)f=[](H&h,EntityId id,EntityId board){h.fields[id].board=board;};return a;}();
template<class H>inline const auto dispatch_chessCanBeBlocked=[] {std::array<bool(*)(H&,EntityId),519>a{};for(auto&f:a)f=[](H&,EntityId){return true;};return a;}();
template<class H>inline const auto dispatch_canAffect=[] {std::array<bool(*)(H&,EntityId,EntityId),519>a{};for(auto&f:a)f=[](H&,EntityId,EntityId target){return target!=no_entity;};return a;}();
template<class H>inline const auto dispatch_chessOnPieceMoved=[] {std::array<void(*)(H&,EntityId,chess_cells::CellChoice),519>a{};for(auto&f:a)f=[](H&h,EntityId id,chess_cells::CellChoice cell){h.moved=id;h.cell=cell;};return a;}();
template<class H>inline const auto dispatch_chessOnPieceCaptured=[] {std::array<void(*)(H&,EntityId,EntityId,EventId),519>a{};for(auto&f:a)f=[](H&h,EntityId id,EntityId other,EventId parent){h.protocol_calls.push_back({id,other,parent});};return a;}();
template<class H>inline const auto dispatch_chessOnEliminatedBy=[] {std::array<void(*)(H&,EntityId,EntityId,EventId),519>a{};for(auto&f:a)f=[](H&h,EntityId id,EntityId other,EventId parent){h.protocol_calls.push_back({id,other,parent});};return a;}();
template<class H>inline const auto dispatch_chessOnStateChangedCell=[] {std::array<void(*)(H&,EntityId,chess_cells::CellChoice),519>a{};for(auto&f:a)f=[](H&h,EntityId id,chess_cells::CellChoice cell){h.trace.push_back(2);h.moved=id;h.cell=cell;if(h.listener)h.listener();};return a;}();
}
namespace {
unsigned checks=0;void check(bool ok,const char* message){++checks;if(!ok)throw std::runtime_error(message);}
struct Host {
    using Runtime=Host;enum class Domain{event};
    struct Item{std::uint16_t item_id=40;std::uint8_t side=0;battle::Span affected_cells[4]{};};
    struct Side{std::vector<battle::Cell> cells;};
    struct State{std::array<Item,16> items;std::array<Side,2>sides;RngStreams rng;Item& item(EntityId id){return items[id];}const Item& item(EntityId id)const{return items[id];}}s;
    struct Fields{I64 color=0,captures=0;EntityId board=no_entity;chess_cells::Cells moves;};
    std::array<Fields,16>fields;
    chess_cells::Store cells_store;
    events::Runtime event;
    std::vector<int>trace;
    std::vector<std::array<I64,3>>protocol_calls;
    std::vector<std::array<EntityId,2>>payloads;
    std::function<void()>listener;
    EntityId moved=no_entity;chess_cells::CellChoice cell;
    bool ended=false;
    Host(){s.rng.core=RngStream::seeded(61);s.rng.math=RngStream::seeded(73);event.reset(16);for(auto&f:fields)f.moves=cells_store.make_empty().value;}
    EntityId rule_character(EntityId){trace.push_back(1);return no_entity;} // real virtual body outside port test.
    void stop(Domain,unsigned,EntityId){throw std::runtime_error("real event transport failed");}
    bool fight_ended()const{return ended;}
    void on_log(const events::Event&){throw std::runtime_error("emitSignal must not create/log an Event");}
    void dispatch(EntityId,MethodId,const EventArgs& args){payloads.push_back({args.origin,args.secondary});if(listener)listener();}
    // Mechanical production extracts;identities recorded in chess_protocol_pitch_delta.json.
    F64 uniform(F64 low,F64 high){return s.rng.core.randf_range(low,high);}
template<class A,class B>
F64 rule_core_rng_randf_range(CoreRngRef,A from,B to) {
    static_assert(numeric::is_scalar<A>&&numeric::is_scalar<B>);
    // Source parameters are annotated float:from first,then to,before drawing.
    const F64 low=numeric::as_float(from);
    const F64 high=numeric::as_float(to);
    return uniform(low,high);
}
void rule_thunder_zap_rng(CoreRngRef rng,F64 low,F64 high) {
    // The frozen ordinary CoreRng producer returns a real Float result even
    // when this exact caller discards it. Retain only that existing result;
    // do not add operations,duplicate draws or modify the shared RNG helper.
    const volatile F64 draw=rule_core_rng_randf_range(rng,low,high);
    (void)draw;
}
#include "../generator/chess_protocol_atoms.inc"
};
void alias_and_typed_transport(){
    Host h;h.s.items[2].item_id=40;h.fields[2].color=1;h.fields[2].captures=19;
    check(h.rule_chess_piece_color(2)==1&&h.rule_chess_piece_captures(2)==19,"field getter table uses one canonical fixture field record");
    h.rule_chess_set_board(2,3);check(h.fields[2].board==3&&h.rule_chess_piece_board(2)==3,"normal setter and getter table refer to same source field");
    auto a=h.rule_chess_get_move_cells(2),b=h.rule_chess_get_capture_cells(2);check(a.same_storage(b)&&a.same_storage(h.fields[2].moves),"both virtual getters retain same real Cells header");
    check(arrays::append(a,chess_cells::CellChoice::null())==arrays::Status::ok,"real Cells permits legal Null member");
    check(arrays::append(a,chess_cells::CellChoice::from_xy(2,-3))==arrays::Status::ok,"real Cells appendVector");
    auto captured=chess_cells::capture(a);check(arrays::append(b,chess_cells::CellChoice::from_xy(7,8))==arrays::Status::ok,"same header alias append");
    b.node->slots[1]=chess_cells::CellChoice::from_xy(9,10);
    check(captured.length==2&&chess_cells::captured_at(captured,0).is_null()&&chess_cells::captured_at(captured,1).vector.x==9,"capture original count and live future slots,not raw data pointer");
    check(h.rule_chess_get_move_cells(no_entity).is_null()&&!h.rule_chess_can_be_blocked_truth(no_entity),"Null array result vs Null Bool truth quotient remain separate");
    h.trace.clear();h.rule_chess_state_cell(2,chess_cells::CellChoice::null(),false,no_event);
    check(h.trace==std::vector<int>({1,2})&&h.cell.is_null(),"snapshot character getter precedes actual cell callback;Null never originVector");
    h.rule_chess_piece_captured(2,3,42);h.rule_chess_eliminated(3,2,42);
    check(h.protocol_calls==std::vector<std::array<I64,3>>({{2,3,42},{3,2,42}}),"Item/Item/Event independent typed transport;no effect-result Event0 fabricated");
    const auto n=h.protocol_calls.size();h.rule_chess_piece_captured(no_entity,3,no_event);check(h.protocol_calls.size()==n,"Null foreign receiver skips after arguments already exist");
}
void affected_span_and_bus(){
    Host h;h.s.sides[0].cells={{1,2},{3,4},{5,6}};h.s.items[2].affected_cells[0]={1,2};
    auto view=h.rule_chess_affected_tiles(2);check(view.count==2&&h.rule_chess_affected_at(view,0).vector.x==3,"original affectedSpan offset/order,notsorted/geocache");
    h.s.sides[0].cells[2]={7,8};check(h.rule_chess_affected_at(view,1).vector.y==8,"view reads actual live canonical span");
    check(h.rule_chess_affected_tiles(no_entity).count==0,"Null foreach has zero rows");
    check(h.event.bus.connect(2,117,3,1),"actual EntityPair signal registration");
    h.event.mode=events::Logging::delayed;h.rule_chess_emit_pair(CoreBusRef{},2,3,4);
    check(h.payloads.empty()&&h.event.pending.size()==1&&h.event.events.count==0,"source delayed signal queues exact payload,no fake logEvent");
    h.event.flush(h);check(h.payloads==std::vector<std::array<EntityId,2>>({{3,4}}),"original ordered Item/Item args survive oldqueueflush");
    bool first=true;h.listener=[&]{if(first){first=false;h.event.bus.connect(2,117,4,2);}};
    h.rule_chess_emit_pair(CoreBusRef{},2,5,6);check(h.payloads.size()==3&&h.payloads[1]==std::array<EntityId,2>{5,6}&&h.payloads[2]==h.payloads[1],"real live listener append observes same ordered pair");
    h.ended=true;h.rule_chess_emit_pair(CoreBusRef{},2,7,8);check(h.payloads.size()==3,"terminal gate remains in realEventBus");
}
bool same_rng(const RngStream&a,const RngStream&b){return a.pcg.state==b.pcg.state&&a.pcg.inc==b.pcg.inc&&a.current_seed==b.current_seed&&a.inc==b.inc&&a.randomized_flag==b.randomized_flag;}
// Frozen CoreRng::fn_randf_range returns its real GdRng Float across an opaque
// ordinary scalar-return boundary. The reference has no volatile FP arithmetic
// or forced intermediate;its returned bits are observed AFTER CSR capture.
__attribute__((noinline,noipa))
F64 source_pitch_return(gd::GdRng& rng,F64 low,F64 high){return rng.randf_range(low,high);}
__attribute__((noinline,noipa))
void candidate_pitch(Host& h,F64 low,F64 high){h.rule_thunder_zap_rng(CoreRngRef{},low,high);}
bool same_gd_rng(const RngStream& a,const gd::GdRng& b){return a.pcg.state==b.pcg.state&&a.pcg.inc==b.pcg.inc&&a.current_seed==b.current_seed&&a.inc==b.inc&&a.randomized_flag==b.randomized_flag;}
void range_sound_FP(){
    const auto saved=_mm_getcsr();
    for(unsigned mode=0;mode<16;++mode)for(unsigned sticky:{0u,5u,0x20u}){
        Host h;const auto initial=0x1f80u|((mode&3u)<<13)|((mode&4u)?0x8000u:0u)|((mode&8u)?0x40u:0u)|sticky;
        for(F64 endpoint:{-2.0,0.0,1.0,2.0,7.0,65535.0}){
            volatile F64 runtime_endpoint=endpoint;
            _mm_setcsr(initial);const auto actual=chess_protocol::range_one(runtime_endpoint);const auto acsr=_mm_getcsr();
            _mm_setcsr(initial);const I64 end=gd::GdVal::from_float(runtime_endpoint).as_int();std::vector<I64> expected;for(I64 n=1;n<end;++n)expected.push_back(n);const auto rcsr=_mm_getcsr();
            check(acsr==rcsr&&actual.size()==expected.size(),"original range Float endpointcoerce/captured length with full independent16CSR/sticky");
            if(!expected.empty())check(actual.at(0)==expected.front()&&actual.at(actual.size()-1)==expected.back(),"true I64 range values1..end-1,no fake zero-based sequence");
        }
        const auto core=h.s.rng.core;auto reference=h.s.rng.math;
        _mm_setcsr(initial);h.rule_chess_capture_sound_pick(CoreRngRef{});const auto actual_csr=_mm_getcsr();
        _mm_setcsr(initial);(void)reference.randi();const auto reference_csr=_mm_getcsr();
        check(actual_csr==reference_csr&&same_rng(h.s.rng.math,reference)&&same_rng(h.s.rng.core,core),"freshNull3 enginepick preserves real oneMath transition/noCoredraw/fullCSR");
        // New exact Chess0.9..1.1 bounds,not inherited from470's4..4.02.
        for(std::uint64_t seed:{0ULL,1ULL,61ULL,1729ULL,123456789ULL})for(bool zero_proto:{false,true}){
            Host pitch;pitch.s.rng.core=RngStream::seeded(seed);gd::GdRng source(seed);
            const auto math_before=pitch.s.rng.math;
            if(zero_proto){pitch.s.rng.core.pcg.state=0;source.pcg.state=0;}
            volatile F64 runtime_low=0.9,runtime_high=1.1;
            const F64 low=runtime_low,high=runtime_high;
            _mm_setcsr(initial);candidate_pitch(pitch,low,high);const unsigned candidate_csr=_mm_getcsr();
            _mm_setcsr(initial);const F64 source_result=source_pitch_return(source,low,high);const unsigned source_csr=_mm_getcsr();
            std::uint64_t returned_bits=0;std::memcpy(&returned_bits,&source_result,sizeof returned_bits);
            if(candidate_csr!=source_csr)std::fprintf(stderr,"Chesspitch mode=%u sticky=%x seed=%llu zero=%u actual=%x reference=%x\n",mode,sticky,static_cast<unsigned long long>(seed),static_cast<unsigned>(zero_proto),candidate_csr,source_csr);
            check(candidate_csr==source_csr,"exactChess0.9..1.1 actual zap vs ordinary Source-return complete16CSR plus sticky");
            check(same_gd_rng(pitch.s.rng.core,source)&&same_rng(pitch.s.rng.math,math_before),"pitch exact fullCore/Math states;zero-proto branch;no inference from API count");
            check((returned_bits&0x7ff0000000000000ULL)!=0x7ff0000000000000ULL,"ordinary reference Float-return bits remain observed without volatile reference");
        }
    }
    _mm_setcsr(saved);
}
}
int main(){try{alias_and_typed_transport();affected_span_and_bus();range_sound_FP();std::printf("{\"passed\":true,\"checks\":%u,\"mxcsr_modes\":16,\"scope\":\"Chess protocol glue;real Cells EventBus RNG;typed Source entries exterior spies;not whole13 or canonical spatial acceptance\"}\n",checks);return 0;}catch(const std::exception&error){std::fprintf(stderr,"%s\n",error.what());return 1;}}
