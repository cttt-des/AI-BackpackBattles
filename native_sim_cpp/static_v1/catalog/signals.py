"""Generate the fixed 1.1.10 signal-name/schema catalog, without native execution.

This independent action does not import or rewrite generate_catalog.py or its
metadata outputs. The frozen frontend authenticates all 663 effective GD inputs.
The payload audit concerns producers; no listener body is accepted by this file.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
NATIVE = ROOT / "native_sim_cpp"
SCHEMA = HERE / "signal_schema.json"
HEADER = HERE / "signals.hpp"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(value, message):
    if not value:
        raise ValueError(message)


# Private static keys retain existing live implementation numbers for migration.
# They are NOT the original EventBus's first-connect signalIDs.
PRESERVED = {
    "activated": 0, "pre_deal_damage_late": 1, "attacked": 2,
    "character_block_changed": 3, "character_lucky_changed": 4,
    "character_regeneration_changed": 5, "character_vampirism_changed": 6,
    "character_spikes_changed": 7, "character_mana_changed": 8,
    "character_empower_changed": 9, "character_heat_changed": 10,
    "character_poison_changed": 11, "character_damaged": 12,
    "character_healed": 13, "pre_deal_damage_early": 32,
    "pre_take_damage": 34, "pre_take_damage_late": 35,
    "dealt_damage_signal_placeholder": 36, "dealt_damage": 37,
    "character_attacked": 38, "character_overhealed": 42,
    "character_pre_use_stamina": 96, "character_used_stamina": 97,
    "used_stamina": 98, "fatigue_start": 100,
    "fatigue_damage_changed": 101, "character_invulnerable_end": 104,
}
NEW_FIXED = {"temporary_max_health_changed": 105,
             "character_blind_changed": 106, "character_cold_changed": 107}
STACKS = dict(enumerate(("block", "lucky", "regeneration", "vampirism", "spikes",
                        "mana", "empower", "heat", "poison", "blind", "cold"), 100))
GROUPS = {
    "damage_result": ("damage_result",),
    "event": ("event",),
    "integer_event": ("i64", "event"),
    "float_event": ("f64", "event"),
    "entity": ("item",),
    "entity_pair": ("item", "item"),
    "none": (),
    "f64": ("f64",),
    "integer": ("i64",),
}
AUDIT = {
    **dict.fromkeys(("attacked", "blocked", "character_attacked", "dealt_damage",
        "dealt_damage_signal_placeholder", "pre_deal_damage_early", "pre_deal_damage_late",
        "pre_take_damage", "pre_take_damage_late"), "damage_result"),
    **dict.fromkeys(("activated", "battle_rage_started", "battle_rage_ended",
        "blinding_light_ended", "character_invulnerable_start", "character_invulnerable_end",
        "character_stunned", "reincarnated", "temporary_max_health_changed", "used_heat"), "event"),
    **dict.fromkeys(tuple("character_" + name + "_changed" for name in STACKS.values()) +
        ("character_damaged", "character_healed", "gave_block"), "integer_event"),
    "character_overhealed": "float_event",
    **dict.fromkeys(("charge_emitted", "potion_triggered", "potion_emptied"), "entity"),
    "piece_captured": "entity_pair",
    **dict.fromkeys(("class_changed", "fatigue_start", "fatigue_damage_changed"), "none"),
    **dict.fromkeys(("character_pre_use_stamina", "character_used_stamina", "used_stamina"), "f64"),
}
NATIVE_PAYLOADS = {"combat_end": ("i64",), "combat_start": (), "round_result": ()}


def frontend():
    path = HERE.parent / "generator/frontend.py"
    spec = importlib.util.spec_from_file_location("static_signal_frontend", path)
    result = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = result
    spec.loader.exec_module(result)
    return result


def build_schema():
    F = frontend()
    parser, sources, identities = F.load_inputs()
    program = F.Program(parser, sources, identities)
    emitted, connected, native, dynamic = {}, {}, {}, []
    source_methods = {}
    explicit_stamina = set()
    for info in program.classes.values():
        for fn in info.decl.funcs:
            source_methods[(info.key, fn.name)] = fn
            for node, path, _ in F.walk(fn.body):
                if type(node).__name__ != "CallExpr":
                    continue
                callee = F.symbol_path(node.callee)
                method = callee.split(".")[-1]
                if method == "useStamina" and node.args and info.key != "gd_core/CoreItem.gd":
                    explicit_stamina.add((info.key, fn.name))
                if method not in ("emitSignal", "emitEvent", "emit_signal", "connectForCombat",
                                  "connectForCombat_signal", "connectEvent"):
                    continue
                index = 0 if method == "emit_signal" else 1
                if len(node.args) <= index:
                    continue
                arg = node.args[index]
                site = {"source": info.source, "owner": info.key, "method": fn.name,
                        "node_path": path, "callee": callee,
                        "effective_sha256": identities["sources"][info.source]["effective_sha256"]}
                if type(arg).__name__ != "LitExpr" or arg.kind != "str":
                    dynamic.append({**site, "name_expression": F.serialize(arg),
                                    "arguments_ast": [F.serialize(x) for x in node.args]})
                    continue
                name = arg.val
                if method == "emit_signal":
                    site["payload_ast"] = [F.serialize(value) for value in node.args[1:]]
                    native.setdefault(name, []).append(site)
                elif method.startswith("emit"):
                    at = 2 if method == "emitSignal" else 3
                    payload = node.args[at] if len(node.args) > at else None
                    require(payload is None or type(payload).__name__ == "ArrayExpr",
                            "Nonliteral payload array needs a new schema audit:" + name)
                    site["payload_ast"] = [] if payload is None else [F.serialize(x) for x in payload.elems]
                    site["logs_event"] = method == "emitEvent"
                    emitted.setdefault(name, []).append(site)
                else:
                    at = 3 if method == "connectEvent" else 2
                    site["callback_expression"] = F.serialize(node.args[at]) if len(node.args) > at else None
                    site["callback_implementation_accepted"] = False
                    connected.setdefault(name, []).append(site)
    # The only nonliteral production signal-name family is the eleven CoreBuff
    # fields initialized from the fixed stack enum; forwarding wrappers add none.
    dynamic_owners = {(x["owner"], x["method"]) for x in dynamic}
    expected_dynamic = {
        ("gd_core/CoreBuff.gd", "gainTemporary"), ("gd_core/CoreBuff.gd", "changeCurrentLogShowLabel"),
        ("gd_core/CoreEventBus.gd", "emitSignal"),
        *(('gd_core/CoreItem.gd', name) for name in ("connectToCharacterBuffs", "connectToCharacterDebuffs",
            "connectToOpponentBuffs", "connectToOpponentDebuffs", "connectForCombat")),
        ("gd_core/CoreItem.gd::CoreSignalConnection", "_init"),
        ("gd_core/MrStruggles.gd", "onPrepare"), ("gd_core_items/MrStruggles.gd", "onPrepare"),
    }
    require(dynamic_owners == expected_dynamic, "Unknown nonliteral signal name flow")
    require(explicit_stamina == {("gd_core_items/Exclusive/" + cls + ".gd", method)
        for cls, method in
        (("BionicArmor", "doCooldownEffect"), ("HogusBogus", "doCooldownEffect"))},
        "Explicit stamina producer set changed; Float-only public-path proof needs review:" + repr(sorted(explicit_stamina)))
    bus_names = set(emitted) | set(connected)
    require(bus_names == set(AUDIT) and len(bus_names) == 44, "Bus signal inventory differs from the 44-name audit")
    require(set(native) == set(NATIVE_PAYLOADS), "Native object signal inventory changed")
    keys = PRESERVED | NEW_FIXED
    for index, name in enumerate(sorted(bus_names - keys.keys()), 108):
        keys[name] = index
    require(len(set(keys.values())) == 44 and 102 not in keys.values() and 103 not in keys.values(),
            "Signal keys collide or contain native-object pseudo-Bus keys")
    # Authenticate the actual generated C++ backing the manual scalar/type audit.
    manifest_path = ROOT / "docs/validation/native_1_1_10_source.json"
    manifest = json.loads(manifest_path.read_bytes())
    cpp_files = ["gd_rt.cpp", *("gen/shards/shard_" + n + ".cpp" for n in ("00", "02", "03", "07", "10", "12"))]
    cpp = {}
    for name in cpp_files:
        actual = sha(NATIVE / "versions/1.1.10" / name)
        require(actual == manifest["files"][name], "Authoritative C++ changed:" + name)
        cpp[name] = actual
    rows = []
    for name in sorted(bus_names):
        shape = AUDIT[name]
        emit_sites = emitted.get(name, [])
        if name.startswith("character_") and name.endswith("_changed") and name[10:-8] in STACKS.values():
            emit_sites = [site for site in dynamic if site["owner"] == "gd_core/CoreBuff.gd"]
        for site in emitted.get(name, []):
            require(len(site["payload_ast"]) == len(GROUPS[shape]), "Payload arity changed:" + name)
        row = {"name": name, "key": keys[name], "transport": "core_event_bus",
               "shape": shape, "payload": list(GROUPS[shape]),
               "emit_sites": emit_sites, "connect_sites": connected.get(name, []),
               "listener_implementation_accepted": False}
        if shape == "f64":
            row["numeric_scope"] = {
                "source_parameter_annotation": None,
                "contract": "F64 on the fixed public-wrapper reachable producer paths; arbitrary direct/reflected I64 calls are not accepted",
                "proof": ["CoreItem.getStaminaCost returns Float from registered staminaCost and Float staminaFactor",
                          "BionicArmor.staminaUsed is assigned getP (all registered params are Float)",
                          "HogusBogus.staminaToUse is derived entirely from Float stamina/params/arithmetic",
                          "All explicit non-forwarding useStamina callsites above are exhaustively checked by this action"],
                "explicit_producers": [list(x) for x in sorted(explicit_stamina)]}
        rows.append(row)
    native_rows = []
    for key, name in enumerate(sorted(NATIVE_PAYLOADS)):
        for site in native[name]:
            require(len(site["payload_ast"]) == len(NATIVE_PAYLOADS[name]), "Native payload arity changed:" + name)
        native_rows.append({"name": name, "key": key, "transport": "gd_object_signal",
                            "payload": list(NATIVE_PAYLOADS[name]), "emit_sites": native[name],
                            "listener_implementation_accepted": False})
    return {
        "schema_version": 1, "status": "producer_schema_audit_not_callback_or_native_acceptance",
        "generator_sha256": sha(__file__), "frontend_sha256": sha(HERE.parent / "generator/frontend.py"),
        "runtime_raw_sha256": sha(ROOT / "backpack_native/gd_core_runtime.json"),
        "source_manifest_sha256": sha(manifest_path), "source_dll_sha256": manifest["dll_sha256"],
        "recipe_sha256": identities["recipe_sha256"], "parser_effective_sha256": identities["parser_effective_sha256"],
        "effective_gd_count": len(sources), "cpp_sources": cpp,
        "payload_contracts": {
            "damage_result": "Live CoreDamageResult reference -> DamageId, not its possibly-null event; CoreDamageResult.gd:17-22 and CoreCharacter.takeDamage/CoreItem.dealDamage",
            "event": "CoreEvent reference -> EventId; preserve null sentinel where a source event-producing path can return null",
            "integer_event": "CoreDamageResult.healthDamage is Int; CoreCombatLog.createEvent_Heal/LoseHealth/Stack coerce amount to Int (109,117,126), CoreEvent.getAmount:61 preserves it",
            "float_event": "CoreCharacter.heal's emitted overheal>0 comes from Float amount/health arithmetic (774-810); event is still EventId",
            "entity": "The emitted self is the actual item instance, not its descriptor/kind; Battery/ChargeSplitter/etc and Potion.triggerPotion/activate",
            "entity_pair": "ChessBoard.capture emits capturingPiece then eliminatedPiece (144); preserve entity identities/order",
            "none": "No callback arguments, including omitted default [] in emitSignal",
            "f64": "Fixed public-wrapper reachable stamina producers only; see per-signal numeric_scope and exhaustively checked explicit callsites",
        },
        "signals": rows, "key_count": max(keys.values()) + 1,
        "native_signals": native_rows, "nonliteral_name_flows": dynamic,
        "private_key_policy": "Compatibility keys only, not original dynamic signalIDs; same name shares one Key across emitter classes",
        "first_connect_contract": {"source": "gen/shards/shard_12.cpp:747-778",
            "rule": "signalIDs[signalName]=signalIDs.size() only on the first connect; emission key is emitter identity plus signalID",
            "disconnect_all": "Clears connections only (792-795); signalIDs and captured listener arrays survive until battle reset",
            "bus_dispatch": "Synchronous live Array iteration; check fight_ended before each callback; log event before dispatch"},
        "legacy_bus_migration": [{"prior_private_key": key, "name": name, "key": keys[name]}
                                  for name, key in sorted(PRESERVED.items(), key=lambda x: x[1])],
        "prior_native_misrouting": [{"prior_private_key": 102, "native_name": "combat_end", "native_key": 0},
                                     {"prior_private_key": 103, "native_name": "round_result", "native_key": 2}],
        "character_died": {"transport": "ordered_funcref_handlers", "payload": [],
            "bus_key": None, "source": "gd_core/CoreCharacter.gd:997-1000; CoreCombat.gd:118-122",
            "contract": "death marks isDead then invokes registered zero-argument handlers synchronously; not a Bus signal-name registration"},
        "connect_contract": {"source": "gen/shards/shard_00.cpp:6080-6087,7407-7422",
            "binds": "CoreItem.connectForCombat and CoreSignalConnection ignore binds in this frozen runtime",
            "callback_resolution": "Generator must resolve literal method on the actual receiver leaf and compile its complete body/default/arity behavior; no arbitrary string reflection fallback",
            "native_transport": "gd_rt.cpp:1234-1252 copies matching native GdObj connections and appends native binds; distinct from live EventBus"},
        "listener_closure_passed": False, "native_passed": False,
    }


def render_header(data):
    rows = data["signals"]
    lines = ["#pragma once", "// Generated by catalog/signals.py; producer schemas only, no callback acceptance.",
        "// Generator SHA256: " + data["generator_sha256"],
        "// Private Key != first-connect source signalID. Hot callers use enum constants.",
        "#include <array>", "#include <cstdint>", "#include <string_view>",
        "namespace static_v1::catalog::signals {", "enum class SignalKey : std::uint16_t {"]
    lines += [f'    {row["name"]} = {row["key"]},' for row in rows]
    lines += ["    None = 65535", "};", "using Key = SignalKey;",
              f'inline constexpr std::uint16_t key_count = {data["key_count"]};',
              "inline constexpr auto kKeyCount = key_count;", "enum class NativeSignalKey : std::uint8_t {"]
    lines += [f'    {row["name"]} = {row["key"]},' for row in data["native_signals"]]
    lines += ["    None = 255", "};", "enum class PayloadShape : std::uint8_t {"]
    lines += ["    " + name + "," for name in GROUPS]
    lines += ["};", "struct Info { SignalKey key; std::string_view name; PayloadShape payload; std::uint8_t arity; };",
              f"inline constexpr std::array<Info, {len(rows)}> kSignals{{{{"]
    lines += [f'    {{SignalKey::{row["name"]},"{row["name"]}",PayloadShape::{row["shape"]},{len(row["payload"])}}},' for row in rows]
    lines += ["}};", "inline constexpr auto kKeyToRow = [] {", "    std::array<std::int16_t, key_count> index{};",
              "    for(auto& value:index)value=-1;", "    for(std::uint16_t i=0;i<kSignals.size();++i)index[static_cast<std::uint16_t>(kSignals[i].key)]=i;",
              "    return index;", "}();", "constexpr const Info* info(SignalKey key) noexcept {",
              "    const auto n=static_cast<std::uint16_t>(key);", "    return n<key_count&&kKeyToRow[n]>=0?&kSignals[kKeyToRow[n]]:nullptr;", "}",
              "// consteval forbids turning a literal-name boundary into a hot strcmp.",
              "consteval SignalKey key_of(std::string_view name) {", "    for(const auto& row:kSignals)if(row.name==name)return row.key;",
              '    throw "Unknown static EventBus signal literal";', "}",
              "consteval NativeSignalKey native_key_of(std::string_view name) {"]
    lines += [f'    if(name=="{row["name"]}")return NativeSignalKey::{row["name"]};' for row in data["native_signals"]]
    lines += ['    throw "Unknown native-object signal literal";', "}",
              "struct NativeInfo { NativeSignalKey key; std::string_view name; PayloadShape payload; std::uint8_t arity; };",
              "inline constexpr std::array<NativeInfo, 3> kNativeSignals{{"]
    lines += [f'    {{NativeSignalKey::{row["name"]},"{row["name"]}",PayloadShape::{"integer" if row["payload"] else "none"},{len(row["payload"])}}},' for row in data["native_signals"]]
    lines += ["}};", "constexpr const NativeInfo* info(NativeSignalKey key) noexcept {",
              "    const auto n=static_cast<std::uint8_t>(key);return n<kNativeSignals.size()?&kNativeSignals[n]:nullptr;", "}",
              "struct Migration { std::uint16_t old_key; SignalKey key; };",
              f'inline constexpr std::array<Migration, {len(data["legacy_bus_migration"])}> kLegacyBusMigration{{{{']
    lines += [f'    {{{row["prior_private_key"]},SignalKey::{row["name"]}}},' for row in data["legacy_bus_migration"]]
    lines += ["}};", "// 102/103 were native-object combat_end/round_result, never Bus names.",
              "static_assert(info(static_cast<SignalKey>(102))==nullptr && info(static_cast<SignalKey>(103))==nullptr);",
              "static_assert(key_of(\"activated\")==SignalKey::activated);", "} // namespace static_v1::catalog::signals", ""]
    return "\n".join(lines)


def load_schema(path=None):
    """Consumer API: by_name[name] provides key/payload; no native/library load."""
    data = json.loads(Path(path or SCHEMA).read_bytes())
    require(data["generator_sha256"] == sha(__file__), "Signal schema/generator identity differs")
    data["by_name"] = {row["name"]: row for row in data["signals"]}
    data["native_by_name"] = {row["name"]: row for row in data["native_signals"]}
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = build_schema()
    outputs = {SCHEMA: json.dumps(data, ensure_ascii=False, indent=2) + "\n", HEADER: render_header(data)}
    for path, text in outputs.items():
        if args.check:
            require(path.read_bytes() == text.encode("utf8"), "Signal output differs:" + str(path))
        else:
            path.write_bytes(text.encode("utf8"))
    print(json.dumps({"bus_names": len(data["signals"]), "private_key_count": data["key_count"],
                      "native_names": len(data["native_signals"]), "listener_closure_passed": False,
                      "native_passed": False, "check": args.check}))


if __name__ == "__main__":
    main()
