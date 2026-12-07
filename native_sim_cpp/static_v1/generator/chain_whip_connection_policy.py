"""Exact82 opponent-seven-Buff registration;ordinary callback/leaf Source stays intact.

Root seams: unconditional guard_contract before Host selection; enabled validate
at Compiler setup; authorize_fanout after resolved Source KEY and BEFORE lookup
in literal_callback_fanouts (so missing/off cannot fall back). Pass original node.
Existing three fanout presets bypass this policy entirely. No runtime atom added.
"""
import copy,json
from pathlib import Path
import frontend as F
import typed_pass as T
from source_identifier_projection import cpp_function
POLICY='chain_whip_opponent_buffs'
OWNER='gd_core_items/Exclusive/ChainWhip.gd'
EVIL='gd_core_items/Exclusive/EvilHat.gd'
WEAPON='gd_core_items/Weapon.gd'
ITEM='gd_core_items/Item.gd'
CORE='gd_core/CoreItem.gd'
KEY=CORE+'::connectToOpponentBuffs'
METHOD='onPrepare'
CALLBACK='onOpponentBuffsChanged'
PATH='$.body[1].expr'
WALK_PATH='$[1].expr'
UNIVERSE='6cccf196a7abb1192a751f88e3da657d329ba30873c404d558b3aa84dc13fe0c'
SOURCE_SHA='95638c094ee6d554bc9db59f02d5c183da5556d15951ac4c4054ec5caee22243'
SIGNALS=['character_'+name+'_changed'for name in ('lucky','regeneration','vampirism','spikes','mana','empower','heat')]
TYPES=list(range(101,108))
SECTIONS=('calls','literal_methods','literal_calls','static_calls','entries','helper_signatures','entry_points')
OWN_METHODS={'gd_core_items/Exclusive/ChainWhip.gd': ['onPrepare', 'onOpponentBuffsChanged', 'onPreDealDamage_early', '_readyInit'], 'gd_core_items/Weapon.gd': ['attack', 'doCooldownEffect', '_readyInit'], 'gd_core_items/Item.gd': ['_readyInit'], 'gd_core/CoreItem.gd': ['_readyInit', 'prepare', 'character', 'opponent', 'connectForCombat', 'connectToOpponentBuffs', 'addBonusDamage', 'removeRandomBuffs', 'heal', 'getP1', 'getP3', 'getP']}
CANONICAL_ROWS=[['calls', 'gd_core/CoreItem.gd::_readyInit', {'args': [], 'cpp': 'h.rule_base_ready({self})', 'result': 'void'}], ['calls', 'gd_core/CoreItem.gd::addBonusDamage', [{'args': ['i64'], 'cpp': 'h.rule_add_bonus_damage({self}, {arg0})', 'result': 'void'}, {'args': ['f64'], 'cpp': 'h.rule_add_bonus_damage({self}, {arg0})', 'result': 'void'}, {'args': ['bool'], 'cpp': 'h.rule_add_bonus_damage({self}, {arg0})', 'result': 'void'}, {'args': ['i64', 'i64'], 'cpp': 'h.rule_add_bonus_damage({self}, {arg0}, numeric::truth({arg1}))', 'result': 'void'}, {'args': ['i64', 'f64'], 'cpp': 'h.rule_add_bonus_damage({self}, {arg0}, numeric::truth({arg1}))', 'result': 'void'}, {'args': ['i64', 'bool'], 'cpp': 'h.rule_add_bonus_damage({self}, {arg0}, numeric::truth({arg1}))', 'result': 'void'}, {'args': ['f64', 'i64'], 'cpp': 'h.rule_add_bonus_damage({self}, {arg0}, numeric::truth({arg1}))', 'result': 'void'}, {'args': ['f64', 'f64'], 'cpp': 'h.rule_add_bonus_damage({self}, {arg0}, numeric::truth({arg1}))', 'result': 'void'}, {'args': ['f64', 'bool'], 'cpp': 'h.rule_add_bonus_damage({self}, {arg0}, numeric::truth({arg1}))', 'result': 'void'}, {'args': ['bool', 'i64'], 'cpp': 'h.rule_add_bonus_damage({self}, {arg0}, numeric::truth({arg1}))', 'result': 'void'}, {'args': ['bool', 'f64'], 'cpp': 'h.rule_add_bonus_damage({self}, {arg0}, numeric::truth({arg1}))', 'result': 'void'}, {'args': ['bool', 'bool'], 'cpp': 'h.rule_add_bonus_damage({self}, {arg0}, numeric::truth({arg1}))', 'result': 'void'}]], ['calls', 'gd_core/CoreItem.gd::character', {'args': [], 'cpp': 'h.rule_base_character({self})', 'result': 'character'}], ['calls', 'gd_core/CoreItem.gd::heal', [{'args': [], 'cpp': 'h.rule_heal_default({self})', 'dispatches': ['character'], 'requires_mutable_param_layout': True, 'result': 'void'}, {'args': ['null'], 'cpp': 'h.rule_heal_default({self})', 'dispatches': ['character'], 'requires_mutable_param_layout': True, 'result': 'void'}, {'args': ['null', 'event'], 'cpp': 'h.rule_heal_default({self}, {arg1})', 'dispatches': ['character'], 'requires_mutable_param_layout': True, 'result': 'void'}, {'args': ['i64'], 'cpp': 'h.rule_heal({self}, {arg0})', 'dispatches': ['character'], 'result': 'void'}, {'args': ['i64', 'event'], 'cpp': 'h.rule_heal({self}, {arg0}, {arg1})', 'dispatches': ['character'], 'result': 'void'}, {'args': ['f64'], 'cpp': 'h.rule_heal({self}, {arg0})', 'dispatches': ['character'], 'result': 'void'}, {'args': ['f64', 'event'], 'cpp': 'h.rule_heal({self}, {arg0}, {arg1})', 'dispatches': ['character'], 'result': 'void'}, {'args': ['bool'], 'cpp': 'h.rule_heal({self}, {arg0})', 'dispatches': ['character'], 'result': 'void'}, {'args': ['bool', 'event'], 'cpp': 'h.rule_heal({self}, {arg0}, {arg1})', 'dispatches': ['character'], 'result': 'void'}]], ['calls', 'gd_core/CoreItem.gd::opponent', {'args': [], 'cpp': 'h.rule_base_opponent({self})', 'result': 'character'}], ['calls', 'gd_core/CoreItem.gd::prepare', {'args': [], 'cpp': 'h.rule_base_prepare({self})', 'dispatches': ['cacheAffectedItemsForCombat', 'onPrepare'], 'result': 'void'}], ['calls', 'gd_core/CoreItem.gd::removeRandomBuffs', [{'args': ['i64'], 'cpp': 'h.rule_remove_random_buffs({self}, {arg0}, no_event)', 'dispatches': ['opponent'], 'emits_signals': ['character_lucky_changed', 'character_regeneration_changed', 'character_vampirism_changed', 'character_spikes_changed', 'character_mana_changed', 'character_empower_changed', 'character_heat_changed'], 'phase': 'after_setup', 'result': 'void'}, {'args': ['i64', 'event'], 'cpp': 'h.rule_remove_random_buffs({self}, {arg0}, {arg1})', 'dispatches': ['opponent'], 'emits_signals': ['character_lucky_changed', 'character_regeneration_changed', 'character_vampirism_changed', 'character_spikes_changed', 'character_mana_changed', 'character_empower_changed', 'character_heat_changed'], 'phase': 'after_setup', 'result': 'void'}, {'args': ['f64'], 'cpp': 'h.rule_remove_random_buffs({self}, {arg0}, no_event)', 'dispatches': ['opponent'], 'emits_signals': ['character_lucky_changed', 'character_regeneration_changed', 'character_vampirism_changed', 'character_spikes_changed', 'character_mana_changed', 'character_empower_changed', 'character_heat_changed'], 'phase': 'after_setup', 'result': 'void'}, {'args': ['f64', 'event'], 'cpp': 'h.rule_remove_random_buffs({self}, {arg0}, {arg1})', 'dispatches': ['opponent'], 'emits_signals': ['character_lucky_changed', 'character_regeneration_changed', 'character_vampirism_changed', 'character_spikes_changed', 'character_mana_changed', 'character_empower_changed', 'character_heat_changed'], 'phase': 'after_setup', 'result': 'void'}, {'args': ['bool'], 'cpp': 'h.rule_remove_random_buffs({self}, {arg0}, no_event)', 'dispatches': ['opponent'], 'emits_signals': ['character_lucky_changed', 'character_regeneration_changed', 'character_vampirism_changed', 'character_spikes_changed', 'character_mana_changed', 'character_empower_changed', 'character_heat_changed'], 'phase': 'after_setup', 'result': 'void'}, {'args': ['bool', 'event'], 'cpp': 'h.rule_remove_random_buffs({self}, {arg0}, {arg1})', 'dispatches': ['opponent'], 'emits_signals': ['character_lucky_changed', 'character_regeneration_changed', 'character_vampirism_changed', 'character_spikes_changed', 'character_mana_changed', 'character_empower_changed', 'character_heat_changed'], 'phase': 'after_setup', 'result': 'void'}]], ['calls', 'gd_core_items/Item.gd::_readyInit', {'args': [], 'cpp': 'h.rule_base_ready({self})', 'result': 'void'}], ['helper_signatures', 'gd_core_items/Weapon.gd::attack', {'args': ['event'], 'result': 'void', 'source_mapping': 'gd_core_items/Weapon.gd::attack'}], ['entry_points', '_readyInit', {'args': [], 'result': 'void'}], ['entry_points', 'character', {'args': [], 'result': 'character'}], ['entry_points', 'doCooldownEffect', {'args': [], 'result': 'void'}], ['entry_points', 'onPreDealDamage_early', {'args': ['damage_result'], 'result': 'void'}], ['entry_points', 'onPrepare', {'args': [], 'result': 'void'}], ['entry_points', 'opponent', {'args': [], 'result': 'character'}], ['entry_points', 'prepare', {'args': [], 'result': 'void'}], ['fields', 'gd_core/CoreItem.gd::ctx', {'common_lifecycle_owned': True, 'cpp': 'h.rule_item_context(self)', 'do_not_reinitialize_in_ready': True, 'emits_signals': [], 'field_id': 'core_ctx', 'phase': 'after_setup', 'readonly': True, 'source_annotation': '', 'source_initializer_ast': None, 'storage': 'base', 'type': 'context'}], ['calls', 'event::getOrigin', [{'args': [], 'cpp': 'h.rule_event_origin({recv})', 'emits_signals': [], 'phase': 'after_setup', 'result': 'origin'}]], ['calls', 'character::isBattleRaging', {'args': [], 'cpp': 'h.rule_character_is_battle_raging({recv})', 'emits_signals': [], 'phase': 'after_setup', 'ready_effect': 'readonly_no_dispatch', 'requires_nonnull_numeric_result': True, 'result': 'bool'}], ['calls', 'item::addBonusDamage', [{'args': ['f64'], 'cpp': 'h.add_bonus_damage({recv}, {arg0})', 'result': 'void'}, {'args': ['f64', 'bool'], 'cpp': 'h.rule_external_add_bonus_damage({recv}, {arg0}, {arg1})', 'emits_signals': [], 'phase': 'after_setup', 'result': 'void'}, {'args': ['i64'], 'cpp': 'h.rule_external_add_bonus_damage({recv}, {arg0}, true)', 'result': 'void'}]], ['calls', 'item::character', {'args': [], 'cpp': 'h.rule_gem_item_character({recv})', 'emits_signals': [], 'external_entry_required': ['character'], 'ready_effect': 'readonly_no_dispatch', 'replace_existing_binding_if_present': True, 'result': 'character'}], ['calls', 'item::doCooldownEffect', {'args': [], 'cpp': 'h.rule_item_cooldown_effect({recv})', 'external_entry_required': ['doCooldownEffect'], 'result': 'void'}], ['calls', 'item::opponent', {'args': [], 'cpp': 'h.rule_opponent({recv})', 'dispatch_entry': 'opponent', 'result': 'character'}]]
CANONICAL_SCHEMAS={'origin_item_guards': {'class_cpp_meta': 'META_Gd__gd_core_items__Item', 'class_source': 'gd_core_items/Item.gd', 'class_symbol': 'Item', 'enabled': True, 'is_cpp': 'h.rule_origin_is({arg0}, static_v1::OriginClass::item)', 'narrow_cpp': 'h.rule_origin_as_item_assume_guard({arg0})', 'narrow_methods': ['character']}, 'origin_item_guard_source': {'class_effective_source_sha256': '4aeeab99c134462ba5abc80157ee7b676a17c644f1993d86dcd6c14f6300217e', 'frozen_cpp': [{'path': 'native_sim_cpp/versions/1.1.10/gd_rt.cpp', 'sha256': '4b1ed4ea1fff8b3fd4d4d9d20fcb95ff7bf50f7ee5da2dfe422ed3aa86e76167'}, {'path': 'native_sim_cpp/versions/1.1.10/native_inline_dispatch.hpp', 'sha256': '1df5501470b221ce4d6b0b32e11ae24bc9af869005f010919ebef42e47676f15'}, {'path': 'native_sim_cpp/versions/1.1.10/gen/shards/shard_01.cpp', 'sha256': '89bfa091feb4f9565b48b268fb64bc6162c521952a88ea98880547d4f0386f4e'}, {'path': 'native_sim_cpp/versions/1.1.10/gen/shards/shard_03.cpp', 'sha256': '963429b82c200074fbb0bee67c81b27890f500c65358f91821bdfa0f94a3f42b'}, {'path': 'native_sim_cpp/versions/1.1.10/gen/shards/shard_14.cpp', 'sha256': 'ee260132972412b206dc456ea5ab6522c72dd887c1020017e22d2f76a9bdcbe3'}, {'path': 'native_sim_cpp/versions/1.1.10/gen/hdrs/Gd__gd_core_items__Item.hpp', 'sha256': '7c2928abd33ec639c9eb9b5a5db56649d788125a9499e747e43f70ffb21632ec'}], 'parser_effective_sha256': 'fdc56fd699aca95d38eed5f7b959c3201e8da122b43bf0ec2b34895b708e8b04', 'reference_dll_sha256': '3539cf4415f7f96053a3635417354801e5e9076b77a8cf67c92149bbc66920a5', 'runtime_cpp': [{'path': 'native_sim_cpp/static_v1/generator/origin_ref.hpp', 'sha256': '74d9f75013b72a4e451d578f6730fcf819f9705f02687034328cd58467573641'}, {'path': 'native_sim_cpp/static_v1/generator/origin_atoms.inc', 'sha256': '0b4eb0f09bd125bbfe559f3c8be5fc55467bbc2ac07c1879d5e19295101d7ab5'}], 'scope': 'positive_item_same_origin_value_or_readonly_event_local'}, 'callback_connect': {'binds': 'not forwarded in frozenCPP;provided effects evaluated in source order then discarded', 'cpp': 'h.rule_connect_for_combat({self}, {arg0}, SignalKey{{{signal_key}}}, MethodId{{{callback_id}}})', 'emits_signals': [], 'emitters': {'combat_cpp': 'h.rule_combat_emitter()', 'context_cpp': 'h.rule_context_emitter()', 'entity_cpp': 'h.rule_entity_emitter({entity})'}, 'phase': 'after_setup', 'receiver': 'self,never emitter;literal leaf method closure mandatory', 'receiver_field': 'gd_core/CoreItem.gd::ctx', 'source_method': 'gd_core/CoreItem.gd::connectForCombat'}}
PARAM_METHODS={'getP1','getP3','getP'}
PARAM_CANONICAL_ROWS=[['literal_methods', 'descriptor::getP', {'cpp': 'h.template rule_descriptor_param<catalog::ParamKey::{key}>({recv})', 'keys': {'acc': 'acc', 'accuracy': 'accuracy', 'activations': 'activations', 'advance': 'advance', 'ampbonus': 'ampbonus', 'attackspeed': 'attackspeed', 'attackst': 'attackst', 'bagweight': 'bagweight', 'basecd': 'basecd', 'blind': 'blind', 'blind_self': 'blind_self', 'block': 'block', 'block2': 'block2', 'blockbonus': 'blockbonus', 'blockfactor': 'blockfactor', 'blockfordam': 'blockfordam', 'blockpercard': 'blockpercard', 'blockperhealth': 'blockperhealth', 'blockremoval': 'blockremoval', 'blockt': 'blockt', 'bonus_damblock': 'bonus_damblock', 'bonuschance': 'bonuschance', 'bonusdam': 'bonusdam', 'bonusdur': 'bonusdur', 'bonusspeed': 'bonusspeed', 'bonusvalue': 'bonusvalue', 'bookchance': 'bookchance', 'buff': 'buff', 'buffedcd': 'buffedcd', 'buffedstam': 'buffedstam', 'buffremoval': 'buffremoval', 'buffs': 'buffs', 'buffs2': 'buffs2', 'buffs_amulet': 'buffs_amulet', 'buffst': 'buffst', 'buffsteal': 'buffsteal', 'cards': 'cards', 'cd': 'cd', 'cdadvance': 'cdadvance', 'cdadvance_base': 'cdadvance_base', 'cdadvance_bonus': 'cdadvance_bonus', 'cdincrease': 'cdincrease', 'chance': 'chance', 'chance_vamp': 'chance_vamp', 'charges': 'charges', 'cleanse': 'cleanse', 'cleanses': 'cleanses', 'cold': 'cold', 'cold2': 'cold2', 'coldonhit': 'coldonhit', 'coldresist': 'coldresist', 'coldt': 'coldt', 'crit': 'crit', 'critchance': 'critchance', 'critdam': 'critdam', 'crits': 'crits', 'dam': 'dam', 'dam_blind': 'dam_blind', 'dam_empower': 'dam_empower', 'dam_flat': 'dam_flat', 'dam_perm': 'dam_perm', 'dam_spikes': 'dam_spikes', 'dam_temp': 'dam_temp', 'dam_tile': 'dam_tile', 'damagegain': 'damagegain', 'damagereduction': 'damagereduction', 'damblock': 'damblock', 'damblock2': 'damblock2', 'dambonus': 'dambonus', 'dambuff': 'dambuff', 'damfactor': 'damfactor', 'damforpoison': 'damforpoison', 'damincrease': 'damincrease', 'dampercard': 'dampercard', 'damperdebuff': 'damperdebuff', 'damperheat': 'damperheat', 'damperspike': 'damperspike', 'damreduction': 'damreduction', 'damresistance': 'damresistance', 'damt': 'damt', 'darkspeed': 'darkspeed', 'debuffs': 'debuffs', 'debufft': 'debufft', 'delay': 'delay', 'dmgreduction': 'dmgreduction', 'dodge': 'dodge', 'dur': 'dur', 'dur_1': 'dur_1', 'dur_base': 'dur_base', 'dur_blind': 'dur_blind', 'dur_bonus': 'dur_bonus', 'dur_cold': 'dur_cold', 'dur_dmgreduction': 'dur_dmgreduction', 'dur_invu': 'dur_invu', 'dur_rage': 'dur_rage', 'dur_resist': 'dur_resist', 'dur_self_stun': 'dur_self_stun', 'dur_speed': 'dur_speed', 'dur_stun': 'dur_stun', 'dur_stun_amulet': 'dur_stun_amulet', 'dur_stunself': 'dur_stunself', 'dur_unhealing': 'dur_unhealing', 'effects': 'effects', 'empower': 'empower', 'empower_holy': 'empower_holy', 'empowerdam': 'empowerdam', 'empowert': 'empowert', 'fatigue': 'fatigue', 'fatiguemana': 'fatiguemana', 'fire': 'fire', 'flatsteal': 'flatsteal', 'foodspeed': 'foodspeed', 'gain': 'gain', 'gained': 'gained', 'gempower': 'gempower', 'gold': 'gold', 'gold1': 'gold1', 'gold2': 'gold2', 'goldvalue': 'goldvalue', 'hatch': 'hatch', 'heal': 'heal', 'heal_bonus': 'heal_bonus', 'heal_dark': 'heal_dark', 'heal_food': 'heal_food', 'heal_regen': 'heal_regen', 'healamp': 'healamp', 'healingreduction': 'healingreduction', 'healreduction': 'healreduction', 'health': 'health', 'healthamp': 'healthamp', 'healthreduction': 'healthreduction', 'healtht': 'healtht', 'healtht_opp': 'healtht_opp', 'heat': 'heat', 'heat1': 'heat1', 'heat2': 'heat2', 'heatt': 'heatt', 'heatt1': 'heatt1', 'heatt2': 'heatt2', 'heatt3': 'heatt3', 'hits': 'hits', 'insideitems': 'insideitems', 'lifesteal': 'lifesteal', 'lifesteal_factor': 'lifesteal_factor', 'lifesteal_scaling': 'lifesteal_scaling', 'lifesteal_weapon': 'lifesteal_weapon', 'luck': 'luck', 'luck2': 'luck2', 'luckneeded': 'luckneeded', 'luckt': 'luckt', 'lucky': 'lucky', 'mana': 'mana', 'mana1': 'mana1', 'mana2': 'mana2', 'manacost': 'manacost', 'manaforblock': 'manaforblock', 'manaonhit': 'manaonhit', 'manat': 'manat', 'manat1': 'manat1', 'manat2': 'manat2', 'manat3': 'manat3', 'max': 'max', 'max1': 'max1', 'max2': 'max2', 'max_regen': 'max_regen', 'maxblock': 'maxblock', 'maxhealth': 'maxhealth', 'maxhealth_base': 'maxhealth_base', 'maxhealth_bonus': 'maxhealth_bonus', 'maxhealth_item': 'maxhealth_item', 'maxhealth_spell': 'maxhealth_spell', 'maxhealth_use': 'maxhealth_use', 'maxspeed': 'maxspeed', 'maxspikes': 'maxspikes', 'maxspikes_food': 'maxspikes_food', 'maxstamina': 'maxstamina', 'missdam': 'missdam', 'num': 'num', 'opphpt': 'opphpt', 'ownhpt': 'ownhpt', 'penalty': 'penalty', 'petspeed': 'petspeed', 'poison': 'poison', 'poison2': 'poison2', 'poisononhit': 'poisononhit', 'poisonperspike': 'poisonperspike', 'poisonpierce': 'poisonpierce', 'poisont': 'poisont', 'pos': 'pos', 'potions': 'potions', 'purge': 'purge', 'ragedamreduction': 'ragedamreduction', 'ragespeed': 'ragespeed', 'reflect': 'reflect', 'refund': 'refund', 'refund_buffs': 'refund_buffs', 'refund_stamina': 'refund_stamina', 'regen': 'regen', 'regen_holy': 'regen_holy', 'regeneration': 'regeneration', 'regent': 'regent', 'reincarnate_health': 'reincarnate_health', 'remove': 'remove', 'resist': 'resist', 'revealspeed': 'revealspeed', 'round1': 'round1', 'round2': 'round2', 'sale': 'sale', 'sales': 'sales', 'scale1': 'scale1', 'scale2': 'scale2', 'scale3': 'scale3', 'scale4': 'scale4', 'selfdam': 'selfdam', 'skillround': 'skillround', 'slow': 'slow', 'speed': 'speed', 'speed2': 'speed2', 'speed3': 'speed3', 'speed_blind': 'speed_blind', 'speed_cold': 'speed_cold', 'speed_dark': 'speed_dark', 'speed_rage': 'speed_rage', 'speedbonus': 'speedbonus', 'speedbuff': 'speedbuff', 'speedincrease': 'speedincrease', 'speedperspike': 'speedperspike', 'speedreduction': 'speedreduction', 'spikedam': 'spikedam', 'spikes': 'spikes', 'spikest': 'spikest', 'stamina': 'stamina', 'stamina2': 'stamina2', 'staminacost': 'staminacost', 'staminaregen': 'staminaregen', 'staminat': 'staminat', 'staminat1': 'staminat1', 'staminat2': 'staminat2', 'steal': 'steal', 'time': 'time', 'unhealing': 'unhealing', 'unhealing2': 'unhealing2', 'uniques': 'uniques', 'uniquest': 'uniquest', 'use': 'use', 'used': 'used', 'value': 'value', 'vamp': 'vamp', 'vampirism': 'vampirism', 'vampirism2': 'vampirism2', 'weight': 'weight'}, 'phase': 'after_setup', 'ready_effect': 'readonly_no_dispatch', 'result': 'f64'}], ['fields', 'gd_core/CoreItem.gd::descriptor', {'common_lifecycle_owned': True, 'cpp': 'h.rule_item_descriptor(self)', 'do_not_reinitialize_in_ready': True, 'field_id': 'core_descriptor', 'phase': 'after_setup', 'readonly': True, 'storage': 'base', 'type': 'descriptor'}], ['attributes', 'item::descriptor', {'cpp': 'h.rule_item_descriptor({recv})', 'phase': 'after_setup', 'readonly': True, 'type': 'descriptor'}]]
PARAM_PRODUCERS={'param_pos': 'catalog::param(h.rule_kind({self}), static_cast<std::size_t>({index}))', 'param_named': 'catalog::param<catalog::ParamKey::{key}>(h.rule_kind({self}))', 'param_modified': 'h.template modified_param<catalog::ParamKey::{key}>({self})', 'mutable_param_layout_authenticated': True}

