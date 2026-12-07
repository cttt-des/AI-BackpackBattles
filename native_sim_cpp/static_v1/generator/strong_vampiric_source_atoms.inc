// Runtime member fragment after array_atoms.inc. Reuse the REAL battle Int
// Store:stable headers,allocation status,begin reset,high-water lifetime.
strong_vampiric::Ref rule_strong_vampiric_fifo_new() {
    return {rule_int_array_empty()};
}
void rule_strong_vampiric_fifo_clear(strong_vampiric::Ref queue) {
    rule_array_status(strong_vampiric::clear(queue));
}
void rule_strong_vampiric_fifo_push(strong_vampiric::Ref queue,F64 amount) {
    rule_array_status(strong_vampiric::push(queue,amount));
}
F64 rule_strong_vampiric_fifo_subpop(F64 current,strong_vampiric::Ref queue) {
    return strong_vampiric::subpop(current,queue);
}
