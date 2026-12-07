// Include INSIDE Runtime after array_atoms.inc, with chess_cells_types.hpp
// outside Runtime. Root owns generated_chess_cells Store and lifecycle.reset.
chess_cells::Cells rule_chess_cells_empty() {
    return rule_array_value(generated_chess_cells.make_empty());
}
chess_cells::Cells rule_chess_cells_duplicate(chess_cells::Cells values,bool deep=false) {
    (void)deep; // CellChoice elements are flat values;no nested deep-copy work.
    return rule_array_value(generated_chess_cells.duplicate(values));
}
chess_cells::Capture rule_chess_cells_capture(chess_cells::Cells values) const noexcept {
    return chess_cells::capture(values);
}
void rule_core_shuffle_engine_chess_cells(CoreRngRef,chess_cells::Cells values) {
    // Actual CoreRng.shuffleEngine -> Array.shuffle -> ctx.math_rng.randi.
    // Only fresh public CABI trace-off and private no-watch arrays are bound.
    chess_cells::math_shuffle(values,s.rng.math);
}
chess_cells::CellChoice rule_chess_cell_add(chess_cells::CellChoice a,chess_cells::CellChoice b) const noexcept {return chess_cells::add(a,b);}
chess_cells::CellChoice rule_chess_cell_sub(chess_cells::CellChoice a,chess_cells::CellChoice b) const noexcept {return chess_cells::sub(a,b);}
chess_cells::CellChoice rule_chess_cell_mul(chess_cells::CellChoice a,chess_cells::CellChoice b) const noexcept {return chess_cells::mul(a,b);}
template<chess_cells::Scalar N> chess_cells::CellChoice rule_chess_cell_mul(chess_cells::CellChoice a,N b) const noexcept {return chess_cells::mul(a,b);}
template<chess_cells::Scalar N> chess_cells::CellChoice rule_chess_cell_mul(N a,chess_cells::CellChoice b) const noexcept {return chess_cells::mul(a,b);}
chess_cells::CellChoice rule_chess_cell_div(chess_cells::CellChoice a,chess_cells::CellChoice b) const noexcept {return chess_cells::div(a,b);}
template<chess_cells::Scalar N> chess_cells::CellChoice rule_chess_cell_div(chess_cells::CellChoice a,N b) const noexcept {return chess_cells::div(a,b);}
chess_cells::CellChoice rule_chess_cell_neg(chess_cells::CellChoice a) const noexcept {return chess_cells::neg(a);}
chess_cells::CellChoice rule_chess_cell_round(chess_cells::CellChoice a) const noexcept {return chess_cells::round(a);}
bool rule_chess_cell_is_vector(chess_cells::CellChoice a) const noexcept {return a.is_vector();}
I64 rule_chess_cell_typeof(chess_cells::CellChoice a) const noexcept {return chess_cells::source_typeof(a);}
bool rule_chess_cell_equal(chess_cells::CellChoice a,chess_cells::CellChoice b) const noexcept {return a==b;}
bool rule_chess_cell_truth(chess_cells::CellChoice a) const noexcept {return chess_cells::truth(a);}
std::uint64_t rule_chess_cell_hash(chess_cells::CellChoice a) const noexcept {return chess_cells::hash(a);}
chess_cells::Vector2 rule_chess_cell_vector_assume_present(chess_cells::CellChoice a) const noexcept {return chess_cells::vector_assume_present(a);}
F64 rule_chess_cell_x(chess_cells::Vector2 a) const noexcept {return chess_cells::x(a);}
F64 rule_chess_cell_y(chess_cells::Vector2 a) const noexcept {return chess_cells::y(a);}
