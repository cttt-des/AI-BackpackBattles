#pragma once
#include "../runtime/types.hpp"
#include "../runtime/numeric_value.hpp"
#include <cstddef>
#include <limits>
#include <memory>
#include <type_traits>
#include <utility>
#include <vector>

namespace static_v1 {
// Shared minimal readonly geometry view for literal Source Vector2 arrays.
// Integer literals convert exactly;computed coordinates remain Source F64.
struct CellF64 { F64 x,y; };
struct CellView {
    const CellF64* data=nullptr;
    std::size_t count=0;
    constexpr const CellF64& operator[](std::size_t index) const noexcept {return data[index];}
};
struct CellTableView {
    const CellView* data=nullptr;
    std::size_t count=0;
};
namespace charge {struct State;}
struct ChargeRef {
    charge::State* value=nullptr;
    friend constexpr bool operator==(ChargeRef,ChargeRef)=default;
};
inline constexpr ChargeRef no_charge{};
inline constexpr bool charge_truth(ChargeRef ref) noexcept {return ref.value!=nullptr;}
namespace charge {
struct State {
    EntityId last_charged_item=no_entity,cur_charged_item=no_entity;
    std::vector<CellF64> inventory_cells;
    std::vector<F64> callback_delays;
    F64 elapsed=0.0;
    I64 next_cell=2;
    bool active=true;
};
// Source registerMotion retains each charge until later physics frames. The
// pool also keeps dead objects alive until battle reset,so aliases retain object
// identity. unique_ptr nodes survive vector growth during nested sendCharge.
class Store {
    std::vector<std::unique_ptr<State>> nodes_;
    std::size_t active_=0;
public:
    Store()=default;
    Store(const Store&)=delete;
    Store& operator=(const Store&)=delete;
    ChargeRef make() {
        if(active_==nodes_.size())nodes_.push_back(std::make_unique<State>());
        auto& state=*nodes_[active_++];
        state.last_charged_item=state.cur_charged_item=no_entity;
        state.inventory_cells.clear();state.callback_delays.clear();
        state.elapsed=0.0;state.next_cell=2;state.active=true;
        return {&state};
    }
    void reset() noexcept {
        // Reset only actual previous objects;retain their backing allocation.
        // All previous-battle handles become invalid,as with Source arena reset.
        for(std::size_t i=0;i<active_;++i) {
            nodes_[i]->inventory_cells.clear();nodes_[i]->callback_delays.clear();
        }
        active_=0;
    }
    std::size_t size() const noexcept{return active_;}
};
}
static_assert(std::is_trivially_copyable_v<ChargeRef>);
static_assert(sizeof(ChargeRef)==sizeof(void*));
} // namespace static_v1
