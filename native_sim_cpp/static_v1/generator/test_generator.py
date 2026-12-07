"""Small pure frontend/lowering checks;never compile or load a native DLL."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C


class GeneratorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = F.load_program()

    def synthetic(self, text):
        return F.Program(self.program.parser, {"gd_core_items/Synthetic.gd": text}, {})

    def test_actual_input_and_alias_coverage_are_not_battle_coverage(self):
        report = F.coverage(self.program)
        self.assertEqual((report["source_files"], report["classes_including_inner"], report["item_kinds"], report["unique_item_scripts"]),
                         (663, 674, 519, 492))
        self.assertEqual(report["items"][10]["name"], "Amulet of Fortune")
        self.assertIn("AttrExpr", report["ast_schema"])
        self.assertEqual(self.program.method("gd_core_items/Whetstone.gd", "activate")[0], "gd_core/CoreItem.gd")

    def test_source_change_fails_before_lowering(self):
        original = Path.read_bytes
        target = F.NATIVE / "gd_core_items/Whetstone.gd"
        def changed(path):
            raw = original(path)
            return raw + b"\n" if path == target else raw
        with patch.object(Path, "read_bytes", changed), self.assertRaisesRegex(ValueError, "GD preimage changed"):
            F.load_inputs()

    def test_I64_F64_inference_and_numeric_dispatch(self):
        p = self.synthetic("extends Reference\nfunc calculate(a: int, b: float) -> float:\n\tvar x = a + 2\n\treturn x * b\n")
        ir = T.Lowerer(p, "gd_core_items/Synthetic.gd").lower("calculate")
        self.assertEqual(ir["body"][0]["value"].type, "i64")
        self.assertEqual(ir["body"][1]["value"].type, "f64")
        cpp = T.CppEmitter({}).method(ir)
        self.assertIn("I64{2}", cpp)
        self.assertIn("numeric::add", cpp)
        self.assertIn("numeric::mul", cpp)
        self.assertIn("Host& h, EntityId self", cpp)
        json.dumps(F.serialize(ir), allow_nan=False)

    def test_effectful_arguments_are_linearized_before_call(self):
        p = self.synthetic("extends Reference\nfunc calculate() -> float:\n\treturn combine(first(), second())\n")
        contract = {"calls": {"builtin::first": {"args": [], "result": "f64", "cpp": "h.first()"},
            "builtin::second": {"args": [], "result": "f64", "cpp": "h.second()"},
            "builtin::combine": {"args": ["f64", "f64"], "result": "f64", "cpp": "h.combine({arg0}, {arg1})"}}}
        ir = T.Lowerer(p, "gd_core_items/Synthetic.gd", contract).lower("calculate")
        cpp = T.CppEmitter(contract).method(ir)
        self.assertLess(cpp.index("h.first()"), cpp.index("h.second()"))
        self.assertLess(cpp.index("h.second()"), cpp.index("h.combine("))
        self.assertNotIn("h.combine(h.first()", cpp)

    def test_short_circuit_does_not_eagerly_draw_right(self):
        p = self.synthetic("extends Reference\nfunc calculate() -> bool:\n\treturn first() and second()\n")
        contract = {"calls": {"builtin::first": {"args": [], "result": "bool", "cpp": "h.first()"},
                              "builtin::second": {"args": [], "result": "bool", "cpp": "h.second()"}}}
        ir = T.Lowerer(p, "gd_core_items/Synthetic.gd", contract).lower("calculate")
        cpp = T.CppEmitter(contract).method(ir)
        self.assertLess(cpp.index("if ("), cpp.index("h.second()"))

    def test_real_scalar_rule_generates_from_AST_not_handwritten_class(self):
        owner = "gd_core_items/HealingHerbs.gd"
        contract = {"param_pos": "h.template param_index<{index}>({self})", "calls": {
            "gd_core/CoreItem.gd::giveRegeneration": {"args": ["f64"], "result": "event", "cpp": "h.giveRegeneration({self}, {arg0})"},
            "gd_core/CoreItem.gd::consume": {"args": [], "result": "void", "cpp": "h.consume({self})"}}}
        ir = T.Lowerer(self.program, owner, contract).lower("onCombatStart")
        self.assertEqual(ir["param_reads"], [{"kind": "positional", "index": 0}])
        cpp = T.CppEmitter(contract).method(ir)
        self.assertLess(cpp.index("h.giveRegeneration"), cpp.index("h.consume"))
        self.assertNotIn("GdVal", cpp)
        self.assertNotIn("meta(", cpp)

    def test_raw_and_modified_parameter_reads_stay_distinct_F64(self):
        p = self.synthetic('extends Reference\nfunc calculate() -> float:\n\treturn getP("dam") + getP_m("dam")\n')
        ir = T.Lowerer(p, "gd_core_items/Synthetic.gd").lower("calculate")
        left, right = ir["body"][0]["value"].children
        self.assertEqual((left.op, right.op, left.type, right.type), ("param_named", "param_modified", "f64", "f64"))
        contract = {"param_named": "h.raw_dam({self})", "param_modified": "h.live_modified_dam({self})"}
        cpp = T.CppEmitter(contract).method(ir)
        self.assertIn("h.raw_dam", cpp)
        self.assertIn("h.live_modified_dam", cpp)

    def test_unknown_container_call_or_implicit_null_has_no_fallback(self):
        for text, reason in (("extends Reference\nfunc bad() -> int:\n\tvar a = []\n\treturn 0\n", "node not admitted"),
            ("extends Reference\nfunc bad() -> int:\n\treturn unknown()\n", "unbound static call"),
            ("extends Reference\nfunc bad(a: int) -> int:\n\tif a:\n\t\treturn 1\n", "implicit-null")):
            p = self.synthetic(text)
            with self.subTest(reason=reason), self.assertRaisesRegex(T.Unsupported, reason):
                T.Lowerer(p, "gd_core_items/Synthetic.gd").lower("bad")

    def test_storage_traits_and_typed_tables_do_not_admit_whole_items(self):
        contract = {"fields": {
            "gd_core/CoreItem.gd::speedScale": {"type": "f64", "storage": "base", "field_id": "speedScale"},
            "gd_core_items/Whetstone.gd::dam": {"type": "f64", "storage": "rule", "state": "State_Whetstone", "member": "dam"}}}
        normalized = T.normalize_contract(contract)
        self.assertEqual(normalized["fields"]["gd_core/CoreItem.gd::speedScale"]["cpp"], "h.template field<Field::speedScale>(self)")
        self.assertIn("h.template rule<State_Whetstone>(self).dam", normalized["fields"]["gd_core_items/Whetstone.gd::dam"]["cpp"])
        schema = T.storage_schema(normalized)
        self.assertIn("FieldTraits<Field::speedScale>", schema)
        self.assertIn("F64 dam;", schema)
        report, header = T.analyze(self.program, {})
        self.assertTrue(report["supported_methods"])
        self.assertEqual(len(report["dispatch_manifest"]), 519)
        self.assertEqual(report["closed_item_ids"], [])
        self.assertIn("std::array<Fn_", header)
        self.assertIn("nullptr", header)
        self.assertFalse(report["dynamic_runtime_fallback"])
        json.dumps(report, allow_nan=False)

    def test_real_Whetstone_fixed_view_needs_explicit_immutable_contract(self):
        owner = "gd_core_items/Whetstone.gd"
        contract = {"fields": {owner + "::dam": {"type": "f64", "storage": "rule", "state": "State_Whetstone", "member": "dam"}},
            "views": {"item_view": {"cpp": "ItemView", "element": "item", "iteration": "snapshot_length", "immutable_elements": True}},
            "calls": {"gd_core/CoreItem.gd::getAffectedItems": {"args": [], "result": "item_view", "cpp": "h.affectedItems({self})"},
                "item::addBonusDamage": {"args": ["f64"], "result": "void", "cpp": "h.addBonusDamage({recv}, {arg0})"},
                "gd_core/CoreItem.gd::activate": {"args": [], "result": "event", "cpp": "h.activate({self})"}}}
        contract = T.normalize_contract(contract)
        ir = T.Lowerer(self.program, owner, contract).lower("onCombatStart")
        cpp = T.CppEmitter(contract).method(ir)
        self.assertIn("const std::size_t", cpp)
        self.assertLess(cpp.index(".size()"), cpp.index("for (std::size_t"))
        self.assertIn("h.template rule<State_Whetstone>(self).dam", cpp)
        self.assertLess(cpp.index("h.addBonusDamage"), cpp.index("h.activate"))
        contract["views"]["item_view"]["immutable_elements"] = False
        with self.assertRaisesRegex(T.Unsupported, "fixed-view"):
            T.Lowerer(self.program, owner, contract).lower("onCombatStart")

    def test_real_selected_body_closure_keeps_host_acceptance_separate(self):
        contract = json.loads(Path(__file__).with_name("host_contract.json").read_bytes())
        report, cpp = C.build(self.program, contract)
        self.assertEqual(report["body_closed_item_ids"], contract["target_item_ids"])
        self.assertTrue({251, 388, 439, 516, 213, 397}.issubset(report["body_closed_item_ids"]))
        self.assertTrue(report["body_methods_closed"])
        self.assertFalse(report["host_effects_closed"])
        self.assertEqual(report["closed_item_ids"], [])
        self.assertEqual(report["native_passed"], 0)
        stone = [r for r in report["methods"] if r["owner"] == "gd_core_items/Stone.gd"]
        self.assertTrue(any(row["name"] == "preHit" for row in stone))
        self.assertTrue(any(row["name"] == "doCooldownEffect" for row in stone))
        self.assertIn("h.rule_create_damage_source(self)", cpp)
        self.assertIn("h.rule_kind(self)", cpp)
        self.assertIn("dispatch_onAffectedItemAdded", cpp)
        for forbidden in ("GdVal", "GdDict", "GdObj", "_behavior_call", "strcmp"):
            self.assertNotIn(forbidden, cpp)

    def test_leaf_self_call_and_lexical_super_keep_distinct_targets(self):
        p = F.Program(self.program.parser, {
            "gd_core_items/Base.gd": "extends Reference\nfunc calculate() -> int:\n\treturn 1\nfunc invoke() -> int:\n\treturn calculate()\n",
            "gd_core_items/Leaf.gd": "extends Base\nfunc calculate() -> int:\n\treturn .calculate() + 2\n"}, {})
        compiler = C.Compiler(p, {"entry_points": {"invoke": {"args": [], "result": "i64"}}})
        compiler.entry("gd_core_items/Leaf.gd", "invoke")
        self.assertEqual([(r["owner"], r["name"]) for r in compiler.order],
                         [("gd_core_items/Base.gd", "calculate"), ("gd_core_items/Leaf.gd", "calculate"),
                          ("gd_core_items/Base.gd", "invoke")])
        self.assertTrue(all(r["leaf"] == "gd_core_items/Leaf.gd" for r in compiler.order))

    def test_compound_assignment_captures_old_lvalue_before_effectful_rhs(self):
        p = self.synthetic("extends Reference\nvar value: int\nfunc run() -> void:\n\tvalue += mutate()\n")
        contract = {"fields": {"gd_core_items/Synthetic.gd::value": {"type": "i64", "cpp": "h.value(self)"}},
            "calls": {"builtin::mutate": {"args": [], "result": "i64", "cpp": "h.mutate()"}}}
        ir = T.Lowerer(p, "gd_core_items/Synthetic.gd", contract).lower("run")
        cpp = T.CppEmitter(contract).method(ir)
        self.assertLess(cpp.index("h.value(self)"), cpp.index("h.mutate()"))
        self.assertLess(cpp.index("const I64"), cpp.index("h.mutate()"))
        self.assertIn("numeric::add", cpp)

    def test_embedded_source_factory_rejects_escaping_or_repeated_sources(self):
        contract = {"static_calls": {"CoreDamageSource.new": {"args": [], "result": "damage_source",
                    "cpp": "h.source(self)", "restriction": "single_self_damage_source_assignment"}}}
        for body in ("\tvar other = CoreDamageSource.new()\n", "\tdamageSource = CoreDamageSource.new().setItem(other)\n",
                     "\tdamageSource = CoreDamageSource.new().setItem(self)\n\tdamageSource = CoreDamageSource.new().setItem(self)\n"):
            p = self.synthetic("extends Reference\nfunc _readyInit():\n" + body)
            with self.subTest(body=body), self.assertRaisesRegex(T.Unsupported, "factory requires"):
                C.Compiler(p, contract).compile("gd_core_items/Synthetic.gd", "gd_core_items/Synthetic.gd", "_readyInit", [])

    def test_unclosed_host_callback_fails_whole_entry(self):
        p = self.synthetic("extends Reference\nfunc prepare():\n\tpass\nfunc onPrepare():\n\tunknown_effect()\n")
        key = "gd_core_items/Synthetic.gd::prepare"
        compiler = C.Compiler(p, {"calls": {key: {"args": [], "result": "void", "cpp": "h.prepare(self)",
                                                       "dispatches": ["onPrepare"]}},
            "entry_points": {"prepare": {"args": [], "result": "void"}, "onPrepare": {"args": [], "result": "void"}}})
        with self.assertRaisesRegex(T.Unsupported, "unbound static call"):
            compiler.entry("gd_core_items/Synthetic.gd", "prepare")

    def test_kind_local_state_layout_reports_overlap_for_composites(self):
        contract = json.loads(Path(__file__).with_name("host_contract.json").read_bytes())
        runtime = json.loads(F.RUNTIME.read_bytes())
        layout = C.state_layout(self.program, contract, runtime)
        self.assertEqual(layout["states"]["State_Stone"]["kind_ids"], [22, 23, 24, 439])
        self.assertEqual(layout["states"]["State_SewingCase"]["kind_ids"], [388])
        self.assertEqual(layout["entity_index_slots"], 1)
        contract["fields"]["gd_core/CoreItem.gd::newCounter"] = {
            "type": "i64", "storage": "rule", "state": "State_Base", "member": "counter"}
        layout = C.state_layout(self.program, contract, runtime)
        self.assertIn(439, layout['overlapping_kind_ids'])
        self.assertEqual(layout['runtime_storage'], 'automatic_most_derived_composite')

    def test_all519_scan_does_not_expand_the_formal_contract(self):
        original = json.loads(Path(__file__).with_name("host_contract.json").read_bytes())
        contract = dict(original)
        contract.pop("target_item_ids")
        report, cpp = C.build(self.program, contract)
        baseline, _ = C.build(self.program, contract, automatic_scalar_state=False)
        self.assertEqual(len(report["items"]), 519)
        self.assertTrue({251, 388, 439, 516}.issubset(report["body_closed_item_ids"]))
        self.assertNotEqual(len(original["target_item_ids"]), 519)
        self.assertEqual(report["closed_item_ids"], [])
        self.assertTrue(report["blocked_mechanisms"])
        self.assertIn("uses_State_Stone", cpp)
        # Same contract/source/binding capabilities; this is static body closure
        # gain, not a battle pass or a speed measurement.
        gained = sorted(set(report['body_closed_item_ids']) - set(baseline['body_closed_item_ids']))
        self.assertTrue(gained)
        print(json.dumps({'scope': 'same_contract_scalar_body_delta', 'without_auto_scalar': len(baseline['body_closed_item_ids']),
                          'with_auto_scalar': len(report['body_closed_item_ids']), 'gained_ids': gained,
                          'body_closed_item_ids': report['body_closed_item_ids'],
                          'native_passed': 0}), flush=True)

    def test_defaults_execute_in_callee_after_parameter_coercion(self):
        p = self.synthetic("extends Reference\nvar value: int\nfunc helper(a: int, b = a + value, c: float = second()) -> float:\n\treturn float(b) + c\nfunc invoke() -> float:\n\tvar a = 999\n\treturn helper(first())\n")
        contract = {"fields": {"gd_core_items/Synthetic.gd::value": {"type": "i64", "cpp": "h.value(self)"}},
            "calls": {"builtin::first": {"args": [], "result": "f64", "cpp": "h.first()"},
                      "builtin::second": {"args": [], "result": "f64", "cpp": "h.second()"}}}
        compiler = C.Compiler(p, contract)
        invoke = compiler.compile("gd_core_items/Synthetic.gd", "gd_core_items/Synthetic.gd", "invoke", [])
        helper = next(ir for ir in compiler.order if ir["name"] == "helper")
        self.assertEqual(len(helper["params"]), 1)
        self.assertEqual(helper["params"][0]["type"], "f64")
        self.assertEqual([row["parameter"] for row in helper["defaults"]], ["b", "c"])
        self.assertEqual(helper["body"][0]["value"].op, "cast")
        self.assertEqual(helper["body"][1]["value"].children[0].data, "a")
        cpp = T.CppEmitter(contract).method(helper)
        self.assertLess(cpp.index("numeric::as_int"), cpp.index("h.value(self)"))
        self.assertLess(cpp.index("h.value(self)"), cpp.index("h.second()"))
        self.assertNotIn("h.first()", cpp)
        caller = T.CppEmitter(contract).method(invoke)
        self.assertIn("h.first()", caller)
        self.assertNotIn("h.second()", caller)

    def test_provided_arguments_do_not_lower_or_run_unused_default(self):
        p = self.synthetic("extends Reference\nfunc helper(a: int = unknown()) -> int:\n\treturn a\nfunc invoke() -> int:\n\treturn helper(2)\n")
        compiler = C.Compiler(p, {})
        compiler.compile("gd_core_items/Synthetic.gd", "gd_core_items/Synthetic.gd", "invoke", [])
        helper = next(ir for ir in compiler.order if ir["name"] == "helper")
        self.assertEqual(helper["defaults"], [])
        self.assertNotIn("unknown", T.CppEmitter({}).method(helper))

    def test_default_cannot_reinterpret_uninitialized_parameter_as_field(self):
        p = self.synthetic("extends Reference\nvar a: int\nfunc helper(a = a) -> int:\n\treturn a\nfunc invoke() -> int:\n\treturn helper()\n")
        contract = {"fields": {"gd_core_items/Synthetic.gd::a": {"type": "i64", "cpp": "h.a(self)"}}}
        with self.assertRaisesRegex(T.Unsupported, "uninitialized parameter"):
            C.Compiler(p, contract).compile("gd_core_items/Synthetic.gd", "gd_core_items/Synthetic.gd", "invoke", [])

    def test_default_null_has_only_explicit_identity_domains(self):
        p = self.synthetic("extends Reference\nfunc helper(e: CoreEvent = null, i: CoreItem = null, d: CoreDamageResult = null) -> int:\n\treturn 1\nfunc invoke() -> int:\n\treturn helper()\n")
        compiler = C.Compiler(p, {})
        compiler.compile("gd_core_items/Synthetic.gd", "gd_core_items/Synthetic.gd", "invoke", [])
        helper = next(ir for ir in compiler.order if ir["name"] == "helper")
        self.assertEqual([(row["value"].type, row["value"].data) for row in helper["body"][:3]],
                         [("event", "no_event"), ("item", "no_entity"), ("damage_result", "no_damage")])
        unknown = self.synthetic("extends Reference\nfunc helper(e = null):\n\tpass\nfunc invoke():\n\thelper()\n")
        with self.assertRaisesRegex(T.Unsupported, "explicit typed identity"):
            C.Compiler(unknown, {}).compile("gd_core_items/Synthetic.gd", "gd_core_items/Synthetic.gd", "invoke", [])

    def test_match_scrutinee_once_ordered_lazy_patterns_and_numeric_eq(self):
        p = self.synthetic("extends Reference\nfunc choose() -> int:\n\tmatch selected():\n\t\tfirst(), second():\n\t\t\treturn 1\n\t\ttrue:\n\t\t\treturn 2\n\t\t_:\n\t\t\treturn 3\n")
        contract = {"calls": {"builtin::" + name: {"args": [], "result": "f64" if name == "selected" else "i64", "cpp": "h." + name + "()"}
                              for name in ("selected", "first", "second")}}
        ir = T.Lowerer(p, "gd_core_items/Synthetic.gd", contract).lower("choose")
        self.assertEqual(ir["body"][0]["op"], "match")
        self.assertEqual([len(patterns) for patterns, _ in ir["body"][0]["arms"]], [2, 1, 0])
        cpp = T.CppEmitter(contract).method(ir)
        self.assertEqual(cpp.count("h.selected()"), 1)
        self.assertLess(cpp.index("h.selected()"), cpp.index("h.first()"))
        self.assertLess(cpp.index("h.first()"), cpp.index("h.second()"))
        self.assertIn("numeric::eq", cpp)
        self.assertNotIn("switch", cpp)
        self.assertGreaterEqual(cpp[:cpp.index("h.second()")].count("if (!"), 2)

    def test_match_identity_null_and_incomplete_exhaustiveness(self):
        p = self.synthetic("extends Reference\nfunc choose(e: CoreEvent) -> int:\n\tmatch e:\n\t\tnull:\n\t\t\treturn 1\n\t\t_:\n\t\t\treturn 2\n")
        ir = T.Lowerer(p, "gd_core_items/Synthetic.gd").lower("choose")
        self.assertEqual(ir["body"][0]["arms"][0][0][0].data, "no_event")
        self.assertNotIn("numeric::eq", T.CppEmitter({}).method(ir))
        for source, reason in (("extends Reference\nfunc choose(x: int) -> int:\n\tmatch x:\n\t\t1:\n\t\t\treturn 1\n", "implicit-null"),
                               ("extends Reference\nfunc choose(x: int) -> int:\n\tmatch x:\n\t\tnull:\n\t\t\treturn 1\n", "identity domain")):
            with self.subTest(reason=reason), self.assertRaisesRegex(T.Unsupported, reason):
                T.Lowerer(self.synthetic(source), "gd_core_items/Synthetic.gd").lower("choose")

    def test_real_gem_match_shape_lowers_without_dynamic_match(self):
        owner = "gd_core_items/Gems/Gem.gd"
        # Test seam supplies only the scrutinee type;all three target bodies
        # here are the actual empty base hooks. This is not gem admission.
        contract = {"calls": {owner + "::getGemMode": {"args": [], "result": "i64", "cpp": "h.test_mode(self)"}}}
        compiler = C.Compiler(self.program, contract)
        ir = compiler.compile(owner, owner, "onPrepare", [])
        self.assertEqual(ir["body"][0]["op"], "match")
        self.assertEqual(len(ir["body"][0]["arms"]), 3)
        cpp = T.CppEmitter(contract).method(ir)
        self.assertEqual(cpp.count("h.test_mode(self)"), 1)
        self.assertNotIn("GdVal", cpp)

    def test_host_source_binding_and_weapon_event_domain_are_explicit(self):
        contract = json.loads(Path(__file__).with_name("host_contract.json").read_bytes())
        key = "gd_core_items/Weapon.gd::attack"
        self.assertEqual(contract["helper_signatures"][key]["args"], ["event"])
        self.assertEqual(contract["source_bindings"][key]["method"], "attack")
        compiler = C.Compiler(self.program, contract)
        ir = compiler.compile("gd_core_items/Weapon.gd", "gd_core_items/Weapon.gd", "attack", [])
        self.assertEqual(ir["body"][0]["value"].data, "no_event")
        calls = [row["value"] for row in ir["body"] if isinstance(row.get("value"), T.Value) and row["value"].op == "call"]
        self.assertTrue(any(value.data["key"] == "gd_core/CoreItem.gd::dealDamage" and value.children[0].type == "event" for value in calls))
        contract["source_bindings"][key]["method_ast_sha256"] = "0" * 64
        with self.assertRaisesRegex(T.Unsupported, "Host source binding changed"):
            C.Compiler(self.program, contract)

    def test_seven_buff_signatures_return_event_and_keep_parent(self):
        contract = json.loads(Path(__file__).with_name("host_contract.json").read_bytes())
        for name in ("giveSpikes", "giveVampirism", "giveRegeneration", "giveLucky", "giveMana", "giveEmpower", "giveHeat"):
            bindings = contract["calls"]["gd_core/CoreItem.gd::" + name]
            self.assertEqual({tuple(row["args"]) for row in bindings},
                             {(kind,) for kind in T.NUMERIC} | {(kind, "event") for kind in T.NUMERIC})
            self.assertTrue(all(row["result"] == "event" for row in bindings))
            self.assertTrue(all("{arg1}" in row["cpp"] for row in bindings if len(row["args"]) == 2))
            self.assertTrue(all("no_event" in row["cpp"] for row in bindings if len(row["args"]) == 1))

    def test_virtual_item_predicates_keep_leaf_dispatch_entries(self):
        contract = json.loads(Path(__file__).with_name("host_contract.json").read_bytes())
        for name in ("hasType", "hasCooldown", "canBeEmpowered", "canActivate", "character", "opponent"):
            rows = contract["calls"]["item::" + name]
            rows = rows if isinstance(rows, list) else [rows]
            for row in rows:
                if name == 'character' and 'external_entry_required' in row:
                    self.assertEqual(row['external_entry_required'], [name])
                    self.assertNotIn('dispatch_entry', row)
                else:
                    self.assertEqual(row['dispatch_entry'], name)
            self.assertIn(name, contract["entry_points"])
        self.assertIn("canDamage", contract["calls"]["gd_core/CoreItem.gd::canBeEmpowered"]["dispatches"])

    def test_numeric_null_default_is_a_compile_time_source_selector(self):
        p = self.synthetic("extends Reference\nfunc roll(x = null):\n\tpass\nfunc run() -> bool:\n\treturn roll(null)\n")
        contract = {"calls": {"gd_core_items/Synthetic.gd::roll": [
            {"args": ["null"], "result": "bool", "cpp": "h.default_roll()"},
            {"args": ["f64"], "result": "bool", "cpp": "h.explicit_roll({arg0})"}]}}
        compiler = C.Compiler(p, contract)
        ir = compiler.compile("gd_core_items/Synthetic.gd", "gd_core_items/Synthetic.gd", "run", [])
        cpp = T.CppEmitter(contract).method(ir)
        self.assertIn("h.default_roll()", cpp)
        self.assertNotIn("nullptr", cpp)
        self.assertNotIn("explicit_roll", cpp)
        contract["calls"]["gd_core_items/Synthetic.gd::roll"][0]["cpp"] = "h.invalid({arg0})"
        with self.assertRaisesRegex(T.Unsupported, "cannot be transported"):
            C.Compiler(p, contract).compile("gd_core_items/Synthetic.gd", "gd_core_items/Synthetic.gd", "run", [])

    def test_callback_aliases_specialize_actual_method_without_stub(self):
        p = self.synthetic("extends Reference\nfunc changed(x: bool):\n\tif x:\n\t\treturn\n")
        c = C.Compiler(p, {"entry_points": {"changed_i64": {"method": "changed", "args": ["i64"], "result": "void"}}})
        ir = c.entry("gd_core_items/Synthetic.gd", "changed_i64")
        self.assertEqual(ir["name"], "changed")
        self.assertEqual(ir["params"][0]["type"], "i64")
        self.assertEqual(ir["body"][0]["value"].op, "cast")

    def test_mutable_param_default_stays_closed_until_authentication(self):
        contract = json.loads(Path(__file__).with_name("host_contract.json").read_bytes())
        contract['mutable_param_layout_authenticated'] = False
        compiler = C.Compiler(self.program, contract)
        lowerer = C.SessionLowerer(compiler, "gd_core_items/HealingHerbs.gd", "gd_core_items/HealingHerbs.gd")
        fn = self.program.method("gd_core/CoreItem.gd", "heal")[1]
        with self.assertRaisesRegex(T.Unsupported, "authenticated mutable ParamGroup"):
            compiler.bound_arguments(lowerer, "gd_core/CoreItem.gd::heal", [], "test")
        p = self.synthetic('extends Reference\nfunc read() -> float:\n\treturn getP_m("heal")\n')
        with self.assertRaisesRegex(T.Unsupported, "ParamGroup layout is not authenticated"):
            C.Compiler(p, {}).compile("gd_core_items/Synthetic.gd", "gd_core_items/Synthetic.gd", "read", [])

    def test_required_runtime_consumers_include_sound_and_auto_rage(self):
        c = json.loads(Path(__file__).with_name("host_contract.json").read_bytes())
        self.assertIn("playActivationSound", c["entry_points"])
        self.assertIn("isBattleRageItem", c["entry_points"])
        self.assertEqual(c["views"]["item_view"]["cpp"], "typename Host::RuleItemView")
        puppy = list(json.loads(F.RUNTIME.read_bytes())["items"].values())[105]["script"].removeprefix("res://")
        with self.assertRaisesRegex(T.Unsupported, "impactSoundVolume"):
            # Isolate the original unbound sound-property boundary from newly
            # discovered scalar fields, which may reject earlier on tag changes.
            C.Compiler(self.program, c, automatic_scalar_state=False).entry(puppy, "playActivationSound")


if __name__ == "__main__":
    unittest.main()
