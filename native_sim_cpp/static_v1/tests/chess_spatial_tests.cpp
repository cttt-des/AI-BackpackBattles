// Production canonical BattleState/Span/SpatialList and the exact private
// spatial atom; actual gd_rt GdDict search/get/eq reference bodies below.
// Hand-driven component,not a generated Chess leaf or a whole-CABI receipt.
#pragma push_macro("main")
#undef main
#define main chess_cells_unused_component_main
#include "chess_cells_tests.cpp"
#undef main
#pragma pop_macro("main")
#include "../runtime/lifecycle.hpp"
#include "../generator/services_ref.hpp"
#include "../../versions/1.1.10/native_integer_grid.hpp"

// Fail only the real GrowingList's nothrow aligned allocation;ordinary
// allocations and paired delete retain their standard allocator identity.
namespace spatial_test {bool fail_list_allocation=false;}
void* operator new(std::size_t size,std::align_val_t alignment,const std::nothrow_t&) noexcept {
    if(spatial_test::fail_list_allocation)return nullptr;
    try {return ::operator new(size,alignment);}catch(...) {return nullptr;}
}
namespace gd {
uint64_t gd_val_hash(const GdVal& v){return frozen_ref::gd_val_hash(v);}
bool gd_eq(const GdVal& a,const GdVal& b)
// BEGIN_SPATIAL_FROZEN_BODY eq
{
    if (a.kind == b.kind) {
        switch (a.kind) {
            case GdVal::Kind::Null: return true;
            case GdVal::Kind::Bool: return a.b == b.b;
            case GdVal::Kind::Int: return a.i == b.i;
            case GdVal::Kind::Float: return a.f == b.f;
            case GdVal::Kind::Vec2: return a.v2 == b.v2;
            case GdVal::Kind::Color: return a.col && b.col ? (*a.col == *b.col) : (a.col == b.col);
            case GdVal::Kind::Str:
                if (a.str == b.str) return true;
                if (!a.str || !b.str) return false;
                return a.str->len == b.str->len && a.str->hash == b.str->hash &&
                       std::memcmp(a.str->data, b.str->data, a.str->len) == 0;
            case GdVal::Kind::Arr:
                if (a.arr == b.arr) return true;
                if (!a.arr || !b.arr || a.arr->len != b.arr->len) return false;
                for (uint32_t i = 0; i < a.arr->len; ++i)
                    if (!gd_eq(a.arr->data[i], b.arr->data[i])) return false;
                return true;
            case GdVal::Kind::Dict: return a.dict == b.dict;
            case GdVal::Kind::Obj: return a.obj == b.obj;
            case GdVal::Kind::ClassRef: return a.cls == b.cls;
            case GdVal::Kind::Enum: return a.en == b.en;
            case GdVal::Kind::FuncRef: return a.fr == b.fr;
            case GdVal::Kind::Rng: return a.rng == b.rng;
        }
    }
    if (a.is_num() && b.is_num()) {
        if ((a.kind == GdVal::Kind::Int || a.kind == GdVal::Kind::Bool) &&
            (b.kind == GdVal::Kind::Int || b.kind == GdVal::Kind::Bool)) {
            return a.as_int() == b.as_int();
        }
        return a.as_float() == b.as_float();
    }
    return false;
}
// END_SPATIAL_FROZEN_BODY eq
int32_t GdDict::find_index(const GdVal& key,uint64_t h) const
// BEGIN_SPATIAL_FROZEN_BODY find
{
    if (!buckets || bucket_cap == 0) {
        for (uint32_t i = 0; i < len; ++i) {
            if (entries[i].hash == h && gd_eq(entries[i].key, key)) return static_cast<int32_t>(i);
        }
        return -1;
    }
    if(integer_grid_detail::enabled(*this)) {
        int32_t slot;
        if(integer_grid_detail::query_slot(key,slot)) {
            const int32_t index=slot<0?-1:buckets[uint32_t(slot)];
            return index>=0 && entries[index].hash==h?index:-1;
        }
        // Unknown types, subnormals and nonfinite inputs retain the original
        // hash and equality operations. The table contains only finite Vec2 keys.
        for(uint32_t i=0;i<len;++i)
            if(entries[i].hash==h && gd_eq(entries[i].key,key))return int32_t(i);
        return -1;
    }
    uint32_t mask = bucket_cap - 1;
    uint32_t pos = static_cast<uint32_t>(h) & mask;
    while (true) {
        int32_t ei = buckets[pos];
        if (ei < 0) return -1;
        if (entries[ei].hash == h && gd_eq(entries[ei].key, key)) return ei;
        pos = (pos + 1) & mask;
    }
}
// END_SPATIAL_FROZEN_BODY find
GdVal GdDict::get(const GdVal& key,const GdVal& def) const
// BEGIN_SPATIAL_FROZEN_BODY get
{
    // A matching stored integer key proves the entry without a bucket lookup.
    // The unsigned bound also sends negative and large integers to the original path.
    if (key.kind == GdVal::Kind::Int && static_cast<uint64_t>(key.i) < len) {
        const auto& entry=entries[static_cast<uint32_t>(key.i)];
        if (entry.key.kind == GdVal::Kind::Int && entry.key.i == key.i) return entry.val;
    }
    int32_t idx = find_index(key);
    return idx >= 0 ? entries[idx].val : def;
}
// END_SPATIAL_FROZEN_BODY get
}
namespace spatial_test {
struct Host {
    enum class Domain {capacity};
    battle::BattleState s;
    bool failed=false;unsigned code=0;
    void stop(Domain,unsigned reason,EntityId){failed=true;code=reason;}
    Host() {
        check(s.reset(4),"real owning BattleState");s.item_count=4;
        s.rng.core=RngStream::seeded(19);s.rng.math=RngStream::seeded(73);
        for(EntityId id=2;id<=5;++id){s.item(id).side=0;s.item(id).item_id=503;s.item(id).meta_index=503;}
    }
#include "../generator/chess_spatial_atoms.inc"
};
struct RefMap {
    std::vector<gd::GdDictEntry> storage;
    gd::GdDict map;
    explicit RefMap(const battle::SpatialList& source) {
        for(std::uint32_t n=0;n<source.count;++n) {
            const auto r=source[n];const auto key=gd::GdVal::from_vec2(F64(r.cell.x),F64(r.cell.y));
            // Only values are represented as Int actor labels in this fixture;
            // real Source lookup never inspects the returned object here.
            storage.push_back({key,gd::GdVal::from_int(r.entity),gd::gd_val_hash(key)});
        }
        map.entries=storage.data();map.len=map.cap=std::uint32_t(storage.size());
    }
    EntityId get(cc::CellChoice p)const {
        const auto result=map.get(as_gd(p),gd::GdVal::null());
        return result.is_null()?no_entity:EntityId(result.i);
    }
};
void point(Host& h,EntityId actor,std::initializer_list<battle::Cell> cells) {
    auto& side=h.s.sides[h.s.item(actor).side];const auto offset=std::uint32_t(side.cells.size());
    for(const auto c:cells)side.cells.push_back(c);
    side.cell_count=std::uint32_t(side.cells.size());h.s.item(actor).occupied={offset,std::uint32_t(cells.size())};
}
void canonical_mutation() {
    Host h;point(h,2,{{1,1},{2,1}});point(h,3,{{2,1}});point(h,4,{{9,9}});
    auto& side=h.s.sides[0];const auto old=h.s.item(2).occupied;h.s.item(2).collision=old;
    check(battle::spatial_set(side.filled_cells,{1,1},2),"old actor key");
    check(battle::spatial_set(side.filled_cells,{2,1},3),"overlap later writer key");
    check(battle::spatial_set(side.filled_cells,{9,9},4),"unrelated key");
    check(h.s.item(2).affected[0].push(3),"existing affected list");h.s.item(2).affected_cached=true;
    const auto before_rng=h.s.rng;const auto first=h.rule_chess_occupied_first(2);
    h.rule_chess_grid_clear(InventoryRef{0},2);
    check(side.filled_cells.count==2&&side.filled_cells[0].entity==3&&side.filled_cells[1].entity==4,"clear shifts,keeps other owner's overlapping key/order");
    check(h.s.item(2).occupied.offset==old.offset&&h.s.item(2).occupied.count==old.count,"clear leaves original occupied Span");
    check(h.rule_chess_occupied_first(2)==first,"captured victim coordinates remain readable after clear");
    check(battle::spatial_set(side.bag_cells,{0,1},5),"legal empty bag key");
    check(h.rule_chess_grid_empty_truth({0},cc::CellChoice::from_xy(0,1)),"bag key empty beforemove");
    h.rule_chess_grid_move_one({0},2,cc::CellChoice::from_xy(0,1));
    check(!h.failed&&h.s.item(2).occupied.count==1&&h.s.item(2).occupied.offset==side.cells.size()-1,"move publishes only appended one-cell Span");
    check(h.rule_chess_grid_item({0},cc::CellChoice::from_xy(0,1))==2&&!h.rule_chess_grid_empty_truth({0},cc::CellChoice::from_xy(0,1)),"new live map consumed immediately");
    check(side.filled_cells[0].entity==3&&side.filled_cells[1].entity==4&&side.filled_cells[2].entity==2,"clear/add keeps insertion order");
    check(side.cells[old.offset]==battle::Cell{1,1}&&side.cells[old.offset+1]==battle::Cell{2,1},"old cells retained by canonical Span indices");
    check(h.s.item(2).collision.offset==old.offset&&h.s.item(2).affected[0].count==1&&h.s.item(2).affected[0][0]==3&&h.s.item(2).affected_cached,"move does not rebuild collision/current/cached affected");
    for(unsigned n=0;n<1500;++n)h.rule_chess_grid_move_one({0},2,cc::CellChoice::from_xy(0,1));
    check(!h.failed&&side.cell_count==side.cells.size()&&h.rule_chess_occupied_first(2)==cc::CellChoice::from_xy(0,1),"growth reallocation reads live canonical storage");
    check(side.cells[old.offset]==battle::Cell{1,1},"old index remains valid without borrowed pointer");
    check(same_stream(h.s.rng.core,before_rng.core)&&same_stream(h.s.rng.math,before_rng.math),"mutation has no RNG draw");
    const auto span=h.s.item(2).occupied;h.rule_chess_grid_clear({-1},2);
    h.rule_chess_grid_move_one({-1},2,cc::CellChoice::from_xy(7,7));
    check(h.s.item(2).occupied.offset==span.offset,"Null inventory void call does not replace occupied");
    check(h.rule_chess_occupied_first(no_entity).is_null()&&h.rule_chess_occupied_first(5).is_null(),"Null actor or empty occupied ->real Null");
    check(h.rule_chess_grid_item({0},{})==no_entity&&h.rule_chess_grid_item({-1},first)==no_entity&&!h.rule_chess_grid_empty_truth({-1},first),"nullable grid/query preserves exact object/truth domains");
}
CHESS_NOINLINE EntityId candidate_get(const Host& h,cc::CellChoice p){return h.rule_chess_grid_item({0},p);}
CHESS_NOINLINE EntityId reference_get(const RefMap& m,cc::CellChoice p){return m.get(p);}
CHESS_NOINLINE bool candidate_empty(const Host& h,cc::CellChoice p){return h.rule_chess_grid_empty_truth({0},p);}
CHESS_NOINLINE bool reference_empty(const RefMap& bag,const RefMap& filled,cc::CellChoice p){const auto q=as_gd(p);return bag.map.has(q)&&!filled.map.has(q);}
void exact_queries() {
    Host h;auto& side=h.s.sides[0];
    for(int n=0;n<69;++n){check(battle::spatial_set(side.bag_cells,{std::int16_t(n),1},5),"69 bag rows");if(n%2)check(battle::spatial_set(side.filled_cells,{std::int16_t(n),1},2),"filled odd rows");}
    RefMap bag(side.bag_cells),filled(side.filled_cells);CsrRestore restore;
    const F64 sub=std::bit_cast<F64>(std::uint64_t{1});
    const F64 snan=std::bit_cast<F64>(std::uint64_t{0x7ff0000000000001ULL});
    const std::array queries={cc::CellChoice::null(),cc::CellChoice::from_xy(0,1),cc::CellChoice::from_xy(-0.0,1),cc::CellChoice::from_xy(1,1),cc::CellChoice::from_xy(68,1),cc::CellChoice::from_xy(1.5,1),cc::CellChoice::from_xy(65536,1),cc::CellChoice::from_xy(sub,1),cc::CellChoice::from_xy(2,snan),cc::CellChoice::from_xy(std::numeric_limits<F64>::infinity(),1)};
    for(unsigned mode=0;mode<16;++mode)for(unsigned sticky:{0u,5u})for(auto p:queries) {
        _mm_setcsr(csr(mode,sticky));const auto want=reference_get(filled,p);const auto ec=_mm_getcsr();
        _mm_setcsr(csr(mode,sticky));const auto got=candidate_get(h,p);const auto ac=_mm_getcsr();
        check(got==want&&ac==ec,"query F64 no truncation/rounding and exact hash/compare flags");
        _mm_setcsr(csr(mode,sticky));const auto empty=reference_empty(bag,filled,p);const auto eec=_mm_getcsr();
        _mm_setcsr(csr(mode,sticky));const auto actual=candidate_empty(h,p);const auto aec=_mm_getcsr();
        check(actual==empty&&aec==eec,"bag membership first,filled membership only afterhit;16CSR");
    }
    // Empty dictionary must still retain source hash FP work for an sNaN.
    side.filled_cells.clear();RefMap empty(side.filled_cells);
    for(unsigned mode=0;mode<16;++mode){const auto p=cc::CellChoice::from_xy(snan,1);_mm_setcsr(csr(mode,0));(void)reference_get(empty,p);const auto ec=_mm_getcsr();_mm_setcsr(csr(mode,0));(void)candidate_get(h,p);check(_mm_getcsr()==ec,"empty map does not discard source hash FP comparisons");}
}
CHESS_NOINLINE cc::CellChoice dynamic_add(cc::CellChoice a,cc::CellChoice b){return cc::add(a,b);}
void bounded_zero_quotient() {
    CsrRestore restore;
    volatile F64 origin_x=1.0,offset_x=-1.0;
    for(unsigned mode=0;mode<16;++mode)for(unsigned sticky:{0u,5u}) {
        Host h;point(h,2,{{1,1}});auto& side=h.s.sides[0];check(battle::spatial_set(side.filled_cells,{1,1},2),"quotient original map");check(battle::spatial_set(side.bag_cells,{0,1},5),"quotient bag key");
        const auto origin=cc::CellChoice::from_xy(origin_x,1),delta=cc::CellChoice::from_xy(offset_x,0);
        _mm_setcsr(csr(mode,sticky));const auto destination=dynamic_add(origin,delta);const auto before=_mm_getcsr();
        h.rule_chess_grid_move_one({0},2,destination);const auto after=_mm_getcsr();const auto current=h.rule_chess_occupied_first(2);
        check(after==before&&!h.failed,"exact integer move storage adds no FP flags");
        check(current.vector.x==destination.vector.x&&current.vector.y==destination.vector.y,"canonical numeric equality under bounded +/-0 quotient");
        check(std::bit_cast<std::uint64_t>(current.vector.x)==0,"int16 canonical zero is positive");
        check(h.rule_chess_grid_item({0},destination)==2&&h.rule_chess_grid_item({0},current)==2,"map decisions preserve bothzero signs");
        if((mode&3u)==1u)check(std::bit_cast<std::uint64_t>(destination.vector.x)==0x8000000000000000ULL,"actual cancellation -0 retained in temporary");
        else check(std::bit_cast<std::uint64_t>(destination.vector.x)==0,"other rounding modes produce+0");
    }
}
void real_list_failure() {
    Host h;point(h,2,{{1,1}});h.s.sides[0].filled_cells.release();const auto span=h.s.item(2).occupied;const auto cells=h.s.sides[0].cells.size();
    fail_list_allocation=true;h.rule_chess_grid_move_one({0},2,cc::CellChoice::from_xy(0,1));fail_list_allocation=false;
    check(h.failed&&h.code==1111,"real GrowingList push failure is explicit capacity");
    check(h.s.item(2).occupied.offset==span.offset&&h.s.sides[0].cells.size()==cells,"failed map insertion does not publish replacement Span");
}
}
int main() {
 try {spatial_test::canonical_mutation();spatial_test::exact_queries();spatial_test::bounded_zero_quotient();spatial_test::real_list_failure();std::printf("{\"passed\":true,\"checks\":%llu,\"mxcsr_modes\":16,\"scope\":\"canonical spatial atom and bounded zero quotient;not whole Chess\"}\n",static_cast<unsigned long long>(checks));return 0;}
 catch(const std::exception& e){std::fprintf(stderr,"chess_spatial: %s\n",e.what());return 1;}
}
