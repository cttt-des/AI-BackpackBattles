#include "../generator/typed_arrays.hpp"
#include "../generator/descriptor_ref.hpp"
#include "../generator/context_ref.hpp"
#include "../generator/services_ref.hpp"
#include <algorithm>
#include <array>
#include <cstdio>
#include <initializer_list>
#include <stdexcept>
#include <vector>

// Executes the real query fragment and real inventory snapshot helper with a
// small typed Host. Context handles/virtual owned/getGems are dependency seams,
// not a simulation of production construction,RNG,callbacks or whole battles.
namespace static_v1::descriptor_inventory_tests {
unsigned checks=0;
void check(bool condition,const char* label) {++checks;if(!condition)throw std::runtime_error(label);}

struct Item {
    DescriptorRef descriptor{};
    I64 owner_type=0,face_direction=0;
    std::uint8_t side=0;
    bool placed=false;
    std::vector<EntityId> attached_slots;
};
struct Inventory {
    EntityId values[24]{};
    std::size_t count=0;
    void set(std::initializer_list<EntityId> prefix) {
        count=prefix.size();std::size_t n=0;
        for(auto id:prefix)values[n++]=id;
    }
};
struct State {
    std::vector<Item> items;
    struct Side {Inventory inventory;};
    std::array<Side,2> sides;
    Item& item(EntityId id) {return items.at(std::size_t(id)-2);}
    const Item& item(EntityId id) const {return items.at(std::size_t(id)-2);}
    void reset(std::size_t actual) {
        items.assign(actual,Item{});
        for(auto& side:sides) {side.inventory.count=0;std::fill_n(side.inventory.values,24,EntityId{2});}
    }
};
struct Host {
    State s;
    arrays::Store<EntityId> generated_item_arrays;
    EntityId context_player=0,context_opponent=1;
    std::vector<bool> owned_opponent;
    std::vector<EntityId> owned_calls;
    bool failed=false;
    enum class Domain {unsupported};
    struct RuleItemView {
        bool owns=false;
        std::span<const EntityId> borrowed;
        std::vector<EntityId> owned;
        RuleItemView()=default;
        RuleItemView(std::span<const EntityId> values):borrowed(values) {}
        std::size_t size() const {return owns?owned.size():borrowed.size();}
        EntityId operator[](std::size_t n) const {return owns?owned[n]:borrowed[n];}
    };
    explicit Host(std::size_t actual=14) {reset(actual);}
    void reset(std::size_t actual) {
        // Real Store active reset:old Ref/capture lifetimes end at this point.
        generated_item_arrays.reset();s.reset(actual);owned_opponent.assign(actual,false);
        context_player=0;context_opponent=1;owned_calls.clear();failed=false;
    }
    void stop(Domain,unsigned) {failed=true;}
    void rule_array_status(arrays::Status status) {if(status!=arrays::Status::ok)failed=true;}
    EntityId rule_context_player(ContextRef) const {return context_player;}
    EntityId rule_context_opponent(ContextRef) const {return context_opponent;}
    DescriptorRef rule_item_descriptor(EntityId id) const {return id==no_entity?no_descriptor:s.item(id).descriptor;}
    static bool rule_descriptor_equal(DescriptorRef a,DescriptorRef b) {return a==b;}
    bool rule_is_owned_by_opponent(EntityId id) {
        owned_calls.push_back(id);return owned_opponent.at(std::size_t(id)-2);
    }
    template<class Visit> void rule_gems(EntityId id,Visit visit) {
        // Dependency seam supplies attached slot order/snapshot. The real
        // inventory_atoms below performs the tops-then-gems concatenation.
        const auto slots=s.item(id).attached_slots;
        for(auto gem:slots)if(gem!=no_entity)visit(gem);
    }
#include "../generator/inventory_atoms.inc"
#include "../generator/descriptor_inventory_atoms.inc"
};

constexpr DescriptorRef a{17,true},b{18,true};
void populate(Host& h) {
    for(EntityId id=2;id<16;++id)h.s.item(id).descriptor=a;
    for(EntityId id:{EntityId{2},EntityId{3},EntityId{5}})h.s.item(id).owner_type=1;
    h.s.item(2).placed=true;h.s.item(3).placed=false;
    h.s.item(4).owner_type=3;h.s.item(4).placed=true;
    h.s.item(5).descriptor=b;h.s.item(5).placed=true;
    h.s.item(6).owner_type=0;h.s.item(6).placed=true;
    for(EntityId id:{EntityId{7},EntityId{8},EntityId{9},EntityId{10}})h.s.item(id).owner_type=7;
    h.s.item(7).placed=false;h.s.item(8).placed=false;h.s.item(9).descriptor=b;h.s.item(10).placed=true;
    h.s.item(2).attached_slots={7,no_entity,8};h.s.item(3).attached_slots={9};h.s.item(4).attached_slots={10};
    h.s.sides[0].inventory.set({2,3,4,5,6});
    h.s.item(11).owner_type=0;h.s.item(11).placed=false;
    h.s.item(12).owner_type=1;h.s.item(12).placed=false;
    h.s.item(13).owner_type=3;h.s.item(13).placed=true;
    h.s.item(14).owner_type=0;h.s.item(14).placed=false;
    h.s.item(15).owner_type=7;h.s.item(15).placed=false;
    h.s.item(11).attached_slots={14};h.s.item(12).attached_slots={no_entity,15};
    h.s.sides[1].inventory.set({11,12,13});
}
void expect(arrays::ItemArray value,std::initializer_list<EntityId> expected,const char* label) {
    check(!value.is_null(),label);
    check(arrays::size(value).value==static_cast<I64>(expected.size()),label);
    I64 index=0;for(auto id:expected)check(arrays::at(value,index++).value==id,label);
}
void constructed_prefix_order_and_player_filters() {
    Host h;populate(h);
    expect(h.rule_book_descriptor_items({},a,false),{2,3,7,8,10},"player owner filter and all tops before gems");
    check(h.rule_book_descriptor_count({},a,false)==5,"normal player count includes unplaced PlayerInventory");
    check(h.rule_book_placed_descriptor_count({},a)==4,"placed player excludes only unplaced PlayerInventory,not Socket");
    expect(h.rule_book_descriptor_items({},b,false),{5,9},"Descriptor identity filter retains top and attached gem order");
    // More typed objects and initialized spare inventory slots exist,but the
    // Source grid exposes only this currently constructed actual prefix.
    h.s.sides[0].inventory.count=2;
    auto before=h.rule_book_descriptor_items({},a,false);
    expect(before,{2,3,7,8},"partial construction excludes later top and its gem");
    h.s.sides[0].inventory.count=3;
    expect(h.rule_book_descriptor_items({},a,false),{2,3,7,8,10},"later constructed host publishes its attached gem");
    expect(before,{2,3,7,8},"old returned Array is an independent snapshot");
    check(!h.failed,"prefix and filters completed without failure");
}
void opponent_filter_and_actual_virtual_selection() {
    Host h;populate(h);
    expect(h.rule_book_descriptor_items({},a,true),{11,12,13,14,15},"opponent has no owner or placed filter");
    check(h.rule_book_descriptor_count({},a,true)==5,"opponent normal count");
    h.s.item(7).side=1;h.owned_opponent[7-2]=true;
    expect(h.rule_item_all_descriptor_items(7,a),{11,12,13,14,15},"Core wrapper uses actual virtual owned selection");
    check(h.owned_calls==std::vector<EntityId>{7},"get wrapper calls virtual owned once");
    check(h.rule_item_count_all_descriptor_items(7,a)==5,"Core normal count uses opponent branch");
    check(h.rule_item_count_placed_descriptor_items(7,a)==5,"Core placed count keeps opponent unfiltered");
    const auto calls=h.owned_calls.size();
    check(h.rule_book_placed_descriptor_count(h.rule_context_item_book({}),a)==4,"direct Book placed always player even for opponent caller context");
    check(h.owned_calls.size()==calls,"direct Book API does not consult caller ownership");
    check(!h.failed,"opponent and virtual tests completed");
}
void context_null_and_descriptor_identity() {
    Host h;populate(h);h.context_opponent=no_entity;
    const auto first=h.rule_book_descriptor_items({},a,true),second=h.rule_book_descriptor_items({},a,true);
    expect(first,{},"missing opponent returns nonnull empty Array");expect(second,{},"repeated missing opponent query is empty");
    check(!first.same_storage(second),"missing opponent getter makes a fresh header every time");
    check(h.rule_book_descriptor_count({},a,true)==0,"missing opponent count0 despite future-side backing data");
    // Raw pre-player Context is not admitted by the production after_setup
    // view. This seam only checks the helper's existing NoEntity handling.
    h.context_player=no_entity;
    expect(h.rule_book_descriptor_items({},a,false),{},"NoEntity player dependency returns fresh empty");
    check(h.rule_book_placed_descriptor_count({},a)==0,"NoEntity player dependency count0");
    h.context_player=0;
    expect(h.rule_book_descriptor_items({},DescriptorRef{17,false},false),{},"placeholder with same integer token is not full descriptor identity");
    expect(h.rule_book_descriptor_items({},no_descriptor,false),{},"Null descriptor argument is not wildcard or integer0");
    check(!h.failed,"null context and identity completed");
}
void fresh_headers_aliases_and_count_no_result_array() {
    Host h;populate(h);
    const auto first=h.rule_book_descriptor_items({},a,false),second=h.rule_book_descriptor_items({},a,false);
    check(!first.same_storage(second),"each nonempty result has a fresh header");
    auto alias=first;check(arrays::clear(alias)==arrays::Status::ok,"clear aliases one returned Array");
    expect(first,{},"Ref copy aliases returned result");expect(second,{2,3,7,8,10},"other fresh result is independent");
    expect(h.rule_book_descriptor_items({},a,false),{2,3,7,8,10},"result mutation does not mutate inventory or cache query");
    const auto headers=h.generated_item_arrays.active_arrays();
    check(h.rule_book_descriptor_count({},a,false)==5,"count still reads current inventory");
    check(h.generated_item_arrays.active_arrays()==headers,"I64 count does not expose or retain a result Array");
}
void next_battle_resets_actual_prefix_and_array_store() {
    Host h;populate(h);expect(h.rule_book_descriptor_items({},a,false),{2,3,7,8,10},"first battle query");
    h.reset(3); // Do not dereference any Ref from the preceding battle.
    check(h.generated_item_arrays.active_arrays()==0,"actual Array Store prefix reset");
    check(h.s.items.size()==3&&h.s.sides[0].inventory.count==0&&h.s.sides[1].inventory.count==0,"new actual entity and inventory prefixes");
    const DescriptorRef next{91,true};h.s.item(2).descriptor=next;h.s.item(2).owner_type=1;h.s.item(2).placed=true;
    h.s.sides[0].inventory.set({2});h.context_opponent=no_entity;
    expect(h.rule_book_descriptor_items({},next,false),{2},"new query uses only new constructed prefix");
    expect(h.rule_book_descriptor_items({},a,false),{},"previous descriptor and old gem slots do not leak");
    check(h.rule_book_placed_descriptor_count({},next)==1,"new placed count");
    check(!h.failed,"reset test completed");
}
} // namespace static_v1::descriptor_inventory_tests

int main() {
    using namespace static_v1::descriptor_inventory_tests;
    try {
        constructed_prefix_order_and_player_filters();
        opponent_filter_and_actual_virtual_selection();
        context_null_and_descriptor_identity();
        fresh_headers_aliases_and_count_no_result_array();
        next_battle_resets_actual_prefix_and_array_store();
        std::printf("{\"passed\":true,\"kind\":\"descriptor_inventory_fragment_component\",\"checks\":%u,\"battles\":0,"
                    "\"actual_fragment_included\":true,\"inventory_fragment_included\":true,\"actual_dll_differential\":false,\"complete_battle\":false}\n",checks);
        return 0;
    } catch(const std::exception& error) {
        std::fprintf(stderr,"%s\n",error.what());
        std::printf("{\"passed\":false,\"checks\":%u,\"battles\":0}\n",checks);return 1;
    }
}
