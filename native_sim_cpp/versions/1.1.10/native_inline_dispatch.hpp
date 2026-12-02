#pragma once
#include "gd_rt.hpp"
#include "gen/sym_ids.hpp"
#include "gen/class_metas.hpp"
#include <array>
#include "gen/hdrs/Gd__gd_core__CoreItem.hpp"
#include "gen/hdrs/Gd__gd_core__CoreContext.hpp"
#include "gen/hdrs/Gd__gd_core__CoreCharacter.hpp"
#include "gen/hdrs/Gd__gd_core__CoreBuff.hpp"
#include "gen/hdrs/Gd__gd_core__CoreRng.hpp"
#include "gen/hdrs/Gd__gd_core_items__Gems__Gem.hpp"
namespace gd {
inline bool native_trace_diag_enabled(const GdVal& ctx_val) {
    if (ctx_val.kind == GdVal::Kind::Obj && ctx_val.obj &&
            ctx_val.obj->meta() == &META_Gd__gd_core__CoreContext) {
        const auto& rng_val = static_cast<const Gd__gd_core__CoreContext*>(ctx_val.obj)->f_rng;
        if (rng_val.kind == GdVal::Kind::Obj && rng_val.obj &&
                rng_val.obj->meta() == &META_Gd__gd_core__CoreRng) {
            const auto* rng = static_cast<const Gd__gd_core__CoreRng*>(rng_val.obj);
            return native_scalar_truth(rng->f_oracle_trace) &&
                   native_scalar_truth(rng->f__stacktrace);
        }
    }
    return true;
}
using NativeResolvedFn = GdVal (*)(GdObj*, const GdVal*, int);
using NativePropertyFn = GdVal GdObj::*;
struct NativePropertyRow { std::array<NativePropertyFn,82> getters; };
struct NativeSecondaryRow { std::array<NativeResolvedFn,192> methods; };
struct NativeMethodRow { const GdClassMeta* metadata; const NativePropertyRow* properties; const NativeSecondaryRow* secondary; uint64_t type_mask; std::array<NativeResolvedFn,128> methods; };
inline constexpr auto native_resolved_slots=[] { std::array<int8_t,static_cast<size_t>(SYM_GEN_Dragon_2878)+1> value{}; value.fill(-1);
    value[SYM_GEN_trigger_143]=0;
    value[SYM_GEN_doCooldownEffect_144]=1;
    value[SYM_GEN_dealDamage_220]=2;
    value[SYM_GEN_addItem_1618]=3;
    value[SYM_GEN_activate_150]=4;
    value[SYM_GEN_giveStacks_201]=5;
    value[SYM_GEN_gainStacks_1030]=6;
    value[SYM_GEN__behavior_call_504]=7;
    value[SYM_GEN_onItemAdded_437]=8;
    value[SYM_GEN_emitEvent_1593]=9;
    value[SYM_GEN_onDealtDamage_908]=10;
    value[SYM_GEN__tickChargePath_506]=11;
    value[SYM_GEN_combatStart_127]=12;
    value[SYM_GEN_heal_327]=13;
    value[SYM_GEN_onItemActivated_938]=14;
    value[SYM_GEN_addToInventory_120]=15;
    value[SYM_GEN_onCombatStart_934]=16;
    value[SYM_GEN_stackChanged_232]=17;
    value[SYM_GEN_prepareItems_1320]=18;
    value[SYM_GEN__readyInit_140]=19;
    value[SYM_GEN_loseStacks_1032]=20;
    value[SYM_GEN_setup_72]=21;
    value[SYM_GEN_prepare_122]=22;
    value[SYM_GEN_addSpeed_273]=23;
    value[SYM_GEN__chargeEnterCell_323]=24;
    value[SYM_GEN_giveMana_216]=25;
    value[SYM_GEN_getNextFreeLabelPosition_378]=26;
    value[SYM_GEN_giveHeat_218]=27;
    value[SYM_GEN_emitSignal_1592]=28;
    value[SYM_GEN_onTriggerItemActivated_2474]=29;
    value[SYM_GEN_cacheAffectedCells_416]=30;
    value[SYM_GEN_giveBlock_203]=31;
    value[SYM_GEN_getP_188]=32;
    value[SYM_GEN_character_74]=33;
    value[SYM_GEN_connectForCombat_500]=34;
    value[SYM_GEN_getAffectedItems_420]=35;
    value[SYM_GEN_getP1_263]=36;
    value[SYM_GEN_hasType_79]=37;
    value[SYM_GEN_setState_382]=38;
    value[SYM_GEN_opponent_75]=39;
    value[SYM_GEN_getP_m_189]=40;
    value[SYM_GEN_getP2_264]=41;
    value[SYM_GEN_hasHit_1523]=42;
    value[SYM_GEN_getP3_265]=43;
    value[SYM_GEN_getDescriptor_1660]=44;
    value[SYM_GEN_getNumAffectedItems_427]=45;
    value[SYM_GEN_getChance_171]=46;
    value[SYM_GEN_miniActivate_470]=47;
    value[SYM_GEN_tick_1516]=48;
    value[SYM_GEN_isBag_83]=49;
    value[SYM_GEN_getStacks_1023]=50;
    value[gd::SYM_randf_range]=51;
    value[SYM_GEN_canAffect_286]=52;
    value[SYM_GEN_getItemsInCells_1608]=53;
    value[SYM_GEN_canAffect_lightning_289]=54;
    value[SYM_GEN_canAffect_secondary_287]=55;
    value[SYM_GEN_canAffect_tertiary_288]=56;
    value[SYM_GEN_getGemMode_972]=57;
    value[SYM_GEN_getGemsNoNull_497]=58;
    value[SYM_GEN_getItemsInside_924]=59;
    value[SYM_GEN_addMetric_230]=60;
    value[SYM_GEN_snapshotItemMetric_1383]=61;
    value[SYM_GEN_trace_diag_1741]=62;
    value[SYM_GEN_getOwnOrPlayerInventory_400]=63;
    value[SYM_GEN_snapshotItemTooltipStat_1384]=64;
    value[SYM_GEN_playActivationSound_148]=65;
    value[SYM_GEN_isWeapon_82]=66;
    value[SYM_GEN_tickVisualMotion_1137]=67;
    value[SYM_GEN_hasCooldown_95]=68;
    value[SYM_GEN_getAffectedCellsInInventory_cached_415]=69;
    value[SYM_GEN_getItemsInAffectedCells_cached_423]=70;
    value[SYM_GEN_getItem_389]=71;
    value[SYM_GEN_hasCharacter_73]=72;
    value[SYM_GEN_getCellsForGlobalPositions_401]=73;
    value[SYM_GEN__hasBehaviorMethod_503]=74;
    value[SYM_GEN_getAffectedCells_tilemap_408]=75;
    value[SYM_GEN_getAffectedCellsAfterRotate_409]=76;
    value[SYM_GEN_getAffectedCells_noRotate_412]=77;
    value[SYM_GEN_getAffectedPoints_413]=78;
    value[SYM_GEN_getAffectedCellsInInventory_414]=79;
    value[SYM_GEN_checkActivationLimit_151]=80;
    value[SYM_GEN_playDropSound_149]=81;
    value[SYM_GEN_createEvent_Activation_1380]=82;
    value[SYM_GEN_flip_1735]=83;
    value[SYM_GEN_getHeat_1251]=84;
    value[SYM_GEN_getP_check_262]=85;
    value[SYM_GEN_getAmplificationChancePercent_195]=86;
    value[SYM_GEN_applyBonusChance_170]=87;
    value[SYM_GEN_getCooldown_102]=88;
    value[SYM_GEN_adjustCooldown_107]=89;
    value[SYM_GEN_bare_randf_range_1743]=90;
    value[SYM_GEN_getBaseChance_168]=91;
    value[SYM_GEN_getCold_1254]=92;
    value[SYM_GEN_getSpeed_92]=93;
    value[SYM_GEN_speed_93]=94;
    value[SYM_GEN_getStackSpeedMods_94]=95;
    value[SYM_GEN_changeAmplificiationChancePercent_196]=96;
    value[SYM_GEN_rollPercent_1760]=97;
    value[SYM_GEN_hasTag_81]=98;
    value[SYM_GEN_rollChance_173]=99;
    value[SYM_GEN_reset_1025]=100;
    value[SYM_GEN_getMana_1244]=101;
    value[SYM_GEN_getAmount_1576]=102;
    value[SYM_GEN_onManaChanged_1929]=103;
    value[SYM_GEN_canApplyEffect_920]=104;
    value[SYM_GEN_onBuffChanged_2006]=105;
    value[SYM_GEN_getParamModified_190]=106;
    value[SYM_GEN_canBeEmpowered_90]=107;
    value[SYM_GEN_hasStartofBattle_126]=108;
    value[SYM_GEN_canAffect_global_2014]=109;
    value[SYM_GEN_otherCharacter_1477]=110;
    value[SYM_GEN_useStamina_116]=111;
    value[SYM_GEN_attack_941]=112;
    value[SYM_GEN_useMana_332]=113;
    value[SYM_GEN_cleanseRandomDebuffs_356]=114;
    value[SYM_GEN_giveMaxHealth_317]=115;
    value[SYM_GEN_giveLucky_215]=116;
    value[SYM_GEN_giveMostBuffs_367]=117;
    value[SYM_GEN_onPreDealDamage_early_945]=118;
    value[SYM_GEN_onPrepare_123]=119;
    value[SYM_GEN_changeChargedItemStat_326]=120;
    value[SYM_GEN_onChargeEnteredCell_2059]=121;
    value[SYM_GEN_emitCharge_2058]=122;
    value[SYM_GEN_giveSpikes_209]=123;
    value[SYM_GEN_chargeReceived_324]=124;
    value[SYM_GEN_onChargeReceived_2129]=125;
    value[SYM_GEN_giveRandomBuffs_369]=126;
    value[SYM_GEN_combatEndDeferred_1335]=127;
    return value; }();
inline constexpr unsigned NATIVE_SEC_INIT_SLOT = 97;
inline constexpr auto native_secondary_slots=[] {
    std::array<int16_t,static_cast<size_t>(SYM_GEN_Dragon_2878)+1> value{}; value.fill(-1);
    value[SYM_GEN_canDamage_89]=0;
    value[SYM_GEN_getBaseMinDamage_152]=1;
    value[SYM_GEN_setCooldownActive_97]=2;
    value[SYM_GEN_combatEnd_131]=3;
    value[SYM_GEN_pickRandomElement_1746]=4;
    value[SYM_GEN_canAffect_color_290]=5;
    value[SYM_GEN_getTypedDamageFactor_155]=6;
    value[SYM_GEN_getBuffDamageMod_1258]=7;
    value[SYM_GEN_getBlock_204]=8;
    value[SYM_GEN_showCooldownSmooth_793]=9;
    value[SYM_GEN_rebuildTimerSeen_139]=10;
    value[SYM_GEN_onPostCombatStart_129]=11;
    value[SYM_GEN_onPreCombatStart_125]=12;
    value[SYM_GEN_cacheAffectedItemsForCombat_119]=13;
    value[SYM_GEN_disconnectCombat_502]=14;
    value[SYM_GEN_initSockets_388]=15;
    value[SYM_GEN_onCombatEnd_132]=16;
    value[SYM_GEN_postCombatStart_128]=17;
    value[SYM_GEN_preCombatStart_124]=18;
    value[SYM_GEN_addItemCells_1617]=19;
    value[SYM_GEN_getAffectedCellsAfterRotate_primary_410]=20;
    value[SYM_GEN_getAffectedCellsAfterRotate_secondary_411]=21;
    value[SYM_GEN_onAddToInventory_419]=22;
    value[SYM_GEN_getLucky_1237]=23;
    value[SYM_GEN_staminaChanged_233]=24;
    value[SYM_GEN_spawnLabel_379]=25;
    value[SYM_GEN_getRelativeHealth_302]=26;
    value[SYM_GEN_isBattleRageItem_85]=27;
    value[SYM_GEN_getCurrentHealth_1154]=28;
    value[SYM_GEN_onAffectedItemAdded_435]=29;
    value[SYM_GEN_getSpikes_1223]=30;
    value[SYM_GEN_getBaseChance2_169]=31;
    value[SYM_GEN_getAccuracy_194]=32;
    value[SYM_GEN_getBaseAccuracy_193]=33;
    value[SYM_GEN_getBaseStaminaCost_111]=34;
    value[SYM_GEN_isEmpty_923]=35;
    value[SYM_GEN_getStaminaCost_112]=36;
    value[SYM_GEN_rollDoubleAttackEffect_187]=37;
    value[SYM_GEN_dealtDamage_224]=38;
    value[SYM_GEN_applyTemporaryMaxHealthGain_1161]=39;
    value[SYM_GEN_getItemInCell_1607]=40;
    value[SYM_GEN_changeMaxHealthTemporary_1162]=41;
    value[SYM_GEN_flushLoggingQueue_1591]=42;
    value[SYM_GEN_setLoggingMode_1588]=43;
    value[SYM_GEN_playActivateAnimation_1142]=44;
    value[SYM_GEN_getBuffAccuracyMod_1259]=45;
    value[SYM_GEN_updateItem_1553]=46;
    value[SYM_GEN_preDealDamage_early_222]=47;
    value[SYM_GEN_canActivate_91]=48;
    value[SYM_GEN_getCritChancePercent_178]=49;
    value[SYM_GEN_getMinDamage_156]=50;
    value[SYM_GEN_getMaxDamage_157]=51;
    value[SYM_GEN_bare_draw_seq_1742]=52;
    value[SYM_GEN_randIntRange_1764]=53;
    value[SYM_GEN_pickRandomStacks_358]=54;
    value[SYM_GEN_preDealDamage_late_223]=55;
    value[SYM_GEN_connectEvent_1595]=56;
    value[SYM_GEN_getCritTokens_182]=57;
    value[SYM_GEN_changeCritChancePercent_181]=58;
    value[SYM_GEN_getChance2_172]=59;
    value[SYM_GEN_setDamage_1551]=60;
    value[SYM_GEN_addBonusDamage_161]=61;
    value[SYM_GEN_onItemTypeChanged_458]=62;
    value[SYM_GEN_canTriggerSpikes_1532]=63;
    value[SYM_GEN_init_1022]=64;
    value[SYM_GEN_reactToItemTypeChange_457]=65;
    value[SYM_GEN_isA_245]=66;
    value[SYM_GEN_canBlockDamageRes_1943]=67;
    value[SYM_GEN__rotVecQuarterTurns_322]=68;
    value[SYM_GEN_modifyParam_191]=69;
    value[SYM_GEN_changeAmplificiationChancePercent_allBuffs_197]=70;
    value[SYM_GEN_getRarity_236]=71;
    value[SYM_GEN_activateCooldown_98]=72;
    value[SYM_GEN_canTriggerVampirism_1533]=73;
    value[SYM_GEN_gainsBuffs_296]=74;
    value[SYM_GEN_getTopLeftCell_443]=75;
    value[SYM_GEN_onStateChanged_383]=76;
    value[SYM_GEN_giveStaminaRegeneration_1270]=77;
    value[SYM_GEN_snapshotItemState_1385]=78;
    value[SYM_GEN_reactsToCharges_299]=79;
    value[SYM_GEN_isNeutral_246]=80;
    value[SYM_GEN_giveMana_capped_335]=81;
    value[SYM_GEN_isCooldownActive_96]=82;
    value[SYM_GEN_getPrice_392]=83;
    value[SYM_GEN_getMostStacks_361]=84;
    value[SYM_GEN_isVulnerable_1291]=85;
    value[SYM_GEN_onAffectedItemInsideAdded_928]=86;
    value[SYM_GEN_getItemsAndGems_1604]=87;
    value[SYM_GEN_isOwnedByOpponent_251]=88;
    value[SYM_GEN__filter_1665]=89;
    value[SYM_GEN__sideItems_1663]=90;
    value[SYM_GEN_isTypeInInventory_805]=91;
    value[SYM_GEN_isCrafted_800]=92;
    value[SYM_GEN_advanceCooldownPercent_146]=93;
    value[SYM_GEN_gainStamina_1164]=94;
    value[SYM_GEN_giveStamina_318]=95;
    value[SYM_GEN__nativeF32_1502]=96;
    value[gd::SYM__init]=97;
    value[gd::SYM_getTriggerPriority]=98;
    value[gd::SYM_set_state]=99;
    value[gd::SYM_fill]=100;
    value[gd::SYM_empty]=101;
    value[gd::SYM_randi_range]=102;
    value[gd::SYM_shuffle]=103;
    value[SYM_GEN_activateItems_1322]=104;
    value[SYM_GEN_dealFatigueDamage_1328]=105;
    value[SYM_GEN_giveRegeneration_214]=106;
    value[SYM_GEN_inflictPoison_211]=107;
    value[SYM_GEN_stealRandomBuff_373]=108;
    value[SYM_GEN_giveStacksTemporary_202]=109;
    value[SYM_GEN_removeRandomBuffs_372]=110;
    value[SYM_GEN_advanceCooldownSeconds_147]=111;
    value[SYM_GEN_removeBlock_205]=112;
    value[SYM_GEN_loseBlock_206]=113;
    value[SYM_GEN_takeFatigueDamage_1196]=114;
    value[SYM_GEN_takeDamage_1148]=115;
    value[SYM_GEN_isItemInInventory_1671]=116;
    value[SYM_GEN_isItemInInventory_opponent_1672]=117;
    value[SYM_GEN_useStacks_1219]=118;
    value[SYM_GEN_gainStacksTemporary_1218]=119;
    value[SYM_GEN_gainMana_1246]=120;
    value[SYM_GEN_stun_330]=121;
    value[SYM_GEN_loseHealth_1157]=122;
    value[SYM_GEN_drainStamina_117]=123;
    value[SYM_GEN_loseBlind_1243]=124;
    value[SYM_GEN_getDebuffStacks_1216]=125;
    value[SYM_GEN_countItemsInInventoryOfType_1668]=126;
    value[SYM_GEN_countItemsInInventoryOfType_opponent_1669]=127;
    value[SYM_GEN_gainTemporary_1031]=128;
    value[SYM_GEN_addDynamicType_242]=129;
    value[SYM_GEN_fromDict_1726]=130;
    value[SYM_GEN_tryUseMana_333]=131;
    value[SYM_GEN_giveAllBuffs_370]=132;
    value[SYM_GEN_sendCharge_320]=133;
    value[SYM_GEN_giveEmpower_217]=134;
    value[SYM_GEN_inflictCold_351]=135;
    value[SYM_GEN_inflictBlind_213]=136;
    value[SYM_GEN_inflictRandomDebuffs_357]=137;
    value[SYM_GEN_consume_381]=138;
    value[SYM_GEN_pickRandomStacksToGive_359]=139;
    value[SYM_GEN_setItem_1550]=140;
    value[SYM_GEN_getAffectedGoldValue_494]=141;
    value[SYM_GEN_checkTrigger_1821]=142;
    value[SYM_GEN_consumePotion_1848]=143;
    value[SYM_GEN_getItemsInAffectedCells_422]=144;
    value[SYM_GEN_onItemRemoved_438]=145;
    value[SYM_GEN_getDescription_642]=146;
    value[SYM_GEN_discard_764]=147;
    value[SYM_GEN_setStat_115]=148;
    value[SYM_GEN_onFusingFinished_848]=149;
    value[SYM_GEN_isInInventory_971]=150;
    value[SYM_GEN_gainBlock_1222]=151;
    value[SYM_GEN_gainHeat_1253]=152;
    value[SYM_GEN_getBuffStacks_1215]=153;
    value[SYM_GEN_setCraftedEffects_2379]=154;
    value[SYM_GEN_setGem_396]=155;
    value[SYM_GEN_setFaceDirectionInstant_467]=156;
    value[SYM_GEN_logEvent_1357]=157;
    value[SYM_GEN_emitAndLog_1594]=158;
    value[SYM_GEN_defer_1482]=159;
    value[SYM_GEN_setParam_1574]=160;
    value[SYM_GEN_getParam_1575]=161;
    value[SYM_GEN_createEvent_1354]=162;
    value[SYM_GEN_getOrigin_1580]=163;
    value[SYM_GEN_setTarget_1573]=164;
    value[SYM_GEN_getP4_266]=165;
    value[SYM_GEN_onAfterEffectFinished_145]=166;
    value[SYM_GEN_stop_1780]=167;
    value[SYM_GEN_start_1779]=168;
    value[SYM_GEN_newItemTimer_135]=169;
    value[SYM_GEN_getItems_1603]=170;
    value[SYM_GEN_giveVampirism_210]=171;
    value[SYM_GEN_getBuffs_1390]=172;
    value[SYM_GEN_getDebuffs_1391]=173;
    value[SYM_GEN_reduceSpeed_274]=174;
    value[SYM_GEN_changeVaryingDamage_162]=175;
    value[SYM_GEN_getP5_267]=176;
    value[SYM_GEN_getGemPower_973]=177;
    value[SYM_GEN_useRegeneration_346]=178;
    value[SYM_GEN_dealEffectDamage_221]=179;
    value[SYM_GEN_changeStaminaFactor_305]=180;
    value[SYM_GEN_getAffectedItemsInside_927]=181;
    value[SYM_GEN_truth_1389]=182;
    value[SYM_GEN_insertCounter_452]=183;
    value[SYM_GEN_addCritChancePercent_179]=184;
    value[SYM_GEN_giveBuffPower_303]=185;
    value[SYM_GEN_useLucky_350]=186;
    value[SYM_GEN_getFirstAffectedItem_428]=187;
    value[SYM_GEN_canBlock_291]=188;
    value[SYM_GEN_useHeat_354]=189;
    value[SYM_GEN_deactivateCooldown_99]=190;
    value[SYM_GEN_insertParameter_644]=191;
    return value;
}();
bool native_resolved_row_matches(const GdObj*,const NativeMethodRow*);
inline constexpr std::array<const GdClassMeta*,8> native_type_targets={&META_Gd__gd_core_items__Gems__Gem,&META_Gd__gd_core__CoreItem,&META_Gd__gd_core_items__Item,&META_Gd__gd_core_items__Exclusive__Chess__ChessPiece,&META_Gd__gd_core_items__Card,&META_Gd__gd_core_items__Dagger,&META_Gd__gd_core_items__Goobert,&META_Gd__gd_core_items__RangerCollar};

void native_type_constructor_hit(unsigned);
#if defined(_MSC_VER)
__forceinline
#elif defined(__GNUC__)
__attribute__((always_inline)) inline
#else
inline
#endif
bool native_inline_is_type(BattleCtx& ctx,const GdVal& value,const GdClassMeta* target) {
    if(!target || value.kind!=GdVal::Kind::Obj || !value.obj)return false;
    if(ctx.native_resolved_dispatch) {
        const NativeMethodRow* row=value.obj->native_call_row_;
        if(row) {
            if(ctx.native_resolved_audit && !native_resolved_row_matches(value.obj,row)) {
                ++ctx.native_resolved_counts[4];
            } else if(row->metadata) {
                if(ctx.native_resolved_collect)native_type_constructor_hit(0);
                for(unsigned i=0;i<native_type_targets.size();++i)
                    if(target==native_type_targets[i])return (row->type_mask & (uint64_t{1}<<i))!=0;
                return row->metadata->is_subclass_of(target);
            }
        }
        if(ctx.native_resolved_collect)native_type_constructor_hit(1);
    }
    return gd::gd_is_type(value,target);
}
inline bool native_inline_self_type(BattleCtx* ctx,GdObj* object,const GdClassMeta* target) {
    if(ctx)return native_inline_is_type(*ctx,GdVal::from_obj(object),target);
    return gd::gd_is_type(GdVal::from_obj(object),target);
}

inline constexpr auto native_property_slots=[] { std::array<int8_t,static_cast<size_t>(SYM_GEN_Dragon_2878)+1> value{}; value.fill(-1);
    value[SYM_GEN_rng_1406]=0;
    value[SYM_GEN_item_book_1421]=1;
    value[SYM_GEN_util_1407]=2;
    value[SYM_GEN_combat_log_1410]=3;
    value[SYM_GEN_bus_1408]=4;
    value[SYM_GEN_event_1517]=5;
    value[SYM_GEN_hooks_1409]=6;
    value[SYM_GEN_damage_1518]=7;
    value[SYM_GEN_descriptor_2]=8;
    value[SYM_GEN_identifier_1673]=9;
    value[SYM_GEN_damageSource_24]=10;
    value[SYM_GEN_playerId_1046]=11;
    value[SYM_GEN_time_1411]=12;
    value[SYM_GEN_origin_1546]=13;
    value[SYM_GEN_player_1302]=14;
    value[SYM_GEN_minDam_1675]=15;
    value[SYM_GEN_curChargedItem_1648]=16;
    value[SYM_GEN_occupiedCells_52]=17;
    value[SYM_GEN_ownerType_49]=18;
    value[SYM_GEN_oracle_trace_1729]=19;
    value[SYM_GEN_timer_pass_epoch_1445]=20;
    value[SYM_GEN_inventory_5]=21;
    value[SYM_GEN__stacktrace_1731]=22;
    value[SYM_GEN_opponent_75]=23;
    value[SYM_GEN_amount_1041]=24;
    value[SYM_GEN_types_1544]=25;
    value[SYM_GEN_lastChargedItem_1647]=26;
    value[SYM_GEN_timeout_1042]=27;
    value[SYM_GEN_combat_1420]=28;
    value[SYM_GEN_INVENTORY_1093]=29;
    value[SYM_GEN_name_7]=30;
    value[SYM_GEN_cd_1679]=31;
    value[SYM_GEN_buffs_1048]=32;
    value[SYM_GEN_frame_counter_1413]=33;
    value[SYM_GEN_shopChance_1683]=34;
    value[SYM_GEN_cube_advanced_1426]=35;
    value[SYM_GEN_signalName_1013]=36;
    value[SYM_GEN_type_1005]=37;
    value[SYM_GEN_placedByPlayer_50]=38;
    value[SYM_GEN_placed_6]=39;
    value[SYM_GEN_chainPosition_882]=40;
    value[SYM_GEN_cards_1832]=41;
    value[SYM_GEN_pieceColor_2135]=42;
    value[SYM_GEN_items_1092]=43;
    value[SYM_GEN_rope_speedups_1425]=44;
    value[SYM_GEN_baseStaminaRegen_1057]=45;
    value[SYM_GEN_stackType_2388]=46;
    value[SYM_GEN_animationScene_1695]=47;
    value[SYM_GEN_nextCell_1652]=48;
    value[SYM_GEN_in_physics_timer_pass_1446]=49;
    value[SYM_GEN_activationAni_1717]=50;
    value[SYM_GEN_curRecipe_577]=51;
    value[SYM_GEN_healthDamage_1519]=52;
    value[SYM_GEN_fatigueDamageSource_1430]=53;
    value[SYM_GEN_gainedStacks_1714]=54;
    value[SYM_GEN_extraCds_1680]=55;
    value[SYM_GEN_flickerMinDist_1697]=56;
    value[SYM_GEN_flickerMaxDist_1698]=57;
    value[SYM_GEN_flickerMinSpeed_1699]=58;
    value[SYM_GEN_flickerMaxSpeed_1700]=59;
    value[SYM_GEN_fight_ended_1305]=60;
    value[SYM_GEN_accuracy_1545]=61;
    value[SYM_GEN_params_1570]=62;
    value[SYM_GEN_ctx_3]=63;
    value[SYM_GEN_elapsed_1651]=64;
    value[SYM_GEN_callbackDelays_1650]=65;
    value[SYM_GEN_inventoryCells_1649]=66;
    value[SYM_GEN_active_1653]=67;
    value[SYM_GEN__visual_kind_1123]=68;
    value[SYM_GEN__visual_generation_1125]=69;
    value[SYM_GEN_id_1566]=70;
    value[SYM_GEN_chance_1681]=71;
    value[SYM_GEN_paramBases_1712]=72;
    value[SYM_GEN_minDamage_1542]=73;
    value[SYM_GEN_maxDamage_1543]=74;
    value[SYM_GEN_flags_1547]=75;
    value[SYM_GEN_critChancePercent_15]=76;
    value[SYM_GEN_chance2_1682]=77;
    value[SYM_GEN_below_master_1414]=78;
    value[SYM_GEN_target_1569]=79;
    value[SYM_GEN_timestamp_1567]=80;
    value[SYM_GEN_parentEvent_1568]=81;
    return value; }();
bool try_native_resolved_property(BattleCtx&,GdObj*,SymId,GdVal&);
void native_inline_property_hit(unsigned);
void native_inline_hot_slot_hit(unsigned);
#if defined(_MSC_VER)
__forceinline
#elif defined(__GNUC__)
__attribute__((always_inline)) inline
#else
inline
#endif
GdVal native_inline_get_prop(BattleCtx& ctx,const GdVal& recv,SymId prop) {
    const int slot=prop<native_property_slots.size()?native_property_slots[prop]:-1;
    if(slot>=0 && prop!=SYM_resource_path && ctx.native_resolved_dispatch &&
       recv.kind==GdVal::Kind::Obj && recv.obj) {
        const NativeMethodRow* row=recv.obj->native_call_row_;
        if(row && (!ctx.native_resolved_audit || native_resolved_row_matches(recv.obj,row))) {
            const auto function=row->properties ? row->properties->getters[slot] : nullptr;
            if(function) {
                if(ctx.native_resolved_collect) {native_inline_property_hit(0);if(slot>=32)native_inline_hot_slot_hit(1);}
                return recv.obj->*function;
            }
            if(ctx.native_resolved_collect)native_inline_property_hit(1);
            return gd::get_prop(ctx,recv,prop);
        }
        GdVal out;
        if(try_native_resolved_property(ctx,recv.obj,prop,out))return out;
    }
    return gd::get_prop(ctx,recv,prop);
}

void native_inline_variant_hit(unsigned);
#if defined(_MSC_VER)
__forceinline
#elif defined(__GNUC__)
__attribute__((always_inline)) inline
#else
inline
#endif
GdVal native_inline_call(BattleCtx& ctx,const GdVal& recv,SymId method,const GdVal* args,int argc) {
    if(recv.kind==GdVal::Kind::Obj && recv.obj==ctx.native_hooks_ptr && ctx.native_hooks_ptr && method!=SYM_GEN_logEvent_1357 && recv.obj->has_own_method(method)) {
        return GdVal::null();
    }
    const int slot=method<native_resolved_slots.size()?native_resolved_slots[method]:-1;
    const int sec_slot=slot<0 && method<native_secondary_slots.size()?native_secondary_slots[method]:-1;
    if((slot>=0 || sec_slot>=0) && ctx.native_resolved_dispatch && recv.kind==GdVal::Kind::Obj && recv.obj) {
        const NativeMethodRow* row=recv.obj->native_call_row_;
        // Audit before reading the row, just like the original dispatcher.
        if(row && (!ctx.native_resolved_audit || native_resolved_row_matches(recv.obj,row))) {
            const NativeResolvedFn function=(slot>=0)?row->methods[slot]:(row->secondary?row->secondary->methods[sec_slot]:nullptr);
            if(function) {
                if(ctx.native_resolved_collect) {++ctx.native_resolved_counts[0];if(slot>=112)native_inline_hot_slot_hit(0);}
                return function(recv.obj,args,argc);
            }
        }
    }
    if(ctx.native_resolved_dispatch) {
        if(recv.kind==GdVal::Kind::Arr) {
            GdArr* a=recv.arr;
            if(!a)return GdVal::null();
            switch(method) {
                case SYM_size:
                    if(ctx.native_resolved_collect)native_inline_variant_hit(0);
                    return GdVal::from_int(a->len);
                case SYM_empty:
                    if(ctx.native_resolved_collect)native_inline_variant_hit(1);
                    return GdVal::from_bool(a->len == 0);
                case SYM_has:
                    if(ctx.native_resolved_collect)native_inline_variant_hit(2);
                    return GdVal::from_bool(argc >= 1 && a->has_val(args[0]));
                case SYM_front:
                    if(ctx.native_resolved_collect)native_inline_variant_hit(3);
                    return a->len > 0 ? a->data[0] : GdVal::null();
                case SYM_back:
                    if(ctx.native_resolved_collect)native_inline_variant_hit(4);
                    return a->len > 0 ? a->data[a->len - 1] : GdVal::null();
                // 仍调用原成员函数，保留数组别名、扩容及watch变更时点。
                case SYM_push_back:
                case SYM_append:
                    if(argc>=1)a->push_back(ctx.arena,args[0]);
                    return GdVal::null();
                case SYM_append_array:
                    if(argc>=1 && args[0].kind==GdVal::Kind::Arr)a->append_array(ctx.arena,args[0].arr);
                    return GdVal::null();
                case SYM_clear: {
                    NativeTimerMutation mutation(a->timer_watch);
                    a->len=0;return GdVal::null();
                }
                case SYM_resize:
                    // Float转Int的异常标志继续由原通用体处理。
                    if(argc>=1) {
                        if(args[0].kind==GdVal::Kind::Float)break;
                        a->resize(ctx.arena,args[0].as_int());
                    }
                    return GdVal::null();
                case SYM_fill:
                    if(argc>=1)a->fill(args[0]);
                    return GdVal::null();
                case SYM_duplicate: {
                    if(argc>=1 && (args[0].kind==GdVal::Kind::Float || args[0].kind==GdVal::Kind::Vec2 || args[0].kind==GdVal::Kind::Color))break;
                    const bool deep=argc>=1 && gd_truth(args[0]);
                    return GdVal::from_arr(a->duplicate(ctx.arena,deep));
                }
                default:break;
            }
        } else if(recv.kind==GdVal::Kind::Dict) {
            GdDict* d=recv.dict;
            if(!d)return GdVal::null();
            switch(method) {
                case SYM_size:
                    if(ctx.native_resolved_collect)native_inline_variant_hit(5);
                    return GdVal::from_int(d->len);
                case SYM_empty:
                    if(ctx.native_resolved_collect)native_inline_variant_hit(6);
                    return GdVal::from_bool(d->len == 0);
                case SYM_has:
                    if(ctx.native_resolved_collect)native_inline_variant_hit(7);
                    return GdVal::from_bool(argc >= 1 && d->has(args[0]));
                case SYM_get:
                    if(ctx.native_resolved_collect)native_inline_variant_hit(8);
                    return argc >= 1 ? d->get(args[0], argc >= 2 ? args[1] : GdVal::null()) : GdVal::null();
                case SYM_keys:return GdVal::from_arr(d->keys(ctx.arena));
                case SYM_values:return GdVal::from_arr(d->values(ctx.arena));
                default:break;
            }
        } else if(recv.kind==GdVal::Kind::Enum) {
            const GdEnum* e=recv.en;
            if(!e)return GdVal::null();
            switch(method) {
                case SYM_size:return GdVal::from_int(e->len);
                case SYM_empty:return GdVal::from_bool(e->len==0);
                case SYM_has:
                    return GdVal::from_bool(argc>=1 && args[0].kind==GdVal::Kind::Str && args[0].str && e->has(std::string_view(args[0].str->data,args[0].str->len)));
                case SYM_keys:return GdVal::from_arr(e->keys_arr(ctx.arena));
                case SYM_values:return GdVal::from_arr(e->values_arr(ctx.arena));
                default:break;
            }
        } else if(recv.kind==GdVal::Kind::ClassRef && method!=SYM_new) {
            if(ctx.native_resolved_collect)native_inline_variant_hit(9);
            if(recv.cls && recv.cls->call_static_fn) {
                native_timer_observe_class(ctx,recv.cls);
                GdVal out=GdVal::null();
                if(recv.cls->call_static_fn(ctx,method,args,argc,out))return out;
            }
            // A false callback is already executed; the original returns Null.
            return GdVal::null();
        }
    }
    // No virtual/user call has happened yet; fallback performs it exactly once.
    return gd::call_method(ctx,recv,method,args,argc);
}

void native_frame_segment_hit(unsigned);
struct NativeFrameSegmentSnapshot {
    const Gd__gd_core__CoreCharacter* stun_character=nullptr;
    const Gd__gd_core__CoreCharacter* speed_character=nullptr;
    bool stunned_value=false;
    double speed_value=0.0;
    void clear() {stun_character=nullptr;speed_character=nullptr;}
    bool stunned(const Gd__gd_core__CoreCharacter* character,bool collect) {
        if(stun_character!=character) {
            stunned_value=character->f_stunnedDuration.as_float()>0.0;
            stun_character=character;
            if(collect)native_frame_segment_hit(1);
        } else if(collect)native_frame_segment_hit(2);
        return stunned_value;
    }
    template<class Compute> double speed_increment(
            const Gd__gd_core__CoreCharacter* character,bool collect,Compute compute) {
        if(speed_character!=character) {
            speed_value=compute();speed_character=character;
            if(collect)native_frame_segment_hit(3);
        } else if(collect)native_frame_segment_hit(4);
        return speed_value;
    }
};
inline void native_frame_segment_hit_if(bool collect,unsigned index) {
    if(collect)native_frame_segment_hit(index);
}
__attribute__((noinline, cold))
inline void native_frame_segment_slow_fallback(Gd__gd_core__CoreItem* item,
        NativeFrameSegmentSnapshot& snapshot, const GdVal& delta_value, bool collect) {
    snapshot.clear();
    native_frame_segment_hit_if(collect, 5);
    item->fn_physicsTick(&delta_value, 1);
}

__attribute__((noinline, cold))
inline GdVal native_frame_segment_gem_character(Gd__gd_core__CoreItem* item,
        NativeFrameSegmentSnapshot& snapshot, bool collect) {
    snapshot.clear();
    native_frame_segment_hit_if(collect, 6);
    return static_cast<Gd__gd_core_items__Gems__Gem*>(item)->fn_character(nullptr, 0);
}

__attribute__((noinline, cold))
inline double native_frame_segment_get_speed_fallback(Gd__gd_core__CoreItem* item,
        NativeFrameSegmentSnapshot& snapshot) {
    snapshot.clear();
    return item->fn_getSpeed(nullptr, 0).as_float();
}

__attribute__((noinline, cold))
inline void native_frame_segment_show_cooldown(Gd__gd_core__CoreItem* item,
        Gd__gd_core__CoreContext& context, NativeFrameSegmentSnapshot& snapshot,
        double left, bool collect) {
    const gd::GdVal progress[] = {gd::GdVal::from_obj(item), gd::GdVal::from_float(1.0 - left / item->f_iterationCooldown.as_float())};
    snapshot.clear();
    native_frame_segment_hit_if(collect, 7);
    gd::native_inline_call(*item->rt_ctx_, context.f_hooks, SYM_GEN_showCooldown_794, progress, 2);
}

__attribute__((noinline, cold))
inline void native_frame_segment_trigger(Gd__gd_core__CoreItem* item,
        NativeFrameSegmentSnapshot& snapshot, bool collect) {
    snapshot.clear();
    native_frame_segment_hit_if(collect, 8);
    gd::native_inline_call(*item->rt_ctx_, gd::GdVal::from_obj(item), SYM_GEN_trigger_143, nullptr, 0);
}

inline double native_frame_segment_buff_speed(Gd__gd_core__CoreItem* item,
        NativeFrameSegmentSnapshot& snapshot, const Gd__gd_core__CoreCharacter* character, bool collect) {
    const auto* buffs = character->f_buffs.dict;
    const auto stacks = [&](int64_t type) {
        const auto slot = static_cast<uint32_t>(type - 100);
        const auto* entries = buffs->entries;
        if (slot < buffs->len && entries[slot].key.i == type)
            return static_cast<const Gd__gd_core__CoreBuff*>(entries[slot].val.obj)->f_current.as_int();
        const auto stack = buffs->get(gd::GdVal::from_int(type));
        return stack.kind == gd::GdVal::Kind::Obj && stack.obj
            ? static_cast<const Gd__gd_core__CoreBuff*>(stack.obj)->f_current.as_int() : int64_t{0};
    };
    const auto bonus = item->f_speedScale.as_float() + snapshot.speed_increment(character, collect, [&] {
        return static_cast<double>(stacks(107) - stacks(110)) * 0.02;
    });
    const auto modified = bonus >= 0.0 ? 1.0 + bonus : 1.0 / (1.0 - bonus);
    return modified < 0.1 ? 0.1 : (modified > 10.0 ? 10.0 : modified);
}

__attribute__((noinline, cold))
inline double native_frame_segment_override_left(Gd__gd_core__CoreItem* item,
        NativeFrameSegmentSnapshot& snapshot, const Gd__gd_core__CoreCharacter* character,
        bool collect, double delta) {
    const auto* display = item->f_statDisplayOverrides.arr;
    const auto override = display && display->len > 3 && !display->data[3].is_null()
        ? display->data[3] : gd::GdVal::null();
    double speed = 1.0;
    const bool uses_override = !override.is_null() && gd::native_scalar_truth(override);
    if (uses_override) {
        speed = override.as_float();
    } else if (gd::native_scalar_truth(item->f_placed) && !item->f_character_.is_null()) {
        speed = character ? native_frame_segment_buff_speed(item, snapshot, character, collect)
                          : native_frame_segment_get_speed_fallback(item, snapshot);
    }
    return uses_override && !override.is_num() ? 0.0 : item->f_triggerTime.as_float() - delta * speed;
}

__attribute__((always_inline))
inline void native_frame_segment_tick_trusted(Gd__gd_core__CoreItem* item,
        NativeFrameSegmentSnapshot& snapshot, bool collect, bool is_gem, double delta) {
    native_frame_segment_hit_if(collect, 0);
    if (!([&] { const auto& active = item->f__cooldown_active; if (active.kind == gd::GdVal::Kind::Bool) [[likely]] return active.b; return gd::native_scalar_truth(active); }())) return;
    auto& context = *static_cast<Gd__gd_core__CoreContext*>(item->f_ctx.obj);
    const auto blocked = item->f__cooldown_blocked_epoch.as_int();
    if (blocked >= 0 && blocked == context.f_timer_pass_epoch.as_int()) return;

    if (collect) [[unlikely]] native_type_constructor_hit(0);
    const auto receiver = is_gem
        ? native_frame_segment_gem_character(item, snapshot, collect)
        : item->f_character_;
    const auto* character = receiver.kind == gd::GdVal::Kind::Obj
        ? static_cast<const Gd__gd_core__CoreCharacter*>(receiver.obj) : nullptr;
    if (character && snapshot.stunned(character, collect)) return;

    double left;
    if (item->native_speed_override_maybe_) [[unlikely]] {
        left = native_frame_segment_override_left(item, snapshot, character, collect, delta);
    } else {
        double speed = 1.0;
        if (gd::native_scalar_truth(item->f_placed) && !item->f_character_.is_null()) {
            speed = character ? native_frame_segment_buff_speed(item, snapshot, character, collect)
                              : native_frame_segment_get_speed_fallback(item, snapshot);
        }
        left = item->f_triggerTime.as_float() - delta * speed;
    }
    item->f_triggerTime = gd::GdVal::from_float(left);
    if (gd::native_scalar_truth(context.f_show_cooldown_progress)) [[unlikely]] {
        native_frame_segment_show_cooldown(item, context, snapshot, left, collect);
    }
    if (item->f_triggerTime.as_float() <= 0.0) [[unlikely]] {
        native_frame_segment_trigger(item, snapshot, collect);
    }
}

inline void native_frame_segment_tick(Gd__gd_core__CoreItem* item,
        NativeFrameSegmentSnapshot& snapshot,const GdVal& delta_value) {
    const auto* row=item->native_call_row_;
    auto* battle=item->rt_ctx_;
    const bool collect=battle && battle->native_resolved_collect;
    if(!battle || !battle->native_resolved_dispatch || !row ||
       (battle->native_resolved_audit && !native_resolved_row_matches(item,row)) || !row->metadata) {
        native_frame_segment_slow_fallback(item, snapshot, delta_value, collect);
        return;
    }
    native_frame_segment_tick_trusted(item, snapshot, collect, (row->type_mask & uint64_t{1}) != 0, delta_value.as_float());
}

} // namespace gd

