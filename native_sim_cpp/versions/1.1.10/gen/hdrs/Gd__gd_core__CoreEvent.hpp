#pragma once
#pragma STDC FP_CONTRACT OFF
#include "../../gd_rt.hpp"
#include "../class_metas.hpp"
#include "../sym_ids.hpp"

struct Gd__gd_core__CoreEvent : public gd::GdObj {
    explicit Gd__gd_core__CoreEvent(gd::BattleCtx* ctx) : gd::GdObj(ctx) {}
    gd::GdVal f_id;
    gd::GdVal f_timestamp;
    gd::GdVal f_parentEvent;
    gd::GdVal f_origin;
    gd::GdVal f_type;
    gd::GdVal f_target;
    gd::GdVal f_params;
    gd::GdVal f_formatParams;
    gd::GdVal native_amount_val_ = gd::GdVal::null();
    gd::GdVal native_damage_val_ = gd::GdVal::null();
    bool native_has_amount_ = false;
    bool native_has_damage_ = false;
    bool native_params_escaped_ = false;
    uint8_t native_param_order_ = 0; // 0=none, 1=amt, 2=dmg, 3=amt_then_dmg, 4=dmg_then_amt
    inline void native_materialize_params() {
        if ((native_has_amount_ || native_has_damage_) && f_params.kind == gd::GdVal::Kind::Dict && f_params.dict) {
            static constexpr gd::GdStr s_amt = {"amount", 6u, 4152741449u};
            static constexpr gd::GdStr s_dmg = {"damage", 6u, 1508461632u};
            auto ins_amt = [&]() {
                if (native_has_amount_) {
                    f_params.dict->set(this->rt_ctx_->arena, gd::GdVal::from_str(&s_amt), native_amount_val_);
                    native_has_amount_ = false;
                }
            };
            auto ins_dmg = [&]() {
                if (native_has_damage_) {
                    f_params.dict->set(this->rt_ctx_->arena, gd::GdVal::from_str(&s_dmg), native_damage_val_);
                    native_has_damage_ = false;
                }
            };
            if (native_param_order_ == 4) {
                ins_dmg();
                ins_amt();
            } else {
                ins_amt();
                ins_dmg();
            }
            native_param_order_ = 0;
        }
        native_params_escaped_ = true;
    }
    gd::GdVal fn__init(const gd::GdVal* _args, int _argc);
    gd::GdVal fn_getType(const gd::GdVal* _args, int _argc);
    gd::GdVal fn_setTarget(const gd::GdVal* _args, int _argc);
    gd::GdVal fn_setParam(const gd::GdVal* _args, int _argc);
    gd::GdVal fn_getParam(const gd::GdVal* _args, int _argc);
    gd::GdVal fn_getAmount(const gd::GdVal* _args, int _argc);
    gd::GdVal fn_getAmountWithDefault(const gd::GdVal* _args, int _argc);
    gd::GdVal fn_hasParam(const gd::GdVal* _args, int _argc);
    gd::GdVal fn_getMainActor(const gd::GdVal* _args, int _argc);
    gd::GdVal fn_getOrigin(const gd::GdVal* _args, int _argc);
    gd::GdVal fn_fromCharacter(const gd::GdVal* _args, int _argc);
    gd::GdVal fn_getDepth(const gd::GdVal* _args, int _argc);
    const gd::GdClassMeta* meta() const override;
    void init_fields(gd::BattleCtx& gd_ctx) override;
    bool get_prop(gd::SymId prop, gd::GdVal& out) const override;
    bool set_prop(gd::BattleCtx& gd_ctx, gd::SymId prop, const gd::GdVal& val) override;
    bool has_own_method(gd::SymId m) const override;
    bool call_method(gd::BattleCtx& gd_ctx, gd::SymId m, const gd::GdVal* args, int argc, gd::GdVal& out) override;
    static gd::GdVal get_static_const_or_enum(gd::BattleCtx& gd_ctx, gd::SymId prop);
    static bool get_static_prop_fn(gd::SymId prop, gd::GdVal& out);
    static bool call_static_fn(gd::BattleCtx& gd_ctx, gd::SymId m, const gd::GdVal* args, int argc, gd::GdVal& out);
};