FROZEN={'native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp': '1861ed466b996863cb8bceff4b51b54002ff570adde15d750a15c1d3d4cb927b', 'native_sim_cpp/versions/1.1.10/gen/shards/shard_02.cpp': 'cd1a04c7102c76daf56dda7347168c0b86eaf55e35df1fd0fc7622c2f355a281', 'native_sim_cpp/versions/1.1.10/gen/shards/shard_06.cpp': 'd3d436d83de7d425ef0a5182a884a90e2b5a9783a30531ad9ae5e328f43b152c', 'native_sim_cpp/static_v1/catalog/signals.py': '7ad36530c500271ca9a292b1ab1b9c1e38e9a5fdbd0c38036f3b2751c2fc88c2', 'native_sim_cpp/static_v1/catalog/signal_schema.json': 'c2145cd1e2b22c7fb10948fa88d0605d049d806531f3383a69f4437311ad6c7a'}
FUNCTIONS=[('native_sim_cpp/static_v1/generator/character_buff_fanout_atoms.inc', 'void rule_connect_character_buff(', 'e4e3f3595da7cf75761e6bb8ceb63345bfd870bedd1c6234588182c1ca4e2f89'), ('native_sim_cpp/static_v1/generator/host_methods.inc', 'void rule_connect_for_combat(', '158b46d9a0f97c418673e6140a929d0cb35c4d90736bd9f861d93036261ca3ac'), ('native_sim_cpp/static_v1/generator/host_methods.inc', 'EntityId rule_entity_emitter(', 'be6797726cc5216e8a0c7b27ba724881d890634943cde88b1505bb0fbe9d518b'), ('native_sim_cpp/versions/1.1.10/gen/shards/shard_00.cpp', 'gd::GdVal Gd__gd_core__CoreItem::fn_connectToOpponentBuffs(', '656062412576222412ad0501a0ae541f3c6c52c7b03e918a29b8220285cef598'), ('native_sim_cpp/versions/1.1.10/gen/shards/shard_14.cpp', 'gd::GdVal Gd__gd_core_items__Exclusive__ChainWhip::fn_onOpponentBuffsChanged(', '98a593e990374dfb17785a073bcbb03dca910b2dfdefc6b69d73ece7f1cf277d')]