namespace gd { bool native_try_behavior_chain(BattleCtx&,GdObj*,const GdVal&,const GdVal&,bool,GdVal&); }
namespace gd {
void native_dispatch_chain_hit(unsigned);
inline bool native_try_flat_funcref(BattleCtx& ctx,const GdVal& value,const GdVal& arguments,GdVal& out) {
    if(!ctx.native_resolved_dispatch || value.kind!=GdVal::Kind::FuncRef || !value.fr)return false;
    const auto* reference=value.fr;
    if(!reference->instance || reference->method==SYM_NONE || (reference->binds && reference->binds->len))return false;
    const auto method=reference->method;
    const int slot=method<native_resolved_slots.size()?native_resolved_slots[method]:-1;
    if(slot<0)return false;
    auto* object=reference->instance;const auto* row=object->native_call_row_;
    if(!row || (ctx.native_resolved_audit && !native_resolved_row_matches(object,row)))return false;
    const auto function=row->methods[slot];if(!function)return false;
    const GdVal* args=nullptr;int count=0;
    if(arguments.kind==GdVal::Kind::Arr && arguments.arr){args=arguments.arr->data;count=static_cast<int>(arguments.arr->len);}
    if(ctx.native_resolved_collect){++ctx.native_resolved_counts[1];if(slot>=112)native_inline_hot_slot_hit(0);native_dispatch_chain_hit(3);}
    out=function(object,args,count);return true;
}
}
