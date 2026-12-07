"""Live DamageResult.hit setter contract and generated Molten early callbacks."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frontend as F
import typed_pass as T
import compile_rules as C
from source_identifier_projection import cpp_function


class DamageHitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).parent
        cls.program = F.load_program()
        cls.fragment = json.loads((cls.root / 'damage_hit_contract.json').read_bytes())
        cls.main = json.loads((cls.root / 'host_contract.json').read_bytes())

    def config(self):
        cfg = copy.deepcopy(self.main)
        # This file isolates the hit extension; combined 290/291 is tested by self_blind.
        cfg.get("calls", {}).pop("gd_core/CoreItem.gd::selfInflictBlind", None)
        cfg.get("source_bindings", {}).pop("gd_core/CoreItem.gd::selfInflictBlind", None)
        for table in ('attributes', 'attribute_source_bindings', 'dependency_source_bindings'):
            cfg.setdefault(table, {}).update(copy.deepcopy(self.fragment[table]))
        return cfg

    def test_actual_bool_field_and_frozen_setter_are_bound(self):
        cfg = self.config()
        C.Compiler(self.program, cfg)
        row = cfg['attribute_source_bindings']['damage_result::hit']
        declaration = next(field for field in self.program.classes[row['source']].decl.vars if field.name == 'hit')
        self.assertEqual(declaration.type_ann, 'bool')
        cpp = (F.ROOT / row['frozen_cpp'][0]['path']).read_text(encoding='utf8')
        self.assertIn('case SYM_GEN_hit_1520: this->f_hit = gd::gd_coerce_bool(val); return true;', cpp)
        changed = copy.deepcopy(cfg)
        changed['attribute_source_bindings']['damage_result::hit']['field_ast_sha256'] = '0' * 64
        with self.assertRaises(T.Unsupported): C.Compiler(self.program, changed)

    def test_runtime_live_read_follows_both_early_callback_stages(self):
        row = self.fragment['take_damage_binding']
        cpp = cpp_function(row['path'], row['marker'])
        self.assertEqual(F.sha(cpp.encode()), row['function_sha256'])
        first = cpp.index('h.emit_damage(item,Signal::PreDealEarly,id)')
        second = cpp.index('h.behavior_damage(item,Behavior::PreDealEarly,id)')
        live_hit = cpp.index('if (r.hit) {', second)
        self.assertLess(first, second)
        self.assertLess(second, live_hit)
        helper = (self.root / 'damage_hit_atoms.inc').read_text(encoding='utf8')
        self.assertIn('damage_storage.results.get(result).hit=numeric::truth(value)', helper)
        self.assertIn('if(!damage_storage.results.valid(result))', helper)
        self.assertNotIn('allocate(', helper)
        self.assertNotIn('.source', helper)
        self.assertEqual(F.sha(helper.encode()), self.fragment['host_implementation']['sha256'])

    def compile_probe(self, expression, value_type='bool'):
        owner = 'gd_core_items/DamageHitProbe.gd'
        sources = dict(self.program.sources)
        sources[owner] = 'extends Reference\nfunc run(result:CoreDamageResult,value):\n\t' + expression + '\n'
        program = F.Program(self.program.parser, sources, self.program.identities)
        compiler = C.Compiler(program, self.config())
        return compiler.compile(owner, owner, 'run', ['damage_result', value_type], 'void')

    def test_existing_mutable_scalar_lowering_captures_handle_and_bool_boundary(self):
        for typ in ('bool', 'i64', 'f64'):
            ir = self.compile_probe('result.hit = value', typ)
            assignment = next(row for row in ir['body'] if row['op'] == 'property_assign')
            self.assertEqual(assignment['op'], 'property_assign')
            self.assertEqual(assignment['binding']['write']['coerce'], 'bool')
            self.assertEqual(assignment['value'].type, typ)
            cpp = T.CppEmitter(self.config()).method(ir)
            self.assertIn('h.rule_set_damage_hit(', cpp)
            self.assertEqual(cpp.count('h.rule_set_damage_hit('), 1)
        for typ in ('item', 'event'):
            with self.subTest(typ=typ), self.assertRaises(T.Unsupported):
                self.compile_probe('result.hit = value', typ)
        with self.assertRaises(T.Unsupported): self.compile_probe('result.hit = null')

    def test_real_molten_writes_preserve_distinct_business_order(self):
        for suffix, first_kind in [('MoltenSpear', 'AssignStmt'), ('MoltenSpear2', 'ExprStmt')]:
            owner = 'gd_core_items/Exclusive/' + suffix + '.gd'
            fn = self.program.method(owner, 'onPreDealDamage_early')[1]
            body = fn.body[0].branches[0][1][0].branches[0][1]
            self.assertEqual(type(body[0]).__name__, first_kind)
            if first_kind == 'AssignStmt':
                self.assertEqual((F.symbol_path(body[0].target), body[0].op), ('damageRes.damage', '+='))
            else:
                self.assertEqual(F.symbol_path(body[0].expr.callee), 'addBonusDamage')
            self.assertEqual(F.symbol_path(body[1].target), 'damageRes.hit')
            self.assertEqual((body[1].val.kind, body[1].val.val), ('bool', True))
            self.assertEqual(F.symbol_path(body[2].expr.callee), 'useHeat')
            compiler = C.Compiler(self.program, self.config())
            if suffix == 'MoltenSpear':
                ir = compiler.compile(owner, owner, 'onPreDealDamage_early', ['damage_result'], 'void')
                cpp = T.CppEmitter(compiler.contract).method(ir)
                self.assertIn('h.rule_set_damage_hit(', cpp)
                self.assertIn('true', cpp)
            else:
                with self.assertRaisesRegex(T.Unsupported, 'CoreItem.gd::selfInflictBlind'):
                    compiler.compile(owner, owner, 'onPreDealDamage_early', ['damage_result'], 'void')

    def test_290_closes_and_291_exposes_its_next_actual_blocker_without_native_claim(self):
        cfg = self.config()
        cfg['target_item_ids'] = [290, 291]
        report, _ = C.build(self.program, cfg)
        self.assertEqual(report['body_closed_item_ids'], [290])
        for item in report['items']:
            if item['item_id'] == 290:
                self.assertFalse(item['blocked'])
            else:
                self.assertTrue(item['blocked'])
                self.assertTrue(all(row['node_path'] == 'gd_core/CoreItem.gd::selfInflictBlind' for row in item['blocked']))
        self.assertFalse(report['native_passed'])
        print(json.dumps({'scope': '290/291 live hit Bool Source only',
            'body_closed_item_ids': report['body_closed_item_ids'],
            'remaining': {row['item_id']: row['blocked'] for row in report['items']}, 'native_passed': False}))


if __name__ == '__main__':
    unittest.main()
