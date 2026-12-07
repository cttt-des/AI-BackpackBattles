// Include INSIDE Runtime;CellF64/CellView are the shared types from charge_ref.hpp.
// Only geometry_extension_atoms_contract.json's source-certified recipes may
// call these kernels. No ItemId/metadata-name dispatch or GUI geometry lives here.

static bool rule_geometry_contains(CellView cells,CellF64 needle) noexcept {
    return geometry::contains(cells,needle);
}

static std::vector<CellF64> rule_geometry_line(CellView cells,CellF64 direction,I64 distance) {
    return geometry::line(cells,direction,distance);
}

static bool rule_geometry_choose_up_shape(CellView collision,I64 face,I64 second_face) noexcept {
    // COLD admission check,BEFORE setup/RNG. A missing Source Array index is
    // Null;Null+Vector2.UP is Null,and its returned array contains a Null cell.
    // CellView cannot encode that shape. Never replace it with Vec2(0,0)/[].
    return collision.count>(face==second_face?std::size_t{1}:std::size_t{0});
}
static std::vector<CellF64> rule_geometry_choose_up_assume_valid(CellView collision,I64 face,I64 second_face) {
    // Cold recipe admission has proved the required index exists. No fallback
    // or repeat foreign-shape guard belongs in the admitted kernel.
    const auto& selected=collision[face==second_face?1:0];
    return {geometry::up_point(selected)};
}

// The caller appends these points AFTER the immutable packed tile sequence.
// Do not deduplicate the concatenation:Source getAffectedPoints adds arrays,
// so a tile cell equal to an extension cell remains present twice.