FUNCTIONS.append(('native_sim_cpp/static_v1/generator/host_methods.inc','catalog::ItemKind rule_kind(EntityId self) const','82bdfc6e59641471994f2d9a7efb4f05f98115c8835e2ca782084055078820eb'))

FILES=tuple('native_sim_cpp/'+p for p in (
 'static_v1/generator/compile_rules.py','static_v1/generator/typed_pass.py',
 'static_v1/generator/character_buff_fanout_atoms.inc','static_v1/generator/event_query_atoms.inc',
 'static_v1/generator/host_methods.inc','static_v1/catalog/signals.py','static_v1/catalog/signal_schema.json',
 'static_v1/runtime/event_runtime.hpp','static_v1/runtime/event_bus.hpp','static_v1/runtime/buff_runtime.hpp',
 'static_v1/runtime/core_runtime.hpp','versions/1.1.10/gd_rt.hpp','versions/1.1.10/gd_rt.cpp',
 'versions/1.1.10/gen/shards/shard_00.cpp','versions/1.1.10/gen/shards/shard_02.cpp',
 'versions/1.1.10/gen/shards/shard_06.cpp','versions/1.1.10/gen/shards/shard_12.cpp',
 'versions/1.1.10/gen/shards/shard_14.cpp'))
def digest(value):return F.sha(json.dumps(F.serialize(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode())
def fail(message):raise T.Unsupported(POLICY,message)
def fanout():
    return {'source_method':KEY,'ordered_types':list(TYPES),'ordered_signals':list(SIGNALS),
      'payload':['i64','event'],'getter_entry':'opponent','execution_domain':'prepare_nonnull_signal_owner',
      'phase':'after_setup','forbidden_during_ready':True,
      'cpp':'h.rule_connect_character_buff({self}, {arg0}, {arg1}, {signal_key}, {callback_id})',
      'frozen_cpp':[{'path':p,'sha256':v}for p,v in FROZEN.items()if '/versions/'in p],
      'runtime_cpp':[{'path':FUNCTIONS[0][0],'sha256':F.sha((F.ROOT/FUNCTIONS[0][0]).read_bytes())}]}
def canonical_class(program,owner):
    info=program.classes[owner]
    original=program.parser.Parser(program.parser.lex_gdscript(program.sources[info.source],info.source),info.source).parse_class()
    for inner in owner.split('::')[1:]:
        original=next((v for v in original.inner_classes if v.name==inner),None)
        if original is None:fail('inner Source class changed')
    if digest(info.decl)!=digest(original):fail('AST differs from effective Source:'+owner)
    return digest(original)
def guard_contract(contract):
    # Runs even when the policy is absent/off;re-making a proof cannot bless
    # an owned leaf/parent replacement or ordinary external callback leaf body.
    canonical={(s,k):v for s,k,v in CANONICAL_ROWS+PARAM_CANONICAL_ROWS}
    protected={o+'::'+m for o,ms in OWN_METHODS.items()for m in ms}
    names={m for ms in OWN_METHODS.values()for m in ms}
    for section in SECTIONS:
        for key,rows in contract.get(section,{}).items():
            if (section,key)in canonical:
                if rows!=canonical[(section,key)]:fail('canonical parent/primitive/default entry drift:'+key)
                continue
            for row in rows if isinstance(rows,list)else[rows]:
                if not isinstance(row,dict):continue
                target=str(row.get('owner'))+'::'+str(row.get('method',key.rsplit('::',1)[-1]))
                has_body=any(k in row for k in ('cpp','source_method','owner'))
                if (key.rsplit('::',1)[-1]in PARAM_METHODS or
                    row.get('method')in PARAM_METHODS or
                    str(row.get('source_method','')).rsplit('::',1)[-1]in PARAM_METHODS):
                    fail('actual parameter intrinsic may not acquire a foreign/bare/qualified Host binding:'+key)
                if (key in protected or row.get('source_method')in protected or target in protected or
                    key.rsplit('::',1)[-1]in names and (key.startswith('item::')or key in names)and has_body or
                    section=='entry_points'and row.get('method',key)!=key and row.get('method')in names):
                    fail('owned callback/parent/fanout may not be Host aliased:'+section+':'+key)
    for (section,key),row in canonical.items():
        if contract.get(section,{}).get(key)!=row:fail('required canonical binding missing:'+key)
    for key,expected in CANONICAL_SCHEMAS.items():
        if contract.get(key)!=expected:fail('actual callback/Origin schema drift:'+key)
    for key,expected in PARAM_PRODUCERS.items():
        if contract.get(key)!=expected:fail('actual positional/named parameter producer missing/drifted:'+key)
    for section in ('fields','attributes'):
        for key,row in contract.get(section,{}).items():
            if (section,key)in canonical:continue
            if (key in {o+'::buffsPurged'for o in (OWNER,'item')}or
                key in (CORE+'::descriptor','item::descriptor','descriptor')or
                isinstance(row,dict)and row.get('owner')==OWNER):
                fail('buffsPurged/own Source state must use canonical generated storage')
    for section in ('typed_dicts','typed_arrays','numeric_field_policy'):
        if OWNER+'::buffsPurged' in json.dumps(contract.get(section,{}),sort_keys=True):fail('own scalar may not be transported as injected container/numeric policy')
    row=contract.get('literal_callback_fanouts',{}).get(KEY)
    if row is not None and row!=fanout():fail('only exact ordered7 opponent Buff declaration permitted')

def nodes(program):
    if digest({o:F.sha(s.encode())for o,s in program.sources.items()})!=UNIVERSE:fail('complete effective Source universe changed')
    if F.sha(program.sources[OWNER].encode())!=SOURCE_SHA:fail('actual82 source differs')
    deps=(OWNER,EVIL,WEAPON,ITEM,CORE,'gd_core/CoreConst.gd','gd_core/CoreCharacter.gd',
      'gd_core/CoreBuff.gd','gd_core/CoreEvent.gd','gd_core/CoreEventBus.gd','gd_core/CoreCombatLog.gd','gd_core_items/Gems/Gem.gd')
    classes={o:canonical_class(program,o)for o in deps}
    if (program.lineage(OWNER)!=[OWNER,WEAPON,ITEM,CORE] or
        any(o!=OWNER and OWNER in program.lineage(o)for o in program.classes)or
        program.by_name.get('ChainWhip')!=OWNER or program.by_tree['gd_core_items'].get('ChainWhip')!=OWNER or
        program.by_name.get('Item')!=ITEM or program.by_tree['gd_core_items'].get('Item')!=ITEM or
        program.by_name.get('CoreConst')!='gd_core/CoreConst.gd' or
        program.by_tree['gd_core_items'].get('CoreConst')is not None):fail('actual class/MRO/Item guard resolution changed')
    own=program.classes[OWNER].decl
    if [f.name for f in own.funcs]!=OWN_METHODS[OWNER] or len(own.vars)!=1 or own.vars[0].name!='buffsPurged':fail('complete owned declaration inventory differs')
    field=own.vars[0]
    if field.is_const or field.type_ann is not None or type(field.init).__name__!='LitExpr' or field.init.kind!='int' or field.init.val!=0:fail('original unannotated Int0 counter required')
    if program.fields(OWNER).get('buffsPurged',(None,))[0]!=OWNER or program.fields(OWNER).get('ctx',(None,))[0]!=CORE:fail('canonical owned scalar/context declaring owner differs')
    found=program.method(OWNER,METHOD)
    if found is None or found[0]!=OWNER or len(found[1].body)!=2:fail('original two statement prepare required')
    statement=found[1].body[1];call=statement.expr if type(statement).__name__=='ExprStmt'else None
    if (type(call).__name__!='CallExpr' or F.symbol_path(call.callee)!='connectToOpponentBuffs' or
        len(call.args)!=1 or type(call.args[0]).__name__!='LitExpr' or call.args[0].kind!='str' or call.args[0].val!=CALLBACK):fail('actual bare one-literal callback node required')
    walk=next((n for n,path,_ in F.walk(found[1].body)if path==WALK_PATH),None)
    if walk is not call:fail('separate F.walk locator differs')
    helper=program.method(CORE,'connectToOpponentBuffs')
    loop=helper[1].body[0]if helper and helper[0]==CORE and len(helper[1].body)==1 else None
    hc=loop.body[0].expr if type(loop).__name__=='ForStmt'and len(loop.body)==1 and type(loop.body[0]).__name__=='ExprStmt'else None
    getters=[n for n,_,_ in F.walk(hc)if type(n).__name__=='CallExpr'and F.symbol_path(n.callee)=='opponent']
    if (type(loop).__name__!='ForStmt' or F.symbol_path(loop.seq)!='CoreConst.getBuffs()' or
        type(hc).__name__!='CallExpr'or F.symbol_path(hc.callee)!='connectForCombat'or len(hc.args)!=3 or
        len(getters)!=2 or any(n.args for n in getters)or hc.args[0]is not getters[0]or
        F.symbol_path(hc.args[1])!='opponent().buffs[].signalName' or hc.args[1].recv.key.name!=loop.var):fail('original two fresh opponent getters/getBuffs helper required')
    inv=[];writers=[];origin_writers=[]
    for o,info in program.classes.items():
        for fn in info.decl.funcs:
            for n,path,parent in F.walk(fn.body):
                if type(n).__name__=='CallExpr'and F.symbol_path(n.callee)in('connectToOpponentBuffs','self.connectToOpponentBuffs'):
                    canonical_class(program,o);inv.append([o,fn.name,path,digest(n)])
                if type(n).__name__=='AssignStmt':
                    if F.symbol_path(n.target)in('buffsPurged','self.buffsPurged')and program.fields(o).get('buffsPurged',(None,))[0]==OWNER:
                        writers.append([o,fn.name,path,digest(n)])
                    if (o=='gd_core/CoreEvent.gd'and F.symbol_path(n.target)=='origin')or(type(n.target).__name__=='AttrExpr'and n.target.attr=='origin'):
                        canonical_class(program,o);origin_writers.append([o,fn.name,path,digest(n)])
    if sorted((o,m)for o,m,_,_ in inv)!=sorted([(OWNER,METHOD),(EVIL,METHOD)]):fail('actual full fanout caller inventory changed')
    if [(o,m)for o,m,_,_ in writers]!=[(OWNER,METHOD),(OWNER,CALLBACK)]:fail('original Int counter prepare/reset and callback increment writers required')
    callback=program.method(OWNER,CALLBACK)
    if callback[0]!=OWNER or [p.name for p in callback[1].params]!=['amount','event']:fail('actual callback payload declaration required')
    methods={}
    for o,names in ((OWNER,OWN_METHODS[OWNER]),(WEAPON,OWN_METHODS[WEAPON]),
      (CORE,('connectToOpponentBuffs','connectForCombat','opponent','character','addBonusDamage','removeRandomBuffs','getP1','getP3','getP')),
      ('gd_core/CoreConst.gd',('getBuffs',)),('gd_core/CoreEvent.gd',('_init','getOrigin')),
      ('gd_core/CoreBuff.gd',('init','gainStacks','loseStacks')),('gd_core/CoreEventBus.gd',('emitEvent','flushLoggingQueue'))):
        for m in names:
            target=program.method(o,m)
            if not target or target[0]!=o:fail('actual declaring dependency changed:'+o+'::'+m)
            methods[o+'::'+m]={'source':o,'method':m,'effective_source_sha256':F.sha(program.sources[o].encode()),'method_ast_sha256':digest(target[1])}
    return {'call':call,'prepare':found[1],'callback':callback[1],'helper':helper[1],
      'classes':classes,'methods':methods,'counter_writers':writers,'fanout_callers':inv,'origin_writers':origin_writers}

def make_policy(program,contract):
    guard_contract(contract);n=nodes(program)
    if contract.get('literal_callback_fanouts',{}).get(KEY)!=fanout():fail('exact new fanout row must be merged for factory')
    if contract.get('source_bindings',{}).get(KEY)!=n['methods'][KEY]:fail('exact helper Source binding required')
    for p,expected in FROZEN.items():
        if F.sha((F.ROOT/p).read_bytes())!=expected:fail('frozen helper/signals/enum witness changed:'+p)
    for p,marker,expected in FUNCTIONS:
        if F.sha(cpp_function(p,marker).encode())!=expected:fail('actual shared registration/Source callback changed:'+marker)
    return {'enabled':True,'owner':OWNER,'allowed_leaves':[OWNER],'registered_kinds':[82],
      'method':METHOD,'compiler_call_path':PATH,'walk_call_path':WALK_PATH,
      'source_universe_sha256':UNIVERSE,'source_sha256':SOURCE_SHA,'classes':n['classes'],
      'call_ast_sha256':digest(n['call']),'prepare_ast_sha256':digest(n['prepare']),
      'callback_ast_sha256':digest(n['callback']),'methods':n['methods'],
      'counter_writers':n['counter_writers'],'all_actual_fanout_callers':n['fanout_callers'],
      'event_origin_writer_inventory':n['origin_writers'],'fanout':fanout(),
      'parameter_protocol':{'canonical_rows':copy.deepcopy(PARAM_CANONICAL_ROWS),
        'producers':copy.deepcopy(PARAM_PRODUCERS),'forbidden_new_Host_names':sorted(PARAM_METHODS)},
      'function_pins':[{'path':p,'marker':m,'sha256':s}for p,m,s in FUNCTIONS],
      'files':[{'path':p,'sha256':F.sha((F.ROOT/p).read_bytes())}for p in FILES],
      'callback_lowering':'ordinary Source in full;amount<0 then actual Event Origin Item guard;no property or whole body replacement',
      'fanout_scope':'Seven immediate ordered connects;two fresh virtual opponent getters per row;first Null uses reserved emitter,second Null strictly rejects851. Duplicate prepare appends,not dedup.',
      'remaining_obligation':'Source validator shared branch must admit exact preset/getBuffs/opponent/runtime_cpp;existing validator currently rejects new key. Shared bonus label FP failure remains unresolved by this module;not whole82 acceptance.'}
def validate(program,contract):
    guard_contract(contract)
    if contract.get(POLICY,{}).get('enabled')is not True or contract[POLICY]!=make_policy(program,contract):fail('exact82 proof missing/off/drifted')
    return nodes(program)
def authorize_fanout(lowerer,key,args,path,node):
    # Root invokes this only for actual resolved Source KEY BEFORE preset-map
    # membership,including off/missing cases. No String literal is rewritten.
    if key!=KEY:return False
    cfg=lowerer.contract;guard_contract(cfg)
    if (cfg.get(POLICY,{}).get('enabled')is not True or cfg.get('literal_callback_fanouts',{}).get(KEY)!=fanout()):fail('opponent Buff fanout requires enabled exact82 proof/preset')
    if (lowerer.owner!=OWNER or lowerer.leaf!=OWNER or lowerer.current_method!=METHOD or path!=PATH or
        type(node).__name__!='CallExpr' or {'self','connectToOpponentBuffs','opponent','event','Item','buffsPurged'}&set(lowerer.locals)):
        fail('only actual unshadowed82 prepare call admits new preset;EvilHat/super/foreign excluded')
    cache=getattr(lowerer.session,'_chain_whip_nodes',None)
    if cache is None:cache=validate(lowerer.program,cfg);lowerer.session._chain_whip_nodes=cache
    if node is not cache['call']or len(args)!=1 or args[0]is not node.args[0]or digest(node)!=cfg[POLICY]['call_ast_sha256']:
        fail('original Source CallExpr/argument object identity required')
    return True

def make_fragment(program,main):
    working=copy.deepcopy(main);working.setdefault('literal_callback_fanouts',{})[KEY]=fanout()
    # This factory prepares metadata only. It deliberately does NOT instantiate
    # Compiler or pretend today's supported-preset validator already accepts it.
    n=nodes(program);bindings={KEY:n['methods'][KEY]}
    bindings.update({'chain_whip_dependency::'+key:row for key,row in n['methods'].items()if key!=KEY})
    working.setdefault('source_bindings',{}).update(bindings)
    proof=make_policy(program,working)
    return {POLICY:proof,'literal_callback_fanouts':{KEY:fanout()},'source_bindings':bindings,
      'integration_required':{'validator_getBuffs_keys':['gd_core/CoreItem.gd::connectToCharacterBuffs',KEY],
        'validator_runtime_bridge_keys':['gd_core/CoreItem.gd::connectToCharacterBuffs','gd_core/CoreItem.gd::connectToCharacterDebuffs',KEY],
        'authorize_before_preset_lookup':True,'callback_must_use_ordinary_source':True},
      'validation':{'Program_created':0,'Native':0,'target':0,'whole':0,'shared_validator_acceptance':False,
        'shared_bonus_label_FP':'known failed153;requires independent shared fix;not claimed passing'}}
