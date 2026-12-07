// Include inside Runtime. Mapping/read primitives only;getScaledParam's
// original Float multiplication and round remain generated Source AST.
ring_params::Key rule_ring_stack_key(I64 stack) {
    switch(stack) {
        case 101:return ring_params::Key::lucky;
        case 102:return ring_params::Key::regeneration;
        case 103:return ring_params::Key::vampirism;
        case 104:return ring_params::Key::spikes;
        case 105:return ring_params::Key::mana;
        case 106:return ring_params::Key::empower;
        case 107:return ring_params::Key::heat;
        case 108:return ring_params::Key::poison;
        case 109:return ring_params::Key::blind;
        case 110:return ring_params::Key::cold;
        default:stop(Domain::unsupported,2800);return ring_params::Key::lucky;
    }
}
ring_params::Key rule_ring_scale_key(I64 original_plus_one) {
    switch(original_plus_one) {
        case 1:return ring_params::Key::scale1;
        case 2:return ring_params::Key::scale2;
        case 3:return ring_params::Key::scale3;
        case 4:return ring_params::Key::scale4;
        default:stop(Domain::unsupported,2801);return ring_params::Key::scale1;
    }
}
F64 rule_ring_param_get(EntityId self,ring_params::Key key) {
    // Existing getP raw metadata semantics,including absent Float+0. No live
    // modified-parameter groups or leaf-specific effect arithmetic here.
    catalog::ParamKey parameter;
    switch(key) {
        case ring_params::Key::lucky:parameter=catalog::ParamKey::lucky;break;
        case ring_params::Key::regeneration:parameter=catalog::ParamKey::regeneration;break;
        case ring_params::Key::vampirism:parameter=catalog::ParamKey::vampirism;break;
        case ring_params::Key::spikes:parameter=catalog::ParamKey::spikes;break;
        case ring_params::Key::mana:parameter=catalog::ParamKey::mana;break;
        case ring_params::Key::empower:parameter=catalog::ParamKey::empower;break;
        case ring_params::Key::heat:parameter=catalog::ParamKey::heat;break;
        case ring_params::Key::poison:parameter=catalog::ParamKey::poison;break;
        case ring_params::Key::blind:parameter=catalog::ParamKey::blind;break;
        case ring_params::Key::cold:parameter=catalog::ParamKey::cold;break;
        case ring_params::Key::scale1:parameter=catalog::ParamKey::scale1;break;
        case ring_params::Key::scale2:parameter=catalog::ParamKey::scale2;break;
        case ring_params::Key::scale3:parameter=catalog::ParamKey::scale3;break;
        case ring_params::Key::scale4:parameter=catalog::ParamKey::scale4;break;
        default:stop(Domain::unsupported,2802,self);return F64{0.0};
    }
    return catalog::param(rule_kind(self),parameter);
}
