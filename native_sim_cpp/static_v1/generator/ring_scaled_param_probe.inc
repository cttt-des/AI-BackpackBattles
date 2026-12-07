// Extracted verbatim from frozen scan_ring_typed.hpp; component only.
template<class Host>
inline F64 rule_MagicRing_e21ede1595__getScaledParam(Host& h, EntityId self, static_v1::ring_params::Key v___argument_0, F64 v___argument_1) {
    const static_v1::ring_params::Key t21814 = v___argument_0;
    static_v1::ring_params::Key v_stackName = t21814;
    const F64 t21815 = v___argument_1;
    F64 v_paramScale = t21815;
    const static_v1::ring_params::Key t21816 = v_stackName;
    const F64 t21817 = h.rule_ring_param_get(self, t21816);
    const F64 t21818 = v_paramScale;
    const F64 t21819 = numeric::mul(t21817, t21818);
    const F64 t21820 = numeric::round(t21819);
    return t21820;
}

